"""Module 1 - Reading Test (stub)."""
from datetime import datetime, timezone
import uuid

PASSAGE = (
    "The lamp at Hollow Point had not failed in forty years, and Edith meant to keep it "
    "that way. Each evening she climbed the ninety-one steps with a can of oil and a "
    "cloth, wiped the salt from the great lens, and wrote the hour of lighting in a "
    "ledger older than she was. Ships rarely passed now. The harbour had silted, the "
    "fishing boats had gone north, and most nights the beam swept across nothing but "
    "water. Still she lit it. Her father had told her that a light is kept for the one "
    "boat you never see, and she had come to believe him. On the night of the storm she "
    "counted the steps twice, because the wind made her lose her place."
)

QUESTIONS = [
    {"q": "How many steps did Edith climb each evening?",
     "options": ["Forty", "Ninety-one", "A hundred and twelve"], "answer": "Ninety-one"},
    {"q": "Why did she keep lighting the lamp?",
     "options": ["For the boat she might never see", "The harbour was busy",
                 "To earn her father's wage"],
     "answer": "For the boat she might never see"},
]


MIN_WPM, MAX_WPM = 80, 800


def compute_result(start_ts: float, end_ts: float, answers: list) -> dict:
    # Calculte WPM
    num_words = len(PASSAGE.split())
    minutes = max(end_ts - start_ts, 1) / 60.0
    # clamp to a believable range: clicking "finished" without reading must not give 200,000 WPM
    wpm = min(MAX_WPM, max(MIN_WPM, round(num_words / minutes)))
    # Comprehension scoring
    scoring = 0
    for i, answer in enumerate(answers):
        if QUESTIONS[i]["answer"] == answer:
            scoring += 1
    scoring /= len(QUESTIONS)
    return {
        "userId": str(uuid.uuid4()),
        "wpm": wpm,
        "comprehensionScore": scoring,
        "testedAt": datetime.now(timezone.utc).isoformat(),
    }

if __name__ == "__main__":
    compute_result(30.5, 200.4, ["A hundred and twelve", "For the boat she might never see"])
