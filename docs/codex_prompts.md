Use each block as a **separate Codex prompt**.

### Prompt 1

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Audit the current repository and create a clean module/package structure for the project.

Context:
We are implementing an RL-guided version of BiSCOPE for interval time-dependent constrained path optimization. The deterministic algorithm must remain the correctness backbone. RL will only prioritize/schedule feasible expansions and must never replace deterministic pruning or feasibility checks.

Task:
1. Inspect the current repository structure.
2. Create a clean module layout:
   - ril_biscope/core
   - ril_biscope/functions
   - ril_biscope/graph
   - ril_biscope/query
   - ril_biscope/search
   - ril_biscope/rl
   - ril_biscope/training
   - ril_biscope/evaluation
   - ril_biscope/utils
   - tests/
3. Add minimal __init__ files where needed.
4. Add placeholder README or module comments explaining the responsibility of each module.
5. Do not implement algorithm logic yet.
6. Do not delete existing code unless it is clearly duplicate boilerplate.
7. Make sure the project still builds/runs after the restructuring.

Acceptance criteria:
- Repository has the above module structure.
- Existing tests still pass.
- New module skeleton has clear TODO comments.
- No algorithm behavior is changed.
```

### Prompt 2

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement the immutable IntervalCPOQuery object.

Context:
Interval TD-CPO input contains:
- source node s
- destination node d
- departure interval [t_dep_start, t_dep_end]
- fastest-path travel time
- overhead
- total budget B = fastest_path_travel_time + overhead
- runtime cap
- optional score-density metadata
- random seed

Task:
1. Create an immutable IntervalCPOQuery class in ril_biscope/query.
2. Include fields:
   - source_id
   - destination_id
   - t_dep_start
   - t_dep_end
   - fastest_path_travel_time
   - overhead
   - budget
   - runtime_cap_seconds
   - score_density optional
   - seed optional
   - query_id optional
3. Validate:
   - source and destination are not null.
   - t_dep_start <= t_dep_end.
   - fastest_path_travel_time >= 0.
   - overhead >= 0.
   - budget >= fastest_path_travel_time.
   - runtime_cap_seconds > 0.
4. If budget is not explicitly supplied, compute it as fastest_path_travel_time + overhead.
5. Add serialization/deserialization to JSON.
6. Add unit tests for valid and invalid queries.

Important invariant:
Do not add any RL logic here. This is a pure query data object.

Acceptance criteria:
- Unit tests cover valid query creation.
- Unit tests cover invalid interval, negative budget, negative overhead, invalid runtime cap.
- JSON round-trip test passes.
```

### Prompt 3

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement PiecewiseLinearFunction for FIFO arrival-time functions.

Context:
Each time-dependent edge has an arrival-time function Gamma_e(t). It is continuous, non-decreasing, piecewise linear, and satisfies FIFO.

Task:
1. Create PiecewiseLinearFunction in ril_biscope/functions.
2. Represent breakpoints as ordered pairs (time, value).
3. Implement:
   - evaluate(t)
   - restrict_interval(start, end)
   - compose(other), returning self(other(t))
   - is_non_decreasing()
   - validate_fifo()
   - get_breakpoints()
   - serialize/deserialize
4. Boundary behavior must be explicit and tested.
5. Raise clear exceptions for invalid functions:
   - fewer than two breakpoints
   - unsorted breakpoints
   - duplicate time values unless explicitly supported
   - non-FIFO/non-monotone arrival values
6. Add unit tests on simple linear and multi-segment functions.

Important invariant:
This class must be deterministic and independent of RL.

Acceptance criteria:
- evaluate works inside segments and at breakpoints.
- restrict_interval creates a correct clipped function.
- compose produces correct values on sampled points.
- FIFO validation rejects decreasing arrival functions.
```

### Prompt 4

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement PiecewiseConstantFunction for score functions.

Context:
Each edge has a score function Phi_e(t), modeled as piecewise constant. Path score Phi_P(t) accumulates scores based on the arrival time at each edge.

Task:
1. Create PiecewiseConstantFunction in ril_biscope/functions.
2. Represent intervals with start time, end time, and constant value.
3. Implement:
   - evaluate(t)
   - restrict_interval(start, end)
   - add(other)
   - shifted_lookup(arrival_function) if needed for score accumulation
   - get_breakpoints()
   - serialize/deserialize
4. Define and document interval boundary semantics.
5. Add unit tests for:
   - lookup inside interval
   - lookup exactly at boundaries
   - restriction
   - addition of aligned and non-aligned piecewise-constant functions
   - JSON round trip

Important invariant:
This class must not make heuristic or RL decisions.

Acceptance criteria:
- All tests pass.
- Boundary behavior is deterministic and documented.
```

### Prompt 5

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement PathFunctionPair.

Context:
A partial path P carries:
- arrival-time function Gamma_P(t)
- score function Phi_P(t)

When extending P by edge e = (u, v):
- new arrival function becomes Gamma_e(Gamma_P(t))
- new score function becomes Phi_P(t) + Phi_e(Gamma_P(t))

Task:
1. Create PathFunctionPair in ril_biscope/functions.
2. Fields:
   - arrival_function
   - score_function
   - domain_start
   - domain_end
