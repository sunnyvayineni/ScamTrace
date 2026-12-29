"""Finds messages that are the same scam script with small changes.

Scammers send one script to thousands of people, changing the name, amount or link. We cut
each message into overlapping 5-letter pieces and compare how many pieces two messages share.
Comparing with every past message would get slower every day, so we use MinHash (a short
fingerprint that keeps similarity) and LSH bands (a lookup table that only returns likely
matches). Search time stays nearly flat as the number of campaigns grows.
"""
import hashlib
import re
from datetime import timedelta

import numpy as np
from sqlalchemy import func, select, text, tuple_
from sqlalchemy.orm import Session

from .config import get_settings
from .db import is_sqlite
from .engine.model import mask
from .models import Campaign, CampaignBand, Report, ReportContact, now

HASHES, BANDS = 128, 32                 # 4 numbers per band: finds pairs that are about 45% alike or more
SAME_SCRIPT = 0.55                      # and this decides whether they really are one campaign
_PRIME = (1 << 31) - 1
_rng = np.random.default_rng(20261229)  # fixed, so fingerprints stay comparable for ever
_A = _rng.integers(1, _PRIME, HASHES, dtype=np.uint64)
_B = _rng.integers(0, _PRIME, HASHES, dtype=np.uint64)


def fingerprint(message: str) -> list[int]:
    plain = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", mask(message))).strip()
    pieces = {plain[i:i + 5] for i in range(max(1, len(plain) - 4))}
    values = np.array([int.from_bytes(hashlib.blake2b(p.encode(), digest_size=4).digest()) % _PRIME for p in sorted(pieces)], dtype=np.uint64)
    return ((np.outer(values, _A) + _B) % _PRIME).min(axis=0).astype(int).tolist()


def similarity(a: list[int], b: list[int]) -> float:
    return float(np.mean(np.array(a) == np.array(b)))


def bands(signature: list[int]) -> list[tuple[int, str]]:
    size = HASHES // BANDS
    return [(i, hashlib.blake2b(repr(signature[i * size:(i + 1) * size]).encode(), digest_size=8).hexdigest()) for i in range(BANDS)]


def find_match(db: Session, signature: list[int], *, public_only: bool = False) -> Campaign | None:
    ids = select(CampaignBand.campaign_id).where(tuple_(CampaignBand.band, CampaignBand.bucket).in_(bands(signature))).distinct()
    query = select(Campaign).where(Campaign.id.in_(ids))
    if public_only:
        query = query.where(Campaign.published_at.is_not(None), Campaign.review != "dismissed")
    best, best_score = None, SAME_SCRIPT
    for campaign in db.scalars(query):
        score = similarity(signature, campaign.signature)
        if score >= best_score:
            best, best_score = campaign, score
    return best


def assign(db: Session, report: Report) -> tuple[Campaign, bool]:
    """Put a report into its campaign. Returns (campaign, True if it just became public)."""
    if not is_sqlite:
        # Two workers must not create the same campaign at the same moment.
        db.execute(text("SELECT pg_advisory_xact_lock(727001)"))
    campaign = find_match(db, report.signature)
    if campaign is None:
        campaign = Campaign(category=report.category, sample_text=report.text, signature=report.signature, is_demo=report.is_demo,
                            first_seen=report.created_at, last_seen=report.created_at)
        db.add(campaign)
        db.flush()
        db.add_all(CampaignBand(band=b, bucket=h, campaign_id=campaign.id) for b, h in bands(report.signature))
    report.campaign_id = campaign.id
    report.status = "done"
    db.flush()
    campaign.report_count, campaign.reporter_count = db.execute(
        select(func.count(), func.count(Report.reporter.distinct())).where(Report.campaign_id == campaign.id)).one()
    campaign.last_seen = max(campaign.last_seen, report.created_at)
    campaign.first_seen = min(campaign.first_seen, report.created_at)
    newly_public = False
    if campaign.published_at is None and campaign.review != "dismissed" and campaign.reporter_count >= get_settings().min_reporters:
        campaign.published_at = report.created_at if report.is_demo else now()
        newly_public = True
    return campaign, newly_public


def contact_reporters(db: Session, codes: list[str]) -> int:
    """How many different people reported any one of these contacts (the highest count)."""
    if not codes:
        return 0
    counts = db.scalars(
        select(func.count(Report.reporter.distinct())).select_from(ReportContact).join(Report, Report.id == ReportContact.report_id)
        .outerjoin(Campaign, Campaign.id == Report.campaign_id)
        .where(ReportContact.code.in_(codes), func.coalesce(Campaign.review, "pending") != "dismissed")
        .group_by(ReportContact.code)).all()
    return max(counts, default=0)


def trend(db: Session, ids: list[str]) -> dict[str, dict]:
    """Reports in the last day, and whether that is clearly above the campaign's usual level."""
    moment = now()
    recent = dict(db.execute(select(Report.campaign_id, func.count()).where(Report.campaign_id.in_(ids), Report.created_at >= moment - timedelta(days=1)).group_by(Report.campaign_id)).all())
    before = dict(db.execute(select(Report.campaign_id, func.count()).where(Report.campaign_id.in_(ids), Report.created_at < moment - timedelta(days=1), Report.created_at >= moment - timedelta(days=8)).group_by(Report.campaign_id)).all())
    result = {}
    for id_ in ids:
        today, usual = recent.get(id_, 0), before.get(id_, 0) / 7
        result[id_] = {"last_day": today, "rising": today >= 3 and today >= 2 * usual}
    return result
