"""Booking brain for the Urdu voice agent and the on-page chat (PassQ pattern).

Each turn: understand what the patient said (keywords first, Groq when unsure), merge it into
the booking draft, then ask for the next missing piece. The web form polls the draft and
fills itself live. The agent always speaks Urdu.

Steps: specialty -> doctor -> date -> symptoms -> payment -> confirm -> done
"""
import json
import re
from datetime import date

from . import llm
from . import queue as Q
from .catalog import AREA_UR, AREAS, SPECIALTIES, WEEKDAYS, WEEKDAYS_UR
from .extensions import db
from .models import Doctor, Token

DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
URDU = re.compile(r"[؀-ۿ]")

YES = ["ہاں", "جی ہاں", "جی", "ٹھیک ہے", "بالکل", "درست", "کر دیں", "کر دو", "کنفرم", "haan", "han", "ji", "jee",
       "theek", "thik", "sahi", "bilkul", "yes", "ok", "okay", "confirm", "kar do", "zaroor"]
NO = ["نہیں", "نہ", "مت", "رہنے دو", "nahi", "nahin", "no", "mat", "cancel", "rehne do"]
EXIT = ["بس", "خدا حافظ", "اللہ حافظ", "ختم", "bye", "khuda hafiz", "allah hafiz", "stop"]
RESTART = ["دوبارہ", "شروع سے", "نیا ٹوکن", "restart", "dobara", "start over", "new token"]
SKIP = ["کچھ نہیں", "نہیں بتانا", "skip", "kuch nahi", "nothing", "آگے"]
ORDINALS = {1: ["پہلا", "پہلے", "پہلی", "ایک", "pehla", "pehle", "first", "one", "aik", "ek", "1"],
            2: ["دوسرا", "دوسرے", "دوسری", "دو", "doosra", "dusra", "second", "two", "do", "2"],
            3: ["تیسرا", "تیسرے", "تیسری", "تین", "teesra", "third", "three", "teen", "3"],
            4: ["چوتھا", "چار", "chotha", "fourth", "four", "char", "4"]}
DAY_WORDS = {0: ["آج", "aaj", "today"], 1: ["کل", "kal", "tomorrow"], 2: ["پرسوں", "parson", "parsoon"]}
WEEKDAY_WORDS = {"Mon": ["پیر", "somvar", "monday", "peer"], "Tue": ["منگل", "mangal", "tuesday"],
                 "Wed": ["بدھ", "budh", "wednesday"], "Thu": ["جمعرات", "jumeraat", "thursday"],
                 "Fri": ["جمعہ", "juma", "jumma", "friday"], "Sat": ["ہفتہ", "hafta", "saturday"],
                 "Sun": ["اتوار", "itwar", "sunday"]}
PAY_WORDS = {"jazzcash": ["jazz", "jazzcash", "jazz cash", "jaz cash", "جاز", "جیز"],
             "easypaisa": ["easy", "easypaisa", "easy paisa", "ایزی", "ایزی پیسہ"],
             "clinic": ["کلینک", "clinic", "cash", "کیش", "نقد", "وہاں", "counter", "کاؤنٹر"]}

GREETING = ("السلام علیکم، شفا ٹوکن میں خوش آمدید۔ میں آپ کا ٹوکن بنا دیتا ہوں۔ "
            "بتائیں کس ڈاکٹر کی ضرورت ہے، یا کیا تکلیف ہے؟ مثلاً بچوں کا ڈاکٹر، دانت، یا بخار۔")


