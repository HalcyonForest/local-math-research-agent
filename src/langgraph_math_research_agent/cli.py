from __future__ import annotations

import argparse
from pathlib import Path

from langgraph_math_research_agent.config import load_config
from langgraph_math_research_agent.evaluation.ablations import CORE_MODES, MODES, run_ablation, run_mode
from langgraph_math_research_agent.models import create_model


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="langgraph-math-agent")
    sub = parser.add_subparsers(dest="command", required=True)

    smoke = sub.add_parser("smoke-test")
    smoke.add_argument("--output", default="runs/smoke_fake")

    run = sub.add_parser("run")
    run.add_argument("--config", default="configs/fake_model.yaml")
    run.add_argument("--dataset")
    run.add_argument("--benchmark-type", choices=["math", "data_analysis"])
    run.add_argument("--split")
    run.add_argument("--mode", choices=MODES, default="full_langgraph_harness")
    run.add_argument("--output")
    run.add_argument("--max-examples", type=int)

    ablate = sub.add_parser("ablate")
    ablate.add_argument("--config", default="configs/fake_model.yaml")
    ablate.add_argument("--dataset")
    ablate.add_argument("--benchmark-type", choices=["math", "data_analysis"])
    ablate.add_argument("--split")
    ablate.add_argument("--modes", default=",".join(CORE_MODES))
    ablate.add_argument("--output")
    ablate.add_argument("--max-examples", type=int)

    report = sub.add_parser("report")
    report.add_argument("--run-dir", required=True)

    args = parser.parse_args(argv)
    if args.command == "smoke-test":
        cfg = load_config("configs/fake_model.yaml", {"output_dir": args.output})
        model = create_model(cfg)
        metrics = run_ablation(model, cfg, CORE_MODES, args.output)
        print(f"Smoke test complete: {Path(args.output).resolve()}")
        print(metrics)
        return 0
    if args.command == "run":
        cfg = load_config(
            args.config,
            {
                "dataset_path": args.dataset,
                "benchmark_type": args.benchmark_type,
                "split": args.split,
                "max_examples": args.max_examples,
                "output_dir": args.output,
            },
        )
        model = create_model(cfg)
        metrics = run_mode(args.mode, model, cfg, args.output or cfg.output_dir)
        print(metrics)
        return 0
    if args.command == "ablate":
        modes = [m.strip() for m in args.modes.split(",") if m.strip()]
        cfg = load_config(
            args.config,
            {
                "dataset_path": args.dataset,
                "benchmark_type": args.benchmark_type,
                "split": args.split,
                "max_examples": args.max_examples,
                "output_dir": args.output,
            },
        )
        model = create_model(cfg)
        metrics = run_ablation(model, cfg, modes, args.output or cfg.output_dir)
        print(metrics)
        return 0
    if args.command == "report":
        report_path = Path(args.run_dir) / "report.md"
        print(report_path.read_text(encoding="utf-8") if report_path.exists() else f"No report at {report_path}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
