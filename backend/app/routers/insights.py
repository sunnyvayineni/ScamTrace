"""Public campaigns and statistics. Days and hours are in India time."""
import csv
import io
from datetime import UTC, date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import Integer, cast, func, select
from sqlalchemy.orm import Session

from .. import campaigns, schemas
from ..db import get_db, is_sqlite
from ..engine.analyzer import analyze
from ..engine.redact import defang
from ..engine.signals import CATEGORIES, category_words
from ..models import Campaign, DailyCheck, Report, ReportContact, now
from ..queue import broker
from ..service import STATES
from .checks import reason_out

router = APIRouter(prefix="/api/v1", tags=["Campaigns and statistics"])
PUBLIC = (Campaign.published_at.is_not(None), Campaign.review != "dismissed")
INDIA = timezone(timedelta(hours=5, minutes=30))
if is_sqlite:
    LOCAL = func.datetime(Report.created_at, "+330 minutes")
    DAY, HOUR = func.date(LOCAL), cast(func.strftime("%H", LOCAL), Integer)
    WEEKDAY = (cast(func.strftime("%w", LOCAL), Integer) + 6) % 7        # Monday is 0
else:
    LOCAL = func.timezone("Asia/Kolkata", Report.created_at)
    DAY, HOUR = func.to_char(LOCAL, "YYYY-MM-DD"), cast(func.extract("hour", LOCAL), Integer)
    WEEKDAY = cast(func.extract("isodow", LOCAL), Integer) - 1


def day_start(day: date) -> datetime:
    return datetime.combine(day, time(), INDIA).astimezone(UTC)


def fill_days(rows, first: date, days: int) -> list[tuple[str, int]]:
    """Days without reports must show as 0, not disappear from the chart."""
    found = {str(day): count for day, count in rows}
    return [(d, found.get(d, 0)) for d in ((first + timedelta(days=i)).isoformat() for i in range(days))]


def sparks(db: Session, ids: list[str], days: int = 14) -> dict[str, list[int]]:
    first = datetime.now(INDIA).date() - timedelta(days=days - 1)
    rows = db.execute(select(Report.campaign_id, DAY, func.count()).where(Report.campaign_id.in_(ids), Report.created_at >= day_start(first)).group_by(Report.campaign_id, DAY)).all()
    return {id_: [n for _, n in fill_days([(d, n) for c, d, n in rows if c == id_], first, days)] for id_ in ids}


def campaign_out(campaign: Campaign, trend: dict, spark: list[int] | None = None) -> dict:
    return {"id": campaign.id, "category": campaign.category, "category_name": category_words(campaign.category), "sample_text": campaign.sample_text,
            "report_count": campaign.report_count, "reporter_count": campaign.reporter_count, "first_seen": campaign.first_seen,
            "last_seen": campaign.last_seen, "confirmed": campaign.review == "confirmed", "is_demo": campaign.is_demo, "spark": spark or [], **trend}


