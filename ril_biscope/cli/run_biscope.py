"""CLI: run_biscope."""

from __future__ import annotations

import argparse
import json

from ril_biscope.cli.common import build_queries, build_synthetic_graph, ensure_output_dir, load_project_config
from ril_biscope.graph.lower_bound import LowerBoundGraphBuilder
from ril_biscope.search.deterministic import BiSCOPEConfig, DeterministicBiSCOPE


def main() -> None:
    parser = argparse.ArgumentParser(description="Run deterministic BiSCOPE on a toy/synthetic config")
    parser.add_argument("--config", default="configs/toy.yaml")
    parser.add_argument("--output-dir", default="outputs/biscope")
    args = parser.parse_args()

    config = load_project_config(args.config)
    graph = build_synthetic_graph(config)
    lower = LowerBoundGraphBuilder().build(graph)
    query = build_queries(config, graph, lower)[0]
    runner = DeterministicBiSCOPE(
        graph,
        lower_bound_graph=lower,
        config=BiSCOPEConfig(max_expansions=int(config.get("max_expansions", 500))),
    )
    result = runner.run(query)
    output = ensure_output_dir(args.output_dir)
    path = output / "result.json"
    with open(path, "w", encoding="utf-8") as file_obj:
        json.dump(result.to_dict(), file_obj, indent=2)
    print(path)


if __name__ == "__main__":
    main()
