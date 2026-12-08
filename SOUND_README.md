# Sound design

The sound is already wired into the app: the loading page builds the music manifest and the
reader plays it through a hidden player driven by the Pause / Skip / Volume controls.

| File | What it does |
|---|---|
| `backend/music_params.py` | Mood → BPM, key, instruments, prompt. **Edit the tables here to change the sound.** |
| `backend/music_generator.py` | Builds the manifest (one track per music block, crossfade lengths, gain). Has a `backend=` hook for a real music model. |
| `backend/fallback_audio.py` | Creates the six fallback loops in `static/audio/fallback/` if any are missing. |
| `views/audio_player.py` | The browser-side player (looping, crossfades, volume). |
| `sound_demo.py` | A standalone test page for the sound. |

## Test the sound on its own
    streamlit run sound_demo.py

1. Click **Test beep**: you must hear a short beep. If not, check the browser tab / system output.
2. Click **Start music** and wait about 3 s for the fade-in.
3. Switch blocks to hear the crossfades.

## Replace the placeholder loops
Put your own recordings in `static/audio/fallback/` with the same file names
(`calm.wav`, `eerie.wav`, `joyful.wav`, `melancholic.wav`, `mysterious.wav`, `tense.wav`).
They should loop seamlessly. Existing files are never overwritten; to rebuild the synthesized
ones, delete them and run `python -m backend.fallback_audio`.
