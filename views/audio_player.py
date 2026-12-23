"""Background-music player (the audio side of Module 5, Sandbox).

Streamlit's st.audio cannot crossfade, so this embeds a small JavaScript player.

Two modes:
  headless=True   (used by the reader) - no visible player. The reader's own Pause / Skip / Volume
                  controls drive it: pass index=now_playing, paused=..., volume=.... If the browser
                  refuses to start audio by itself, a small "Enable music" button appears.
  headless=False  (used by sound_demo.py) - shows its own Start / Mute / volume / Test beep bar.

The audio engine lives on the PARENT page so music keeps playing (and fading) when Streamlit
re-runs and redraws this component. Tracks are addressed by INDEX (blockIds can repeat across
chapters).

Usage (views/reader.py):
    from views import audio_player
    audio_player.render_player(st.session_state.manifest, index=st.session_state.now_playing,
                               paused=st.session_state.paused,
                               volume=st.session_state.volume / 100, headless=True)
"""
import json

import streamlit as st

_TEMPLATE = r"""
<style>
  body { margin:0; font-family: -apple-system, system-ui, sans-serif; font-size:13px; color:#888; }
  .bar { display:flex; align-items:center; gap:8px; padding:6px 2px; }
  button { font:inherit; padding:5px 12px; border:1px solid #9995; border-radius:999px;
           background:transparent; color:inherit; cursor:pointer; white-space:nowrap; }
  button:hover { border-color:#999; }
  input[type=range] { width:90px; }
  #label { flex:1; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
</style>
<div class="bar" id="bar">
  <button id="start">&#9835; Start music</button>
  <button id="mute" style="display:none">Mute</button>
  <input id="vol" type="range" min="0" max="100" style="display:none" aria-label="Music volume">
  <button id="beep" title="Plays a short beep to check your speakers and browser">Test beep</button>
  <span id="label"></span>
</div>
<script>
const CFG = __CFG__;
const $ = id => document.getElementById(id);
const TOP = (() => { try { void window.parent.document; return window.parent; } catch (e) { return null; } })();
const HEADLESS = !!(CFG.headless && TOP);
if (HEADLESS) $("bar").style.display = "none";

function newEngine(scope, local) {
  const e = { scope, local, A: new scope.Audio(), B: new scope.Audio(), cur: null, started: false,
              muted: false, master: CFG.volume, fade: null, tick: null, t0: 0, tracks: [],
              gain: 1, error: null, note: "", userPaused: false };
  [e.A, e.B].forEach(a => {
    a.loop = true; a.preload = "auto"; a.volume = 0;
    a.onerror = () => { e.error = "Audio file could not be loaded. Restart Streamlit so /app/static works."; };
  });
  e.active = e.A; e.idle = e.B;
  return e;
}

let E;
if (TOP && !TOP.__bpForceLocal) E = TOP.__bpEngine = TOP.__bpEngine || newEngine(TOP, false);
else E = newEngine(window, true);
window.__bpLocalEngine = E;                      // handy for debugging
E.tracks = CFG.tracks;
if (CFG.controlVolume) E.master = CFG.volume;    // the reader's volume slider is the boss

const level = () => E.muted ? 0 : Math.min(1, E.master * E.gain);

// A reload of this component can leave a half-finished fade behind: settle it.
if (E.fade) {
  E.scope.clearInterval(E.fade); E.fade = null;
  E.idle.pause(); E.idle.volume = 0; E.active.volume = level();
}

// ---- "Enable music" button, shown on the parent page only if the browser blocks autoplay
const OVERLAY_ID = "bp-enable-music";
function showOverlay(show) {
  if (!TOP) return;
  const old = TOP.document.getElementById(OVERLAY_ID);
  if (old) old.remove();
  if (!show) return;
  const b = TOP.document.createElement("button");
  b.id = OVERLAY_ID; b.textContent = "\u266a Enable music";
  b.style.cssText = "position:fixed;right:1.2rem;bottom:5.5rem;z-index:60;padding:.5rem 1.1rem;" +
    "border:1px solid #C9A36A;border-radius:999px;background:#1C1814;color:#ECE3D0;" +
    "cursor:pointer;font:13px Georgia,serif;box-shadow:0 8px 24px rgba(0,0,0,.5)";
  b.onclick = () => {
    E.error = null; E.started = true; E.userPaused = false;
    const i = CFG.currentIndex == null ? 0 : CFG.currentIndex;
    E.cur = null; playIndex(i); b.remove();
  };
  TOP.document.body.appendChild(b);
}

function setLabel() {
  if (E.error) { $("label").textContent = "\u26a0 " + E.error; return; }
  const tr = E.tracks[E.cur];
  if (!tr) { $("label").textContent = ""; return; }
  const a = E.active;
  const st = E.started ? (a.paused ? "PAUSED" : "playing " + Math.floor(a.currentTime) + "s") +
                         " \u00b7 vol " + Math.round(a.volume * 100) + "%" : "";
  $("label").textContent = `\u266a ${tr.params.mood} \u00b7 ${tr.params.bpm} bpm \u00b7 ${st}${E.note}`;
}
function showControls() {
  $("start").style.display = E.started ? "none" : "";
  $("mute").style.display = $("vol").style.display = E.started ? "" : "none";
  $("mute").textContent = E.muted ? "Unmute" : "Mute";
  $("vol").value = Math.round(E.master * 100);
  setLabel();
}

function playIndex(i) {
  const tr = E.tracks[i];
  if (!E.started || !tr || tr.status !== "ready" || i === E.cur) return;
  const curTr = E.tracks[E.cur];
  if (curTr && curTr.audioUrl === tr.audioUrl) { E.cur = i; E.gain = tr.gain || 1; applyVolume(); return; }
  if (E.fade) { E.scope.clearInterval(E.fade); E.fade = null; E.idle.pause(); E.idle.volume = 0; }
  const prev = E.tracks[E.cur];
  const ms = (prev && prev.transitionOut && prev.transitionOut.ms) || 3000;
  const out = E.active, inn = E.idle, start = out.volume, t1 = E.scope.performance.now();
  E.error = null;
  inn.src = tr.audioUrl; inn.currentTime = 0; inn.volume = 0;
  inn.play().catch(err => {
    if (err.name === "AbortError") return;       // we paused it ourselves
    E.error = "Browser blocked or failed to play audio: " + err.name;
    if (HEADLESS && err.name === "NotAllowedError") showOverlay(true);
  });
  E.gain = tr.gain || 1; E.cur = i; E.active = inn; E.idle = out;
  E.fade = E.scope.setInterval(() => {
    const p = Math.min(1, (E.scope.performance.now() - t1) / ms);
    inn.volume = level() * p;
    out.volume = start * (1 - p);
    if (p >= 1) { E.scope.clearInterval(E.fade); E.fade = null; out.pause(); }
  }, 50);
}

function applyVolume() { if (!E.fade) E.active.volume = level(); }

function applyPause() {
  if (!E.started) return;
  if (CFG.paused) { E.A.pause(); E.B.pause(); E.userPaused = true; return; }
  if (E.userPaused) {
    E.userPaused = false;
    E.active.play().catch(() => {});
    if (E.fade) E.idle.play().catch(() => {});
  }
}

// Bar mode only: if the shared (parent-page) engine never actually starts, switch to a local one.
function checkAndFallback(index) {
  setTimeout(() => {
    if (E.local || E.error || !E.started || E.active.currentTime > 0.2) return;
    const old = E;
    [old.A, old.B].forEach(a => a.pause());
    if (TOP) TOP.__bpForceLocal = true;
    E = newEngine(window, true);
    window.__bpLocalEngine = E;
    E.tracks = CFG.tracks; E.master = old.master; E.muted = old.muted;
    E.started = true; E.t0 = performance.now(); E.note = " \u00b7 safe mode";
    playIndex(index); showControls();
  }, 1800);
}

$("start").onclick = () => {
  E.started = true; E.t0 = E.scope.performance.now();
  const first = CFG.currentIndex == null ? 0 : CFG.currentIndex;
  playIndex(first); showControls(); checkAndFallback(first);
};
$("mute").onclick = () => { E.muted = !E.muted; applyVolume(); showControls(); };
$("vol").oninput = e => { E.master = e.target.value / 100; E.muted = false; applyVolume(); };
$("beep").onclick = () => {
  try {
    const C = window.AudioContext || window.webkitAudioContext, ctx = new C();
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.value = 440; g.gain.value = 0.15; o.connect(g); g.connect(ctx.destination);
    o.start(); setTimeout(() => { o.stop(); ctx.close(); }, 700);
  } catch (e) { E.error = "Test beep failed: " + e.name; }
};

// Without a current index, follow the estimated schedule (estStart).
if (E.tick) E.scope.clearInterval(E.tick);
E.tick = E.scope.setInterval(() => {
  if (!E.started || CFG.currentIndex != null || !CFG.auto || E.userPaused) return;
  const s = (E.scope.performance.now() - E.t0) / 1000;
  let pick = null;
  E.tracks.forEach((t, i) => { if (t.status === "ready" && (t.estStart || 0) <= s) pick = i; });
  if (pick != null) playIndex(pick);
}, 1000);

if (!HEADLESS) setInterval(() => { try { setLabel(); } catch (e) {} }, 500);
showOverlay(false);
showControls();

// Headless: start by ourselves on first load (the reader gets here right after a button click).
if (HEADLESS && !E.started && !CFG.paused && E.tracks.length) {
  E.started = true; E.t0 = E.scope.performance.now();
}
function movementSections() {
  return TOP ? Array.from(TOP.document.querySelectorAll(".bp-movement")) : [];
}
function indexFromScroll() {
  const secs = movementSections();
  if (!secs.length) return null;
  const line = TOP.innerHeight * 0.4;
  let pick = 0;
  secs.forEach((s, i) => { if (s.getBoundingClientRect().top <= line) pick = i; });
  return pick;
}
if (HEADLESS && CFG.followScroll) {
  if (TOP.__bpScroll) TOP.removeEventListener("scroll", TOP.__bpScroll, true);
  let timer = null;
  TOP.__bpScroll = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const i = indexFromScroll();
      if (i != null && E.started && !E.userPaused && i < E.tracks.length) playIndex(i);
    }, 250);
  };
  TOP.addEventListener("scroll", TOP.__bpScroll, true);
}
else if (TOP && TOP.__bpScroll) { TOP.removeEventListener("scroll", TOP.__bpScroll, true); TOP.__bpScroll = null; }
const lastIdx = TOP ? TOP.__bpLastIdx : undefined;
if (E.started && CFG.currentIndex != null && CFG.currentIndex !== lastIdx) {
  playIndex(CFG.currentIndex);
  if (HEADLESS && CFG.followScroll && lastIdx !== undefined) {
    const sec = movementSections()[CFG.currentIndex];
    if (sec) sec.scrollIntoView({behavior: "smooth", block: "start"});
  }
}
if (TOP) TOP.__bpLastIdx = CFG.currentIndex;
applyVolume();
applyPause();
</script>
"""


