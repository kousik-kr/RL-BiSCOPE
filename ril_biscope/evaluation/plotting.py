"""Plot generation scripts for logged experiment results."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


PLOT_SPECS = [
    ("score_vs_runtime", "runtime", "score"),
    ("score_vs_overhead", "overhead", "score"),
    ("runtime_vs_overhead", "overhead", "runtime"),
    ("score_vs_departure_window_length", "departure_window_length", "score"),
    ("runtime_vs_departure_window_length", "departure_window_length", "runtime"),
    ("score_vs_score_density", "score_density", "score"),
    ("expanded_labels_comparison", "algorithm", "expanded_labels"),
    ("breakpoint_count_comparison", "algorithm", "breakpoints_after_merge"),
    ("ablation_bar_chart", "algorithm", "score"),
    ("learning_curve", "episode", "episode_return"),
    ("feasibility_rate", "algorithm", "feasible"),
]


def generate_plots(input_csv: str, output_dir: str) -> list[str]:
    """Generate stable PDF and PNG figures from a result CSV."""
    try:
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover
        raise ImportError("plot_results requires matplotlib; install ril-biscope[plots]") from exc

    rows = _read_rows(input_csv)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    for name, x_field, y_field in PLOT_SPECS:
        if not rows or x_field not in rows[0] or y_field not in rows[0]:
            continue
        x_values = [row[x_field] for row in rows]
        y_values = [_to_float(row[y_field]) for row in rows]

        plt.figure()
        if _all_numeric(x_values):
            plt.scatter([float(value) for value in x_values], y_values)
        else:
            labels = sorted(set(x_values))
            means = []
            for label in labels:
                selected = [_to_float(row[y_field]) for row in rows if row[x_field] == label]
                means.append(sum(selected) / len(selected) if selected else 0.0)
            plt.bar(labels, means)
            plt.xticks(rotation=30, ha="right")
        plt.xlabel(x_field)
        plt.ylabel(y_field)
        plt.title(name.replace("_", " ").title())
        plt.tight_layout()

        for suffix in ("png", "pdf"):
            path = output / f"{name}.{suffix}"
            plt.savefig(path)
            written.append(str(path))
        plt.close()

    return written


def _read_rows(path: str) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8") as file_obj:
        return list(csv.DictReader(file_obj))


def _to_float(value: Any) -> float:
    try:
        return float(value)
    except Exception:
        return 0.0


def _all_numeric(values: list[Any]) -> bool:
    try:
        [float(value) for value in values]
        return True
    except Exception:
        return False
