"""Generate results/headline.csv from stored per-query outcomes.

Reads results/baseline_ppr.json (P1) and
results/variant_no_graph.json (B0). Computes mean Recall@k per
condition and paired bootstrap 95 percent intervals for the P1
minus B0 difference, 10,000 resamples, seed 0. No number is typed
by hand.

Usage: python make_headline_table.py
"""
import csv
import json
import random
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Bootstrap stream order k = 2, 5, 10 first, matching bootstrap_ci.py
# so those intervals reproduce results/bootstrap_ci.txt exactly.
K_LIST = [2, 5, 10, 1]


def recalls(path, k):
    data = json.loads(path.read_text())
    return [row["recall"][str(k)] for row in data]


def main():
    start = time.time()
    out = ROOT / "results" / "headline.csv"
    rng = random.Random(0)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["k", "n", "B0_no_graph_R_at_k", "P1_ppr_R_at_k",
                    "diff_P1_minus_B0", "bootstrap95_low",
                    "bootstrap95_high", "improved", "worsened", "tied"])
        rows = []
        for k in K_LIST:
            b0 = recalls(ROOT / "results" / "variant_no_graph.json", k)
            p1 = recalls(ROOT / "results" / "baseline_ppr.json", k)
            assert len(b0) == len(p1)
            diffs = [a - b for a, b in zip(p1, b0)]
            n = len(diffs)
            means = sorted(sum(rng.choices(diffs, k=n)) / n
                           for _ in range(10000))
            lo, hi = means[250], means[9749]
            improved = sum(1 for d in diffs if d > 0)
            worsened = sum(1 for d in diffs if d < 0)
            row = [k, n, round(sum(b0) / n, 4), round(sum(p1) / n, 4),
                   round(sum(diffs) / n, 4), round(lo, 4), round(hi, 4),
                   improved, worsened, n - improved - worsened]
            rows.append(row)
        for row in sorted(rows):
            w.writerow(row)
            print(row)
    print(f"Wrote {out} in {time.time() - start:.1f} seconds")


if __name__ == "__main__":
    main()
