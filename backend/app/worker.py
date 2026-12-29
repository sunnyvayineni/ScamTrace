"""Processes reports. Run as its own program in production: python -m app.worker"""
import logging
import signal
import threading

from .queue import broker
from .service import process_report, sweep

log = logging.getLogger("scamtrace.worker")


def run(stop: threading.Event) -> None:
    def sweeper() -> None:
        while not stop.wait(60):
            try:
                if count := sweep():
                    log.info("queued %s waiting reports again", count)
            except Exception:
                log.exception("sweep failed")

    threading.Thread(target=sweeper, daemon=True).start()
    broker().consume(process_report, stop)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    stop_event = threading.Event()
    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, lambda *_: stop_event.set())
    log.info("worker started")
    run(stop_event)
