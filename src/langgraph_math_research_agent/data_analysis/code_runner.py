from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def extract_python_code(text: str) -> str | None:
    if not text:
        return None
    fenced = re.search(r"```([A-Za-z0-9_-]*)\s*\n?(.*?)```", text, flags=re.I | re.S)
    if fenced:
        language = (fenced.group(1) or "").strip().lower()
        if language not in {"", "python", "py"}:
            return None
        code = fenced.group(2).strip()
        if code.lower().startswith("json\n") or code.lstrip().startswith("{"):
            return None
        return code
    if "import " in text or "pd.read_csv" in text or "print(" in text:
        lines = []
        for line in text.splitlines():
            if line.strip().lower().startswith(("final answer", "answer:")):
                continue
            lines.append(line)
        return "\n".join(lines).strip()
    return None


def extract_answer_from_output(text: str) -> str | None:
    if not text:
        return None
    for line in reversed([line.strip() for line in text.splitlines() if line.strip()]):
        match = re.search(r"(?:final\s+answer|answer)\s*:\s*(.+)$", line, flags=re.I)
        if match:
            return match.group(1).strip().strip("`")
    return None


def run_python_code(code: str, *, timeout_sec: int = 10, cwd: str | Path | None = None) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="data_analysis_code_") as tmp:
        script = Path(tmp) / "analysis.py"
        script.write_text(_with_final_answer_guard(code), encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, str(script)],
                cwd=str(cwd) if cwd else None,
                text=True,
                capture_output=True,
                timeout=timeout_sec,
            )
            stdout = proc.stdout.strip()
            stderr = proc.stderr.strip()
            return {
                "status": "passed" if proc.returncode == 0 else "failed",
                "returncode": proc.returncode,
                "stdout": stdout,
                "stderr": stderr,
                "answer": extract_answer_from_output(stdout),
            }
        except subprocess.TimeoutExpired as exc:
            return {
                "status": "timeout",
                "returncode": None,
                "stdout": (exc.stdout or "").strip() if isinstance(exc.stdout, str) else "",
                "stderr": (exc.stderr or "").strip() if isinstance(exc.stderr, str) else "",
                "answer": None,
            }


def _with_final_answer_guard(code: str) -> str:
    guard = r'''

try:
    __candidate_names = ("final_answer", "answer", "result", "top_region", "total_revenue")
    __existing_names = globals()
    __has_explicit_answer = False
    # This guard only helps scripts that compute an answer variable but forget
    # to print the required Final answer line. It never has access to targets.
    for __name in __candidate_names:
        if __name in __existing_names:
            __value = __existing_names[__name]
            if __value is not None:
                print("Final answer:", __value)
                __has_explicit_answer = True
                break
except Exception:
    pass
'''
    return code.rstrip() + guard
