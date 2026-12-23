from pathlib import Path
from backend.music_params import MOODS, build_prompt
from backend.musicapi_backend import musicapi_backend

OUT = Path("static/audio/ai")
OUT.mkdir(parents=True, exist_ok=True)

for mood in MOODS:
    out = OUT / f"{mood}.mp3"
    if out.exists():
        print("skip", mood)
        continue
    prompt = build_prompt({"mood": mood, "pacing": "slow", "intensity": 0.5, "setting": ""})
    print("generating", mood, "...")
    print("  ->", "ok" if musicapi_backend(prompt, 60, {}, out) else "FAILED")