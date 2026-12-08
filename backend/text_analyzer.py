"""Module 3 - Text Analyzer (runtime part).

The slow part (scoring every passage's emotion) runs offline in backend/analyze_library.py
and is saved to assets/parsed/<bookId>/<bookId>-<chapter>.json. At runtime this module only:
  1. loads those per-passage scores for the chosen chapter(s),
  2. merges neighbouring passages into music blocks (a new block only when the mood really
     changes and the current block has lasted long enough),
  3. times each block from the reader's WPM.

If a chapter has no saved analysis yet, it is analysed on the spot and saved (slow; needs
requirements-analysis.txt).
"""
import json
from collections import Counter, defaultdict

MIN_BLOCK_SECONDS = 90      # a block never changes mood before this much reading time
MAX_BLOCK_SECONDS = 300     # ...and is split after this long even if the mood stays the same
MIN_MOOD_SHARE = 0.3        # "calm" means "no strong emotion": a real mood covering at least
                            # this share of a block's words wins over a calm majority


def _load_chapter(book_id, chapter: int) -> dict:
    from .analyze_library import OUT_DIR, ANALYZER_VERSION
    path = OUT_DIR / str(book_id) / f"{book_id}-{chapter}.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["analyzer"]["version"] == ANALYZER_VERSION:
            return data
    return _analyse_now(book_id, chapter, path)


def _analyse_now(book_id, chapter: int, path) -> dict:
    """Fallback for a chapter that was never pre-analysed."""
    try:
        import transformers  # noqa: F401  (only needed here)
    except ImportError as exc:
        raise RuntimeError(
            f"Book {book_id}, chapter {chapter} has no saved analysis in assets/parsed/. Run "
            "'pip install -r requirements-analysis.txt' and 'python -m backend.analyze_library'."
        ) from exc
    from .analyze_library import analyse_chapter, load_classifier
    from .book_selection import LIBRARY
    from .get_book_text import chapter_files
    book = next(b for b in LIBRARY if b["id"] == book_id)
    data = analyse_chapter(load_classifier(), book, chapter_files(book_id)[chapter - 1], chapter)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def _seconds(words: int, wpm: int) -> float:
    return words / max(wpm, 1) * 60


def _block_mood(mood_words: dict) -> str:
    total = sum(mood_words.values())
    emotional = {m: w for m, w in mood_words.items() if m != "calm"}
    if emotional:
        mood = max(emotional, key=emotional.get)
        if emotional[mood] >= MIN_MOOD_SHARE * total:
            return mood
    return "calm"


def _summarise(passages: list[dict], chapter: int, wpm: int) -> dict:
    """One music block from its passages. Every value is weighted by word count."""
    scored = [p for p in passages if p["kind"] == "text"]
    words = sum(p["wordCount"] for p in passages)
    mood_w, pace_w, settings = defaultdict(int), defaultdict(int), Counter()
    for p in scored:
        mood_w[p["mood"]] += p["wordCount"]
        pace_w[p["pacing"]] += p["wordCount"]
        settings.update(p["setting"])
    scored_words = sum(p["wordCount"] for p in scored) or 1
    return {
        "chapter": chapter,
        "segmentIds": [p["segmentId"] for p in passages],
        "mood": _block_mood(mood_w),
        "intensity": round(sum(p["intensity"] * p["wordCount"] for p in scored) / scored_words, 2),
        "pacing": max(pace_w, key=pace_w.get) if pace_w else "medium",
        "setting": [w for w, _ in settings.most_common(3)],
        "words": words,
        "estDuration": round(_seconds(words, wpm)),
    }


def _chapter_blocks(data: dict, wpm: int) -> list[dict]:
    groups, current, weights = [], [], Counter()   # weights: words per mood in `current`
    for p in data["segments"]:
        if p["kind"] == "empty":
            continue
        length = _seconds(sum(q["wordCount"] for q in current), wpm)
        block_mood = _block_mood(weights) if weights else None
        mood_changes = p["kind"] == "text" and block_mood is not None and p["mood"] != block_mood
        if current and ((mood_changes and length >= MIN_BLOCK_SECONDS) or length >= MAX_BLOCK_SECONDS):
            groups.append(current)
            current, weights = [], Counter()
        current.append(p)
        if p["kind"] == "text":
            weights[p["mood"]] += p["wordCount"]
    if current:
        # a short tail joins the previous block instead of becoming a tiny block of its own
        tail_short = _seconds(sum(q["wordCount"] for q in current), wpm) < MIN_BLOCK_SECONDS / 2
        if groups and tail_short:
            groups[-1] += current
        else:
            groups.append(current)
    return [_summarise(g, data["chapter"], wpm) for g in groups]


def analyze(document: dict, selected_section: int, wpm: int) -> dict:
    """document: Book Selection output. selected_section: 0 = whole book, n = chapter n.
    Returns {"docId", "wpm", "blocks": [...]} (intent.md data flow #3)."""
    chapters = range(1, document["chapters"] + 1) if selected_section == 0 else [selected_section]
    blocks = []
    for chapter in chapters:
        blocks += _chapter_blocks(_load_chapter(document["docId"], chapter), wpm)
    t = 0
    for i, block in enumerate(blocks, start=1):
        block["blockId"] = f"b{i}"          # unique across the whole book
        block["estStart"] = t
        t += block["estDuration"]
    return {"docId": document["docId"], "wpm": wpm, "blocks": blocks}
