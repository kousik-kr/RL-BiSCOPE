"""Shared CLI helpers."""

from __future__ import annotations

from pathlib import Path

from ril_biscope.graph.lower_bound import LowerBoundGraphBuilder
from ril_biscope.graph.synthetic import SyntheticTDGraphGenerator
from ril_biscope.query.generator import QueryGenerator
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery
from ril_biscope.utils.config import load_config


def load_project_config(path: str | None) -> dict:
    """Load a config path or return toy defaults."""
    if path is None:
        return {}
    return load_config(path)


def build_synthetic_graph(config: dict):
    """Build a synthetic graph from config."""
    graph_cfg = config.get("graph", config.get("synthetic_graph", {}))
    return SyntheticTDGraphGenerator(
        num_nodes=int(graph_cfg.get("num_nodes", 12)),
        average_degree=float(graph_cfg.get("average_degree", 3)),
        score_density=float(graph_cfg.get("score_density", 0.3)),
        seed=graph_cfg.get("seed", config.get("seed", 42)),
    ).generate()


def build_queries(config: dict, graph, lower_bound=None) -> list[IntervalCPOQuery]:
    """Build queries from config or use a single source-destination default."""
    query_cfg = config.get("queries", config.get("query", {}))
    lower_bound = lower_bound or LowerBoundGraphBuilder().build(graph)
    if "source_id" in query_cfg and "destination_id" in query_cfg:
        fastest = float(query_cfg.get("fastest_path_travel_time", 30.0))
        overhead = float(query_cfg.get("overhead", fastest * float(query_cfg.get("overhead_percentage", 0.5))))
        return [
            IntervalCPOQuery(
                source_id=query_cfg["source_id"],
                destination_id=query_cfg["destination_id"],
                t_dep_start=float(query_cfg.get("t_dep_start", 0.0)),
                t_dep_end=float(query_cfg.get("t_dep_end", 60.0)),
                fastest_path_travel_time=fastest,
                overhead=overhead,
                runtime_cap_seconds=float(query_cfg.get("runtime_cap_seconds", 3.0)),
                seed=query_cfg.get("seed", config.get("seed", 42)),
                query_id=str(query_cfg.get("query_id", "toy_query")),
            )
        ]

    return QueryGenerator(
        graph,
        lower_bound,
        number_of_queries=int(query_cfg.get("number_of_queries", 1)),
        fastest_path_buckets=tuple(tuple(x) for x in query_cfg.get("fastest_path_buckets", [[0, 5000]])),
        departure_interval_length=float(query_cfg.get("departure_interval_length", 60.0)),
        overhead_percentage=float(query_cfg.get("overhead_percentage", 1.0)),
        runtime_cap_seconds=float(query_cfg.get("runtime_cap_seconds", 3.0)),
        seed=query_cfg.get("seed", config.get("seed", 42)),
    ).generate()


def ensure_output_dir(path: str) -> Path:
    """Create and return an output directory."""
    output = Path(path)
    output.mkdir(parents=True, exist_ok=True)
    return output
