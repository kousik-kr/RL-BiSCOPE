"""Static lower-bound graph construction."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable

from ril_biscope.graph.model import TDGraph


@dataclass(frozen=True, slots=True)
class StaticEdge:
    """Static directed edge with an admissible lower-bound weight."""

    edge_id: Any
    source_id: Any
    target_id: Any
    weight: float


class LowerBoundGraph:
    """Static graph with the same topology as a TDGraph."""

    def __init__(self) -> None:
        self.nodes: set[Any] = set()
        self.edges: dict[Any, StaticEdge] = {}
        self._outgoing: dict[Any, list[Any]] = defaultdict(list)
        self._incoming: dict[Any, list[Any]] = defaultdict(list)

    def add_node(self, node_id: Any) -> None:
        """Add a node id."""
        self.nodes.add(node_id)

    def add_edge(self, edge: StaticEdge) -> None:
        """Add a lower-bound edge."""
        if edge.edge_id in self.edges:
            raise ValueError(f"duplicate lower-bound edge_id: {edge.edge_id!r}")
        self.nodes.add(edge.source_id)
        self.nodes.add(edge.target_id)
        self.edges[edge.edge_id] = edge
        self._outgoing[edge.source_id].append(edge.edge_id)
        self._incoming[edge.target_id].append(edge.edge_id)

    def outgoing_edges(self, node_id: Any) -> list[StaticEdge]:
        """Return outgoing static edges."""
        return [self.edges[edge_id] for edge_id in self._outgoing.get(node_id, [])]

    def incoming_edges(self, node_id: Any) -> list[StaticEdge]:
        """Return incoming static edges."""
        return [self.edges[edge_id] for edge_id in self._incoming.get(node_id, [])]

    def number_of_nodes(self) -> int:
        """Return node count."""
        return len(self.nodes)

    def number_of_edges(self) -> int:
        """Return edge count."""
        return len(self.edges)


@dataclass(slots=True)
class LowerBoundGraphBuilder:
    """Build admissible lower-bound graph `G_L`."""

    sampling_resolution: int | None = None

    def build(self, graph: TDGraph) -> LowerBoundGraph:
        """Build `G_L` by taking `min_t Gamma_e(t) - t` for each edge."""
        lower_bound = LowerBoundGraph()
        for node in graph.nodes():
            lower_bound.add_node(node.node_id)
        samples = int(self.sampling_resolution or 0)
        for edge in graph.edges():
            weight = max(0.0, edge.arrival_function.min_minus_identity(samples_per_segment=samples))
            edge.static_lower_bound_weight = weight
            lower_bound.add_edge(
                StaticEdge(edge.edge_id, edge.source_id, edge.target_id, weight)
            )
        return lower_bound
