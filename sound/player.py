"""Crossfading background-music player for the reader page.

Streamlit's st.audio cannot crossfade, so this embeds a small JavaScript player.

How it stays reliable:
  * The audio engine normally lives on the PARENT page, so music keeps playing and fading when
    Streamlit re-runs and redraws this component.
  * If the browser silently refuses that (audio never starts), the player switches by itself to a
    local engine inside the component and shows a note.
  * The status text shows what the player is really doing (playing Ns, volume %), and the
    "Test beep" button checks that your browser + speakers can play sound at all.

Usage (in views/reader.py):
    from sound import render_player
    render_player(st.session_state.manifest, current_block="b2")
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
<div class="bar">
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

function newEngine(scope, local) {
  const e = { scope, local, A: new scope.Audio(), B: new scope.Audio(), cur: null, started: false,
              muted: false, master: CFG.volume, fade: null, tick: null, t0: 0, tracks: [],
              gain: 1, error: null, note: "" };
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

const level = () => E.muted ? 0 : Math.min(1, E.master * E.gain);

// A reload of this component can leave a half-finished fade behind: settle it.
if (E.fade) {
  E.scope.clearInterval(E.fade); E.fade = null;
  E.idle.pause(); E.idle.volume = 0; E.active.volume = level();
}

function setLabel() {
  if (E.error) { $("label").textContent = "\u26a0 " + E.error; return; }
  const tr = E.tracks.find(t => t.blockId === E.cur);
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

function playBlock(id) {
  const tr = E.tracks.find(t => t.blockId === id);
  if (!E.started || !tr || tr.status !== "ready" || id === E.cur) return;
  if (E.fade) { E.scope.clearInterval(E.fade); E.fade = null; E.idle.pause(); E.idle.volume = 0; }
  const prev = E.tracks.find(t => t.blockId === E.cur);
  const ms = (prev && prev.transitionOut && prev.transitionOut.ms) || 3000;
  const out = E.active, inn = E.idle, start = out.volume, t1 = E.scope.performance.now();
  E.error = null;
  inn.src = tr.audioUrl; inn.currentTime = 0; inn.volume = 0;
  inn.play().catch(err => { E.error = "Browser blocked or failed to play audio: " + err.name; });
  E.gain = tr.gain || 1; E.cur = id; E.active = inn; E.idle = out;
  E.fade = E.scope.setInterval(() => {
    const p = Math.min(1, (E.scope.performance.now() - t1) / ms);
    inn.volume = level() * p;
    out.volume = start * (1 - p);
    if (p >= 1) { E.scope.clearInterval(E.fade); E.fade = null; out.pause(); }
  }, 50);
}

function applyVolume() { if (!E.fade) E.active.volume = level(); }

// If the shared (parent-page) engine never actually starts, switch to a local engine.
function checkAndFallback(blockId) {
  setTimeout(() => {
    if (E.local || E.error || !E.started || E.active.currentTime > 0.2) return;
    const old = E;
    [old.A, old.B].forEach(a => a.pause());
    if (TOP) TOP.__bpForceLocal = true;
    E = newEngine(window, true);
    window.__bpLocalEngine = E;
    E.tracks = CFG.tracks; E.master = old.master; E.muted = old.muted;
    E.started = true; E.t0 = performance.now(); E.note = " \u00b7 safe mode";
    playBlock(blockId); showControls();
  }, 1800);
}

$("start").onclick = () => {
  E.started = true; E.t0 = E.scope.performance.now();
  const first = CFG.currentBlock || (E.tracks[0] && E.tracks[0].blockId);
  playBlock(first); showControls(); checkAndFallback(first);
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

// Follow the reader. Without a current block, fall back to the estimated schedule (estStart).
if (E.tick) E.scope.clearInterval(E.tick);
E.tick = E.scope.setInterval(() => {
  if (!E.started || CFG.currentBlock || !CFG.auto) return;
  const s = (E.scope.performance.now() - E.t0) / 1000;
  let pick = null;
  for (const t of E.tracks) if (t.status === "ready" && (t.estStart || 0) <= s) pick = t.blockId;
  if (pick) playBlock(pick);
}, 1000);

setInterval(() => { try { setLabel(); } catch (e) {} }, 500);
showControls();
if (E.started && CFG.currentBlock) playBlock(CFG.currentBlock);
</script>
"""


def render_player(manifest: dict, current_block: str | None = None,
                  auto: bool = True, volume: float = 0.5, height: int = 52):
    """Show the music bar.

    manifest      : Music Generator output (st.session_state.manifest)
    current_block : blockId of the block the reader is in now. Changes -> crossfade.
    auto          : if current_block is None, switch blocks using estimated start times.
    volume        : default master volume 0-1 (keep it moderate; text comes first).
    """
    cfg = {"tracks": manifest["tracks"] if manifest else [], "currentBlock": current_block,
           "auto": auto, "volume": volume}
    markup = _TEMPLATE.replace("__CFG__", json.dumps(cfg))
    if hasattr(st, "iframe"):                      # newer Streamlit
        st.iframe(markup, height=height)
    else:                                          # Streamlit 1.40-1.5x
        import streamlit.components.v1 as components
        components.html(markup, height=height)
