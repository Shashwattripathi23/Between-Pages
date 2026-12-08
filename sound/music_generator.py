"""Music Generator (Module 4): analyzer blocks -> manifest for the Sandbox.

Input  : Text Analyzer output  (intent.md data flow #3)
Output : manifest              (intent.md data flow #4)

By default every block gets a pre-made fallback loop (static/audio/fallback/<mood>.wav),
so the app works with NO music model installed. To plug in a real generation model, pass a
`backend` function:

    def my_backend(prompt: str, duration: float, params: dict, out_path: Path) -> bool:
        ...generate audio, save it to out_path (.mp3/.wav)...
        return True      # False/exception -> that block falls back to the loop
"""
from pathlib import Path

from .music_params import MOOD_MAP, build_params, build_prompt

STATIC_DIR = Path(__file__).resolve().parent.parent / "static" / "audio"
URL_PREFIX = "/app/static/audio"        # how the browser reaches static/audio/


def _transition_ms(params: dict, nxt: dict | None) -> int:
    """Length of the fade OUT of this track into the next one.
    Short for similar neighbours, long for big mood jumps."""
    if nxt is None:
        return 4000
    jump = abs(params["energy"] - nxt["energy"]) + (0.3 if params["mood"] != nxt["mood"] else 0)
    return int(min(8000, max(2500, 2500 + 5000 * jump)))


def _gain(params: dict) -> float:
    """Playback gain 0-1 (tracks are loudness-matched; intensity only nudges the level)."""
    return round(0.75 + 0.25 * params["energy"], 2)


def _fallback_url(mood: str) -> str:
    return f"{URL_PREFIX}/fallback/{mood}.wav"


def generate_track(block: dict, params: dict, doc_id: str, backend=None) -> dict:
    prompt = build_prompt(block, params)
    duration = float(block.get("estDuration", 60))
    url, status = _fallback_url(params["mood"]), "ready"

    if backend is not None:
        out = STATIC_DIR / doc_id / f"{block['blockId']}.mp3"
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            if backend(prompt, duration, params, out) and out.exists():
                url = f"{URL_PREFIX}/{doc_id}/{out.name}"
        except Exception:
            pass  # keep the fallback loop

    return {"blockId": block["blockId"], "status": status, "audioUrl": url,
            "duration": duration, "estStart": block.get("estStart", 0),
            "params": params, "prompt": prompt, "gain": _gain(params)}


def generate_manifest(analysis: dict, backend=None) -> dict:
    """analysis = {"docId":..., "wpm":..., "blocks":[...]} -> {"docId":..., "tracks":[...]}"""
    doc_id = analysis.get("docId", "doc")
    blocks = analysis.get("blocks", [])
    params_list = [build_params(b) for b in blocks]
    tracks = []
    for i, (block, params) in enumerate(zip(blocks, params_list)):
        track = generate_track(block, params, doc_id, backend)
        nxt = params_list[i + 1] if i + 1 < len(params_list) else None
        track["transitionOut"] = {"type": "crossfade", "ms": _transition_ms(params, nxt)}
        tracks.append(track)
    return {"docId": doc_id, "tracks": tracks}
