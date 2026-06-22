from pathlib import Path

REQUIRED_FILES = [
    "AGENTS.md",
    "PROJECT_MEMORY.md",
    "RESEARCH_LOG.md",
    "FINDINGS.md",
    "DECISIONS.md",
    "HARNESS_DESIGN.md",
    "BENCHMARK_REGISTRY.md",
    "EVAL_PROTOCOL.md",
    "ERROR_TAXONOMY.md",
    "ABLATION_PLAN.md",
    "CONTAMINATION_POLICY.md",
    ".codex/config.toml",
    ".agents/skills/agent-harness-research-loop/SKILL.md",
    "benchmarks/registry.yaml",
]

REQUIRED_AGENTS = [
    ".codex/agents/harness_architect.toml",
    ".codex/agents/benchmark_curator.toml",
    ".codex/agents/eval_engineer.toml",
    ".codex/agents/reasoning_researcher.toml",
    ".codex/agents/data_analysis_researcher.toml",
    ".codex/agents/error_analyst.toml",
    ".codex/agents/ablation_scientist.toml",
    ".codex/agents/contamination_guard.toml",
    ".codex/agents/verifier.toml",
    ".codex/agents/implementer.toml",
]

def test_required_project_files_exist():
    for file_path in REQUIRED_FILES:
        assert Path(file_path).exists(), f"Missing required file: {file_path}"

def test_required_agents_exist():
    for file_path in REQUIRED_AGENTS:
        assert Path(file_path).exists(), f"Missing required agent: {file_path}"

def test_skill_has_frontmatter():
    skill_path = Path(".agents/skills/agent-harness-research-loop/SKILL.md")
    text = skill_path.read_text(encoding="utf-8")
    assert text.startswith("---")
    assert "name: agent-harness-research-loop" in text
    assert "description:" in text
