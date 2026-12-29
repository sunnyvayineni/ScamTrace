"""Turns a message into a verdict, with a reason for every point."""
import re
from dataclasses import dataclass, field

from . import model
from .links import BRANDS, Entities, find
from .redact import defang
from .signals import CATEGORY_HINTS, NEGATION, NEGATION_AFTER, OTHER, SECRET, SIGNALS, advice_words, category_words, words
from .text import clean

HIGH, SUSPICIOUS = 70, 35
MODEL_SHOWN_AT = 0.7
# Chosen by cross-validation: at 0.8 the model alone finds about 7 in 10 scams and wrongly
# flags about 1 in 25 genuine messages. Good enough for "be careful", not for "scam".
MODEL_WARNS_AT = 0.8
# These show up in honest messages too ("sale ends tonight, tap here"), so alone they cannot raise an alarm.
SOFT = {"urgency", "click_push", "link_not_encrypted", "link_chat_link", "link_risky_ending", "link_shortened"}


# The safety net. New scams will get past the signs above, so a "nothing found" answer still
# points out when the message wants something from you.
ASKS_MONEY = re.compile(r"\b(?:send|pay|transfer|deposit|give back|return|recharge|bhej\w*|dedo|de do|de dena|fees?|charge|penalty|prepaid|kit)\b[^\n]{0,60}(?:₹|rs\.?|\d{3,}|\d,\d{3}|\d+ ?(?:k|hazar|hazaar|lakh)\b|\bfirst\b|\badvance\b)|(?:₹|rs\.?\s?\d|\d{3,}|\d,\d{3})[^\n]{0,40}\b(?:send|pay|transfer|deposit|bhej\w*|give back|return|only|to begin|to start)\b|\b(?:small fee|gift cards?|bank details)\b|\bor (?:else )?everything\b|(?:रुपये|पैसे)[^।\n]{0,40}(?:भेज|जमा|दे|वापस)", re.I)
ASKS_CODE = re.compile(rf"\b(?:tell|send|share|give|keep|read|accept|approve)\b[^.!?\n]{{0,40}}(?:{SECRET}|\bcode\b|\brequest\b|\bdigits\b|\bexpiry\b|\bwithin \d+)", re.I)
CAUTIONS = {
    "money": ("This message asks for money. Before paying, call the person or company on a number you already had.",
              "यह संदेश पैसे मांग रहा है। पैसे देने से पहले उस व्यक्ति या कंपनी को अपने पास पहले से मौजूद नंबर पर कॉल करें।"),
    "code": ("This message is about a code or a request to approve. Do not share or approve anything you did not start yourself.",
             "यह संदेश किसी कोड या अनुरोध के बारे में है। जो काम आपने खुद शुरू नहीं किया, उसका कोड न दें और अनुरोध स्वीकार न करें।"),
    "link": ("We do not recognise this website. Do not enter card, bank or login details on it.",
             "हम इस वेबसाइट को नहीं पहचानते। इस पर कार्ड, बैंक या लॉगिन की जानकारी न डालें।"),
}


def caution_for(text: str, found: Entities) -> dict[str, str] | None:
    if ASKS_CODE.search(text) and not NEGATION.search(text[:ASKS_CODE.search(text).start()][-60:]):
        return words("cautions", "code", CAUTIONS["code"])
    if found.upis or ASKS_MONEY.search(text):
        return words("cautions", "money", CAUTIONS["money"])
    if any(not x.official for x in found.links):
        return words("cautions", "link", CAUTIONS["link"])
    return None


@dataclass
class Reason:
    id: str
    weight: float
    title: dict[str, str]
    why: dict[str, str]
    spans: list[tuple[int, int]] = field(default_factory=list)


@dataclass
class Result:
    score: int
    verdict: str            # high | suspicious | low
    category: str | None
    category_name: dict[str, str] | None
    reasons: list[Reason]
    advice: dict[str, list[str]]
    model_probability: float
    entities: Entities
    caution: dict[str, str] | None = None      # only when the verdict is "low"
    limited_language: bool = False


def limited_language(text: str) -> bool:
    """True when most letters belong to a script we have few examples of."""
    letters = [c for c in text if c.isalpha()]
    known = sum(c < "\u0250" or "\u0900" <= c <= "\u097f" for c in letters)
    return len(letters) >= 8 and known / len(letters) < 0.6


def _other(id_: str, spans=(), weight: float | None = None, **values) -> Reason:
    default, _, title, why = OTHER[id_]
    return Reason(id_, default if weight is None else weight, words("titles", id_, title, **values), words("whys", id_, why, **values), list(spans))


