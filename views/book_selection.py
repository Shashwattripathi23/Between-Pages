import streamlit as st

import state
from backend import book_selection as bs


def _select(document):
    st.session_state.document = document
    st.session_state.analysis = None   # new text -> old soundtrack is stale
    st.session_state.manifest = None


def render():
    st.header("2 · Choose what to read")

    titles = [f"{b['title']} — {b['author']}" for b in bs.LIBRARY]
    choice = st.selectbox("Book", titles)
    st.selectbox("Chapter / section", ["Whole book", "Chapter 1", "Chapter 2"])
    if st.button("Use this book"):
        _select(bs.load_document(bs.LIBRARY[titles.index(choice)]["id"]))

    doc = st.session_state.document
    if doc:
        st.success(f"Selected: **{doc['title']}** ({doc['totalWords']} words, "
                   f"{len(doc['segments'])} segments)")

    st.divider()
    state.nav_buttons(next_label="Generate music →", next_disabled=doc is None)