def normalize(text):
    t = (text or "").translate(DIGITS).lower()
    t = re.sub(r"[۔،؟!?,.;:\"'()]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def has(t, words):
    for w in words:
        if URDU.search(w):
            if w in t:
                return True
        elif re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", t):
            return True
    return False


def ordinal(t, n_max):
    for n in range(1, n_max + 1):
        if has(t, ORDINALS.get(n, [])):
            return n
    return None


def _symptom_hit(t):
    return any(has(t, [w.lower()]) for s in SPECIALTIES.values() for w in s["words"][s.get("names", 4):])


def find_specialty(t):
    """Naming the doctor ("bachon ka doctor") outweighs a symptom ("khansi")."""
    best, score = None, 0
    for key, s in SPECIALTIES.items():
        n = s.get("names", 4)
        sc = sum(3 if i < n else 1 for i, w in enumerate(s["words"]) if has(t, [w.lower()]))
        if sc > score:
            best, score = key, sc
    return best


AREA_ALIAS = {"G-9 Markaz": ["جی نائن", "جی 9", "g9", "g 9", "g-9"], "F-10 Markaz": ["ایف ٹین", "ایف 10", "f10", "f 10", "f-10"],
              "F-7 Jinnah Super": ["ایف سیون", "جناح سپر", "f7", "f-7", "jinnah super"], "I-8 Markaz": ["آئی ایٹ", "i8", "i-8"],
              "Blue Area": ["بلیو ایریا", "blue area"], "Bahria Town Phase 4": ["بحریہ", "bahria"],
              "DHA Phase 2": ["ڈی ایچ اے", "dha", "defence"], "Satellite Town": ["سیٹلائٹ", "satellite"],
              "Saddar": ["صدر", "saddar"], "Chaklala Scheme 3": ["چکلالہ", "chaklala"], "PWD Housing": ["پی ڈبلیو ڈی", "pwd"],
              "Gulraiz": ["گلریز", "gulraiz"]}


def ur_time(hhmm):
    h, m = (int(x) for x in hhmm.split(":"))
    part = "صبح" if h < 12 else ("دوپہر" if h < 16 else ("شام" if h < 19 else "رات"))
    return f"{part} {(h % 12) or 12}" + (f" بج کر {m} منٹ" if m else " بجے")


def find_area(t):
    for area, ur in AREA_UR.items():
        if has(t, [ur]) or area.lower() in t:
            return area
    for area, words in AREA_ALIAS.items():
        if has(t, words):
            return area
    return None


def find_day(t, offered):
    """Index into `offered` dates (list of iso strings)."""
    today = Q.today_pk()
    for delta, words in DAY_WORDS.items():
        if has(t, words):
            iso = date.fromordinal(today.toordinal() + delta).isoformat()
            if iso in offered:
                return offered.index(iso)
    for wd, words in WEEKDAY_WORDS.items():
        if has(t, words):
            for i, iso in enumerate(offered):
                if WEEKDAYS[date.fromisoformat(iso).weekday()] == wd:
                    return i
    n = ordinal(t, len(offered))
    return n - 1 if n else None


def find_pay(t):
    for k, words in PAY_WORDS.items():
        if has(t, words):
            return k
    if has(t, ["online", "آن لائن"]):
        return "jazzcash"
    return None


def is_yes(t):
    return has(t, YES) and not has(t, NO)


def ranked_doctors(specialty, area=None):
    q = Doctor.query.filter(Doctor.specialty == specialty, Doctor.accepting.is_(True))
    docs = q.all()
    if area:
        near = [d for d in docs if d.clinic.area == area]
        docs = near or docs

    def key(d):
        r, n = Q.rating(d)
        return (-(r or 0), -n)
    return sorted(docs, key=key)


def _llm_extract(text, draft, doctors, dates):
    """Ask Groq only when keywords found nothing useful. Constrained to the real lists."""
    doc_list = ", ".join(f"{i + 1}: {d.name} ({d.clinic.area})" for i, d in enumerate(doctors)) or "none"
    date_list = ", ".join(f"{i + 1}: {iso}" for i, iso in enumerate(dates)) or "none"
    system = (
        "You extract a clinic booking request from what a Pakistani patient said (Urdu, Roman Urdu or English). "
        "Reply with ONE JSON object: {\"specialty\": one of %s or null, \"doctor_index\": number or null, "
        "\"date_index\": number or null, \"area\": one of %s or null, \"pay\": \"clinic\"|\"jazzcash\"|\"easypaisa\"|null, "
        "\"yes\": true|false|null, \"symptoms\": short English summary of the complaint or null}. "
        "Current step: %s. Doctors offered: %s. Dates offered: %s. Map symptoms to the right specialty "
        "(fever/cough -> general, child -> child, chest pain -> heart, tooth -> dental, rash -> skin, pregnancy -> gynae, "
        "ear/throat -> ent, eyes -> eye, joints/back -> bones)."
    ) % (list(SPECIALTIES), list(AREAS), draft.get("step"), doc_list, date_list)
    data = json.loads(llm.complete(system, text[:400], max_tokens=180, temperature=0, json_mode=True))
    return data if isinstance(data, dict) else {}


def public(draft):
    """What the web form shows."""
    out = {k: draft.get(k) for k in ("step", "specialty", "area", "date", "symptoms", "pay_method", "token_ref")}
    out["specialty_label"] = SPECIALTIES[draft["specialty"]]["en"] if draft.get("specialty") in SPECIALTIES else None
    if draft.get("doctor_id"):
        d = db.session.get(Doctor, draft["doctor_id"])
        if d:
            r, n = Q.rating(d)
            out["doctor"] = {"id": d.id, "name": d.name, "clinic": d.clinic.name, "area": d.clinic.area, "fee": d.fee,
                             "rating": r, "reviews": n}
    out["offered_doctors"] = []
    for i in draft.get("offered_doctors") or []:
        d = db.session.get(Doctor, i)
        if d:
            out["offered_doctors"].append({"id": d.id, "name": d.name, "area": d.clinic.area, "fee": d.fee})
    out["offered_dates"] = draft.get("offered_slots") or [{"date": d} for d in draft.get("offered_dates") or []]
    return out


def _doctor_line(i, d):
    r, n = Q.rating(d)
    rate = f"، ریٹنگ {r}" if r else ""
    return f"{i}، {d.name}، {AREA_UR.get(d.clinic.area, d.clinic.area)}، فیس {d.fee} روپے{rate}"


def _date_line(i, opt):
    day = date.fromisoformat(opt["date"])
    today = Q.today_pk()
    label = "آج" if day == today else ("کل" if (day - today).days == 1 else WEEKDAYS_UR[WEEKDAYS[day.weekday()]])
    return f"{i}، {label}، ٹوکن نمبر {opt['next_number']}، تقریباً {ur_time(opt['next_time'])}"


def turn(session, patient, text):
    """One conversational turn. Returns {speech, draft, done, token}."""
    draft = dict(session.draft or {})
    draft.setdefault("step", "specialty")
    t = normalize(text)
    log = list(session.transcript or [])
    if text:
        log.append({"role": "user", "text": text[:300]})

    def reply(speech, done=False, token=None):
        log.append({"role": "agent", "text": speech})
        session.draft, session.transcript = draft, log[-40:]
        return {"speech": speech, "draft": public(draft), "done": done, "token": token}

    if not t:
        return reply(GREETING if draft["step"] == "specialty" and not draft.get("specialty") else "معذرت، آواز نہیں آئی۔ دوبارہ بتائیں؟")
    if has(t, EXIT):
        return reply("ٹھیک ہے، خدا حافظ۔ اپنا خیال رکھیں۔", done=True)
    if has(t, RESTART) or draft["step"] == "done":
        draft = {"step": "specialty"}
        if has(t, RESTART):
            return reply("ٹھیک ہے، نیا ٹوکن بناتے ہیں۔ کس ڈاکٹر کی ضرورت ہے؟")

    doctors = [db.session.get(Doctor, i) for i in draft.get("offered_doctors") or []]
    doctors = [d for d in doctors if d]
    dates = draft.get("offered_dates") or []

    # ---------------- understand (keywords first)
    spec = find_specialty(t)
    area = find_area(t)
    found_any = bool(spec or area)
    picked_doc = picked_day = pay = None
    if draft["step"] == "doctor" and doctors:
        picked_doc = ordinal(t, len(doctors))
        if not picked_doc:
            for i, d in enumerate(doctors):
                last = d.name.replace("Dr.", "").strip().split()[-1].lower()
                if last and (last in t or d.name.lower() in t):
                    picked_doc = i + 1
        found_any = found_any or bool(picked_doc)
    if draft["step"] == "date" and dates:
        picked_day = find_day(t, dates)
        found_any = found_any or picked_day is not None
    if draft["step"] == "pay":
        pay = find_pay(t)
        found_any = found_any or bool(pay)
    if draft["step"] in ("confirm", "symptoms"):
        found_any = True

    if not found_any and llm.configured():
        try:
            data = _llm_extract(text, draft, doctors, dates)
            spec = data.get("specialty") if data.get("specialty") in SPECIALTIES else spec
            area = data.get("area") if data.get("area") in AREAS else area
            if isinstance(data.get("doctor_index"), (int, float)) and 1 <= int(data["doctor_index"]) <= len(doctors):
                picked_doc = int(data["doctor_index"])
            if isinstance(data.get("date_index"), (int, float)) and 1 <= int(data["date_index"]) <= len(dates):
                picked_day = int(data["date_index"]) - 1
            if data.get("pay") in ("clinic", "jazzcash", "easypaisa"):
                pay = data["pay"]
            if data.get("symptoms") and not draft.get("symptoms"):
                draft["symptoms"] = str(data["symptoms"])[:200]
        except (llm.LLMUnavailable, ValueError, json.JSONDecodeError):
            pass

    # ---------------- merge
    if area:
        draft["area"] = area
    if spec and spec != draft.get("specialty") and draft["step"] in ("specialty", "doctor"):
        draft["specialty"] = spec
        draft.pop("doctor_id", None)
        if _symptom_hit(t) and not draft.get("symptoms"):
            draft["symptoms"] = text[:200]                  # they described a complaint, keep it
        draft["step"] = "doctor"
    if draft["step"] == "doctor" and picked_doc:
        draft["doctor_id"] = doctors[picked_doc - 1].id
        draft["step"] = "date"
    if draft["step"] == "date" and picked_day is not None:
        draft["date"] = dates[picked_day]
        draft["step"] = "pay" if draft.get("symptoms") else "symptoms"
        return _ask(draft, reply)
    if draft["step"] == "symptoms":
        pay_now = find_pay(t) if len(t.split()) <= 4 else None
        if pay_now:                                      # they skipped ahead and named how they'll pay
            draft["symptoms"], draft["pay_method"], draft["step"] = "", pay_now, "confirm"
            return _ask(draft, reply)
        draft["symptoms"] = "" if has(t, SKIP) or has(t, NO) else text[:200]
        draft["step"] = "pay"
        return _ask(draft, reply)
    if draft["step"] == "pay" and pay:
        draft["pay_method"] = pay
        draft["step"] = "confirm"
        return _ask(draft, reply)
    if draft["step"] == "confirm":
        if is_yes(t):
            doctor = db.session.get(Doctor, draft["doctor_id"])
            try:
                tok = Q.book(patient, doctor, draft["date"], draft.get("symptoms", ""), draft.get("pay_method", "clinic"),
                             channel="voice")
            except Q.BookingError as e:
                draft["step"] = "date"
                draft.pop("date", None)
                return reply(f"معذرت، یہ ٹوکن نہیں بن سکا: {e} دوسرا دن چنیں؟")
            session.token_id = tok.id
            draft["step"], draft["token_ref"] = "done", tok.ref
            day = date.fromisoformat(draft["date"])
            when = "آج" if day == Q.today_pk() else ("کل" if (day - Q.today_pk()).days == 1 else WEEKDAYS_UR[WEEKDAYS[day.weekday()]])
            pay_line = ("ادائیگی کلینک پر ہوگی۔" if tok.pay_method == "clinic"
                        else "آن لائن ادائیگی کا بٹن آپ کی سکرین پر ہے۔")
            return reply(f"آپ کا ٹوکن بن گیا ہے۔ ٹوکن نمبر {tok.number}، {doctor.name} کے پاس، {when} تقریباً "
                         f"{ur_time(tok.est_time)}۔ {pay_line} آپ کی باری قریب آنے پر سکرین پر بتا دیا جائے گا۔ شکریہ!",
                         done=True, token={"ref": tok.ref, "number": tok.number, "time": tok.est_time})
        if has(t, NO):
            draft["step"] = "date"
            draft.pop("date", None)
            return _ask(draft, reply, prefix="ٹھیک ہے، تبدیل کرتے ہیں۔ ")
    return _ask(draft, reply, unclear=not found_any)


def _ask(draft, reply, prefix="", unclear=False):
    """Ask for whatever is missing next."""
    step = draft["step"]
    if step == "specialty":
        lead = "معذرت، سمجھ نہیں آیا۔ " if unclear else ""
        return reply(prefix + lead + "کس قسم کا ڈاکٹر چاہیے؟ مثلاً جنرل، بچوں کا، دل، جلد، دانت، گائنی، یا آنکھوں کا۔")
    if step == "doctor":
        docs = ranked_doctors(draft["specialty"], draft.get("area"))[:3]
        if not docs:
            draft["step"] = "specialty"
            return reply("معذرت، اس شعبے کا کوئی ڈاکٹر ابھی دستیاب نہیں۔ کوئی اور ڈاکٹر؟")
        draft["offered_doctors"] = [d.id for d in docs]
        lines = "۔ ".join(_doctor_line(i + 1, d) for i, d in enumerate(docs))
        sp = SPECIALTIES[draft["specialty"]]["ur"]
        lead = "معذرت، صاف سمجھ نہیں آیا۔ " if unclear else ""
        return reply(prefix + lead + f"{sp} کے یہ ڈاکٹر دستیاب ہیں: {lines}۔ کون سا ڈاکٹر چاہیے؟ نمبر بتا دیں۔")
    if step == "date":
        doctor = db.session.get(Doctor, draft["doctor_id"])
        opts = Q.open_dates(doctor, 3)
        opts = [o for o in opts if o["left"] > 0]
        if not opts:
            draft["step"] = "doctor"
            return reply(f"معذرت، {doctor.name} کے اگلے دنوں کے ٹوکن ختم ہیں۔ کوئی اور ڈاکٹر چنیں؟")
        draft["offered_dates"] = [o["date"] for o in opts]
        draft["offered_slots"] = [{"date": o["date"], "number": o["next_number"], "time": o["next_time"]} for o in opts]
        lines = "۔ ".join(_date_line(i + 1, o) for i, o in enumerate(opts))
        return reply(prefix + f"{doctor.name} کے یہ ٹوکن مل سکتے ہیں: {lines}۔ کون سا دن ٹھیک ہے؟")
    if step == "symptoms":
        return reply(prefix + "مختصر بتائیں کیا تکلیف ہے؟ یا 'کچھ نہیں' کہہ دیں۔")
    if step == "pay":
        doctor = db.session.get(Doctor, draft["doctor_id"])
        return reply(prefix + f"فیس {doctor.fee} روپے ہے۔ ادائیگی کلینک پر کریں گے یا جاز کیش، ایزی پیسہ سے آن لائن؟")
    if step == "confirm":
        doctor = db.session.get(Doctor, draft["doctor_id"])
        day = date.fromisoformat(draft["date"])
        when = "آج" if day == Q.today_pk() else ("کل" if (day - Q.today_pk()).days == 1 else WEEKDAYS_UR[WEEKDAYS[day.weekday()]])
        pay = {"clinic": "کلینک پر", "jazzcash": "جاز کیش", "easypaisa": "ایزی پیسہ"}[draft.get("pay_method", "clinic")]
        return reply(prefix + f"تصدیق کر دیں: {doctor.name}، {doctor.clinic.name}، {when}، فیس {doctor.fee} روپے، "
                              f"ادائیگی {pay}۔ کیا ٹوکن بنا دوں؟")
    return reply("آپ کا ٹوکن بن چکا ہے۔ نیا ٹوکن چاہیے تو 'نیا ٹوکن' کہیں۔")


def recent_token(session):
    return db.session.get(Token, session.token_id) if session.token_id else None
