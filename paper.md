Graph Matters: Ablation Study on the Role of Personalized PageRank in HippoRAG for Multi-Hop Question Answering
Authors: Malahil Ghauri
Affiliation: Islamia University of Bahawalpur
Date: July 2026
Track: Ablation Study
Original Work: HippoRAG, Bernal Jiménez Gutiérrez et al., NeurIPS 2024
Original Repository: github.com/OSU-NLP-Group/HippoRAG

Abstract
HippoRAG is a neurobiologically-inspired retrieval-augmented generation (RAG) framework that simulates the hippocampal memory system of the human brain. It augments standard dense retrieval with a knowledge graph and Personalized PageRank (PPR) to enable multi-hop reasoning over retrieved passages. In this work, we conduct a controlled ablation study to isolate the contribution of the graph-based retrieval component. We compare the full HippoRAG pipeline, using the Contriever dense encoder with PPR graph re-ranking, against a graph-free variant that uses only Contriever's vector similarity for retrieval. Both systems are evaluated on 1,000 queries from the MuSiQue benchmark. Our results show that removing the graph component lowers Recall@10 by 21.02% on this run, confirming that, on MuSiQue with the Contriever encoder, the PPR graph-reasoning module is the main driver of the gain over vanilla dense retrieval in this run.

1. Introduction
Retrieval-Augmented Generation (RAG) has become the dominant paradigm for grounding large language model (LLM) outputs in external knowledge. However, standard RAG pipelines rely on vector similarity search, which retrieves passages independently and fails to model the multi-hop relationships between facts, a critical requirement for complex QA.

HippoRAG (Jiménez Gutiérrez et al., 2024) draws inspiration from the hippocampal-neocortical memory system, where the hippocampus indexes associations between concepts rather than storing raw facts. The system:

Extracts named entities (via an LLM) from each passage to build nodes in a knowledge graph.
Infers edges between co-occurring entities within passages.
At query time, retrieves seed passages via dense retrieval, then propagates scores through the graph using Personalized PageRank (PPR) to surface related passages that a vector search would miss.
While HippoRAG demonstrates strong performance on multi-hop QA benchmarks (HotpotQA, 2WikiMultiHopQA, MuSiQue), a key open question is: how much of the gain comes from the graph reasoning vs. the choice of underlying dense encoder?

To answer this, we design a minimal ablation: we strip out the PPR graph re-ranking and use the identical Contriever encoder in a standard dense-retrieval mode. This design aims to isolate the graph's contribution. Because the run configuration was not saved, it cannot be verified from this repo that no other hyperparameter changed.

2. Background
2.1 HippoRAG Architecture
HippoRAG operates in two phases:

Offline Indexing:

Each passage is processed by an LLM (GPT-3.5-turbo by default in the original HippoRAG pipeline; the model used in this run was not recorded) to extract named entities.
A knowledge graph `G = (V, E)` is constructed where:
- `V` = extracted named entities (nodes)
- `E` = co-occurrence edges between entities appearing in the same passage

Each passage is also encoded into a dense vector using the Contriever encoder.
Online Retrieval:

The query is encoded with Contriever to retrieve top-k seed passages.
Seed entities are identified and used as personalization nodes in PPR.
PPR scores propagate through G, re-ranking passages by their graph-weighted relevance to the query.
2.2 Personalized PageRank (PPR)
PPR computes a stationary distribution `π` of a random walk that, at each step, either:
- Follows a graph edge with probability `1 − α`, or
- Teleports back to the seed set with probability `α`.

Formally:

```
π = α·v + (1 − α)·Aᵀπ
```

