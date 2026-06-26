# RIL-BiSCOPE

RL-guided BiSCOPE for interval time-dependent constrained path optimization.

This repository is structured around one safety rule: **deterministic BiSCOPE components are the correctness backbone**. RL components may only rank or schedule candidate label expansions that deterministic feasibility checks have already allowed. RL never replaces pruning, lower-bound feasibility, split-function pruning, path retrieval, or final budget verification.

## What is included

- Immutable interval query model.
- FIFO piecewise-linear arrival functions.
- Piecewise-constant score functions.
- Path function extension for forward and backward labels.
- Time-dependent graph data model.
- Synthetic graph generator.
- Loader for the bundled generated NY road-network files.
- Static lower-bound graph and Dijkstra heuristics.
- Deterministic feasibility checker and split-function pruning.
- Optional merge-breakpoint compression with explicit delta tracking.
- Forward/backward expansion engines.
- Shared bidirectional frontier state.
- Deterministic BiSCOPE runner.
- RL action space, state encoder, safe mask, rewards, policies, and environment.
- RL-guided BiSCOPE runner with deterministic fallback.
- Expert oracle, replay buffer, imitation-training harness, RL fine-tuning harness.
- Experiment, ablation, scalability, reporting, and plotting scripts.
- Reproducibility configs and command-line entry points.
- Original input graph data under `data/raw/`.

## Repository layout

```text
ril_biscope/
  core/          labels and direction enums
  functions/     piecewise functions, path pairs, split/merge optimizers
  graph/         TD graph model, synthetic generator, loader, lower-bound graph
  query/         immutable queries and query generator
  search/        deterministic BiSCOPE, pruning, expansion, retrieval, metrics
  rl/            safe action space, masks, encoders, policies, environment
  training/      expert oracle, replay buffer, imitation and RL harnesses
  evaluation/    experiment runners, reports, plots
  utils/         config, I/O, seed helpers
  cli/           command entry points
configs/         reproducible toy/small/full/training configs
data/raw/        bundled graph input data and manifest
docs/            attached Codex prompts
tests/           unit and smoke tests
```

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Optional extras:

```bash
pip install -e ".[plots,yaml,torch]"
```

The core package has no mandatory third-party runtime dependency.

## Run the toy benchmark

```bash
generate_synthetic_graph --config configs/toy.yaml --output-dir outputs/synthetic
generate_queries --config configs/toy.yaml --output-dir outputs/queries
run_biscope --config configs/toy.yaml --output-dir outputs/biscope
run_ril_biscope --config configs/toy.yaml --policy heuristic --output-dir outputs/ril_biscope
```

Expected outputs:

```text
outputs/
  synthetic/graph.json
  synthetic/stats.json
  queries/queries.json
  biscope/result.json
  ril_biscope/result.json
```

## Run experiments

```bash
run_experiments --config configs/small_synthetic.yaml --output-dir outputs/experiments
run_ablations --config configs/ablation.yaml --output-dir outputs/ablations
report_metrics \
  --input-csv outputs/experiments/per_query_results.csv \
  --output-csv outputs/reports/summary.csv \
  --output-json outputs/reports/summary.json
```

With matplotlib installed:

```bash
plot_results \
  --input-csv outputs/experiments/per_query_results.csv \
  --output-dir outputs/plots
```

## Train policies

The included training harnesses are safe, reproducible scaffolds. They log data and maintain mask invariants. A full torch policy can be plugged into the same interfaces.

```bash
train_imitation --output-dir outputs/imitation
train_rl --config configs/training.yaml --output-dir outputs/rl
```

## Use the bundled graph input data

The generated NY input files are included under `data/raw/`:

```text
nodes.csv.gz
edges_static.csv.gz
travel_time_functions.jsonl.gz
score_functions.jsonl.gz
manifest.json
README_generated.md
```

Smoke-load a subset:

```python
from ril_biscope.graph import DatasetLoader

loader = DatasetLoader("data/raw")
print(loader.graph_statistics())

graph = loader.load_generated_dataset(max_edges=1000)
print(graph.number_of_nodes(), graph.number_of_edges())
```

Full loading is supported but can require substantial memory because the manifest lists 264,346 nodes and 733,846 arcs.

## Seed control

Every generator, query builder, random policy, replay-buffer shuffle, and training harness accepts a seed. Config files place the top-level seed under `seed`. For Python-level reproducibility:

```python
from ril_biscope.utils import set_global_seed

set_global_seed(42)
```

## Correctness and safety invariants

- `FeasibilityChecker` is the only component that declares deterministic infeasibility.
- `SafeActionMask` blocks infeasible or absent actions.
- RL policies select from already-materialized candidate labels only.
- RL-guided search uses fallback when a policy raises, selects an invalid action, exhausts valid actions unexpectedly, nears a runtime deadline, or stops improving.
- Path retrieval verifies the final total-budget constraint.
- One-edge overlap is represented on labels through `extra_edge_used` and cannot be used twice along a branch.

## Test

```bash
pytest
```

## Data provenance note

`data/raw/README_generated.md` and `data/raw/manifest.json` describe the uploaded generated graph files. The original instruction prompts used to build this project are preserved in `docs/codex_prompts.md`.
