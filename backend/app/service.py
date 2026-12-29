"""The main actions, shared by the website, the public API and the Telegram bot."""
import logging
import threading
from collections import Counter as Tally
from datetime import timedelta

import httpx
from prometheus_client import Counter, Histogram
from sqlalchemy import select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from . import campaigns
from .config import get_settings
from .db import is_sqlite, session_scope
from .engine.analyzer import Result, analyze
from .engine.links import Entities, find
from .engine.redact import redact
from .engine.signals import CATEGORIES
from .engine.text import clean
from .models import Campaign, DailyCheck, Report, ReportContact, TelegramSubscriber, now
from .queue import broker
from .security import one_way

log = logging.getLogger("scamtrace")
CHECKS = Counter("scamtrace_checks_total", "Messages checked", ["verdict", "channel"])
CHECK_SECONDS = Histogram("scamtrace_check_seconds", "Time to check one message", buckets=(.005, .01, .025, .05, .1, .25, .5, 1))
REPORTS = Counter("scamtrace_reports_total", "Reports processed", ["category"])

STATES = ("Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
          "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
          "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal", "Andaman and Nicobar Islands", "Chandigarh",
          "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry")


def contacts_of(found: Entities) -> list[tuple[str, str, str | None]]:
    """(kind, one-way code, readable label for websites only). Official websites are never listed."""
    items = {("phone", value): None for value, _, _ in found.phones if not value.startswith("1800")}
    items |= {("upi", value): None for value, _, _ in found.upis}
    items |= {("domain", x.domain): x.domain for x in found.links if not x.official and not {"shortened", "chat_link", "free_host"} & set(x.flags)}
    return [(kind, one_way(kind, value), label) for (kind, value), label in items.items()]


class CheckTotals:
    """Counts checks in memory and saves them every few seconds.

    Saving on every check made all requests wait for one database row. A crash can lose a few
    seconds of totals, which is fine for a statistic. Reports are never handled this way.
    """

    def __init__(self) -> None:
        self._counts: Tally[tuple] = Tally()
        self._lock = threading.Lock()

    def add(self, result: Result) -> None:
        with self._lock:
            self._counts[(now().date(), result.verdict, result.category or "none")] += 1

    def save(self) -> None:
        with self._lock:
            counts, self._counts = self._counts, Tally()
        if not counts:
            return
        insert = (sqlite if is_sqlite else postgresql).insert(DailyCheck)
        try:
            with session_scope() as db:
                for (day, verdict, category), total in sorted(counts.items()):   # same order everywhere, so two servers cannot deadlock
                    db.execute(insert.values(day=day, verdict=verdict, category=category, total=total)
                               .on_conflict_do_update(index_elements=["day", "verdict", "category"], set_={"total": DailyCheck.total + total}))
        except Exception:
            with self._lock:
                self._counts.update(counts)
            raise

    def run(self, stop: threading.Event) -> None:
        while not stop.wait(3):
            try:
                self.save()
            except Exception:
                log.exception("could not save check totals, will try again")


check_totals = CheckTotals()


def check(db: Session, message: str, channel: str) -> tuple[Result, Campaign | None]:
    with CHECK_SECONDS.time():
        contacts = [code for _, code, _ in contacts_of(find(clean(message).text))]
        campaign = campaigns.find_match(db, campaigns.fingerprint(message), public_only=True) if len(message.split()) >= 4 else None
        reporters = campaigns.contact_reporters(db, contacts)
        # Below the public limit we stay silent: one angry person must not be able to brand a number.
        reporters = reporters if reporters >= get_settings().min_reporters else 0
        result = analyze(message, campaign_reports=campaign.reporter_count if campaign else 0, contact_reports=reporters)
    CHECKS.labels(result.verdict, channel).inc()
    check_totals.add(result)
    return result, campaign


def submit_report(db: Session, message: str, channel: str, reporter: str, state: str | None = None) -> Report:
    result = analyze(message)
    report = Report(text=redact(message), signature=campaigns.fingerprint(message), category=result.category or "other", score=result.score,
                    channel=channel, state=state, reporter=reporter)
    report.contacts = [ReportContact(kind=kind, code=code, label=label) for kind, code, label in contacts_of(result.entities)]
    db.add(report)
    db.commit()
    try:
        broker().enqueue(report.id)
    except Exception:
        log.exception("queue is unavailable; report %s will be picked up by the sweep", report.id)
    return report


def process_report(report_id: str) -> None:
    """Runs in the worker. Safe to run twice for the same report."""
    with session_scope() as db:
        report = db.scalar(select(Report).where(Report.id == report_id).with_for_update())
        if report is None or report.status == "done":
            return
        campaign, newly_public = campaigns.assign(db, report)
        event = {"type": "report", "category": report.category, "state": report.state, "at": now().isoformat()}
        is_public = campaign.published_at is not None and campaign.review != "dismissed"
        if is_public:
            event |= {"campaign_id": campaign.id, "reporters": campaign.reporter_count}
        announcement = (campaign.id, campaign.category, campaign.sample_text, campaign.reporter_count) if newly_public else None
        category = report.category
    # Only after the database has saved it, so nobody is told about something that failed.
    REPORTS.labels(category).inc()
    broker().data_changed()
    broker().publish(event)
    if announcement:
        broker().publish({"type": "campaign", "campaign_id": announcement[0], "category": announcement[1], "reporters": announcement[3], "at": now().isoformat()})
        announce(*announcement)


def sweep() -> int:
    """Queue again any report that was saved but never processed (for example, Redis was down)."""
    with session_scope() as db:
        stuck = db.scalars(select(Report.id).where(Report.status == "queued", Report.created_at < now() - timedelta(seconds=60)).limit(500)).all()
    for report_id in stuck:
        broker().enqueue(report_id)
    return len(stuck)


def announce(campaign_id: str, category: str, sample: str, reporters: int) -> None:
    settings = get_settings()
    if not settings.telegram_bot_token:
        return
    with session_scope() as db:
        chats = db.scalars(select(TelegramSubscriber.chat_id)).all()
    english, hindi = CATEGORIES[category]
    body = (f"⚠️ New scam going around: {english}\n{hindi}\n\nReported by {reporters} people. It looks like this:\n\n{sample[:500]}\n\n"
            f"Details: {settings.public_url}/campaigns/{campaign_id}\nSend /stop to end these alerts.")
    results: Tally[str] = Tally()
    with httpx.Client(timeout=10) as client:
        for chat in chats:
            try:
                response = client.post(f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage", json={"chat_id": chat, "text": body, "disable_web_page_preview": True})
                results["sent" if response.is_success else "failed"] += 1
            except httpx.HTTPError:
                results["failed"] += 1
    log.info("alert for campaign %s: %s", campaign_id, dict(results))
