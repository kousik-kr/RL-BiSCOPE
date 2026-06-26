"""Safe action mask boundary."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from ril_biscope.rl.action_space import CandidateAction


@dataclass(frozen=True, slots=True)
class SafeActionMask:
    """Boolean mask exposing only deterministically feasible actions."""

    mask: tuple[bool, ...]
    valid_action_ids: tuple[int, ...]

    @classmethod
    def from_candidates(
        cls,
        candidates: Sequence[CandidateAction],
        feasibility_flags: Sequence[bool],
    ) -> "SafeActionMask":
        """Build a mask from deterministic feasibility flags."""
        if len(candidates) != len(feasibility_flags):
            raise ValueError("candidates and feasibility_flags must have the same length")
        mask = tuple(bool(flag) for flag in feasibility_flags)
        valid_action_ids = tuple(
            candidate.action_id for candidate, flag in zip(candidates, mask) if flag
        )
        return cls(mask, valid_action_ids)

    def assert_valid(self, action_id: int) -> None:
        """Raise if `action_id` is masked out."""
        if action_id not in self.valid_action_ids:
            raise ValueError(f"action_id {action_id} is not valid under SafeActionMask")
