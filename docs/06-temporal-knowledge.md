# 6 · Reconstruct what was known

A baseline becomes effective at T0. At T1 a review closes its interval and selects
a candidate. Preserve the first assertion so an audit can replay what was known at T0.

| Record | Effective interval | Recorded interval |
|---|---|---|
| `baseline` | T0 onward | T0 to T1 |
| `baseline-closed` | T0 to T1 | T1 onward |
| `review` | T1 onward | T1 onward |

Intervals include their start and exclude their end. Use timezone-aware ISO 8601.
Run `uv run research-graph query decision-history` to find both timestamps. The audit
command always includes superseded records. For filtered views, supply both clocks.

```bash
uv run research-graph query evidence --valid-at 2000-01-01T00:00:00Z --known-at 2000-01-01T00:00:00Z
```

Expect `insufficient-evidence` before the project began. The following snippet in
`uv run python` illustrates a correction without assuming a particular run date.

```python
from research_graph.models import visible
from research_graph.storage import LocalStore
g = LocalStore("demo").load()
first = g.nodes["baseline"]
t0, t1 = first["recorded_at"], g.nodes["review"]["recorded_at"]
assert visible(first, t1, t0)
assert not visible(first, t1, t1)
assert visible(g.nodes["baseline-closed"], t0, t1)
```

**Pitfall** — Replacing the original row destroys the earlier knowledge state.
The kit versions assertions as nodes. For time-varying edges, create an assertion
node with its own interval and connect the endpoints through it.
**Exercise** — Model a correction learned a day after it took effect.
