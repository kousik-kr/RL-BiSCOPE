"""CLI: report_metrics."""

from __future__ import annotations

import argparse

from ril_biscope.evaluation.reporting import summarize_results


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize experiment CSV logs")
    parser.add_argument("--input-csv", required=True)
    parser.add_argument("--output-csv", default="outputs/reports/summary.csv")
    parser.add_argument("--output-json", default="outputs/reports/summary.json")
    parser.add_argument("--latex-path", default=None)
    args = parser.parse_args()
    summaries = summarize_results(args.input_csv, args.output_csv, args.output_json, latex_path=args.latex_path)
    print({"rows": len(summaries), "output_csv": args.output_csv, "output_json": args.output_json})


if __name__ == "__main__":
    main()
