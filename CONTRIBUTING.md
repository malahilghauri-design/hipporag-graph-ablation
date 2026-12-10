# Contributing to hipporag-graph-ablation

This repo is an analysis of stored results, not the retrieval pipeline itself.
The two JSON files in `results/` come from an earlier run, and the run
configuration was not saved. Keep it that honest.

## How to run the checks

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
python compute_recall.py
python bootstrap_ci.py
python -m pytest tests/ -q
```

`compute_recall.py` and `bootstrap_ci.py` only read the saved per-query
results. They check the arithmetic of the reported scores. They do not re-run
indexing or retrieval.

## Rules for changes

- Every number must trace to the stored result files or to a run you actually
  did. Never write a result number before you have run it, and never adjust a
  number to hit a target.
- If you change a number in the README or paper.md, say which file and which
  command produced it.
- Run details that were not recorded stay marked as not recorded. Do not
  restate them as fact.
- Do not use em dashes or en dashes in any markdown or SVG file. Use commas,
  colons, or the word "to" for ranges.
- Keep the write-up in the voice of a student reporting her own work: plain,
  specific, and short.
- If you re-run the retrieval experiment, save the configuration and the exact
  commands used, and record them in the README provenance section.
