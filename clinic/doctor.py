"""Doctor side: today's queue, visit notes, patient history, earnings, analytics, settings, plan."""
import re
import secrets
from collections import Counter
from datetime import timedelta
from functools import wraps

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from . import queue as Q
from .auth import TIME, norm_phone
from .catalog import PLANS, SPECIALTIES, WEEKDAYS
from .extensions import db
from .models import Payment, Review, Token, User, utcnow

bp = Blueprint("doctor", __name__, url_prefix="/clinic")


def doctor_required(view):
    @wraps(view)
    @login_required
    def wrapper(*a, **kw):
        if current_user.role != "doctor" or not current_user.doctor:
            return redirect(url_for("patient.home"))
        return view(current_user.doctor, *a, **kw)
    return wrapper


def _my_token(doc, token_id):
    tok = db.session.get(Token, token_id)
    if not tok or tok.doctor_id != doc.id:
        abort(404)
    return tok


def _int(v, lo, hi, default):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


def plan_usage(doc):
    """Tokens used this month against the plan's allowance."""
    start = Q.today_pk().replace(day=1)
    used = doc.tokens.filter(Token.date >= start, Token.status != "cancelled").count()
    limit = PLANS[doc.plan]["tokens"] if doc.plan in PLANS else None
    return used, limit


def today_view(doc):
    today = Q.today_pk()
    toks = doc.tokens.filter(Token.date == today, Token.status != "cancelled").order_by(Token.number).all()
    current = next((t for t in toks if t.status == "in_consult"), None)
    waiting = [t for t in toks if t.status == "booked"]
    done = [t for t in toks if t.status in ("done", "no_show")]
    earned = sum(t.amount for t in toks if t.paid)
    pending = sum(t.amount for t in toks if not t.paid and t.status != "no_show")
    return {"toks": toks, "current": current, "waiting": waiting, "done": done, "earned": earned, "pending": pending,
            "seen": sum(1 for t in done if t.status == "done"), "no_show": sum(1 for t in done if t.status == "no_show")}


def queue_version(doc):
    """Changes whenever today's queue changes, so the dashboard knows to refresh."""
    today = Q.today_pk()
    row = db.session.query(func.count(Token.id), func.max(Token.id), func.sum(Token.paid)).filter(
        Token.doctor_id == doc.id, Token.date == today).one()
    states = "".join(s for (s,) in db.session.query(Token.status).filter(Token.doctor_id == doc.id, Token.date == today)
                     .order_by(Token.number))
    return f"{row[0]}-{row[1]}-{row[2]}-{hash(states) & 0xffff}"


@bp.route("/")
@doctor_required
def dashboard(doc):
    v = today_view(doc)
    history = []
    if v["current"]:
        history = (Token.query.filter(Token.patient_id == v["current"].patient_id, Token.status == "done",
                                      Token.id != v["current"].id).order_by(Token.date.desc()).limit(5).all())
    used, limit = plan_usage(doc)
    r, n = Q.rating(doc)
    avg = Q.avg_minutes(doc)
    base = max(Q.now_pk(), Q.at(Q.today_pk(), doc.start_time))
    lead = 1 if v["current"] else 0
    etas = {t.id: (base + timedelta(minutes=(i + lead) * avg)).strftime("%H:%M") for i, t in enumerate(v["waiting"])}
    return render_template("doctor/dashboard.html", doc=doc, v=v, history=history, avg=avg, etas=etas,
                           risk={t.patient_id: Q.no_show_risk(t.patient) for t in v["toks"]},
                           used=used, limit=limit, rating=r, n_reviews=n, version=queue_version(doc),
                           now=Q.now_pk(), clinic_open=Q.works_on(doc, Q.today_pk()))


@bp.route("/queue/version")
@doctor_required
def version(doc):
    return jsonify(v=queue_version(doc))


def _start_next(doc):
    v = today_view(doc)
    if v["current"]:
        flash(f"Finish token #{v['current'].number} first.", "error")
    elif not v["waiting"]:
        flash("No one is waiting.", "ok")
    else:
        tok = v["waiting"][0]
        tok.status, tok.called_at = "in_consult", utcnow()
        db.session.commit()


@bp.route("/call-next", methods=["POST"])
@doctor_required
def call_next(doc):
    _start_next(doc)
    return redirect(url_for(".dashboard"))


@bp.route("/token/<int:token_id>/call", methods=["POST"])
@doctor_required
def call(doc, token_id):
    tok = _my_token(doc, token_id)
    v = today_view(doc)
    if v["current"]:
        flash(f"Finish token #{v['current'].number} first.", "error")
    elif tok.status == "booked" and tok.date == Q.today_pk():
        tok.status, tok.called_at = "in_consult", utcnow()
        db.session.commit()
    return redirect(url_for(".dashboard"))


