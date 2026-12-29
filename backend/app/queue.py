"""Moves slow work off the web request, and sends live events to open pages.

With REDIS_URL set: Redis Streams with a consumer group. A job stays in the stream until a
worker confirms it, so a crashed worker loses nothing; another worker picks the job up.
Without it: a simple in-process queue with the same methods, for running on one computer.
"""
import json
import logging
import queue
import socket
import threading
import time
import uuid
from collections import defaultdict
from collections.abc import Callable

import redis

from .config import get_settings

log = logging.getLogger("scamtrace.queue")
STREAM, GROUP, EVENTS, DEAD = "scamtrace:reports", "workers", "scamtrace:events", "scamtrace:failed"
VERSION = "scamtrace:version"
MAX_TRIES, RETRY_AFTER_MS = 5, 30_000


class LocalBroker:
    def __init__(self) -> None:
        self._jobs: queue.Queue[tuple[str, int]] = queue.Queue()
        self._listeners: list[Callable[[dict], None]] = []
        self._hits: dict[str, tuple[int, int]] = defaultdict(lambda: (0, 0))
        self._lock = threading.Lock()
        self._cache: dict[str, tuple[float, int, dict]] = {}
        self._version = 0

    def ping(self) -> bool:
        return True

    def enqueue(self, report_id: str) -> None:
        self._jobs.put((report_id, 1))

    def waiting(self) -> int:
        return self._jobs.qsize()

    def cached(self, key: str, seconds: int, compute: Callable[[], dict]) -> dict:
        found = self._cache.get(key)
        if found and found[0] > time.time() and found[1] == self._version:
            return found[2]
        version, value = self._version, compute()
        if len(self._cache) > 500:
            self._cache.clear()
        self._cache[key] = (time.time() + seconds, version, value)
        return value

    def data_changed(self) -> None:
        self._version += 1

    def consume(self, handle: Callable[[str], None], stop: threading.Event) -> None:
        while not stop.is_set():
            try:
                report_id, attempt = self._jobs.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                handle(report_id)
            except Exception:
                log.exception("report %s failed (try %s)", report_id, attempt)
                if attempt < MAX_TRIES:
                    self._jobs.put((report_id, attempt + 1))

    def publish(self, event: dict) -> None:
        for listener in list(self._listeners):
            listener(event)

    def listen(self, listener: Callable[[dict], None], stop: threading.Event) -> None:
        self._listeners.append(listener)
        stop.wait()
        self._listeners.remove(listener)

    def allow(self, key: str, limit: int, seconds: int) -> bool:
        window = int(time.time() // seconds)
        with self._lock:
            if len(self._hits) > 50_000:
                self._hits.clear()
            seen, count = self._hits[key]
            count = count + 1 if seen == window else 1
            self._hits[key] = (window, count)
        return count <= limit


class RedisBroker:
    def __init__(self, url: str) -> None:
        self.redis = redis.Redis.from_url(url, decode_responses=True, health_check_interval=30)
        self.name = f"{socket.gethostname()}-{uuid.uuid4().hex[:6]}"

    def ping(self) -> bool:
        return bool(self.redis.ping())

    def enqueue(self, report_id: str) -> None:
        self.redis.xadd(STREAM, {"report": report_id}, maxlen=100_000, approximate=True)

    def waiting(self) -> int:
        try:
            group = next((g for g in self.redis.xinfo_groups(STREAM) if g["name"] == GROUP), None)
        except redis.ResponseError:
            return 0
        return (group["lag"] or 0) + group["pending"] if group else self.redis.xlen(STREAM)

    def cached(self, key: str, seconds: int, compute: Callable[[], dict]) -> dict:
        """The version number changes with every new report, so nobody sees old figures."""
        name = f"scamtrace:cache:{self.redis.get(VERSION) or 0}:{key}"
        if found := self.redis.get(name):
            return json.loads(found)
        value = compute()
        self.redis.setex(name, seconds, json.dumps(value))
        return value

    def data_changed(self) -> None:
        self.redis.incr(VERSION)

    def _ensure_group(self) -> None:
        try:
            self.redis.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
        except redis.ResponseError as error:
            if "BUSYGROUP" not in str(error):
                raise

    def consume(self, handle: Callable[[str], None], stop: threading.Event) -> None:
        ready = False
        while not stop.is_set():
            try:
                if not ready:
                    self._ensure_group()
                    ready = True
                # First take over jobs another worker started but never finished.
                claimed = self.redis.xautoclaim(STREAM, GROUP, self.name, RETRY_AFTER_MS, count=10)[1]
                fresh = self.redis.xreadgroup(GROUP, self.name, {STREAM: ">"}, count=10, block=1000)
                for job_id, fields in [*claimed, *(fresh[0][1] if fresh else [])]:
                    if not fields:
                        self.redis.xack(STREAM, GROUP, job_id)
                        continue
                    self._run(job_id, fields["report"], handle)
            except redis.ConnectionError:
                log.warning("Redis is not reachable, trying again")
                stop.wait(2)
            except redis.ResponseError as error:
                if "NOGROUP" not in str(error):
                    raise
                ready = False

    def _run(self, job_id: str, report_id: str, handle: Callable[[str], None]) -> None:
        try:
            handle(report_id)
        except Exception:
            log.exception("report %s failed", report_id)
            pending = self.redis.xpending_range(STREAM, GROUP, job_id, job_id, 1)
            if pending and pending[0]["times_delivered"] >= MAX_TRIES:
                self.redis.xadd(DEAD, {"report": report_id}, maxlen=1000)
                self.redis.xack(STREAM, GROUP, job_id)
            return
        self.redis.xack(STREAM, GROUP, job_id)

    def publish(self, event: dict) -> None:
        self.redis.publish(EVENTS, json.dumps(event))

    def listen(self, listener: Callable[[dict], None], stop: threading.Event) -> None:
        while not stop.is_set():
            try:
                with self.redis.pubsub(ignore_subscribe_messages=True) as channel:
                    channel.subscribe(EVENTS)
                    while not stop.is_set():
                        if message := channel.get_message(timeout=1):
                            listener(json.loads(message["data"]))
            except redis.ConnectionError:
                stop.wait(2)

    def allow(self, key: str, limit: int, seconds: int) -> bool:
        name = f"scamtrace:limit:{key}:{int(time.time() // seconds)}"
        with self.redis.pipeline() as pipe:
            count, _ = pipe.incr(name).expire(name, seconds * 2).execute()
        return count <= limit


_broker: LocalBroker | RedisBroker | None = None


def broker() -> LocalBroker | RedisBroker:
    global _broker
    if _broker is None:
        url = get_settings().redis_url
        _broker = RedisBroker(url) if url else LocalBroker()
    return _broker
