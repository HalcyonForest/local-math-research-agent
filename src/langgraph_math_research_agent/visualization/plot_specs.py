from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PlotSpec:
    plot_id: str
    purpose: str
    source_artifact_ids: list[str]
    x_label: str
    y_label: str
    title: str
    data_source: dict
    plot_type: str = "line"
    expected_insight: str = ""
    code: str = ""
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return self.__dict__.copy()
