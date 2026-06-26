"""Immutable interval TD-CPO query object."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from typing import Any


@dataclass(frozen=True, slots=True)
class IntervalCPOQuery:
    """Input query for interval time-dependent constrained path optimization.

    `budget` defaults to `fastest_path_travel_time + overhead`. Departure
    interval endpoints are inclusive and use the same unit as graph functions.
    """

    source_id: Any
    destination_id: Any
    t_dep_start: float
    t_dep_end: float
    fastest_path_travel_time: float
    overhead: float
    budget: float | None = None
    runtime_cap_seconds: float = 10.0
    score_density: float | None = None
    seed: int | None = None
    query_id: str | None = None

    def __post_init__(self) -> None:
        if self.source_id is None:
            raise ValueError("source_id must not be null")
        if self.destination_id is None:
            raise ValueError("destination_id must not be null")
        if self.t_dep_start > self.t_dep_end:
            raise ValueError("t_dep_start must be <= t_dep_end")
        if self.fastest_path_travel_time < 0:
            raise ValueError("fastest_path_travel_time must be >= 0")
        if self.overhead < 0:
            raise ValueError("overhead must be >= 0")
        computed_budget = (
            self.fastest_path_travel_time + self.overhead
            if self.budget is None
            else float(self.budget)
        )
        if computed_budget < 0:
            raise ValueError("budget must be >= 0")
        if computed_budget < self.fastest_path_travel_time:
            raise ValueError("budget must be >= fastest_path_travel_time")
        if self.runtime_cap_seconds <= 0:
            raise ValueError("runtime_cap_seconds must be > 0")
        if self.score_density is not None and not (0.0 <= self.score_density <= 1.0):
            raise ValueError("score_density must be in [0, 1] when supplied")
        object.__setattr__(self, "budget", computed_budget)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a plain JSON-compatible dictionary."""
        return asdict(self)

    def to_json(self, *, indent: int | None = None) -> str:
        """Serialize to JSON."""
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "IntervalCPOQuery":
        """Deserialize from a dictionary."""
        return cls(**payload)

    @classmethod
    def from_json(cls, payload: str) -> "IntervalCPOQuery":
        """Deserialize from JSON."""
        return cls.from_dict(json.loads(payload))


def load_queries_json(path: str) -> list[IntervalCPOQuery]:
    """Load a list of queries from a JSON file."""
    with open(path, "r", encoding="utf-8") as file_obj:
        payload = json.load(file_obj)
    if isinstance(payload, dict) and "queries" in payload:
        payload = payload["queries"]
    if not isinstance(payload, list):
        raise ValueError("query JSON must contain a list or {'queries': [...]}")
    return [IntervalCPOQuery.from_dict(item) for item in payload]


def save_queries_json(queries: list[IntervalCPOQuery], path: str) -> None:
    """Write queries to a JSON file."""
    with open(path, "w", encoding="utf-8") as file_obj:
        json.dump({"queries": [query.to_dict() for query in queries]}, file_obj, indent=2)
