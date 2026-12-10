"""Tests for hipporag-graph-ablation.

Every test recomputes from the stored per-query result files. Nothing here
re-runs retrieval: the retrieval run itself is not in this repo, so these
tests check the arithmetic of the reported scores, not the experiment.

Run from the repo root:
    python -m pytest tests/ -q
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
K_LIST = [2, 5, 10]

EXPECTED = {
    "baseline": {2: 0.3276, 5: 0.4037, 10: 0.4467},
    "variant": {2: 0.2995, 5: 0.3344, 10: 0.3528},
}
EXPECTED_R10_MEAN_DIFF = 0.0938
EXPECTED_R10_CI = (0.0819, 0.1060)


def load(name):
    with open(RESULTS / name) as f:
        return json.load(f)


def mean_recall(rows, k):
    return sum(row["recall"][str(k)] for row in rows) / len(rows)


def test_files_hold_1000_aligned_records():
    base = load("baseline_ppr.json")
    var = load("variant_no_graph.json")
    assert len(base) == 1000
    assert len(var) == 1000
    assert [row["id"] for row in base] == [row["id"] for row in var]


def test_recall_matches_reported_values():
    base = load("baseline_ppr.json")
    var = load("variant_no_graph.json")
    for k in K_LIST:
        assert abs(mean_recall(base, k) - EXPECTED["baseline"][k]) < 0.0001
        assert abs(mean_recall(var, k) - EXPECTED["variant"][k]) < 0.0001


def test_mean_r10_diff_matches_bootstrap_file():
    base = load("baseline_ppr.json")
    var = load("variant_no_graph.json")
    diffs = [
        a["recall"]["10"] - b["recall"]["10"] for a, b in zip(base, var)
    ]
    mean_diff = sum(diffs) / len(diffs)
    assert abs(mean_diff - EXPECTED_R10_MEAN_DIFF) < 0.0001


def test_bootstrap_ci_file_agrees_with_reported_ci():
    text = (RESULTS / "bootstrap_ci.txt").read_text()
    match = re.search(
        r"R@10: mean diff \(PPR - no-graph\) = \+0\.0938, "
        r"95% CI \[\+0\.0819, \+0\.1060\]",
        text,
    )
    assert match is not None
    lo, hi = EXPECTED_R10_CI
    assert lo <= EXPECTED_R10_MEAN_DIFF <= hi


def test_comparison_chart_exists():
    chart = RESULTS / "comparison_chart.png"
    assert chart.exists()
    assert chart.stat().st_size > 0


def test_no_em_or_en_dashes_in_docs():
    for name in ["paper.md", "README.md", "docs/ARCHITECTURE.md"]:
        text = (ROOT / name).read_text()
        assert "\u2014" not in text, f"em dash found in {name}"
        assert "\u2013" not in text, f"en dash found in {name}"


def test_r1_matches_reported_values():
    base = load("baseline_ppr.json")
    var = load("variant_no_graph.json")
    assert abs(mean_recall(base, 1) - 0.2401) < 0.0001
    assert abs(mean_recall(var, 1) - 0.2417) < 0.0001


def test_per_hop_split():
    import csv

    path = RESULTS / "per_hop.csv"
    assert path.exists()
    with open(path) as f:
        rows = list(csv.DictReader(f))
    assert [int(r["hop"]) for r in rows] == [2, 3, 4]
    assert sum(int(r["n"]) for r in rows) == 1000
    expected = {2: (0.5328, 0.4054), 3: (0.3819, 0.3207), 4: (0.3012, 0.2500)}
    for r in rows:
        hop = int(r["hop"])
        assert abs(float(r["baseline_r10"]) - expected[hop][0]) < 0.0001
        assert abs(float(r["variant_r10"]) - expected[hop][1]) < 0.0001
    assert sum(int(r["improved_r10"]) for r in rows) == 224
    assert sum(int(r["worsened_r10"]) for r in rows) == 7


def test_error_analysis_lists_seven_worsened():
    text = (RESULTS / "error_analysis.md").read_text()
    assert "Queries improved at R@10: 224; worsened: 7" in text
    worsened_ids = [
        "4hop3__857_846_326964_7713",
        "3hop1__28527_42197_18397",
        "4hop3__316459_41402_145282_13584",
        "4hop1__343844_17130_70784_79935",
        "2hop__78766_461854",
        "4hop3__316459_41402_146281_13584",
        "2hop__159816_37168",
    ]
    for qid in worsened_ids:
        assert qid in text, f"worsened query {qid} missing from error analysis"


def test_recall_above_10_repeats_r10():
    # Each stored record holds 10 retrieved passages, so the stored
    # recall at k above 10 must equal R@10. R@20 is therefore not a
    # separate result and is not reported.
    base = load("baseline_ppr.json")
    var = load("variant_no_graph.json")
    for rows in (base, var):
        for row in rows:
            assert row["recall"]["20"] == row["recall"]["10"]
            assert row["recall"]["15"] == row["recall"]["10"]
