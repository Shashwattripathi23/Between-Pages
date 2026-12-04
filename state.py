"""Session state + navigation helpers shared by all views."""
import streamlit as st

DEFAULTS = {
    "page_index": 0,
    "reading_test": None,   # Reading Test output  (wpm, comprehensionScore, ...)
    "document": None,       # Book Selection output (docId, title, segments, ...)
    "analysis": None,       # Text Analyzer output  (blocks)
    "manifest": None,       # Music Generator output (tracks)
}


def init(page_order):
    st.session_state.setdefault("page_order", page_order)
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)


def current():
    return st.session_state.page_order[st.session_state.page_index]


def go_next():
    st.session_state.page_index = min(
        st.session_state.page_index + 1, len(st.session_state.page_order) - 1
    )


def go_back():
    st.session_state.page_index = max(st.session_state.page_index - 1, 0)


def go_to(page):
    st.session_state.page_index = st.session_state.page_order.index(page)
