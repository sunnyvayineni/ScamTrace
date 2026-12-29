"""Finds links, phone numbers and UPI IDs, and judges links by their address alone.

We never open a link. Opening it could confirm to the scammer that the number is active,
and would let anyone use our server to reach other machines (an SSRF attack).
"""
import ipaddress
import re
from dataclasses import dataclass, field
from functools import lru_cache

import tldextract

# Uses the suffix list bundled with the package, so no internet is needed.
_extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=False)

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "is.gd", "rb.gy", "goo.gl", "ow.ly", "tiny.cc",
              "shorturl.at", "t.ly", "s.id", "rebrand.ly", "bitly.ws", "surl.li", "v.gd", "qrco.de"}
# Address endings that are cheap to register and heavily abused. A weak hint, never proof.
RISKY_ENDINGS = {"xyz", "top", "click", "buzz", "live", "shop", "online", "site", "icu", "cfd", "sbs", "vip", "win",
                 "loan", "work", "rest", "cyou", "quest", "tk", "ml", "ga", "cf", "gq", "bond", "lol", "monster"}
FREE_HOSTS = {"web.app", "firebaseapp.com", "netlify.app", "vercel.app", "pages.dev", "weebly.com", "wixsite.com",
              "blogspot.com", "github.io", "000webhostapp.com", "glitch.me", "ngrok-free.app", "workers.dev", "herokuapp.com"}
CHAT_LINKS = {"wa.me", "whatsapp.com", "t.me", "telegram.me", "telegram.org"}
# Endings that only verified organisations can register.
RESTRICTED = ("bank.in", "fin.in", "gov.in", "nic.in", "ac.in", "edu.in", "mil.in")

# brand -> (words that identify it in an address, official domains)
BRANDS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "SBI": (("sbi", "yono", "onlinesbi"), ("sbi.co.in", "onlinesbi.sbi", "bank.sbi", "yonobusiness.sbi", "sbicard.com", "sbilife.co.in", "sbimf.com")),
    "HDFC Bank": (("hdfc", "hdfcbank"), ("hdfcbank.com", "hdfc.com", "hdfclife.com", "hdfcergo.com", "hdfcfund.com")),
    "ICICI Bank": (("icici", "icicibank"), ("icicibank.com", "icicidirect.com", "iciciprulife.com", "icicilombard.com")),
    "Axis Bank": (("axisbank", "axis"), ("axisbank.com", "axisbank.co.in", "axismf.com", "axisdirect.in")),
    "Kotak": (("kotak",), ("kotak.com", "kotakbank.com", "kotaksecurities.com", "kotaklife.com")),
    "PNB": (("pnb", "pnbindia"), ("pnbindia.in", "netpnb.com", "pnbmetlife.com", "pnbhousing.com")),
    "Canara Bank": (("canarabank", "canara"), ("canarabank.com", "canarabank.in")),
    "Bank of Baroda": (("bankofbaroda", "bobibanking"), ("bankofbaroda.in", "bankofbaroda.com", "bobibanking.com", "bobcard.co.in")),
    "Paytm": (("paytm",), ("paytm.com", "paytm.in", "paytmbank.com", "paytmmoney.com", "p.paytm.me")),
    "PhonePe": (("phonepe",), ("phonepe.com", "phon.pe")),
    "Google": (("google", "gpay", "googlepay"), ("google.com", "google.co.in", "pay.google.com", "g.co", "youtube.com")),
    "Amazon": (("amazon",), ("amazon.in", "amazon.com", "amzn.in", "amzn.to", "amazonpay.in", "amazonaws.com", "amazon.jobs")),
    "Flipkart": (("flipkart",), ("flipkart.com", "fkrt.it", "fkrt.co")),
    "Myntra": (("myntra",), ("myntra.com", "myntra.in")),
    "India Post": (("indiapost", "indianpost", "speedpost"), ("indiapost.gov.in", "ippbonline.com")),
    "Income Tax Department": (("incometax", "itr"), ("incometax.gov.in",)),
    "Aadhaar / UIDAI": (("uidai", "aadhaar", "aadhar"), ("uidai.gov.in",)),
    "Parivahan": (("parivahan", "echallan", "mparivahan"), ("parivahan.gov.in",)),
    "IRCTC": (("irctc",), ("irctc.co.in", "irctctourism.com", "irctc.com")),
    "EPFO": (("epfo",), ("epfindia.gov.in",)),
    "Airtel": (("airtel",), ("airtel.in", "airtel.com", "i.airtel.in")),
    "Jio": (("jio",), ("jio.com", "jiomart.com", "jiocinema.com", "jiosaavn.com", "jiohotstar.com")),
    "Vi": (("myvi", "vodafoneidea"), ("myvi.in", "vodafoneidea.com")),
    "BSNL": (("bsnl",), ("bsnl.co.in", "bsnl.in")),
    "Blue Dart": (("bluedart",), ("bluedart.com",)),
    "DTDC": (("dtdc",), ("dtdc.com", "dtdc.in")),
    "Delhivery": (("delhivery",), ("delhivery.com",)),
    "FedEx": (("fedex",), ("fedex.com",)),
    "DHL": (("dhl",), ("dhl.com", "dhl.co.in")),
    "WhatsApp": (("whatsapp",), ("whatsapp.com", "whatsapp.net", "wa.me")),
    "Netflix": (("netflix",), ("netflix.com",)),
    "LIC": (("licindia", "lic"), ("licindia.in", "licindia.com", "lichousing.com")),
    "NPCI / BHIM": (("npci", "bhim"), ("npci.org.in", "bhimupi.org.in")),
    "Zerodha": (("zerodha",), ("zerodha.com",)),
    "Groww": (("groww",), ("groww.in",)),
}

