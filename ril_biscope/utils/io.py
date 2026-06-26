"""Shared JSON and CSV helpers."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def read_json(path: str) -> Any:
    """Read JSON."""
    with open(path, "r", encoding="utf-8") as file_obj:
        return json.load(file_obj)


def write_json(payload: Any, path: str) -> None:
    """Write JSON with stable indentation."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file_obj:
        json.dump(payload, file_obj, indent=2, sort_keys=True)


def write_csv(rows: list[dict[str, Any]], path: str) -> None:
    """Write CSV rows."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0]) if rows else []
    with open(path, "w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=fieldnames)
        if fieldnames:
            writer.writeheader()
            writer.writerows(rows)
