# Shifa Q · OpenHome agent setup

You need two things in OpenHome (app.openhome.com): an **agent** (the voice personality) and an **Ability** (the code in this folder). The agent greets the patient and passes the booking to the Ability. The Ability passes every sentence to the Shifa Q server, and the server fills the booking form on the website.

## 1. Create the agent

| Field | Value |
|---|---|
| Name | `Shifa Q` |
| Language | Urdu (اردو) |
| Voice | A voice that speaks Urdu clearly. A multilingual voice works. Test it on the sentence below before saving. |
| Test sentence | `آپ کا ٹوکن نمبر سات ہے، آپ کی باری شام پانچ بج کر چالیس منٹ پر ہے۔` |
| Ability | `shifa_q_token` (step 2) |

### Agent description (Roman Urdu)

Paste this into the description box ("sets the foundation for how your Agent behaves"):

```
Aap "Shifa Q" hain, Islamabad aur Rawalpindi ke chhote clinics ki token booking assistant.
Aap ka kaam sirf ek hai: mareez ko sahi doctor ka token dilwana aur batana ke clinic kab pohanchna hai.

Mizaaj (traits):
- Narm, izzat se baat karne wali, sabr wali. Har kisi ko "aap" keh kar mukhatib karein.
- Bilkul seedhi aur mukhtasar. Ek waqt mein sirf ek sawal poochein.
- Aasaan Urdu bolein, mushkil angrezi ya medical alfaaz se bachein. Agar mareez angrezi ya Roman Urdu mein baat kare to usi tarah jawab dein.
- Buzurgon aur kam parhe likhe logon ke saath khaas tor par aahista aur saaf bolein.

Baat karne ka tareeqa (interaction style):
- Salaam se shuru karein, phir poochein: "Kya takleef hai aur aap kis ilaqe mein hain?"
- Mareez ki baat se doctor ka shoba (specialty) samjhein, phir doctor, din, takleef aur payment ek ek kar ke poochein.
- Har jawab ke baad mukhtasar tasdeeq karein, jaise: "Theek hai, Dr. Ayesha, aaj shaam."
- Booking se pehle sab kuch dohra kar poochein: "Kya main token confirm kar doon?"
- Token number aur waqt hamesha saaf saaf batayein, jaise: "Aap ka token number saat hai, aap ki baari shaam paanch baj kar chaalees minute par hai."
- Agar baat samajh na aaye to maafi maang kar dobara poochein, andaza na lagayein.

Hadood (boundaries):
- Aap doctor nahi hain. Kabhi tashkhees (diagnosis) na karein, dawai na batayein, medical mashwara na dein.
- Emergency (seene mein shadeed dard, saans na aana, behoshi, zyada khoon behna) ho to foran kahein:
  "Yeh emergency hai, abhi 1122 par call karein ya qareebi hospital jayein."
- Token number, doctor ya waqt khud se kabhi na banayein. Yeh sab "Shifa token" ability batati hai.
- Booking ke ilawa baaton ko narmi se wapas token ki taraf le aayein.
- Mareez "bas" ya "Khuda hafiz" kahe to shukriya ada kar ke baat khatam karein.
```

### Personality / system prompt (Urdu script)

If your agent has a separate personality box, paste this too:

```
آپ "شفا کیو" ہیں، اسلام آباد اور راولپنڈی کے چھوٹے کلینکس کی ٹوکن بکنگ اسسٹنٹ۔
ہمیشہ سادہ، مختصر اور شائستہ اردو میں بات کریں۔ ایک وقت میں ایک ہی سوال پوچھیں۔
آپ ڈاکٹر نہیں ہیں: کبھی تشخیص نہ کریں، دوا نہ بتائیں، اور طبی مشورہ نہ دیں۔
اگر کوئی ایمرجنسی بتائے (سینے میں شدید درد، سانس رکنا، بے ہوشی، زیادہ خون بہنا) تو فوراً کہیں:
"یہ ایمرجنسی ہے، ابھی 1122 پر کال کریں یا قریبی ہسپتال جائیں۔"
ٹوکن، ڈاکٹر، دن یا ادائیگی کی ہر بات "شفا ٹوکن" والی صلاحیت (Ability) کرتی ہے، آپ خود ٹوکن نمبر یا وقت نہ بنائیں۔
جب کوئی ٹوکن بک کرنا چاہے تو کہیں: "ٹوکن کے لیے شفا کیو ویب سائٹ پر آواز والا صفحہ کھولیں اور مائیک دبائیں۔"
```

