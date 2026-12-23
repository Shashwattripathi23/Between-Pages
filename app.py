"""Between the Pages - entry point.

Run with:  streamlit run app.py
"""
import streamlit as st

import state
import ui
from views import landing, reading_test, book_selection, loading, reader, audio_player

st.set_page_config(page_title="Between the Pages", page_icon="📖", layout="centered")

# Page key -> render function. Order here is the UI flow order.
PAGES = {
    "landing": landing.render,
    "reading_test": reading_test.render,
    "book_selection": book_selection.render,
    "loading": loading.render,
    "reader": reader.render,
}

state.init(list(PAGES))
ui.load_css()
ui.running_head(state.current())
if state.current() != "reader" and st.session_state.get("music_on"):
    audio_player.stop()
    st.session_state.music_on = False
    st.session_state.paused = False      # next reading session starts unpaused
PAGES[state.current()]()
