"""Module 4 - Music Generator.

generate(analysis) -> manifest      (intent.md data flow #3 -> #4)
send_event(event)                   (Sandbox -> Music Generator feedback loop, data flow #5)

Every block gets a track. By default the track is a pre-made fallback loop for its mood
(static/audio/fallback/<mood>.wav), so the app has music with NO music-generation model.
To plug in a real model, pass a `backend` function to generate():

    def my_backend(prompt: str, duration: float, params: dict, out_path: Path) -> bool:
        ...generate audio and save it to out_path (.mp3/.wav)...
        return True          # False or an exception -> that block uses the fallback loop

Mood -> BPM/key/instruments is in backend/music_params.py (edit that file to tune the sound).
"""
from pathlib import Path

from .music_params import build_params, build_prompt

STATIC_DIR = Path(__file__).resolve().parent.parent / "static" / "audio"
URL_PREFIX = "/app/static/audio"        # how the browser reaches static/audio/ (needs enableStaticServing)


def _transition_ms(params: dict, nxt: dict | None) -> int:
    """Length of the fade OUT of this track into the next one: short for similar neighbours,
    longer for big mood jumps."""
    if nxt is None:
        return 4000
    jump = abs(params["energy"] - nxt["energy"]) + (0.3 if params["mood"] != nxt["mood"] else 0)
    return int(min(8000, max(2500, 2500 + 5000 * jump)))


def _gain(params: dict) -> float:
    """Playback gain 0-1. Tracks are loudness-matched; intensity only nudges the level."""
    return round(0.75 + 0.25 * params["energy"], 2)


def _ensure_fallback_audio() -> None:
    try:
        from . import fallback_audio
        fallback_audio.ensure()
    except ImportError:
        print("music_generator: numpy is missing, so the fallback loops could not be created "
              "(pip install numpy).")


def _make_track(index: int, block: dict, params: dict, doc_id, backend) -> dict:
    prompt = build_prompt(block, params)
    duration = float(block.get("estDuration", 60))
    url = f"{URL_PREFIX}/fallback/{params['mood']}.wav"

    if backend is not None:
        # index in the file name: blockIds can repeat across chapters, indexes cannot
        out = STATIC_DIR / str(doc_id) / f"block_{index}.mp3"
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            if backend(prompt, duration, params, out) and out.exists():
                url = f"{URL_PREFIX}/{doc_id}/{out.name}"
        except Exception as exc:                      # keep the fallback loop
            print(f"music_generator: backend failed for block {index}: {exc}")

    return {"blockId": block.get("blockId", f"b{index + 1}"), "index": index, "status": "ready",
            "audioUrl": url, "duration": duration, "estStart": block.get("estStart", 0),
            "params": params, "prompt": prompt, "gain": _gain(params)}


def generate(analysis: dict, backend=None) -> dict:
    """analysis = {"docId", "wpm", "blocks": [...]}  ->  {"docId", "tracks": [...]} (one track per block, same order)."""
    _ensure_fallback_audio()
    blocks = analysis["blocks"]
    params_list = [build_params(b) for b in blocks]
    tracks = []
    for i, (block, params) in enumerate(zip(blocks, params_list)):
        track = _make_track(i, block, params, analysis.get("docId", "doc"), backend)
        nxt = params_list[i + 1] if i + 1 < len(params_list) else None
        track["transitionOut"] = {"type": "crossfade", "ms": _transition_ms(params, nxt)}
        tracks.append(track)
    return {"docId": analysis.get("docId"), "tracks": tracks}


def send_event(event: dict) -> None:
    """Sandbox -> Music Generator feedback loop."""
    # TODO: handle position_update / request_next / regenerate
    pass
