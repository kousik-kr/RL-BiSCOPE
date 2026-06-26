"""Synthetic time-dependent graph generator."""

from __future__ import annotations

from dataclasses import dataclass
import random

from ril_biscope.functions.piecewise_constant import PiecewiseConstantFunction
from ril_biscope.functions.piecewise_linear import PiecewiseLinearFunction
from ril_biscope.graph.model import TDEdge, TDGraph, TDNode


@dataclass(slots=True)
class SyntheticTDGraphGenerator:
    """Generate reproducible directed FIFO TD graphs for tests and experiments."""

    num_nodes: int = 20
    average_degree: float = 3.0
    temporal_domain_start: float = 0.0
    temporal_domain_end: float = 1440.0
    morning_rush_start: float = 420.0
    morning_rush_end: float = 600.0
    evening_rush_start: float = 1020.0
    evening_rush_end: float = 1200.0
    score_density: float = 0.2
    min_score: int = 1
    max_score: int = 15
    seed: int | None = None

    def generate(self) -> TDGraph:
        """Generate a deterministic graph for the configured seed."""
        if self.num_nodes <= 0:
            raise ValueError("num_nodes must be positive")
        if self.average_degree < 0:
            raise ValueError("average_degree must be non-negative")

        rng = random.Random(self.seed)
        graph = TDGraph()
        for node_id in range(self.num_nodes):
            graph.add_node(
                TDNode(
                    node_id=node_id,
                    latitude=rng.uniform(-90, 90),
                    longitude=rng.uniform(-180, 180),
                )
            )

        edge_count = max(0, int(round(self.num_nodes * self.average_degree)))
        created: set[tuple[int, int]] = set()
        edge_id = 0

        # Add a backbone so toy queries are usually connected.
        for source in range(self.num_nodes - 1):
            target = source + 1
            created.add((source, target))
            graph.add_edge(self._make_edge(edge_id, source, target, rng))
            edge_id += 1

        attempts = 0
        while len(created) < edge_count and attempts < edge_count * 20 + 100:
            attempts += 1
            source = rng.randrange(self.num_nodes)
            target = rng.randrange(self.num_nodes)
            if source == target or (source, target) in created:
                continue
            created.add((source, target))
            graph.add_edge(self._make_edge(edge_id, source, target, rng))
            edge_id += 1
        return graph

    def _make_edge(self, edge_id: int, source: int, target: int, rng: random.Random) -> TDEdge:
        base = rng.uniform(3.0, 25.0)
        morning_multiplier = rng.uniform(1.05, 1.8)
        evening_multiplier = rng.uniform(1.05, 2.0)
        breakpoints = _arrival_breakpoints(
            self.temporal_domain_start,
            self.temporal_domain_end,
            self.morning_rush_start,
            self.morning_rush_end,
            self.evening_rush_start,
            self.evening_rush_end,
            base,
            morning_multiplier,
            evening_multiplier,
        )
        score_function = self._score_function(rng)
        return TDEdge(
            edge_id=edge_id,
            source_id=source,
            target_id=target,
            arrival_function=PiecewiseLinearFunction(breakpoints),
            score_function=score_function,
            distance=base * rng.uniform(0.8, 1.4),
            metadata={"base_travel_time": base},
        )

    def _score_function(self, rng: random.Random) -> PiecewiseConstantFunction:
        domain = (self.temporal_domain_start, self.temporal_domain_end)
        if rng.random() > self.score_density:
            return PiecewiseConstantFunction.constant(0.0, *domain)

        intervals = [
            (self.temporal_domain_start, self.morning_rush_start, 0.0),
            (
                self.morning_rush_start,
                (self.morning_rush_start + self.morning_rush_end) / 2,
                float(rng.randint(self.min_score, self.max_score)),
            ),
            (
                (self.morning_rush_start + self.morning_rush_end) / 2,
                self.morning_rush_end,
                float(rng.randint(self.min_score, self.max_score)),
            ),
            (self.morning_rush_end, self.evening_rush_start, 0.0),
            (
                self.evening_rush_start,
                (self.evening_rush_start + self.evening_rush_end) / 2,
                float(rng.randint(self.min_score, self.max_score)),
            ),
            (
                (self.evening_rush_start + self.evening_rush_end) / 2,
                self.evening_rush_end,
                float(rng.randint(self.min_score, self.max_score)),
            ),
            (self.evening_rush_end, self.temporal_domain_end, 0.0),
        ]
        return PiecewiseConstantFunction(intervals, default_value=0.0, domain=domain)


def _arrival_breakpoints(
    start: float,
    end: float,
    morning_start: float,
    morning_end: float,
    evening_start: float,
    evening_end: float,
    base: float,
    morning_multiplier: float,
    evening_multiplier: float,
) -> list[tuple[float, float]]:
    morning_mid = (morning_start + morning_end) / 2.0
    evening_mid = (evening_start + evening_end) / 2.0
    travel_points = [
        (start, base),
        (morning_start, base),
        (morning_mid, base * morning_multiplier),
        (morning_end, base),
        (evening_start, base),
        (evening_mid, base * evening_multiplier),
        (evening_end, base),
        (end, base),
    ]
    deduped: list[tuple[float, float]] = []
    for time, travel_time in sorted(travel_points):
        if deduped and abs(deduped[-1][0] - time) < 1e-9:
            deduped[-1] = (time, travel_time)
        else:
            deduped.append((time, travel_time))
    return [(time, time + travel_time) for time, travel_time in deduped]
