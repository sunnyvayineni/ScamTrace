import uuid
from datetime import UTC, date, datetime

from sqlalchemy import JSON, BigInteger, Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, TypeDecorator, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return uuid.uuid4().hex


class UTCDateTime(TypeDecorator):
    """Always gives back times with a time zone (SQLite forgets it)."""
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):
        return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(12), default="member")   # member | moderator
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")   # raising it logs out every device
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=now)


class ApiKey(Base):
    __tablename__ = "api_keys"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(60))
    prefix: Mapped[str] = mapped_column(String(12))
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)    # the key itself is never stored
    calls: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime)


class KeyUsage(Base):
    """Calls per API key per day, for the usage chart."""
    __tablename__ = "key_usage"
    key_id: Mapped[str] = mapped_column(ForeignKey("api_keys.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    calls: Mapped[int] = mapped_column(Integer, default=0)


class Feedback(Base):
    """People telling us whether a verdict was right. The message is kept only if they agree, with personal details removed."""
    __tablename__ = "feedback"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    verdict: Mapped[str] = mapped_column(String(12))
    score: Mapped[int] = mapped_column(Integer)
    correct: Mapped[bool] = mapped_column(Boolean, index=True)
    text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=now, index=True)


class AuditEntry(Base):
    """Who decided what. Entries are only ever added."""
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    at: Mapped[datetime] = mapped_column(UTCDateTime, default=now)
    actor: Mapped[str] = mapped_column(String(254))
    action: Mapped[str] = mapped_column(String(40))
    target: Mapped[str] = mapped_column(String(64), index=True)
    note: Mapped[str | None] = mapped_column(String(200))


class Campaign(Base):
    """One scam script, sent to many people."""
    __tablename__ = "campaigns"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    category: Mapped[str] = mapped_column(String(20), index=True)
    review: Mapped[str] = mapped_column(String(12), default="pending")  # pending | confirmed | dismissed
    sample_text: Mapped[str] = mapped_column(Text)                      # personal details already removed
    signature: Mapped[list[int]] = mapped_column(JSON)
    report_count: Mapped[int] = mapped_column(Integer, default=0)
    reporter_count: Mapped[int] = mapped_column(Integer, default=0)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)
    first_seen: Mapped[datetime] = mapped_column(UTCDateTime, default=now)
    last_seen: Mapped[datetime] = mapped_column(UTCDateTime, default=now, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class CampaignBand(Base):
    """Index that finds similar campaigns without comparing against every one of them."""
    __tablename__ = "campaign_bands"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    band: Mapped[int] = mapped_column(Integer)
    bucket: Mapped[str] = mapped_column(String(16))
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id", ondelete="CASCADE"), index=True)
    __table_args__ = (UniqueConstraint("band", "bucket", "campaign_id"), Index("ix_band_bucket", "band", "bucket"))


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    status: Mapped[str] = mapped_column(String(12), default="queued", index=True)  # queued | done | failed
    text: Mapped[str] = mapped_column(Text)                             # personal details already removed
    signature: Mapped[list[int]] = mapped_column(JSON)
    category: Mapped[str] = mapped_column(String(20))
    score: Mapped[int] = mapped_column(Integer)
    channel: Mapped[str] = mapped_column(String(12))                    # web | telegram | api
    state: Mapped[str | None] = mapped_column(String(40))
    reporter: Mapped[str] = mapped_column(String(64))                   # one-way code, cannot be turned back into a person
    campaign_id: Mapped[str | None] = mapped_column(ForeignKey("campaigns.id", ondelete="SET NULL"), index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=now, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    contacts: Mapped[list["ReportContact"]] = relationship(cascade="all, delete-orphan")


class ReportContact(Base):
    """A phone number, UPI ID or website seen in a report.

    Phone numbers and UPI IDs are kept only as one-way codes, so this table can answer
    "has this number been reported?" but can never be used to list people's numbers.
    """
    __tablename__ = "report_contacts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_id: Mapped[str] = mapped_column(ForeignKey("reports.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(8))                        # phone | upi | domain
    code: Mapped[str] = mapped_column(String(64), index=True)
    label: Mapped[str | None] = mapped_column(String(253))              # filled for websites only


class DailyCheck(Base):
    """Counts of checks per day. The checked messages themselves are never saved."""
    __tablename__ = "daily_checks"
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    verdict: Mapped[str] = mapped_column(String(12), primary_key=True)
    category: Mapped[str] = mapped_column(String(20), primary_key=True, default="none")
    total: Mapped[int] = mapped_column(Integer, default=0)


class TelegramSubscriber(Base):
    __tablename__ = "telegram_subscribers"
    chat_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=now)