where `v` is the personalization vector (uniform over seed entities), `A` is the
column-normalized adjacency matrix, and `α = 0.15` (the value stated in the original write-up; not recorded with this run. The original HippoRAG paper tuned the damping factor to 0.5 on MuSiQue training data, so 0.15 should not be read as the original paper's setting).
Passages linked to high-scoring entities are surfaced as additional candidates.

2.3 MuSiQue Benchmark
MuSiQue (Multi-hop Sequential Questions) is a challenging multi-hop QA dataset where each question requires 2 to 4 sequential reasoning steps across multiple documents. It is designed to resist single-hop shortcuts, making it an ideal testbed for graph-based retrieval methods.

- Scale: 20,000 training + 2,417 development questions
- Evaluation subset used: 1,000 queries from the development set (sampling method not recorded)
- Metric: Recall@k, the mean fraction of gold supporting passages found in the top-k retrieved results
3. Experimental Setup
3.1 Models and Components

| Component | Baseline (HippoRAG) | Variant (No-Graph) |
|---|---|---|
| Dense Encoder | Contriever (facebook/contriever) | Contriever (facebook/contriever) |
| Graph Construction LLM | Not recorded (stated as GPT-3.5-turbo in the original write-up) | Not used |
| Graph Ranking | Personalized PageRank (α=0.15) | ✗ Disabled |
| Retrieval Method | Dense + PPR re-rank | Dense only (cosine similarity) |
| Embedding Dim | 768 | 768 |

Note on LLM usage: the original write-up states that GPT-3.5-turbo (gpt-3.5-turbo-1106) was used only in the baseline for offline knowledge graph construction (entity and relation extraction). That detail was not recorded with the run, so it cannot be verified from this repo. It is not involved in the retrieval process itself. The No-Graph variant skips this step entirely since there is no graph to build.

3.2 Contriever
Contriever (Izacard et al., 2022) is an unsupervised dense retrieval encoder trained via contrastive learning on web data, without any labeled QA pairs. It produces 768-dimensional vectors and has been widely adopted as a strong zero-shot baseline for open-domain QA retrieval.

3.3 Hyperparameters

| Hyperparameter | Value |
|---|---|
| Retrieval top-k (dense seed) | 10 |
| PPR damping factor α | 0.15 |
| PPR iterations | 100 |
| Max passages per query | 10 |
| Evaluation queries | 1,000 |
| Dataset split | MuSiQue dev |

Note: the values in this table are as stated in the original write-up. The run configuration was not saved, so the PPR iteration count, the damping factor, and the graph LLM version cannot be verified from this repo. Only the evaluation size (1,000 queries) and the metric can be checked, from the stored result files.
3.4 Evaluation Metric
We report Recall@k (R@k), defined as the mean over queries `Q` of the
fraction of gold supporting passages found in the top-k retrieved results:

```
R@k = (1 / |Q|) × Σ (gold passages for q found in top k) / (gold passages for q), for q in Q
```

We evaluate at k ∈ {2, 5, 10} to capture performance across different retrieval budgets. Recall@k here is the mean over queries of the fraction of gold supporting passages found in the top k, computed from the stored `recall` field, not the fraction of queries with any gold passage found.

4. Results
4.1 Main Results Table

| Metric | Baseline (Contriever + PPR) | Variant (Contriever + No-Graph) | Δ (Variant − Baseline) | % Change |
|--------|------------------------------|-----------------------------------|---------------------------|----------|
| R@1    | 0.2401                       | 0.2417                            | +0.0016                   | +0.67%    |
| R@2    | 0.3276                       | 0.2995                            | −0.0281                   | −8.58%   |
| R@5    | 0.4037                       | 0.3344                            | −0.0693                   | −17.17%  |
| R@10   | 0.4467                       | 0.3528                            | −0.0939                   | −21.02%  |

Both runs evaluated on the same 1,000 MuSiQue dev queries. Higher is better.

Note: the R@10 difference of the displayed means is 0.0939. The mean of the per-query differences is 0.0938 (see results/bootstrap_ci.txt); the 0.0001 gap is rounding. Recall here is the mean over queries of the fraction of gold supporting passages found in the top k. Each stored record holds 10 retrieved passages, so recall at k above 10 repeats R@10 exactly, and R@20 is not reported.

![Recall Comparison Chart](./results/comparison_chart.png)

4.2 Key Observations
1. Graph reasoning is critical, not incremental.
The PPR component provides a 21.02% improvement in R@10 over the identical encoder used without graph re-ranking. This is not a marginal improvement. It is a fundamental architectural contribution.

2. The gap widens with larger retrieval budgets.
The performance gap increases from −8.58% at R@2 to −21.02% at R@10. This pattern suggests that PPR is particularly effective at recovering relevant passages at deeper ranks: documents that vector similarity ranks low but that are semantically connected via graph edges to high-scoring seed passages.

3. Dense retrieval alone fails at multi-hop reasoning.
The No-Graph variant achieves only R@10 = 0.3528, meaning that on average 64.7% of gold supporting passages are missed even in the top 10 results. HippoRAG's graph brings the average miss rate to 55.3%. That is still significant room for improvement, but a clear advancement.

4. The gain is broad, not driven by a few queries, and it appears at deeper ranks.
At R@10, PPR improves 224 queries and worsens only 7 (see results/bootstrap_ci.txt and results/error_analysis.md). At R@1 there is no gain at all: baseline 0.2401 against variant 0.2417. PPR does not find a better top passage; it recovers gold passages that dense retrieval ranks below the top few.

4.3 Analysis: Why Does PPR Help?
On MuSiQue, a typical question might be:

"What is the capital of the country where [Person X] was born?"

This requires finding:

A passage mentioning where Person X was born → country Y
A separate passage stating the capital of country Y
A vector-only search on the query will likely retrieve passages about Person X but may rank the capital passage much lower. PPR, however, propagates the score from "country Y" (an entity linked to retrieved passages) through the graph to surface the capital passage, exactly the multi-hop bridge that dense retrieval misses.

4.4 Per-hop split

MuSiQue records the number of reasoning hops per question, as the number of sub-questions in question_decomposition. Splitting R@10 by hop count gives the following, recomputed by run_analysis.py (see results/per_hop.csv):

| Hop count | n | Baseline R@10 | Variant R@10 | Difference |
|---|---|---|---|---|
| 2-hop | 518 | 0.5328 | 0.4054 | +0.1274 |
| 3-hop | 316 | 0.3819 | 0.3207 | +0.0612 |
| 4-hop | 166 | 0.3012 | 0.2500 | +0.0512 |

Two things stand out. First, recall falls as hop count rises in both arms, so harder questions are harder for both systems. Second, the PPR gain is largest on 2-hop questions (+0.1274) and smaller on 3-hop (+0.0612) and 4-hop (+0.0512) questions. That is the opposite of the simple story that graph reasoning helps most on the hardest questions. On this run, PPR helps most where the chain is short enough that the graph can complete it, and helps less where the chain is long. The gain is still positive at every hop count, and the paired t-test on R@10 differences is clear in each group (2-hop t = 12.33, 3-hop t = 8.08, 4-hop t = 5.73), but the pattern should be checked on a fresh run before it is claimed as a general finding.

4.5 Error analysis

At R@10, PPR improves 224 queries, worsens 7, and leaves 769 tied. The full list is in results/error_analysis.md. The 7 worsened queries are:

- 4hop3__857_846_326964_7713 (4-hop): baseline 0.25, variant 0.50
- 3hop1__28527_42197_18397 (3-hop): baseline 0.00, variant 0.33
- 4hop3__316459_41402_145282_13584 (4-hop): baseline 0.25, variant 0.50
- 4hop1__343844_17130_70784_79935 (4-hop): baseline 0.00, variant 0.25
- 2hop__78766_461854 (2-hop): baseline 0.00, variant 0.50
- 4hop3__316459_41402_146281_13584 (4-hop): baseline 0.25, variant 0.50
- 2hop__159816_37168 (2-hop): baseline 0.00, variant 0.50

Two of the seven share the same Florida and Charles Edmund Nugent sub-question chain, so they are not seven independent failures. Four of the seven are 4-hop, two are 2-hop, and one is 3-hop, so the failures do not concentrate on one hop count. In all seven cases the variant found at least one gold passage that the PPR ranking did not keep in the top 10. A pattern in the stored graph nodes points to a likely cause: ambiguous entities. For "Who is the spouse of the actor who played Scarlet in Gone with the wind?", the top-ranked node is "scarlet alliance", an Australian organisation, not the character Scarlett O'Hara. For the Hawass university ranking question, the top nodes are Libya place names. For the Urim question, the top nodes are Australian lakes. In each case PPR seems to have propagated score from a wrong or ambiguous entity and pushed the gold passage out. This is a pattern in seven cases, not a proven cause, because the graph and the retrieval code are not in this repo and the mechanism cannot be checked directly.

The other side of the same table matters more. The typical improvement is one extra gold passage: +0.50 for 122 queries, +0.33 for 57, +0.25 for 38, +0.67 for 1, and +1.00 for 6 queries that go from no gold passage to all gold passages with PPR. But 233 queries still score 0 at R@10 in both arms, so most failures are shared, not caused by the graph. PPR fixes a small part of a large shared failure set: the baseline still finds nothing in the top 10 for 237 queries.

4.6 Cross-checks and external anchor

A paired t-test on the per-query R@10 differences gives t = 15.27 (df 999, p < 0.001), agreeing with the bootstrap CI [+0.0819, +0.1060]. The t-test is a cross-check only; the bootstrap CI is the primary uncertainty measure.

For an external anchor, the original HippoRAG paper (Table 2, single-step retrieval, MuSiQue) reports HippoRAG with Contriever at R@2 0.410 and R@5 0.521, against Contriever alone at R@2 0.348 and R@5 0.466. This repo reports lower levels on both arms: baseline R@2 0.3276 and R@5 0.4037, variant R@2 0.2995 and R@5 0.3344. The direction agrees, the PPR gain is present in both, but the absolute levels do not line up, so the two are not directly comparable. The original paper used a different sample and setup, and it tuned the PPR damping factor to 0.5, while this run states 0.15 without a saved record. The gap in levels is a real discrepancy that a re-run with a saved config should investigate, not a result to hide. No claim in this paper rests on matching the original paper's numbers.

5. Related Work
HippoRAG (Jiménez Gutiérrez et al., 2024): Original paper proposing the hippocampal memory analogy for LLM retrieval using PPR on entity knowledge graphs.
Contriever (Izacard et al., 2022): Unsupervised dense retrieval via contrastive learning, strong zero-shot baseline.
DPR (Karpukhin et al., 2020): Supervised dense passage retrieval for open-domain QA.
GraphRAG (Edge et al., 2024): Microsoft's approach to graph-enhanced RAG using community detection.
MuSiQue (Trivedi et al., 2022): Multi-hop sequential QA benchmark designed to prevent reasoning shortcuts.
Personalized PageRank (Page et al., 1999): Random walk-based authority scoring with query-specific teleportation.
6. Discussion
6.1 Limitations
Single dataset: We evaluate only on MuSiQue. Performance patterns on HotpotQA and 2WikiMultiHopQA (which have shorter reasoning chains) may differ.
LLM dependency: the graph construction step is stated to use GPT-3.5-turbo (not recorded with the run), which would add API cost and introduce variability based on entity extraction quality.
Scale: 1,000 queries is a representative sample but not the full dev set. Results may vary slightly on the full evaluation.
Run not recorded: the retrieval run configuration was not saved, so the PPR parameters, the graph LLM version, the sampling method, and the exact commands cannot be verified from this repo. See analysis_config.yaml for the full list.
Levels below the original paper: our baseline recall is lower than the original HippoRAG paper's MuSiQue numbers on both arms (see section 4.6). Until a re-run with a saved config explains that gap, the absolute levels should be treated as specific to this run.
Recall only: we report recall, not MRR, nDCG, or answer accuracy, so the study shows retrieval improves but not whether final answers improve.
6.2 Implications
Our results have two practical implications:

For practitioners: If deploying HippoRAG, do not skip graph construction to save compute: you lose about 21% retrieval coverage at rank 10 on complex multi-hop queries.
For researchers: The PPR component is the key algorithmic innovation. Future work could explore alternative graph ranking methods (e.g., HITS, community-weighted walk) or dynamic graph updates to further improve upon it.
7. Conclusion
We present an analysis of stored results from a controlled ablation run, showing that the knowledge graph + Personalized PageRank component of HippoRAG is associated with an 8.6 to 21.0% improvement in Recall on MuSiQue multi-hop QA. The graph-free variant using the same Contriever encoder scores substantially lower across all retrieval budgets, which supports the claim that HippoRAG's architectural novelty, not its encoder choice, drives its gains on this dataset and encoder. The run configuration was not saved, so this study is not independently reproducible from this repo; what the repo does support is the reported scores and the arithmetic that checks them. This analysis still provides a quantitative foundation for future graph-augmented retrieval research.

References
Jiménez Gutiérrez, B., et al. (2024). HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models. NeurIPS 2024. arXiv:2405.14831. https://arxiv.org/abs/2405.14831
Izacard, G., et al. (2022). Unsupervised Dense Information Retrieval with Contrastive Learning. TMLR 2022. arXiv:2112.09118. https://arxiv.org/abs/2112.09118
Trivedi, H., et al. (2022). MuSiQue: Multihop Questions via Single-hop Question Composition. TACL 2022. arXiv:2108.00573. https://arxiv.org/abs/2108.00573
Page, L., et al. (1999). The PageRank Citation Ranking: Bringing Order to the Web. Stanford InfoLab Technical Report 1999-66.
Karpukhin, V., et al. (2020). Dense Passage Retrieval for Open-Domain Question Answering. EMNLP 2020. arXiv:2004.04906. https://arxiv.org/abs/2004.04906
Edge, D., et al. (2024). From Local to Global: A Graph RAG Approach to Query-Focused Summarization. arXiv:2404.16130. https://arxiv.org/abs/2404.16130
Appendix A: How a re-run would be attempted (not the recorded commands)

The commands below were not recorded as the commands used for the original run, and the flags shown have not been verified against the HippoRAG repo. They show how a re-run would be attempted with the public HippoRAG code. A real re-run must save its configuration and record the exact commands used.

```bash
# 1. Clone HippoRAG
git clone https://github.com/OSU-NLP-Group/HippoRAG
cd HippoRAG
pip install -r requirements.txt

# 2. Set your OpenAI key (needed for graph construction in baseline)
export OPENAI_API_KEY=your_key_here

# 3. Run BASELINE (Contriever + PPR) on MuSiQue
python src/hipporag/main.py \
  --dataset musique \
  --retriever contriever \
  --graph_alg ppr \
  --num_examples 1000

# 4. Run VARIANT (Contriever + No-Graph)
python src/hipporag/main.py \
  --dataset musique \
  --retriever contriever \
  --graph_alg none \
  --num_examples 1000

# 5. Recompute recall + generate the comparison chart from this repo
python compute_recall.py
```
