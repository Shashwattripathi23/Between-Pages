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

def initialize_model():
    from transformers import AutoTokenizer, AutoModelForCausalLM
    MODEL_NAME = "HuggingFaceTB/SmolLM2-135M"
    MOODS = ["mysterious", "tense", "melancholic", "calm", "forboding", "inspiring", "romantic", "optimisitic"]
    PACING = ["slow", "medium", "fast"]
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    if not tokenizer.pad_token:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        torch_dtype="auto",
        device_map="cpu"
    ).eval()
    return model, tokenizer, MOODS, PACING

def _surprisal(texts: list[str], tokenizer, model, batch_size: int = 16):
    import torch
    max_len = 512
    ordered_indices = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    results = [None] * len(texts)
    for start in range(0, len(texts), batch_size):
        indices = ordered_indices[start:start+batch_size]
        encoded = tokenizer([texts[i] for i in indices], return_tensors="pt",
                            padding=True, truncation=True, max_length=max_len)
        with torch.inference_mode():
            logits = model(**encoded).logits[:, :-1]
        targets = encoded.input_ids[:, 1:]
        mask = encoded.attention_mask[:, 1:].bool()
        log_probability = torch.log_softmax(logits.float(), -1)
        surprisal = -log_probability.gather(-1, targets.unsqueeze(-1)).squeeze(-1)
        for row, i in enumerate(indices):
            results[i] = surprisal[row][mask[row]]
    return results

class TokenizedDataset:
    def __init__(self, tokenized_texts):
        self.tokenized_texts = tokenized_texts

    def __len__(self):
        return len(self.tokenized_texts["input_ids"])

    def __getitem__(self, idx):
        return {k: v[idx] for k,v in self.tokenized_texts.items()}

def _moods_and_intensity(texts: list[str]):
    from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer
    import torch, pandas as pd, numpy as np
    MODEL_NAME = "j-hartmann/emotion-english-distilroberta-base"
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    if not tokenizer.pad_token:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        torch_dtype="auto",
        device_map="cpu"
    )
    tokenized_texts = tokenizer(texts, truncation=True, padding=True)
    dataset = TokenizedDataset(tokenized_texts)
    trainer = Trainer(model=model)
    predictions = trainer.predict(dataset)
    raw_scores = (np.exp(predictions[0])/np.exp(predictions[0]).sum(-1, keepdims=True))
    results = []
    for score in raw_scores:
        # highest intensity
        intensity = max(value for i, value in enumerate(score) if i != 4)
        results.append({"mood": {
            "anger": score[0],
            "disgust": score[1],
            "fear": score[2],
            "joy": score[3],
            "neutral": score[4],
            "sadness": score[5],
            "surprise": score[6]
        },
        "intensity": intensity})
    return results

def _pacing_and_setting(texts: list[str]):
    import spacy, re, pandas as pd, numpy as np
    nlp = spacy.load("en_core_web_sm")
    pacings = []
    setting_labels = {"GPE", "LOC", "FAC"}
    settings = []
    for text in texts:
        doc = nlp(text)
        sents = list(doc.sents)
        words = [t for t in doc if t.is_alpha]
        verbs = sum(t.pos_ == "VERB" for t in words)
        adjs = sum(t.pos_ in ("ADJ", "ADV") for t in words)
        dialogue = sum(len(m) for m in re.findall(r'["].*?["]', text)) / max(len(text), 1)
        pacings.append({
            "avg_sentence_length": len(words) / max(len(sents), 1),
            "dialogue_ratio": dialogue,
            "verb_ratio": verbs / max(len(words), 1),
            "descriptive_ratio": adjs / max(len(words), 1)
        })
        if doc.ents:
            settings.append([ent.text for ent in doc.ents if ent.label_ in setting_labels])
        else:
            settings.append(settings[-1] if len(settings) > 0 else "Unknown setting")
    
    df = pd.DataFrame(pacings)
    z = (df - df.mean()) / df.std(ddof=0).replace(0, 1)

    # long sentences is slower pacing
    # dialogue is faster pacing
    # action verbs  is faster pacing
    # adjectives/adverbs is slower pacing
    score = (-0.35 * z["avg_sentence_length"] + 0.25 * z["dialogue_ratio"] + 0.25 * z["verb_ratio"] - 0.15 * z["descriptive_ratio"])
    low, high = score.quantile(1/3), score.quantile(2/3)
    labels = np.where(score < low, "slow", np.where(score > high, "fast", "medium"))
    return labels.tolist(), settings

def _passages(segments, wpm):
    groups, current = [], []
    for p in segments:
        length = _seconds(sum(q["wordCount"] for q in current), wpm)
        if current and (length >= MIN_BLOCK_SECONDS or length >= MAX_BLOCK_SECONDS):
            groups.append(current)
            current = []
        current.append(p)
    if current:
        # a short tail joins the previous block instead of becoming a tiny block of its own
        tail_short = _seconds(sum(q["wordCount"] for q in current), wpm) < MIN_BLOCK_SECONDS / 2
        if groups and tail_short:
            groups[-1] += current
        else:
            groups.append(current)
    return groups

def analyze(document: dict, selected_section: int, wpm: int, preprocessed: bool = False) -> dict:
    """document: Book Selection output. selected_section: 0 = whole book, n = chapter n.
    Returns {"docId", "wpm", "blocks": [...]} (intent.md data flow #3)."""
    chapters = range(0, document["chapters"]) if selected_section == 0 else [selected_section-1]
    blocks = []   
    for chapter in chapters:
        if not preprocessed:
            segments = [segment for segment in document["segments"][chapter]]
            passages = _passages(segments, wpm)[0]
            texts = [" ".join(segment["text"]) for segment in [p for p in passages]]
            moods_intensities = _moods_and_intensity(texts)
            pacings, settings = _pacing_and_setting(texts)
            
            for i, p in enumerate(passages):
                blocks.append({
                    "chapter": chapter+1,
                    "segmentIds": [p["segmentId"]],
                    "mood": max(moods_intensities[i]["mood"], key=moods_intensities[i]["mood"].get),
                    "intensity": round(moods_intensities[i]["intensity"], 2),
                    "pacing": pacings[i],
                    "setting": settings[i],
                    "words": p["wordCount"],
                    "text": p,
                    "estDuration": round(_seconds(p["wordCount"], wpm)),
                })
        else:
            blocks += _chapter_blocks(_load_chapter(document["docId"], chapter+1), wpm) if preprocessed else []
    t = 0
    for i, block in enumerate(blocks, start=1):
        block["blockId"] = f"b{i}"          # unique across the whole book
        block["estStart"] = t
        t += block["estDuration"]
    return {"docId": document["docId"], "wpm": wpm, "blocks": blocks}
