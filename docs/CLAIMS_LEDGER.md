# Claims Ledger

Scope of the measured study: MuSiQue dev, n = 1,000 queries,
Contriever encoder, two conditions paired on the same queries.
Per-query records are stored in results/baseline_ppr.json (P1) and
results/variant_no_graph.json (B0), so every statistic below
rebuilds from stored outcomes without rerunning retrieval. Analysis
was re-run locally on 12 Dec 2026: run_analysis.py confirmed every
expected value in analysis_config.yaml, and compute_recall.py
regenerated results/comparison_chart.png.

| Claim | Evidence | Status |
|---|---|---|
| P1 R@10 is 0.4467 and B0 R@10 is 0.3528 | results/analysis_summary.txt; results/headline.csv | Supported |
| P1 gain at R@10 is +0.0938, paired bootstrap 95 percent CI [+0.0819, +0.1060] | results/bootstrap_ci.txt | Supported |
| P1 improves 224 queries and worsens 7 at R@10, ties 769 | results/error_analysis.md | Supported |
| At R@1 there is no gain: P1 0.2401, B0 0.2417 | results/analysis_summary.txt | Supported negative result |
| Gain is largest at 2-hop (+0.1274, n = 518) and smaller at 3-hop (+0.0612, n = 316) and 4-hop (+0.0512, n = 166) | results/per_hop.csv | Supported |
| 233 queries score R@10 = 0 in both conditions | results/error_analysis.md | Supported |
| Graph reasoning is the main driver of HippoRAG gains in general | One run, one dataset, one encoder | Not claimed at that strength |
| Retrieval run settings such as graph construction model and PPR alpha | Not recorded with the stored files; listed in analysis_config.yaml under not_recorded | Not claimed |

Statistics: paired bootstrap over queries, 10,000 resamples, seed 0.
Paired t-test cross-check at R@10: t = 15.27, df 999, p < 0.001.
The bootstrap interval is the primary uncertainty measure.
