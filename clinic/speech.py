"""Free Urdu speech-to-text: Whisper large-v3 hosted on Groq (same as PassQ).

If no key is set, /api/stt answers 503 and the browser falls back to its own
speech recognition, then to typing.
"""
import os
import re

import requests

GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
MAX_AUDIO_BYTES = 4 * 1024 * 1024  # Vercel caps request bodies at 4.5 MB

# A short Urdu hint keeps Whisper in Urdu script and primes this domain's words.
URDU_PROMPT = ("یہ کلینک میں ڈاکٹر سے ٹوکن لینے کی اردو گفتگو ہے۔ ڈاکٹر، بچوں کا ڈاکٹر، دل، جلد، دانت، "
               "گائنی، ناک کان گلا، بخار، کھانسی، درد، آج، کل، پرسوں، شام، ٹوکن، فیس، جاز کیش، ایزی پیسہ، جی ہاں، نہیں۔")

# Phrases Whisper "hears" in silence or noise (subtitle credits etc.).
_HALLUCINATIONS = re.compile(r"(سبسکرائب|subscribe|ترجمہ|subtitles|amara|شکریہ ادا|thanks for watching)", re.I)


class SpeechUnavailable(Exception):
    pass


def is_configured():
    return bool(os.getenv("GROQ_API_KEY"))


def transcribe_urdu(audio_bytes, filename="speech.webm", mimetype="audio/webm"):
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise SpeechUnavailable("GROQ_API_KEY is not set")
    try:
        resp = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {key}"},
            files={"file": (filename, audio_bytes, mimetype or "application/octet-stream")},
            data={"model": os.getenv("GROQ_STT_MODEL", "whisper-large-v3"), "language": "ur",
                  "temperature": "0", "response_format": "json", "prompt": URDU_PROMPT},
            timeout=20,
        )
    except requests.RequestException as exc:
        raise SpeechUnavailable("network error") from exc
    if resp.status_code != 200:
        raise SpeechUnavailable(f"provider returned {resp.status_code}")
    text = (resp.json().get("text") or "").strip()
    return "" if _HALLUCINATIONS.search(text) else text
