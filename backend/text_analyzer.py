"""Module 3 - Text Analyzer (stub)."""
from transformers import AutoModelForCausalLM, AutoTokenizer
import json
import re

MODEL_NAME = "Qwen/Qwen3-0.6B"
MOODS = ["mysterious", "tense", "melancholic", "calm", "forboding", "inspiring", "romantic", "optimisitic"]
PACING = ["slow", "medium", "fast"]
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype="auto",
    device_map="cpu"
)

def get_segment_information(segments: list[str]):
    prompt = (f"Give me the mood, intensity, pacing, and setting of the following book segments: {', '.join(segments)}\n\n"
              f"For the mood choose from the following words: {', '.join(MOODS)}.\n\n"
               "Rate the intensity on a scale of 0.0 to 1.0 with one decimal.\n\n"
              f"For the pacing, choose from the following pacing levels: {', '.join(PACING)}.\n\n"
               "Give a single word for the setting.\n\n"
               "Reply ONLY with a JSON object"
        )
    text = tokenizer.apply_chat_template(
        [{"role": "user", "content": prompt}],
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False
    )
    model_inputs = tokenizer([text], return_tensors="pt").to(model.device)
    generated_ids = model.generate(**model_inputs, max_new_tokens=500)
    output_ids = generated_ids[0][len(model_inputs.input_ids[0]):].tolist()
    content = tokenizer.decode(output_ids, skip_special_tokens=True).strip("\n")
    match = re.search(r"\{.*?\}", content, re.S)
    if not match:
        return None
    try:
        d = json.loads(match.group(0))
        if d["mood"] not in MOODS or d["pacing"] not in PACING or float(d["intensity"]) < 0.0 or float(d["intensity"]) > 1.0 or not d["setting"]:
            return None
        return {"mood": d["mood"], "pacing": d["pacing"], "intensity": round(float(d["intensity"]), 1), "setting": d["setting"]}
    except (json.DecodeError, KeyError, ValueError, TypeError):
        return None

def analyze(document: dict, selected_section: int, wpm: int) -> dict:
    # per-segment mood/intensity/pacing/setting, merge into music blocks
    segment_step = 4
    chapters = range(0, document["chapters"]) if selected_section == 0 else [selected_section-1]
    blocks, t = [], 0
    for chapter in chapters:
        segs = document["segments"][chapter]
        for i in range(0, len(segs), segment_step):
            print(f"{i}/{len(segs)}")
            group = segs[i:i + segment_step]
            seg_info = get_segment_information([" ".join(s["text"]) for s in group])
            if not seg_info:
                seg_info = get_segment_information([" ".join(s["text"]) for s in group])
            if not seg_info:
                seg_info = {"mood": "Unknown mood", "pacing": "Unknown pacing", "intensity": -1.0, "setting": "Unknown setting"}
            ids = [s["segmentId"] for s in group]
            duration = round(sum(s["wordCount"] for s in group) / wpm * 60)
            blocks.append({
                "blockId": f"b{i // segment_step + 1}", "segmentIds": ids,
                "mood": seg_info["mood"], "intensity": seg_info["intensity"], "pacing": seg_info["pacing"],
                "setting": seg_info["setting"], "estStart": t, "estDuration": duration,
            })
            t += duration
    return {"docId": document["docId"], "wpm": wpm, "blocks": blocks}
