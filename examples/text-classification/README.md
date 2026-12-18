# Experiment protocol · M1

**Question** — Which ticket classifier should we take forward under a 100 ms
single-request p95 budget?

**Collection** — The [CSV](tickets.csv) contains handwritten examples attributed to two
simulated channels. Each row has one of three intents, billing, access or delivery.
One capitalization variant is a deliberate duplicate. Removing it leaves eight train,
four validation and four test examples per class. The split column is fixed before fitting.

**Training** — Fit a fresh word TF-IDF vectorizer on the 24 training texts for each
estimator. Compare multinomial Naive Bayes and logistic regression with random state 42.
Configuration records contain estimator parameters and scikit-learn version.
Checkpoints are ephemeral in-memory objects. The graph retains the recipe and results.
For durable deployments store immutable artifact URIs and checksums.

**Benchmark** — Use the same 12 validation texts in two request shapes. Send one text
at a time, then all 12 together. Warm up once and time ten passes using a monotonic
nanosecond counter. Report nearest-rank p95 request latency and texts per second.
The timer covers feature extraction, prediction and collection of predictions.
Measure accuracy and unweighted mean of per-class F1 on the final pass.

**Decision** — Exclude any candidate above the single-request latency budget. Select
the highest validation macro F1, breaking exact ties in favor of Bayes. Run both request
shapes on the 12 held-out texts for that candidate only. If neither qualifies, record a
deferral and leave the test split unopened.

**Limitations** — Twelve examples per evaluation and ten batch requests provide
weak estimates. The CPU identifier describes the platform, not a controlled host.
Vary seed, hardware, traffic mix and sample size before making production claims.

**Exercise** — In a fresh run, add ambiguous held-out examples and compare the two
reports. The dataset digest should change. Preserve the old report and note that the
test sets are no longer directly comparable.
