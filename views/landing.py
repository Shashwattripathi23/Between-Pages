import streamlit as st

import state
import ui

CONTENTS = [
    ("I", "Find your pace", "A short timed passage, so we know how fast your pages turn.", "1 min"),
    ("II", "Choose a book", "Pick a title from the library, or a single chapter.", "Library"),
    ("III", "Tune the score", "Each passage is read for mood and set to music.", "While you wait"),
    ("IV", "Read", "The music follows you, turning when the story turns.", "As long as you like"),
]


def render():
    ui.html("""
        <section class="bp-hero">
          <div class="bp-eyebrow">A reading room with its own score</div>
          <div class="bp-title">Between<br><em>the</em> Pages</div>
          <p class="bp-lede">Open a book and the music follows you through it: quieter in the
          drawing room, darker out on the moor, and changing when the story changes.</p>
        </section>""")
    ui.html(ui.staff())

    rows = "".join(
        f'<div class="bp-toc-row"><span class="n">{n}</span>'
        f'<span class="t">{t}<small>{d}</small></span><span class="lead"></span>'
        f'<span class="p">{p}</span></div>'
        for n, t, d, p in CONTENTS
    )
    ui.html(f'<div class="bp-toc"><div class="bp-toc-label">Contents</div>{rows}</div>')

    with st.container(key="cta"):
        st.button("Open the book  →", key="nav_next", type="primary", on_click=state.go_next)
