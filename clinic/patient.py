"""Patient side: find a doctor, book a token (form or voice), follow it live, pay, keep history."""
from datetime import date, timedelta
from functools import wraps

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from . import queue as Q
from . import speech
from .catalog import AREAS, SPECIALTIES, WEEKDAYS, WEEKDAYS_UR
from .extensions import db
from .models import Clinic, Doctor, Payment, Review, Token, User, utcnow
from .ratelimit import limited

bp = Blueprint("patient", __name__)


def patient_required(view):
    @wraps(view)
    @login_required
    def wrapper(*a, **kw):
        if current_user.role != "patient":
            flash("This page is for patients. Log in with a patient account to book.", "error")
            return redirect(url_for("doctor.dashboard"))
        return view(*a, **kw)
    return wrapper


def _own_token(ref):
    tok = Token.query.filter_by(ref=(ref or "").upper()).first()
    if not tok or tok.patient_id != current_user.id:
        abort(404)
    return tok


def doctor_card(d):
    r, n = Q.rating(d)
    nxt = Q.open_dates(d, 1)
    return {"d": d, "rating": r, "reviews": n, "next": nxt[0] if nxt else None}


@bp.app_template_filter("day_label")
def day_label(d):
    from .i18n import current_lang
    if isinstance(d, str):
        d = date.fromisoformat(d)
    today = Q.today_pk()
    ur = current_lang() == "ur"
    if d == today:
        return "آج" if ur else "Today"
    if d == today + timedelta(days=1):
        return "کل" if ur else "Tomorrow"
    if d == today - timedelta(days=1):
        return "گزشتہ کل" if ur else "Yesterday"
    wd = WEEKDAYS[d.weekday()]
    return f"{WEEKDAYS_UR[wd]} {d.day}" if ur else d.strftime("%a %d %b")


@bp.app_template_filter("ampm")
def ampm(hhmm):
    if not hhmm:
        return ""
    h, m = (int(x) for x in hhmm.split(":"))
    return f"{(h % 12) or 12}:{m:02d} {'PM' if h >= 12 else 'AM'}"


@bp.route("/")
def home():
    if current_user.is_authenticated and current_user.role == "doctor":
        return redirect(url_for("doctor.dashboard"))
    spec = request.args.get("spec") if request.args.get("spec") in SPECIALTIES else None
    area = request.args.get("area") if request.args.get("area") in AREAS else None
    q = (request.args.get("q") or "").strip()[:60]
    query = Doctor.query.join(Clinic).join(User, Doctor.user_id == User.id).filter(Doctor.accepting.is_(True))
    if spec:
        query = query.filter(Doctor.specialty == spec)
    if area:
        query = query.filter(Clinic.area == area)
    if q:
        like = f"%{q}%"
        specs = [k for k, s in SPECIALTIES.items() if q.lower() in s["en"].lower() or q in s["ur"]
                 or any(q.lower() == w.lower() for w in s["words"])]
        query = query.filter(or_(User.name.ilike(like), Clinic.name.ilike(like), Clinic.area.ilike(like),
                                 Doctor.specialty.in_(specs) if specs else False))
    cards = [doctor_card(d) for d in query.all()]
    cards.sort(key=lambda c: (c["next"] is None, -(c["rating"] or 0)))
    upcoming = []
    if current_user.is_authenticated:
        upcoming = (Token.query.filter(Token.patient_id == current_user.id, Token.status.in_(Q.ACTIVE),
                                       Token.date >= Q.today_pk()).order_by(Token.date, Token.number).limit(2).all())
    return render_template("patient/home.html", cards=cards, spec=spec, area=area, q=q, areas=AREAS,
                           show_all=request.args.get("all") == "1",
                           ticket=hero_ticket(upcoming[0] if upcoming else None),
                           n_doctors=Doctor.query.filter(Doctor.accepting.is_(True)).count(),
                           n_clinics=Clinic.query.count())


