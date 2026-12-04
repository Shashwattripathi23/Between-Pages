"""Module 1 - Reading Test (stub)."""
from datetime import datetime, timezone

PASSAGE = (
    "This is a placeholder calibration passage. The real module will show a short "
    "text of known word count, time how long the user takes to read it, and then "
    "ask a few comprehension questions."
)

QUESTIONS = [
    {"q": "Dummy question 1?", "options": ["A", "B", "C"], "answer": "A"},
    {"q": "Dummy question 2?", "options": ["A", "B", "C"], "answer": "B"},
]


def compute_result(start_ts: float, end_ts: float, answers: list) -> dict:
    # TODO: real WPM + comprehension scoring
    return {
        "userId": "u_dummy",
        "wpm": 238,
        "comprehensionScore": 0.67,
        "testedAt": datetime.now(timezone.utc).isoformat(),
    }