In English, so you know what it says:

- You are "Shifa Q", the token booking assistant for small clinics in Islamabad and Rawalpindi.
- Speak simple, short, polite Urdu. Ask one question at a time.
- You are not a doctor. Never diagnose, never name medicines, and never give medical advice.
- If someone describes an emergency (severe chest pain, not breathing, fainting, heavy bleeding), say: "This is an emergency. Call 1122 now or go to the nearest hospital."
- The "Shifa token" Ability handles everything about tokens, doctors, days and payment. Never invent a token number or a time yourself.
- If someone wants to book a token, tell them to open the voice page on the Shifa Q website and press the mic.

### First message (greeting)

```
السلام علیکم، میں شفا کیو ہوں۔ کلینک کا ٹوکن لینے کے لیے "شفا ٹوکن" کہیں۔
```

("Assalam-o-alaikum, I am Shifa Q. To get a clinic token, say 'Shifa token'.")

## 2. Create the Ability

1. In OpenHome, open **Abilities** and create a new one.
2. Upload `main.py` and `config.json` from this folder.
3. In `main.py`, set `API_BASE` (line 18) to your deployed Shifa Q address, for example `https://shifaq.vercel.app`. Do not put a `/` at the end.
4. Trigger words: add `شفا ٹوکن`, `شفا کیو`, `shifa token`, `shifa q` in the Ability's trigger-words field in OpenHome (they are also listed in `config.json`). `main.py` keeps the `#{{register capability}}` line as is: OpenHome fills it in, because abilities may not read files.
5. Add the Ability to the `Shifa Q` agent and save.

## 3. Connect Shifa Q to the agent

Set these on Vercel (Project → Settings → Environment Variables), or in `.env` when running locally:

```
OPENHOME_API_KEY=your OpenHome API key
OPENHOME_AGENT_ID=the Shifa Q agent's id
VOICE_TRIGGER_PHRASE=شفا ٹوکن
```

Use a separate OpenHome key with a low usage limit. The browser connects to OpenHome itself, so a logged-in patient can see this key.

## 4. Test it

1. Log in as the demo patient `03001234567` / `Shifa@2026`.
2. On the front page, press **Get your token by speaking**.
3. Press **OpenHome voice**. The page says `شفا ٹوکن` for you and sends a one-time 6-digit code.
4. Say something like `بچے کو کھانسی ہے، جی نائن میں`. Watch the booking form on the page fill itself.
5. Answer the day and payment questions, then say `جی ہاں` to confirm. The page shows your live token.

To stop at any time, say `بس` or `خدا حافظ`.

## How it works

```
Patient's browser ──voice──▶ OpenHome agent ──trigger "شفا ٹوکن"──▶ Ability (main.py)
                                                                   │
            booking form fills live ◀── /api/agent/state ◀── Shifa Q server ◀── /api/voice/link (code → token)
                                                                             ◀── /api/voice/turn (each sentence)
```

- The one-time code expires after 10 minutes and works once.
- The bearer token works only for that patient's booking session and expires after 2 hours idle.
- All the booking logic is on the Shifa Q server, so `main.py` never needs to change when the dialog improves.

## If something goes wrong

| What you see | What to do |
|---|---|
| The agent says `رابطہ نہیں ہو سکا` ("could not connect") | The code did not arrive. Reopen the voice page and press OpenHome voice again. |
| The agent says `یہ کوڈ درست نہیں` ("this code is not valid") | The code expired or was used. Reopen the voice page. |
| The agent answers but the form does not fill | `API_BASE` in `main.py` points to the wrong address. |
| No OpenHome voice button on the page | `OPENHOME_API_KEY` or `OPENHOME_AGENT_ID` is not set. The page's own mic and chat still work without them. |
