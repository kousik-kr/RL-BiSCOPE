"""Safe RL action space for candidate expansion scheduling."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Sequence

from ril_biscope.core.direction import Direction
from ril_biscope.core.label import Label


class RLActionMode(str, Enum):
    """Supported candidate scheduling modes."""

    FORWARD_ONLY = "FORWARD_ONLY"
    BACKWARD_ONLY = "BACKWARD_ONLY"
    MIXED_DIRECTION = "MIXED_DIRECTION"


@dataclass(frozen=True, slots=True)
class CandidateAction:
    """Reference to one deterministic feasible candidate label."""

    action_id: int
    label_id: Any
    direction: Direction
    current_node_id: Any
    candidate_index: int
    label: Label | None = None
    metadata: dict[str, Any] | None = None


class RLActionSpace:
    """Map action ids to deterministic candidate actions."""

    def __init__(
        self,
        candidates: Sequence[CandidateAction],
        *,
        mode: RLActionMode = RLActionMode.MIXED_DIRECTION,
    ) -> None:
        self.mode = mode
        self._candidates = [
            candidate
            for candidate in candidates
            if mode == RLActionMode.MIXED_DIRECTION
            or (mode == RLActionMode.FORWARD_ONLY and candidate.direction == Direction.FORWARD)
            or (mode == RLActionMode.BACKWARD_ONLY and candidate.direction == Direction.BACKWARD)
        ]
        self._by_id = {candidate.action_id: candidate for candidate in self._candidates}
        if len(self._by_id) != len(self._candidates):
            raise ValueError("candidate action ids must be unique")

    @property
    def candidates(self) -> list[CandidateAction]:
        """Return candidate actions."""
        return list(self._candidates)

    def get(self, action_id: int) -> CandidateAction:
        """Return an action by id or raise a clear error."""
        try:
            return self._by_id[int(action_id)]
        except KeyError as exc:
            raise ValueError(f"invalid action_id: {action_id}") from exc

    def mask(self) -> list[bool]:
        """Return a full-true mask for current action space."""
        return [True] * len(self._candidates)

    def __len__(self) -> int:
        return len(self._candidates)
