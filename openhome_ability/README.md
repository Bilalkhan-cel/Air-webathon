# Shifa Q · OpenHome Ability

A thin relay. The Shifa Q server runs the whole Urdu booking dialog; this Ability only links once and passes words back and forth.

**Full setup (agent name, Urdu personality prompt, greeting, voice, keys, testing): see [AGENT_CONFIG.md](AGENT_CONFIG.md).**

1. In OpenHome (app.openhome.com), create a new Ability and upload `main.py` and `config.json`.
2. Set `API_BASE` at the top of `main.py` to your deployed Shifa Q address (for example `https://shifaq.vercel.app`).
3. Trigger words: `شفا ٹوکن` (the web page says this for you).
4. In Shifa Q's environment set `OPENHOME_API_KEY` and `OPENHOME_AGENT_ID` (use a separate, low-limit key: the browser connects to OpenHome directly, so the key is visible to logged-in patients).

**Flow:** patient opens `/voice` → taps **OpenHome voice** → the page opens the agent's voice stream, says the trigger, then sends a one-time 6-digit code → the Ability swaps it at `/api/voice/link` for a bearer token → every sentence goes to `/api/voice/turn` → the page polls `/api/agent/state` and the booking form fills itself live.

Without OpenHome keys the same page still works with its own mic (Groq Whisper, or the browser's speech recognition) and a chat box.
