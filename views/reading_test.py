import time

import streamlit as st

import ui
from backend import reading_test as rt


def _start():
    st.session_state.test_start = time.time()


def _finish():
    answers = [st.session_state.get(f"rt_q{i}") for i in range(len(rt.QUESTIONS))]
    st.session_state.reading_test = rt.compute_result(
        st.session_state.test_start, time.time(), answers
    )


def _retake():
    st.session_state.reading_test = None
    for i in range(len(rt.QUESTIONS)):
        st.session_state.pop(f"rt_q{i}", None)
    _start()


def render():
    ui.heading(
        "Chapter I", "Find your <em>pace</em>",
        "Read the passage below as you normally would. We time it, ask two short "
        "questions, and use the result to decide when the music should change.",
    )
    result = st.session_state.reading_test

    if "test_start" not in st.session_state:
        with st.container(key="cta"):
            st.button("Begin the passage", key="rt_begin", type="primary", on_click=_start)
        ui.nav(next_disabled=True)
        return

    words = len(rt.PASSAGE.split())
    ui.html(f"""
        <article class="bp-paper bp-passage">
          <div class="folio"><span>Calibration passage</span><span>{words} words</span></div>
          <p class="first">{rt.PASSAGE}</p>
        </article>""")

    ui.html('<div class="bp-eyebrow sm">Two questions</div>')
    answers = [
        st.radio(q["q"], q["options"], key=f"rt_q{i}", index=None, horizontal=True)
        for i, q in enumerate(rt.QUESTIONS)
    ]

    if result is None:
        with st.container(key="cta"):
            st.button("I've finished reading", key="rt_done", type="secondary",
                      disabled=None in answers, on_click=_finish)
    else:
        ui.html(f"""
            <div class="bp-result">
              <div class="num">{result['wpm']}</div>
              <div><div class="unit">words per minute</div>
              <div class="meta">Comprehension {round(result['comprehensionScore'] * 100)}%</div></div>
            </div>""")
        st.button("Take it again", key="rt_retake", type="tertiary", on_click=_retake)

    ui.nav(next_disabled=result is None)