3. Implement:
   - extend_with_edge(edge)
   - evaluate_arrival(t)
   - evaluate_score(t)
   - restrict_interval(start, end)
   - serialize/deserialize
4. Handle the initial empty path from the source:
   - arrival at source is t
   - score is 0
5. Add unit tests using a toy path with two edges and manually verified arrival/score values.

Important invariant:
Do not add pruning or RL logic here. This object only updates path functions.

Acceptance criteria:
- Extension by one edge works.
- Extension by two edges works.
- Score is evaluated at the correct edge-entry time.
- Initial source path behaves as identity arrival and zero score.
```

### Prompt 6

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement the time-dependent graph data model.

Context:
The graph is a directed time-dependent road network. Nodes are intersections. Edges are road segments. Each edge stores arrival-time and score functions.

Task:
1. Create TDNode, TDEdge, and TDGraph in ril_biscope/graph.
2. TDNode fields:
   - node_id
   - latitude optional
   - longitude optional
   - metadata optional
3. TDEdge fields:
   - edge_id
   - source_id
   - target_id
   - arrival_function
   - score_function
   - distance optional
   - static_lower_bound_weight optional
   - metadata optional
4. TDGraph must support:
   - add_node
   - add_edge
   - get_node
   - get_edge
   - outgoing_edges(node_id)
   - incoming_edges(node_id)
   - number_of_nodes
   - number_of_edges
   - serialize/deserialize for small graphs
5. Add tests for directed adjacency and incoming/outgoing edge retrieval.

Important invariant:
Graph stores data only. It must not perform search or RL decisions.

Acceptance criteria:
- Directed adjacency is correct.
- Incoming adjacency is correct.
- Serialization round-trip works for a small graph.
```

### Prompt 7

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement a synthetic time-dependent graph generator.

Context:
We need small and medium synthetic graphs for correctness tests, RL pretraining, and reproducibility.

Task:
1. Create SyntheticTDGraphGenerator in ril_biscope/graph or ril_biscope/utils.
2. Parameters:
   - num_nodes
   - average_degree
   - temporal_domain_start
   - temporal_domain_end
   - morning_rush_start
   - morning_rush_end
   - evening_rush_start
   - evening_rush_end
   - score_density
   - min_score
   - max_score
   - seed
3. Generate directed edges.
4. Generate FIFO piecewise-linear arrival-time functions.
5. Generate piecewise-constant score functions.
6. Ensure deterministic output for the same seed.
7. Add tests:
   - same seed gives same graph
   - different seed gives likely different graph
   - all arrival functions are FIFO
   - score density approximately follows requested density

Important invariant:
This generator is only for experiments and tests. It must not affect real dataset loaders.

Acceptance criteria:
- Synthetic graph generation is reproducible.
- All generated edges have valid arrival and score functions.
```

### Prompt 8

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Build the static lower-bound graph.

Context:
BiSCOPE uses a lower-bound graph GL where each edge weight is the minimum possible travel time over the temporal domain. This is used for admissible fastest-path lower-bound heuristics h_f(v) and h_b(v).

Task:
1. Create LowerBoundGraphBuilder in ril_biscope/graph or ril_biscope/search.
2. For each time-dependent edge e, compute:
   w_L(e) = min_t [Gamma_e(t) - t]
3. Use exact breakpoint-based computation where possible. If sampling is used, document it and make the sampling resolution configurable.
4. Store the same topology as TDGraph with static lower-bound weights.
5. Add tests:
   - lower-bound weight is <= sampled travel time at multiple times
   - topology is preserved
   - unreachable nodes remain unreachable

Important invariant:
Lower-bound graph must be optimistic/admissible. It must never overestimate travel time.

Acceptance criteria:
- Tests confirm admissibility on toy functions.
- Builder works on synthetic graphs.
```

### Prompt 9

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement Dijkstra heuristics h_f and h_b over the lower-bound graph.

Context:
For pruning:
- h_f(v) is lower-bound fastest travel time from v to destination d
- h_b(v) is lower-bound fastest travel time from source s to v

Task:
1. Implement static Dijkstra in ril_biscope/search.
2. Support:
   - single-source shortest paths
   - reverse graph traversal
   - unreachable nodes returning infinity
3. Implement helper:
   - compute_forward_heuristic_to_destination(lower_bound_graph, destination)
   - compute_backward_heuristic_from_source(lower_bound_graph, source)
4. Add tests on toy graphs with known shortest paths.
5. Add tests for unreachable nodes.

Important invariant:
These heuristics are lower bounds and must only be used for deterministic feasibility pruning.

Acceptance criteria:
- h_f and h_b are correct on toy graphs.
- infinity is handled safely.
```

### Prompt 10

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement the immutable Label object.

Context:
BiSCOPE carries labels during forward and backward exploration. A label represents one partial path and its path functions.

Task:
1. Create Label in ril_biscope/core or ril_biscope/search.
2. Fields:
   - label_id
   - current_node_id
   - direction: FORWARD or BACKWARD
   - path_function_pair
   - path_trace as ordered node list or predecessor/successor representation
   - depth
   - consumed_budget_min
   - consumed_budget_max optional
   - feasible_intervals optional
   - accumulated_score_summary optional
   - extra_edge_used boolean
3. Implement:
   - contains_node(node_id) for loop avoidance
   - extend_trace(next_node_id)
   - reconstruct_node_sequence()
   - serialize minimal metadata for logs
4. Make the object immutable where possible.
5. Add unit tests:
   - loop detection
   - trace extension
   - reconstruction
   - immutability behavior

Important invariant:
Label must not decide whether to prune itself. Feasibility checker will do that.

Acceptance criteria:
- Unit tests pass.
- Label ids are unique and deterministic under controlled seed or generator.
```

