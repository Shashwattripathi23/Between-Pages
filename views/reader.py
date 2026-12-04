"""Module 5 - Sandbox: the reading view."""
import streamlit as st

import state


def render():
    doc = st.session_state.document
    tracks = st.session_state.manifest["tracks"]

    st.header(doc["title"])
    st.caption(doc["author"])

    # Playback controls (dummy)
    with st.container(border=True):
        st.write(f"🎵 Now playing: **{tracks[0]['prompt']}**")
        c1, c2, c3, c4 = st.columns(4)
        c1.button("⏯ Pause")
        c2.button("⏭ Skip")
        c3.button("🔄 Regenerate")
        c4.slider("Volume", 0, 100, 70, label_visibility="collapsed")

    # Reader view
    for seg in doc["segments"]:
        st.write(seg["text"])

    st.divider()
    left, _, right = st.columns([1, 3, 1])
    left.button("← Back", on_click=state.go_back, width="stretch")
    right.button("Finish", on_click=state.go_to, args=("landing",), width="stretch")
