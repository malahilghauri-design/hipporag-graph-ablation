# HippoRAG Ablation: Graph vs. No-Graph Retrieval on MuSiQue

Controlled ablation study isolating the contribution of Personalized
PageRank (PPR) graph reasoning in [HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG)
(Jiménez Gutiérrez et al., NeurIPS 2024) on the MuSiQue multi-hop QA benchmark.

📄 **[Read the full paper →](./paper.md)**

## Key Finding

On this setup (MuSiQue dev, n=1,000, Contriever), removing PPR graph reasoning
lowers Recall@10 from 0.4467 to 0.3528: **−9.4 points absolute (−21.02% relative)**.
A paired bootstrap over the 1,000 queries gives a 95% CI of [+0.082, +0.106] for
the R@10 gain from PPR (see `results/bootstrap_ci.txt`). At R@10, PPR improves
224 queries and worsens only 7. At R@1 there is no gain (0.2401 vs 0.2417), so
the gain appears at deeper ranks. This is one run on one
dataset with one encoder, so it supports, but does not by itself establish, that
graph reasoning is the main driver of HippoRAG's gains.

## Results (n=1,000 queries, MuSiQue dev)

| Metric | Contriever + PPR (Baseline) | Contriever Only (Variant) | Δ |
|--------|------------------------------|------------------------------|---|
| R@1    | 0.2401                       | 0.2417                       | +0.67% |
| R@2    | 0.3276                       | 0.2995                       | −8.58% |
| R@5    | 0.4037                       | 0.3344                       | −17.17% |
| R@10   | 0.4467                       | 0.3528                       | −21.02% |

Recall is the mean over queries of the fraction of gold supporting passages
found in the top k. Each stored record holds 10 retrieved passages, so recall
at k above 10 repeats R@10 and is not reported.

![Recall Comparison Chart](./results/comparison_chart.png)

## Per-hop split (R@10)

| Hop count | n | Baseline | Variant | Difference |
|---|---|---|---|---|
| 2-hop | 518 | 0.5328 | 0.4054 | +0.1274 |
| 3-hop | 316 | 0.3819 | 0.3207 | +0.0612 |
| 4-hop | 166 | 0.3012 | 0.2500 | +0.0512 |

The gain is largest on 2-hop questions and smaller on 3-hop and 4-hop ones.
See paper.md section 4.4 and `results/per_hop.csv`. A paired t-test on the
R@10 differences gives t = 15.27 (df 999, p < 0.001), agreeing with the
bootstrap CI. See paper.md section 4.6 for the external anchor: our recall
levels are lower than the original HippoRAG paper's MuSiQue numbers on both
arms, so the two are not directly comparable.

## Repository Structure
See docs/ARCHITECTURE.md for the data flow.
```
hipporag-graph-ablation/
├── README.md               # this file
├── paper.md                 # full write-up (abstract, method, related work, analysis)
├── compute_recall.py         # recomputes Recall@k and regenerates the chart
├── bootstrap_ci.py           # paired bootstrap CIs from stored results
├── run_analysis.py           # full analysis run: recall, bootstrap, per-hop, t-test, error analysis
├── analysis_config.yaml      # settings and expected values for run_analysis.py
├── requirements.txt
├── requirements-dev.txt      # test-only dependencies
├── CONTRIBUTING.md
├── tests/test_results.py     # tests that recompute the reported scores
├── docs/ARCHITECTURE.md      # data flow and architecture diagram
├── docs/architecture.svg     # architecture diagram
└── results/
    ├── baseline_ppr.json         # per-query results, Contriever + PPR
    ├── variant_no_graph.json     # per-query results, Contriever only
    ├── bootstrap_ci.txt          # paired bootstrap CIs (from bootstrap_ci.py)
    ├── comparison_chart.png      # generated bar chart
    ├── per_hop.csv               # per-hop Recall@k (from run_analysis.py)
    ├── error_analysis.md         # queries PPR improves and worsens (from run_analysis.py)
    └── analysis_summary.txt      # all recomputed numbers in one place
```

## How to Reproduce

```bash
git clone https://github.com/malahilghauri-design/hipporag-graph-ablation.git
cd hipporag-graph-ablation
pip install -r requirements.txt
python compute_recall.py
```

This recomputes Recall@2/5/10 directly from the stored per-query result files
and regenerates `results/comparison_chart.png`.

```
python bootstrap_ci.py
```

This computes paired bootstrap confidence intervals from the same stored files
and writes `results/bootstrap_ci.txt`.

```
python run_analysis.py
```

This runs the full analysis from `analysis_config.yaml`: Recall@1/2/5/10,
the paired bootstrap, the per-hop split, a paired t-test cross-check, and
the error analysis. It writes `results/per_hop.csv`,
`results/error_analysis.md`, and `results/analysis_summary.txt`, and it
fails if a recomputed value differs from the expected value in the config.

```
pip install -r requirements-dev.txt
python -m pytest tests/ -q
```

This recomputes the reported Recall@k values and the R@10 mean difference
from the stored files, and checks the docs for em and en dashes.

**Verification run.** On 9 Dec 2026 the three commands above were run locally
against the stored files. `compute_recall.py` printed baseline 0.3276, 0.4037,
0.4467 and variant 0.2995, 0.3344, 0.3528, exactly as reported.
`bootstrap_ci.py` regenerated `results/bootstrap_ci.txt` byte-identical to the
stored file, including the R@10 CI [+0.0819, +0.1060] and the counts 224
improved and 7 worsened. `run_analysis.py` confirmed every expected value in
`analysis_config.yaml`, including R@1 and the per-hop split.

**What this does and does not verify.** Both scripts only read the saved
per-query results. They check the arithmetic of the reported scores. They do
not re-run indexing or retrieval, so they cannot independently verify the
retrieval experiment itself.

## Scope and Limitations

- Single run, single dataset (MuSiQue dev), single encoder (Contriever); no
  seed or hyperparameter variation.
- The generation script and run configuration behind the two JSON files are
  not in this repo. See Provenance below.
- Percent drops in the table are relative; absolute differences are in
  `results/bootstrap_ci.txt`. The R@1 row shows a small gain for the variant
  (+0.0016 absolute); the table reports the change from baseline to variant,
  so the sign is positive there.
- The original HippoRAG paper reports higher MuSiQue recall on both arms
  (see paper.md section 4.6). The absolute levels here are specific to
  this run and its unrecorded configuration.

## Provenance

- Retrieval run: Not available. The two JSON files in `results/` come from an earlier run on Kaggle, and no run configuration was saved.
- Based on HippoRAG's original pipeline and code (OSU-NLP-Group). 
My contribution: running the two configurations (with and without PPR) on
  MuSiQue, the Python 3.12 patches, `compute_recall.py`, `bootstrap_ci.py`,
  and the write-up in `paper.md`.

## Citation

Built on top of [HippoRAG](https://github.com/OSU-NLP-Group/HippoRAG) (NeurIPS 2024):

> Jiménez Gutiérrez, B., et al. (2024). *HippoRAG: Neurobiologically Inspired
> Long-Term Memory for Large Language Models.* NeurIPS 2024. arXiv:2405.14831.
> https://arxiv.org/abs/2405.14831
