# 4 · Model paths around research questions

```mermaid
flowchart LR
    E[Experiment] -->|USES_DATASET| V[DatasetVersion]
    E -->|PRODUCES| C[Checkpoint]
    C -->|EVALUATED_BY| B[Evaluation]
    B -->|REPORTS| R[MetricResult]
    R -->|MEASURES| M[Metric]
    D[Decision] -->|SUPPORTED_BY| A[Evidence]
    A -->|REFERENCES| B
    D -->|SELECTS| C
```

A dataset-impact query walks backward from a version to experiments, then forward
to checkpoints. The same checkpoint may have multiple evaluations. Keeping each
evaluation separate preserves split, request shape and benchmark identity.

```python
from research_graph.storage import LocalStore

graph = LocalStore("demo").load()
version = graph.ids("DatasetVersion")[0]
for experiment in graph.related(version, "USES_DATASET", reverse=True):
    print(experiment, graph.related(experiment, "PRODUCES"))
```

Run the snippet in `uv run python`. Expect `run-lr` and `run-nb` with one checkpoint each.
Use [the Cypher recipes](../queries/research.cypher) to explore the same paths in Neo4j.
Neo4j stores entity type in `entity`, record data in `payload` and typed relationships
as native edges. Local storage uses a directed NetworkX multigraph.

**Pitfall** — Using `RELATED_TO` hides which direction a dependency runs.
**Exercise** — Find the evaluations that depend on the training split. Explain why
dependency alone cannot establish that removing a row would improve performance.
