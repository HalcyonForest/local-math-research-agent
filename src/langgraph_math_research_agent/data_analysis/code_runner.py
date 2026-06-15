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
    fenced = re.search(r"```(?:python|py)?\s*(.*?)```", text, flags=re.I | re.S)
    if fenced:
        return fenced.group(1).strip()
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
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else None


def run_python_code(code: str, *, timeout_sec: int = 10, cwd: str | Path | None = None) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="data_analysis_code_") as tmp:
        script = Path(tmp) / "analysis.py"
        script.write_text(code, encoding="utf-8")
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

