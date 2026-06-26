"""Trajectory and replay-buffer storage."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import gzip
import json
import random
from typing import Any, Iterable, Iterator


SCHEMA_VERSION = "1.0"


@dataclass(slots=True)
class Transition:
    """Environment transition record."""

    query_id: str
    episode_id: str
    step_id: int
    state_vector: list[float]
    action_id: int
    action_mask: list[bool]
    reward: float
    next_state_vector: list[float]
    done: bool
    best_score_before_step: float
    best_score_after_step: float
    metadata: dict[str, Any] = field(default_factory=dict)
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        """Serialize transition."""
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Transition":
        """Deserialize transition."""
        return cls(**payload)


class ReplayBuffer:
    """Append-only in-memory replay buffer with gzip JSONL persistence."""

    def __init__(self) -> None:
        self._records: list[Transition] = []

    def append(self, transition: Transition) -> None:
        """Append a transition."""
        self._records.append(transition)

    def extend(self, transitions: Iterable[Transition]) -> None:
        """Append multiple transitions."""
        for transition in transitions:
            self.append(transition)

    def save(self, path: str) -> None:
        """Save compressed JSONL."""
        with gzip.open(path, "wt", encoding="utf-8") as file_obj:
            for transition in self._records:
                file_obj.write(json.dumps(transition.to_dict(), sort_keys=True) + "\n")

    @classmethod
    def load(cls, path: str) -> "ReplayBuffer":
        """Load compressed JSONL."""
        buffer = cls()
        with gzip.open(path, "rt", encoding="utf-8") as file_obj:
            for line in file_obj:
                if line.strip():
                    buffer.append(Transition.from_dict(json.loads(line)))
        return buffer

    def iter_minibatches(
        self,
        batch_size: int,
        *,
        shuffle: bool = False,
        seed: int | None = None,
    ) -> Iterator[list[Transition]]:
        """Iterate mini-batches."""
        if batch_size <= 0:
            raise ValueError("batch_size must be positive")
        records = list(self._records)
        if shuffle:
            random.Random(seed).shuffle(records)
        for index in range(0, len(records), batch_size):
            yield records[index : index + batch_size]

    def __len__(self) -> int:
        return len(self._records)

    def __iter__(self) -> Iterator[Transition]:
        return iter(self._records)
