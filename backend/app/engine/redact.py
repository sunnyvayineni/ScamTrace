"""Removes personal details before anything is saved."""
import re

from .links import find
from .text import clean

NAME_RE = re.compile(r"\b((?i:dear|hello|hi|hey|mr\.?|mrs\.?|ms\.?|shri|smt\.?))(,?\s+)(?!(?i:customer|sir|madam|user|consumer|candidate|friend|member|all|team|valued|mum|mom|dad|papa|sbi|hdfc|icici|axis)\b)([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)")


# "Call Rana Pratap", "officer Rakesh", "I am Priya". Best effort: names without such a cue can remain.
CUE_NAME_RE = re.compile(r"\b([Cc]all|[Cc]ontact|[Oo]fficer|[Ii]nspector|[Mm]anager|I am|I'm|[Mm]y name is|[Tt]his is)(\s+)(?!(?:Now|Us|Me|Officer|From|The|Customer|Electricity|Bank|CBI|HR|WhatsApp|Amazon|Google|Paytm|Netflix|India)\b)([A-Z][a-z]+(?:\s[A-Z][a-z]+){0,2})")


def defang(domain: str) -> str:
    """kyc-help.xyz -> kyc-help[.]xyz, so nobody can open it by accident."""
    return domain.replace(".", "[.]")


def redact(original: str) -> str:
    cleaned = clean(original)
    found = find(cleaned.text)
    spans = [(*cleaned.span(link.start, link.end), f"[link: {defang(link.host)}]") for link in found.links]
    spans += [(*cleaned.span(s, e), "[phone number]") for _, s, e in found.phones]
    spans += [(*cleaned.span(s, e), "[UPI ID]") for _, s, e in found.upis]
    spans += [(*cleaned.span(s, e), "[email]") for _, s, e in found.emails]
    out, position = [], 0
    for start, end, label in sorted(spans):
        if start < position:
            continue
        out += [_plain(original[position:start]), label]
        position = end
    out.append(_plain(original[position:]))
    return "".join(out).strip()


def _plain(text: str) -> str:
    text = NAME_RE.sub(r"\1\2[name]", text)
    text = CUE_NAME_RE.sub(r"\1\2[name]", text)
    text = re.sub(r"\b[A-Z]{5}\d{4}[A-Z]\b", "[PAN]", text)                     # PAN card
    text = re.sub(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?:[ -]?\d{4})?(?!\d)", "[number]", text)  # Aadhaar, card
    return re.sub(r"(?<![\d,.])(?<!rs )(?<!Rs )(?<!RS )(?<!rs\.)(?<!Rs\.)(?<!₹)(?<!₹ )(?<!INR )(?=[A-Za-z*]{0,4}\d{4,})[A-Za-z*]{0,4}\d{4,}(?![\d,])", _long_number, text)


def _long_number(match: re.Match) -> str:
    value = match.group()
    # Keep amounts such as 5000 readable, hide anything that could be an account, OTP or ID.
    return value if value.isdigit() and value.endswith("00") and len(value) <= 6 else "[number]"
