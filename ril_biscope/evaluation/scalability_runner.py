"""Scalability experiment runner."""

from __future__ import annotations

from dataclasses import dataclass
import csv
import itertools
from pathlib import Path
from typing import Any

from ril_biscope.graph.lower_bound import LowerBoundGraphBuilder
from ril_biscope.graph.synthetic import SyntheticTDGraphGenerator
from ril_biscope.query.generator import QueryGenerator
from ril_biscope.search.deterministic import BiSCOPEConfig, DeterministicBiSCOPE


@dataclass(slots=True)
class ScalabilityRunner:
    """Run reproducible parameter sweeps."""

    output_dir: str = "outputs/scalability"
    seed: int | None = None

    def run(self, sweep: dict[str, list[Any]]) -> dict[str, str]:
        """Run a small sweep. One parameter should vary unless full factorial is passed."""
        output = Path(self.output_dir)
        output.mkdir(parents=True, exist_ok=True)
        keys = list(sweep)
        rows = []

        for values in itertools.product(*(sweep[key] for key in keys)):
            config = dict(zip(keys, values))
            graph_size = int(config.get("graph_size", 20))
            score_density = float(config.get("score_density", 0.2))
            runtime_cap = float(config.get("runtime_cap", 2.0))
            overhead = float(config.get("overhead_percentage", 0.2))
            graph = SyntheticTDGraphGenerator(num_nodes=graph_size, score_density=score_density, seed=self.seed).generate()
            lower = LowerBoundGraphBuilder().build(graph)
            queries = QueryGenerator(
                graph,
                lower,
                number_of_queries=1,
                overhead_percentage=overhead,
                runtime_cap_seconds=runtime_cap,
                seed=self.seed,
            ).generate()
            result = DeterministicBiSCOPE(graph, lower_bound_graph=lower, config=BiSCOPEConfig(max_expansions=500)).run(queries[0])
            rows.append({**config, "score": result.score, "runtime": result.runtime, "feasible": result.feasible})

        result_path = output / "scalability_results.csv"
        with open(result_path, "w", newline="", encoding="utf-8") as file_obj:
            writer = csv.DictWriter(file_obj, fieldnames=list(rows[0]) if rows else keys)
            writer.writeheader()
            writer.writerows(rows)
        return {"per_query_csv": str(result_path), "aggregate_csv": str(result_path), "failure_report": str(result_path)}
