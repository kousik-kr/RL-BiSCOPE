"""Baseline logging and deterministic search metrics."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import csv
import json
import time
from typing import Any

from ril_biscope.search.expansion import ExpansionStats


@dataclass(slots=True)
class SearchMetrics:
    """Per-query metrics used by deterministic and RL-guided runners."""

    generated_labels: int = 0
    expanded_labels: int = 0
    accepted_labels: int = 0
    pruned_labels_by_reason: dict[str, int] = field(default_factory=dict)
    forward_labels: int = 0
    backward_labels: int = 0
    intersection_count: int = 0
    path_retrieval_pairs_checked: int = 0
    best_score_over_time: list[dict[str, float]] = field(default_factory=list)
    runtime: float = 0.0
    memory_estimate: int = 0
    split_intervals_created: int = 0
    breakpoints_before_merge: int = 0
    breakpoints_after_merge: int = 0
    max_delta_from_merge: float = 0.0
    mean_delta_from_merge: float = 0.0
    invalid_action_attempts: int = 0
    used_fallback: bool = False
    fallback_reason: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def record_expansion(self, stats: ExpansionStats) -> None:
        """Update metrics from expansion stats."""
        self.generated_labels += stats.generated_count
        self.accepted_labels += stats.accepted_count
        self.split_intervals_created += stats.accepted_count
        for reason, count in stats.pruned_count_by_reason.items():
            self.pruned_labels_by_reason[reason] = self.pruned_labels_by_reason.get(reason, 0) + count
        self.max_delta_from_merge = max(self.max_delta_from_merge, stats.merge_max_delta)

    def record_best_score(self, score: float, start_time: float | None = None) -> None:
        """Append a best-score event."""
        elapsed = 0.0 if start_time is None else time.perf_counter() - start_time
        self.best_score_over_time.append({"elapsed": elapsed, "score": float(score)})

    def to_dict(self) -> dict[str, Any]:
        """Serialize metrics."""
        return asdict(self)

    def export_json(self, path: str) -> None:
        """Export per-query metrics as JSON."""
        with open(path, "w", encoding="utf-8") as file_obj:
            json.dump(self.to_dict(), file_obj, indent=2, sort_keys=True)

    def export_csv_summary(self, path: str, *, query_id: str | None = None, algorithm: str | None = None) -> None:
        """Export a one-row CSV summary."""
        row = {
            "query_id": query_id or "",
            "algorithm": algorithm or "",
            "generated_labels": self.generated_labels,
            "expanded_labels": self.expanded_labels,
            "accepted_labels": self.accepted_labels,
            "runtime": self.runtime,
            "forward_labels": self.forward_labels,
            "backward_labels": self.backward_labels,
            "intersection_count": self.intersection_count,
            "path_retrieval_pairs_checked": self.path_retrieval_pairs_checked,
            "memory_estimate": self.memory_estimate,
            "max_delta_from_merge": self.max_delta_from_merge,
            "used_fallback": self.used_fallback,
            "fallback_reason": self.fallback_reason or "",
        }
        with open(path, "w", newline="", encoding="utf-8") as file_obj:
            writer = csv.DictWriter(file_obj, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)
