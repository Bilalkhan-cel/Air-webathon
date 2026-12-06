from datetime import timedelta

from clinic import agent
from clinic import queue as Q
from clinic.extensions import db
from clinic.models import AgentSession, Doctor, Token, User

from .conftest import login


def open_day(doctor_id):
    d = db.session.get(Doctor, doctor_id)
    return next(o for o in Q.open_dates(d, 7) if o["left"])


# ---------------------------------------------------------------- pages and auth

def test_public_pages(client):
    for url in ["/", "/login", "/register", "/doctor/register", "/dr/1", "/?spec=child", "/?q=dentist", "/?area=Saddar"]:
        assert client.get(url).status_code == 200, url


def test_login_wrong_password(client):
    assert login(client, "03001234567", "nope").status_code == 401


def test_patient_pages(patient):
    for url in ["/", "/my", "/voice", "/profile"]:
        assert patient.get(url).status_code == 200, url
    assert patient.get("/clinic/").status_code == 302          # doctors only


def test_doctor_pages(doctor):
    for url in ["/clinic/", "/clinic/patients", "/clinic/earnings", "/clinic/analytics", "/clinic/settings", "/clinic/plan"]:
        assert doctor.get(url).status_code == 200, url
    assert doctor.get("/voice").status_code == 302              # patients only


def test_logout_kills_old_cookie(client, app):
    login(client, "03001234567", "Shifa@2026")
    cookie = client.get_cookie("session").value
    client.post("/logout")
    client.set_cookie("session", cookie)
    assert client.get("/my").status_code == 302                 # session_key rotated


