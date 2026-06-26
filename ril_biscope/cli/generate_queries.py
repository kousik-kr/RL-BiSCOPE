"""CLI: generate_queries."""

from __future__ import annotations

import argparse

from ril_biscope.cli.common import build_queries, build_synthetic_graph, ensure_output_dir, load_project_config
from ril_biscope.graph.lower_bound import LowerBoundGraphBuilder
from ril_biscope.query.generator import QueryGenerator


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate experiment queries")
    parser.add_argument("--config", default="configs/toy.yaml")
    parser.add_argument("--output-dir", default="outputs/queries")
    args = parser.parse_args()

    config = load_project_config(args.config)
    graph = build_synthetic_graph(config)
    lower = LowerBoundGraphBuilder().build(graph)
    queries = build_queries(config, graph, lower)
    output = ensure_output_dir(args.output_dir)
    path = output / "queries.json"
    QueryGenerator.export_queries(queries, str(path))
    print(path)


if __name__ == "__main__":
    main()
