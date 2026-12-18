"""Train on one split, select on validation, open the test split once."""

import json
import platform
import statistics
import sys
from datetime import datetime, timezone
from math import ceil
from time import perf_counter_ns

from research_graph import resource
from research_graph.ingestion import dataset
from research_graph.models import Graph

BUDGET = 100.0
METHODS = {"nb": "Multinomial Naive Bayes", "lr": "Logistic regression"}
UNITS = {"f1": "macro F1", "accuracy": "fraction", "p95": "ms/request", "rate": "texts/s"}


def now():
    return datetime.now(timezone.utc).isoformat()


def train(method, rows):
    import sklearn
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.pipeline import make_pipeline

    estimator = MultinomialNB() if method == "nb" else LogisticRegression(random_state=42)
    pipeline = make_pipeline(TfidfVectorizer(), estimator)
    pipeline.fit([r["text"] for r in rows], [r["label"] for r in rows])
    return pipeline.predict, {"sklearn": sklearn.__version__, **estimator.get_params()}


def benchmark(predict, rows, mode):
    texts = [row["text"] for row in rows]
    expected = [row["label"] for row in rows]
    requests = [[text] for text in texts] if mode == "single" else [texts]
    times = []
    for repetition in range(11):
        predicted = []
        for batch in requests:
            start = perf_counter_ns()
            predicted.extend(predict(batch))
            if repetition:  # First pass warms caches.
                times.append(max(1, perf_counter_ns() - start) / 1e6)
    predicted = [str(item) for item in predicted]
    if len(predicted) != len(expected):
        raise ValueError("Incomplete predictions")
    pairs = list(zip(expected, predicted))
    scores = []
    for label in sorted(set(expected) | set(predicted)):
        correct = sum(a == b == label for a, b in pairs)
        scores.append(2 * correct / (expected.count(label) + predicted.count(label)))
    return {
        "accuracy": sum(a == b for a, b in pairs) / len(pairs),
        "f1": statistics.mean(scores),
        "p95": sorted(times)[ceil(0.95 * len(times)) - 1],
        "rate": len(rows) * 10 * 1000 / sum(times),
    }


