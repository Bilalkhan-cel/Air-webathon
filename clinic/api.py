"""JSON endpoints.

Two ways to talk to the booking agent, one brain (agent.turn):
* Session + CSRF: the /voice page's chat box and mic (`/api/agent/*`, `/api/stt`).
* Bearer: the OpenHome Ability (`/api/voice/link`, `/api/voice/turn`), linked once with a one-time code
  that the /voice page hands to the agent itself.
Either way the draft lives in AgentSession and the page polls `/api/agent/state` to fill the form live.
"""
import secrets
from datetime import timedelta
from functools import wraps
from urllib.parse import urlparse

from flask import Blueprint, current_app, g, jsonify, request
from flask_login import current_user, login_required

from . import agent, llm, speech
from . import queue as Q
from .extensions import csrf, db
from .models import AgentSession, Token, User, hash_token, utcnow
from .ratelimit import limited

bp = Blueprint("api", __name__, url_prefix="/api")

CODE_TTL = timedelta(minutes=10)
SESSION_IDLE = timedelta(minutes=30)


def _bad(error, status=400, **extra):
    return jsonify(ok=False, error=error, **extra), status


def _same_site():
    site = request.headers.get("Sec-Fetch-Site")
    if site and site not in ("same-origin", "none"):
        return False
    origin = request.headers.get("Origin") or request.headers.get("Referer")
    return not (origin and urlparse(origin).netloc != request.host)


def patient_api(view):
    @wraps(view)
    @login_required
    def wrapper(*a, **kw):
        if current_user.role != "patient":
            return _bad("patients_only", 403)
        return view(*a, **kw)
    return wrapper


def current_session(patient, fresh=False):
    s = AgentSession.query.filter_by(patient_id=patient.id).order_by(AgentSession.id.desc()).first()
    if fresh or not s or (s.updated_at and s.updated_at < utcnow() - SESSION_IDLE):
        s = AgentSession(patient_id=patient.id, draft={"step": "specialty"}, transcript=[])
        db.session.add(s)
        db.session.flush()
    return s


def state_payload(s):
    tok = agent.recent_token(s)
    return {"ok": True, "draft": agent.public(s.draft or {}), "transcript": (s.transcript or [])[-20:],
            "token": {"ref": tok.ref, "number": tok.number, "time": tok.est_time, "pay_method": tok.pay_method,
                      "paid": tok.paid} if tok else None,
            "v": f"{s.id}-{len(s.transcript or [])}-{s.token_id or 0}"}


# ---------------------------------------------------------------- booking agent (browser)

@bp.route("/agent/reset", methods=["POST"])
@patient_api
def agent_reset():
    s = current_session(current_user, fresh=True)
    out = agent.turn(s, current_user, "")          # greeting
    db.session.commit()
    return jsonify(speech=out["speech"], **state_payload(s))


@bp.route("/agent/turn", methods=["POST"])
@patient_api
def agent_turn():
    if limited(f"agent:{current_user.id}", 80, 3600):
        return _bad("rate_limited", 429, speech="بہت زیادہ پیغامات۔ تھوڑی دیر بعد کوشش کریں۔")
    text = ((request.get_json(silent=True) or {}).get("text") or "").strip()[:400]
    s = current_session(current_user)
    out = agent.turn(s, current_user, text)
    db.session.commit()
    return jsonify(speech=out["speech"], done=out["done"], **state_payload(s))


@bp.route("/agent/state")
@patient_api
def agent_state():
    s = AgentSession.query.filter_by(patient_id=current_user.id).order_by(AgentSession.id.desc()).first()
    if not s:
        return jsonify(ok=True, draft={}, transcript=[], token=None, v="0")
    return jsonify(state_payload(s))


@bp.route("/stt", methods=["POST"])
@login_required
def stt():
    if not speech.is_configured():
        return _bad("not_configured", 503)
    if limited(f"stt:{current_user.id}", 60, 3600):
        return _bad("rate_limited", 429)
    f = request.files.get("audio")
    if not f:
        return _bad("no_audio")
    data = f.read(speech.MAX_AUDIO_BYTES + 1)
    if not data or len(data) > speech.MAX_AUDIO_BYTES:
        return _bad("too_large", 413)
    try:
        text = speech.transcribe_urdu(data, f.filename or "speech.webm", f.mimetype)
    except speech.SpeechUnavailable:
        return _bad("unavailable", 503)
    return jsonify(ok=True, text=text)


# ---------------------------------------------------------------- OpenHome

