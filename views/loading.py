import streamlit as st
import os
import ui
from backend import text_analyzer, music_generator
from backend.musicapi_backend import musicapi_backend

STAGES = ["Reading the passages", "Charting mood and pace", "Scoring each movement"]
TUNING_NOTES = [(40, 45), (120, 30), (200, 52), (280, 37), (360, 22), (440, 45), (520, 60), (590, 30)]


def _tuning(active: int) -> str:
    log = "".join(
        f'<li class="{"done" if i < active else "now" if i == active else ""}">{s}</li>'
        for i, s in enumerate(STAGES)
    )
    return ui.collapse(f'<div class="bp-tuning">{ui.staff(TUNING_NOTES)}<ul class="bp-log">{log}</ul></div>')


def _programme(analysis, manifest):
    rows, chapter = "", None
    multi = len({b["chapter"] for b in analysis["blocks"]}) > 1
    for i, (block, track) in enumerate(zip(analysis["blocks"], manifest["tracks"]), start=1):
        start, end = block["estStart"], block["estStart"] + block["estDuration"]
        if multi and block["chapter"] != chapter:
            chapter = block["chapter"]
            rows += f'<div class="bp-mv-chapter">Chapter {ui.roman(chapter)}</div>'
        rows += f"""
            <div class="bp-mv"><span class="n">{ui.roman(i)}</span>
              <div class="body">
                <div class="mood">{block['mood']} <span>&middot; {block['pacing']} pace</span></div>
                <div class="prompt">{track['params']['bpm']} BPM &middot; {track['params']['key']}
                  &middot; {', '.join(track['params']['instruments'])}</div>
              </div>
              <span class="time">{ui.clock(start)} &ndash; {ui.clock(end)}</span>
            </div>"""
    total = analysis["blocks"][-1]["estStart"] + analysis["blocks"][-1]["estDuration"]
    ui.html(f"""
        <div class="bp-programme">
          <div class="head"><span>The programme</span>
          <span>{len(analysis['blocks'])} movements &middot; {ui.clock(total)}</span></div>
          {rows}
        </div>""")


def render():
    doc = st.session_state.document
    ui.heading(
        "Chapter III", "Tuning the <em>score</em>",
        f"<em>{doc['title']}</em> is being read for mood and pace, then set to music, "
        "one movement per stretch of the story.",
    )

    if st.session_state.manifest is None:
        slot = st.empty()
        slot.markdown(_tuning(0), unsafe_allow_html=True)
        st.session_state.analysis = text_analyzer.analyze(doc, st.session_state.selected_section, st.session_state.reading_test["wpm"])
        slot.markdown(_tuning(2), unsafe_allow_html=True)
        live = os.environ.get("LIVE_MUSIC") == "1"
        st.session_state.manifest = music_generator.generate(
        st.session_state.analysis, backend=musicapi_backend if live else None, live_index=0)
        slot.empty()

    _programme(st.session_state.analysis, st.session_state.manifest)
    ui.nav(next_label="Begin reading")
