import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

from research_graph.demo import run
from research_graph.evaluation import evaluate
from research_graph.ingestion import records
from research_graph.models import Graph
from research_graph.reporting import render
from research_graph.retrieval import QUESTIONS, query, search
from research_graph.storage import LocalStore, Neo4jStore


@pytest.fixture(scope="module")
def project():
    return run()


def test_ml_workflow(project, tmp_path):
    store = LocalStore("example", tmp_path)
    store.save(project)
    graph = store.load()
    assert graph.dump() == project.dump()
    assert evaluate(graph)["passed"] == 20
    assert search(graph, "vectorization")[0]["id"] == "vectorized"
    assert search(graph, "unrecognizedkeyword") == []
    result = query(graph, "best-model")
    assert len(result["records"]) == 1
    winner = result["records"][0]["id"]
    assert graph.related(winner, "EVALUATED_BY") == sorted(
        [f"{winner}-{s}-{m}" for s in ("validation", "test") for m in ("single", "batch")]
    )
    report = render(graph, "M1")
    assert "Insufficient evidence" in report
    assert "review" in report and "Next questions" in report
    for key in graph.ids("Evaluation"):
        assert key in report
        assert f"{graph.nodes[key + '-f1']['properties']['value']:.4f}" in report


def test_records(tmp_path):
    graph = Graph()
    path = Path("templates/experiment.jsonl")
    records(graph, path)
    before = graph.dump()
    records(graph, path)
    assert before == graph.dump()
    assert graph.related("trial-01", "TRAINED_WITH") == ["bayes"]
    node = json.loads(Path("templates/decision.json").read_text())
    bad = tmp_path / "bad.jsonl"
    bad.write_text(json.dumps(dict(node, verified="true")))
    with pytest.raises(ValueError):
        records(graph, bad)


@pytest.mark.skipif(not os.getenv("NEO4J_PASSWORD"), reason="No test database configured")
def test_neo4j_parity(project, tmp_path):
    name = "test-" + uuid4().hex
    remote = Neo4jStore(name)
    local = LocalStore(name, tmp_path)
    try:
        remote.save(project)
        remote.save(project)
        local.save(project)
        a, b = local.load(), remote.load()
        assert a.edges == b.edges and a.nodes == b.nodes
        for question in QUESTIONS:
            assert query(a, question) == query(b, question)
        assert render(a, "M1") == render(b, "M1")
    finally:
        remote.save(Graph())
