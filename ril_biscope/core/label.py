"""Immutable labels carried by forward and backward BiSCOPE exploration."""

from __future__ import annotations

from dataclasses import dataclass
import itertools
from typing import Any

from ril_biscope.core.direction import Direction
from ril_biscope.functions.path_function_pair import PathFunctionPair


class LabelIdGenerator:
    """Deterministic label-id generator."""

    def __init__(self, prefix: str = "L", start: int = 0):
        self.prefix = prefix
        self._counter = itertools.count(start)

    def next(self) -> str:
        """Return the next deterministic label id."""
        return f"{self.prefix}{next(self._counter)}"


@dataclass(frozen=True, slots=True)
class Label:
    """Immutable partial path label.

    The label stores path state only. It does not decide whether it should be
    pruned; deterministic feasibility checkers perform that decision.
    """

    label_id: Any
    current_node_id: Any
    direction: Direction
    path_function_pair: PathFunctionPair
    path_trace: tuple[Any, ...]
    depth: int = 0
    consumed_budget_min: float = 0.0
    consumed_budget_max: float | None = None
    feasible_intervals: tuple[tuple[float, float], ...] | None = None
    accumulated_score_summary: dict[str, float] | None = None
    extra_edge_used: bool = False
    metadata: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "direction", Direction.from_value(self.direction))
        if not self.path_trace:
            raise ValueError("path_trace must not be empty")
        if self.current_node_id not in self.path_trace:
            raise ValueError("current_node_id must be present in path_trace")

    @classmethod
    def initial(
        cls,
        *,
        label_id: Any,
        node_id: Any,
        direction: Direction,
        path_function_pair: PathFunctionPair,
    ) -> "Label":
        """Create an initial source or destination label."""
        return cls(
            label_id=label_id,
            current_node_id=node_id,
            direction=direction,
            path_function_pair=path_function_pair,
            path_trace=(node_id,),
            depth=0,
            consumed_budget_min=0.0,
            consumed_budget_max=0.0,
            feasible_intervals=((path_function_pair.domain_start, path_function_pair.domain_end),),
            accumulated_score_summary={
                "mean": path_function_pair.score_function.mean_value(),
                "max": path_function_pair.score_function.max_value(),
            },
        )

    def contains_node(self, node_id: Any) -> bool:
        """Return True if the trace already contains `node_id`."""
        return node_id in self.path_trace

    def extend_trace(
        self,
        next_node_id: Any,
        *,
        label_id: Any | None = None,
        path_function_pair: PathFunctionPair | None = None,
        extra_edge_used: bool | None = None,
        consumed_budget_min: float | None = None,
        consumed_budget_max: float | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> "Label":
        """Return a new label with an extended trace."""
        if self.direction == Direction.FORWARD:
            trace = (*self.path_trace, next_node_id)
        else:
            trace = (next_node_id, *self.path_trace)
        pair = path_function_pair or self.path_function_pair
        return Label(
            label_id=label_id if label_id is not None else f"{self.label_id}->{next_node_id}",
            current_node_id=next_node_id,
            direction=self.direction,
            path_function_pair=pair,
            path_trace=trace,
            depth=self.depth + 1,
            consumed_budget_min=(
                pair.min_travel_time() if consumed_budget_min is None else float(consumed_budget_min)
            ),
            consumed_budget_max=(
                pair.max_travel_time() if consumed_budget_max is None else float(consumed_budget_max)
            ),
            feasible_intervals=((pair.domain_start, pair.domain_end),),
            accumulated_score_summary={"mean": pair.score_function.mean_value(), "max": pair.score_function.max_value()},
            extra_edge_used=self.extra_edge_used if extra_edge_used is None else bool(extra_edge_used),
            metadata={**(self.metadata or {}), **(metadata or {})},
        )

    def reconstruct_node_sequence(self) -> tuple[Any, ...]:
        """Return the ordered node sequence from source-side to destination-side."""
        return self.path_trace

    def serialize_metadata(self) -> dict[str, Any]:
        """Serialize minimal label metadata for logs."""
        return {
            "label_id": self.label_id,
            "current_node_id": self.current_node_id,
            "direction": self.direction.value,
            "path_trace": list(self.path_trace),
            "depth": self.depth,
            "consumed_budget_min": self.consumed_budget_min,
            "consumed_budget_max": self.consumed_budget_max,
            "extra_edge_used": self.extra_edge_used,
            "metadata": self.metadata or {},
        }
