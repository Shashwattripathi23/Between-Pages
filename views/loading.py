import time

import streamlit as st

import state
from backend import text_analyzer, music_generator


def render():
    st.header("3 · Preparing your soundtrack")

    if st.session_state.manifest is None:
        wpm = st.session_state.reading_test["wpm"]
        with st.status("Working...", expanded=True) as status:
            st.write("Analyzing text...")
            st.session_state.analysis = text_analyzer.analyze(st.session_state.document, wpm)
            time.sleep(0.5)  # dummy delay
            st.write("Generating music...")
            st.session_state.manifest = music_generator.generate(st.session_state.analysis)
            time.sleep(0.5)  # dummy delay
            status.update(label="Soundtrack ready", state="complete")
    else:
        st.success("Soundtrack ready.")

    with st.expander("Debug: analyzer + generator output"):
        st.json({"analysis": st.session_state.analysis, "manifest": st.session_state.manifest})

    st.divider()
    state.nav_buttons(next_label="Start reading →")
