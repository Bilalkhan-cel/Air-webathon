"""Groq (OpenAI-compatible) client, used the same way as in PassQ.

Free tier, no credit card. Short prompts and low max_tokens keep us inside the
tokens-per-minute limit. Every caller has a rule-based fallback, so a missing key,
a rate limit or an outage never breaks the app.
"""
import os
import re
import time

GROQ_BASE = "https://api.groq.com/openai/v1"
MAX_RATE_LIMIT_WAIT = 8


class LLMUnavailable(Exception):
    pass


def configured():
    return bool(os.getenv("GROQ_API_KEY"))


def _model():
    return os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b"


def _client():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise LLMUnavailable("GROQ_API_KEY not set")
    from openai import OpenAI
    return OpenAI(api_key=key, base_url=GROQ_BASE, timeout=12, max_retries=0)


def _extra(model):
    # Reasoning models think before answering; keep that short so replies are fast.
    return {"reasoning_effort": "low"} if "gpt-oss" in model else {}


def _retry_after(err):
    try:
        v = err.response.headers.get("retry-after")
        if v:
            return float(v)
    except Exception:
        pass
    m = re.search(r"try again in ([\d.]+)s", str(err))
    return float(m.group(1)) if m else None


def complete(system, user, *, max_tokens=300, temperature=0.2, json_mode=False):
    """One chat completion. Raises LLMUnavailable on any failure."""
    from openai import RateLimitError
    client, model = _client(), _model()
    kwargs = dict(model=model, temperature=temperature, max_tokens=max_tokens,
                  messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                  **_extra(model))
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    retried = False
    while True:
        try:
            resp = client.chat.completions.create(**kwargs)
            text = (resp.choices[0].message.content or "").strip()
            if not text:
                raise LLMUnavailable("empty reply")
            return text
        except RateLimitError as e:
            wait = _retry_after(e)
            if not retried and wait is not None and wait <= MAX_RATE_LIMIT_WAIT:
                retried = True
                time.sleep(wait + 0.3)
                continue
            raise LLMUnavailable("rate limited") from e
        except LLMUnavailable:
            raise
        except Exception as e:  # network, auth, model errors
            raise LLMUnavailable(f"{type(e).__name__}") from e


def plain(text):
    """Speech and chat bubbles are plain text: strip stray markdown."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text or "")
    text = re.sub(r"(?m)^\s*#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^\s*[-*]\s+", "", text)
    return text.strip()
