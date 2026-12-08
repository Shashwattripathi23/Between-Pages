"""Offline pass of Module 3 (Text Analyzer): parse every chapter of every library book,
score each passage's emotion, and save the results to assets/parsed/.

Run from the project root:
    python -m backend.analyze_library             # analyse whatever is not saved yet
    python -m backend.analyze_library --force     # redo everything
    python -m backend.analyze_library --book 345  # one book only
    python -m backend.analyze_library --remap     # re-derive moods from the saved emotion
                                                  # scores (no model; use after editing the
                                                  # mapping below and bumping ANALYZER_VERSION)

Output: one JSON per chapter file, mirroring assets/books/:
    assets/books/345/345-3.txt  ->  assets/parsed/345/345-3.json
plus assets/parsed/index.json (a summary of every book and chapter).

Passages are split exactly like backend/book_selection.py (blank-line separated) and keep
the same segmentIds (s1, s2, ...), so the app can look a passage up by chapter + segmentId.
Only mood/intensity/pacing/setting are stored here; timings depend on the reader's WPM and
are computed in the app.
"""
import argparse
import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .book_selection import LIBRARY
from .get_book_text import chapter_files, preprocess_text
from .music_params import SETTING_TEXTURES

# Bump when the output changes. Mapping-only changes: bump, then run --remap (seconds).
# Model or parsing changes: bump, then run --force (about 15 minutes on CPU).
ANALYZER_VERSION = 2
EMOTION_MODEL = "j-hartmann/emotion-english-distilroberta-base"
OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "parsed"

# Emotion classifier label -> music mood (backend/music_params.py MOOD_MAP).
# "fear" is split by pacing: fast fear is tense, slower fear is eerie.
EMOTION_TO_MOOD = {
    "joy": "joyful", "sadness": "melancholic", "anger": "tense",
    "disgust": "tense", "surprise": "mysterious", "neutral": "calm",
}
# An emotion only counts if its score clears its threshold; otherwise the passage is "calm".
# The classifier over-reads sharp dialogue and disapproving narration as anger/disgust, which
# made ~30% of the library "tense" (v1). Anger and disgust therefore need more confidence.
# Tuned on the saved scores: tense is now ~14% of all words, calm ~36%, Dracula stays eerie.
EMOTION_THRESHOLDS = {
    "anger": 0.5, "disgust": 0.65, "fear": 0.4,
    "sadness": 0.3, "joy": 0.3, "surprise": 0.4,
}

SETTING_WORDS = sorted(set(SETTING_TEXTURES) | {"moor", "church", "house", "room", "road", "garden"})
SETTING_RE = {w: re.compile(rf"\b{w}(?:s|es|y)?\b", re.I) for w in SETTING_WORDS}


# ── Parsing ──────────────────────────────────────────────────────────────────

def parse_chapter(path: Path) -> list[dict]:
    """Same split as book_selection.parse_passages, with real word counts."""
    text = preprocess_text(path.read_text(encoding="utf-8"))
    segments = []
    for i, block in enumerate(text.split("\n\n")):
        passage = " ".join(line.strip() for line in block.split("\n")).strip()
        words = len(passage.split())
        if words == 0:
            kind = "empty"
        elif words <= 8 and (passage.isupper() or passage.lower().startswith("chapter")):
            kind = "heading"
        else:
            kind = "text"
        segments.append({"segmentId": f"s{i + 1}", "index": i, "kind": kind,
                         "wordCount": words, "text": passage})
    return segments


# ── Heuristics ───────────────────────────────────────────────────────────────

def pacing_of(text: str) -> tuple[str, dict]:
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()] or [text]
    avg_len = len(text.split()) / len(sentences)
    punch = (text.count("!") + text.count("?")) / len(sentences)
    dialogue = len(re.findall(r"[\"“”]", text)) / len(sentences)
    score = (avg_len < 12) + (punch > 0.3) + (dialogue > 1.0) - (avg_len > 25)
    pacing = "fast" if score >= 2 else "slow" if score <= -1 or avg_len > 30 else "medium"
    return pacing, {"avgSentenceLength": round(avg_len, 1), "exclaimQuestionRate": round(punch, 2),
                    "dialogueRate": round(dialogue, 2)}


def settings_of(text: str) -> list[str]:
    counts = {w: len(rx.findall(text)) for w, rx in SETTING_RE.items()}
    return [w for w, n in sorted(counts.items(), key=lambda kv: -kv[1]) if n][:3]


