"""Statistical reporting for experiment CSV logs."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from statistics import mean, median, stdev
from typing import Any


def summarize_results(input_csv: str, output_csv: str, output_json: str, *, latex_path: str | None = None) -> list[dict[str, Any]]:
    """Compute aggregate metrics from a per-query CSV."""
    rows = _read_rows(input_csv)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row.get("algorithm", "unknown")), []).append(row)

    baseline_runtime = None
    baseline_score = None
    if "deterministic" in grouped:
        baseline_runtime = _mean_numeric(grouped["deterministic"], "runtime")
        baseline_score = _mean_numeric(grouped["deterministic"], "score")

    summaries = []
    for algorithm, group in sorted(grouped.items()):
        scores = [_to_float(row.get("score")) for row in group]
        runtimes = [_to_float(row.get("runtime")) for row in group]
        feasible = [_to_bool(row.get("feasible")) for row in group]
        expanded = [_to_float(row.get("expanded_labels")) for row in group]
        memory = [_to_float(row.get("memory_estimate")) for row in group]
        breakpoints = [_to_float(row.get("breakpoints_after_merge", row.get("breakpoints", 0))) for row in group]

        summary = {
            "algorithm": algorithm,
            "n": len(group),
            "mean_score": _safe_mean(scores),
            "median_score": _safe_median(scores),
            "std_score": _safe_stdev(scores),
            "score_ci95": _ci95(scores),
            "mean_runtime": _safe_mean(runtimes),
            "median_runtime": _safe_median(runtimes),
            "feasibility_rate": sum(feasible) / len(feasible) if feasible else 0.0,
            "mean_memory": _safe_mean(memory),
            "mean_expanded_labels": _safe_mean(expanded),
            "mean_breakpoints": _safe_mean(breakpoints),
        }
        summary["speedup_over_baseline"] = (
            baseline_runtime / summary["mean_runtime"]
            if baseline_runtime and summary["mean_runtime"] > 0
            else 0.0
        )
        summary["score_improvement_over_baseline"] = (
            summary["mean_score"] - baseline_score if baseline_score is not None else 0.0
        )
        summaries.append(summary)

    _write_csv(output_csv, summaries)
    with open(output_json, "w", encoding="utf-8") as file_obj:
        json.dump(summaries, file_obj, indent=2)
    if latex_path:
        _write_latex(latex_path, summaries)
    return summaries


def _read_rows(path: str) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8") as file_obj:
        return list(csv.DictReader(file_obj))


def _write_csv(path: str, rows: list[dict[str, Any]]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0]) if rows else ["algorithm"]
    with open(path, "w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_latex(path: str, rows: list[dict[str, Any]]) -> None:
    lines = [
        r"\begin{tabular}{lrrrr}",
        r"Algorithm & Mean Score & Mean Runtime & Feasibility & Speedup \\",
        r"\hline",
    ]
    for row in rows:
        lines.append(
            f"{row['algorithm']} & {row['mean_score']:.3f} & {row['mean_runtime']:.3f} & {row['feasibility_rate']:.3f} & {row['speedup_over_baseline']:.3f} \\\\"
        )
    lines.append(r"\end{tabular}")
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def _mean_numeric(rows: list[dict[str, Any]], field: str) -> float:
    return _safe_mean([_to_float(row.get(field)) for row in rows])


def _to_float(value: Any) -> float:
    try:
        return float(value)
    except Exception:
        return 0.0


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).lower() in {"true", "1", "yes", "y"}


def _safe_mean(values: list[float]) -> float:
    return mean(values) if values else 0.0


def _safe_median(values: list[float]) -> float:
    return median(values) if values else 0.0


def _safe_stdev(values: list[float]) -> float:
    return stdev(values) if len(values) > 1 else 0.0


def _ci95(values: list[float]) -> float:
    if len(values) <= 1:
        return 0.0
    return 1.96 * stdev(values) / math.sqrt(len(values))