@bp.route("/token/<int:token_id>/done", methods=["POST"])
@doctor_required
def done(doc, token_id):
    tok = _my_token(doc, token_id)
    if tok.status != "in_consult":
        abort(400)
    f = request.form
    tok.diagnosis = (f.get("diagnosis") or "").strip()[:300]
    tok.prescription = (f.get("prescription") or "").strip()[:3000]
    tok.advice = (f.get("advice") or "").strip()[:2000]
    tok.follow_up_days = _int(f.get("follow_up_days"), 1, 365, None) if f.get("follow_up_days") else None
    if f.get("paid"):
        tok.paid = True
    tok.status, tok.done_at = "done", utcnow()
    db.session.commit()
    if f.get("next"):
        _start_next(doc)
    return redirect(url_for(".dashboard"))


@bp.route("/token/<int:token_id>/noshow", methods=["POST"])
@doctor_required
def noshow(doc, token_id):
    tok = _my_token(doc, token_id)
    if tok.status in Q.ACTIVE:
        tok.status = "no_show"
        db.session.commit()
    return redirect(url_for(".dashboard"))


@bp.route("/token/<int:token_id>/paid", methods=["POST"])
@doctor_required
def mark_paid(doc, token_id):
    tok = _my_token(doc, token_id)
    if not tok.paid:
        tok.paid = True
        db.session.commit()
    return redirect(request.referrer if request.referrer and request.host in request.referrer else url_for(".dashboard"))


@bp.route("/walk-in", methods=["POST"])
@doctor_required
def walk_in(doc):
    """Patient at the counter without the app: the receptionist gives them a token here."""
    name = (request.form.get("name") or "").strip()[:80]
    phone = norm_phone(request.form.get("phone"))
    if len(name) < 2 or not phone:
        flash("Enter the patient's name and a mobile number like 03001234567.", "error")
        return redirect(url_for(".dashboard"))
    user = User.query.filter_by(phone=phone).first()
    if user and user.role != "patient":
        flash("That number belongs to a doctor account.", "error")
        return redirect(url_for(".dashboard"))
    if not user:
        user = User(name=name, phone=phone, role="patient")
        user.set_password(secrets.token_urlsafe(12))      # they can reset later; the token works without login
        db.session.add(user)
        db.session.flush()
    try:
        tok = Q.book(user, doc, Q.today_pk(), request.form.get("symptoms", ""), "clinic", "web")
    except Q.BookingError as e:
        db.session.rollback()
        flash(str(e), "error")
        return redirect(url_for(".dashboard"))
    db.session.commit()
    flash(f"Walk-in token #{tok.number} for {user.name}, about {tok.est_time}.", "ok")
    return redirect(url_for(".dashboard"))


@bp.route("/patients/<int:patient_id>")
@doctor_required
def patient(doc, patient_id):
    p = db.session.get(User, patient_id)
    visits = (Token.query.filter(Token.patient_id == patient_id, Token.doctor_id == doc.id)
              .order_by(Token.date.desc(), Token.number.desc()).all()) if p else []
    if not visits:
        abort(404)                      # doctors only see patients who booked with them
    return render_template("doctor/patient.html", doc=doc, p=p, visits=visits, risk=Q.no_show_risk(p))


@bp.route("/patients")
@doctor_required
def patients(doc):
    q = (request.args.get("q") or "").strip()[:40]
    rows = (db.session.query(User, func.count(Token.id), func.max(Token.date))
            .join(Token, Token.patient_id == User.id).filter(Token.doctor_id == doc.id, Token.status != "cancelled"))
    if q:
        rows = rows.filter((User.name.ilike(f"%{q}%")) | (User.phone.ilike(f"%{q}%")))
    rows = rows.group_by(User.id).order_by(func.max(Token.date).desc()).limit(100).all()
    return render_template("doctor/patients.html", doc=doc, rows=rows, q=q)