### Prompt 11

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement deterministic feasibility checking.

Context:
RL must never decide feasibility. Feasibility must be determined by deterministic rules only.

Task:
1. Create FeasibilityChecker in ril_biscope/search.
2. Implement forward checks:
   - loop avoidance
   - non-empty feasible interval
   - half-budget condition
   - total-budget lower-bound condition using h_f(v)
3. Implement backward checks:
   - loop avoidance
   - non-empty feasible interval
   - half-budget condition
   - total-budget lower-bound condition using h_b(v)
4. Return structured result:
   - feasible boolean
   - prune_reason enum
   - allow_one_extra_edge boolean
5. Prune reasons should include:
   - LOOP
   - EMPTY_INTERVAL
   - HALF_BUDGET_EXCEEDED
   - TOTAL_BUDGET_LOWER_BOUND_EXCEEDED
   - INVALID_FUNCTION
   - NONE
6. Add tests for every prune reason.

Important invariant:
This is the only component allowed to declare deterministic infeasibility.

Acceptance criteria:
- Borderline feasible labels are preserved.
- Infeasible labels are rejected with correct reason.
- Tests cover forward and backward cases.
```

### Prompt 12

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement split-function pruning.

Context:
Split-function pruning removes infeasible departure-time subintervals from path arrival and score functions. If a path function is feasible only on disjoint intervals, it should be split into multiple feasible segments.

Task:
1. Create SplitFunctionOptimizer in ril_biscope/functions or ril_biscope/search.
2. Input:
   - PathFunctionPair
   - current node id
   - query budget B
   - lower-bound remaining travel time estimate
   - interval domain
3. Compute feasibility bound:
   arrival_time <= departure_time + B - remaining_lower_bound
4. Return a list of restricted PathFunctionPair segments.
5. If no segment remains, return empty list.
6. Add tests using the classic case:
   - original interval [0, 15]
   - arrival function crosses bound y = x + 5
   - infeasible middle interval is removed
   - two feasible segments remain
7. Preserve score-function restrictions consistently with arrival-function restrictions.

Important invariant:
Split-function can prune only deterministically infeasible time subintervals.

Acceptance criteria:
- Feasible segments are correct.
- Infeasible middle interval is removed.
- Empty feasible interval is handled cleanly.
```

### Prompt 13

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement merge-breakpoint compression.

Context:
Path functions accumulate many clustered breakpoints around rush-hour boundaries. Merge-breakpoint compression reduces breakpoints while tracking approximation error delta.

Task:
1. Create MergeBreakpointOptimizer.
2. Parameters:
   - merge_radius
   - max_allowed_delta optional
   - seed
   - deterministic_score_mode option
3. For a cluster of nearby breakpoints:
   - keep boundary breakpoints
   - merge interior breakpoints
   - compute delta error using linear interpolation
4. Score assignment:
   - implement deterministic mode using weighted score selection with seed
   - avoid uncontrolled randomness
5. Return:
   - compressed PathFunctionPair
   - number of removed breakpoints
   - max_delta
   - delta distribution
6. Add tests:
   - breakpoint count decreases
   - delta is computed correctly
   - same seed gives same compressed score
   - max_allowed_delta prevents unsafe merging

Important invariant:
Merge-breakpoint is approximate. It must track error explicitly and must be configurable/off for exact experiments.

Acceptance criteria:
- Compression works.
- Error tracking works.
- Results are reproducible.
```

### Prompt 14

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement deterministic forward label expansion.

Context:
Forward exploration starts from source and expands outgoing edges. It maintains path functions, avoids loops, applies split/merge optimization, and accepts only deterministically feasible labels.

Task:
1. Create ForwardExpansionEngine in ril_biscope/search.
2. Input:
   - current forward Label
   - TDGraph
   - IntervalCPOQuery
   - FeasibilityChecker
   - SplitFunctionOptimizer
   - MergeBreakpointOptimizer optional
   - lower-bound heuristic h_f
3. For each outgoing edge:
   - skip if target creates loop
   - extend PathFunctionPair by the edge
   - apply split-function pruning
   - apply merge-breakpoint if enabled
   - run deterministic feasibility check
   - emit accepted child labels
4. Emit structured expansion statistics:
   - generated count
   - accepted count
   - pruned count by reason
   - removed breakpoints
5. Add tests on a toy graph.

Important invariant:
ForwardExpansionEngine must not use RL. It only generates deterministic feasible candidates.

Acceptance criteria:
- Expected labels are generated on toy graph.
- Looping labels are rejected.
- Pruned labels include correct reason.
```

### Prompt 15

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement deterministic backward label expansion.

