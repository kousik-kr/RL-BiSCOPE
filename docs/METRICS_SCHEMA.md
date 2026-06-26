# Metrics schema

`SearchMetrics` exports per-query JSON and CSV summary fields.

| Field | Meaning |
| --- | --- |
| `generated_labels` | Candidate edge extensions attempted by expansion engines. |
| `expanded_labels` | Labels removed from a frontier and expanded. |
| `accepted_labels` | Child labels accepted by deterministic feasibility checks. |
| `pruned_labels_by_reason` | Counts keyed by deterministic `PruneReason`. |
| `forward_labels` | Total forward labels stored in `SharedFrontierState`. |
| `backward_labels` | Total backward labels stored in `SharedFrontierState`. |
| `intersection_count` | Number of nodes reached by both frontiers. |
| `path_retrieval_pairs_checked` | Forward/backward label pairs evaluated by `PathRetrievalEngine`. |
| `best_score_over_time` | Events with elapsed time and current best score. |
| `runtime` | Query runtime in seconds. |
| `memory_estimate` | Optional memory estimate slot for larger experiments. |
| `split_intervals_created` | Count of accepted split segments. |
| `breakpoints_before_merge` | Optional pre-merge breakpoint total. |
| `breakpoints_after_merge` | Optional post-merge breakpoint total. |
| `max_delta_from_merge` | Maximum merge approximation delta. |
| `mean_delta_from_merge` | Mean merge approximation delta. |
| `invalid_action_attempts` | RL policy attempts blocked by the safe mask. |
| `used_fallback` | Whether RL-guided runner switched to deterministic fallback. |
| `fallback_reason` | Trigger for fallback, when used. |
