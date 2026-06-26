"""CLI: train_rl."""

from __future__ import annotations

import argparse

from ril_biscope.cli.common import build_queries, build_synthetic_graph, load_project_config
from ril_biscope.graph.lower_bound import LowerBoundGraphBuilder
from ril_biscope.rl.env import RILBiSCOPEEnv
from ril_biscope.rl.policies import HeuristicPolicy
from ril_biscope.training.rl_finetune import RLFineTuner, RLFineTuneConfig


def main() -> None:
    parser = argparse.ArgumentParser(description="Run safe RL fine-tuning harness")
    parser.add_argument("--config", default="configs/training.yaml")
    parser.add_argument("--output-dir", default="outputs/rl")
    args = parser.parse_args()

    config = load_project_config(args.config)
    graph = build_synthetic_graph(config)
    lower = LowerBoundGraphBuilder().build(graph)
    queries = build_queries(config, graph, lower)
    env_factory = lambda: RILBiSCOPEEnv(graph, lower_bound_graph=lower, max_steps=int(config.get("max_steps", 100)))
    tuner = RLFineTuner(env_factory, HeuristicPolicy(), RLFineTuneConfig(output_dir=args.output_dir))
    print(tuner.train(queries))


if __name__ == "__main__":
    main()
