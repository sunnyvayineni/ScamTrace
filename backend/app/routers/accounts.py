"""Accounts, API keys and moderation."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import campaigns, schemas
from ..config import get_settings
from ..db import get_db
from ..engine.signals import CATEGORIES
from ..models import ApiKey, AuditEntry, Campaign, Feedback, KeyUsage, User, now
from ..queue import broker
from ..security import DUMMY_HASH, client_address, current_user, hash_password, make_token, moderator, new_api_key, verify_password
from .checks import limit
from .insights import campaign_out

router = APIRouter(prefix="/api/v1", tags=["Accounts"])


def session_for(user: User) -> dict:
    return {"token": make_token(user), "email": user.email, "role": user.role}


@router.post("/auth/register", response_model=schemas.Session_, status_code=201)
def register(body: schemas.Credentials, request: Request, db: Session = Depends(get_db)):
    limit(f"login:{client_address(request)}", get_settings().logins_per_minute, 60)
    user = User(email=body.email.lower(), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists. Log in instead.") from None
    return session_for(user)


@router.post("/auth/login", response_model=schemas.Session_)
def login(body: schemas.Credentials, request: Request, db: Session = Depends(get_db)):
    limit(f"login:{client_address(request)}", get_settings().logins_per_minute, 60)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    correct = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if not user or not correct:
        raise HTTPException(401, "The email or password is not correct.")
    return session_for(user)


@router.get("/auth/me", response_model=schemas.Me)
def me(user: User = Depends(current_user)):
    return {"email": user.email, "role": user.role}


@router.post("/auth/password", response_model=schemas.Session_)
def change_password(body: schemas.PasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Changes the password and logs out every other device."""
    limit(f"password:{user.id}", 5, 300)
    if not verify_password(body.current, user.password_hash):
        raise HTTPException(403, "Your current password is not correct.")
    user.password_hash = hash_password(body.new)
    user.token_version += 1
    db.commit()
    return session_for(user)


@router.delete("/auth/me", status_code=204)
def delete_account(body: schemas.DeleteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Deletes the account and its API keys. Reports stay, because nothing in them points to a person."""
    limit(f"password:{user.id}", 5, 300)
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(403, "The password is not correct.")
    db.delete(user)
    db.commit()


@router.get("/keys/usage", tags=["API keys"])
def key_usage(user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[tuple[str, int]]:
    """Calls per day over the last 30 days, all your keys together."""
    since = now().date() - timedelta(days=29)
    rows = dict(db.execute(select(KeyUsage.day, func.sum(KeyUsage.calls)).join(ApiKey, ApiKey.id == KeyUsage.key_id)
                           .where(ApiKey.user_id == user.id, KeyUsage.day >= since).group_by(KeyUsage.day)).all())
    return [((since + timedelta(days=i)).isoformat(), int(rows.get(since + timedelta(days=i), 0))) for i in range(30)]


@router.get("/keys", response_model=list[schemas.KeyOut], tags=["API keys"])
def list_keys(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(ApiKey).where(ApiKey.user_id == user.id, ApiKey.revoked_at.is_(None)).order_by(ApiKey.created_at.desc())).all()


@router.post("/keys", response_model=schemas.NewKey, status_code=201, tags=["API keys"])
def create_key(body: schemas.KeyIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if len(list_keys(user, db)) >= 5:
        raise HTTPException(409, "You can have 5 keys. Delete one you no longer use.")
    secret, prefix, digest = new_api_key()
    key = ApiKey(user_id=user.id, name=body.name, prefix=prefix, key_hash=digest)
    db.add(key)
    db.commit()
    return {"id": key.id, "name": key.name, "prefix": key.prefix, "calls": key.calls, "created_at": key.created_at, "last_used_at": None, "key": secret}


@router.delete("/keys/{key_id}", status_code=204, tags=["API keys"])
def delete_key(key_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    key = db.scalar(select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id, ApiKey.revoked_at.is_(None)))
    if not key:
        raise HTTPException(404, "Key not found.")
    key.revoked_at = now()
    db.commit()


@router.get("/moderation/queue", tags=["Moderation"], dependencies=[Depends(moderator)])
def review_queue(db: Session = Depends(get_db)) -> list[dict]:
    found = db.scalars(select(Campaign).where(Campaign.review == "pending").order_by(Campaign.reporter_count.desc(), Campaign.last_seen.desc()).limit(50)).all()
    trends = campaigns.trend(db, [c.id for c in found])
    return [{**campaign_out(c, trends[c.id]), "public": c.published_at is not None} for c in found]


@router.post("/moderation/campaigns/{campaign_id}", status_code=204, tags=["Moderation"])
def review(campaign_id: str, body: schemas.ReviewIn, user: User = Depends(moderator), db: Session = Depends(get_db)):
    campaign = db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(404, "Campaign not found.")
    if body.category:
        if body.category not in CATEGORIES:
            raise HTTPException(422, "Unknown scam type.")
        campaign.category = body.category
    campaign.review = body.decision
    if body.decision == "confirmed" and campaign.published_at is None:
        campaign.published_at = now()
    db.add(AuditEntry(actor=user.email, action=body.decision, target=campaign.id, note=campaign.sample_text[:200]))
    db.commit()
    broker().data_changed()


@router.get("/moderation/history", tags=["Moderation"], dependencies=[Depends(moderator)])
def history(db: Session = Depends(get_db)) -> list[dict]:
    return [{"at": e.at, "actor": e.actor, "action": e.action, "target": e.target, "note": e.note}
            for e in db.scalars(select(AuditEntry).order_by(AuditEntry.id.desc()).limit(50))]


@router.get("/moderation/feedback", tags=["Moderation"], dependencies=[Depends(moderator)])
def wrong_verdicts(db: Session = Depends(get_db)) -> list[dict]:
    """Messages people said we got wrong and agreed to share."""
    found = db.scalars(select(Feedback).where(Feedback.correct.is_(False), Feedback.text.is_not(None)).order_by(Feedback.created_at.desc()).limit(50))
    return [{"id": f.id, "verdict": f.verdict, "score": f.score, "text": f.text, "at": f.created_at} for f in found]