Context:
Backward exploration starts from destination and expands incoming edges. It constructs reverse partial paths toward the source while preserving time-dependent path semantics.

Task:
1. Create BackwardExpansionEngine in ril_biscope/search.
2. Input:
   - current backward Label
   - TDGraph
   - IntervalCPOQuery
   - arrival interval at destination
   - FeasibilityChecker
   - SplitFunctionOptimizer
   - MergeBreakpointOptimizer optional
   - lower-bound heuristic h_b
3. For each incoming edge:
   - skip if source creates loop
   - extend the backward path function correctly
   - apply split-function pruning
   - apply merge-breakpoint if enabled
   - run deterministic backward feasibility check
   - emit accepted child labels
4. Emit structured expansion statistics.
5. Add tests on a toy graph with manually verified backward traces.

Important invariant:
Backward expansion must not approximate using a static graph except for admissible lower-bound pruning.

Acceptance criteria:
- Backward labels are correct on toy graph.
- Loop avoidance works.
- Feasibility pruning is deterministic.
```

### Prompt 16

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement thread-safe shared frontier state.

Context:
BiSCOPE maintains:
- Q_f(v): forward labels reaching node v
- Q_b(v): backward labels reaching node v
- I: intersection nodes reached by both directions

Task:
1. Create SharedFrontierState.
2. Implement:
   - add_forward_label(node_id, label)
   - add_backward_label(node_id, label)
   - get_forward_labels(node_id)
   - get_backward_labels(node_id)
   - get_intersection_nodes()
   - has_intersection(node_id)
3. When adding a forward label, if Q_b(node_id) is non-empty, add node_id to I.
4. When adding a backward label, if Q_f(node_id) is non-empty, add node_id to I.
5. Make implementation safe for concurrent writes.
6. Add tests with multiple threads adding labels.

Important invariant:
Shared state only records labels and intersections. It does not choose expansions.

Acceptance criteria:
- Intersection set is updated correctly.
- Concurrent tests do not lose labels.
```

### Prompt 17

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement one-edge-overlap expansion control.

Context:
BiSCOPE splits the budget into B/2 for forward and B/2 for backward, but allows one extra edge beyond the half-budget frontier to preserve completeness when the meeting point lies across an edge.

Task:
1. Add one-edge-overlap logic to label expansion.
2. A label may expand beyond the half-budget boundary only if extra_edge_used is false.
3. Any child created using this extra expansion must have extra_edge_used = true.
4. Once extra_edge_used = true, no further expansion beyond the half-budget boundary is allowed.
5. Add explicit metadata in logs showing when extra edge expansion was used.
6. Add tests:
   - case where valid meeting occurs exactly at a node
   - case where valid meeting occurs across one boundary edge
   - case where two extra edges would be required and must be rejected

Important invariant:
One-edge overlap must preserve deterministic feasibility. RL must not override it.

Acceptance criteria:
- One-edge overlap works exactly once.
- Tests cover allowed and disallowed boundary cases.
```

### Prompt 18

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement the single-thread deterministic BiSCOPE runner.

Context:
This is the correctness baseline. RL integration will come later. The runner should execute forward and backward expansion, maintain shared state, and return the best feasible path found.

Task:
1. Create DeterministicBiSCOPE in ril_biscope/search.
2. Inputs:
   - TDGraph
   - IntervalCPOQuery
   - lower-bound heuristics
   - optimization settings
3. Initialize:
   - forward source label
   - backward destination label
   - SharedFrontierState
4. Expand forward and backward labels in a deterministic order.
5. Respect runtime cap.
6. Store best-so-far solution if path retrieval can be run incrementally.
7. At termination, call path retrieval over intersection nodes.
8. Return result object:
   - path
   - departure_time
   - score
   - arrival_time
   - feasible boolean
   - runtime
   - metrics
9. Add toy graph tests.

Important invariant:
This runner must contain no RL policy logic.

Acceptance criteria:
- Returns feasible path on toy graph.
- Runtime cap is respected.
- Same seed/config produces same output.
```

### Prompt 19

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement path retrieval / GetResult for BiSCOPE.

Context:
After forward and backward searches meet, we combine labels at intersection nodes. For each pair (L_f, L_b), compute the best feasible departure time and combined score.

Task:
1. Create PathRetrievalEngine.
2. Input:
   - SharedFrontierState
   - IntervalCPOQuery
3. For each intersection node v:
   - enumerate L_f in Q_f(v)
   - enumerate L_b in Q_b(v)
   - align forward arrival breakpoints with backward score lookup
   - compute combined score
   - verify total budget feasibility
   - reconstruct full source-to-destination path
4. Return the globally best feasible result.
5. Add tests:
   - best result is not from first intersection
   - infeasible combined pair is rejected
   - correct departure time is selected
   - path reconstruction joins forward and backward traces correctly

Important invariant:
Path retrieval must verify budget feasibility even if labels were individually feasible.

