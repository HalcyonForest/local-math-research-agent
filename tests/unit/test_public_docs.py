from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_public_docs_exist_and_include_key_claims() -> None:
    required = [
        "docs/results.md",
        "docs/failure_modes.md",
        "docs/reproducibility.md",
        "docs/interview_story.md",
        "reports/math_ablation_report.md",
        "reports/databench_ablation_report.md",
    ]
    for relative in required:
        assert (ROOT / relative).exists(), f"missing {relative}"

    results = (ROOT / "docs/results.md").read_text(encoding="utf-8")
    assert "15.8%" in results
    assert "27.6%" in results
    assert "84.0%" in results
    assert "below the rough uncertainty" in results

    failure_modes = (ROOT / "docs/failure_modes.md").read_text(encoding="utf-8")
    assert "False Multi-Support" in failure_modes
    assert "step-tools" in failure_modes.lower()
    assert "beam v4" in failure_modes.lower()


def test_readme_links_public_docs_and_avoids_overclaiming() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "[Results](docs/results.md)" in readme
    assert "[Failure Modes](docs/failure_modes.md)" in readme
    assert "[Reproducibility](docs/reproducibility.md)" in readme
    assert "[Interview Story](docs/interview_story.md)" in readme
    assert "Не статистический breakthrough" in readme
    assert "не продаю это как большой aggregate accuracy gain" in readme
    assert "make trace-viewer-dev250" in readme
