# 2 · Twenty questions the graph must answer

Run `uv run research-graph query NAME` after the demo. Each command returns records,
links, provenance and a status. The [answer key](../src/research_graph/evaluation/__init__.py)
checks IDs independently of display labels.

| Question | NAME | Expected evidence |
|---|---|---|
| What does M1 investigate? | objective | Routing quality under a latency constraint |
| What was predicted? | hypotheses | Logistic regression improves F1 |
| Where did tickets come from? | data-sources | Two simulated channels |
| Which data version was registered? | dataset-lineage | SHA-256 and 48 rows |
| How was leakage limited? | splits | Fixed 24 / 12 / 12 split records |
| How was text represented? | preprocessing | Training-only TF-IDF |
| What was attempted? | experiments | Two completed runs |
| How were models fit? | training-methods | Naive Bayes and logistic regression |
| Which parameters were recorded? | configurations | Two estimator configurations |
| Which artifacts were produced? | checkpoints | `nb` and `lr` |
| Which request shapes ran? | inference-methods | Single and batch |
| Which benchmark was used? | benchmarks | Ticket suite version 1 |
| How did the decision change? | decision-history | Three assertion records |
| What did validation measure? | validation-results | Four evaluations, four metrics each |
| What happened on held-out data? | test-results | Two evaluations for the winner or no evidence |
| Which candidate qualified and won? | best-model | Winner or abstention |
| Which results supported the review? | evidence | Two single-request validation runs |
| What followed the decision? | outcomes | Evaluation complete or deferred |
| Which experiments failed? | failed-experiments | Insufficient evidence |
| What should we investigate next? | next-question | Ambiguous inputs from another source |

**Pitfall** — An empty result cannot establish that no failures occurred.
**Exercise** — Add a failed experiment to a separate named graph, then check
`query failed-experiments --name lab`. Document the evidence needed for a cause.