Acceptance criteria:
- Correct best path is returned on toy examples.
- Invalid label pairs are ignored.
```

### Prompt 20

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Add baseline logging and metrics.

Context:
We need detailed metrics for later TKDE experiments and RL analysis.

Task:
1. Create a MetricsLogger or SearchMetrics object.
2. Track:
   - generated labels
   - expanded labels
   - accepted labels
   - pruned labels by reason
   - forward labels
   - backward labels
   - intersection count
   - number of path retrieval pairs checked
   - best score over time
   - runtime
   - memory estimate
   - split intervals created
   - breakpoints before/after merge
   - max/mean delta from merge
3. Export per-query logs as JSON and CSV.
4. Add documentation for schema.
5. Add tests that metrics are updated during toy BiSCOPE run.

Important invariant:
Logging must not change algorithm behavior.

Acceptance criteria:
- JSON log is produced.
- CSV summary is produced.
- Metrics are deterministic under same run.
```

### Prompt 21

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Define the RL action space.

Context:
RL is a safe expansion-prioritization controller. It may select which feasible candidate label/frontier to expand next. It must never remove feasible candidates permanently and must never select infeasible candidates.

Task:
1. Create RLActionSpace in ril_biscope/rl.
2. Define actions as selecting one candidate from the current deterministic feasible candidate set.
3. Support modes:
   - FORWARD_ONLY
   - BACKWARD_ONLY
   - MIXED_DIRECTION
4. Each candidate action should reference:
   - label_id
   - direction
   - current_node_id
   - candidate_index
5. Include action mask support.
6. Add tests:
   - action set contains only candidates passed from deterministic expansion pool
   - empty action set handled cleanly
   - invalid action id raises clear error

Important invariant:
RL action space does not create feasibility. It only chooses among feasible candidates.

Acceptance criteria:
- Action ids map correctly to candidates.
- Empty action set does not crash.
```

### Prompt 22

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement RL state representation.

Context:
The RL policy needs features describing candidate labels and global query/search context. State must be fixed-size numeric and free of NaNs.

Task:
1. Create RLStateEncoder in ril_biscope/rl.
2. Encode each candidate label with features:
   - direction flag
   - depth
   - current node out-degree
   - current node in-degree
   - remaining half-budget estimate
   - total-budget lower-bound slack
   - h_f value if available
   - h_b value if available
   - interval width
   - number of arrival breakpoints
   - number of score breakpoints
   - max merge delta so far if available
   - current score mean/max
   - current arrival duration min/max
   - distance to destination/source if coordinates available
   - whether current node is already in opposite frontier
3. Encode global context:
   - elapsed time ratio
   - forward frontier size
   - backward frontier size
   - intersection count
   - current best score
   - query budget
   - score density if available
4. Normalize features where reasonable.
5. Add tests:
   - output has fixed dimension
   - no NaN/inf
   - same input gives same vector
   - missing heuristic/coordinate values handled safely

Important invariant:
State encoder must not perform pruning.

Acceptance criteria:
- Candidate state vectors are valid.
- Batch encoding works.
```

### Prompt 23

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement the safe action mask.

Context:
The policy must only see actions corresponding to deterministically feasible candidates.

Task:
1. Create SafeActionMask in ril_biscope/rl.
2. Input:
   - candidate actions
   - deterministic feasibility results
3. Output:
   - boolean mask
   - list of valid action ids
4. Add strict assertion:
   - selected action must have mask value true
5. Add tests:
   - infeasible candidates are masked out
   - feasible candidates remain selectable
   - policy selection of masked action raises exception
   - all-masked case handled gracefully

Important invariant:
This mask is a safety boundary. RL must never bypass it.

Acceptance criteria:
- Mask behavior is correct.
- Assertions prevent invalid selection.
```

### Prompt 24

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement the RL reward function.

Context:
Reward should encourage fast discovery of high-score feasible paths while discouraging wasteful expansion. It must not reward infeasible results.

Task:
1. Create RewardFunction in ril_biscope/rl.
2. Inputs:
   - previous best score
   - new best score
   - expansion cost
   - runtime elapsed
   - number of breakpoints processed
   - whether terminal
   - final feasibility
3. Reward components:
   - positive reward for improvement in best-so-far score
   - small negative reward per expansion
   - small negative reward for excessive breakpoint processing
   - terminal positive reward proportional to final feasible score
   - large penalty for infeasible terminal output, if such case occurs
4. Make coefficients configurable.
5. Add tests:
   - reward positive when best score improves
   - reward negative for expansion without improvement
   - infeasible terminal output penalized
   - deterministic under same inputs

Important invariant:
Reward must not modify search behavior directly. It only supplies learning signal.

Acceptance criteria:
- Reward values follow expected signs.
- Configurable coefficients work.
```

### Prompt 25

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Wrap BiSCOPE as an RL environment.

Context:
The environment exposes step-by-step safe expansion scheduling. RL chooses one feasible candidate to expand. Deterministic BiSCOPE components still perform feasibility, split, merge, and path retrieval.

Task:
1. Create RILBiSCOPEEnv in ril_biscope/rl.
2. Implement:
   - reset(query)
   - observe()
   - step(action)
   - done()
   - get_best_result()
3. At each step:
   - maintain candidate frontier pool
   - build safe action mask
   - apply selected action
   - expand the selected label using deterministic expansion engine
   - update SharedFrontierState
   - update best-so-far result if possible
   - compute reward
