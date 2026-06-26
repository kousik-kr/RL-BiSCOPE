"""Path arrival and score function pair."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ril_biscope.functions.piecewise_constant import PiecewiseConstantFunction
from ril_biscope.functions.piecewise_linear import PiecewiseLinearFunction


@dataclass(frozen=True, slots=True)
class PathFunctionPair:
    """Functions carried by a partial path.

    `arrival_function(t)` returns arrival time at the partial path endpoint.
    `score_function(t)` returns accumulated score when departing the path start
    at `t`.
    """

    arrival_function: PiecewiseLinearFunction
    score_function: PiecewiseConstantFunction
    domain_start: float
    domain_end: float
    metadata: dict[str, Any] | None = None

    @classmethod
    def initial(cls, domain_start: float, domain_end: float) -> "PathFunctionPair":
        """Create identity arrival and zero score for an empty source path."""
        arrival = PiecewiseLinearFunction([(domain_start, domain_start), (domain_end, domain_end)])
        score = PiecewiseConstantFunction.constant(0.0, domain_start, domain_end)
        return cls(arrival, score, float(domain_start), float(domain_end), metadata={})

    def extend_with_edge(self, edge: Any) -> "PathFunctionPair":
        """Append a directed edge to the end of this path."""
        arrival = edge.arrival_function.compose(self.arrival_function)
        shifted_score = edge.score_function.shifted_lookup(self.arrival_function)
        score = self.score_function.add(shifted_score)
        return PathFunctionPair(arrival, score, self.domain_start, self.domain_end, metadata=dict(self.metadata or {}))

    def prepend_edge(self, edge: Any) -> "PathFunctionPair":
        """Prepend a directed edge before this path.

        Used by backward expansion: edge `(u, v)` is prepended to a suffix path
        from `v` to the destination.
        """
        arrival = self.arrival_function.compose(edge.arrival_function)
        shifted_suffix_score = self.score_function.shifted_lookup(edge.arrival_function)
        score = edge.score_function.add(shifted_suffix_score)
        return PathFunctionPair(
            arrival,
            score,
            edge.arrival_function.domain_start,
            edge.arrival_function.domain_end,
            metadata=dict(self.metadata or {}),
        ).restrict_interval(self.domain_start, self.domain_end)

    def evaluate_arrival(self, t: float) -> float:
        """Evaluate arrival at the path endpoint."""
        return self.arrival_function.evaluate(t)

    def evaluate_score(self, t: float) -> float:
        """Evaluate accumulated path score."""
        return self.score_function.evaluate(t)

    def restrict_interval(self, start: float, end: float) -> "PathFunctionPair":
        """Clip both path functions to a departure subinterval."""
        arrival = self.arrival_function.restrict_interval(start, end)
        score = self.score_function.restrict_interval(start, end)
        return PathFunctionPair(arrival, score, float(start), float(end), metadata=dict(self.metadata or {}))

    def min_travel_time(self) -> float:
        """Minimum path travel duration over the function domain."""
        return self.arrival_function.min_minus_identity()

    def max_travel_time(self) -> float:
        """Maximum path travel duration over the function domain."""
        return self.arrival_function.max_minus_identity()

    def to_dict(self) -> dict[str, Any]:
        """Serialize to JSON-compatible metadata."""
        return {
            "arrival_function": self.arrival_function.to_dict(),
            "score_function": self.score_function.to_dict(),
            "domain_start": self.domain_start,
            "domain_end": self.domain_end,
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "PathFunctionPair":
        """Deserialize from a dictionary."""
        return cls(
            PiecewiseLinearFunction.from_dict(payload["arrival_function"]),
            PiecewiseConstantFunction.from_dict(payload["score_function"]),
            float(payload["domain_start"]),
            float(payload["domain_end"]),
            metadata=dict(payload.get("metadata") or {}),
        )
