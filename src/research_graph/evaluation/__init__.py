"""Independent answer keys for the bundled teaching scenario."""

from research_graph.demo import BUDGET
from research_graph.retrieval import QUESTIONS, query


def evaluate(graph):
    versions = graph.ids("DatasetVersion")
    if len(versions) != 1:
        raise ValueError("Run evaluate on the bundled demo graph")
    version = versions[0]
    singles = ["lr-validation-single", "nb-validation-single"]
    eligible = [m for m in ("nb", "lr")
                if graph.nodes[m + "-validation-single-p95"]["properties"]["value"] <= BUDGET]
    winner = max(eligible, key=lambda m: graph.nodes[m + "-validation-single-f1"]["properties"]["value"],
                 default=None)
    expected = {
        "objective": ["question"], "hypotheses": ["hypothesis"],
        "data-sources": [version + "-source-0", version + "-source-1"],
        "dataset-lineage": [version],
        "splits": [version + "-" + split for split in ("train", "validation", "test")],
        "preprocessing": ["tfidf"], "experiments": ["run-lr", "run-nb"],
        "training-methods": ["method-lr", "method-nb"],
        "configurations": ["config-lr", "config-nb"], "checkpoints": ["lr", "nb"],
        "inference-methods": ["batch", "single"], "benchmarks": ["suite"],
        "decision-history": ["baseline", "baseline-closed", "review"],
        "validation-results": singles + [s.replace("single", "batch") for s in singles],
        "test-results": [winner + "-test-" + mode for mode in ("batch", "single")] if winner else [],
        "best-model": [winner] if winner else [], "evidence": singles, "outcomes": ["outcome"],
        "failed-experiments": [], "next-question": ["next"],
    }
    checks = {}
    for name in QUESTIONS:
        answer = query(graph, name)
        checks[name] = sorted(r["id"] for r in answer["records"]) == sorted(expected[name]) and (
            answer["status"] == ("ok" if expected[name] else "insufficient-evidence"))
    return {"passed": sum(checks.values()), "total": len(checks), "checks": checks,
            "provenance_coverage": sum(bool(n["source"]) for n in graph.nodes.values()) / len(graph.nodes)}
