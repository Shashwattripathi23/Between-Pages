"""Reading test: Start -> read -> Stop -> answer -> result.

Only the time between Start and Stop is measured; the questions come after the clock
has stopped (and the passage is hidden then, so the answers test what was read).
"""
import time

import streamlit as st

import ui
from backend import reading_test as rt


def _start():
    st.session_state.test_start = time.time()
    st.session_state.test_end = None


def _stop():
    st.session_state.test_end = time.time()


def _submit():
    answers = [st.session_state.get(f"rt_q{i}") for i in range(len(rt.QUESTIONS))]
    st.session_state.reading_test = rt.compute_result(
        st.session_state.test_start, st.session_state.test_end, answers
    )


def _retake():
    st.session_state.reading_test = None
    for i in range(len(rt.QUESTIONS)):
        st.session_state.pop(f"rt_q{i}", None)
    _start()


def render():
    ui.heading(
        "Chapter I", "Find your <em>pace</em>",
        "Press start, read the passage as you normally would, and press stop when you reach "
        "the end. Two short questions follow; the clock is stopped while you answer them.",
    )
    result = st.session_state.reading_test
    started = st.session_state.get("test_start") is not None
    stopped = st.session_state.get("test_end") is not None
    words = len(rt.PASSAGE.split())

    # 1. not started
    if not started:
        with st.container(key="cta"):
            st.button("Start reading", key="rt_begin", type="primary", on_click=_start)
        ui.nav(next_disabled=True)
        return

    # 2. reading: the clock is running
    if not stopped:
        ui.html(f"""
            <article class="bp-paper bp-passage">
              <div class="folio"><span>Calibration passage</span><span>{words} words</span></div>
              <p class="first">{rt.PASSAGE}</p>
            </article>""")
        with st.container(key="cta"):
            st.button("Stop, I've finished", key="rt_stop", type="primary", on_click=_stop)
        ui.nav(next_disabled=True)
        return

    # 3. clock stopped: passage hidden, questions shown
    elapsed = st.session_state.test_end - st.session_state.test_start
    ui.html(f"""
        <div class="bp-timing"><span>Passage read</span>
        <span>{words} words &middot; {ui.clock(round(elapsed))}</span></div>""")
    ui.html('<div class="bp-eyebrow sm">Two questions</div>')
    answers = [
        st.radio(q["q"], q["options"], key=f"rt_q{i}", index=None, horizontal=True,
                 disabled=result is not None)
        for i, q in enumerate(rt.QUESTIONS)
    ]

    if result is None:
        with st.container(key="cta"):
            st.button("See my pace", key="rt_done", type="secondary",
                      disabled=None in answers, on_click=_submit)
    else:
        # 4. result
        ui.html(f"""
            <div class="bp-result">
              <div class="num">{result['wpm']}</div>
              <div><div class="unit">words per minute</div>
              <div class="meta">Comprehension {round(result['comprehensionScore'] * 100)}%</div></div>
            </div>""")
        st.button("Take it again", key="rt_retake", type="tertiary", on_click=_retake)

    ui.nav(next_disabled=result is None)
