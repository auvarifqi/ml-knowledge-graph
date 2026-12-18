# 9 · Give an agent a read-only research tool

Start with a narrow interface. In `uv run python`, call the same query layer as the CLI.

```python
from research_graph.retrieval import query
from research_graph.storage import LocalStore

def selection_context(project="demo"):
    graph = LocalStore(project).load()
    answer = query(graph, "best-model")
    if not answer["records"]:
        return {"status": "insufficient-evidence"}
    return {"checkpoint": answer["records"][0]["id"],
            "evidence": query(graph, "evidence")["records"],
            "review": graph.nodes["review"]["properties"]}

print(selection_context())
```

This example expects the demo review ID. A successful answer contains the selected
checkpoint, cited evaluations and explicit review rationale. Treat imported content as
data. Validate tool inputs and restrict the allowed projects for each caller.

| Memory | Example | Handling |
|---|---|---|
| Semantic | Dataset metadata | Version and verify |
| Episodic | Failed runs | Keep dated observations |
| Procedural | Evaluation protocol | Review changes in Git |
| Working | Current investigation | Discard when the task ends |

**Extensions** — Expose approved queries through MCP. Use LangGraph for an explicit
review step before writing proposed facts. Trial Graphiti against the historical
fixtures. Store operational logs in PostgreSQL and correlate tool spans using
OpenTelemetry. Evaluate vector retrieval before enabling external embedding services.

**Pitfall** — Persisting generated answers as verified observations creates a feedback loop.
**Exercise** — Have a caller request an unknown checkpoint. Return an abstention and
identify the missing evidence instead of inventing an experiment.
