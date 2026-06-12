from __future__ import annotations

import re

from langgraph_math_research_agent.utils.text import normalize_text


def extract_answer(text: str | None) -> str | None:
    if not text:
        return None
    boxed = _extract_boxed(text)
    if boxed:
        return normalize_answer(boxed)
    patterns = [
        r"Final answer\s*:\s*(.+)",
        r"Answer\s*:\s*(.+)",
    ]
    for pattern in patterns:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if matches:
            return normalize_answer(matches[-1].splitlines()[0])
    fallback = _extract_final_phrase(text)
    if fallback:
        return normalize_answer(fallback)
    return None


def normalize_answer(answer: str | None) -> str:
    normalized = normalize_text(answer)
    return re.sub(r"\s+", "", normalized)


def _extract_boxed(text: str) -> str | None:
    marker = r"\boxed{"
    start = text.rfind(marker)
    if start < 0:
        return None
    i = start + len(marker)
    depth = 1
    out = []
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
            out.append(ch)
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return "".join(out)
            out.append(ch)
        else:
            out.append(ch)
        i += 1
    return None


def _extract_final_phrase(text: str) -> str | None:
    lines = [line.strip() for line in text[-1200:].splitlines() if line.strip()]
    for line in reversed(lines[-16:]):
        for pattern in [
            r"^(?:the\s+)?(?:final\s+)?answer\s+(?:is|equals)\s+(.+)$",
            r"^(?:therefore|thus|so|hence),?\s+(?:the\s+answer\s+)?(?:is|equals)\s+(.+)$",
            r"^(?:therefore|thus|so|hence),?.*?=\s*([^=,]+)$",
        ]:
            match = re.search(pattern, line, flags=re.IGNORECASE)
            if not match:
                continue
            candidate = _clean_fallback_candidate(match.group(1))
            if _looks_like_answer(candidate):
                return candidate
    return None


def _clean_fallback_candidate(candidate: str) -> str:
    candidate = candidate.strip()
    candidate = re.split(r"(?<!\d)\.(?:\s|$)|;(?:\s|$)", candidate, maxsplit=1)[0].strip()
    candidate = re.sub(r"^[$`]+|[$`]+$", "", candidate).strip()
    candidate = re.sub(r"\\\]$|\\\)$", "", candidate).strip()
    candidate = candidate.strip(" .,:;")
    return candidate


def _looks_like_answer(candidate: str) -> bool:
    if not candidate or len(candidate) > 120:
        return False
    lower = candidate.lower()
    if any(bad in lower for bad in ["because", "where", "since", "then", "we ", " let "]):
        return False
    if len(re.findall(r"[A-Za-z]+", candidate)) > 4 and not re.fullmatch(r"[A-Za-z .'-]+", candidate):
        return False
    return True
