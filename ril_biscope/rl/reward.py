"""RL reward function for safe expansion scheduling."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RewardConfig:
    """Configurable coefficients for reward components."""

    improvement_coefficient: float = 1.0
    expansion_cost_coefficient: float = 0.01
    runtime_cost_coefficient: float = 0.0
    breakpoint_cost_coefficient: float = 0.001
    terminal_score_coefficient: float = 1.0
    infeasible_terminal_penalty: float = 100.0


@dataclass(slots=True)
class RewardFunction:
    """Deterministic reward calculator; it does not alter search behavior."""

    config: RewardConfig = RewardConfig()

    def compute(
        self,
        *,
        previous_best_score: float,
        new_best_score: float,
        expansion_cost: float = 1.0,
        runtime_elapsed: float = 0.0,
        number_of_breakpoints_processed: int = 0,
        terminal: bool = False,
        final_feasibility: bool = False,
    ) -> float:
        """Compute scalar reward."""
        improvement = max(0.0, new_best_score - previous_best_score)
        reward = self.config.improvement_coefficient * improvement
        reward -= self.config.expansion_cost_coefficient * expansion_cost
        reward -= self.config.runtime_cost_coefficient * runtime_elapsed
        reward -= self.config.breakpoint_cost_coefficient * number_of_breakpoints_processed
        if terminal:
            if final_feasibility:
                reward += self.config.terminal_score_coefficient * max(0.0, new_best_score)
            else:
                reward -= self.config.infeasible_terminal_penalty
        return reward
