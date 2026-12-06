"""Phone + password login for patients and doctors. Doctors register their clinic in the same step."""
import re
import secrets
from urllib.parse import urlparse

from flask import Blueprint, flash, make_response, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .catalog import AREAS, SPECIALTIES, WEEKDAYS
from .extensions import db
from .models import Clinic, Doctor, User
from .ratelimit import limited

bp = Blueprint("auth", __name__)

TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def norm_phone(raw):
    p = re.sub(r"[^\d+]", "", raw or "")
    if p.startswith("+92"):
        p = "0" + p[3:]
    elif p.startswith("92") and len(p) == 12:
        p = "0" + p[2:]
    return p if re.fullmatch(r"03\d{9}", p) else None


def _home_for(user):
    return url_for("doctor.dashboard") if user.role == "doctor" else url_for("patient.home")


def _safe_next(target):
    if not target:
        return None
    u = urlparse(target)
    if u.scheme or u.netloc or not target.startswith("/") or target.startswith("//"):
        return None
    return target


def _int(v, lo, hi, default):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(_home_for(current_user))
    if request.method == "POST":
        if limited(f"login:{request.remote_addr}", 12, 300):
            flash("Too many attempts. Please wait a few minutes.", "error")
            return render_template("auth/login.html"), 429
        phone = norm_phone(request.form.get("phone"))
        user = User.query.filter_by(phone=phone).first() if phone else None
        if not user or not user.check_password(request.form.get("password", "")):
            flash("Wrong mobile number or password.", "error")
            return render_template("auth/login.html", phone=request.form.get("phone", "")), 401
        login_user(user, remember=True)
        return redirect(_safe_next(request.args.get("next")) or _home_for(user))
    return render_template("auth/login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(_home_for(current_user))
    if request.method == "POST":
        if limited(f"register:{request.remote_addr}", 6, 600):
            flash("Too many sign-ups from here. Please try later.", "error")
            return render_template("auth/register.html"), 429
        name = (request.form.get("name") or "").strip()[:80]
        phone = norm_phone(request.form.get("phone"))
        pw = request.form.get("password", "")
        err = None
        if len(name) < 2:
            err = "Please enter your name."
        elif not phone:
            err = "Enter a mobile number like 03001234567."
        elif len(pw) < 6:
            err = "Password must be at least 6 characters."
        elif User.query.filter_by(phone=phone).first():
            err = "This number already has an account. Please log in."
        if err:
            flash(err, "error")
            return render_template("auth/register.html", form=request.form), 400
        user = User(name=name, phone=phone, role="patient", lang=session.get("lang", "en"),
                    gender=request.form.get("gender") if request.form.get("gender") in ("m", "f") else None,
                    age=_int(request.form.get("age"), 0, 120, None) if request.form.get("age") else None)
        user.set_password(pw)
        db.session.add(user)
        db.session.commit()
        login_user(user, remember=True)
        return redirect(url_for("patient.home"))
    return render_template("auth/register.html", form={})


@bp.route("/doctor/register", methods=["GET", "POST"])
def doctor_register():
    if current_user.is_authenticated:
        return redirect(_home_for(current_user))
    ctx = {"areas": AREAS, "specialties": SPECIALTIES, "weekdays": WEEKDAYS}
    if request.method == "POST":
        if limited(f"register:{request.remote_addr}", 6, 600):
            flash("Too many sign-ups from here. Please try later.", "error")
            return render_template("auth/doctor_register.html", form=request.form, **ctx), 429
        f = request.form
        name = (f.get("name") or "").strip()[:80]
        if name and not name.lower().startswith("dr"):
            name = "Dr. " + name
        phone = norm_phone(f.get("phone"))
        pw = f.get("password", "")
        clinic_name = (f.get("clinic_name") or "").strip()[:120]
        area = f.get("area")
        spec = f.get("specialty")
        start, end = f.get("start_time", "17:00"), f.get("end_time", "21:00")
        days = [d for d in f.getlist("days") if d in WEEKDAYS]
        err = None
        if len(name) < 5:
            err = "Please enter your full name."
        elif not phone:
            err = "Enter a mobile number like 03001234567."
        elif len(pw) < 6:
            err = "Password must be at least 6 characters."
        elif User.query.filter_by(phone=phone).first():
            err = "This number already has an account. Please log in."
        elif len(clinic_name) < 3:
            err = "Please enter your clinic's name."
        elif area not in AREAS:
            err = "Please choose your clinic's area."
        elif spec not in SPECIALTIES:
            err = "Please choose your speciality."
        elif not (TIME.match(start) and TIME.match(end)) or start >= end:
            err = "Clinic closing time must be after opening time."
        elif not days:
            err = "Choose at least one day you sit in the clinic."
        if err:
            flash(err, "error")
            return render_template("auth/doctor_register.html", form=f, **ctx), 400
        city, lat, lng = AREAS[area]
        user = User(name=name, phone=phone, role="doctor", lang="en")
        user.set_password(pw)
        clinic = Clinic(name=clinic_name, area=area, city=city, address=(f.get("address") or "").strip()[:200] or f"{area}, {city}",
                        phone=(f.get("clinic_phone") or phone)[:20], lat=lat, lng=lng)
        db.session.add_all([user, clinic])
        db.session.flush()
        db.session.add(Doctor(user_id=user.id, clinic_id=clinic.id, specialty=spec,
                              qualification=(f.get("qualification") or "MBBS").strip()[:120],
                              pmdc=(f.get("pmdc") or "").strip()[:20], experience=_int(f.get("experience"), 0, 60, 5),
                              fee=_int(f.get("fee"), 0, 50000, 1500), start_time=start, end_time=end,
                              slot_min=_int(f.get("slot_min"), 3, 60, 10), max_tokens=_int(f.get("max_tokens"), 1, 200, 30),
                              days=",".join(days), bio=(f.get("bio") or "").strip()[:800]))
        db.session.commit()
        login_user(user, remember=True)
        flash("Welcome to Shifa Q. Your clinic is live and patients can book now.", "ok")
        return redirect(url_for("doctor.dashboard"))
    return render_template("auth/doctor_register.html", form={"start_time": "17:00", "end_time": "21:00",
                                                              "slot_min": 10, "max_tokens": 30, "fee": 1500}, **ctx)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    current_user.session_key = secrets.token_hex(16)     # kills every remembered login for this account
    db.session.commit()
    logout_user()
    return redirect(url_for("auth.login"))


@bp.route("/lang/<code>", methods=["POST"])
def set_lang(code):
    code = code if code in ("en", "ur") else "en"
    session["lang"] = code
    if current_user.is_authenticated:
        current_user.lang = code
        db.session.commit()
    resp = make_response(redirect(_safe_next(request.form.get("next")) or url_for("patient.home")))
    resp.set_cookie("lang", code, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return resp
