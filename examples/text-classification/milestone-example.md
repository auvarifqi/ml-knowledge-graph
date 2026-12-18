# M1 · Select a routing baseline

*Illustrative excerpt. Generate your measured report with `uv run research-graph demo`.*

## Collection and training

Two simulated channels yielded 48 distinct labeled texts. We reserved 12 for
validation and 12 for the final evaluation. Runs `run-nb` and `run-lr` each used the
same 24 training examples. See [the source data](tickets.csv).

## Review

| Decision input | Record to inspect |
|---|---|
| Maximum single-request p95 of 100 ms | `budget` |
| Bayes validation evidence | `nb-validation-single` |
| Logistic regression validation evidence | `lr-validation-single` |
| Comparison and selected candidate, if eligible | `review` |

Batch throughput answers a capacity question. The review uses single-request latency
because each incoming ticket must receive a timely response.

## Next question

Does the result hold on ambiguous tickets from a new source? See `next`.
No failed training runs were recorded. This leaves the failure rate unknown.
