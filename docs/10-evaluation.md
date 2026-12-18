# 10 · Evaluate answers and evidence

```bash
uv run research-graph evaluate
uv run pytest -q
```

Expect 20 passing checks on a fresh demo. The evaluator compares returned IDs and
abstention status with a scenario answer key. It recomputes selection from validation
metrics. The tests also cover temporal boundaries, conflicting identities and invalid
edges. Set up Neo4j to run backend parity tests.

| Measure | How to compute it |
|---|---|
| Competency coverage | Correct answers divided by registered questions |
| Provenance coverage | Nodes with a source divided by nodes |
| Entity resolution precision | Correct merges divided by attempted merges on labeled pairs |
| Relationship precision | Correct edges divided by reviewed edges |
| Temporal accuracy | Correct answers for paired valid and recorded times |
| Recall@K | Relevant evidence IDs retrieved in top K divided by all relevant IDs |
| Context precision | Relevant supplied items divided by all supplied items |
| Task success | Completed research tasks divided by attempts |
| Cost and latency | Tokens per answer and p95 elapsed retrieval time |

The CLI measures the first two. A source field establishes traceability, not truth.
For agent experiments, hold questions, evidence labels, model and token budget fixed.
Compare no memory, vector retrieval, graph traversal, hybrid retrieval and hybrid
retrieval with temporal history. Report failures, uncertainty and latency alongside
accuracy. No agent benchmark numbers are bundled.

**Pitfall** — Fitting the retrieval policy on the same questions used for reporting
overstates performance.
**Exercise** — Reserve five unseen questions, including a corrected fact, a multi-run
comparison and a question that should be unanswered.
