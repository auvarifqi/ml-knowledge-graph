"""Deterministic questions over a named project snapshot."""

from datetime import datetime, timezone

from research_graph.models import instant, visible

TYPES = {
    "objective": "ResearchQuestion",
    "hypotheses": "Hypothesis",
    "data-sources": "DataSource",
    "dataset-lineage": "DatasetVersion",
    "splits": "DataSplit",
    "preprocessing": "PreprocessingMethod",
    "experiments": "Experiment",
    "training-methods": "TrainingMethod",
    "configurations": "Configuration",
    "checkpoints": "Checkpoint",
    "inference-methods": "InferenceMethod",
    "benchmarks": "Benchmark",
    "decision-history": "Decision",
}
QUESTIONS = [*TYPES, "validation-results", "test-results", "best-model", "evidence",
             "outcomes", "failed-experiments", "next-question"]


def follow(graph, keys, *relations):
    for relation in relations:
        keys = sorted({v for k in keys for v in graph.related(k, relation)})
    return keys


def query(graph, question, valid_at=None, known_at=None):
    """Return records with one-hop context and explicit evidence IDs."""
    if question not in QUESTIONS:
        raise ValueError(f"Unknown question {question}")
    now = datetime.now(timezone.utc).isoformat()
    valid_at, known_at = valid_at or now, known_at or now

    def current(k):
        return visible(graph.nodes[k], valid_at, known_at)

    def traverse(keys, *relations, verified=False):
        def usable(key):
            return current(key) and (not verified or graph.nodes[key]["verified"])

        keys = [k for k in keys if usable(k)]
        for relation in relations:
            keys = [v for v in follow(graph, keys, relation) if usable(v)]
        return keys

    decisions = traverse(graph.ids("Decision"))
    evidence = traverse(decisions, "SUPPORTED_BY", "REFERENCES")
    if question == "decision-history":
        # History is the full audit trail, including superseded assertions.
        keys = sorted(graph.ids("Decision"), key=lambda k: (instant(graph.nodes[k]["recorded_at"]), k))
    elif question == "objective":
        keys = traverse(graph.ids("Project"), "ASKS")
    elif question == "best-model":
        # A citation for another candidate cannot support a selection.
        winners = set()
        cited = set()
        for decision in decisions:
            evaluations = traverse([decision], "SUPPORTED_BY", "REFERENCES", verified=True)
            for checkpoint in traverse([decision], "SELECTS", verified=True):
                if set(evaluations).intersection(graph.related(checkpoint, "EVALUATED_BY")):
                    winners.add(checkpoint)
                    cited.update(evaluations)
        keys = sorted(winners) if len(winners) == 1 else []
        evidence = sorted(cited) if keys else []
    elif question == "evidence":
        keys = evidence
    elif question == "outcomes":
        keys = follow(graph, decisions, "RESULTS_IN")
    elif question == "next-question":
        keys = traverse(graph.ids("ResearchFinding"), "SUGGESTS")
    elif question == "failed-experiments":
        keys = [k for k in graph.ids("Experiment") if graph.nodes[k]["properties"]["status"] == "failed"]
    elif question.endswith("-results"):
        keys = [k for k in graph.ids("Evaluation")
                if graph.nodes[k]["properties"]["split"] == question.split("-")[0]]
    else:
        keys = graph.ids(TYPES[question])
    history = question == "decision-history"
    rows = []
    for key in keys:
        if not history and not current(key):
            continue
        links = [(rel, b) for a, rel, b in sorted(graph.edges)
                 if a == key and (history or current(b))]
        row = dict(graph.nodes[key], links=links)
        if row["type"] == "Evaluation":
            row["metrics"] = {b: graph.nodes[b]["properties"]["value"]
                              for rel, b in links if rel == "REPORTS"}
        rows.append(row)
    return {"status": "ok" if rows else "insufficient-evidence",
            "records": rows,
            "evidence": [k for k in evidence if current(k)] if question == "best-model" else []}


def search(graph, text, limit=5):
    """Rank text matches and add one-hop graph neighbors."""
    from sklearn.feature_extraction.text import TfidfVectorizer

    keys = sorted(graph.nodes)
    if not keys:
        return []
    docs = [graph.nodes[k]["label"] + " " + str(graph.nodes[k]["properties"]) for k in keys]
    vectorizer = TfidfVectorizer()
    vectors = vectorizer.fit_transform(docs)
    scores = (vectors @ vectorizer.transform([text]).T).toarray().ravel()
    return [dict(id=keys[i], score=float(scores[i]), source=graph.nodes[keys[i]]["source"],
                 neighbors=sorted({a if b == keys[i] else b for a, _, b in graph.edges
                                   if keys[i] in (a, b)}))
            for i in scores.argsort()[::-1][:limit] if scores[i] > 0]