4. Support deterministic replay with seed.
5. Add tests:
   - random feasible policy completes toy query
   - selected actions are always masked-valid
   - environment terminates on runtime cap or exhausted frontier
   - replay with same seed gives same trajectory

Important invariant:
The environment must never allow RL to expand an infeasible candidate.

Acceptance criteria:
- Toy environment works.
- Step API is stable.
```

### Prompt 26

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement expert oracle for imitation learning.

Context:
Before RL fine-tuning, we want to pretrain the policy from deterministic heuristic choices.

Task:
1. Create ExpertOracle in ril_biscope/training or ril_biscope/rl.
2. Given a set of feasible candidate actions, rank candidates by:
   - higher current/potential score
   - lower h_f or h_b remaining travel lower bound
   - larger total-budget slack
   - lower breakpoint count
   - node already near/opposite frontier
   - smaller depth penalty if needed
3. Select the top-ranked feasible candidate.
4. Export training samples:
   - state vector
   - action id
   - action mask
   - query metadata
5. Add tests:
   - oracle never selects masked action
   - ranking is deterministic
   - generated dataset has valid labels

Important invariant:
Expert oracle is only for training data. It must not become a correctness rule.

Acceptance criteria:
- Expert samples generated from toy graph.
- All selected actions are valid under mask.
```

### Prompt 27

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement trajectory and replay-buffer storage.

Context:
Training requires storing environment transitions.

Task:
1. Create TrajectoryDataset or ReplayBuffer.
2. Each record must contain:
   - query_id
   - episode_id
   - step_id
   - state vector
   - action id
   - action mask
   - reward
   - next state vector
   - done flag
   - best score before step
   - best score after step
   - metadata
3. Support:
   - append transition
   - save compressed file
   - load compressed file
   - iterate mini-batches
4. Include schema_version.
5. Add tests:
   - round-trip save/load
   - batch iteration
   - masks preserved correctly

Important invariant:
Dataset storage must not alter state values.

Acceptance criteria:
- Serialization is lossless.
- Mini-batches load correctly.
```

### Prompt 28

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement policy model interface and simple policies.

Context:
We need interchangeable policies for experiments:
- random feasible
- deterministic heuristic
- neural policy later

Task:
1. Create Policy interface with:
   - select_action(state, mask, candidates)
   - rank_candidates(states, masks, candidates)
2. Implement RandomFeasiblePolicy:
   - selects uniformly from valid masked actions
   - deterministic with seed
3. Implement HeuristicPolicy:
   - uses expert-oracle-style ranking
4. Implement NeuralPolicyStub:
   - placeholder with same interface
   - raises clear NotImplementedError for training-specific calls
5. Add tests:
   - all policies obey mask
   - random policy reproducible with seed
   - heuristic policy deterministic
   - all-masked case handled

Important invariant:
Policy cannot override SafeActionMask.

Acceptance criteria:
- Policy tests pass.
- Interface is stable for future neural policy.
```

### Prompt 29

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement neural policy network for masked variable-size candidate selection.

Context:
At each RL step, the number of candidate actions varies. The policy should score each candidate independently and use a mask to select valid actions.

Task:
1. Create NeuralCandidatePolicy.
2. Architecture:
   - input: batch of candidate feature vectors with padding
   - MLP encodes each candidate
   - output: one scalar logit per candidate
   - invalid/padded candidates receive masked logits
3. Implement:
   - forward(candidate_features, mask)
   - select_action with greedy or sampling mode
   - log_prob computation
   - entropy computation
4. Add tests:
   - supports variable candidate counts
   - padded candidates are never selected
   - masked actions are never selected
   - forward pass has correct shape
   - deterministic greedy selection works

Important invariant:
Neural policy ranks candidates only. It does not prune candidates.

Acceptance criteria:
- Masked logits behave correctly.
- Batch inference works.
```

### Prompt 30

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement imitation learning trainer.

Context:
We want to pretrain the neural policy using ExpertOracle trajectories.

Task:
1. Create ImitationTrainer.
2. Input:
   - trajectory dataset containing state, candidate features, mask, expert action
   - neural policy
   - training config
3. Train with masked cross-entropy loss.
4. Track:
   - train loss
   - validation loss
   - top-1 action accuracy
   - masked invalid selection rate, which must stay zero
5. Save:
   - model checkpoints
   - config
   - training curve CSV
6. Add small toy training test:
   - generate expert data
   - train for a few epochs
   - verify loss decreases

Important invariant:
Training must respect action masks.

Acceptance criteria:
- Loss decreases on toy dataset.
- Checkpoint reload works.
- Invalid selection rate is zero.
```

### Prompt 31

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement RL fine-tuning trainer.

Context:
After imitation learning, the policy is fine-tuned by interacting with RILBiSCOPEEnv. Use a stable masked discrete-action policy-gradient method.

Task:
1. Create RLFineTuner.
2. Use a simple masked policy-gradient or PPO-style update.
3. Configurable parameters:
   - num_episodes
   - learning_rate
   - gamma
   - entropy_coefficient
   - value_loss_coefficient if value baseline is implemented
   - max_steps_per_episode
   - seed
4. Log:
   - episode return
   - final feasible score
   - runtime
   - expanded labels
   - invalid action attempts, expected zero
   - entropy
