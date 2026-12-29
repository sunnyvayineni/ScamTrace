import asyncio
import contextlib
import json
import logging
import threading
import time
import uuid
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text

from . import service, worker
from .config import ROOT, get_settings
from .db import engine, url
from .engine import model
from .engine.signals import BY_ID
from .practice import library, round_of
from .queue import LocalBroker, broker
from .routers import accounts, checks, insights

logging.getLogger("httpx").setLevel(logging.WARNING)   # its messages would include the bot token
settings = get_settings()
VERSION, STARTED = "3.0.0", time.time()
access = logging.getLogger("scamtrace.access")


class JsonLines(logging.Formatter):
    """One JSON object per line, so a log service can search by request id, path or time taken."""

    def format(self, record: logging.LogRecord) -> str:
        line = {"time": self.formatTime(record), "level": record.levelname, "logger": record.name, "message": record.getMessage(), **getattr(record, "fields", {})}
        if record.exc_info:
            line["error"] = self.formatException(record.exc_info)
        return json.dumps(line, ensure_ascii=False)


handler = logging.StreamHandler()
handler.setFormatter(JsonLines() if settings.environment == "production" else logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
logging.basicConfig(level=logging.INFO, handlers=[handler])


def migrate() -> None:
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(config, "head")


class LiveFeed:
    """Passes events from the queue to every open page."""

    def __init__(self) -> None:
        self.open: set[asyncio.Queue] = set()

    def send(self, event: dict) -> None:
        for pages in list(self.open):
            if pages.full():        # a page on a slow connection loses old events, and never slows the others
                pages.get_nowait()
            pages.put_nowait(event)


feed = LiveFeed()


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.environment == "local":
        migrate()
    await asyncio.to_thread(model.load)
    stop, loop = threading.Event(), asyncio.get_running_loop()

    def on_event(event: dict) -> None:
        with contextlib.suppress(RuntimeError):     # the server is shutting down
            loop.call_soon_threadsafe(feed.send, event)

    threading.Thread(target=broker().listen, args=(on_event, stop), daemon=True).start()
    threading.Thread(target=service.check_totals.run, args=(stop,), daemon=True).start()
    if isinstance(broker(), LocalBroker):
        threading.Thread(target=worker.run, args=(stop,), daemon=True).start()
    yield
    stop.set()
    await asyncio.to_thread(service.check_totals.save)


app = FastAPI(title="ScamTrace API", version=VERSION, lifespan=lifespan,
              description="Check a message for scam signs, report scams, and follow scam campaigns. Send your key in the X-API-Key header for higher limits.")
app.add_middleware(GZipMiddleware, minimum_size=1000)
if settings.allowed_origins:
    app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins.split(","), allow_methods=["*"], allow_headers=["Authorization", "Content-Type", "X-API-Key"])
for part in (checks.router, insights.router, accounts.router):
    app.include_router(part)


@app.middleware("http")
async def protect(request: Request, call_next):
    request_id, started = uuid.uuid4().hex[:12], time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        access.exception("request failed", extra={"fields": {"request_id": request_id, "method": request.method, "path": request.url.path}})
        response = JSONResponse({"detail": f"Something went wrong on our side. Quote this code if you contact us: {request_id}"}, 500)
    taken = round((time.perf_counter() - started) * 1000, 1)
    if request.url.path.startswith("/api/"):
        # The path only: never the message, the address of the visitor or their login.
        access.info("%s %s %s %sms", request.method, request.url.path, response.status_code, taken,
                    extra={"fields": {"request_id": request_id, "method": request.method, "path": request.url.path, "status": response.status_code, "ms": taken}})
    elif request.url.path.startswith("/assets/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"   # file names change with their content
    response.headers["X-Request-ID"] = request_id
    if settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path not in ("/docs", "/redoc"):
        response.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; "
                                                       "connect-src 'self' ws: wss:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
    return response


@app.get("/api/v1/practice", tags=["Practice"])
def practice() -> list[dict]:
    """Eight made-up messages to practise on."""
    return round_of()


@app.get("/api/v1/library", tags=["Practice"])
def scam_library() -> list[dict]:
    """One explained example of each kind of scam."""
    return library()


@app.get("/api/v1/about", tags=["About"])
def about() -> dict:
    """How well the detection model scored when it was last trained."""
    measured = json.loads(model.METRICS_FILE.read_text())
    return {"version": VERSION, "signals": len(BY_ID), "min_reporters": settings.min_reporters, "model": {"public_set": measured["uci_public_set"], "indian_set": measured["indian_patterns"]}}


@app.get("/api/v1/status", tags=["About"])
def status() -> dict:
    """Live health of each part."""
    parts = {}
    for name, probe in (("database", _ping_database), ("queue", broker().ping)):
        started = time.perf_counter()
        try:
            probe()
            parts[name] = {"working": True, "ms": round((time.perf_counter() - started) * 1000, 1)}
        except Exception:
            parts[name] = {"working": False, "ms": None}
    working = all(p["working"] for p in parts.values())
    waiting = broker().waiting() if parts["queue"]["working"] else None
    return {"working": working, "parts": parts, "reports_waiting": waiting, "open_pages": len(feed.open), "uptime_seconds": int(time.time() - STARTED), "version": VERSION}


def _ping_database() -> None:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))


@app.websocket("/ws/live")
async def live(socket: WebSocket) -> None:
    if len(feed.open) >= 2000:
        await socket.close(1013)
        return
    await socket.accept()
    events: asyncio.Queue = asyncio.Queue(maxsize=50)
    feed.open.add(events)

    async def forward() -> None:
        while True:
            await socket.send_json(await events.get())

    task = asyncio.create_task(forward())
    try:
        while True:
            await socket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        task.cancel()
        feed.open.discard(events)


@app.get("/healthz", include_in_schema=False)
def healthy() -> dict:
    return {"status": "ok"}


@app.get("/readyz", include_in_schema=False)
def ready() -> dict:
    try:
        _ping_database()
        broker().ping()
    except Exception:
        raise HTTPException(503, "Database or queue is not reachable.") from None
    return {"status": "ready"}


@app.get("/metrics", include_in_schema=False)
def metrics() -> PlainTextResponse:
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)


site = Path(settings.frontend_dir).resolve()
if (site / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=site / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def website(path: str) -> FileResponse:
        if path.startswith(("api/", "ws/")):
            raise HTTPException(404, "Not found.")
        wanted = (site / path).resolve()
        if path and wanted.is_relative_to(site) and wanted.is_file():
            return FileResponse(wanted)
        return FileResponse(site / "index.html", headers={"Cache-Control": "no-cache"})
