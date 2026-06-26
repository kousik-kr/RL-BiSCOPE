import csv

from ril_biscope.evaluation.reporting import summarize_results
from ril_biscope.graph import DatasetLoader


def test_dataset_loader_stats_and_subset():
    loader = DatasetLoader("data/raw")
    stats = loader.graph_statistics()
    assert stats["num_nodes"] == 264346
    graph = loader.load_generated_dataset(max_edges=5)
    assert graph.number_of_edges() == 5
    assert graph.number_of_nodes() >= 2


def test_reporting_summary(tmp_path):
    path = tmp_path / "results.csv"
    with open(path, "w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=["algorithm", "score", "runtime", "feasible", "expanded_labels"])
        writer.writeheader()
        writer.writerow({"algorithm": "deterministic", "score": 10, "runtime": 2, "feasible": True, "expanded_labels": 5})
        writer.writerow({"algorithm": "ril_heuristic", "score": 12, "runtime": 1, "feasible": True, "expanded_labels": 3})
    summary = summarize_results(str(path), str(tmp_path / "summary.csv"), str(tmp_path / "summary.json"), latex_path=str(tmp_path / "table.tex"))
    assert len(summary) == 2
    assert (tmp_path / "summary.csv").exists()
    assert (tmp_path / "table.tex").exists()
