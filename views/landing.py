import streamlit as st

import state


def render():
    st.title("📖 Between the Pages")
    st.subheader("Read with a soundtrack that follows the story.")
    st.write(
        "Pick a book or article and we'll generate background music that "
        "changes with the mood of what you're reading."
    )
    st.divider()
    state.nav_buttons(back=False, next_label="Get started →")
