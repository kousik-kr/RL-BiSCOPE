"""Deterministic feasibility checking."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Any

from ril_biscope.core.label import Label
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery


class PruneReason(str, Enum):
    """Deterministic prune reasons."""

    LOOP = "LOOP"
    EMPTY_INTERVAL = "EMPTY_INTERVAL"
    HALF_BUDGET_EXCEEDED = "HALF_BUDGET_EXCEEDED"
    TOTAL_BUDGET_LOWER_BOUND_EXCEEDED = "TOTAL_BUDGET_LOWER_BOUND_EXCEEDED"
    INVALID_FUNCTION = "INVALID_FUNCTION"
    NONE = "NONE"


@dataclass(frozen=True, slots=True)
class FeasibilityResult:
    """Structured deterministic feasibility decision."""

    feasible: bool
    prune_reason: PruneReason = PruneReason.NONE
    allow_one_extra_edge: bool = False
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class FeasibilityChecker:
    """Only component allowed to declare deterministic infeasibility."""

    epsilon: float = 1e-9

    def check_forward(
        self,
        label: Label,
        query: IntervalCPOQuery,
        lower_bound_remaining: float = 0.0,
    ) -> FeasibilityResult:
        """Check a forward label."""
        return self._check(label, query, lower_bound_remaining)

    def check_backward(
        self,
        label: Label,
        query: IntervalCPOQuery,
        lower_bound_remaining: float = 0.0,
    ) -> FeasibilityResult:
        """Check a backward label."""
        return self._check(label, query, lower_bound_remaining)

    def _check(
        self,
        label: Label,
        query: IntervalCPOQuery,
        lower_bound_remaining: float,
    ) -> FeasibilityResult:
        try:
            path_pair = label.path_function_pair
            if path_pair.domain_end - path_pair.domain_start <= self.epsilon:
                return FeasibilityResult(False, PruneReason.EMPTY_INTERVAL)
            path_pair.arrival_function.validate_fifo()
        except Exception as exc:  # noqa: BLE001 - the result must be structured.
            return FeasibilityResult(False, PruneReason.INVALID_FUNCTION, details={"error": str(exc)})

        if len(set(label.path_trace)) != len(label.path_trace):
            return FeasibilityResult(False, PruneReason.LOOP)

        consumed_min = label.consumed_budget_min
        if consumed_min is None:
            consumed_min = path_pair.min_travel_time()

        if math.isinf(lower_bound_remaining):
            return FeasibilityResult(
                False,
                PruneReason.TOTAL_BUDGET_LOWER_BOUND_EXCEEDED,
                details={"remaining_lower_bound": lower_bound_remaining},
            )

        total_lower_bound = consumed_min + max(0.0, float(lower_bound_remaining))
        if total_lower_bound > float(query.budget) + self.epsilon:
            return FeasibilityResult(
                False,
                PruneReason.TOTAL_BUDGET_LOWER_BOUND_EXCEEDED,
                details={"total_lower_bound": total_lower_bound, "budget": query.budget},
            )

        half_budget = float(query.budget) / 2.0
        if consumed_min > half_budget + self.epsilon:
            if label.extra_edge_used:
                return FeasibilityResult(
                    False,
                    PruneReason.HALF_BUDGET_EXCEEDED,
                    details={"consumed_min": consumed_min, "half_budget": half_budget},
                )
            return FeasibilityResult(
                True,
                PruneReason.NONE,
                allow_one_extra_edge=True,
                details={"consumed_min": consumed_min, "half_budget": half_budget},
            )

        return FeasibilityResult(True, PruneReason.NONE)
