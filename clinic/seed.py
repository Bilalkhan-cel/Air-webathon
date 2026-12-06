"""Demo data: fictional small clinics in Islamabad/Rawalpindi, their doctors, patients with history,
and a half-finished queue today for the demo doctor.

Judge logins (also in README):
  Patient  03001234567 / Shifa@2026
  Doctor   03111234567 / Doctor@2026   (Dr. Ayesha Malik, general physician, G-9 Markaz)
"""
import random
from datetime import timedelta

import click

from . import queue as Q
from .catalog import AREAS, WEEKDAYS
from .extensions import db
from .models import Clinic, Doctor, Payment, Review, Token, User

PATIENT_LOGIN = ("03001234567", "Shifa@2026")
DOCTOR_LOGIN = ("03111234567", "Doctor@2026")

CLINICS = [
    # key, name, area, street, phone
    ("shifa", "Shifa Family Clinic", "G-9 Markaz", "Plot 14, Karachi Company, G-9 Markaz", "051-2851140"),
    ("noor", "Al-Noor Child Care", "F-10 Markaz", "Shop 6, Ali Plaza, F-10 Markaz", "051-2108833"),
    ("careplus", "Care Plus Clinic", "I-8 Markaz", "Office 3, Sohni Centre, I-8 Markaz", "051-4861207"),
    ("smile", "Smile Dental Studio", "F-7 Jinnah Super", "1st floor, Block 12, Jinnah Super", "051-2652190"),
    ("heartline", "Heartline Clinic", "Blue Area", "Suite 205, Saeed Plaza, Blue Area", "051-2277415"),
    ("bahria", "Bahria Health Point", "Bahria Town Phase 4", "Civic Centre, Bahria Town Phase 4", "051-5730622"),
    ("satellite", "Satellite Family Clinic", "Satellite Town", "Commercial Market, Satellite Town", "051-4425310"),
    ("saddar", "Saddar Skin & Hair", "Saddar", "Bank Road, Saddar", "051-5568094"),
    ("chaklala", "Chaklala Eye Clinic", "Chaklala Scheme 3", "Main Boulevard, Chaklala Scheme 3", "051-5581266"),
    ("mother", "Mother Care Clinic", "Gulraiz", "Gulraiz Phase 2 Market", "051-5161488"),
    ("dha", "DHA Medicare", "DHA Phase 2", "Sector B Commercial, DHA Phase 2", "051-5419027"),
]

