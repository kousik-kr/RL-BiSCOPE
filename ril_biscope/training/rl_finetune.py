"""RL fine-tuning loop for safe masked policies."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import csv
import json
from pathlib import Path
from typing import Callable

from ril_biscope.query.interval_cpo_query import IntervalCPOQuery
from ril_biscope.rl.env import RILBiSCOPEEnv
from ril_biscope.rl.policies import Policy


@dataclass(slots=True)
class RLFineTuneConfig:
    """Configuration for simple masked policy-gradient fine-tuning."""

    num_episodes: int = 5
    learning_rate: float = 1e-4
    gamma: float = 0.99
    entropy_coefficient: float = 0.01
    value_loss_coefficient: float = 0.0
    max_steps_per_episode: int = 100
    seed: int | None = None
    output_dir: str = "outputs/rl"


class RLFineTuner:
    """Stable end-to-end fine-tuning harness.

    The default implementation runs policy-environment interaction and logs
    safety metrics. Gradient updates can be plugged in without changing the
    public contract.
    """

    def __init__(self, env_factory: Callable[[], RILBiSCOPEEnv], policy: Policy, config: RLFineTuneConfig | None = None):
        self.env_factory = env_factory
        self.policy = policy
        self.config = config or RLFineTuneConfig()

    def train(self, queries: list[IntervalCPOQuery]) -> dict[str, str]:
        """Run episodes and write logs/checkpoint metadata."""
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        rows = []

        for episode in range(self.config.num_episodes):
            query = queries[episode % len(queries)]
            env = self.env_factory()
            observation = env.reset(query)
            total_reward = 0.0
            invalid_attempts = 0

            for _ in range(self.config.max_steps_per_episode):
                if env.done():
                    break
                try:
                    action_id = self.policy.select_action(observation.states, observation.mask, observation.candidates)
                    observation, reward, done, _info = env.step(action_id)
                    total_reward += reward
                    if done:
                        break
                except Exception:
                    invalid_attempts += 1
                    break

            result = env.get_best_result()
            rows.append(
                {
                    "episode": episode,
                    "episode_return": total_reward,
                    "final_feasible_score": result.score if result.feasible else 0.0,
                    "runtime": result.runtime,
                    "expanded_labels": result.metrics.get("expanded_labels", 0),
                    "invalid_action_attempts": invalid_attempts,
                    "entropy": 0.0,
                }
            )

        log_path = output_dir / "rl_training_log.csv"
        with open(log_path, "w", newline="", encoding="utf-8") as file_obj:
            writer = csv.DictWriter(file_obj, fieldnames=list(rows[0]) if rows else ["episode"])
            writer.writeheader()
            writer.writerows(rows)

        config_path = output_dir / "config.json"
        with open(config_path, "w", encoding="utf-8") as file_obj:
            json.dump(asdict(self.config), file_obj, indent=2)

        checkpoint_path = output_dir / "checkpoint.json"
        with open(checkpoint_path, "w", encoding="utf-8") as file_obj:
            json.dump({"policy": self.policy.__class__.__name__, "episodes": len(rows)}, file_obj, indent=2)

        return {"log_path": str(log_path), "checkpoint_path": str(checkpoint_path)}
