"""CLI: plot_results."""

from __future__ import annotations

import argparse

from ril_biscope.evaluation.plotting import generate_plots


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate experiment plots")
    parser.add_argument("--input-csv", required=True)
    parser.add_argument("--output-dir", default="outputs/plots")
    args = parser.parse_args()
    paths = generate_plots(args.input_csv, args.output_dir)
    print({"plots": paths})


if __name__ == "__main__":
    main()
