"""Expert oracle for imitation-learning sample generation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from ril_biscope.rl.action_space import CandidateAction
from ril_biscope.rl.mask import SafeActionMask
from ril_biscope.rl.policies import HeuristicPolicy


@dataclass(slots=True)
class ExpertSample:
    """One imitation-learning sample."""

    state_vector: list[float]
    action_id: int
    action_mask: list[bool]
    query_metadata: dict[str, Any]


class ExpertOracle:
    """Deterministic ranking oracle for generating training samples."""

    def __init__(self) -> None:
        self._policy = HeuristicPolicy()

    def select(
        self,
        states: Sequence[Sequence[float]],
        mask: Sequence[bool],
        candidates: Sequence[CandidateAction],
    ) -> int:
        """Select the top-ranked valid candidate."""
        safe_mask = SafeActionMask.from_candidates(candidates, mask)
        action_id = self._policy.select_action(states, safe_mask.mask, candidates)
        safe_mask.assert_valid(action_id)
        return action_id

    def export_sample(
        self,
        states: Sequence[Sequence[float]],
        mask: Sequence[bool],
        candidates: Sequence[CandidateAction],
        *,
        query_metadata: dict[str, Any] | None = None,
    ) -> ExpertSample:
        """Export one valid expert sample."""
        action_id = self.select(states, mask, candidates)
        selected_index = next(index for index, candidate in enumerate(candidates) if candidate.action_id == action_id)
        return ExpertSample(
            state_vector=list(states[selected_index]),
            action_id=action_id,
            action_mask=list(mask),
            query_metadata=query_metadata or {},
        )
