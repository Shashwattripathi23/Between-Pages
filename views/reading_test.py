import time

import streamlit as st

import state
from backend import reading_test as rt


def render():
    st.header("1 · Reading Test")
    st.caption("We measure your reading speed so the music changes at the right moment.")

    if st.button("Start test"):
        st.session_state.test_start = time.time()

    if "test_start" in st.session_state:
        st.info(rt.PASSAGE)
        answers = [
            st.radio(q["q"], q["options"], key=f"rt_q{i}", horizontal=True)
            for i, q in enumerate(rt.QUESTIONS)
        ]
        if st.button("I'm done reading"):
            st.session_state.reading_test = rt.compute_result(
                st.session_state.test_start, time.time(), answers
            )

    result = st.session_state.reading_test
    if result:
        st.success(f"Your reading speed: **{result['wpm']} WPM**")

    st.divider()
    state.nav_buttons(next_disabled=result is None)
