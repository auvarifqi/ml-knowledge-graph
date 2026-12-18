# 8 · Retrieve evidence for a task

Use a typed query for a known research question. Use text search when the vocabulary
is uncertain. The local search ranks labels and properties by TF-IDF cosine similarity,
then attaches one-hop neighbors. It searches the full snapshot, including historical
records. Apply the temporal query before presenting current facts.

```bash
uv run research-graph search vectorization
uv run research-graph query inference-methods
uv run research-graph query validation-results
```

Expect a text match on `vectorized` and a link to `batch`. Compare that with the
typed query, which returns both inference methods even though only one mentions
batch optimization.

For an agent asking why a checkpoint won, select the review, the budget, both
validation evaluations and their metric results. Include IDs, timestamps and sources.
Reserve the remaining context budget for a caveat or an unresolved question.

**Pitfall** — A high text similarity score does not verify a claim.
**Exercise** — Search for a synonym absent from the records. Log the miss before
adding embeddings. Compare Recall@5 under the same evidence labels.
