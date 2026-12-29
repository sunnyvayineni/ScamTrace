import json

from app.db import session_scope
from app.manage import make_moderator
from app.models import Report, ReportContact
from app.queue import broker
from app.service import process_report
from tests.conftest import person, wait_for

SCAM = "Dear customer your SBI account will be blocked today. Update KYC at http://sbi-kyc-{n}.xyz or call 98765432{n:02d}"


def send(client, message, who, **extra):
    response = client.post("/api/v1/reports", json={"text": message, **extra}, headers=person(who))
    assert response.status_code == 202, response.text
    report_id = response.json()["id"]
    return wait_for(lambda: (r := client.get(f"/api/v1/reports/{report_id}").json())["status"] == "done" and r)


def account(client, email):
    body = client.post("/api/v1/auth/register", json={"email": email, "password": "correct horse battery"}, headers=person(900)).json()
    return {"Authorization": f"Bearer {body['token']}"}


def test_check_explains_itself(client):
    message = "URGENT: you are under digital arrest. Pay now"
    body = client.post("/api/v1/check", json={"text": message}, headers=person(1)).json()
    assert body["verdict"] == "high" and body["category"] == "police"
    first = body["reasons"][0]
    assert message[slice(*first["spans"][0])] == "digital arrest" and first["why"]["hi"]


def test_score_never_claims_certainty(client):
    everything = "URGENT SBI KYC expired, account blocked. Share OTP at http://sbi-kyc.xyz/a.apk or police will arrest you on video call. Pay fee now. Do not tell family"
    body = client.post("/api/v1/check", json={"text": everything}, headers=person(2)).json()
    assert 90 <= body["score"] <= 99


def test_campaign_needs_three_different_people(client):
    assert send(client, SCAM.format(n=1), 11, state="Kerala")["campaign_id"] is None
    assert send(client, SCAM.format(n=2), 11)["campaign_id"] is None       # same person again
    assert send(client, SCAM.format(n=3), 12)["campaign_id"] is None
    campaign_id = send(client, SCAM.format(n=4), 13, state="Kerala")["campaign_id"]
    assert campaign_id
    detail = client.get(f"/api/v1/campaigns/{campaign_id}").json()
    assert detail["reporter_count"] == 3 and detail["report_count"] == 4 and detail["rising"]
    assert detail["states"] == [["Kerala", 2]] and sum(n for _, n in detail["daily"]) == 4
    assert "98765" not in json.dumps(detail)
    checked = client.post("/api/v1/check", json={"text": SCAM.format(n=9)}, headers=person(20)).json()
    assert checked["campaign_id"] == campaign_id and any(r["id"] == "known_campaign" for r in checked["reasons"])


def test_reported_number_is_recognised_in_a_new_message(client):
    for who, script in enumerate(("Please ring 9000011111 about your sofa today", "Hello madam kindly speak to me on 90000 11111 for the flat", "Good evening my contact is +919000011111 regarding tuition")):
        send(client, script, 40 + who)
    body = client.post("/api/v1/check", json={"text": "Namaste, 9000011111 is my number"}, headers=person(50)).json()
    assert any(r["id"] == "reported_contact" for r in body["reasons"])


def test_private_details_never_reach_the_database(client):
    report_id = client.post("/api/v1/reports", json={"text": "Dear Suresh pay to thug@ybl or call 9111122222"}, headers=person(60)).json()["id"]
    with session_scope() as db:
        report = db.get(Report, report_id)
        everything = report.text + report.reporter + "".join(f"{c.code}{c.label}" for c in db.query(ReportContact).filter_by(report_id=report_id))
    for secret in ("Suresh", "thug", "9111122222", "10.1.0.60"):
        assert secret not in everything


def test_processing_twice_changes_nothing(client):
    report_id = client.post("/api/v1/reports", json={"text": "Lottery winner! Claim Rs 25 lakh prize, contact 9333344444"}, headers=person(61)).json()["id"]
    wait_for(lambda: client.get(f"/api/v1/reports/{report_id}").json()["status"] == "done")
    process_report(report_id)
    with session_scope() as db:
        report = db.get(Report, report_id)
        from app.models import Campaign
        assert db.get(Campaign, report.campaign_id).report_count == 1


def test_live_feed(client):
    with client.websocket_connect("/ws/live") as socket:
        send(client, "Install AnyDesk so our support team can fix your refund", 70, state="Goa")
        event = socket.receive_json()
        assert event["type"] == "report" and event["state"] == "Goa" and "text" not in event


