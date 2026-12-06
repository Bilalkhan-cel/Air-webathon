"""Tokens, live queue and wait-time estimates. Pakistan time (UTC+5) everywhere."""
from datetime import date, datetime, timedelta

from sqlalchemy import func

from .catalog import WEEKDAYS
from .extensions import db
from .models import Review, Token, utcnow

ACTIVE = ("booked", "in_consult")


class BookingError(Exception):
    pass


def now_pk():
    return utcnow() + timedelta(hours=5)


def today_pk():
    return now_pk().date()


def _hm(s):
    h, m = (int(x) for x in s.split(":"))
    return h, m


def at(d, hhmm):
    h, m = _hm(hhmm)
    return datetime(d.year, d.month, d.day, h, m)


def avg_minutes(doctor):
    """Learned from this doctor's real consultations (last 40), else the planned slot."""
    rows = (Token.query.filter(Token.doctor_id == doctor.id, Token.status == "done",
                               Token.called_at.isnot(None), Token.done_at.isnot(None))
            .order_by(Token.done_at.desc()).limit(40).all())
    mins = [t.consult_minutes for t in rows if t.consult_minutes]
    if len(mins) >= 5:
        mins.sort()
        trimmed = mins[len(mins) // 10: len(mins) - len(mins) // 10] or mins
        return round(sum(trimmed) / len(trimmed), 1)
    return float(doctor.slot_min)


def works_on(doctor, d):
    return WEEKDAYS[d.weekday()] in doctor.day_list


def booked_count(doctor, d):
    return Token.query.filter(Token.doctor_id == doctor.id, Token.date == d, Token.status != "cancelled").count()


def next_number(doctor, d):
    n = db.session.query(func.max(Token.number)).filter(Token.doctor_id == doctor.id, Token.date == d).scalar()
    return (n or 0) + 1


def planned_time(doctor, d, number):
    t = at(d, doctor.start_time) + timedelta(minutes=(number - 1) * doctor.slot_min)
    return t.strftime("%H:%M")


def open_dates(doctor, days=7):
    """Next days this doctor sits, with tokens left and the next token's time."""
    out, d = [], today_pk()
    now = now_pk()
    for i in range(days + 7):
        day = d + timedelta(days=i)
        if len(out) >= days:
            break
        if not works_on(doctor, day):
            continue
        if day == d and now >= at(day, doctor.end_time) - timedelta(minutes=doctor.slot_min):
            continue
        left = doctor.max_tokens - booked_count(doctor, day)
        nxt = next_number(doctor, day)
        out.append({"date": day.isoformat(), "label": "Today" if day == d else ("Tomorrow" if i == 1 else day.strftime("%a %d %b")),
                    "weekday": WEEKDAYS[day.weekday()], "left": max(left, 0), "next_number": nxt,
                    "next_time": estimate_for_new(doctor, day, nxt)})
    return out


def estimate_for_new(doctor, day, number):
    """Time a new token would be seen: live queue for today, plan for later days."""
    if day == today_pk():
        ahead = Token.query.filter(Token.doctor_id == doctor.id, Token.date == day, Token.status.in_(ACTIVE)).count()
        start = max(now_pk(), at(day, doctor.start_time))
        return (start + timedelta(minutes=ahead * avg_minutes(doctor))).strftime("%H:%M")
    return planned_time(doctor, day, number)


def book(patient, doctor, day, symptoms="", pay_method="clinic", channel="web"):
    if isinstance(day, str):
        day = date.fromisoformat(day)
    if not doctor.accepting:
        raise BookingError("This doctor is not taking bookings right now.")
    if day < today_pk() or day > today_pk() + timedelta(days=14):
        raise BookingError("Please choose a day within the next two weeks.")
    if not works_on(doctor, day):
        raise BookingError("The doctor does not sit on that day.")
    if day == today_pk() and now_pk() >= at(day, doctor.end_time):
        raise BookingError("Today's clinic time is over. Please choose another day.")
    dup = Token.query.filter(Token.doctor_id == doctor.id, Token.patient_id == patient.id, Token.date == day,
                             Token.status.in_(ACTIVE)).first()
    if dup:
        raise BookingError(f"You already have token #{dup.number} for this day.")
    if booked_count(doctor, day) >= doctor.max_tokens:
        raise BookingError("All tokens for this day are taken.")
    if pay_method not in ("clinic", "jazzcash", "easypaisa"):
        pay_method = "clinic"
    number = next_number(doctor, day)
    tok = Token(doctor_id=doctor.id, patient_id=patient.id, date=day, number=number,
                est_time=estimate_for_new(doctor, day, number), symptoms=(symptoms or "")[:300],
                channel=channel, pay_method=pay_method, amount=doctor.fee)
    db.session.add(tok)
    db.session.flush()
    return tok


def live(token):
    """Where this token stands right now."""
    doctor = token.doctor
    day_tokens = Token.query.filter(Token.doctor_id == doctor.id, Token.date == token.date)
    serving = day_tokens.filter(Token.status == "in_consult").order_by(Token.number).first()
    last_done = day_tokens.filter(Token.status.in_(("done", "no_show"))).order_by(Token.number.desc()).first()
    ahead = day_tokens.filter(Token.status.in_(ACTIVE), Token.number < token.number).count()
    avg = avg_minutes(doctor)
    if token.status in ("done", "no_show", "cancelled"):
        eta = None
    elif token.date == today_pk():
        start = max(now_pk(), at(token.date, doctor.start_time))
        eta = (start + timedelta(minutes=ahead * avg)).strftime("%H:%M")
    else:
        eta = planned_time(doctor, token.date, token.number)
    return {"ref": token.ref, "number": token.number, "status": token.status,
            "serving": serving.number if serving else (last_done.number if last_done else None),
            "ahead": ahead, "eta": eta, "avg_min": avg, "date": token.date.isoformat(),
            "is_today": token.date == today_pk(), "your_turn": token.status == "in_consult",
            "soon": token.status == "booked" and ahead <= 2 and token.date == today_pk()}


def rating(doctor):
    avg, n = db.session.query(func.avg(Review.rating), func.count(Review.id)).filter(Review.doctor_id == doctor.id).one()
    return (round(float(avg), 1) if avg else None), int(n or 0)


def no_show_risk(patient):
    """Share of this patient's past tokens that were no-shows (simple, explainable)."""
    past = Token.query.filter(Token.patient_id == patient.id, Token.status.in_(("done", "no_show"))).all()
    if len(past) < 2:
        return 0
    return round(100 * sum(1 for t in past if t.status == "no_show") / len(past))
