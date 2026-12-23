import streamlit as st

import ui
from backend import book_selection as bs


def _select(book_id):
    st.session_state.document = bs.load_document(book_id)
    st.session_state.analysis = None   # new text -> old soundtrack is stale
    st.session_state.manifest = None
    st.session_state.selected_section = 0
    st.session_state.now_pos = 0


def render():
    ui.heading(
        "Chapter II", "Choose a <em>book</em>",
        "Every title in the library is split into passages the score can follow.",
    )
    current = st.session_state.document
    chosen_id = current["docId"] if current else None

    ui.html(f'<div class="bp-shelf-head"><span>The library</span><span>{len(bs.LIBRARY)} titles</span></div>')
    for i, book in enumerate(bs.LIBRARY, start=1):
        chosen = book["id"] == chosen_id
        with st.container(key=f"row-{book['id']}-{'chosen' if chosen else 'idle'}"):
            left, right = st.columns([5, 1.25], vertical_alignment="center")
            ui.html(f"""
                <div class="bp-book">
                  <span class="no">No.{i:02d}</span>
                  <div><div class="ttl">{book['title']}</div>
                  <div class="by">{book['author']}, {book['year']}</div>
                  <div class="note">{book['note']}</div></div>
                </div>""", left)
            right.button(
                "Chosen" if chosen else "Choose", key=f"pick_{book['id']}",
                type="tertiary" if chosen else "secondary", disabled=chosen,
                width="stretch", on_click=_select, args=(book["id"],),
            )

    if current:
        with st.container(key="section"):
            st.session_state.selected_section = st.selectbox("Read from", range(0, current["chapters"]+1), format_func=bs.get_book_selection)

    ui.nav(next_label="Compose the score", next_disabled=current is None)
