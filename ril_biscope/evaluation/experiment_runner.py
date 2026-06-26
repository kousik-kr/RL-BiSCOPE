"""Baseline experiment runner."""

from __future__ import annotations

from dataclasses import dataclass
import csv
import json
from pathlib import Path
from typing import Any

from ril_biscope.graph.lower_bound import LowerBoundGraphBuilder
from ril_biscope.graph.model import TDGraph
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery
from ril_biscope.rl.policies import HeuristicPolicy, RandomFeasiblePolicy
from ril_biscope.search.deterministic import BiSCOPEConfig, DeterministicBiSCOPE
from ril_biscope.search.rl_guided import RILBiSCOPEConfig, RILBiSCOPERunner


@dataclass(slots=True)
class ExperimentRunner:
    """Run deterministic and RL-guided algorithms on a shared query set."""

    graph: TDGraph
    queries: list[IntervalCPOQuery]
    output_dir: str = "outputs/experiments"
    max_expansions: int = 1000
    seed: int | None = None

    def run(self, algorithms: list[str] | None = None) -> dict[str, str]:
        """Run selected algorithms and write per-query CSV plus aggregate JSON."""
        algorithms = algorithms or ["deterministic", "ril_random", "ril_heuristic"]
        output = Path(self.output_dir)
        output.mkdir(parents=True, exist_ok=True)
        lower_bound = LowerBoundGraphBuilder().build(self.graph)
        rows: list[dict[str, Any]] = []

        for algorithm in algorithms:
            for query in self.queries:
                if algorithm == "deterministic":
                    runner = DeterministicBiSCOPE(
                        self.graph,
                        lower_bound_graph=lower_bound,
                        config=BiSCOPEConfig(max_expansions=self.max_expansions, seed=self.seed),
                    )
                elif algorithm == "ril_random":
                    runner = RILBiSCOPERunner(
                        self.graph,
                        RandomFeasiblePolicy(seed=self.seed),
                        lower_bound_graph=lower_bound,
                        config=RILBiSCOPEConfig(max_expansions=self.max_expansions, seed=self.seed),
                    )
                elif algorithm == "ril_heuristic":
                    runner = RILBiSCOPERunner(
                        self.graph,
                        HeuristicPolicy(),
                        lower_bound_graph=lower_bound,
                        config=RILBiSCOPEConfig(max_expansions=self.max_expansions, seed=self.seed),
                    )
                else:
                    rows.append(_placeholder_row(algorithm, query))
                    continue

                result = runner.run(query)
                rows.append(
                    {
                        "algorithm": algorithm,
                        "query_id": query.query_id or "",
                        "score": result.score,
                        "runtime": result.runtime,
                        "feasible": result.feasible,
                        "path_length": len(result.path),
                        "expanded_labels": result.metrics.get("expanded_labels", 0),
                        "generated_labels": result.metrics.get("generated_labels", 0),
                        "memory_estimate": result.metrics.get("memory_estimate", 0),
                        "breakpoints_after_merge": result.metrics.get("breakpoints_after_merge", 0),
                        "used_fallback": result.used_fallback,
                    }
                )

        per_query_path = output / "per_query_results.csv"
        aggregate_path = output / "aggregate_results.json"
        _write_csv(per_query_path, rows)
        with open(aggregate_path, "w", encoding="utf-8") as file_obj:
            json.dump(_aggregate(rows), file_obj, indent=2)
        return {"per_query_csv": str(per_query_path), "aggregate_json": str(aggregate_path)}


def _placeholder_row(algorithm: str, query: IntervalCPOQuery) -> dict[str, Any]:
    return {
        "algorithm": algorithm,
        "query_id": query.query_id or "",
        "score": 0.0,
        "runtime": 0.0,
        "feasible": False,
        "path_length": 0,
        "expanded_labels": 0,
        "generated_labels": 0,
        "memory_estimate": 0,
        "breakpoints_after_merge": 0,
        "used_fallback": False,
    }


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fieldnames = list(rows[0]) if rows else ["algorithm"]
    with open(path, "w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["algorithm"], []).append(row)
    return {
        algorithm: {
            "queries": len(group),
            "mean_score": sum(float(row["score"]) for row in group) / len(group),
            "feasibility_rate": sum(1 for row in group if str(row["feasible"]).lower() == "true" or row["feasible"] is True) / len(group),
        }
        for algorithm, group in grouped.items()
        if group
    }
