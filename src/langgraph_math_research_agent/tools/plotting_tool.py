from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def create_plot(plot_spec: dict, output_dir: str | Path) -> dict:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    data = plot_spec.get("data_source", {})
    x = data.get("x", [])
    y = data.get("y", [])
    plot_id = plot_spec.get("plot_id", "plot")
    fig_path = out / f"{plot_id}.png"
    data_path = out / f"{plot_id}.json"
    plt.figure()
    if plot_spec.get("plot_type") == "scatter":
        plt.scatter(x, y)
    elif plot_spec.get("plot_type") == "bar":
        plt.bar(x, y)
    else:
        plt.plot(x, y)
    plt.title(plot_spec.get("title", ""))
    plt.xlabel(plot_spec.get("x_label", ""))
    plt.ylabel(plot_spec.get("y_label", ""))
    plt.tight_layout()
    plt.savefig(fig_path)
    plt.close()
    data_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return {"status": "ok", "plot_file": str(fig_path), "data_file": str(data_path)}
