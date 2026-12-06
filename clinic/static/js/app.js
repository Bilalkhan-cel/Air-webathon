/* Shifa Q: shared helpers, live token polling, doctor queue auto-refresh. Vanilla JS, no build step. */
(() => {
  "use strict";
  const SQ = (window.SQ = window.SQ || {});
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";

  SQ.api = async function (url, { method = "GET", body, form } = {}) {
    const opts = { method, headers: { "X-CSRFToken": csrf, Accept: "application/json" }, credentials: "same-origin" };
    if (form) opts.body = form;
    else if (body !== undefined) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
    const res = await fetch(url, opts);
    let data = {};
    try { data = await res.json(); } catch (e) { /* not JSON */ }
    if (!res.ok) { const err = new Error(data.error || res.statusText); err.data = data; err.status = res.status; throw err; }
    return data;
  };

  let toastTimer;
  SQ.toast = function (msg) {
    const el = document.getElementById("toast");
    if (!el || !msg) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 4000);
  };

  SQ.ampm = function (hhmm) {
    if (!hhmm) return "–";
    const [h, m] = hhmm.split(":").map(Number);
    return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h >= 12 ? "PM" : "AM"}`;
  };

  /* Browser TTS. Returns false when the device has no voice for that language. */
  SQ.speak = function (text, lang = "ur", onend) {
    if (!("speechSynthesis" in window) || !text) return false;
    const want = lang === "ur" ? ["ur-PK", "ur-IN", "ur"] : ["en-PK", "en-IN", "en-GB", "en-US", "en"];
    const voices = speechSynthesis.getVoices();
    const voice = want.map((w) => voices.find((v) => v.lang && v.lang.toLowerCase().startsWith(w.toLowerCase()))).find(Boolean);
    if (!voice) return false;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.voice = voice; u.lang = voice.lang; u.rate = 0.98;
    if (onend) u.onend = onend;
    speechSynthesis.speak(u);
    return true;
  };
  if ("speechSynthesis" in window) speechSynthesis.getVoices();

  // ------------------------------------------------------------ live token (patient pages)
  const liveEls = [...document.querySelectorAll("[data-live]")].filter((el) => el.dataset.live);
  async function pollTokens() {
    for (const el of liveEls) {
      try {
        const d = await SQ.api(`/api/token/${el.dataset.live}`);
        const set = (k, v) => el.querySelectorAll(`[data-f="${k}"]`).forEach((n) => { n.textContent = v; });
        set("eta", SQ.ampm(d.eta)); set("ahead", d.ahead); set("serving", d.serving ?? "–");
        const turn = el.querySelector('[data-f="turn"]');
        if (turn) {
          const was = !turn.hidden;
          turn.hidden = !(d.your_turn || d.soon);
          const txt = el.querySelector('[data-f="turn-text"]');
          if (txt && d.your_turn) txt.textContent = document.dir === "rtl" ? "آپ کی باری ہے، اندر تشریف لے جائیں" : "It's your turn, please go in";
          if (!was && !turn.hidden && navigator.vibrate) navigator.vibrate([200, 100, 200]);
        }
        if (["done", "no_show", "cancelled"].includes(d.status) && el.classList.contains("ticket")) location.reload();
      } catch (e) { /* offline: try again next round */ }
    }
  }
  if (liveEls.length) setInterval(pollTokens, 12000);

  // ------------------------------------------------------------ doctor: queue refreshes itself on new bookings
  const dash = document.getElementById("dash");
  if (dash) {
    let pendingReload = false;
    const busy = () => [...document.querySelectorAll(".visit-form input, .visit-form textarea, .walkin input")]
      .some((f) => f.value && f.type !== "hidden" && f.type !== "checkbox");
    setInterval(async () => {
      try {
        const d = await SQ.api(dash.dataset.src);
        if (d.v === dash.dataset.version) return;
        if (busy()) {
          if (!pendingReload) SQ.toast("New booking in the queue. It will show when you finish this visit.");
          pendingReload = true;
        } else location.reload();
      } catch (e) { /* ignore */ }
    }, 8000);
  }

  // ------------------------------------------------------------ doctor: AI Urdu instructions from the prescription
  const rxBtn = document.getElementById("rx-urdu");
  if (rxBtn) rxBtn.addEventListener("click", async () => {
    const rx = document.getElementById("rx"), adv = document.getElementById("advice");
    if (!rx.value.trim()) { SQ.toast("Write the prescription first."); rx.focus(); return; }
    rxBtn.disabled = true; rxBtn.setAttribute("aria-busy", "true");
    try {
      const d = await SQ.api(rxBtn.dataset.src, { method: "POST", body: { prescription: rx.value, advice: adv.value } });
      adv.value = (adv.value ? adv.value.trim() + "\n\n" : "") + d.text;
      adv.dir = "auto"; adv.rows = Math.min(10, d.text.split("\n").length + 2);
    } catch (e) {
      SQ.toast(e.status === 503 ? "AI is not set up on this server (GROQ_API_KEY)." : SQ.i18n.error);
    } finally { rxBtn.disabled = false; rxBtn.removeAttribute("aria-busy"); }
  });
})();