def _mentioned_brand(text: str) -> str | None:
    for brand, (names, _) in BRANDS.items():
        for word in (*names, brand.lower()):
            if len(word) >= 3 and re.search(rf"(?<![\w@./-]){re.escape(word)}(?![\w@-]|\.[a-z])", text):
                return brand
    return None


def analyze(message: str, *, campaign_reports: int = 0, contact_reports: int = 0) -> Result:
    cleaned = clean(message)
    text = cleaned.text
    found = find(text)
    reasons: list[Reason] = []
    votes: dict[str, float] = {}
    link_spans = [(x.start, x.end) for x in found.links]

    for signal in SIGNALS:
        spans = []
        for pattern in signal.patterns:
            for match in pattern.finditer(text):
                start, end = match.span()
                if signal.skip_if_negated and (NEGATION.search(text[max(0, start - 60):start]) or NEGATION_AFTER.search(text[end:end + 45])
                                               or NEGATION.search(text[start:end])):
                    continue
                if signal.id == "secrecy" and re.search(SECRET, text[max(0, start - 40):end + 40]):
                    continue        # "do not tell anyone your OTP" is good advice; "do not tell anyone" is not
                if signal.id == "disconnection" and re.search(r"\b(?:maintenance|scheduled|(?:our|your|the|this) (?:area|street|society|building)|repair work)\b", text):
                    continue        # an ordinary notice about a planned power cut
                if signal.id == "account_threat" and re.search(r"\bbranch\b", text[start:end]):
                    continue        # "the bank branch will be closed on Saturday"
                if signal.id == "app_file" and any(a <= start and end <= b for a, b in link_spans) and ".apk" not in text[start:end]:
                    continue
                spans.append(cleaned.span(start, end))
        if spans:
            reasons.append(Reason(signal.id, signal.weight, words("titles", signal.id, signal.title), words("whys", signal.id, signal.why), _merge(spans)))
            if signal.category:
                votes[signal.category] = votes.get(signal.category, 0) + signal.weight

    brand_in_text = _mentioned_brand(text)
    flagged: dict[str, Reason] = {}
    for link in found.links:
        where = cleaned.span(link.start, link.end)
        shown = defang(link.host)
        if link.lookalike:
            flagged.setdefault("link_lookalike", _other("link_lookalike", [where], brand=link.lookalike, domain=shown))
        elif brand_in_text and not link.official and not {"chat_link", "shortened"} & set(link.flags):
            flagged.setdefault("link_mismatch", _other("link_mismatch", [where], brand=brand_in_text, domain=shown))
        for flag in link.flags:
            key = f"link_{flag}"
            if key in OTHER:
                flagged.setdefault(key, _other(key, [where], domain=shown))
    reasons += flagged.values()

    if cleaned.disguised:
        reasons.append(_other("disguised_words", cleaned.disguised))
    if contact_reports and not campaign_reports:      # a matching campaign already says this, more strongly
        where = [cleaned.span(s, e) for _, s, e in found.phones + found.upis] + [cleaned.span(x.start, x.end) for x in found.links if not x.official]
        reasons.append(_other("reported_contact", where, count=contact_reports))
    if campaign_reports:
        reasons.append(_other("known_campaign", count=campaign_reports))

    probability = model.probability(message) if text.strip() else 0.0
    if probability >= MODEL_SHOWN_AT and len(text.split()) >= 4:
        reasons.append(_other("model", weight=round(0.4 * (probability - 0.4) / 0.6, 3)))

    score = _combine(reasons, model_may_warn=probability >= MODEL_WARNS_AT)
    verdict = "high" if score >= HIGH else "suspicious" if score >= SUSPICIOUS else "low"
    category = max(votes, key=votes.get) if votes else next((c for c, hint in CATEGORY_HINTS if re.search(hint, text)), "other")
    if verdict == "low":
        category = None
    reasons.sort(key=lambda r: -r.weight)
    return Result(score, verdict, category, category_words(category) if category else None, reasons,
                  advice_words(verdict), round(probability, 3), found, caution_for(text, found) if verdict == "low" else None, limited_language(text))


def _combine(reasons: list[Reason], model_may_warn: bool = False) -> int:
    """Each sign removes part of the remaining doubt: 1 - (1-a)(1-b)(1-c)...

    Two medium signs together count for more than either alone, and the score can approach
    100 but never pass it.
    """
    doubt = 1.0
    for reason in reasons:
        doubt *= 1 - reason.weight
    score = min(99, round(100 * (1 - doubt)))       # never claim to be certain
    if all(r.id in SOFT or r.id == "model" for r in reasons):
        # Only soft hints: worth a caution at most when several agree, never a red alert.
        cap = 60 if len(reasons) >= 3 else 30
        if model_may_warn:
            cap = max(cap, 45)
            score = max(score, 40)
        score = min(score, cap)
    return score


def _merge(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged
