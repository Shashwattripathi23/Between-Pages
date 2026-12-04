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


def progress_bar():
    order = st.session_state.page_order
    idx = st.session_state.page_index
    st.progress((idx + 1) / len(order), text=f"Step {idx + 1} of {len(order)}")


def nav_buttons(back=True, next_label="Next →", next_disabled=False):
    """Standard Back / Next row at the bottom of a page."""
    left, _, right = st.columns([1, 3, 1])
    if back:
        left.button("← Back", on_click=go_back, width="stretch")
    if next_label:
        right.button(
            next_label, on_click=go_next, disabled=next_disabled,
            type="primary", width="stretch",
        )
