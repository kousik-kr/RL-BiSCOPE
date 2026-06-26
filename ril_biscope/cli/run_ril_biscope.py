"""CLI: run_ril_biscope."""

from __future__ import annotations

import argparse
import json

from ril_biscope.cli.common import build_queries, build_synthetic_graph, ensure_output_dir, load_project_config
from ril_biscope.graph.lower_bound import LowerBoundGraphBuilder
from ril_biscope.rl.policies import HeuristicPolicy, RandomFeasiblePolicy
from ril_biscope.search.rl_guided import RILBiSCOPEConfig, RILBiSCOPERunner


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RL-guided BiSCOPE with a safe policy")
    parser.add_argument("--config", default="configs/toy.yaml")
    parser.add_argument("--policy", choices=["heuristic", "random"], default="heuristic")
    parser.add_argument("--output-dir", default="outputs/ril_biscope")
    args = parser.parse_args()

    config = load_project_config(args.config)
    graph = build_synthetic_graph(config)
    lower = LowerBoundGraphBuilder().build(graph)
    query = build_queries(config, graph, lower)[0]
    policy = RandomFeasiblePolicy(seed=config.get("seed", 42)) if args.policy == "random" else HeuristicPolicy()
    runner = RILBiSCOPERunner(
        graph,
        policy,
        lower_bound_graph=lower,
        config=RILBiSCOPEConfig(max_expansions=int(config.get("max_expansions", 500))),
    )
    result = runner.run(query)
    output = ensure_output_dir(args.output_dir)
    path = output / "result.json"
    with open(path, "w", encoding="utf-8") as file_obj:
        json.dump(result.to_dict(), file_obj, indent=2)
    print(path)


if __name__ == "__main__":
    main()
