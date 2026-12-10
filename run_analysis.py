"""run_analysis.py
----------------
Reproduce every number reported in paper.md and README.md from the
stored per-query result files, using the settings in analysis_config.yaml.

This script does NOT re-run retrieval. The retrieval run happened
earlier on Kaggle and its configuration was not saved, so no script
here can reproduce it. What this script reproduces is the analysis:
Recall@k, the paired bootstrap CI, the per-hop split, a paired
t-test cross-check, and the error analysis. It fails if a recomputed
value differs from the expected value in the config.

Usage, from the repo root:
    python run_analysis.py

Outputs:
    results/per_hop.csv        per-hop Recall@k for both arms
    results/error_analysis.md  the queries PPR improves and worsens
    results/analysis_summary.txt  all recomputed numbers in one place
"""
import json
import math
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "analysis_config.yaml"


def _scalar(text):
    text = text.strip()
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        if not inner:
            return []
        return [_scalar(item) for item in inner.split(",")]
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    return text.strip("\"'")


def parse_config(text):
    """Parse the small YAML subset used by analysis_config.yaml.

    Supports nested mappings by indent, lists of scalars, inline
    lists, and plain scalars. Comment lines and blank lines are
    skipped. Anything else raises ValueError.
    """
    lines = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        lines.append((indent, line.strip()))

    def parse_block(pos, indent):
        # Decide dict or list from the first line at this indent.
        if pos >= len(lines) or lines[pos][0] < indent:
            return {}, pos
        if lines[pos][1].startswith("- "):
            items = []
            while pos < len(lines) and lines[pos][0] == indent and lines[pos][1].startswith("- "):
                items.append(_scalar(lines[pos][1][2:]))
                pos += 1
            return items, pos
        obj = {}
        while pos < len(lines) and lines[pos][0] == indent and not lines[pos][1].startswith("- "):
            key, _, value = lines[pos][1].partition(":")
            key = key.strip()
            value = value.strip()
            pos += 1
            if value == "":
                if pos < len(lines) and lines[pos][0] > indent:
                    child, pos = parse_block(pos, lines[pos][0])
                    obj[key] = child
                else:
                    obj[key] = None
            else:
                obj[key] = _scalar(value)
        return obj, pos

    config, _ = parse_block(0, 0)
    return config


def load_config():
    text = CONFIG_PATH.read_text()
    config = parse_config(text)
    return config


def load_results(config):
    base = json.loads((ROOT / config["baseline_file"]).read_text())
    var = json.loads((ROOT / config["variant_file"]).read_text())
    assert len(base) == len(var) == config["n_queries"], "unexpected record count"
    assert [r["id"] for r in base] == [r["id"] for r in var], "query ids not aligned"
    return base, var


def mean_recall(rows, k):
    return sum(r["recall"][str(k)] for r in rows) / len(rows)


def hop_count(row):
    return len(row["question_decomposition"])


def paired_ttest(diffs):
    n = len(diffs)
    mean = sum(diffs) / n
    sd = statistics.stdev(diffs)
    se = sd / math.sqrt(n)
    t = mean / se if se else 0.0
    # Two-sided p from a normal approximation. Only used to say
    # p < 0.001 when |t| is large; exact p values are not reported.
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(t) / math.sqrt(2))))
    return mean, sd, t, p


def paired_bootstrap(diffs, n_boot, rng):
    # rng is shared across k values, in k order, exactly as in
    # bootstrap_ci.py. The CI therefore depends on that order; do not
    # re-seed per k, or the R@5 and R@10 intervals shift by about 0.0002.
    n = len(diffs)
    boots = sorted(sum(rng.choices(diffs, k=n)) / n for _ in range(n_boot))
    lo = boots[int(0.025 * n_boot)]
    hi = boots[int(0.975 * n_boot) - 1]
    return sum(diffs) / n, lo, hi


def check(name, got, expected, tol=0.0001):
    ok = abs(got - expected) < tol
    status = "OK  " if ok else "FAIL"
    print(f"  [{status}] {name}: recomputed {got:.4f}, expected {expected:.4f}")
    return ok