# clinic, name, specialty, qualification, exp, fee, start, end, days, slot, mean consult minutes, bio
DOCTORS = [
    ("shifa", "Dr. Ayesha Malik", "general", "MBBS, FCPS (Medicine)", 11, 1500, "09:00", "22:00", "Mon,Tue,Wed,Thu,Fri,Sat,Sun", 10, 7.5,
     "Family physician for fever, flu, diabetes, blood pressure and general check-ups. Sees walk-ins and booked tokens."),
    ("shifa", "Dr. Kamran Siddiqui", "bones", "MBBS, FCPS (Ortho)", 14, 2500, "17:00", "21:00", "Mon,Wed,Fri", 15, 12,
     "Back pain, knee and joint problems, sports injuries and fractures follow-up."),
    ("noor", "Dr. Sana Rehman", "child", "MBBS, DCH, FCPS (Paeds)", 9, 2000, "10:00", "20:00", "Mon,Tue,Wed,Thu,Fri,Sat,Sun", 10, 8,
     "Child specialist for newborn care, vaccination advice, fever, diarrhoea and growth check-ups."),
    ("noor", "Dr. Bilal Ahmed", "child", "MBBS, MCPS (Paeds)", 6, 1500, "17:00", "22:00", "Mon,Tue,Wed,Thu,Fri,Sat", 10, 9,
     "Evening paediatric clinic. Asthma, allergies and childhood infections."),
    ("careplus", "Dr. Usman Tariq", "general", "MBBS, MRCGP", 8, 1200, "09:00", "14:00", "Mon,Tue,Wed,Thu,Fri,Sat,Sun", 10, 9,
     "General practice: infections, stomach problems, sugar and BP control."),
    ("careplus", "Dr. Hina Javed", "skin", "MBBS, FCPS (Derma)", 7, 2500, "15:00", "20:00", "Tue,Thu,Sat,Sun", 12, 11,
     "Acne, eczema, hair fall, allergies and skin infections."),
    ("smile", "Dr. Faisal Qureshi", "dental", "BDS, FCPS (Operative)", 12, 2000, "10:00", "19:00", "Mon,Tue,Wed,Thu,Fri,Sat", 20, 18,
     "Tooth pain, fillings, root canal, scaling and children's dentistry."),
    ("heartline", "Dr. Imran Haider", "heart", "MBBS, FCPS (Cardiology)", 18, 3500, "16:00", "21:00", "Mon,Tue,Thu,Sat,Sun", 15, 14,
     "Chest pain, high blood pressure, palpitations and heart check-ups with ECG."),
    ("bahria", "Dr. Nadia Saleem", "gynae", "MBBS, FCPS (Obs & Gynae)", 13, 2500, "10:00", "16:00", "Mon,Tue,Wed,Thu,Fri,Sat,Sun", 15, 13,
     "Pregnancy care, ultrasound advice, and women's health."),
    ("bahria", "Dr. Omer Farooq", "ent", "MBBS, FCPS (ENT)", 10, 2000, "17:00", "21:00", "Mon,Wed,Fri,Sun", 12, 10,
     "Ear pain, sinus, tonsils, throat infections and hearing problems."),
    ("satellite", "Dr. Rabia Aslam", "general", "MBBS, FCPS (Family Med)", 9, 1000, "09:00", "21:00", "Mon,Tue,Wed,Thu,Fri,Sat,Sun", 8, 7,
     "Low-fee family clinic for the whole household."),
    ("saddar", "Dr. Zainab Iqbal", "skin", "MBBS, Dip. Derm", 5, 1500, "11:00", "19:00", "Mon,Tue,Wed,Thu,Fri,Sat", 12, 10,
     "Skin, hair and nail problems. Fungal infections and pigmentation."),
    ("chaklala", "Dr. Asad Mehmood", "eye", "MBBS, FCPS (Ophth)", 15, 2000, "10:00", "18:00", "Mon,Tue,Wed,Thu,Sat,Sun", 12, 9,
     "Eye check-ups, glasses numbers, red eyes, cataract advice."),
    ("mother", "Dr. Farah Naz", "gynae", "MBBS, MCPS (Gynae)", 8, 1800, "15:00", "21:00", "Mon,Tue,Wed,Thu,Fri,Sat", 15, 12,
     "Antenatal check-ups and family planning advice."),
    ("dha", "Dr. Hamza Shah", "heart", "MBBS, MRCP (UK)", 10, 3000, "10:00", "15:00", "Mon,Wed,Fri,Sat", 15, 13,
     "Hypertension, cholesterol and heart rhythm problems."),
    ("dha", "Dr. Mariam Yousaf", "dental", "BDS, MSc", 6, 1500, "15:00", "21:00", "Mon,Tue,Wed,Thu,Fri,Sat,Sun", 20, 17,
     "Family dentist. Cleaning, fillings and braces consultations."),
]

PATIENTS = ["Ali Raza", "Fatima Noor", "Hassan Ali", "Mehwish Khan", "Ahmed Hussain", "Saima Bibi", "Usama Javed",
            "Rukhsana Begum", "Talha Mehmood", "Iqra Shahid", "Zeeshan Akhtar", "Nida Farooq", "Shahid Iqbal",
            "Amna Tariq", "Waqas Ahmed", "Sobia Riaz", "Junaid Anwar", "Kiran Asif", "Adeel Butt", "Hira Zafar",
            "Naveed Abbasi", "Sadia Imran", "Faisal Mir", "Asma Gul", "Rizwan Qadir", "Maham Ali", "Tariq Jamil",
            "Bushra Nawaz", "Imtiaz Hussain", "Lubna Sheikh", "Owais Raza", "Samina Kausar", "Danish Kiani",
            "Arooj Fatima", "Yasir Khan", "Shazia Parveen", "Moiz Ahmed", "Alina Haider", "Kashif Mughal", "Uzma Saleem"]

