# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- **Patients** in Islamabad and Rawalpindi who need to see a doctor at a small neighbourhood clinic. Usually on a phone, often more comfortable in Urdu than English, and some read little. Their job: get a token for the right doctor without sitting in a crowded hall for hours, and know when to arrive.
- **Doctors at small clinics** (one doctor or a few, not hospitals) who register themselves and their clinic. Their job: run the day's queue, keep patient records, and collect fees.

## Product Purpose
Shifa Q puts a small clinic's paper token register online. Patients get a token by speaking Urdu or by searching, then see the live queue and their estimated time. Clinics subscribe for the live queue, visit records, payments and insights. Success: a patient books in under a minute and walks in close to their turn, and a clinic pays monthly because the hall is calmer and fewer patients miss their token.

## Positioning
You book by talking in Urdu, and the booking form fills itself as you speak. Wait times are learned from each doctor's real visit lengths, not fixed slots. It is built for small neighbourhood clinics, not hospital chains.

## Operating Context
- Hackathon build ("build something worth buying"), shown live to judges.
- Sibling of the owner's earlier product PassQ (passq.tech), which books passport-office tokens by Urdu voice and shares the same architecture.
- Voice runs through an OpenHome agent with a thin-relay Ability, or the page's own mic and chat.

## Capabilities and Constraints
- Patients log in with mobile number + password.
- Booking happens by Urdu voice agent (it fills the web form live) or by the web form.
- Each token has a live position and estimated time, payment at the clinic or a sandbox JazzCash/Easypaisa flow (no real money), visit history, prescriptions and reviews.
- Doctors get a queue, visit notes, walk-ins, earnings, insights, settings and a plan (sandbox billing).
- English/Urdu toggle with full right-to-left layout.
- Free services only.
- Hospital and admin accounts come later.

## Brand Commitments
- Name: **Shifa Q**.
- The front page belongs to the PassQ family: a photographic hero, a bold headline with one coloured word, two pill actions (speak, or search manually) and a sample token ticket. Its image and colours must differ from PassQ.
- Tagline: "Get your appointment today".

## Evidence on Hand
- Demo data only: 11 fictional small clinics, 16 doctors, 41 patients (`clinic/seed.py`).
- There are no real customers, testimonials, partner clinics or usage numbers, and none may be invented.

## Product Principles
1. Speaking Urdu is a first-class way to book, never a side feature.
2. Show the patient's turn and time, not just a confirmation.
3. Built for small clinics: low cost, works the way their counter already works (walk-ins, cash at the counter).
4. Plain words, big targets, readable in both languages.

## Accessibility & Inclusion
- Urdu right-to-left with Nastaliq type.
- Low-literacy users: a voice-first path, large touch targets, numbers always shown left-to-right.
- Mobile first.
