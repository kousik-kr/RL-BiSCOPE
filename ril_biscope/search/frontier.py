"""Thread-safe shared bidirectional frontier state."""

from __future__ import annotations

from collections import defaultdict
import threading
from typing import Any

from ril_biscope.core.label import Label


class SharedFrontierState:
    """Thread-safe storage for Q_f, Q_b, and intersection nodes."""

    def __init__(self) -> None:
        self._forward: dict[Any, list[Label]] = defaultdict(list)
        self._backward: dict[Any, list[Label]] = defaultdict(list)
        self._intersections: set[Any] = set()
        self._lock = threading.RLock()

    def add_forward_label(self, node_id: Any, label: Label) -> None:
        """Add a forward label and update intersections."""
        with self._lock:
            self._forward[node_id].append(label)
            if self._backward.get(node_id):
                self._intersections.add(node_id)

    def add_backward_label(self, node_id: Any, label: Label) -> None:
        """Add a backward label and update intersections."""
        with self._lock:
            self._backward[node_id].append(label)
            if self._forward.get(node_id):
                self._intersections.add(node_id)

    def get_forward_labels(self, node_id: Any) -> list[Label]:
        """Return a snapshot of forward labels at node."""
        with self._lock:
            return list(self._forward.get(node_id, []))

    def get_backward_labels(self, node_id: Any) -> list[Label]:
        """Return a snapshot of backward labels at node."""
        with self._lock:
            return list(self._backward.get(node_id, []))

    def get_intersection_nodes(self) -> set[Any]:
        """Return a snapshot of intersection nodes."""
        with self._lock:
            return set(self._intersections)

    def has_intersection(self, node_id: Any) -> bool:
        """Return True when both frontiers have reached node."""
        with self._lock:
            return node_id in self._intersections

    def forward_size(self) -> int:
        """Return total forward labels."""
        with self._lock:
            return sum(len(labels) for labels in self._forward.values())

    def backward_size(self) -> int:
        """Return total backward labels."""
        with self._lock:
            return sum(len(labels) for labels in self._backward.values())