def test_limits(client):
    codes = [client.post("/api/v1/check", json={"text": "hello there"}, headers=person(80)).status_code for _ in range(32)]
    assert codes[:30] == [200] * 30 and codes[-1] == 429


def test_forged_address_does_not_avoid_limits(client):
    codes = [client.post("/api/v1/check", json={"text": "hello there"}, headers={"X-Forwarded-For": f"1.2.3.{i}, 10.9.9.9"}).status_code for i in range(32)]
    assert codes[-1] == 429


def test_accounts_and_keys(client):
    alice, bob = account(client, "alice@example.com"), account(client, "bob@example.com")
    assert client.post("/api/v1/auth/register", json={"email": "Alice@example.com", "password": "another long one"}).status_code == 409
    assert client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "wrong password"}).status_code == 401
    made = client.post("/api/v1/keys", json={"name": "my app"}, headers=alice).json()
    assert client.post("/api/v1/check", json={"text": "hello"}, headers={"X-API-Key": made["key"]}).status_code == 200
    listed = client.get("/api/v1/keys", headers=alice).json()
    assert listed[0]["calls"] == 1 and "key" not in listed[0]
    assert client.delete(f"/api/v1/keys/{made['id']}", headers=bob).status_code == 404
    assert client.delete(f"/api/v1/keys/{made['id']}", headers=alice).status_code == 204
    assert client.post("/api/v1/check", json={"text": "hello"}, headers={"X-API-Key": made["key"]}).status_code == 401
    assert client.get("/api/v1/keys", headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_moderation(client):
    member = account(client, "member@example.com")
    assert client.get("/api/v1/moderation/queue", headers=member).status_code == 403
    assert client.get("/api/v1/moderation/queue").status_code == 401
    make_moderator("member@example.com")
    send(client, "PM Kisan yojana subsidy claim now, click http://pmkisan-help.top and register", 90)
    queue = client.get("/api/v1/moderation/queue", headers=member).json()
    item = next(c for c in queue if "yojana" in c["sample_text"])
    assert not item["public"] and client.get(f"/api/v1/campaigns/{item['id']}").status_code == 404
    assert client.post(f"/api/v1/moderation/campaigns/{item['id']}", json={"decision": "confirmed"}, headers=member).status_code == 204
    assert client.get(f"/api/v1/campaigns/{item['id']}").json()["confirmed"]
    client.post(f"/api/v1/moderation/campaigns/{item['id']}", json={"decision": "dismissed"}, headers=member)
    assert client.get(f"/api/v1/campaigns/{item['id']}").status_code == 404


def test_statistics_and_export(client):
    body = client.get("/api/v1/statistics").json()
    assert body["reports"] >= 4 and len(body["daily"]) == 30 and not body["includes_demo"]
    assert client.get("/api/v1/statistics/export.csv").text.startswith("day,scam_type")


def test_bad_input(client):
    assert client.post("/api/v1/check", json={"text": "  "}).status_code == 422
    assert client.post("/api/v1/check", json={"text": "x" * 4001}).status_code == 422
    assert client.post("/api/v1/reports", json={"text": "hello there", "state": "Atlantis"}).status_code == 422


def test_practice_and_health(client):
    messages = client.get("/api/v1/practice").json()
    assert len(messages) == 8 and all(m["reasons"] for m in messages if m["is_scam"])
    assert client.get("/readyz").json() == {"status": "ready"} and "scamtrace_checks_total" in client.get("/metrics").text


def test_failed_job_is_tried_again(client, monkeypatch):
    import app.worker as worker_module
    assert worker_module.process_report is process_report
    report_id = client.post("/api/v1/reports", json={"text": "Electricity will be cut tonight, call officer 9222233333"}, headers=person(95)).json()["id"]
    broker().enqueue(report_id)      # delivered twice: must still be counted once
    wait_for(lambda: client.get(f"/api/v1/reports/{report_id}").json()["status"] == "done")


def test_statistics_filters_and_india_time(client):
    from datetime import UTC, datetime, timedelta, timezone
    india = timezone(timedelta(hours=5, minutes=30))
    today = datetime.now(india)
    moment = (today - timedelta(days=3)).replace(hour=0, minute=30)     # still the day before in UTC
    with session_scope() as db:
        db.add(Report(status="done", text="x", signature=[], category="loan", score=80, channel="web", state="Ladakh", reporter="t", created_at=moment.astimezone(UTC)))
        db.add(Report(status="done", text="x", signature=[], category="loan", score=80, channel="web", state="Ladakh", reporter="t", created_at=(moment - timedelta(days=30)).astimezone(UTC)))
    broker().data_changed()
    body = client.get("/api/v1/statistics?category=loan&state=Ladakh").json()
    assert body["reports"] == 1 and body["previous_reports"] == 1
    assert dict(body["daily"])[moment.date().isoformat()] == 1
    assert body["hours"][moment.weekday()][0] == 1 and sum(map(sum, body["hours"])) == 1
    assert client.get("/api/v1/statistics?state=Atlantis").status_code == 422


def test_statistics_are_fresh_after_a_report(client):
    before = client.get("/api/v1/statistics").json()["reports"]
    send(client, "Your traffic challan is pending, download Challan.apk to pay", 101)
    assert client.get("/api/v1/statistics").json()["reports"] == before + 1


def test_search_treats_symbols_as_text(client):
    assert client.get("/api/v1/campaigns", params={"q": "%"}).json() == []
    assert client.get("/api/v1/campaigns", params={"q": "sbi ACCOUNT"}).json()


def test_password_change_logs_out_other_devices_and_delete_removes_keys(client):
    old = account(client, "carol@example.com")
    client.post("/api/v1/keys", json={"name": "k"}, headers=old)
    assert client.post("/api/v1/auth/password", json={"current": "nope", "new": "a brand new phrase"}, headers=old).status_code == 403
    fresh = client.post("/api/v1/auth/password", json={"current": "correct horse battery", "new": "a brand new phrase"}, headers=old).json()["token"]
    assert client.get("/api/v1/auth/me", headers=old).status_code == 401
    new = {"Authorization": f"Bearer {fresh}"}
    assert client.request("DELETE", "/api/v1/auth/me", json={"password": "a brand new phrase"}, headers=new).status_code == 204
    assert client.get("/api/v1/auth/me", headers=new).status_code == 401


def test_batch_and_usage(client):
    dave = account(client, "dave@example.com")
    key = {"X-API-Key": client.post("/api/v1/keys", json={"name": "k"}, headers=dave).json()["key"]}
    assert client.post("/api/v1/check/batch", json={"texts": ["hi there"]}).status_code == 401
    found = client.post("/api/v1/check/batch", json={"texts": ["You are under digital arrest", "See you at lunch"]}, headers=key).json()
    assert [r["verdict"] for r in found] == ["high", "low"]
    assert client.get("/api/v1/keys/usage", headers=dave).json()[-1][1] == 1


def test_feedback_keeps_text_only_with_consent(client):
    from app.models import Feedback
    for share in (False, True):
        assert client.post("/api/v1/feedback", json={"text": "Call Ramesh on 9876512345", "correct": False, "share_text": share}, headers=person(110)).status_code == 204
    with session_scope() as db:
        saved = [f.text for f in db.query(Feedback)]
    assert saved.count(None) == 1 and "9876512345" not in "".join(t or "" for t in saved)


def test_check_totals_are_saved(client):
    from app.service import check_totals
    check_totals.save()
    broker().data_changed()
    before = sum(client.get("/api/v1/statistics").json()["checks"].values())
    client.post("/api/v1/check", json={"text": "hello again"}, headers=person(111))
    check_totals.save()
    broker().data_changed()
    assert sum(client.get("/api/v1/statistics").json()["checks"].values()) == before + 1


def test_every_language_is_complete(client):
    body = client.post("/api/v1/check", json={"text": "Your SBI account is blocked, share OTP at http://sbi-kyc.xyz"}, headers=person(112)).json()
    for reason in body["reasons"]:
        assert set(reason["title"]) == {"en", "hi", "te", "ta"} and all("{" not in w for w in [*reason["title"].values(), *reason["why"].values()])
        assert reason["why"]["te"] != reason["why"]["en"] and reason["why"]["ta"] != reason["why"]["en"]
    assert client.post("/api/v1/check", json={"text": "உங்கள் பார்சல் நாளை வரும்"}, headers=person(112)).json()["limited_language"]


def test_library_status_and_about(client):
    items = client.get("/api/v1/library").json()
    assert len(items) == 11 and all(len(i["reasons"]) >= 2 for i in items)
    assert client.get("/api/v1/status").json()["working"] and client.get("/api/v1/about").json()["signals"] >= 30
