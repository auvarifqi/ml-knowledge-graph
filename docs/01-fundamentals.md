# 1 · From experiment logs to research memory

A run log tells you how a model trained. A decision also needs the alternatives,
the constraint in force and the evidence the reviewer actually saw.

| Layer | Responsibility | Example |
|---|---|---|
| Ontology | Allowed concepts and links | An experiment produces a checkpoint |
| Knowledge graph | Specific records | `run-lr` produced `lr` |
| Context graph | History and decisions | The review compared two validation results |
| Retrieval | Select relevant evidence | Traverse from review to evaluation and metrics |
| Agent memory | Reuse prior work | Recall which experiments have already run |

Run `uv run research-graph demo` once from the repository root. Then run
`uv run research-graph query experiments`. Find `run-lr` and follow its `PRODUCES`
link to `lr` using `uv run research-graph query checkpoints`.

**Pitfall** — A checkpoint and its training method have different identities. Retraining
with the same method creates a new checkpoint.

**Exercise** — Sketch a path from a dataset version to a decision that used it. Compare
with the [modeling chapter](04-graph-modeling.md).
