"""Practice round: made-up messages, answered by the same engine that checks real ones."""
import random
from functools import lru_cache

from .engine.analyzer import analyze
from .engine.signals import category_words

MESSAGES: tuple[tuple[bool, str, str], ...] = (
    (True, "VM-SBIBNK", "Dear customer, your SBI YONO account will be blocked today. Update your PAN now: http://sbi-yono.kyc-verify.example.xyz"),
    (False, "AD-HDFCBK", "482913 is your OTP for a Rs 2,450 purchase at BigBasket. Do not share this OTP with anyone."),
    (True, "+91 98••• ••210", "This is CBI officer Sharma. Your Aadhaar is used in a money laundering case. Stay on video call or you will be arrested. Do not tell your family."),
    (False, "JD-ICICIT", "Rs 1,200.00 debited from A/c XX4821 on 12-Dec to UPI/Sharma Kirana. Not you? Call the number on the back of your card."),
    (True, "+91 87••• ••554", "Hi! Like 3 YouTube videos and earn Rs 150 now. Daily income Rs 3,000 from home. Message me on Telegram."),
    (False, "BESCOM", "Your electricity bill of Rs 1,340 is due on 15 Jan. Pay in the official app or at any billing centre."),
    (True, "+91 70••• ••118", "Your electricity will be disconnected tonight at 9:30 pm because last month's bill was not updated. Call the electricity officer immediately."),
    (False, "Aarav's school", "School will be closed tomorrow because of heavy rain. Online classes follow the usual timetable."),
    (True, "+91 99••• ••007", "I sent Rs 5,000 to your number by mistake. Please return it, it is for my mother's hospital bill."),
    (True, "RTO", "Traffic challan pending for your vehicle. Download RTO Challan.apk to see the photo and pay the fine."),
    (False, "Amazon", "Your order is out for delivery and will arrive by 9 PM today. Track it in the Amazon app."),
    (True, "OLX buyer", "I want to buy your cycle. Scan this QR code and enter your UPI PIN to receive Rs 4,000 from me."),
    (True, "Unknown", "Mummy this is my new number, my phone is broken. Please send Rs 15,000 urgently, I will explain later."),
    (False, "Priya (saved contact)", "Reached Pune safely. Will call you after dinner."),
    (True, "Profit Guru VIP", "Join our VIP stock trading group. 40% guaranteed profit every month. Only 5 seats left, hurry!"),
)


LIBRARY: tuple[tuple[str, str], ...] = (
    ("bank", "Dear customer, your SBI YONO account will be blocked today. Complete KYC now: http://sbi-yono-kyc.example.xyz"),
    ("police", "This is CBI officer Sharma. Your Aadhaar is used in a money laundering case. Stay on video call or you will be arrested. Do not tell your family."),
    ("bill", "Dear consumer, your electricity will be disconnected tonight at 9:30 pm because last month's bill was not updated. Call the electricity officer immediately."),
    ("job", "Work from home! Like YouTube videos and earn Rs 3,000 per day. Pay a refundable registration fee of Rs 500 to start."),
    ("investment", "Join our VIP stock trading group for 40% guaranteed profit every month. Only 5 seats left."),
    ("payment", "I am sending Rs 4,000 for your cycle. Scan this QR code and enter your UPI PIN to receive the money."),
    ("parcel", "Your parcel is on hold because of an incomplete address. Pay Rs 25 within 12 hours: https://indiapost-help.example.top"),
    ("family", "Mummy this is my new number, my phone is broken. Please send Rs 15,000 urgently, I will explain later."),
    ("government", "Traffic challan of Rs 1,000 pending on your vehicle. Download RTO Challan.apk to see the photo and pay the fine."),
    ("prize", "Congratulations! Your number has won Rs 25 lakh in the KBC lottery. Pay the processing fee to claim your prize."),
    ("loan", "Instant loan of Rs 5 lakh approved. No CIBIL, no documents. Pay the processing fee now to receive it in 10 minutes."),
)


@lru_cache
def library() -> list[dict]:
    """One made-up example of each kind of scam, explained by the same engine that checks real messages."""
    result = []
    for category, message in LIBRARY:
        reasons = [r for r in analyze(message).reasons if r.id not in ("model", "link_mismatch", "link_not_encrypted")][:5]
        result.append({"id": category, "name": category_words(category), "example": message,
                       "reasons": [{"id": r.id, "title": r.title, "why": r.why, "weight": r.weight, "spans": r.spans} for r in reasons]})
    return result


def round_of(count: int = 8) -> list[dict]:
    scams, genuine = [m for m in MESSAGES if m[0]], [m for m in MESSAGES if not m[0]]
    half = min(count // 2, len(genuine))
    chosen = random.sample(genuine, half) + random.sample(scams, count - half)
    random.shuffle(chosen)
    result = []
    for is_scam, sender, message in chosen:
        reasons = [r for r in analyze(message).reasons if r.id not in ("model", "link_mismatch")]
        result.append({"sender": sender, "text": message, "is_scam": is_scam,
                       "reasons": [{"id": r.id, "title": r.title, "why": r.why, "weight": r.weight, "spans": r.spans} for r in reasons] if is_scam else []})
    return result
