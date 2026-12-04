"""Presentation helpers: stylesheet, running header, headings, ornaments, nav."""
from pathlib import Path

import streamlit as st

import state

_CSS = Path(__file__).parent / "assets" / "style.css"

# (page key, numeral, short name) for the running header. Landing has none.
STEPS = [
    ("reading_test", "I", "Pace"),
    ("book_selection", "II", "Book"),
    ("loading", "III", "Score"),
    ("reader", "IV", "Read"),
]


def collapse(markup: str) -> str:
    """Flatten HTML to one line so Markdown never treats it as text/code."""
    return " ".join(line.strip() for line in markup.splitlines() if line.strip())


def html(markup: str, target=st):
    target.markdown(collapse(markup), unsafe_allow_html=True)


def load_css():
    html(f"<style>{_CSS.read_text(encoding='utf-8')}</style>")


def roman(n: int) -> str:
    out = ""
    for value, sym in [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= value:
            out, n = out + sym, n - value
    return out


def clock(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02d}"


# ── Layout pieces ────────────────────────────────────────────────────────────

def running_head(page: str):
    if page == "landing":
        return
    items, before = [], True
    for key, num, name in STEPS:
        if key == page:
            cls, before = "now", False
        else:
            cls = "done" if before else "todo"
        items.append(f'<li class="{cls}"><span>{num}</span>{name}</li>')
    html(f"""
        <header class="bp-head">
          <div class="bp-mark">Between <em>the</em> Pages</div>
          <ol class="bp-steps">{''.join(items)}</ol>
        </header>""")


def heading(eyebrow: str, title: str, lede: str | None = None):
    html(f"""
        <div class="bp-eyebrow">{eyebrow}</div>
        <div class="bp-title">{title}</div>
        {f'<p class="bp-lede">{lede}</p>' if lede else ''}""")


def staff(notes=((70, 52), (150, 37), (230, 45), (310, 30), (390, 60), (470, 37), (550, 22))):
    """A five-line stave with a short phrase of notes, used as an ornament."""
    lines = "".join(f'<line x1="0" x2="620" y1="{y}" y2="{y}"/>' for y in range(15, 76, 15))
    heads = "".join(
        f'<g class="nt" style="animation-delay:{i * 0.18:.2f}s">'
        f'<ellipse cx="{x}" cy="{y}" rx="7.5" ry="5.2" transform="rotate(-22 {x} {y})"/>'
        f'<line class="stem" x1="{x + 6.6}" x2="{x + 6.6}" y1="{y - 2}" y2="{y - 34}"/></g>'
        for i, (x, y) in enumerate(notes)
    )
    return f'<svg class="bp-staff" viewBox="0 0 620 90" preserveAspectRatio="none" aria-hidden="true"><g class="ln">{lines}</g>{heads}</svg>'


def nav(back=True, next_label="Continue", next_disabled=False, on_next=state.go_next):
    with st.container(key="nav"):
        left, _, right = st.columns([1.2, 1.6, 1.8], vertical_alignment="center")
        if back:
            left.button("← Back", key="nav_back", type="tertiary", on_click=state.go_back)
        if next_label:
            right.button(
                f"{next_label}  →", key="nav_next", type="primary", width="stretch",
                disabled=next_disabled, on_click=on_next,
            )
