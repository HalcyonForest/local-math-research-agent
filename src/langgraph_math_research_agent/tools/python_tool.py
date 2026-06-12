from __future__ import annotations

import contextlib
import io
import multiprocessing as mp
import traceback


def _run(code: str, queue) -> None:
    safe_globals = {"__builtins__": {"abs": abs, "min": min, "max": max, "sum": sum, "range": range, "len": len, "print": print}}
    stdout = io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout):
            exec(code, safe_globals, {})
        queue.put({"status": "ok", "stdout": stdout.getvalue(), "error": None})
    except Exception:
        queue.put({"status": "error", "stdout": stdout.getvalue(), "error": traceback.format_exc(limit=2)})


def run_python(code: str, timeout_sec: int = 3) -> dict:
    queue = mp.Queue()
    proc = mp.Process(target=_run, args=(code, queue))
    proc.start()
    proc.join(timeout_sec)
    if proc.is_alive():
        proc.terminate()
        proc.join()
        return {"status": "timeout", "stdout": "", "error": "timeout"}
    return queue.get() if not queue.empty() else {"status": "error", "stdout": "", "error": "no result"}