NOTES = {
    "general": [("Viral fever", "Tab Panadol 500mg 1+1+1 x3d\nSyp Hydryllin 2 tsp TDS x5d", "Plenty of fluids, rest. Come back if fever stays after 3 days."),
                ("Acute gastritis", "Cap Omeprazole 20mg 1+0+0 before breakfast x14d\nSyp Mucaine 2 tsp TDS", "Avoid oily and spicy food."),
                ("Hypertension follow-up", "Tab Lowplat 5mg 1+0+0\nTab Concor 2.5mg 1+0+0", "Check BP at home daily, less salt, walk 30 min."),
                ("Type 2 diabetes", "Tab Glucophage 500mg 1+0+1 after meals", "Fasting sugar daily for one week. No sweets or cold drinks.")],
    "child": [("Acute diarrhoea", "ORS sachet after every loose motion\nSyp Zinc 5ml OD x10d", "Keep breastfeeding. Come back if child is drowsy or not drinking."),
              ("Viral URTI", "Syp Calpol 5ml TDS x3d\nSaline nasal drops 2 drops BD", "Warm fluids, steam."),
              ("Mild asthma", "Ventolin inhaler with spacer 2 puffs SOS", "Avoid dust and smoke.")],
    "heart": [("Stable angina", "Tab Loprin 75mg 1+0+0\nTab Lipiget 20mg 0+0+1", "ECG and lipid profile before next visit."),
              ("Essential hypertension", "Tab Co-Diovan 80/12.5 1+0+0", "Low salt diet, BP diary.")],
    "skin": [("Acne vulgaris", "Gel Acnes BD\nCap Doxycycline 100mg 1+0+0 x6w", "Do not squeeze pimples. Wash face twice daily."),
             ("Tinea corporis", "Cream Canesten BD x4w\nTab Lamisil 250mg OD x2w", "Keep skin dry, do not share towels.")],
    "gynae": [("Antenatal check-up, 20 weeks", "Tab Folic acid 5mg OD\nTab Calcium 1+0+1", "Ultrasound at 24 weeks. Report any bleeding immediately."),
              ("Iron deficiency anaemia", "Tab Ferrous sulphate 1+0+0 x3m", "Eat green vegetables, dates.")],
    "dental": [("Dental caries, lower molar", "Tab Brufen 400mg SOS\nCap Amoxil 500mg TDS x5d", "Filling at next visit. Brush twice daily."),
               ("Gingivitis", "Mouthwash Peridex BD x2w", "Scaling recommended.")],
    "ent": [("Acute tonsillitis", "Cap Augmentin 625mg BD x7d\nTab Panadol SOS", "Warm salt water gargles."),
            ("Otitis externa", "Ear drops Otosporin 3 drops TDS x7d", "Keep ear dry.")],
    "eye": [("Refractive error", "Glasses: R -1.25, L -1.00", "Review in 1 year."),
            ("Allergic conjunctivitis", "Eye drops Opticrom 1 drop QID x2w", "Do not rub eyes.")],
    "bones": [("Mechanical low back pain", "Tab Arcoxia 90mg OD x7d\nTab Myoril 4mg BD x5d", "Back exercises, avoid lifting weights."),
              ("Knee osteoarthritis", "Tab Osteocare 1+0+1\nGel Voltral local BD", "Weight control, physio.")],
}

FEMALE = {"Fatima", "Mehwish", "Saima", "Rukhsana", "Iqra", "Nida", "Amna", "Sobia", "Kiran", "Hira", "Sadia", "Asma", "Maham",
          "Bushra", "Lubna", "Samina", "Arooj", "Shazia", "Alina", "Uzma"}

COMMENTS = ["Very polite doctor, explained everything clearly.", "Waiting time was exactly as shown on the app.",
            "Bohat acha doctor hai, tasalli se check kiya.", "Clinic was clean, staff helpful.", "Good experience, will come again.",
            "Booked from home and reached on my turn. No waiting in the hall!", "Fee is reasonable and medicine worked.",
            "Doctor sahab ne achi tarah samjhaya.", "Slight delay but overall good.", "Best child specialist in the area."]

SYMPTOMS = {"general": ["fever and body ache", "cough for 4 days", "stomach pain", "BP check", "sugar check-up"],
            "child": ["child has fever", "loose motions", "cough and cold", "vaccination advice"],
            "heart": ["chest pain on walking", "high BP", "palpitations"], "skin": ["acne", "itching rash", "hair fall"],
            "gynae": ["pregnancy check-up", "irregular periods"], "dental": ["tooth pain", "bleeding gums"],
            "ent": ["sore throat", "ear pain"], "eye": ["blurry vision", "red eyes"], "bones": ["back pain", "knee pain"]}