5. Save checkpoints.
6. Add toy test:
   - run on small synthetic graphs
   - confirm training loop completes
   - confirm invalid action attempts remain zero

Important invariant:
RL fine-tuning must not change deterministic feasibility, split, merge, or path retrieval logic.

Acceptance criteria:
- Trainer runs end-to-end on toy setup.
- Logs are produced.
- Invalid action count is zero.
```

### Prompt 32

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement RL-guided BiSCOPE runner.

Context:
RIL-BiSCOPE uses a trained or heuristic policy to schedule which feasible frontier label to expand next. Correctness remains inherited from deterministic BiSCOPE.

Task:
1. Create RILBiSCOPERunner.
2. Inputs:
   - TDGraph
   - IntervalCPOQuery
   - policy
   - deterministic expansion engines
   - SharedFrontierState
   - FeasibilityChecker
   - path retrieval engine
3. At each iteration:
   - collect feasible candidate labels
   - encode candidate states
   - apply SafeActionMask
   - ask policy to select action
   - expand selected label
   - update shared frontier state
   - update metrics
4. Respect runtime cap.
5. Return best feasible path found.
6. Add tests:
   - random policy returns feasible result on toy graph
   - heuristic policy returns feasible result
   - deterministic fallback can be enabled
   - no infeasible action is selected

Important invariant:
RL changes expansion order only. It must not delete feasible labels permanently.

Acceptance criteria:
- Runner works with RandomFeasiblePolicy and HeuristicPolicy.
- Returned result is always feasible or explicitly marked no-solution.
```

### Prompt 33

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement fallback and anytime behavior.

Context:
In real-time routing, the algorithm must return the best feasible result found before the deadline. If RL fails, fallback to deterministic heuristic scheduling.

Task:
1. Add anytime best-so-far tracking.
2. Add fallback triggers:
   - policy exception
   - invalid action attempt
   - all actions masked unexpectedly
   - runtime nearly exhausted
   - no score improvement for configurable patience
3. Fallback policy:
   - deterministic heuristic expansion order
4. Ensure final output includes:
   - used_fallback boolean
   - fallback_reason
   - best feasible path if found
5. Add tests:
   - forced policy exception still returns deterministic result
   - invalid action attempt triggers fallback
   - runtime cap returns best-so-far
   - no feasible solution is reported cleanly

Important invariant:
Fallback must never weaken feasibility.

Acceptance criteria:
- Forced RL failure does not crash the system.
- Best-so-far output is feasible.
```

### Prompt 34

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Add correctness guard and property tests for RL-guided search.

Context:
The main theoretical claim requires that RL cannot break feasibility or deterministic safety.

Task:
1. Add property/randomized tests over synthetic graphs.
2. Verify:
   - RL-guided search never returns an infeasible path.
   - returned path has no repeated vertices.
   - selected actions are always valid under SafeActionMask.
   - deterministic infeasible candidates are never expanded.
   - one-edge-overlap is used at most once per branch.
   - final path retrieval verifies full budget.
3. Run tests under multiple seeds.
4. Add a test mode that intentionally creates a malicious policy trying to select invalid actions.
5. Confirm malicious policy is blocked and fallback is triggered.

Important invariant:
These tests protect the paper’s safety claim.

Acceptance criteria:
- Property tests pass over multiple random synthetic graphs.
- Malicious policy cannot violate feasibility.
```

### Prompt 35

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement road-network dataset conversion utilities.

Context:
Experiments require loading large road-network datasets into TDGraph and generating time-dependent travel-time and score functions.

Task:
1. Create DatasetLoader in ril_biscope/evaluation or ril_biscope/graph.
2. Support loading:
   - node ids
   - coordinates
   - directed edges
   - base travel time or distance
3. Generate time-dependent arrival functions using configurable rush-hour windows.
4. Generate score functions using configurable score density and score range.
5. Export graph statistics:
   - number of nodes
   - number of edges
   - score density
   - average degree
   - temporal domain
6. Add a small sample dataset test.

Important invariant:
Dataset loading must be deterministic under seed.

Acceptance criteria:
- Small sample file loads.
- Generated TDGraph is valid.
- FIFO validation passes.
```

### Prompt 36

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement query generation for experiments.

Context:
Queries should be grouped by fastest-path travel-time range and vary departure interval, overhead, and score density.

Task:
1. Create QueryGenerator.
2. Inputs:
   - TDGraph
   - lower-bound graph
   - number of queries
   - fastest-path buckets, e.g. 0-10, 10-20, ..., 50-60 minutes
   - departure interval length
   - overhead percentage
   - runtime cap
   - seed
3. For each source-destination pair:
   - estimate fastest-path travel time
   - place query in correct bucket
   - compute budget
   - assign departure interval
4. Export query sets as JSON.
5. Add tests:
   - generated queries satisfy interval validity
   - budgets are correct
   - bucket distribution approximately matches request

Important invariant:
Query generation must be reproducible.

Acceptance criteria:
- Same seed produces same query set.
- Query JSON can be loaded into IntervalCPOQuery objects.
```

### Prompt 37

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement baseline experiment runner.