def hero_ticket(mine=None):
    """The ticket in the hero is always real: the visitor's own next token, else the soonest open token today."""
    if mine:
        lv = Q.live(mine)
        d = mine.doctor
        return {"own": True, "ref": mine.ref, "number": mine.number, "doctor": d, "date": mine.date,
                "time": lv["eta"] or mine.est_time, "ahead": lv["ahead"], "avg": lv["avg_min"],
                "strip": queue_strip(d, mine.date, mine.number)}
    today = Q.today_pk().isoformat()
    best = None
    for d in Doctor.query.filter(Doctor.accepting.is_(True)).all():
        opts = Q.open_dates(d, 1)
        if opts and opts[0]["date"] == today and opts[0]["left"]:
            key = (opts[0]["next_time"], -(Q.rating(d)[0] or 0))
            if best is None or key < best[0]:
                best = (key, d, opts[0])
    if not best:
        return None
    _, d, o = best
    ahead = Token.query.filter(Token.doctor_id == d.id, Token.date == Q.today_pk(), Token.status.in_(Q.ACTIVE),
                               Token.number < o["next_number"]).count()
    return {"own": False, "number": o["next_number"], "doctor": d, "date": Q.today_pk(), "time": o["next_time"],
            "ahead": ahead, "avg": Q.avg_minutes(d), "strip": queue_strip(d, Q.today_pk(), o["next_number"])}


def queue_strip(d, day, number):
    """The last few numbers before this token, each with its real state, so the picture matches the sentence."""
    first = max(1, number - 5)
    last = max(number, first + 5)
    status = {t.number: t.status for t in Token.query.filter(Token.doctor_id == d.id, Token.date == day,
                                                             Token.number.between(first, last))}
    strip = []
    for n in range(first, last + 1):
        st = status.get(n)
        if n == number:
            state = "you"
        elif n > number:
            state = "after"
        elif st == "in_consult":
            state = "now"
        elif st == "booked":
            state = "wait"
        elif st == "done":
            state = "done"
        else:                                   # missed, cancelled, or a slot nobody took
            state = "gone"
        strip.append((n, state))
    return strip


@bp.route("/dr/<int:doctor_id>")
def doctor_profile(doctor_id):
    d = db.session.get(Doctor, doctor_id) or abort(404)
    r, n = Q.rating(d)
    reviews = d.reviews.order_by(Review.created_at.desc()).limit(8).all()
    stars = {s: d.reviews.filter(Review.rating == s).count() for s in range(5, 0, -1)}
    return render_template("patient/doctor.html", d=d, rating=r, n_reviews=n, reviews=reviews, star_counts=stars,
                           dates=Q.open_dates(d, 7), avg=Q.avg_minutes(d))


@bp.route("/dr/<int:doctor_id>/book", methods=["POST"])
@patient_required
def book(doctor_id):
    d = db.session.get(Doctor, doctor_id) or abort(404)
    if limited(f"book:{current_user.id}", 15, 3600):
        flash("Too many bookings in an hour. Please try later.", "error")
        return redirect(url_for(".doctor_profile", doctor_id=d.id))
    pay = request.form.get("pay_method", "clinic")
    try:
        tok = Q.book(current_user, d, request.form.get("date", ""), request.form.get("symptoms", ""), pay, "web")
    except (Q.BookingError, ValueError) as e:
        db.session.rollback()
        flash(str(e) if isinstance(e, Q.BookingError) else "Please choose a day.", "error")
        return redirect(url_for(".doctor_profile", doctor_id=d.id))
    db.session.commit()
    if tok.pay_method != "clinic":
        return redirect(url_for(".pay", ref=tok.ref))
    flash(f"Token #{tok.number} booked.", "ok")
    return redirect(url_for(".token", ref=tok.ref))


@bp.route("/token/<ref>")
@patient_required
def token(ref):
    tok = _own_token(ref)
    reviewed = Review.query.filter_by(token_id=tok.id).first()
    return render_template("patient/token.html", tok=tok, live=Q.live(tok), reviewed=reviewed)


