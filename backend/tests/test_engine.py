from pathlib import Path

import pytest

from app.campaigns import fingerprint, similarity
from app.engine.analyzer import analyze
from app.engine.evaluate import evaluate
from app.engine.links import find, inspect
from app.engine.redact import redact
from app.engine.text import clean


def ids(message: str) -> set[str]:
    return {r.id for r in analyze(message).reasons}


def test_development_messages():
    counts = evaluate(str(Path(__file__).parents[1] / "data" / "messages_dev.tsv"), show=False)
    assert counts["missed"] == 0 and counts["false_alarm"] == 0


@pytest.mark.parametrize("message", [
    "Do not share your OTP with anyone", "Never tell your PIN to a caller", "Apna OTP kisi ko mat bataye",
    "Bank kabhi OTP nahi mangta. Do not click unknown links.", "अपना ओटीपी किसी को साझा न करें"])
def test_safety_advice_is_not_a_scam(message):
    assert analyze(message).verdict == "low"


@pytest.mark.parametrize(("address", "brand"), [
    ("http://sbi-kyc.xyz", "SBI"), ("https://hdfcbank.secure-login.top", "HDFC Bank"), ("paytrn.com", "Paytm"),
    ("arnazon.in/offer", "Amazon"), ("https://sbikyc.online", "SBI"), ("http://amaz0n-gift.shop", "Amazon"), ("flipkrat.com", "Flipkart")])
def test_lookalike_links(address, brand):
    assert inspect(address).lookalike == brand


@pytest.mark.parametrize("address", ["https://www.onlinesbi.sbi/login", "https://retail.sbi.bank.in", "https://netbanking.hdfcbank.com", "https://amazon.in/dp/1",
                                     "https://eportal.incometax.gov.in", "https://pay.google.com/x"])
def test_official_links(address):
    link = inspect(address)
    assert link.official and not link.lookalike


@pytest.mark.parametrize("address", ["https://jiohub-restaurant.com", "https://taxisouth.com", "https://publicis.com", "https://pineapple.com"])
def test_innocent_links_that_contain_brand_letters(address):
    assert inspect(address).lookalike is None


def test_official_name_before_at_sign_is_a_trick():
    link = inspect("https://hdfcbank.com@evil-page.xyz/login")
    assert link.domain == "evil-page.xyz" and "at_trick" in link.flags and link.official is None


def test_official_name_as_subdomain_is_a_trick():
    assert inspect("https://sbi.co.in.verify-user.click").lookalike == "SBI"


def test_finds_contacts():
    found = find("call +91 98765 43210 or 098765-43210, pay raju.99@okaxis, mail help@site.com, see bit.ly/abc")
    assert [p[0] for p in found.phones] == ["9876543210", "9876543210"]
    assert found.upis[0][0] == "raju.99@okaxis"
    assert found.emails[0][0] == "help@site.com"
    assert [x.domain for x in found.links] == ["bit.ly"]


def test_disguised_letters_are_undone_and_highlighted_in_the_original():
    message = "Your K\u200bYC is susрended"         # invisible character, Cyrillic р
    cleaned = clean(message)
    assert cleaned.text == "your kyc is suspended"
    assert [message[a:b] for a, b in cleaned.disguised] == ["K\u200bYC", "susрended"]


def test_highlight_positions_match_the_original_text():
    message = "नमस्ते 😀 ＦＲＥＥ offer. You are under DIGITAL ARREST now"
    reason = next(r for r in analyze(message).reasons if r.id == "digital_arrest")
    start, end = reason.spans[0]
    assert message[start:end] == "DIGITAL ARREST"


@pytest.mark.parametrize("message", ["Stay on video call or you will be arrested", "You are arrested, join the zoom call now", "CBI will question you on video call today"])
def test_video_call_arrest_is_recognised(message):
    assert "digital_arrest" in ids(message)


def test_russian_text_is_not_called_disguised():
    assert "disguised_words" not in ids("Привет, как дела сегодня вечером")


def test_redaction_removes_personal_details():
    saved = redact("Dear Ramesh Kumar, a/c 50100234567891 PAN ABCDE1234F. Call +91 98765 43210, pay me@ybl or a@b.com, Aadhaar 1234 5678 9012. http://x-kyc.xyz/u/98765?id=7")
    for secret in ("Ramesh", "50100234567891", "ABCDE1234F", "43210", "me@ybl", "a@b.com", "5678", "id=7", "http"):
        assert secret not in saved
    assert "x-kyc[.]xyz" in saved


def test_redaction_keeps_amounts():
    assert "Rs 1999" in redact("Pay Rs 1999 now")


def test_same_script_with_other_details_is_similar():
    a = "Dear customer your SBI account will be blocked today. Update PAN at http://sbi-kyc.xyz or call 9876543210"
    b = "Dear customer, your SBI account will be blocked TODAY! Update PAN at http://other-site.top or call 9123456780"
    c = "Work from home and earn Rs 3000 daily by liking videos, message us on telegram for details"
    assert similarity(fingerprint(a), fingerprint(b)) > 0.8
    assert similarity(fingerprint(a), fingerprint(c)) < 0.2


@pytest.mark.parametrize("message", ["", " ", "\u200b\u200b\u200b", "a" * 4000, "http://", "@@@@", "1" * 4000, "😀" * 500, "http://[::1", "x." * 1500, "call " * 800, "- " * 2000])
def test_strange_input_does_not_break_or_stall(message):
    import time
    started = time.perf_counter()
    analyze(message)
    redact(message)
    fingerprint(message)
    assert time.perf_counter() - started < 1.5
