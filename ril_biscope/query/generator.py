"""Reproducible query generation for experiments."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
import random
from typing import Any

from ril_biscope.graph.lower_bound import LowerBoundGraph
from ril_biscope.graph.model import TDGraph
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery
from ril_biscope.search.dijkstra import dijkstra_shortest_paths


@dataclass(slots=True)
class QueryGenerator:
    """Generate interval TD-CPO queries from lower-bound fastest-path buckets."""

    graph: TDGraph
    lower_bound_graph: LowerBoundGraph
    number_of_queries: int = 10
    fastest_path_buckets: tuple[tuple[float, float], ...] = ((0.0, 60.0),)
    departure_interval_length: float = 60.0
    overhead_percentage: float = 0.2
    runtime_cap_seconds: float = 5.0
    seed: int | None = None
    temporal_domain: tuple[float, float] = (0.0, 1440.0)

    def generate(self) -> list[IntervalCPOQuery]:
        """Generate deterministic queries."""
        rng = random.Random(self.seed)
        node_ids = list(self.graph.node_ids())
        if len(node_ids) < 2:
            raise ValueError("graph must contain at least two nodes")

        queries: list[IntervalCPOQuery] = []
        attempts = 0
        max_attempts = max(100, self.number_of_queries * 100)
        while len(queries) < self.number_of_queries and attempts < max_attempts:
            attempts += 1
            source, destination = rng.sample(node_ids, 2)
            distances = dijkstra_shortest_paths(self.lower_bound_graph, source)
            fastest = distances.get(destination, math.inf)
            if math.isinf(fastest):
                continue
            if not _fits_any_bucket(fastest, self.fastest_path_buckets):
                continue

            latest_start = max(self.temporal_domain[0], self.temporal_domain[1] - self.departure_interval_length)
            start = rng.uniform(self.temporal_domain[0], latest_start)
            end = start + self.departure_interval_length
            overhead = fastest * self.overhead_percentage
            query_id = f"q{len(queries):05d}"
            queries.append(
                IntervalCPOQuery(
                    source_id=source,
                    destination_id=destination,
                    t_dep_start=start,
                    t_dep_end=end,
                    fastest_path_travel_time=fastest,
                    overhead=overhead,
                    runtime_cap_seconds=self.runtime_cap_seconds,
                    score_density=None,
                    seed=self.seed,
                    query_id=query_id,
                )
            )

        if len(queries) < self.number_of_queries:
            raise RuntimeError(f"generated {len(queries)} queries after {attempts} attempts")
        return queries

    @staticmethod
    def export_queries(queries: list[IntervalCPOQuery], path: str) -> None:
        """Export queries as JSON."""
        with open(path, "w", encoding="utf-8") as file_obj:
            json.dump({"queries": [query.to_dict() for query in queries]}, file_obj, indent=2)

    @staticmethod
    def load_queries(path: str) -> list[IntervalCPOQuery]:
        """Load queries from JSON."""
        with open(path, "r", encoding="utf-8") as file_obj:
            payload = json.load(file_obj)
        return [IntervalCPOQuery.from_dict(item) for item in payload.get("queries", payload)]


def _fits_any_bucket(value: float, buckets: tuple[tuple[float, float], ...]) -> bool:
    return any(left <= value < right for left, right in buckets)