def run(trainer=train, clock=now):
    graph = Graph()
    link = graph.link
    started = clock()
    version, rows = dataset(graph, resource("examples/text-classification/tickets.csv",
                                            "tickets.csv"), started)
    splits = {s: [r for r in rows if r["split"] == s] for s in ["train", "validation", "test"]}

    def add(key, entity, label, *, kind="observation", source="protocol",
            verified=True, start=None, **props):
        stamp = start or clock()
        graph.add(dict(id=key, type=entity, label=label, properties=props, kind=kind,
                       source=source, verified=verified, valid_from=stamp, recorded_at=stamp))

    add("protocol", "Document", "Ticket routing protocol", uri="examples/text-classification/README.md")
    add("project", "Project", "Ticket routing")
    add("M1", "Milestone", "Select a routing baseline")
    add("question", "ResearchQuestion", "Which classifier meets our single-request budget?")
    add("hypothesis", "Hypothesis", "Logistic regression improves macro F1 over Bayes",
        kind="hypothesis", verified=False)
    link("project", "ASKS", "question")
    link("project", "TRACKS", "M1")
    link("question", "PROPOSES", "hypothesis")
    add("collection", "CollectionMethod", "Handwritten synthetic tickets")
    add("labels", "Annotation", "One intent per ticket")
    link(version, "COLLECTED_VIA", "collection")
    link(version, "ANNOTATED_BY", "labels")
    add("tfidf", "PreprocessingMethod", "Lowercase word TF-IDF fit on training texts")
    add("classifier", "Model", "Ticket classifier")
    add("cpu", "Hardware", f"{platform.machine()} / {sys.platform}")
    add("suite", "Benchmark", "Ticket intent benchmark", version="1")
    add("single", "InferenceMethod", "One ticket per request")
    add("batch", "InferenceMethod", "All split texts per request")
    add("vectorized", "Optimization", "Batch vectorization")
    link("batch", "OPTIMIZED_BY", "vectorized")
    add("budget", "Constraint", "Maximum single-request p95", max_ms=BUDGET)
    for metric, unit in UNITS.items():
        add(metric, "Metric", metric, unit=unit)

    predictors = {}
    validation = {}

    def evaluate(method, split, mode):
        key = f"{method}-{split}-{mode}"
        values = benchmark(predictors[method], splits[split], mode)
        add(key, "Evaluation", key, split=split, source="run-" + method)
        link(method, "EVALUATED_BY", key)
        for rel, target in [("EVALUATED_ON", "suite"), ("INFERRED_WITH", mode),
                            ("USES_SPLIT", version + "-" + split), ("RUNS_ON", "cpu")]:
            link(key, rel, target)
        for metric, value in values.items():
            result = key + "-" + metric
            add(result, "MetricResult", metric, value=value, source=key)
            link(key, "REPORTS", result)
            link(result, "MEASURES", metric)
        return values

    for method, name in METHODS.items():
        run_id = "run-" + method
        predictors[method], config = trainer(method, splits["train"])
        add(run_id, "Experiment", f"Fit {name}", status="completed")
        add("method-" + method, "TrainingMethod", name)
        add("config-" + method, "Configuration", "Estimator parameters",
            parameters=json.dumps(config, sort_keys=True))
        add(method, "Checkpoint", name, artifact=f"memory://{run_id}", source=run_id)
        for rel, target in [("TESTS", "hypothesis"), ("USES_DATASET", version),
                            ("TRAINS_ON", version + "-train"), ("PREPROCESSES_WITH", "tfidf"),
                            ("TRAINED_WITH", "method-" + method), ("CONFIGURED_BY", "config-" + method),
                            ("PRODUCES", method)]:
            link(run_id, rel, target)
        link(method, "INSTANCE_OF", "classifier")
        validation[method] = evaluate(method, "validation", "single")
        evaluate(method, "validation", "batch")

    # Two record-time versions of the baseline preserve what was known before review.
    add("baseline", "Decision", "Initial baseline", kind="decision", actor="protocol",
        rationale="Start with Bayes before comparing candidates")
    link("baseline", "SELECTS", "nb")
    eligible = [m for m in METHODS if validation[m]["p95"] <= BUDGET]
    winner = max(eligible, key=lambda m: validation[m]["f1"], default=None)
    rationale = ("Highest validation macro F1 within the single-request p95 budget. "
                 "Bayes wins an exact tie." if winner else "No candidate met the p95 budget.")
    reviewed = clock()
    original = graph.nodes["baseline"]
    original["superseded_at"] = reviewed
    graph.add({**original, "id": "baseline-closed", "recorded_at": reviewed,
               "valid_until": reviewed, "superseded_at": None})
    link("baseline-closed", "SELECTS", "nb")
    add("review", "Decision", "Validation review", kind="decision", actor="selection rule",
        rationale=rationale, start=reviewed)
    link("review", "SUPERSEDES", "baseline-closed")
    link("review", "LIMITED_BY", "budget")
    add("comparison", "Evidence", "Comparable single-request evaluations")
    link("review", "SUPPORTED_BY", "comparison")
    for method in METHODS:
        link("review", "CONSIDERS", method)
        link("comparison", "REFERENCES", method + "-validation-single")
    if winner:
        link("review", "SELECTS", winner)
        evaluate(winner, "test", "single")
        evaluate(winner, "test", "batch")
    add("outcome", "Outcome", "Held-out evaluation complete" if winner else "Selection deferred",
        kind="outcome", source="review")
    link("review", "RESULTS_IN", "outcome")
    delta = validation["lr"]["f1"] - validation["nb"]["f1"]
    add("finding", "ResearchFinding", f"Validation F1 difference (LR minus NB) {delta:+.4f}",
        source="comparison", kind="inference", verified=False)
    for method in METHODS:
        link("finding", "DERIVED_FROM", method + "-validation-single")
    add("next", "ResearchQuestion", "Does the result hold on ambiguous tickets from a new source?",
        source="finding", kind="hypothesis", verified=False)
    link("finding", "SUGGESTS", "next")
    add("report", "MilestoneReport", "Routing baseline report", uri="M1.md", source="review")
    link("report", "SUMMARIZES", "M1")
    link("report", "CITES", "protocol")
    link("report", "DOCUMENTS", "review")
    return graph.validate()
