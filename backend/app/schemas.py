from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints

Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=4000)]
Language = Literal["en", "hi", "te", "ta"]
Words = dict[Language, str]


class CheckIn(BaseModel):
    text: Message


class ReasonOut(BaseModel):
    id: str
    weight: float
    title: Words
    why: Words
    spans: list[tuple[int, int]] = Field(description="Start and end positions in the text you sent")


class CheckOut(BaseModel):
    score: int = Field(description="0 to 100. Higher is more dangerous.")
    verdict: Literal["high", "suspicious", "low"] = Field(description="'low' means no known signs were found. It never means 'safe'.")
    category: str | None
    category_name: Words | None
    reasons: list[ReasonOut]
    advice: dict[Language, list[str]]
    limited_language: bool = Field(description="True for languages we have few examples of, so a clear result means less")
    caution: Words | None = Field(description="Set when nothing was found but the message still asks for money, a code or a click")
    campaign_id: str | None
    model_probability: float


class BatchIn(BaseModel):
    texts: list[Message] = Field(min_length=1, max_length=50)


class FeedbackIn(BaseModel):
    text: Message
    correct: bool
    share_text: bool = Field(False, description="Keep the message, with personal details removed, to improve detection")


class ReportIn(BaseModel):
    text: Message
    state: str | None = Field(None, max_length=40)


class ReportOut(BaseModel):
    id: str
    status: str
    campaign_id: str | None = None


class CampaignOut(BaseModel):
    id: str
    category: str
    category_name: Words
    sample_text: str
    report_count: int
    reporter_count: int
    first_seen: datetime
    last_seen: datetime
    last_day: int
    rising: bool
    confirmed: bool
    is_demo: bool
    spark: list[int] = Field([], description="Reports per day for the last 14 days")


class CampaignDetail(CampaignOut):
    daily: list[tuple[str, int]]
    states: list[tuple[str, int]]
    websites: list[str]
    reasons: list[ReasonOut]


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=200)


class PasswordIn(BaseModel):
    current: str = Field(max_length=200)
    new: str = Field(min_length=10, max_length=200)


class DeleteIn(BaseModel):
    password: str = Field(max_length=200)


class Session_(BaseModel):
    token: str
    email: str
    role: str


class Me(BaseModel):
    email: str
    role: str


class KeyIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class KeyOut(BaseModel):
    id: str
    name: str
    prefix: str
    calls: int
    created_at: datetime
    last_used_at: datetime | None


class NewKey(KeyOut):
    key: str = Field(description="Shown once. Store it somewhere safe.")


class ReviewIn(BaseModel):
    decision: Literal["confirmed", "dismissed"]
    category: str | None = None
