# Safety invariants

RIL-BiSCOPE separates correctness from scheduling.

1. `FeasibilityChecker` is the sole deterministic infeasibility oracle.
2. `SplitFunctionOptimizer` only removes departure subintervals that violate the total-budget lower-bound inequality.
3. `LowerBoundGraphBuilder` uses `min_t Gamma_e(t) - t`, so lower-bound Dijkstra heuristics are optimistic.
4. `SafeActionMask` exposes only deterministically allowed candidate actions to policies.
5. RL policies and neural policies rank candidates only; they cannot create, prune, or mark candidates feasible.
6. `PathRetrievalEngine` rechecks total-budget feasibility before returning a path.
7. `extra_edge_used` records the one-edge-overlap allowance and prevents repeated over-half-budget expansion along a branch.
8. Fallback switches to deterministic scheduling when policy behavior becomes unsafe or unproductive.
