"""Static Dijkstra heuristics over lower-bound graphs."""

from __future__ import annotations

import heapq
import math
from typing import Any

from ril_biscope.graph.lower_bound import LowerBoundGraph


def dijkstra_shortest_paths(
    lower_bound_graph: LowerBoundGraph,
    source: Any,
    *,
    reverse: bool = False,
) -> dict[Any, float]:
    """Compute single-source shortest paths.

    `reverse=True` traverses incoming edges, which is useful for distances to a
    fixed destination.
    """
    distances = {node_id: math.inf for node_id in lower_bound_graph.nodes}
    if source not in lower_bound_graph.nodes:
        distances[source] = 0.0
        return distances

    distances[source] = 0.0
    heap: list[tuple[float, Any]] = [(0.0, source)]

    while heap:
        current_distance, node_id = heapq.heappop(heap)
        if current_distance > distances.get(node_id, math.inf):
            continue
        edges = (
            lower_bound_graph.incoming_edges(node_id)
            if reverse
            else lower_bound_graph.outgoing_edges(node_id)
        )
        for edge in edges:
            neighbor = edge.source_id if reverse else edge.target_id
            candidate = current_distance + edge.weight
            if candidate < distances.get(neighbor, math.inf):
                distances[neighbor] = candidate
                heapq.heappush(heap, (candidate, neighbor))
    return distances


def compute_forward_heuristic_to_destination(
    lower_bound_graph: LowerBoundGraph,
    destination: Any,
) -> dict[Any, float]:
    """Return `h_f(v)`: lower-bound travel time from v to destination."""
    return dijkstra_shortest_paths(lower_bound_graph, destination, reverse=True)


def compute_backward_heuristic_from_source(
    lower_bound_graph: LowerBoundGraph,
    source: Any,
) -> dict[Any, float]:
    """Return `h_b(v)`: lower-bound travel time from source to v."""
    return dijkstra_shortest_paths(lower_bound_graph, source, reverse=False)
