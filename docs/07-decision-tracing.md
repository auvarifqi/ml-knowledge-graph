# 7 · Make the decision auditable

An evaluation is an observation. A review is a choice under constraints. Keep
the evidence that existed at decision time separate from outcomes observed later.

```bash
uv run research-graph query evidence
uv run research-graph query best-model
uv run research-graph query test-results
uv run research-graph report --milestone M1
```

Expect two single-request validation evaluations as evidence. Test-set results appear
only after selection. A model can have strong accuracy and still miss the latency
budget. If both miss it the report records a deferral.

| Trace field | Where to find it |
|---|---|
| Actor and explicit rationale | Decision properties |
| Alternatives and chosen checkpoint | `CONSIDERS` and `SELECTS` |
| Latency requirement | `LIMITED_BY` |
| Comparable observations | `SUPPORTED_BY → REFERENCES` |
| Consequences | `RESULTS_IN` |
| Origin and trust | `source`, `kind`, `verified` |

**Pitfall** — Copying a test score into the selection rule leaks held-out information.
Keep observed actions and declared rationale. Never require private model reasoning.
**Exercise** — Tighten the budget in a separate experiment. Record the rejected
alternatives and the measurements that disqualified them.
