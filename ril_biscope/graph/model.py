"""Directed time-dependent graph data model."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Iterable

from ril_biscope.functions.piecewise_constant import PiecewiseConstantFunction
from ril_biscope.functions.piecewise_linear import PiecewiseLinearFunction


@dataclass(slots=True)
class TDNode:
    """Road-network node."""

    node_id: Any
    latitude: float | None = None
    longitude: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the node."""
        return {
            "node_id": self.node_id,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "TDNode":
        """Deserialize a node."""
        return cls(
            node_id=payload["node_id"],
            latitude=payload.get("latitude"),
            longitude=payload.get("longitude"),
            metadata=dict(payload.get("metadata") or {}),
        )


@dataclass(slots=True)
class TDEdge:
    """Directed time-dependent edge."""

    edge_id: Any
    source_id: Any
    target_id: Any
    arrival_function: PiecewiseLinearFunction
    score_function: PiecewiseConstantFunction
    distance: float | None = None
    static_lower_bound_weight: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def travel_time_lower_bound(self) -> float:
        """Minimum possible travel time on the edge."""
        if self.static_lower_bound_weight is not None:
            return float(self.static_lower_bound_weight)
        return self.arrival_function.min_minus_identity()

    def to_dict(self) -> dict[str, Any]:
        """Serialize the edge."""
        return {
            "edge_id": self.edge_id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "arrival_function": self.arrival_function.to_dict(),
            "score_function": self.score_function.to_dict(),
            "distance": self.distance,
            "static_lower_bound_weight": self.static_lower_bound_weight,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "TDEdge":
        """Deserialize an edge."""
        return cls(
            edge_id=payload["edge_id"],
            source_id=payload["source_id"],
            target_id=payload["target_id"],
            arrival_function=PiecewiseLinearFunction.from_dict(payload["arrival_function"]),
            score_function=PiecewiseConstantFunction.from_dict(payload["score_function"]),
            distance=payload.get("distance"),
            static_lower_bound_weight=payload.get("static_lower_bound_weight"),
            metadata=dict(payload.get("metadata") or {}),
        )


class TDGraph:
    """Directed graph storing time-dependent functions only."""

    def __init__(self) -> None:
        self._nodes: dict[Any, TDNode] = {}
        self._edges: dict[Any, TDEdge] = {}
        self._outgoing: dict[Any, list[Any]] = defaultdict(list)
        self._incoming: dict[Any, list[Any]] = defaultdict(list)

    def add_node(self, node: TDNode) -> None:
        """Add or update a node."""
        existing = self._nodes.get(node.node_id)
        if existing is None:
            self._nodes[node.node_id] = node
            return
        if node.latitude is not None:
            existing.latitude = node.latitude
        if node.longitude is not None:
            existing.longitude = node.longitude
        existing.metadata.update(node.metadata)

    def add_edge(self, edge: TDEdge) -> None:
        """Add a directed edge."""
        if edge.edge_id in self._edges:
            raise ValueError(f"duplicate edge_id: {edge.edge_id!r}")
        if edge.source_id not in self._nodes:
            self.add_node(TDNode(edge.source_id))
        if edge.target_id not in self._nodes:
            self.add_node(TDNode(edge.target_id))
        self._edges[edge.edge_id] = edge
        self._outgoing[edge.source_id].append(edge.edge_id)
        self._incoming[edge.target_id].append(edge.edge_id)

    def get_node(self, node_id: Any) -> TDNode:
        """Return a node by id."""
        try:
            return self._nodes[node_id]
        except KeyError as exc:
            raise KeyError(f"unknown node_id: {node_id!r}") from exc

    def get_edge(self, edge_id: Any) -> TDEdge:
        """Return an edge by id."""
        try:
            return self._edges[edge_id]
        except KeyError as exc:
            raise KeyError(f"unknown edge_id: {edge_id!r}") from exc

    def outgoing_edges(self, node_id: Any) -> list[TDEdge]:
        """Return directed outgoing edges from a node."""
        return [self._edges[edge_id] for edge_id in self._outgoing.get(node_id, [])]

    def incoming_edges(self, node_id: Any) -> list[TDEdge]:
        """Return directed incoming edges to a node."""
        return [self._edges[edge_id] for edge_id in self._incoming.get(node_id, [])]

    def nodes(self) -> Iterable[TDNode]:
        """Iterate nodes."""
        return self._nodes.values()

    def edges(self) -> Iterable[TDEdge]:
        """Iterate edges."""
        return self._edges.values()

    def node_ids(self) -> list[Any]:
        """Return all node ids."""
        return list(self._nodes.keys())

    def edge_ids(self) -> list[Any]:
        """Return all edge ids."""
        return list(self._edges.keys())

    def number_of_nodes(self) -> int:
        """Return node count."""
        return len(self._nodes)

    def number_of_edges(self) -> int:
        """Return edge count."""
        return len(self._edges)

    def out_degree(self, node_id: Any) -> int:
        """Return out-degree."""
        return len(self._outgoing.get(node_id, []))

    def in_degree(self, node_id: Any) -> int:
        """Return in-degree."""
        return len(self._incoming.get(node_id, []))

    def to_dict(self) -> dict[str, Any]:
        """Serialize graph for small fixtures."""
        return {
            "nodes": [node.to_dict() for node in self.nodes()],
            "edges": [edge.to_dict() for edge in self.edges()],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "TDGraph":
        """Deserialize graph from a small fixture dictionary."""
        graph = cls()
        for node_payload in payload.get("nodes", []):
            graph.add_node(TDNode.from_dict(node_payload))
        for edge_payload in payload.get("edges", []):
            graph.add_edge(TDEdge.from_dict(edge_payload))
        return graph