Context:
We need to compare deterministic BiSCOPE, RIL-BiSCOPE variants, and simple baselines.

Task:
1. Create ExperimentRunner.
2. Support algorithms:
   - DeterministicBiSCOPE
   - RILBiSCOPE with RandomFeasiblePolicy
   - RILBiSCOPE with HeuristicPolicy
   - RILBiSCOPE with imitation-trained policy if checkpoint exists
   - RILBiSCOPE with RL-finetuned policy if checkpoint exists
3. Optional placeholders for:
   - iSCOPE
   - TD-A*
   - ICSP
   if implementations are not yet available.
4. For each query, record:
   - score
   - runtime
   - feasible flag
   - path length
   - expanded labels
   - generated labels
   - memory estimate
   - breakpoint stats
   - fallback flag
5. Output per-query CSV and aggregate JSON.

Important invariant:
Experiment runner must not change algorithm internals.

Acceptance criteria:
- One command runs all available algorithms on a small synthetic benchmark.
- Comparable metrics are produced.
```

### Prompt 38

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement ablation experiment runner.

Context:
For the paper, we need to isolate the contribution of each component.

Task:
1. Create AblationRunner.
2. Support configurations:
   - deterministic BiSCOPE
   - heuristic scheduling only
   - random scheduling
   - imitation policy only
   - RL fine-tuned policy
   - no split-function
   - no merge-breakpoint
   - no lower-bound heuristic
   - forward-only scheduling
   - backward-only scheduling
   - mixed-direction scheduling
   - fallback disabled
3. For each configuration, run the same query set with same seeds.
4. Output:
   - per-query CSV
   - aggregate CSV
   - config JSON
5. Add tests using small synthetic graph.

Important invariant:
Ablations must be controlled: same graph, same queries, same seeds.

Acceptance criteria:
- Ablation summary includes all configurations.
- Results are reproducible.
```

### Prompt 39

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement scalability experiment runner.

Context:
We need experiments varying graph size, departure window, budget overhead, score density, trip length, and runtime cap.

Task:
1. Create ScalabilityRunner.
2. Support parameter sweeps:
   - graph size
   - fastest-path bucket
   - departure-window length
   - overhead percentage
   - score density
   - runtime cap
   - number of threads if parallel support exists
3. Ensure one parameter varies at a time unless config specifies full factorial.
4. Log all configs and seeds.
5. Output:
   - per-query result CSV
   - aggregate result CSV
   - failure/no-solution report

Important invariant:
Parameter sweeps must be reproducible and comparable.

Acceptance criteria:
- Small sweep runs successfully.
- Output clearly identifies parameter values.
```

### Prompt 40

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement statistical reporting scripts.

Context:
Paper tables need reliable aggregate metrics.

Task:
1. Create report_metrics script.
2. Read experiment CSV logs.
3. Compute:
   - mean score
   - median score
   - standard deviation
   - confidence interval
   - mean runtime
   - median runtime
   - feasibility rate
   - speedup over baseline
   - score improvement over baseline
   - memory reduction
   - expanded-label reduction
   - breakpoint reduction
4. Output:
   - summary CSV
   - summary JSON
   - optional LaTeX table
5. Add tests using a tiny fake result CSV.

Important invariant:
Reporting scripts must not rerun experiments.

Acceptance criteria:
- Metrics are correct on controlled fake data.
- LaTeX table generation works if enabled.
```

### Prompt 41

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Implement plot generation scripts.

Context:
We need TKDE-style figures for experimental analysis.

Task:
1. Create plot_results script.
2. Generate plots:
   - score vs runtime
   - score vs overhead
   - runtime vs overhead
   - score vs departure-window length
   - runtime vs departure-window length
   - score vs score density
   - expanded labels comparison
   - breakpoint count comparison
   - ablation bar chart
   - learning curve for imitation/RL
   - feasibility rate
3. Input should be aggregate CSV or per-query CSV.
4. Save figures as PDF and PNG.
5. Use consistent naming.
6. Add command-line options for output directory.

Important invariant:
Plots must reflect logged results only.

Acceptance criteria:
- Script produces figures from small fake result file.
- Filenames are stable and documented.
```

### Prompt 42

```text
You are implementing only one subtask for the RIL-BiSCOPE project.

Goal: Create reproducibility package and command entry points.

Context:
The final project must be easy to run for toy, small, and full experiments.

Task:
1. Add config files:
   - configs/toy.yaml
   - configs/small_synthetic.yaml
   - configs/full_experiment.yaml
   - configs/ablation.yaml
   - configs/training.yaml
2. Add command-line entry points:
   - generate_synthetic_graph
   - generate_queries
   - run_biscope
   - run_ril_biscope
   - train_imitation
   - train_rl
   - run_experiments
   - run_ablations
   - report_metrics
   - plot_results
3. Add README instructions:
   - install environment
   - run toy benchmark
   - train imitation policy
   - fine-tune RL policy
   - reproduce experiment tables
4. Add seed-control documentation.
5. Add expected output directory structure.

Important invariant:
Reproducibility commands must not require manual code edits.

Acceptance criteria:
- Fresh checkout can run toy benchmark end-to-end.
- README commands are valid.
- Config files are documented.
```
