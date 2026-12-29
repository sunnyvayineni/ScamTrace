from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import schemas, service
from ..config import get_settings
from ..db import get_db
from ..engine.analyzer import analyze
from ..engine.redact import redact
from ..models import ApiKey, Campaign, Feedback, Report, User
from ..queue import broker
from ..security import api_key, client_address, one_way, optional_user

router = APIRouter(prefix="/api/v1", tags=["Check and report"])
settings = get_settings()


def limit(key: str, amount: int, seconds: int) -> None:
    if not broker().allow(key, amount, seconds):
        raise HTTPException(429, "Too many requests. Please wait a little and try again.", headers={"Retry-After": str(min(seconds, 60))})


def reason_out(reason) -> schemas.ReasonOut:
    return schemas.ReasonOut(id=reason.id, weight=reason.weight, title=reason.title, why=reason.why, spans=reason.spans)


@router.post("/check", response_model=schemas.CheckOut)
def check(body: schemas.CheckIn, request: Request, key: ApiKey | None = Depends(api_key), db: Session = Depends(get_db)):
    """Check one message. The message is not saved."""
    if key:
        limit(f"key:{key.id}", settings.api_calls_per_minute, 60)
    else:
        limit(f"check:{client_address(request)}", settings.checks_per_minute, 60)
    return check_out(*service.check(db, body.text, "api" if key else "web"))


@router.post("/check/batch", response_model=list[schemas.CheckOut])
def check_batch(body: schemas.BatchIn, key: ApiKey | None = Depends(api_key), db: Session = Depends(get_db)):
    """Check up to 50 messages at once. Needs an API key. Each message counts towards your limit."""
    if not key:
        raise HTTPException(401, "Batch checks need an API key.")
    for _ in body.texts:
        limit(f"key:{key.id}", settings.api_calls_per_minute, 60)
    return [check_out(*service.check(db, message, "api")) for message in body.texts]


@router.post("/feedback", status_code=204)
def feedback(body: schemas.FeedbackIn, request: Request, db: Session = Depends(get_db)):
    """Say whether a verdict was right."""
    limit(f"feedback:{client_address(request)}", 20, 3600)
    result = analyze(body.text)
    db.add(Feedback(verdict=result.verdict, score=result.score, correct=body.correct, text=redact(body.text) if body.share_text else None))
    db.commit()


def check_out(result, campaign) -> schemas.CheckOut:
    return schemas.CheckOut(score=result.score, verdict=result.verdict, category=result.category, category_name=result.category_name,
                            reasons=[reason_out(r) for r in result.reasons], advice=result.advice, caution=result.caution, limited_language=result.limited_language,
                            campaign_id=campaign.id if campaign else None, model_probability=result.model_probability)


@router.post("/reports", response_model=schemas.ReportOut, status_code=202)
def report(body: schemas.ReportIn, request: Request, key: ApiKey | None = Depends(api_key), user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    """Report a scam message. Personal details are removed before it is saved."""
    if body.state and body.state not in service.STATES:
        raise HTTPException(422, "Choose a state from the list.")
    address = client_address(request)
    # An API key counts as one reporter: one integration cannot publish a campaign alone.
    who = f"key:{key.user_id}" if key else f"user:{user.id}" if user else f"address:{address}"
    limit(f"report:{who}", settings.reports_per_hour, 3600)
    saved = service.submit_report(db, body.text, "api" if key else "web", one_way("reporter", who), body.state)
    return schemas.ReportOut(id=saved.id, status=saved.status)


@router.get("/reports/{report_id}", response_model=schemas.ReportOut)
def report_status(report_id: str, db: Session = Depends(get_db)):
    found = db.get(Report, report_id)
    if not found:
        raise HTTPException(404, "Report not found.")
    campaign = db.get(Campaign, found.campaign_id) if found.campaign_id else None
    public = campaign and campaign.published_at and campaign.review != "dismissed"
    return schemas.ReportOut(id=found.id, status=found.status, campaign_id=campaign.id if public else None)


@router.get("/states", response_model=list[str])
def states():
    return service.STATES
