"""Module 3 - Text Analyzer (stub)."""


MOODS = ["mysterious", "tense", "melancholic", "calm"]  # dummy rotation


def analyze(document: dict, wpm: int) -> dict:
    # TODO: per-segment mood/intensity/pacing/setting, merge into music blocks
    segs = document["segments"]
    blocks, t = [], 0
    for i in range(0, len(segs), 2):
        group = segs[i:i + 2]
        ids = [s["segmentId"] for s in group]
        duration = round(sum(s["wordCount"] for s in group) / wpm * 60)
        blocks.append({
            "blockId": f"b{i // 2 + 1}", "segmentIds": ids,
            "mood": MOODS[(i // 2) % len(MOODS)], "intensity": 0.5, "pacing": "medium",
            "setting": ["placeholder"], "estStart": t, "estDuration": duration,
        })
        t += duration
    return {"docId": document["docId"], "wpm": wpm, "blocks": blocks}