def run(reset=True, light=False):
    rng = random.Random(42)
    if reset:
        db.drop_all()
    db.create_all()
    today, now = Q.today_pk(), Q.now_pk()
    to_utc = lambda pk: pk - timedelta(hours=5)                      # noqa: E731

    clinics = {}
    for key, name, area, street, phone in CLINICS:
        city, lat, lng = AREAS[area]
        c = Clinic(name=name, area=area, city=city, address=f"{street}, {city}", phone=phone,
                   lat=lat + rng.uniform(-0.002, 0.002), lng=lng + rng.uniform(-0.002, 0.002))
        db.session.add(c)
        clinics[key] = c
    db.session.flush()

    from werkzeug.security import generate_password_hash
    doc_hash, pat_hash = generate_password_hash("Doctor@2026"), generate_password_hash("Patient@2026")
    # Few flushes on purpose: each one is a network round trip on a remote Postgres (Neon).
    doc_users = [User(name=row[1], phone=DOCTOR_LOGIN[0] if i == 0 else f"0312{5550000 + i:07d}", role="doctor",
                      password_hash=doc_hash) for i, row in enumerate(DOCTORS)]    # DOCTOR_LOGIN[1] == "Doctor@2026"
    db.session.add_all(doc_users)
    db.session.flush()
    doctors = []
    for i, (ck, name, spec, qual, exp, fee, st, en, days, slot, mean, bio) in enumerate(DOCTORS):
        u = doc_users[i]
        d = Doctor(user_id=u.id, clinic_id=clinics[ck].id, specialty=spec, qualification=qual, pmdc=f"{10000 + i * 731}-P",
                   experience=exp, fee=fee, start_time=st, end_time=en, slot_min=slot, max_tokens=40 if i == 0 else 30,
                   days=days, bio=bio, plan="pro" if i == 0 else rng.choice(["trial", "basic", "pro"]))
        db.session.add(d)
        doctors.append((d, mean))
    db.session.flush()

    judge = User(name="Bilal Hussain", phone=PATIENT_LOGIN[0], role="patient", gender="m", age=29)
    judge.set_password(PATIENT_LOGIN[1])
    db.session.add(judge)
    patients = []
    for i, name in enumerate(PATIENTS):
        p = User(name=name, phone=f"0333{4440000 + i:07d}", role="patient", gender="f" if name.split()[0] in FEMALE else "m",
                 age=rng.randint(4, 70),
                 password_hash=pat_hash)
        db.session.add(p)
        patients.append(p)
    db.session.flush()
    flaky = set(rng.sample(range(len(patients)), 5))                  # a few patients who often miss tokens

    # ---------------- past 30 days of real visits (teaches the ETA its consult times)
    pays, revs = [], []                  # added after one flush gives every token its id
    for d, mean in doctors:
        span = (8 if light else 30) if d is doctors[0][0] else (3 if light else 21)
        for back in range(span, 0, -1):
            day = today - timedelta(days=back)
            if WEEKDAYS[day.weekday()] not in d.day_list:
                continue
            n = rng.randint(10, 18) if d is doctors[0][0] else rng.randint(5, 13)
            clock = Q.at(day, d.start_time) + timedelta(minutes=rng.randint(0, 12))
            shift = (Q.at(day, d.end_time) - Q.at(day, d.start_time)).total_seconds() / 60
            idle = max(0.0, (shift - n * mean) / n)          # patients trickle in across the whole shift
            for num in range(1, n + 1):
                pi = rng.randrange(len(patients))
                p = patients[pi]
                missed = rng.random() < (0.35 if pi in flaky else 0.05)
                online = rng.random() < 0.3
                note = rng.choice(NOTES[d.specialty])
                t = Token(doctor_id=d.id, patient_id=p.id, date=day, number=num, est_time=Q.planned_time(d, day, num),
                          symptoms=rng.choice(SYMPTOMS[d.specialty]), channel="voice" if rng.random() < 0.2 else "web",
                          pay_method=rng.choice(["jazzcash", "easypaisa"]) if online else "clinic", amount=d.fee)
                if missed:
                    t.status, t.paid = "no_show", online
                else:
                    mins = max(3.0, rng.gauss(mean, mean * 0.25))
                    t.called_at = to_utc(clock)
                    clock += timedelta(minutes=mins)
                    t.done_at = to_utc(clock)
                    clock += timedelta(minutes=rng.uniform(0.3, 2) + rng.uniform(0, 1.6) * idle)
                    t.status, t.paid = "done", True
                    t.diagnosis, t.prescription, t.advice = note
                    if rng.random() < 0.25:
                        t.follow_up_days = rng.choice([7, 14, 30])
                db.session.add(t)
                if online and t.paid:
                    pays.append(t)
                if t.status == "done" and rng.random() < 0.18:
                    revs.append((t, rng.choices([5, 4, 3, 2], [55, 30, 11, 4])[0], rng.choice(COMMENTS)))
    db.session.flush()
    db.session.add_all([Payment(token_id=t.id, method=t.pay_method, amount=t.amount) for t in pays])
    db.session.add_all([Review(doctor_id=t.doctor_id, patient_id=t.patient_id, token_id=t.id, rating=r, comment=c)
                        for t, r, c in revs])
    pays = []

    # ---------------- the judge patient's own history
    history = [(doctors[0][0], 26, 0), (doctors[6][0], 18, 0), (doctors[0][0], 9, 1), (doctors[12][0], 4, 0)]
    for d, back, note_i in history:
        day = today - timedelta(days=back)
        num = Q.next_number(d, day)
        dx, rx, adv = NOTES[d.specialty][note_i % len(NOTES[d.specialty])]
        called = Q.at(day, d.start_time) + timedelta(minutes=40)
        t = Token(doctor_id=d.id, patient_id=judge.id, date=day, number=num, est_time=Q.planned_time(d, day, num),
                  status="done", symptoms=rng.choice(SYMPTOMS[d.specialty]), pay_method="clinic", paid=True, amount=d.fee,
                  diagnosis=dx, prescription=rx, advice=adv, called_at=to_utc(called), done_at=to_utc(called + timedelta(minutes=9)),
                  follow_up_days=14 if back == 9 else None)
        db.session.add(t)
    db.session.flush()

    # ---------------- today: the demo doctor's queue, already moving
    demo = doctors[0][0]
    if WEEKDAYS[today.weekday()] in demo.day_list:
        start = Q.at(today, demo.start_time)
        done_n = 6
        clock = max(start, now - timedelta(minutes=done_n * 8 + 6))
        used = set()
        for num in range(1, done_n + 9):
            pi = rng.randrange(len(patients))
            while pi in used:
                pi = rng.randrange(len(patients))
            used.add(pi)
            p = patients[pi]
            online = rng.random() < 0.35
            t = Token(doctor_id=demo.id, patient_id=p.id, date=today, number=num, est_time=Q.planned_time(demo, today, num),
                      symptoms=rng.choice(SYMPTOMS["general"]), channel="voice" if num in (4, 9) else "web",
                      pay_method=rng.choice(["jazzcash", "easypaisa"]) if online else "clinic", amount=demo.fee, paid=online)
            if num <= done_n and clock < now:
                if num == 3:
                    t.status = "no_show"
                else:
                    t.called_at = to_utc(clock)
                    clock += timedelta(minutes=rng.uniform(6, 9))
                    t.done_at = to_utc(min(clock, now))
                    t.status, t.paid = "done", True
                    t.diagnosis, t.prescription, t.advice = rng.choice(NOTES["general"])
            elif num == done_n + 1 and clock < now:
                t.status, t.called_at = "in_consult", to_utc(now - timedelta(minutes=3))
            db.session.add(t)
            if online:
                pays.append(t)

    # other clinics have a light day going on too
    for d, mean in doctors[1:]:
        if WEEKDAYS[today.weekday()] not in d.day_list:
            continue
        clock = Q.at(today, d.start_time)
        for num in range(1, rng.randint(3, 8) + 1):
            p = patients[rng.randrange(len(patients))]
            t = Token(doctor_id=d.id, patient_id=p.id, date=today, number=num, est_time=Q.planned_time(d, today, num),
                      symptoms=rng.choice(SYMPTOMS[d.specialty]), pay_method="clinic", amount=d.fee)
            mins = max(3.0, rng.gauss(mean, mean * 0.2))
            if clock + timedelta(minutes=mins) < now:
                t.called_at, t.done_at = to_utc(clock), to_utc(clock + timedelta(minutes=mins))
                t.status, t.paid = "done", True
                t.diagnosis, t.prescription, t.advice = rng.choice(NOTES[d.specialty])
                clock += timedelta(minutes=mins + 1)
            db.session.add(t)

    db.session.flush()
    db.session.add_all([Payment(token_id=t.id, method=t.pay_method, amount=t.amount) for t in pays])

    # the judge also has a dentist token coming up
    dent = doctors[6][0]
    for ahead in range(1, 8):
        day = today + timedelta(days=ahead)
        if Q.works_on(dent, day):
            Q.book(judge, dent, day, "tooth pain on the left side", "clinic", "web")
            break
    db.session.commit()
    return {"clinics": len(clinics), "doctors": len(doctors), "patients": len(patients) + 1,
            "tokens": Token.query.count()}


def register_cli(app):
    @app.cli.command("seed")
    @click.option("--keep", is_flag=True, help="Add to the existing database instead of wiping it.")
    def seed_cmd(keep):
        """Wipe and load demo clinics, doctors, patients and today's queue."""
        out = run(reset=not keep)
        click.echo(f"Seeded {out}. Patient {PATIENT_LOGIN[0]} / {PATIENT_LOGIN[1]}  Doctor {DOCTOR_LOGIN[0]} / {DOCTOR_LOGIN[1]}")


def ensure_seeded():
    """First run on an empty database (local or a fresh Vercel/Supabase deploy) loads the demo."""
    if not User.query.first():
        run(reset=False)
