"""Creates the fallback ambient loops (one per mood) into static/audio/fallback/.

They are created automatically the first time the music generator runs (see ensure()).
To rebuild them by hand, run from the project root:   python -m backend.fallback_audio

These are simple synthesized pads so the app has music even with no AI model. They loop
seamlessly (every frequency completes a whole number of cycles in the loop length).
Replace any file with your own recording/mix - keep the same filename (e.g. calm.wav)
and make it loop seamlessly.
"""
import wave
from pathlib import Path

import numpy as np

SR, DUR = 22050, 16          # sample rate, loop length in seconds
OUT = Path(__file__).resolve().parent.parent / "static" / "audio" / "fallback"

# mood: midi notes, slow-swell cycles per loop, pulse cycles per loop (0=none), pulse depth, shimmer
RECIPES = {
    "calm":        dict(notes=[48, 55, 62, 64, 67], swell=1, pulse=0,  depth=0.0,  beat=2, bright=0.8),
    "mysterious":  dict(notes=[38, 50, 57, 65, 69], swell=2, pulse=0,  depth=0.0,  beat=3, bright=1.0),
    "tense":       dict(notes=[33, 45, 52, 53, 60], swell=2, pulse=12, depth=0.45, beat=5, bright=1.4),
    "melancholic": dict(notes=[40, 52, 59, 62, 67], swell=1, pulse=0,  depth=0.0,  beat=2, bright=0.9),
    "joyful":      dict(notes=[43, 55, 62, 66, 69, 74], swell=2, pulse=32, depth=0.25, beat=2, bright=1.6),
    "eerie":       dict(notes=[38, 44, 50, 56, 62], swell=3, pulse=0,  depth=0.0,  beat=7, bright=1.2),
}


def synth(notes, swell, pulse, depth, beat, bright):
    t = np.arange(SR * DUR) / SR
    sig = np.zeros_like(t)
    for m in notes:
        f = round(440 * 2 ** ((m - 69) / 12) * DUR) / DUR       # whole cycles per loop
        for h in (1, 2, 3, 4):                                    # harmonics
            amp = 1 / h ** (1.8 / bright)
            sig += amp * np.sin(2 * np.pi * h * f * t)
            sig += 0.6 * amp * np.sin(2 * np.pi * (h * f + beat / DUR) * t + 1.3)  # slow beating
    env = 1 + 0.25 * np.sin(2 * np.pi * swell * t / DUR)
    if pulse:
        env *= 1 - depth * 0.5 * (1 + np.sin(2 * np.pi * pulse * t / DUR))
    sig *= env
    sig *= 0.14 / np.sqrt(np.mean(sig ** 2))                      # same loudness for every mood
    return np.clip(sig, -0.95, 0.95)


def ensure():
    """Create any missing fallback loop. Existing files (e.g. your own recordings) are never touched."""
    missing = [m for m in RECIPES if not (OUT / f"{m}.wav").exists()]
    if missing:
        main(only=missing)


def main(only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    for mood, r in RECIPES.items():
        if only is not None and mood not in only:
            continue
        data = (synth(**r) * 32767).astype("<i2")
        with wave.open(str(OUT / f"{mood}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes(data.tobytes())
        print("wrote", OUT / f"{mood}.wav")


if __name__ == "__main__":
    main()
