/* Shifa Q: one-tap speech capture.
   Records with MediaRecorder and sends to /api/stt (Groq Whisper, Urdu-tuned).
   Falls back to the browser recognizer when the server has no STT key or the upload fails. */
(() => {
  "use strict";
  const GM = (window.SQ = window.SQ || {});
  const MAX_MS = 9000;

  function browserRecognizer(lang) {
    const R = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!R) return null;
    return () => new Promise((resolve, reject) => {
      const r = new R();
      r.lang = lang === "en" ? "en-PK" : "ur-PK";
      r.interimResults = false;
      r.maxAlternatives = 1;
      let done = false;
      r.onresult = (e) => { done = true; resolve(e.results[0][0].transcript || ""); };
      r.onerror = (e) => { if (!done) reject(new Error(e.error || "recognition")); };
      r.onend = () => { if (!done) resolve(""); };
      r.start();
      GM._stopRecognizer = () => r.stop();
    });
  }

  /* GM.mic({ server, lang, onState }) returns an object with toggle(): Promise<string|null> */
  GM.mic = function ({ server = true, lang = "ur", onState = () => {} } = {}) {
    let rec = null, chunks = [], stream = null, timer = null, resolver = null, busy = false;
    const canRecord = server && navigator.mediaDevices && window.MediaRecorder;
    const fallback = browserRecognizer(lang);

    async function upload(blob) {
      const fd = new FormData();
      fd.append("audio", blob, "speech.webm");
      const d = await GM.api("/api/stt", { method: "POST", form: fd });
      return d.text || "";
    }

    function stopTracks() { if (stream) stream.getTracks().forEach((t) => t.stop()); stream = null; }

    async function start() {
      if (!canRecord) {
        if (!fallback) { GM.toast(GM.i18n.error); return null; }
        busy = true; onState("listening");
        try { return await fallback(); } catch (e) { return null; } finally { busy = false; onState("idle"); }
      }
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
      catch (e) { GM.toast(GM.i18n.error); return null; }
      chunks = [];
      const type = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find((m) => MediaRecorder.isTypeSupported(m)) || "";
      rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
      rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      busy = true; onState("listening");
      const result = new Promise((res) => { resolver = res; });
      rec.onstop = async () => {
        clearTimeout(timer); stopTracks(); onState("thinking");
        const blob = new Blob(chunks, { type: rec.mimeType || "audio/webm" });
        let text = null;
        if (blob.size > 1200) {
          try { text = await upload(blob); }
          catch (e) { if (fallback && e.status === 503) { onState("listening"); try { text = await fallback(); } catch (_) { text = null; } } }
        }
        busy = false; onState("idle"); resolver(text);
      };
      rec.start();
      timer = setTimeout(() => rec && rec.state === "recording" && rec.stop(), MAX_MS);
      return result;
    }

    return {
      get busy() { return busy; },
      toggle() {
        if (rec && rec.state === "recording") { rec.stop(); return Promise.resolve(undefined); }
        if (busy && GM._stopRecognizer) { GM._stopRecognizer(); return Promise.resolve(undefined); }
        if (busy) return Promise.resolve(undefined);
        return start();
      },
    };
  };
})();