@bp.route("/token/<ref>/cancel", methods=["POST"])
@patient_required
def cancel(ref):
    tok = _own_token(ref)
    if tok.status != "booked":
        flash("This token can no longer be cancelled.", "error")
    else:
        tok.status = "cancelled"
        db.session.commit()
        flash("Token cancelled." + (" Your online payment will be refunded." if tok.paid and tok.pay_method != "clinic" else ""), "ok")
    return redirect(url_for(".my_tokens"))


@bp.route("/token/<ref>/pay", methods=["GET", "POST"])
@patient_required
def pay(ref):
    """Sandbox wallet screen. No real money moves; it records a dummy transaction."""
    tok = _own_token(ref)
    if tok.paid:
        return redirect(url_for(".token", ref=tok.ref))
    if tok.status not in Q.ACTIVE:
        abort(404)
    method = request.values.get("method", tok.pay_method if tok.pay_method != "clinic" else "jazzcash")
    method = method if method in ("jazzcash", "easypaisa") else "jazzcash"
    if request.method == "POST":
        wallet = "".join(ch for ch in request.form.get("wallet", "") if ch.isdigit())
        if len(wallet) != 11 or not wallet.startswith("03"):
            flash("Enter the 11-digit mobile wallet number (03…).", "error")
            return render_template("patient/pay.html", tok=tok, method=method)
        tok.pay_method, tok.paid = method, True
        p = Payment(token_id=tok.id, method=method, amount=tok.amount)
        db.session.add(p)
        db.session.commit()
        flash(f"Paid Rs {tok.amount:,} (sandbox, {p.txn}).", "ok")
        return redirect(url_for(".token", ref=tok.ref))
    return render_template("patient/pay.html", tok=tok, method=method)


@bp.route("/token/<ref>/review", methods=["POST"])
@patient_required
def review(ref):
    tok = _own_token(ref)
    if tok.status != "done" or Review.query.filter_by(token_id=tok.id).first():
        abort(400)
    try:
        rating = max(1, min(5, int(request.form.get("rating", 0))))
    except ValueError:
        abort(400)
    db.session.add(Review(doctor_id=tok.doctor_id, patient_id=current_user.id, token_id=tok.id, rating=rating,
                          comment=(request.form.get("comment") or "").strip()[:400]))
    db.session.commit()
    flash("Thank you for your review.", "ok")
    return redirect(url_for(".token", ref=tok.ref))


@bp.route("/my")
@patient_required
def my_tokens():
    mine = Token.query.filter(Token.patient_id == current_user.id)
    upcoming = mine.filter(Token.status.in_(Q.ACTIVE), Token.date >= Q.today_pk()).order_by(Token.date, Token.number).all()
    past = (mine.filter(or_(Token.status.in_(("done", "no_show", "cancelled")), Token.date < Q.today_pk()))
            .order_by(Token.date.desc(), Token.number.desc()).limit(40).all())
    due = [t for t in past if t.status == "done" and t.follow_up_days
           and t.date + timedelta(days=t.follow_up_days) >= Q.today_pk() - timedelta(days=3)]
    return render_template("patient/my.html", upcoming=[(t, Q.live(t)) for t in upcoming], past=past, due=due,
                           timedelta=timedelta)


@bp.route("/voice")
@patient_required
def voice():
    cfg = current_app.config
    return render_template("patient/voice.html", openhome=bool(cfg.get("OPENHOME_API_KEY") and cfg.get("OPENHOME_AGENT_ID")),
                           trigger=cfg.get("VOICE_TRIGGER_PHRASE"), stt_server=speech.is_configured(),
                           specialties=SPECIALTIES)


@bp.route("/profile", methods=["GET", "POST"])
@patient_required
def profile():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()[:80]
        if len(name) >= 2:
            current_user.name = name
        g = request.form.get("gender")
        current_user.gender = g if g in ("m", "f") else current_user.gender
        try:
            current_user.age = max(0, min(120, int(request.form.get("age")))) if request.form.get("age") else current_user.age
        except ValueError:
            pass
        db.session.commit()
        flash("Saved.", "ok")
        return redirect(url_for(".profile"))
    return render_template("patient/profile.html", since=utcnow())
