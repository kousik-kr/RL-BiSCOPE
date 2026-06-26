"""RIL-BiSCOPE: safe RL-guided interval time-dependent constrained routing.

The package keeps deterministic feasibility, lower-bound pruning, split pruning,
and path retrieval as the correctness backbone. RL components only rank or
schedule candidates that deterministic code has already declared selectable.
"""

from ril_biscope.query.interval_cpo_query import IntervalCPOQuery

__all__ = ["IntervalCPOQuery"]
__version__ = "0.1.0"