@router.get("/campaigns", response_model=list[schemas.CampaignOut])
def list_campaigns(category: str | None = None, state: str | None = None, q: str | None = Query(None, max_length=100), sort: str = Query("recent", pattern="^(recent|largest)$"),
                   limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    query = select(Campaign).where(*PUBLIC)
    if category:
        query = query.where(Campaign.category == category)
    if state:
        query = query.where(Campaign.id.in_(select(Report.campaign_id).where(Report.state == state)))
    if q and q.strip():
        query = query.where(Campaign.sample_text.icontains(q.strip(), autoescape=True))
    order = Campaign.last_seen if sort == "recent" else Campaign.reporter_count
    found = db.scalars(query.order_by(order.desc(), Campaign.id).limit(limit).offset(offset)).all()
    ids = [c.id for c in found]
    trends, lines = campaigns.trend(db, ids), sparks(db, ids)
    return [campaign_out(c, trends[c.id], lines[c.id]) for c in found]


@router.get("/campaigns/{campaign_id}", response_model=schemas.CampaignDetail)
def one_campaign(campaign_id: str, db: Session = Depends(get_db)):
    campaign = db.scalar(select(Campaign).where(Campaign.id == campaign_id, *PUBLIC))
    if not campaign:
        raise HTTPException(404, "This campaign is not public or does not exist.")
    mine, first = Report.campaign_id == campaign.id, datetime.now(INDIA).date() - timedelta(days=29)
    daily = db.execute(select(DAY, func.count()).where(mine, Report.created_at >= day_start(first)).group_by(DAY)).all()
    states = db.execute(select(Report.state, func.count()).where(mine, Report.state.is_not(None)).group_by(Report.state).order_by(func.count().desc(), Report.state).limit(8)).all()
    websites = db.execute(select(ReportContact.label, func.count()).join(Report, Report.id == ReportContact.report_id).where(mine, ReportContact.label.is_not(None))
                          .group_by(ReportContact.label).order_by(func.count().desc()).limit(8)).all()
    return {**campaign_out(campaign, campaigns.trend(db, [campaign.id])[campaign.id]), "daily": fill_days(daily, first, 30),
            "states": [tuple(r) for r in states], "websites": [defang(label) for label, _ in websites],
            "reasons": [reason_out(r) for r in analyze(campaign.sample_text).reasons if r.id not in ("model", "link_mismatch")]}


@router.get("/statistics")
def statistics(days: int = Query(30, ge=7, le=180), category: str | None = None, state: str | None = None, db: Session = Depends(get_db)) -> dict:
    """Everything the dashboard needs, for one period, compared with the period just before it."""
    if (category and category not in CATEGORIES) or (state and state not in STATES):
        raise HTTPException(422, "Unknown scam type or state.")
    return broker().cached(f"stats:{days}:{category}:{state}", 60, lambda: _statistics(db, days, category, state))


def _statistics(db: Session, days: int, category: str | None, state: str | None) -> dict:
    first = datetime.now(INDIA).date() - timedelta(days=days - 1)
    before = first - timedelta(days=days)
    start, start_before = day_start(first), day_start(before)
    # "So far today" is compared with the same time of day, otherwise mornings would always look quiet.
    end_before = now() - timedelta(days=days)
    done = Report.status == "done"
    kind = [Report.category == category] if category else []
    place = [Report.state == state] if state else []
    current = [done, Report.created_at >= start]
    previous = [done, Report.created_at >= start_before, Report.created_at < end_before]

    def count(column, *where) -> dict:
        return dict(db.execute(select(column, func.count()).where(*where).group_by(column).order_by(func.count().desc(), column)).all())

    daily = fill_days(count(DAY, *current, *kind, *place).items(), first, days)
    earlier = fill_days(count(DAY, done, Report.created_at >= start_before, Report.created_at < start, *kind, *place).items(), before, days)
    types, types_before = count(Report.category, *current, *place), count(Report.category, *previous, *place)
    states = count(Report.state, *current, *kind, Report.state.is_not(None))
    hours = [[0] * 8 for _ in range(7)]
    for weekday, hour, n in db.execute(select(WEEKDAY, HOUR, func.count()).where(*current, *kind, *place).group_by(WEEKDAY, HOUR)):
        hours[weekday][hour // 3] += n
    checks = dict(db.execute(select(DailyCheck.verdict, func.sum(DailyCheck.total)).where(DailyCheck.day >= first).group_by(DailyCheck.verdict)).all())
    return {
        "days": days, "updated_at": now().isoformat(), "reports": sum(n for _, n in daily),
        "previous_reports": db.scalar(select(func.count()).select_from(Report).where(*previous, *kind, *place)),
        "daily": daily, "previous_daily": [n for _, n in earlier],
        "categories": [{"id": c, "name": category_words(c), "reports": n, "previous": types_before.get(c, 0)} for c, n in types.items()],
        "states": [{"name": s, "reports": n} for s, n in states.items()], "hours": hours,
        "checks": {v: int(checks.get(v, 0)) for v in ("high", "suspicious", "low")},
        "campaigns": db.scalar(select(func.count()).select_from(Campaign).where(*PUBLIC, Campaign.last_seen >= start, *([Campaign.category == category] if category else []))),
        "includes_demo": db.scalar(select(Report.id).where(Report.is_demo, *current).limit(1)) is not None,
    }


@router.get("/statistics/export.csv")
def export(days: int = Query(90, ge=1, le=365), db: Session = Depends(get_db)):
    """Reports per day, type and state, for Excel, Power BI or Python. Contains no message text and no sample data."""
    rows = db.execute(select(DAY, Report.category, func.coalesce(Report.state, "Not given"), Report.channel, func.count(), func.avg(Report.score))
                      .where(Report.created_at >= now() - timedelta(days=days), Report.status == "done", Report.is_demo.is_(False))
                      .group_by(DAY, Report.category, Report.state, Report.channel).order_by(DAY)).all()
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["day", "scam_type", "state", "channel", "reports", "average_score"])
    writer.writerows([*r[:5], round(float(r[5]), 1)] for r in rows)
    return StreamingResponse(iter([buffer.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=scamtrace-reports.csv"})
