"""Seed-control helpers."""

from __future__ import annotations

import os
import random
from typing import Any


def set_global_seed(seed: int | None) -> None:
    """Set supported global seeds."""
    if seed is None:
        return
    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import numpy as np  # type: ignore
    except Exception:
        return
    np.random.seed(seed)


def seed_metadata(seed: int | None) -> dict[str, Any]:
    """Return seed metadata for logs."""
    return {"seed": seed, "pythonhashseed": os.environ.get("PYTHONHASHSEED")}
