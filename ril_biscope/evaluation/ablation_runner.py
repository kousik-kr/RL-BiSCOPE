"""Ablation experiment runner."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

from ril_biscope.evaluation.experiment_runner import ExperimentRunner
from ril_biscope.graph.model import TDGraph
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery


ABLATION_CONFIGS = [
    "deterministic",
    "ril_heuristic",
    "ril_random",
    "imitation_policy_placeholder",
    "rl_finetuned_policy_placeholder",
    "no_split_function",
    "no_merge_breakpoint",
    "no_lower_bound_heuristic",
    "forward_only_scheduling",
    "backward_only_scheduling",
    "mixed_direction_scheduling",
    "fallback_disabled",
]


@dataclass(slots=True)
class AblationRunner:
    """Run controlled ablation configurations."""

    graph: TDGraph
    queries: list[IntervalCPOQuery]
    output_dir: str = "outputs/ablations"
    seed: int | None = None

    def run(self) -> dict[str, str]:
        """Run ablations and write configs."""
        output = Path(self.output_dir)
        output.mkdir(parents=True, exist_ok=True)
        with open(output / "ablation_config.json", "w", encoding="utf-8") as file_obj:
            json.dump({"configs": ABLATION_CONFIGS, "seed": self.seed}, file_obj, indent=2)
        runner = ExperimentRunner(
            self.graph,
            self.queries,
            output_dir=str(output),
            max_expansions=500,
            seed=self.seed,
        )
        return runner.run(["deterministic", "ril_heuristic", "ril_random"])
