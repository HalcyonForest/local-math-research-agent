from __future__ import annotations

import re


def normalize_text(text: str | None) -> str:
    if text is None:
        return ""
    text = str(text).strip()
    text = re.sub(r"\\boxed\{([^{}]+)\}", r"\1", text)
    text = re.sub(r"\\text\{([^{}]+)\}", r"\1", text)
    text = text.replace("\\(", "").replace("\\)", "").replace("\\[", "").replace("\\]", "")
    text = text.replace("\\left", "").replace("\\right", "")
    text = text.replace("$", "")
    text = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", text)
    text = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", text)
    text = text.replace("\\pi", "pi")
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .,\n\t")


def normalize_claim(text: str) -> str:
    return re.sub(r"[^a-z0-9=+\-*/^(). ]+", "", normalize_text(text).lower()).strip()


def truncate(text: str, max_chars: int = 800) -> str:
    return text if len(text) <= max_chars else text[: max_chars - 3] + "..."