def test_register_patient_and_doctor(client):
    r = client.post("/register", data={"name": "Sara", "phone": "0345-1112223", "password": "secret1"})
    assert r.status_code == 302
    assert User.query.filter_by(phone="03451112223").first().role == "patient"
    client.post("/logout")
    r = client.post("/doctor/register", data={
        "name": "Sara Ahmed", "phone": "03451112224", "password": "secret1", "clinic_name": "Sara Clinic", "area": "Saddar",
        "specialty": "skin", "start_time": "10:00", "end_time": "14:00", "days": ["Mon", "Tue"], "fee": "1200"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/clinic/")
    d = User.query.filter_by(phone="03451112224").first().doctor
    assert d.name == "Dr. Sara Ahmed" and d.clinic.lat and d.fee == 1200


def test_open_redirect_blocked(client):
    r = client.post("/login?next=//evil.com", data={"phone": "03001234567", "password": "Shifa@2026"})
    assert "evil.com" not in r.headers["Location"]


# ---------------------------------------------------------------- booking

def test_book_pay_cancel(patient):
    o = open_day(3)
    r = patient.post("/dr/3/book", data={"date": o["date"], "pay_method": "easypaisa", "symptoms": "fever"})
    tok = Token.query.order_by(Token.id.desc()).first()
    assert r.headers["Location"].endswith(f"/token/{tok.ref}/pay") and tok.number == o["next_number"]
    patient.post(f"/token/{tok.ref}/pay", data={"wallet": "03001234567", "method": "easypaisa"})
    assert db.session.get(Token, tok.id).paid
    live = patient.get(f"/api/token/{tok.ref}").get_json()
    assert live["number"] == tok.number and live["status"] == "booked"
    # second token same doctor same day is refused
    patient.post("/dr/3/book", data={"date": o["date"], "pay_method": "clinic"})
    assert Token.query.filter_by(patient_id=tok.patient_id, doctor_id=3, date=tok.date).count() == 1
    patient.post(f"/token/{tok.ref}/cancel")
    assert db.session.get(Token, tok.id).status == "cancelled"


def test_cannot_see_others_token(app, client):
    tok = Token.query.filter(Token.patient_id != User.query.filter_by(phone="03001234567").first().id).first()
    login(client, "03001234567", "Shifa@2026")
    assert client.get(f"/token/{tok.ref}").status_code == 404
    assert client.get(f"/api/token/{tok.ref}").status_code == 404


def test_capacity(app):
    d = db.session.get(Doctor, 5)
    d.max_tokens = 1
    day = Q.today_pk() + timedelta(days=1)
    while not Q.works_on(d, day):
        day += timedelta(days=1)
    users = User.query.filter_by(role="patient").limit(2).all()
    Q.book(users[0], d, day)
    try:
        Q.book(users[1], d, day)
        assert False, "should be full"
    except Q.BookingError:
        pass


def test_eta_learns_from_real_visits(app):
    d = db.session.get(Doctor, 1)                # seeded with ~7.5 min visits, slot is 10
    assert 5 < Q.avg_minutes(d) < 10


# ---------------------------------------------------------------- doctor workflow

def test_queue_flow(doctor):
    doc = User.query.filter_by(phone="03111234567").first().doctor
    today = Q.today_pk()
    for t in Token.query.filter_by(doctor_id=doc.id, date=today, status="in_consult"):
        t.status = "done"
    patient = User.query.filter_by(phone="03001234567").first()
    if not Q.works_on(doc, today):
        return
    try:
        tok = Q.book(patient, doc, today)
    except Q.BookingError:
        return                                   # clinic closed at this hour
    db.session.commit()
    while True:
        doctor.post("/clinic/call-next")
        cur = Token.query.filter_by(doctor_id=doc.id, date=today, status="in_consult").first()
        if cur.id == tok.id:
            break
        doctor.post(f"/clinic/token/{cur.id}/done", data={"diagnosis": "x"})
    doctor.post(f"/clinic/token/{tok.id}/done", data={"diagnosis": "Viral fever", "prescription": "Tab Panadol",
                                                      "follow_up_days": "7", "paid": "1"})
    t = db.session.get(Token, tok.id)
    assert t.status == "done" and t.paid and t.follow_up_days == 7 and t.consult_minutes


def test_walk_in(doctor):
    doc = User.query.filter_by(phone="03111234567").first().doctor
    r = doctor.post("/clinic/walk-in", data={"name": "Walk In", "phone": "03219998887", "symptoms": "cough"})
    assert r.status_code == 302
    u = User.query.filter_by(phone="03219998887").first()
    if Q.works_on(doc, Q.today_pk()) and Q.now_pk() < Q.at(Q.today_pk(), doc.end_time):
        assert Token.query.filter_by(patient_id=u.id).count() == 1


def test_doctor_cannot_touch_other_doctors_token(doctor):
    other = Token.query.filter(Token.doctor_id != 1).first()
    assert doctor.post(f"/clinic/token/{other.id}/noshow").status_code == 404


def test_doctor_sees_only_own_patients(doctor):
    stranger = User(name="X", phone="03000000009", role="patient")
    stranger.set_password("xxxxxx")
    db.session.add(stranger)
    db.session.commit()
    assert doctor.get(f"/clinic/patients/{stranger.id}").status_code == 404


def test_plan_upgrade(doctor):
    doctor.post("/clinic/plan/basic")
    assert User.query.filter_by(phone="03111234567").first().doctor.plan == "basic"


# ---------------------------------------------------------------- voice agent

def _talk(client, lines):
    out = None
    for line in lines:
        out = client.post("/api/agent/turn", json={"text": line}).get_json()
    return out


def test_agent_books_in_urdu(patient):
    patient.post("/api/agent/reset")
    out = _talk(patient, ["بچوں کا ڈاکٹر چاہیے", "پہلا"])
    assert out["draft"]["step"] == "date" and out["draft"]["specialty"] == "child"
    out = _talk(patient, ["1", "بخار ہے", "کلینک پر"])
    assert out["draft"]["step"] == "confirm"
    out = _talk(patient, ["جی ہاں"])
    assert out["done"] and out["token"]["number"] >= 1
    tok = Token.query.filter_by(ref=out["token"]["ref"]).first()
    assert tok.channel == "voice" and tok.doctor.specialty == "child"
    state = patient.get("/api/agent/state").get_json()
    assert state["draft"]["step"] == "done" and state["token"]["ref"] == tok.ref


def test_agent_roman_urdu_and_area(app):
    assert agent.find_specialty(agent.normalize("bachay ko khansi hai")) == "child"
    assert agent.find_specialty(agent.normalize("daant mein dard")) == "dental"
    assert agent.find_area(agent.normalize("جی نائن میں")) == "G-9 Markaz"
    assert agent.find_area(agent.normalize("bahria town")) == "Bahria Town Phase 4"
    assert agent.ur_time("17:40") == "شام 5 بج کر 40 منٹ"


def test_openhome_link_and_turn(patient, client):
    patient.post("/api/agent/reset")
    j = patient.get("/api/voice/session").get_json()
    assert j["ws_url"].startswith("wss://") and len(j["code"]) == 6
    anon = client.application.test_client()
    bad = anon.post("/api/voice/link", json={"code": "000000"})
    assert bad.status_code in (400, 401)
    link = anon.post("/api/voice/link", json={"code": j["code"]}).get_json()
    assert link["ok"] and link["speech"]
    assert anon.post("/api/voice/link", json={"code": j["code"]}).status_code == 401      # one-time
    h = {"Authorization": f"Bearer {link['token']}"}
    r = anon.post("/api/voice/turn", json={"text": "دانت میں درد ہے"}, headers=h).get_json()
    assert r["ok"]
    # the patient's page sees the same draft
    assert patient.get("/api/agent/state").get_json()["draft"]["specialty"] == "dental"
    assert anon.post("/api/voice/turn", json={"text": "x"}, headers={"Authorization": "Bearer nope"}).status_code == 401


def test_voice_session_refuses_cross_site(patient):
    r = patient.get("/api/voice/session", headers={"Sec-Fetch-Site": "cross-site"})
    assert r.status_code == 403
