/* Voice booking page (PassQ pattern): the patient talks in Urdu and the booking form fills itself.
   Two ways to talk, one server brain (/api/agent/* and the OpenHome Ability both drive the same AgentSession):
   - Local: mic -> /api/stt (Groq Whisper) or the browser recognizer -> /api/agent/turn -> speak reply.
   - OpenHome: browser opens the agent's voice-stream WebSocket, sends the trigger phrase, then the one-time
     link code; the Shifa Q Ability relays every sentence to /api/voice/turn. The page polls /api/agent/state. */
(() => {
  "use strict";
  const SQ = window.SQ, cfg = window.SQ_VOICE || {};
  const $ = (s, r = document) => r.querySelector(s);
  const orb = $("#orb"), statusEl = $("#vstatus"), chat = $("#chat"), audioEl = $("#vaudio");
  const STEPS = ["specialty", "doctor", "date", "symptoms", "pay", "confirm", "done"];
  const UR = {
    tap: "بات شروع کرنے کے لیے دبائیں", your_turn: "اب آپ بولیں، مائیک دبائیں", listening: "سن رہا ہوں… بات ختم ہو تو دوبارہ دبائیں",
    thinking: "سمجھ رہا ہوں…", speaking: "ایجنٹ بول رہا ہے…", done: "ٹوکن بن گیا!", error: "کچھ غلط ہو گیا، دوبارہ کوشش کریں",
    connecting: "اوپن ہوم سے رابطہ ہو رہا ہے…", connected: "منسلک، ذرا سنیے…", lost: "رابطہ ٹوٹ گیا", busy: "تھوڑی دیر بعد کوشش کریں",
  };
  const PAY = { clinic: "At the clinic", jazzcash: "JazzCash", easypaisa: "Easypaisa" };
  let started = false, mode = "local", lastV = "", busy = false;
  const setStatus = (s) => { statusEl.textContent = s; };

  // ---------------------------------------------------------------- render
  function renderChat(transcript) {
    chat.innerHTML = "";
    (transcript || []).slice(-12).forEach((m) => {
      const el = document.createElement("div");
      el.className = "msg " + (m.role === "user" ? "user" : "agent");
      el.dir = "auto"; el.textContent = m.text;
      chat.appendChild(el);
    });
    chat.scrollTop = chat.scrollHeight;
  }
  const fmtDate = (iso) => {
    if (!iso) return "–";
    const d = new Date(iso + "T00:00:00"), t = new Date(); t.setHours(0, 0, 0, 0);
    const diff = Math.round((d - t) / 864e5);
    return diff === 0 ? "Today" : diff === 1 ? "Tomorrow" : d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" });
  };
  function opt(list, items, render) {
    list.innerHTML = "";
    items.forEach((it, i) => {
      const li = document.createElement("li");
      const b = document.createElement("button");
      b.type = "button"; b.innerHTML = `<span class="o-n">${i + 1}</span>`;
      const span = document.createElement("span"); span.textContent = render(it); b.appendChild(span);
      b.addEventListener("click", () => say(String(i + 1)));
      li.appendChild(b); list.appendChild(li);
    });
  }
  function renderForm(state) {
    const d = state.draft || {}, cur = d.step || "specialty", ci = STEPS.indexOf(cur);
    document.querySelectorAll("#steps > li").forEach((li) => {
      const i = STEPS.indexOf(li.dataset.step);
      li.classList.toggle("filled", i < ci || cur === "done");
      li.classList.toggle("active", li.dataset.step === cur);
    });
    const set = (k, v) => { const el = $(`[data-v="${k}"]`); if (el.textContent !== v) { el.textContent = v; el.classList.remove("pop"); void el.offsetWidth; el.classList.add("pop"); } };
    set("specialty", d.specialty_label || "–");
    set("doctor", d.doctor ? `${d.doctor.name} · ${d.doctor.area} · Rs ${d.doctor.fee.toLocaleString()}` : "–");
    const slot = (d.offered_dates || []).find((x) => x.date === d.date);
    set("date", d.date ? fmtDate(d.date) + (slot && slot.number ? ` · #${slot.number} · ~${SQ.ampm(slot.time)}` : "") : "–");
    set("symptoms", d.symptoms || (ci > STEPS.indexOf("symptoms") ? "—" : "–"));
    set("pay", d.pay_method ? PAY[d.pay_method] : "–");
    set("confirm", cur === "done" ? "✓" : "–");
    opt($('[data-opts="doctors"]'), cur === "doctor" ? d.offered_doctors || [] : [], (x) => `${x.name} · ${x.area} · Rs ${x.fee.toLocaleString()}`);
    opt($('[data-opts="dates"]'), cur === "date" ? d.offered_dates || [] : [], (x) => fmtDate(x.date) + (x.number ? ` · Token #${x.number} · ~${SQ.ampm(x.time)}` : ""));
    const tk = state.token, box = $("#done-ticket");
    if (tk && cur === "done") {
      box.hidden = false;
      $('[data-t="number"]', box).textContent = tk.number;
      $('[data-t="doctor"]', box).textContent = d.doctor ? d.doctor.name : "";
      $('[data-t="when"]', box).textContent = fmtDate(d.date);
      $('[data-t="time"]', box).textContent = SQ.ampm(tk.time);
      $('[data-t="link"]', box).href = cfg.tokenUrl.replace("REF", tk.ref);
      const pay = $('[data-t="pay"]', box);
      pay.hidden = tk.pay_method === "clinic" || tk.paid;
      pay.href = cfg.payUrl.replace("REF", tk.ref);
    } else box.hidden = true;
  }
  function apply(state) {
    if (!state || state.v === lastV) return;
    lastV = state.v;
    renderChat(state.transcript);
    renderForm(state);
  }

  // ---------------------------------------------------------------- speech out (local mode)
  function speakUr(text, done) {
    orb.classList.add("speaking"); setStatus(UR.speaking);
    const finish = () => { orb.classList.remove("speaking"); done && done(); };
    if (SQ.speak(text, "ur", finish)) return;
    // No Urdu voice on this device: free Google TTS, sentence by sentence.
    const parts = text.split(/(?<=[۔؟!])\s*/).flatMap((p) => p.length > 190 ? p.match(/.{1,190}(\s|$)/g) : [p]).filter((p) => p.trim());
    const next = () => {
      const p = parts.shift();
      if (!p) return finish();
      audioEl.src = "https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=ur&q=" + encodeURIComponent(p);
      audioEl.onended = next; audioEl.onerror = finish;
      audioEl.play().catch(finish);
    };
    next();
  }

  // ---------------------------------------------------------------- local brain
  async function startLocal() {
    started = true; busy = true; setStatus(UR.thinking);
    try {
      const s = await SQ.api("/api/agent/reset", { method: "POST" });
      apply(s);
      speakUr(s.speech, () => { busy = false; setStatus(UR.your_turn); });
    } catch (e) { busy = false; setStatus(UR.error); }
  }
  async function say(text) {
    text = (text || "").trim();
    if (!text) return;
    if (mode === "openhome" && oh.isOpen()) { oh.sendText(text); oh.echo(text); return; }
    if (!started) await startLocal();
    busy = true; setStatus(UR.thinking);
    try {
      const s = await SQ.api("/api/agent/turn", { method: "POST", body: { text } });
      apply(s);
      speakUr(s.speech, () => { busy = false; setStatus(s.done && s.token ? UR.done : UR.your_turn); });
    } catch (e) { busy = false; setStatus(e.status === 429 ? UR.busy : UR.error); }
  }

  const mic = SQ.mic({
    server: cfg.stt !== false, lang: "ur",
    onState(s) {
      orb.classList.toggle("listening", s === "listening");
      if (s === "listening") setStatus(UR.listening);
      if (s === "thinking") setStatus(UR.thinking);
    },
  });
  async function talk() {
    if (mode === "openhome") return oh.talk();
    if (!started) return startLocal();
    if (busy && !mic.busy) { if ("speechSynthesis" in window) speechSynthesis.cancel(); audioEl.pause(); orb.classList.remove("speaking"); busy = false; }
    const text = await mic.toggle();
    if (text === undefined) return;
    if (!text) { setStatus(UR.your_turn); return; }
    say(text);
  }

  // ---------------------------------------------------------------- OpenHome
  const oh = (() => {
    let ws = null, code = null, triggerSent = false, codeSent = false, myTurn = false, timer = null, poll = null, ended = false;
    const MSE = window.ManagedMediaSource || window.MediaSource;
    let ms = null, sb = null, q = [], blobs = [];
    const isOpen = () => ws && ws.readyState === WebSocket.OPEN;
    const send = (type, data) => isOpen() && ws.send(JSON.stringify({ type, data }));
    const sendText = (t) => send("transcribed", t);
    function initAudio() {
      q = []; blobs = []; sb = null;
      if (!MSE || !MSE.isTypeSupported || !MSE.isTypeSupported("audio/mpeg")) { ms = null; return; }
      ms = new MSE(); audioEl.src = URL.createObjectURL(ms);
      ms.addEventListener("sourceopen", () => {
        try { sb = ms.addSourceBuffer("audio/mpeg"); sb.mode = "sequence"; sb.addEventListener("updateend", drain); } catch (e) { ms = null; }
      });
    }
    function drain() { if (sb && !sb.updating && q.length) { try { sb.appendBuffer(q.shift()); } catch (e) { initAudio(); } } }
    function queue(b64) {
      let bytes; try { const bin = atob(b64); bytes = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i); } catch (e) { return; }
      if (ms) { q.push(bytes); drain(); audioEl.play().catch(() => {}); } else blobs.push(bytes);
    }
    function playBlobs(done) {
      if (!blobs.length) return done();
      const url = URL.createObjectURL(new Blob(blobs, { type: "audio/mpeg" })); blobs = [];
      const p = new Audio(url); p.onended = p.onerror = () => { URL.revokeObjectURL(url); done(); }; p.play().catch(done);
    }
    function afterTurn() {
      if (!triggerSent) { clearTimeout(timer); trigger(); return; }
      if (!codeSent && code) { codeSent = true; sendText(code); return; }
      myTurn = true; setStatus(UR.your_turn);
    }
    function trigger() { if (!triggerSent && isOpen()) { triggerSent = true; sendText(cfg.trigger); } }
    async function connect() {
      ended = false; setStatus(UR.connecting); orb.classList.add("live");
      let j;
      try { j = await SQ.api("/api/voice/session"); } catch (e) { setStatus(e.status === 429 ? UR.busy : UR.error); orb.classList.remove("live"); return; }
      code = j.code; cfg.trigger = j.trigger || cfg.trigger; triggerSent = codeSent = false;
      ws = new WebSocket(j.ws_url);
      ws.onopen = () => { setStatus(UR.connected); initAudio(); timer = setTimeout(trigger, 2500); };
      ws.onmessage = (ev) => {
        let m; try { m = JSON.parse(ev.data); } catch (e) { return; }
        if (m.type === "audio") { queue(m.data); send("ack", "audio-received"); }
        else if (m.type === "text") {
          if (m.data === "audio-init") { myTurn = false; orb.classList.add("speaking"); setStatus(UR.speaking); send("text", "bot-speaking"); }
          else if (m.data === "audio-end") { send("text", "bot-speak-end"); orb.classList.remove("speaking"); ms ? afterTurn() : playBlobs(afterTurn); }
        }
      };
      ws.onclose = () => { clearTimeout(timer); orb.classList.remove("speaking", "live"); if (!ended) setStatus(UR.lost); };
      clearInterval(poll);
      poll = setInterval(async () => { try { apply(await SQ.api("/api/agent/state")); } catch (e) { /* */ } }, 1500);
    }
    async function talk() {
      if (!isOpen()) return connect();
      if (!myTurn && !mic.busy) return;
      const text = await mic.toggle();
      if (text === undefined) return;
      if (!text) { setStatus(UR.your_turn); return; }
      myTurn = false; sendText(text);
    }
    function echo() { /* the server transcript shows it on the next poll */ }
    function hangUp() { ended = true; clearInterval(poll); try { ws && ws.close(); } catch (e) { /* */ } }
    window.addEventListener("pagehide", hangUp);
    return { isOpen, sendText, talk, echo, hangUp };
  })();

  // ---------------------------------------------------------------- wire up
  orb.addEventListener("click", talk);
  $("#say").addEventListener("submit", (e) => { e.preventDefault(); const i = $("#say-text"); const v = i.value; i.value = ""; say(v); });
  document.querySelectorAll("[data-say]").forEach((b) => b.addEventListener("click", () => say(b.dataset.say)));
  $("#vreset").addEventListener("click", () => { oh.hangUp(); mode = "local"; lastV = ""; started = false; startLocal(); });
  const modeBtn = $("#vmode");
  if (modeBtn) modeBtn.addEventListener("click", () => {
    mode = mode === "openhome" ? "local" : "openhome";
    modeBtn.classList.toggle("on", mode === "openhome");
    if (mode === "openhome") { if ("speechSynthesis" in window) speechSynthesis.cancel(); oh.talk(); } else { oh.hangUp(); setStatus(UR.tap); }
  });
  setStatus(UR.tap);
  SQ.api("/api/agent/state").then((s) => { if (s.draft && s.draft.step && s.draft.step !== "done" && (s.transcript || []).length) { started = true; apply(s); setStatus(UR.your_turn); } }).catch(() => {});
})();