def intensity_of(emotions: dict) -> float:
    """How clearly one emotion dominates: top score minus the runner-up (0 = mixed/flat, 1 = pure).
    The classifier almost never says 'neutral' for fiction, so 1 - neutral would always be ~1."""
    top, second = sorted(emotions.values(), reverse=True)[:2]
    return round(top - second, 2)


def mood_of(emotions: dict, pacing: str) -> str:
    strong = [(v, k) for k, v in emotions.items() if k in EMOTION_THRESHOLDS and v >= EMOTION_THRESHOLDS[k]]
    if not strong:
        return "calm"
    _, label = max(strong)
    if label == "fear":
        return "tense" if pacing == "fast" else "eerie"
    return EMOTION_TO_MOOD[label]


# ── Main pass ────────────────────────────────────────────────────────────────

def load_classifier():
    from transformers import pipeline   # imported here so the module loads without torch
    return pipeline("text-classification", model=EMOTION_MODEL, top_k=None, device=-1)


def analyse_chapter(classifier, book: dict, path: Path, chapter: int) -> dict:
    segments = parse_chapter(path)
    todo = [s for s in segments if s["kind"] == "text"]
    results = classifier([s["text"] for s in todo], batch_size=16, truncation=True, max_length=512)
    for seg, scores in zip(todo, results):
        emotions = {r["label"]: round(r["score"], 4) for r in scores}
        pacing, stats = pacing_of(seg["text"])
        seg.update({
            "mood": mood_of(emotions, pacing),
            "intensity": intensity_of(emotions),
            "pacing": pacing,
            "setting": settings_of(seg["text"]),
            "emotions": emotions,
            "stats": stats,
        })
    moods = Counter(s["mood"] for s in todo)
    return {
        "bookId": book["id"], "title": book["title"], "chapter": chapter, "source": path.name,
        "analyzer": {"version": ANALYZER_VERSION, "model": EMOTION_MODEL,
                     "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        "totalWords": sum(s["wordCount"] for s in segments),
        "moodCounts": dict(moods.most_common()),
        "segments": segments,
    }


def remap_chapter(data: dict) -> dict:
    """Re-derive mood from the saved emotion scores + pacing, without the model."""
    for seg in data["segments"]:
        if seg["kind"] == "text":
            seg["mood"] = mood_of(seg["emotions"], seg["pacing"])
            seg["intensity"] = intensity_of(seg["emotions"])
    data["moodCounts"] = dict(Counter(s["mood"] for s in data["segments"] if s["kind"] == "text").most_common())
    data["analyzer"]["version"] = ANALYZER_VERSION
    return data


def is_current(path: Path) -> bool:
    try:
        return json.loads(path.read_text(encoding="utf-8"))["analyzer"]["version"] == ANALYZER_VERSION
    except (OSError, ValueError, KeyError):
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--force", action="store_true", help="re-analyse chapters that are already saved")
    ap.add_argument("--book", type=int, help="only this Gutenberg id")
    ap.add_argument("--remap", action="store_true",
                    help="recompute moods from saved emotion scores (no model)")
    args = ap.parse_args()

    books = [b for b in LIBRARY if args.book in (None, b["id"])]
    classifier = None
    index = []
    for book in books:
        out_dir = OUT_DIR / str(book["id"])
        out_dir.mkdir(parents=True, exist_ok=True)
        chapters = []
        for n, path in enumerate(chapter_files(book["id"]), start=1):
            out = out_dir / f"{path.stem}.json"
            if args.remap and out.exists():
                data = remap_chapter(json.loads(out.read_text(encoding="utf-8")))
                out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            elif args.force or not is_current(out):
                classifier = classifier or load_classifier()
                t0 = time.time()
                data = analyse_chapter(classifier, book, path, n)
                out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"{book['title'][:34]:<34} ch {n:>2}: {len(data['segments']):>4} passages, "
                      f"{time.time() - t0:5.1f}s  {data['moodCounts']}")
            else:
                data = json.loads(out.read_text(encoding="utf-8"))
            chapters.append({"chapter": n, "file": f"{book['id']}/{out.name}",
                             "totalWords": data["totalWords"], "moodCounts": data["moodCounts"]})
        index.append({"bookId": book["id"], "title": book["title"], "chapters": chapters})

    if args.book is None:   # a single-book run must not drop the other books from the index
        (OUT_DIR / "index.json").write_text(
            json.dumps({"analyzerVersion": ANALYZER_VERSION, "books": index}, ensure_ascii=False, indent=1),
            encoding="utf-8")
    print(f"Saved to {OUT_DIR}")


if __name__ == "__main__":
    main()
