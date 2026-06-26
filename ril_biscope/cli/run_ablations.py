"""CLI: run_ablations."""

from __future__ import annotations

import argparse

from ril_biscope.cli.common import build_queries, build_synthetic_graph, load_project_config
from ril_biscope.evaluation.ablation_runner import AblationRunner
from ril_biscope.graph.lower_bound import LowerBoundGraphBuilder


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ablation experiments")
    parser.add_argument("--config", default="configs/ablation.yaml")
    parser.add_argument("--output-dir", default="outputs/ablations")
    args = parser.parse_args()

    config = load_project_config(args.config)
    graph = build_synthetic_graph(config)
    lower = LowerBoundGraphBuilder().build(graph)
    queries = build_queries(config, graph, lower)
    paths = AblationRunner(graph, queries, output_dir=args.output_dir, seed=config.get("seed", 42)).run()
    print(paths)


if __name__ == "__main__":
    main()