@bp.route("/earnings")
@doctor_required
def earnings(doc):
    today = Q.today_pk()
    month_start = today.replace(day=1)
    paid = doc.tokens.filter(Token.paid.is_(True), Token.status != "cancelled")
    month = paid.filter(Token.date >= month_start).all()
    by_method = Counter()
    for t in month:
        by_method["online" if t.pay_method in ("jazzcash", "easypaisa") else "clinic"] += t.amount
    unpaid = (doc.tokens.filter(Token.paid.is_(False), Token.status == "done").order_by(Token.date.desc()).limit(20).all())
    days = []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        days.append({"d": d, "amt": sum(t.amount for t in month if t.date == d) if d >= month_start else
                     sum(t.amount for t in paid.filter(Token.date == d).all())})
    online = (db.session.query(Payment, Token).join(Token, Payment.token_id == Token.id)
              .filter(Token.doctor_id == doc.id).order_by(Payment.created_at.desc()).limit(15).all())
    return render_template("doctor/earnings.html", doc=doc, today_amt=sum(t.amount for t in month if t.date == today),
                           month_amt=sum(t.amount for t in month), by_method=by_method, unpaid=unpaid, days=days,
                           peak=max([x["amt"] for x in days] + [1]), online=online)


@bp.route("/analytics")
@doctor_required
def analytics(doc):
    today = Q.today_pk()
    since = today - timedelta(days=29)
    toks = doc.tokens.filter(Token.date >= since, Token.date <= today, Token.status != "cancelled").all()
    days = []
    for i in range(13, -1, -1):
        d = today - timedelta(days=i)
        days.append({"d": d, "n": sum(1 for t in toks if t.date == d and t.status == "done")})
    closed = [t for t in toks if t.status in ("done", "no_show")]
    no_show = round(100 * sum(1 for t in closed if t.status == "no_show") / len(closed)) if closed else 0
    hours = Counter(t.called_at.hour + 5 for t in toks if t.called_at)        # PK time
    hours = {h % 24: hours[h] for h in sorted(hours)}
    channels = Counter(t.channel for t in toks)
    online = sum(1 for t in toks if t.pay_method != "clinic")
    returning = Counter(t.patient_id for t in toks)
    r, n = Q.rating(doc)
    recent_reviews = doc.reviews.order_by(Review.created_at.desc()).limit(5).all()
    return render_template("doctor/analytics.html", doc=doc, days=days, peak=max([x["n"] for x in days] + [1]),
                           total=len(toks), seen=sum(1 for t in toks if t.status == "done"), no_show=no_show,
                           avg=Q.avg_minutes(doc), hours=hours, hour_peak=max(list(hours.values()) + [1]),
                           channels=channels, online_pct=round(100 * online / len(toks)) if toks else 0,
                           returning=sum(1 for c in returning.values() if c > 1), unique=len(returning),
                           rating=r, n_reviews=n, reviews=recent_reviews)


@bp.route("/settings", methods=["GET", "POST"])
@doctor_required
def settings(doc):
    if request.method == "POST":
        f = request.form
        start, end = f.get("start_time", doc.start_time), f.get("end_time", doc.end_time)
        days = [d for d in f.getlist("days") if d in WEEKDAYS]
        if not (TIME.match(start) and TIME.match(end)) or start >= end:
            flash("Closing time must be after opening time.", "error")
        elif not days:
            flash("Choose at least one day.", "error")
        else:
            doc.start_time, doc.end_time, doc.days = start, end, ",".join(days)
            doc.fee = _int(f.get("fee"), 0, 50000, doc.fee)
            doc.slot_min = _int(f.get("slot_min"), 3, 60, doc.slot_min)
            doc.max_tokens = _int(f.get("max_tokens"), 1, 200, doc.max_tokens)
            doc.accepting = bool(f.get("accepting"))
            doc.qualification = (f.get("qualification") or doc.qualification).strip()[:120]
            doc.experience = _int(f.get("experience"), 0, 60, doc.experience)
            doc.bio = (f.get("bio") or "").strip()[:800]
            c = doc.clinic
            c.name = (f.get("clinic_name") or c.name).strip()[:120]
            c.address = (f.get("address") or c.address).strip()[:200]
            c.phone = re.sub(r"[^\d+\- ]", "", f.get("clinic_phone") or c.phone)[:20]
            db.session.commit()
            flash("Settings saved.", "ok")
            return redirect(url_for(".settings"))
    return render_template("doctor/settings.html", doc=doc, weekdays=WEEKDAYS, specialties=SPECIALTIES)


@bp.route("/plan")
@doctor_required
def plan(doc):
    used, limit = plan_usage(doc)
    return render_template("doctor/plan.html", doc=doc, plans=PLANS, used=used, limit=limit)


@bp.route("/plan/<key>", methods=["POST"])
@doctor_required
def change_plan(doc, key):
    if key not in PLANS:
        abort(404)
    doc.plan = key
    doc.plan_until = utcnow() + timedelta(days=30)
    db.session.commit()
    flash(f"You're on {PLANS[key]['name']} now (sandbox billing, nothing charged).", "ok")
    return redirect(url_for(".plan"))
