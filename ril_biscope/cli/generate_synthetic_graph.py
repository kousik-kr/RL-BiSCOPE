"""CLI: generate_synthetic_graph."""

from __future__ import annotations

import argparse
import json

from ril_biscope.cli.common import build_synthetic_graph, ensure_output_dir, load_project_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a synthetic TD graph")
    parser.add_argument("--config", default="configs/toy.yaml")
    parser.add_argument("--output-dir", default="outputs/synthetic")
    args = parser.parse_args()

    config = load_project_config(args.config)
    graph = build_synthetic_graph(config)
    output = ensure_output_dir(args.output_dir)
    with open(output / "graph.json", "w", encoding="utf-8") as file_obj:
        json.dump(graph.to_dict(), file_obj, indent=2)
    with open(output / "stats.json", "w", encoding="utf-8") as file_obj:
        json.dump({"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges()}, file_obj, indent=2)
    print(output / "graph.json")


if __name__ == "__main__":
    main()
