# Shifa Q · clinic tokens without the waiting room

Small clinics in Islamabad and Rawalpindi run on a paper token register and a crowded hall. Patients wait 1–3 hours without knowing when their turn comes, and doctors lose fees to no-shows.

**Shifa Q** is practice software a small clinic can subscribe to today:

- **Patients** find a doctor by speciality, area, rating and fee, then book a token **by talking in Urdu** or with a form. They see their live place in the queue and the estimated time, pay at the clinic or online, and keep their visit history and prescriptions.
- **Doctors** get a live queue with call next / done / no-show, visit notes and prescriptions saved to the patient's record, walk-in tokens, earnings, insights and a plan page.

## Demo logins

| Role | Mobile | Password |
| --- | --- | --- |
| Patient | `03001234567` | `Shifa@2026` |
| Doctor (Dr. Ayesha Malik, G-9 Markaz) | `03111234567` | `Doctor@2026` |

Other seeded doctors use `Doctor@2026` and other seeded patients use `Patient@2026`.

## Where AI does real work

| Feature | How |
| --- | --- |
| Urdu voice booking | The patient speaks; Groq Whisper transcribes the Urdu; the booking agent reads keywords first (Urdu, Roman Urdu and English) and asks Groq only when unsure, limited to the real doctors and days on offer. The booking form fills itself as they talk. |
| Wait-time estimate | Learned from each doctor's real consultation times (trimmed mean of the last 40 visits), not a fixed slot. |
| No-show risk | Shown on the doctor's queue from each patient's own history. |
| Urdu instructions | The doctor writes shorthand (`Tab Panadol 1+1+1 x3d`); one tap turns it into plain Urdu for the patient. |
| OpenHome voice | An optional OpenHome agent speaks Urdu over the same booking brain (see `openhome_ability/`). |

## Run locally

```powershell
py -m pip install -r requirements.txt
py app.py
```

Open http://localhost:5050. `.env` holds the keys (copy `.env.example` if it is missing). With `DATABASE_URL` empty the app uses SQLite in `instance/shifaq.db`; with your Neon string it uses Neon. An empty database loads the demo data on first start: 11 small clinics, 16 doctors, 41 patients with 30 days of visits, and a queue already moving today. Reset it with `py -m flask --app app seed`.

Tests: `py -m pip install -r requirements-dev.txt` then `py -m pytest tests -q`

## Deploy on Vercel + Neon (free)

1. Push the repo to GitHub (`.env` is git-ignored, so your keys stay local).
2. On Vercel: **Add New → Project →** import the repo. Framework preset: **Other**. Leave build settings empty (`vercel.json` handles it).
3. **Settings → Environment Variables**, add:

   | Key | Value |
   | --- | --- |
   | `SECRET_KEY` | the long random string from your `.env` |
   | `DATABASE_URL` | your Neon connection string (`postgresql://…neon.tech/neondb?sslmode=require&channel_binding=require`) |
   | `GROQ_API_KEY` | your Groq key |
   | `OPENHOME_API_KEY`, `OPENHOME_AGENT_ID` | optional, for the OpenHome voice agent |

4. Deploy. If Neon is empty, the first request loads the demo data (a few seconds). To load it beforehand, run `py -m flask --app app seed` locally with the Neon string in `.env`.
5. Put the Vercel address into `API_BASE` in `openhome_ability/main.py` before uploading the Ability to OpenHome.

## Stack

Flask 3, SQLAlchemy (SQLite locally, Postgres in production), Flask-Login with session keys that rotate on logout, CSRF on every form, rate limits backed by the database, and plain HTML/CSS/JS with no build step. Maps use Google Maps embeds with no API key.
