import os
import tempfile

# Tests use their own empty database. CI also runs them on PostgreSQL and Redis.
_folder = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{_folder}/test.db")
os.environ["REDIS_URL"] = os.environ.get("TEST_REDIS_URL", "")
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-123456"
os.environ["TELEGRAM_BOT_TOKEN"] = ""
os.environ["TRUST_PROXY"] = "true"      # lets tests act as different people
os.environ["LOGINS_PER_MINUTE"] = "1000"

import threading
import time

import pytest
from fastapi.testclient import TestClient

from app import worker
from app.db import Base, engine
from app.main import app
from app.queue import RedisBroker, broker


@pytest.fixture(scope="session")
def client():
    if isinstance(broker(), RedisBroker):
        broker().redis.flushdb()
    Base.metadata.drop_all(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
    stop = threading.Event()
    with TestClient(app) as test_client:
        if isinstance(broker(), RedisBroker):
            threading.Thread(target=worker.run, args=(stop,), daemon=True).start()
        yield test_client
        stop.set()


def person(number: int) -> dict:
    return {"X-Forwarded-For": f"10.1.{number // 250}.{number % 250}"}


def wait_for(condition, seconds: float = 8):
    deadline = time.time() + seconds
    while time.time() < deadline:
        if value := condition():
            return value
        time.sleep(0.05)
    raise AssertionError("timed out")
