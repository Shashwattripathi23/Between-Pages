"""Module 5 - Sandbox: the reading view, one small page at a time."""
from html import escape

import streamlit as st

import state
import ui
from views import audio_player

SEGS_PER_PAGE = 2   # passages shown at once; lower = more focus


def _text(seg):
    t = seg["text"]
    return " ".join(t) if isinstance(t, list) else t


def _flat(doc, blocks):
    """[(block_index, segment), ...] in reading order (single chapter only)."""
    chapter = doc["segments"][st.session_state.selected_section - 1]
    segs = {s["segmentId"]: s for s in chapter}
    return [(bi, segs[sid]) for bi, b in enumerate(blocks)
            for sid in b["segmentIds"] if sid in segs]


def _toggle_pause():
    st.session_state.paused = not st.session_state.paused


def _move(delta, n):
    st.session_state.now_pos = max(0, min(n - 1, st.session_state.now_pos + delta * SEGS_PER_PAGE))


def _skip(flat):
    cur = flat[st.session_state.now_pos][0]
    st.session_state.now_pos = next((i for i, (b, _) in enumerate(flat) if b > cur), 0)


def _close():
    state.go_to("landing")


def _player(blocks, flat):
    i = st.session_state.now_playing
    block = blocks[i]
    with st.container(key="player"):
        now, play, skip, regen, vol = st.columns([3.4, 0.9, 0.8, 1.3, 1.5], vertical_alignment="center")
        ui.html(f"""
            <div class="bp-now {'paused' if st.session_state.paused else ''}">
              <div class="bp-eq"><i></i><i></i><i></i><i></i><i></i></div>
              <div><div class="lbl">Movement {ui.roman(i + 1)} of {ui.roman(len(blocks))}</div>
              <div class="what">{block['mood']}, {block['pacing']}</div></div>
            </div>""", now)
        play.button("Play" if st.session_state.paused else "Pause", key="pl_pause",
                    type="tertiary", on_click=_toggle_pause)
        skip.button("Skip", key="pl_skip", type="tertiary", on_click=_skip, args=(flat,))
        regen.button("Regenerate", key="pl_regen", type="tertiary")  # TODO: send regenerate event
        vol.slider("Volume", 0, 100, 70, key="volume", label_visibility="collapsed")


def _page(doc, flat, pos, blocks):
    page = flat[pos:pos + SEGS_PER_PAGE]
    bi = page[0][0]
    paras = "".join(f'<p class="{"first" if i == 0 else ""}">{escape(_text(seg))}</p>'
                    for i, (_, seg) in enumerate(page))
    head = ""
    if pos == 0:
        head = f"""<div class="bp-book-head"><div class="ttl">{escape(doc['title'])}</div>
                   <div class="by">{escape(doc['author'])}</div></div>"""
    ui.html(f"""
        <article class="bp-paper">
          {head}
          <div class="bp-mvt"><b>{ui.roman(bi + 1)}</b>{blocks[bi]['mood']}</div>
          <section class="bp-movement current">{paras}</section>
        </article>""")


def _pager(flat, pos):
    n = len(flat)
    left, mid, right = st.columns([1.2, 2, 1.2], vertical_alignment="center")
    left.button("← Previous", key="rd_prev", type="tertiary",
                on_click=_move, args=(-1, n), disabled=pos == 0)
    ui.html(f'<div class="bp-eyebrow sm" style="text-align:center">'
            f'Passage {pos + 1}-{min(pos + SEGS_PER_PAGE, n)} of {n}</div>', mid)
    right.button("Next →", key="rd_next", type="secondary",
                 on_click=_move, args=(1, n), disabled=pos + SEGS_PER_PAGE >= n)


def render():
    st.session_state.setdefault("paused", False)
    st.session_state.setdefault("now_pos", 0)
    st.session_state.music_on = True
    blocks = st.session_state.analysis["blocks"]

    if st.session_state.selected_section == 0:
        ui.html('<p class="bp-lede">Please go back and choose a single chapter. '
                'Whole-book reading is not supported yet.</p>')
        ui.nav(next_label="")
        return

    flat = _flat(st.session_state.document, blocks)
    pos = min(st.session_state.now_pos, len(flat) - 1)
    st.session_state.now_pos = pos
    st.session_state.now_playing = flat[pos][0]      # the music follows the text

    _player(blocks, flat)
    _page(st.session_state.document, flat, pos, blocks)
    _pager(flat, pos)
    ui.nav(next_label="Close the book", on_next=_close)
    st.container(key="reader-pad")
    audio_player.render_player(
        st.session_state.manifest, index=st.session_state.now_playing,
        paused=st.session_state.paused, volume=st.session_state.volume / 100,
        headless=True, follow_scroll=False)