"""Shifa Q data model: small clinics, their doctors, patients, tokens, payments, reviews."""
import hashlib
import secrets
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_token(raw):
    return hashlib.sha256((raw or "").encode()).hexdigest()


class User(UserMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = {"sqlite_autoincrement": True}
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(15), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(10), default="patient")        # patient | doctor
    lang = db.Column(db.String(2), default="en")
    gender = db.Column(db.String(1), nullable=True)
    age = db.Column(db.Integer, nullable=True)
    session_key = db.Column(db.String(32), default=lambda: secrets.token_hex(16))   # rotates on logout
    created_at = db.Column(db.DateTime, default=utcnow)

    doctor = db.relationship("Doctor", back_populates="user", uselist=False)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    def get_id(self):
        return f"{self.id}:{self.session_key}"


class Clinic(db.Model):
    __tablename__ = "clinics"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    area = db.Column(db.String(60), nullable=False)
    city = db.Column(db.String(30), default="Islamabad")
    address = db.Column(db.String(200), default="")
    phone = db.Column(db.String(20), default="")
    lat = db.Column(db.Float, nullable=True)
    lng = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    doctors = db.relationship("Doctor", back_populates="clinic")

    @property
    def map_embed(self):
        if self.lat is None:
            return None
        return f"https://maps.google.com/maps?q={self.lat},{self.lng}&z=15&output=embed"

    @property
    def directions(self):
        if self.lat is None:
            return None
        return f"https://www.google.com/maps/dir/?api=1&destination={self.lat},{self.lng}"


class Doctor(db.Model):
    __tablename__ = "doctors"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    clinic_id = db.Column(db.Integer, db.ForeignKey("clinics.id"), nullable=False)
    specialty = db.Column(db.String(30), nullable=False)       # key from SPECIALTIES
    qualification = db.Column(db.String(120), default="MBBS")
    pmdc = db.Column(db.String(20), default="")
    experience = db.Column(db.Integer, default=5)
    fee = db.Column(db.Integer, default=1500)
    start_time = db.Column(db.String(5), default="17:00")
    end_time = db.Column(db.String(5), default="21:00")
    slot_min = db.Column(db.Integer, default=10)               # planned minutes per patient
    max_tokens = db.Column(db.Integer, default=30)
    days = db.Column(db.String(30), default="Mon,Tue,Wed,Thu,Fri,Sat")
    bio = db.Column(db.Text, default="")
    languages = db.Column(db.String(60), default="Urdu, English")
    accepting = db.Column(db.Boolean, default=True)
    plan = db.Column(db.String(10), default="trial")           # trial | basic | pro
    plan_until = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    user = db.relationship("User", back_populates="doctor")
    clinic = db.relationship("Clinic", back_populates="doctors")
    tokens = db.relationship("Token", back_populates="doctor", lazy="dynamic")
    reviews = db.relationship("Review", back_populates="doctor", lazy="dynamic")

    @property
    def name(self):
        return self.user.name

    @property
    def day_list(self):
        return [d.strip() for d in (self.days or "").split(",") if d.strip()]


class Token(db.Model):
    """One booking = one token number for one doctor on one day."""
    __tablename__ = "tokens"
    id = db.Column(db.Integer, primary_key=True)
    ref = db.Column(db.String(8), unique=True, default=lambda: secrets.token_hex(4).upper())
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    number = db.Column(db.Integer, nullable=False)
    est_time = db.Column(db.String(5), default="")             # planned time at booking
    status = db.Column(db.String(12), default="booked")        # booked | in_consult | done | no_show | cancelled
    symptoms = db.Column(db.String(300), default="")
    channel = db.Column(db.String(6), default="web")           # web | voice
    pay_method = db.Column(db.String(12), default="clinic")    # clinic | jazzcash | easypaisa
    paid = db.Column(db.Boolean, default=False)
    amount = db.Column(db.Integer, default=0)
    diagnosis = db.Column(db.String(300), default="")
    prescription = db.Column(db.Text, default="")
    advice = db.Column(db.Text, default="")
    follow_up_days = db.Column(db.Integer, nullable=True)
    called_at = db.Column(db.DateTime, nullable=True)
    done_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    doctor = db.relationship("Doctor", back_populates="tokens")
    patient = db.relationship("User")

    __table_args__ = (db.UniqueConstraint("doctor_id", "date", "number", name="uq_token_number"),)

    @property
    def consult_minutes(self):
        if self.called_at and self.done_at:
            return max((self.done_at - self.called_at).total_seconds() / 60, 1)
        return None


class Payment(db.Model):
    """Dummy online payment (sandbox screen, no real money)."""
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    token_id = db.Column(db.Integer, db.ForeignKey("tokens.id"), nullable=False)
    method = db.Column(db.String(12), nullable=False)
    amount = db.Column(db.Integer, nullable=False)
    txn = db.Column(db.String(16), default=lambda: "TXN" + secrets.token_hex(5).upper())
    created_at = db.Column(db.DateTime, default=utcnow)


class Review(db.Model):
    __tablename__ = "reviews"
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    token_id = db.Column(db.Integer, db.ForeignKey("tokens.id"), unique=True, nullable=True)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.String(400), default="")
    created_at = db.Column(db.DateTime, default=utcnow)

    doctor = db.relationship("Doctor", back_populates="reviews")
    patient = db.relationship("User")


class AgentSession(db.Model):
    """A voice/chat booking in progress. The browser polls it and fills the form live."""
    __tablename__ = "agent_sessions"
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    draft = db.Column(db.JSON, default=dict)                  # specialty, doctor_id, date, symptoms, pay_method, step
    transcript = db.Column(db.JSON, default=list)             # [{role, text}]
    token_id = db.Column(db.Integer, db.ForeignKey("tokens.id"), nullable=True)
    code_hash = db.Column(db.String(64), nullable=True, index=True)   # one-time link code for the OpenHome Ability
    code_expires = db.Column(db.DateTime, nullable=True)
    bearer_hash = db.Column(db.String(64), nullable=True, index=True)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    created_at = db.Column(db.DateTime, default=utcnow)


class RateEvent(db.Model):
    __tablename__ = "rate_events"
    id = db.Column(db.Integer, primary_key=True)
    bucket = db.Column(db.String(80), index=True)
    ts = db.Column(db.DateTime, default=utcnow, index=True)
