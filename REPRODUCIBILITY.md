# Reproducibility

## Measured study scope

MuSiQue dev, n = 1,000 queries, Contriever encoder
(facebook/contriever, 768 dimensions). Conditions B0 and P1 are
defined in the README conditions table and paired on the same
1,000 queries. Recall@k is the mean over queries of the fraction of
gold supporting passages in the top k. Each stored record holds 10
retrieved passages, so recall above k = 10 repeats R@10 and is not
reported.

## Entry points

| Step | Command | Output |
|---|---|---|
| Recall and chart | python compute_recall.py | results/comparison_chart.png |
| Paired bootstrap | python bootstrap_ci.py | results/bootstrap_ci.txt |
| Full analysis | python run_analysis.py | results/per_hop.csv, results/error_analysis.md, results/analysis_summary.txt |
| Headline table | python make_headline_table.py | results/headline.csv |
| Tests | python -m pytest tests/ -q | test report |

run_analysis.py fails if a recomputed value differs from the
expected values in analysis_config.yaml. On 12 Dec 2026 all three
analysis commands were re-run locally and every value matched.

## Seeds and statistics

Paired bootstrap over queries, 10,000 resamples, seed 0, one random
stream across k = 2, 5, 10 in that order. Paired t-test is a
cross-check only. Hop count is the number of sub-questions in
question_decomposition.

## What the stored files do and do not establish

The scripts recompute scores from stored per-query outcomes. They
verify the arithmetic of every reported number. The retrieval run
that produced the two JSON files ran earlier on Kaggle and its
configuration was not saved: graph construction model, PPR alpha,
iteration count, query sampling seed, and package versions are
listed as not_recorded in analysis_config.yaml and are not restated
as fact anywhere in this repo. Retrieval latency and cost were not
recorded with the stored files, so no cost claim is made; the cost
table in the README covers the analysis recomputation, which runs
locally in seconds on CPU.

## Data licence

MuSiQue is released by its authors for research use; cite Trivedi
et al. 2022 for the dataset and Jimenez Gutierrez et al. 2024
(arXiv:2405.14831) for HippoRAG. Code here is MIT licensed, see
LICENSE.