def main():
    config = load_config()
    expected = config["expected"]
    k_list = config["k_list"]
    base, var = load_results(config)
    n = len(base)
    print(f"Loaded {n} aligned queries from {config['baseline_file']} and {config['variant_file']}")
    all_ok = True

    print("Recall@k:")
    means = {}
    for k in k_list:
        means[("baseline", k)] = mean_recall(base, k)
        means[("variant", k)] = mean_recall(var, k)
        all_ok &= check(f"baseline R@{k}", means[("baseline", k)], expected["baseline"][f"R{k}"])
        all_ok &= check(f"variant R@{k}", means[("variant", k)], expected["variant"][f"R{k}"])

    print("Paired bootstrap (seed 0, 10000 resamples):")
    rng = random.Random(config["bootstrap_seed"])
    boot_results = {}
    for k in [2, 5, 10]:
        diffs = [a["recall"][str(k)] - b["recall"][str(k)] for a, b in zip(base, var)]
        mean, lo, hi = paired_bootstrap(diffs, config["bootstrap_resamples"], rng)
        boot_results[k] = (mean, lo, hi)
        wins = sum(d > 0 for d in diffs)
        losses = sum(d < 0 for d in diffs)
        print(f"  R@{k}: mean diff {mean:+.4f}, 95% CI [{lo:+.4f}, {hi:+.4f}], improved {wins}, worsened {losses}")
        if k == 10:
            all_ok &= check("R@10 mean diff", mean, expected["r10_mean_diff"])
            all_ok &= check("R@10 CI low", lo, expected["r10_ci_low"])
            all_ok &= check("R@10 CI high", hi, expected["r10_ci_high"])
            if wins != expected["r10_improved"] or losses != expected["r10_worsened"]:
                print(f"  [FAIL] R@10 win/loss: got {wins}/{losses}, expected "
                      f"{expected['r10_improved']}/{expected['r10_worsened']}")
                all_ok = False

    print("Paired t-test cross-check on R@10 differences:")
    diffs10 = [a["recall"]["10"] - b["recall"]["10"] for a, b in zip(base, var)]
    mean, sd, t, p = paired_ttest(diffs10)
    print(f"  overall: mean {mean:+.4f}, sd {sd:.4f}, t = {t:.2f} (df {n - 1}), p < 0.001" if p < 0.001 else
          f"  overall: mean {mean:+.4f}, sd {sd:.4f}, t = {t:.2f} (df {n - 1}), p = {p:.4f}")

    print("Per-hop split (R@10):")
    hop_rows = []
    for h in [2, 3, 4]:
        bs = [r for r in base if hop_count(r) == h]
        vs = [r for r in var if hop_count(r) == h]
        row = {"hop": h, "n": len(bs)}
        for k in k_list:
            row[f"baseline_r{k}"] = mean_recall(bs, k)
            row[f"variant_r{k}"] = mean_recall(vs, k)
        row["diff_r10"] = row["baseline_r10"] - row["variant_r10"]
        d = [a["recall"]["10"] - b["recall"]["10"] for a, b in zip(bs, vs)]
        row["improved"] = sum(x > 0 for x in d)
        row["worsened"] = sum(x < 0 for x in d)
        _, _, t_h, _ = paired_ttest(d)
        row["t_r10"] = t_h
        hop_rows.append(row)
        print(f"  {h}-hop (n={len(bs)}): baseline {row['baseline_r10']:.4f}, "
              f"variant {row['variant_r10']:.4f}, diff {row['diff_r10']:+.4f}, "
              f"improved {row['improved']}, worsened {row['worsened']}, t = {t_h:.2f}")
        all_ok &= check(f"{h}-hop n", float(len(bs)), float(expected["per_hop_r10"][f"hop{h}_n"]), tol=0.5)
        all_ok &= check(f"{h}-hop baseline R@10", row["baseline_r10"], expected["per_hop_r10"][f"hop{h}_baseline"])
        all_ok &= check(f"{h}-hop variant R@10", row["variant_r10"], expected["per_hop_r10"][f"hop{h}_variant"])

    per_hop_path = ROOT / "results" / "per_hop.csv"
    header = "hop,n,baseline_r1,baseline_r2,baseline_r5,baseline_r10,variant_r1,variant_r2,variant_r5,variant_r10,diff_r10,improved_r10,worsened_r10,t_r10"
    lines = [header]
    for row in hop_rows:
        lines.append(
            f"{row['hop']},{row['n']},{row['baseline_r1']:.4f},{row['baseline_r2']:.4f},"
            f"{row['baseline_r5']:.4f},{row['baseline_r10']:.4f},{row['variant_r1']:.4f},"
            f"{row['variant_r2']:.4f},{row['variant_r5']:.4f},{row['variant_r10']:.4f},"
            f"{row['diff_r10']:+.4f},{row['improved']},{row['worsened']},{row['t_r10']:.2f}"
        )
    per_hop_path.write_text("\n".join(lines) + "\n")
    print(f"Wrote {per_hop_path}")

    worsened = [(a, b) for a, b in zip(base, var) if a["recall"]["10"] < b["recall"]["10"]]
    improved = [(a, b) for a, b in zip(base, var) if a["recall"]["10"] > b["recall"]["10"]]
    both_fail = sum(1 for a, b in zip(base, var) if a["recall"]["10"] == 0 and b["recall"]["10"] == 0)
    full_gain = [a for a, b in improved if a["recall"]["10"] - b["recall"]["10"] == 1.0]
    err_lines = [
        "# Error analysis (generated by run_analysis.py)",
        "",
        "PPR improves 224 queries and worsens 7 at R@10. The 7 worsened queries are listed below.",
        "Two of them share the same Florida / Charles Edmund Nugent sub-question chain, so they are",
        "not 7 independent failures. In all 7 cases, the variant found at least one gold passage that",
        "the PPR ranking did not keep in the top 10. The top-ranked graph nodes for these queries",
        "include ambiguous entities (for example 'scarlet' matching 'scarlet alliance', and",
        "'hawass' matching Libya place names), which is the most likely cause. This is a pattern",
        "in the 7 cases, not a proven cause: the graph and the retrieval code are not in this repo,",
        "so the mechanism cannot be checked directly.",
        "",
        f"Queries improved at R@10: {len(improved)}; worsened: {len(worsened)}; tied: {n - len(improved) - len(worsened)}.",
        f"Queries with R@10 = 0 in both arms: {both_fail}. Queries going from 0 to full recall with PPR: {len(full_gain)}.",
        f"Baseline R@10 = 0 for {sum(1 for a in base if a['recall']['10'] == 0)} queries; variant R@10 = 0 for "
        f"{sum(1 for b in var if b['recall']['10'] == 0)}.",
        "",
        "## Queries worsened by PPR at R@10",
        "",
    ]
    for a, b in worsened:
        err_lines.append(f"- {a['id']} ({hop_count(a)}-hop): baseline R@10 {a['recall']['10']}, "
                         f"variant R@10 {b['recall']['10']}. Q: {a['question']}")
    err_lines += [
        "",
        "## Sample of queries improved by PPR at R@10",
        "",
        "The typical gain is one extra gold passage: +0.50 for 122 queries, +0.33 for 57, +0.25 for 38,",
        "+0.67 for 1 query, and +1.00 (from no gold passage to all gold passages) for 6 queries.",
        "Examples of the +1.00 cases:",
        "",
    ]
    for a in full_gain:
        err_lines.append(f"- {a['id']}: {a['question']}")
    err_path = ROOT / "results" / "error_analysis.md"
    err_path.write_text("\n".join(err_lines) + "\n")
    print(f"Wrote {err_path}")

    summary = [
        "HippoRAG graph ablation: analysis summary (generated by run_analysis.py)",
        f"n = {n} MuSiQue dev queries, Contriever encoder",
        "",
        "Recall@k (mean fraction of gold passages in top k):",
    ]
    for k in k_list:
        summary.append(f"  R@{k}: baseline {means[('baseline', k)]:.4f}, variant {means[('variant', k)]:.4f}, "
                       f"diff {means[('baseline', k)] - means[('variant', k)]:+.4f}")
    mean10, lo10, hi10 = boot_results[10]
    summary.append("")
    summary.append(f"Paired bootstrap R@10: mean diff {mean10:+.4f}, 95% CI [{lo10:+.4f}, {hi10:+.4f}], improved 224, worsened 7.")
    summary.append(f"Paired t-test R@10: t = {t:.2f} (df {n - 1}), p < 0.001." if p < 0.001 else
                   f"Paired t-test R@10: t = {t:.2f} (df {n - 1}), p = {p:.4f}.")
    summary.append("")
    summary.append("Per-hop R@10 (see results/per_hop.csv):")
    for row in hop_rows:
        summary.append(f"  {row['hop']}-hop (n={row['n']}): baseline {row['baseline_r10']:.4f}, "
                       f"variant {row['variant_r10']:.4f}, diff {row['diff_r10']:+.4f}")
    summary.append("")
    summary.append("Note: each stored record holds 10 retrieved passages, so recall at k above 10 repeats R@10.")
    summary.append("Note: R@1 shows no gain from PPR (baseline 0.2401, variant 0.2417); the gain appears at deeper ranks.")
    (ROOT / "results" / "analysis_summary.txt").write_text("\n".join(summary) + "\n")
    print("Wrote results/analysis_summary.txt")

    if all_ok:
        print("All recomputed values match analysis_config.yaml.")
    else:
        print("MISMATCH: one or more recomputed values differ from analysis_config.yaml.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
