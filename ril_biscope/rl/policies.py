"""Policy interface and simple safe policies."""

from __future__ import annotations

from abc import ABC, abstractmethod
import random
from typing import Sequence

from ril_biscope.rl.action_space import CandidateAction


class Policy(ABC):
    """Interface for expansion-scheduling policies."""

    @abstractmethod
    def select_action(
        self,
        state: Sequence[Sequence[float]],
        mask: Sequence[bool],
        candidates: Sequence[CandidateAction],
    ) -> int:
        """Return a valid action id."""

    def rank_candidates(
        self,
        states: Sequence[Sequence[float]],
        masks: Sequence[bool],
        candidates: Sequence[CandidateAction],
    ) -> list[int]:
        """Rank valid action ids."""
        valid = [candidate.action_id for candidate, flag in zip(candidates, masks) if flag]
        return valid


class RandomFeasiblePolicy(Policy):
    """Uniform random policy over valid masked actions."""

    def __init__(self, seed: int | None = None):
        self._rng = random.Random(seed)

    def select_action(
        self,
        state: Sequence[Sequence[float]],
        mask: Sequence[bool],
        candidates: Sequence[CandidateAction],
    ) -> int:
        valid = [candidate.action_id for candidate, flag in zip(candidates, mask) if flag]
        if not valid:
            raise ValueError("RandomFeasiblePolicy received an all-masked action set")
        return self._rng.choice(valid)


class HeuristicPolicy(Policy):
    """Deterministic expert-oracle-style ranking policy."""

    def select_action(
        self,
        state: Sequence[Sequence[float]],
        mask: Sequence[bool],
        candidates: Sequence[CandidateAction],
    ) -> int:
        ranked = self.rank_candidates(state, mask, candidates)
        if not ranked:
            raise ValueError("HeuristicPolicy received an all-masked action set")
        return ranked[0]

    def rank_candidates(
        self,
        states: Sequence[Sequence[float]],
        masks: Sequence[bool],
        candidates: Sequence[CandidateAction],
    ) -> list[int]:
        scored: list[tuple[tuple[float, ...], int]] = []
        for vector, flag, candidate in zip(states, masks, candidates):
            if not flag:
                continue
            score_mean = vector[12] if len(vector) > 12 else 0.0
            total_slack = vector[5] if len(vector) > 5 else 0.0
            remaining_lb = vector[6] + vector[7] if len(vector) > 7 else 0.0
            breakpoints = vector[9] + vector[10] if len(vector) > 10 else 0.0
            opposite = vector[17] if len(vector) > 17 else 0.0
            depth = vector[1] if len(vector) > 1 else 0.0
            key = (-score_mean, -total_slack, remaining_lb, breakpoints, -opposite, depth, candidate.action_id)
            scored.append((key, candidate.action_id))
        return [action_id for _, action_id in sorted(scored)]


class NeuralPolicyStub(Policy):
    """Stable placeholder for future neural policies."""

    def select_action(
        self,
        state: Sequence[Sequence[float]],
        mask: Sequence[bool],
        candidates: Sequence[CandidateAction],
    ) -> int:
        raise NotImplementedError("NeuralPolicyStub does not implement inference; use NeuralCandidatePolicy")

    def train(self, *args, **kwargs) -> None:
        """Training-specific placeholder."""
        raise NotImplementedError("NeuralPolicyStub cannot be trained")
