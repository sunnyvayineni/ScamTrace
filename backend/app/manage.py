"""Small tasks for the person running ScamTrace.

python -m app.manage make-moderator you@example.com
python -m app.manage add-demo        adds sample reports, clearly marked as demo data
python -m app.manage remove-demo
python -m app.manage export-feedback mistakes.tsv
"""
import random
import sys
from datetime import UTC, datetime, timedelta, timezone

from sqlalchemy import delete, select

from . import campaigns
from .db import session_scope
from .engine.analyzer import analyze
from .engine.redact import redact
from .models import Campaign, Feedback, Report, ReportContact, User, now
from .queue import broker
from .security import one_way
from .service import contacts_of

DEMO = (
    ("Dear customer your {bank} account will be blocked today. Update your PAN card immediately at http://{bank}-kyc-update.example.xyz", 41, 1.0),
    ("Dear consumer your electricity will be disconnected tonight at 9.30 pm because previous month bill was not updated. Call electricity officer {phone}", 34, .4),
    ("This is officer {name} from CBI Mumbai. A money laundering case is registered on your Aadhaar. Join video call now or you will be arrested. Do not tell anyone", 27, .8),
    ("Like YouTube videos and earn Rs {amt} per day from home. No experience needed. Message on telegram now {phone}", 31, .6),
    ("RTO: traffic challan of Rs {amt} pending on your vehicle. Download RTO Challan.apk to view photo and pay", 22, 1.6),
    ("Your parcel is on hold at our warehouse due to incomplete address. Pay Rs 25 and update address https://indiapost-help.example.top", 19, .5),
    ("Join our VIP stock group. {pct}% guaranteed profit every month. Limited seats, contact {phone}", 14, .7),
    ("Congratulations your number has won Rs 25 lakh in KBC lottery. Send bank details to manager {phone} to claim", 9, .3),
)


# Rough share of India's people, in millions, so the sample map looks plausible.
PEOPLE = {"Uttar Pradesh": 235, "Maharashtra": 126, "Bihar": 126, "West Bengal": 99, "Madhya Pradesh": 86, "Rajasthan": 81, "Tamil Nadu": 77, "Gujarat": 71,
          "Karnataka": 68, "Andhra Pradesh": 53, "Odisha": 46, "Jharkhand": 39, "Telangana": 38, "Kerala": 36, "Assam": 36, "Punjab": 31, "Chhattisgarh": 30, "Haryana": 30,
          "Delhi": 21, "Jammu and Kashmir": 14, "Uttarakhand": 12, "Himachal Pradesh": 7, "Tripura": 4, "Meghalaya": 3, "Manipur": 3, "Goa": 2, "Puducherry": 2, "Chandigarh": 1}
HOURS = (1, 1, 1, 1, 1, 1, 2, 4, 7, 11, 14, 14, 12, 10, 10, 11, 12, 13, 14, 15, 13, 9, 5, 2)


def add_demo(size: int = 4) -> None:
    rng = random.Random(11)
    india = timezone(timedelta(hours=5, minutes=30))
    with session_scope() as db:
        if db.scalar(select(Report.id).where(Report.is_demo).limit(1)):
            print("Demo data is already there.")
            return
        for number, (pattern, count, newness) in enumerate(DEMO):
            for i in range(count * size):
                message = pattern.format(bank=rng.choice(["sbi", "sbi", "hdfc"]) if number == 0 else "", phone="9" + "".join(rng.choices("0123456789", k=9)),
                                         name=rng.choice(["Sharma", "Verma", "Rao"]), amt=rng.choice(["500", "1,000", "2,000", "3,000"]), pct=rng.choice([30, 40, 60]))
                day = datetime.now(india) - timedelta(days=int(rng.expovariate(1 / (30 / newness))) % 60)
                moment = day.replace(hour=rng.choices(range(24), HOURS)[0], minute=rng.randrange(60), second=rng.randrange(60)).astimezone(UTC)
                if moment > now():
                    moment -= timedelta(days=1)
                result = analyze(message)
                report = Report(text=redact(message), signature=campaigns.fingerprint(message), category=result.category or "other", score=result.score,
                                channel=rng.choice(["web", "web", "telegram"]), state=rng.choices(list(PEOPLE), list(PEOPLE.values()))[0], reporter=one_way("demo", f"{number}-{i}"),
                                created_at=moment, is_demo=True)
                report.contacts = [ReportContact(kind=k, code=c, label=label) for k, c, label in contacts_of(result.entities) if k == "domain"]
                db.add(report)
                db.flush()
                campaigns.assign(db, report)
    broker().data_changed()
    print("Demo reports added. The website shows a notice while they are there.")


def remove_demo() -> None:
    with session_scope() as db:
        db.execute(delete(ReportContact).where(ReportContact.report_id.in_(select(Report.id).where(Report.is_demo))))
        db.execute(delete(Report).where(Report.is_demo))
        db.execute(delete(Campaign).where(Campaign.is_demo))
    broker().data_changed()
    print("Demo reports removed.")


def export_feedback(path: str) -> None:
    """Writes shared mistakes in the format used for training. Read every line before you train on it."""
    with session_scope() as db, open(path, "w", encoding="utf-8") as handle:
        found = db.scalars(select(Feedback).where(Feedback.text.is_not(None))).all()
        for item in found:
            warned = item.verdict != "low"
            label = "scam" if warned == item.correct else "genuine"
            handle.write(f"{label}\t{' '.join(item.text.split())}\n")
    print(f"Wrote {len(found)} messages to {path}. Check each label by hand first.")


def make_moderator(email: str) -> None:
    with session_scope() as db:
        user = db.scalar(select(User).where(User.email == email.lower()))
        if not user:
            raise SystemExit("No account with this email. Create it on the website first.")
        user.role = "moderator"
    print(f"{email} is now a moderator. Log out and in again to see the Review page.")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["make-moderator", address]:
            make_moderator(address)
        case ["export-feedback", file_name]:
            export_feedback(file_name)
        case ["add-demo"]:
            add_demo()
        case ["remove-demo"]:
            remove_demo()
        case _:
            print(__doc__)
