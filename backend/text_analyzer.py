"""Module 3 - Text Analyzer (stub)."""


def analyze(document: dict, wpm: int) -> dict:
    # TODO: per-segment mood/intensity/pacing/setting, merge into music blocks
    seg_ids = [s["segmentId"] for s in document["segments"]]
    blocks, t = [], 0
    for i in range(0, len(seg_ids), 2):
        ids = seg_ids[i:i + 2]
        duration = round(len(ids) * 60 / wpm * 60)
        blocks.append({
            "blockId": f"b{i // 2 + 1}", "segmentIds": ids,
            "mood": "calm", "intensity": 0.5, "pacing": "medium",
            "setting": ["placeholder"], "estStart": t, "estDuration": duration,
        })
        t += duration
    return {"docId": document["docId"], "wpm": wpm, "blocks": blocks}