def render_player(manifest, index=None, paused=False, volume=0.5, auto=True,
                  headless=False, follow_scroll=True):
    """Embed the music player.

    manifest : Music Generator output (st.session_state.manifest)
    index    : which track (block, by position) the reader is in now. Changing it -> crossfade.
    paused   : True pauses the music, False resumes it.
    volume   : master volume 0-1. In headless mode this follows the reader's slider every run.
    auto     : if index is None, switch tracks using the estimated start times.
    headless : no visible bar (reader mode); an "Enable music" button appears only if needed.
    """
    cfg = {"tracks": manifest["tracks"] if manifest else [], "currentIndex": index,
           "paused": bool(paused), "volume": float(volume), "auto": auto,
           "headless": headless, "controlVolume": headless, "followScroll": follow_scroll}
    markup = _TEMPLATE.replace("__CFG__", json.dumps(cfg))
    height = 1 if headless else 52
    if hasattr(st, "iframe"):                      # newer Streamlit
        st.iframe(markup, height=height)
    else:                                          # Streamlit 1.40-1.5x
        import streamlit.components.v1 as components
        components.html(markup, height=height)

_STOP = """
<script>
const TOP = (() => { try { void window.parent.document; return window.parent; } catch (e) { return null; } })();
const E = TOP && TOP.__bpEngine;
if (E) {
  if (E.fade) { E.scope.clearInterval(E.fade); E.fade = null; }
  if (E.tick) { E.scope.clearInterval(E.tick); E.tick = null; }
  [E.A, E.B].forEach(a => { a.pause(); a.volume = 0; });
  E.started = false; E.cur = null; E.userPaused = false;
}
if (TOP) {
  if (TOP.__bpScroll) { TOP.removeEventListener("scroll", TOP.__bpScroll, true); TOP.__bpScroll = null; }
  TOP.__bpLastIdx = undefined;
  const o = TOP.document.getElementById("bp-enable-music");
  if (o) o.remove();
}
</script>
"""

def stop():
    """Silence the background music (call when the reader page is left)."""
    if hasattr(st, "iframe"):
        st.iframe(_STOP, height=1)
    else:
        import streamlit.components.v1 as components
        components.html(_STOP, height=1)
