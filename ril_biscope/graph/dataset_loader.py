"""Dataset conversion utilities for generated road-network files."""

from __future__ import annotations

from dataclasses import dataclass
import csv
import gzip
import json
from pathlib import Path
from typing import Any

from ril_biscope.functions.piecewise_constant import PiecewiseConstantFunction
from ril_biscope.functions.piecewise_linear import PiecewiseLinearFunction
from ril_biscope.graph.model import TDEdge, TDGraph, TDNode


@dataclass(slots=True)
class DatasetLoader:
    """Load generated TD road-network datasets.

    The bundled input data uses:
    - `nodes.csv.gz`: `node_id,x,y`
    - `travel_time_functions.jsonl.gz`: `travel_time_breakpoints`
    - `score_functions.jsonl.gz`: optional score intervals per selected arc
    """

    data_dir: str | Path = "data/raw"

    def graph_statistics(self) -> dict[str, Any]:
        """Return cheap statistics from the manifest when available."""
        data_dir = Path(self.data_dir)
        manifest_path = data_dir / "manifest.json"
        if manifest_path.exists():
            with open(manifest_path, "r", encoding="utf-8") as file_obj:
                manifest = json.load(file_obj)
            return {
                "num_nodes": manifest.get("num_nodes"),
                "num_edges": manifest.get("num_arcs"),
                "score_density": manifest.get("score_edge_fraction"),
                "temporal_domain": [0, 1440],
                "manifest": manifest,
            }

        nodes = _count_gzip_csv_rows(data_dir / "nodes.csv.gz")
        edges = _count_gzip_csv_rows(data_dir / "edges_static.csv.gz")
        return {"num_nodes": nodes, "num_edges": edges, "temporal_domain": [0, 1440]}

    def load_generated_dataset(
        self,
        *,
        max_edges: int | None = None,
        include_scores: bool = True,
    ) -> TDGraph:
        """Load a generated TDGraph.

        `max_edges` is useful for local experiments and CI. Full loading is
        supported but can require substantial memory for the bundled NY graph.
        """
        data_dir = Path(self.data_dir)
        score_by_arc = self._load_scores() if include_scores else {}

        graph = TDGraph()
        needed_node_ids: set[int] = set()
        loaded_edges = 0

        with gzip.open(data_dir / "travel_time_functions.jsonl.gz", "rt", encoding="utf-8") as file_obj:
            for line in file_obj:
                if max_edges is not None and loaded_edges >= max_edges:
                    break
                if not line.strip():
                    continue
                payload = json.loads(line)
                arc_id = payload["arc_id"]
                source = payload["u"]
                target = payload["v"]
                needed_node_ids.add(source)
                needed_node_ids.add(target)

                arrival_breakpoints = [
                    (float(time), float(time) + float(travel_time))
                    for time, travel_time in payload["travel_time_breakpoints"]
                ]
                arrival_function = PiecewiseLinearFunction(arrival_breakpoints)
                score_intervals = score_by_arc.get(arc_id)
                if score_intervals is None:
                    domain = (arrival_function.domain_start, arrival_function.domain_end)
                    score_function = PiecewiseConstantFunction.constant(0.0, *domain)
                else:
                    score_function = PiecewiseConstantFunction(score_intervals, default_value=0.0, domain=(0.0, 1440.0))

                graph.add_edge(
                    TDEdge(
                        edge_id=arc_id,
                        source_id=source,
                        target_id=target,
                        arrival_function=arrival_function,
                        score_function=score_function,
                        distance=payload.get("distance"),
                        metadata={"base_travel_time": payload.get("base_travel_time")},
                    )
                )
                loaded_edges += 1

        self._load_node_coordinates(graph, needed_node_ids)
        return graph

    def _load_scores(self) -> dict[int, list[tuple[float, float, float]]]:
        data_dir = Path(self.data_dir)
        path = data_dir / "score_functions.jsonl.gz"
        if not path.exists():
            return {}
        scores: dict[int, list[tuple[float, float, float]]] = {}
        with gzip.open(path, "rt", encoding="utf-8") as file_obj:
            for line in file_obj:
                if not line.strip():
                    continue
                payload = json.loads(line)
                scores[int(payload["arc_id"])] = [
                    (float(start), float(end), float(score))
                    for start, end, score in payload.get("score_intervals", [])
                ]
        return scores

    def _load_node_coordinates(self, graph: TDGraph, needed_node_ids: set[int]) -> None:
        path = Path(self.data_dir) / "nodes.csv.gz"
        if not path.exists():
            return
        with gzip.open(path, "rt", encoding="utf-8") as file_obj:
            reader = csv.DictReader(file_obj)
            for row in reader:
                node_id = int(row["node_id"])
                if node_id not in needed_node_ids:
                    continue
                graph.add_node(
                    TDNode(
                        node_id=node_id,
                        latitude=float(row["y"]),
                        longitude=float(row["x"]),
                        metadata={"raw_x": row["x"], "raw_y": row["y"]},
                    )
                )


def _count_gzip_csv_rows(path: Path) -> int:
    if not path.exists():
        return 0
    with gzip.open(path, "rt", encoding="utf-8") as file_obj:
        reader = csv.reader(file_obj)
        next(reader, None)
        return sum(1 for _ in reader)
