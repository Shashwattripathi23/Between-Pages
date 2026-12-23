"""Evaluation of Between the Pages (not the user study).

Put this file in the project root (demo-version branch), then:

    pip install librosa pyloudnorm soundfile transformers torch
    python evaluate.py sheet      # makes the blind labelling sheets for two raters
    python evaluate.py score      # after both raters filled in their sheet
    python evaluate.py audio      # CLAP mood match, tempo and loudness of the clips

Results are written to evaluation/.
"""
import argparse
import csv
import json
import random
from pathlib import Path

import numpy as np

from backend.music_params import MOODS, build_params

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "evaluation"



CLIPS = {
    "ai": (ROOT / "static/audio/ai", "mp3"),
    "fallback": (ROOT / "static/audio/fallback", "wav"),
}

PER_MOOD, MIN_WORDS, SEED = 5, 30, 42
RATERS = ("rater1", "rater2")
CLAP_MODEL = "laion/clap-htsat-unfused"
DESCRIPTIONS = {
    "calm": "calm, peaceful instrumental music",
    "mysterious": "mysterious instrumental music",
    "tense": "tense, suspenseful instrumental music",
    "melancholic": "sad, melancholic instrumental music",
    "joyful": "joyful, cheerful instrumental music",
    "eerie": "eerie, creepy ambient music",
}


def write_csv(path, rows):
    OUT.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("saved", path.relative_to(ROOT))


#Test 1: does the text analyzer pick the right mood?

def make_sheet():
    if (OUT / "key.csv").exists():
        raise SystemExit("Sheets already exist. Delete evaluation/ first if you really want new ones.")
    pool = {m: [] for m in MOODS}
    for path in sorted((ROOT / "assets/parsed").glob("*/*.json")):
        for s in json.loads(path.read_text(encoding="utf-8"))["segments"]:
            if s["kind"] == "text" and s["wordCount"] >= MIN_WORDS:
                pool[s["mood"]].append((f"{path.stem}:{s['segmentId']}", s["text"]))

    rng = random.Random(SEED)
    picked = [(pid, text, mood) for mood in MOODS
              for pid, text in rng.sample(pool[mood], min(PER_MOOD, len(pool[mood])))]
    rng.shuffle(picked)

    # key.csv holds the system's answers: raters must not open it
    write_csv(OUT / "key.csv", [{"id": i, "system": m} for i, _, m in picked])
    for rater in RATERS:
        write_csv(OUT / f"{rater}.csv",
                  [{"id": i, "passage": t, "mood": ""} for i, t, _ in picked])
    print("Each rater fills the 'mood' column with one of:", ", ".join(MOODS))


def read_column(name, column):
    with open(OUT / name, encoding="utf-8-sig") as f:
        sample = f.readline()
        f.seek(0)
        delimiter = ";" if sample.count(";") > sample.count(",") else ","   # Dutch Excel uses ;
        return {r["id"]: r[column].strip().lower() for r in csv.DictReader(f, delimiter=delimiter)}


def score_sheet():
    system = read_column("key.csv", "system")
    raters = {r: read_column(f"{r}.csv", "mood") for r in RATERS}
    for name, labels in raters.items():
        bad = [i for i in system if labels.get(i) not in MOODS]
        if bad:
            raise SystemExit(f"{name}: {len(bad)} empty or misspelled labels, e.g. id {bad[0]}")

    def agreement(a, b):
        n = len(system)
        observed = sum(a[i] == b[i] for i in system) / n
        chance = sum((sum(a[i] == m for i in system) / n) * (sum(b[i] == m for i in system) / n)
                     for m in MOODS)
        kappa = (observed - chance) / (1 - chance) if chance < 1 else float("nan")
        return round(100 * observed, 1), round(kappa, 2)

    pairs = [("rater1", "rater2", raters["rater1"], raters["rater2"])]
    pairs += [("system", r, system, raters[r]) for r in RATERS]
    rows = [{"a": x, "b": y, "agreement_%": agreement(a, b)[0], "cohens_kappa": agreement(a, b)[1]}
            for x, y, a, b in pairs]
    for row in rows:
        print(row)
    write_csv(OUT / "text_mood.csv", rows)


#Tests 2-4: CLAP mood match, tempo, loudness

def clap_scores(classifier, audio, sr, window=10, samples=5):
    """Average CLAP score per mood over evenly spread 10-second windows."""
    size = window * sr
    starts = np.unique(np.linspace(0, max(len(audio) - size, 0), samples).astype(int))
    totals = dict.fromkeys(MOODS, 0.0)
    for start in starts:
        for r in classifier(audio[start:start + size], candidate_labels=list(DESCRIPTIONS.values()),
                            hypothesis_template="{}"):
            mood = next(m for m, d in DESCRIPTIONS.items() if d == r["label"])
            totals[mood] += r["score"] / len(starts)
    return totals


def evaluate_audio(use_clap=True):
    import librosa
    import pyloudnorm

    classifier = None
    if use_clap:
        from transformers import pipeline
        classifier = pipeline("zero-shot-audio-classification", model=CLAP_MODEL)

    rows = []
    for source, (folder, ext) in CLIPS.items():
        for mood in MOODS:
            path = folder / f"{mood}.{ext}"
            if not path.exists():
                print("missing", path)
                continue
            audio, sr = librosa.load(path, sr=48000, mono=True)     # CLAP expects 48 kHz
            # The saved AI clips were generated with slow pacing and intensity 0.5
            target = build_params({"mood": mood, "pacing": "slow", "intensity": 0.5})["bpm"]
            bpm = float(np.atleast_1d(librosa.beat.beat_track(y=audio, sr=sr)[0])[0])
            # accept half or double tempo, a common estimation error
            closest = min((bpm / 2, bpm, bpm * 2), key=lambda x: abs(x - target))
            row = {"source": source, "mood": mood, "seconds": round(len(audio) / sr),
                   "target_bpm": target if source == "ai" else "",
                   "estimated_bpm": round(bpm, 1),
                   "bpm_error": round(abs(closest - target), 1) if source == "ai" else "",
                   "lufs": round(float(pyloudnorm.Meter(sr).integrated_loudness(audio)), 1)}
            if classifier:
                scores = clap_scores(classifier, audio, sr)
                ranking = sorted(scores, key=scores.get, reverse=True)
                row.update({"clap_top_mood": ranking[0], "own_mood_rank": ranking.index(mood) + 1,
                            "own_mood_score": round(scores[mood], 3)})
            print(row)
            rows.append(row)
    if not rows:
        raise SystemExit("No clips found. Are you in the project root on demo-version?")
    write_csv(OUT / "audio.csv", rows)

    for source in CLIPS:
        sub = [r for r in rows if r["source"] == source]
        if not sub:
            continue
        lufs = [r["lufs"] for r in sub]
        line = f"{source}: loudness spread {max(lufs) - min(lufs):.1f} LU"
        if classifier:
            line += f", CLAP top-1 {sum(r['own_mood_rank'] == 1 for r in sub)}/{len(sub)}"
        print(line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["sheet", "score", "audio"])
    parser.add_argument("--no-clap", action="store_true", help="only tempo and loudness")
    args = parser.parse_args()
    if args.step == "sheet":
        make_sheet()
    elif args.step == "score":
        score_sheet()
    else:
        evaluate_audio(use_clap=not args.no_clap)