UPI_HANDLES = ("okaxis|oksbi|okhdfcbank|okicici|ybl|ibl|axl|paytm|ptyes|ptsbi|pthdfc|ptaxis|upi|apl|yapl|rapl|axisb|sbi|"
               "hdfcbank|icici|kotak|axisbank|pnb|barodampay|cnrb|idfcbank|idfcfirst|freecharge|jupiteraxis|slice|"
               "superyes|waicici|waaxis|wahdfcbank|wasbi|fam|naviaxis|airtel|jio|postbank|federal|indus|yesbank|cred")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+|(?<![@\w.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,18}(?::\d+)?(?:/[^\s<>\"']*)?(?![\w@])")
UPI_RE = re.compile(rf"(?<![\w.])[a-z0-9][a-z0-9._-]{{1,60}}@(?:{UPI_HANDLES})(?![\w.]*\w)")
EMAIL_RE = re.compile(r"(?<![\w.])[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+")
PHONE_RE = re.compile(r"(?<![\w./-])(?:\+?91[\s-]?|0)?[6-9]\d(?:[\s-]?\d){8}(?![\w-]*\d)|(?<!\w)\+(?!91)\d{1,3}(?:[\s-]?\d){7,12}(?!\d)|(?<![\w-])1800[\s-]?\d{2,3}[\s-]?\d{3,4}(?!\d)")


@dataclass
class Link:
    raw: str
    start: int
    end: int
    host: str
    domain: str          # the part someone has to register, e.g. "kyc-help.xyz"
    official: str | None = None    # brand it truly belongs to
    lookalike: str | None = None   # brand it pretends to be
    flags: list[str] = field(default_factory=list)


@dataclass
class Entities:
    links: list[Link]
    phones: list[tuple[str, int, int]]
    upis: list[tuple[str, int, int]]
    emails: list[tuple[str, int, int]]


def _undo_leet(token: str) -> str:
    return token.replace("rn", "m").replace("vv", "w").translate(str.maketrans("013457", "oleast"))


def _one_edit_apart(a: str, b: str) -> bool:
    """True if a becomes b with one insert, delete, replace or swap of neighbours."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    if len(a) == len(b):
        return a[i + 1:] == b[i + 1:] or (a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:])
    longer, shorter = (a, b) if len(a) > len(b) else (b, a)
    return longer[i + 1:] == shorter[i:]


def is_restricted(host: str) -> bool:
    return any(host == s or host.endswith("." + s) for s in RESTRICTED)


def _matches(host: str, domains) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


@lru_cache(maxsize=4096)
def _brand_of(host: str) -> tuple[str | None, str | None]:
    """(brand that owns this host, brand this host imitates)"""
    for brand, (_, official) in BRANDS.items():
        if _matches(host, official):
            return brand, None
    if is_restricted(host):
        return "a verified organisation", None
    tokens = [t for t in re.split(r"[.\-_]", host) if t]
    for brand, (words, _) in BRANDS.items():
        for word in words:
            for token in tokens:
                plain = _undo_leet(token)
                if word in (token, plain):
                    return None, brand
                if len(word) >= 5 and (word in token or word in plain or _one_edit_apart(token, word) or _one_edit_apart(plain, word)):
                    return None, brand
                # "sbikyc", "updatepnb": short brand names glued to a scam word
                if len(word) >= 3 and re.fullmatch(rf"{word}(kyc|pan|bank|net|card|reward|rewards|update|login|verify|help|care|online|points?)\w*|(my|new|update|kyc|net|e)?{word}", token):
                    return None, brand
    return None, None


def inspect(raw: str, start: int = 0) -> Link | None:
    raw = raw.rstrip(".,;:!?)]}'\"")
    rest = re.sub(r"^https?://", "", raw)
    authority = re.split(r"[/?#\\]", rest, maxsplit=1)[0]
    has_at = "@" in authority
    host = authority.rsplit("@", 1)[-1].split(":", 1)[0].strip(".")
    if not host:
        return None
    flags: list[str] = []
    try:
        ipaddress.ip_address(host)
        return Link(raw, start, start + len(raw), host, host, flags=["ip_address"])
    except ValueError:
        pass
    parts = _extract(host)
    if not parts.suffix or not parts.domain:
        return None
    domain = f"{parts.domain}.{parts.suffix}"
    official, lookalike = _brand_of(host)
    if has_at:
        flags.append("at_trick")
        official = None
    if domain in SHORTENERS:
        flags.append("shortened")
    if parts.suffix.split(".")[-1] in RISKY_ENDINGS and not official:
        flags.append("risky_ending")
    if _matches(host, FREE_HOSTS):
        flags.append("free_host")
    if domain in CHAT_LINKS:
        flags.append("chat_link")
    if "xn--" in host:
        flags.append("disguised_address")
    if raw.startswith("http://") and not official:
        flags.append("not_encrypted")
    if re.search(r"\.apk(?:$|[?#/])", rest):
        flags.append("apk")
    return Link(raw, start, start + len(raw), host, domain, official, lookalike, flags)


def find(text: str) -> Entities:
    taken: list[tuple[int, int]] = []

    def free(s: int, e: int) -> bool:
        return all(e <= a or s >= b for a, b in taken)

    emails, upis, links, phones = [], [], [], []
    for m in EMAIL_RE.finditer(text):
        emails.append((m.group(), *m.span()))
        taken.append(m.span())
    for m in UPI_RE.finditer(text):
        if free(*m.span()):
            upis.append((m.group(), *m.span()))
            taken.append(m.span())
    for m in URL_RE.finditer(text):
        if free(*m.span()) and (link := inspect(m.group(), m.start())):
            links.append(link)
            taken.append((link.start, link.end))
    for m in PHONE_RE.finditer(text):
        if free(*m.span()):
            digits = re.sub(r"\D", "", m.group())
            foreign = m.group().startswith("+") and not digits.startswith("91")
            value = "+" + digits if foreign else digits if digits.startswith("1800") else digits[-10:]
            phones.append((value, *m.span()))
            taken.append(m.span())
    return Entities(links, phones, upis, emails)
