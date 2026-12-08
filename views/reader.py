"""Module 5 - Sandbox: the reading view."""
from html import escape

import streamlit as st

import state
import ui
from views import audio_player


def _toggle_pause():
    st.session_state.paused = not st.session_state.paused


def _skip(n_blocks):
    st.session_state.now_playing = (st.session_state.now_playing + 1) % n_blocks


def _close():
    state.go_to("landing")


def _player(blocks):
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
        skip.button("Skip", key="pl_skip", type="tertiary", on_click=_skip, args=(len(blocks),))
        regen.button("Regenerate", key="pl_regen", type="tertiary")  # TODO: send regenerate event
        vol.slider("Volume", 0, 100, 70, key="volume", label_visibility="collapsed")


def _page(doc, blocks):
    # segmentIds restart in every chapter, so passages are looked up per chapter
    by_chapter = [{s["segmentId"]: s for s in chapter} for chapter in doc["segments"]]
    body, first, chapter = "", True, None
    for i, block in enumerate(blocks):
        if block["chapter"] != chapter:
            chapter, first = block["chapter"], True
            body += f'<div class="bp-chapter">Chapter {ui.roman(chapter)}</div>'
        elif i > 0:
            body += f'<div class="bp-mvt"><b>{ui.roman(i + 1)}</b>{block["mood"]}</div>'
        paras = ""
        for sid in block["segmentIds"]:
            paras += f'<p class="{"first" if first else ""}">{escape(" ".join(by_chapter[chapter - 1][sid]["text"]))}</p>'
            first = False
        current = "current" if i == st.session_state.now_playing else ""
        body += f'<section class="bp-movement {current}">{paras}</section>'

    ui.html(f"""
        <article class="bp-paper">
          <div class="bp-book-head">
            <div class="ttl">{escape(doc['title'])}</div>
            <div class="by">{escape(doc['author'])}</div>
            <div class="orn">&#10022; &#10022; &#10022;</div>
          </div>
          {body}
          <div class="bp-end">Fin.</div>
        </article>""")


def render():
    st.session_state.setdefault("now_playing", 0)
    st.session_state.setdefault("paused", False)
    blocks = st.session_state.analysis["blocks"]
    if st.session_state.now_playing >= len(blocks):
        st.session_state.now_playing = 0

    _player(blocks)
    _page(st.session_state.document, blocks)
    ui.nav(next_label="Close the book", on_next=_close)
    st.container(key="reader-pad")  # room for the docked player
    # Background music: driven by the Pause / Skip / Volume controls above (no visible player of its own)
    audio_player.render_player(
        st.session_state.manifest, index=st.session_state.now_playing,
        paused=st.session_state.paused, volume=st.session_state.volume / 100, headless=True)
