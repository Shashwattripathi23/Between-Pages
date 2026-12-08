"""Standalone sound test page - no other module needed.

Run from the project root:   streamlit run sound_demo.py
Build a fake list of blocks, see the prompts/params they produce, and hear the crossfades.
"""
from pathlib import Path

import streamlit as st

from backend.music_generator import generate
from backend.music_params import MOODS
from views.audio_player import render_player

st.set_page_config(page_title="Sound design sandbox", page_icon="🎧", layout="centered")
st.title("🎧 Sound design sandbox")

n = st.slider("Number of blocks", 2, 6, 3)
blocks = []
for i in range(n):
    c1, c2, c3 = st.columns([2, 2, 2])
    mood = c1.selectbox(f"Block {i + 1} mood", MOODS, index=i % len(MOODS), key=f"m{i}")
    inten = c2.slider("Intensity", 0.0, 1.0, 0.4, 0.05, key=f"i{i}")
    pace = c3.selectbox("Pacing", ["slow", "medium", "fast"], key=f"p{i}")
    blocks.append({"blockId": f"b{i + 1}", "mood": mood, "intensity": inten, "pacing": pace,
                   "setting": "rain", "estStart": i * 20, "estDuration": 20})

manifest = generate({"docId": "demo", "wpm": 238, "blocks": blocks})
current = st.radio("Reader is currently in block", range(n), format_func=lambda i: f"b{i + 1}", horizontal=True)

st.caption("Click 'Test beep' first (you must hear it), then 'Start music' once, then switch blocks above.")
render_player(manifest, index=current)

with st.expander("Generated parameters and prompts"):
    for t in manifest["tracks"]:
        st.markdown(f"**{t['blockId']}** · fade out {t['transitionOut']['ms']} ms · gain {t['gain']}")
        st.code(t["prompt"], language=None)
        st.json(t["params"], expanded=False)

with st.expander("Can't hear anything? Test the audio file itself"):
    st.write("Press play on this normal Streamlit audio widget. If you hear a soft pad here but not in the "
             "music bar, the problem is the custom player. If you hear nothing here either, it is your "
             "browser tab or system output.")
    wav = Path(__file__).parent / "static" / "audio" / "fallback" / "calm.wav"
    if wav.exists():
        st.audio(wav.read_bytes(), format="audio/wav")
    else:
        st.info("Fallback loops are created the first time the generator runs.")
