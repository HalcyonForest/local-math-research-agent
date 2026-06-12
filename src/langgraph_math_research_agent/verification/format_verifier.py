from __future__ import annotations

from .answer_extractor import extract_answer


def verify_answer_format(text: str) -> dict:
    answer = extract_answer(text)
    return {
        "status": "passed" if answer not in {None, ""} else "failed",
        "answer": answer,
        "details": "answer extracted" if answer else "missing Final answer/Answer/boxed answer",
    }
