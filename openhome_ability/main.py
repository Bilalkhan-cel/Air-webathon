"""Shifa Q token booking: OpenHome Ability (thin relay, Urdu).

The Shifa Q web page opens this agent's voice stream, says the trigger phrase ("شفا ٹوکن"), and then sends
the one-time link code by itself. This Ability swaps the code for a bearer token, and from then on relays
every sentence to Shifa Q's server, which runs the booking dialog and fills the patient's form live.
All logic lives on the server, so this file never needs changing when the dialog improves.
"""
import json
import os
import re

import aiohttp

from src.agent.capability import MatchingCapability
from src.agent.capability_worker import CapabilityWorker
from src.main import AgentWorker

API_BASE = "https://YOUR-SHIFAQ-APP.vercel.app"      # set to your deployed Shifa Q address
TIMEOUT = aiohttp.ClientTimeout(total=20)
EXIT = ("بس", "خدا حافظ", "اللہ حافظ", "ختم", "stop", "bye")
DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def wants_exit(text):
    """Whole words only, so 'بس' does not fire inside 'بستر' and similar."""
    words = re.findall(r"\w+", (text or "").lower())
    joined = " ".join(words)
    return any((w in words) if " " not in w else (w in joined) for w in EXIT)


def extract_code(text):
    digits = re.sub(r"\D", "", (text or "").translate(DIGITS))
    return digits[:6] if len(digits) >= 6 else None


class ShifaTokenCapability(MatchingCapability):
    worker: AgentWorker = None
    capability_worker: CapabilityWorker = None

    @classmethod
    def register_capability(cls) -> "MatchingCapability":
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8") as f:
            data = json.load(f)
        return cls(unique_name=data["unique_name"], matching_hotwords=data["matching_hotwords"])

    def call(self, worker: AgentWorker):
        self.worker = worker
        self.capability_worker = CapabilityWorker(self.worker)
        self.worker.session_tasks.create(self.run())

    async def api_call(self, path, payload, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            async with aiohttp.ClientSession(timeout=TIMEOUT) as s:
                async with s.post(API_BASE.rstrip("/") + path, json=payload, headers=headers) as r:
                    data = await r.json(content_type=None)
                    return data if isinstance(data, dict) else {}
        except Exception as e:                                   # network down, bad JSON, timeout
            self.worker.editor_logging_handler.error(f"Shifa Q API error: {e}")
            return {}

    async def run(self):
        try:
            await self.capability_worker.speak("جی، ایک لمحہ۔")
            code = extract_code(await self.capability_worker.user_response())
            if not code:
                await self.capability_worker.speak("رابطہ نہیں ہو سکا۔ ویب سائٹ پر آواز والا صفحہ دوبارہ کھولیں۔")
                return
            link = await self.api_call("/api/voice/link", {"code": code})
            token = link.get("token")
            if not token:
                await self.capability_worker.speak(link.get("speech") or "معذرت، ابھی رابطہ نہیں ہو سکا۔")
                return
            await self.capability_worker.speak(link.get("speech", "بتائیں کس ڈاکٹر کی ضرورت ہے؟"))
            for _ in range(20):                                  # a booking takes about 6 turns
                said = (await self.capability_worker.user_response() or "").strip()
                if not said:
                    continue
                if wants_exit(said):
                    await self.capability_worker.speak("ٹھیک ہے، خدا حافظ۔")
                    return
                out = await self.api_call("/api/voice/turn", {"text": said}, token)
                await self.capability_worker.speak(out.get("speech") or "معذرت، دوبارہ بتائیں؟")
                if out.get("done") or out.get("error") == "unauthorized":
                    return
        finally:
            self.capability_worker.resume_normal_flow()
