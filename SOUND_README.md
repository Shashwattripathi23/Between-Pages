# Sound design files

## Install (one time)
Put `install_sound.py` in the project root (next to `app.py`), then in the VS Code terminal:

    source venv/bin/activate
    pip install numpy
    python3 install_sound.py

This creates: `sound/`, `static/audio/fallback/` (6 loops), `.streamlit/config.toml`, `sound_demo.py`.

## Run the sound test page
    streamlit run sound_demo.py
(Stop any older Streamlit first with Ctrl+C, and hard-refresh the browser with Cmd+Shift+R.)

1. Click **Test beep**: you must hear a short beep. If not, it is your browser tab / Mac output, not the code.
2. Click **Start music**, wait ~3 s for the fade-in. The status shows "playing 5s - vol 43%".
3. Switch the block buttons to hear the crossfades.

## Connect to the real app
views/loading.py (after the Text Analyzer fills st.session_state.analysis):
    from sound import generate_manifest
    st.session_state.manifest = generate_manifest(st.session_state.analysis)

views/reader.py:
    from sound import render_player
    render_player(st.session_state.manifest, current_block=None)   # or the reader's current blockId

## Tune the sound
Edit the tables at the top of `sound/music_params.py`. Replace the placeholder loops in
`static/audio/fallback/` with your own recordings (same filenames, seamless loops).