@bp.route("/voice/session")
@patient_api
def voice_session():
    """Stream address + a one-time link code bound to this patient's booking session.
    Same-site only and never cached (Vercel can't relay WebSockets, so the browser connects itself)."""
    if not _same_site():
        return _bad("forbidden", 403)
    if limited(f"vsession:{current_user.id}", 30, 3600):
        return _bad("rate_limited", 429)
    key, agent_id = current_app.config.get("OPENHOME_API_KEY"), current_app.config.get("OPENHOME_AGENT_ID")
    if not key or not agent_id:
        return _bad("not_configured", 503)
    s = current_session(current_user)
    code = f"{secrets.randbelow(1_000_000):06d}"
    s.code_hash, s.code_expires = hash_token(code), utcnow() + CODE_TTL
    db.session.commit()
    resp = jsonify(ok=True, ws_url=f"wss://app.openhome.com/websocket/voice-stream/{key}/{agent_id}", code=code,
                   trigger=current_app.config.get("VOICE_TRIGGER_PHRASE"))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@bp.route("/voice/link", methods=["POST"])
@csrf.exempt
def voice_link():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "?").split(",")[0].strip()
    if limited(f"vlink:{ip}", 10, 600) or limited("vlink:all", 600, 3600):
        return _bad("rate_limited", 429, speech="بہت سی کوششیں ہو گئیں۔ تھوڑی دیر بعد کوشش کریں۔")
    code = "".join(ch for ch in str((request.get_json(silent=True) or {}).get("code", "")) if ch.isdigit())
    if len(code) != 6:
        return _bad("bad_code", speech="کوڈ چھ ہندسوں کا ہونا چاہیے۔")
    s = AgentSession.query.filter(AgentSession.code_hash == hash_token(code), AgentSession.code_expires > utcnow()).first()
    if not s:
        return _bad("bad_code", 401, speech="یہ کوڈ درست نہیں یا پرانا ہو گیا ہے۔ صفحہ دوبارہ کھولیں۔")
    raw = secrets.token_urlsafe(32)
    s.code_hash, s.code_expires, s.bearer_hash = None, None, hash_token(raw)
    out = agent.turn(s, db.session.get(User, s.patient_id), "")
    db.session.commit()
    return jsonify(ok=True, token=raw, speech=out["speech"])


def bearer_required(view):
    @wraps(view)
    def wrapper(*a, **kw):
        auth = request.headers.get("Authorization", "")
        raw = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        s = AgentSession.query.filter_by(bearer_hash=hash_token(raw)).first() if raw else None
        if not s or (s.updated_at and s.updated_at < utcnow() - timedelta(hours=2)):
            return _bad("unauthorized", 401, speech="رابطہ ختم ہو گیا ہے۔ ویب سائٹ پر دوبارہ شروع کریں۔")
        if limited(f"voice:{s.id}", 120, 3600):
            return _bad("rate_limited", 429, speech="بہت زیادہ باتیں ہو گئیں۔ تھوڑی دیر بعد کوشش کریں۔")
        g.agent_session, g.patient = s, db.session.get(User, s.patient_id)
        return view(*a, **kw)
    return wrapper


@bp.route("/voice/turn", methods=["POST"])
@csrf.exempt
@bearer_required
def voice_turn():
    text = ((request.get_json(silent=True) or {}).get("text") or "").strip()[:400]
    out = agent.turn(g.agent_session, g.patient, text)
    db.session.commit()
    return jsonify(ok=True, speech=out["speech"], done=out["done"])


# ---------------------------------------------------------------- live token

@bp.route("/token/<ref>")
@login_required
def token_live(ref):
    tok = Token.query.filter_by(ref=(ref or "").upper()).first()
    mine = tok and (tok.patient_id == current_user.id or
                    (current_user.doctor and tok.doctor_id == current_user.doctor.id))
    if not mine:
        return _bad("not_found", 404)
    return jsonify(ok=True, **Q.live(tok))


# ---------------------------------------------------------------- doctor helper (AI)

@bp.route("/clinic/rx-urdu", methods=["POST"])
@login_required
def rx_urdu():
    """Turn the doctor's shorthand prescription into plain Urdu instructions the patient can follow."""
    if current_user.role != "doctor":
        return _bad("doctors_only", 403)
    if not llm.configured():
        return _bad("not_configured", 503)
    if limited(f"rx:{current_user.id}", 60, 3600):
        return _bad("rate_limited", 429)
    data = request.get_json(silent=True) or {}
    rx = (data.get("prescription") or "").strip()[:1500]
    if not rx:
        return _bad("empty")
    system = ("You are a clinic assistant in Pakistan. Rewrite the doctor's prescription shorthand as simple Urdu "
              "instructions for the patient: one line per medicine with when and how many days (e.g. 1+0+1 = صبح ایک، رات ایک; "
              "BD = دن میں دو بار; TDS = تین بار; x5d = پانچ دن). Keep medicine names in English. Do not add new medicines, "
              "doses or medical advice that is not written. Plain text, no markdown.")
    try:
        text = llm.complete(system, rx + ("\nAdvice: " + data.get("advice", "")[:500] if data.get("advice") else ""),
                            max_tokens=400, temperature=0.2)
    except llm.LLMUnavailable:
        return _bad("unavailable", 503)
    return jsonify(ok=True, text=text.strip())
