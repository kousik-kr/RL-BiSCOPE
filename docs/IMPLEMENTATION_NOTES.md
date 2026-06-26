# Implementation notes

The attached 42 Codex prompts are preserved in `docs/codex_prompts.md`.

This repository implements the requested full-stack scaffold with runnable deterministic and RL-guided toy workflows. Large-scale algorithmic variants such as learned neural-policy optimization are represented by stable interfaces and safe harnesses so future research code can be plugged in without changing the deterministic safety boundary.

Smoke-tested commands:

```bash
pytest
python -m ril_biscope.cli.run_biscope --config configs/toy.yaml --output-dir outputs/biscope
python -m ril_biscope.cli.run_ril_biscope --config configs/toy.yaml --output-dir outputs/ril_biscope
python -m ril_biscope.cli.run_experiments --config configs/small_synthetic.yaml --output-dir outputs/experiments
```
