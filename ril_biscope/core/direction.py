"""Search direction identifiers."""

from __future__ import annotations

from enum import Enum


class Direction(str, Enum):
    """Bidirectional search direction."""

    FORWARD = "FORWARD"
    BACKWARD = "BACKWARD"

    @classmethod
    def from_value(cls, value: str | "Direction") -> "Direction":
        """Return a Direction from a string or Direction value."""
        if isinstance(value, Direction):
            return value
        normalized = str(value).upper()
        try:
            return cls(normalized)
        except ValueError as exc:
            raise ValueError(f"Unknown direction: {value!r}") from exc
