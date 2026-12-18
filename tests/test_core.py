"""Run without third-party packages using unittest discovery."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from research_graph.demo import benchmark, run
from research_graph.evaluation import evaluate
from research_graph.ingestion import dataset, tickets
from research_graph.models import Graph, check_id, visible
from research_graph.reporting import context
from research_graph.retrieval import query


def fixture(method, rows):
    """Predictable test doubles exercise the protocol independently of sklearn."""
    assert len(rows) == 24 and all(row["split"] == "train" for row in rows)
    return lambda texts: ["access"] * len(texts), {"method": method}


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.graph = run(fixture)

    def test_competency(self):
        self.assertEqual(evaluate(self.graph)["passed"], 20)
        self.assertEqual(query(self.graph, "best-model")["records"][0]["id"], "nb")
        self.assertEqual(query(self.graph, "failed-experiments")["status"], "insufficient-evidence")
        self.assertEqual(len(self.graph.ids("MetricResult")), 24)
        self.assertEqual(len(self.graph.ids("DataSplit")), 3)
        self.assertEqual(self.graph.nodes[self.graph.ids("DatasetVersion")[0]]["properties"]["rows"], 48)

    def test_no_eligible_model(self):
        slow = {"f1": 1.0, "p95": 200.0, "rate": 5.0, "accuracy": 1.0}
        with patch("research_graph.demo.benchmark", return_value=slow) as mock:
            graph = run(fixture)
        self.assertEqual(mock.call_count, 4)
        self.assertEqual(query(graph, "best-model")["status"], "insufficient-evidence")
        self.assertEqual(query(graph, "test-results")["records"], [])
        self.assertEqual(evaluate(graph)["passed"], 20)

    def test_evidence_required(self):
        self.graph.edges.remove(("review", "SUPPORTED_BY", "comparison"))
        self.assertFalse(query(self.graph, "best-model")["records"])

    def test_unverified_or_unrelated_evidence(self):
        record = self.graph.nodes["comparison"]
        record["verified"] = False
        self.assertFalse(query(self.graph, "best-model")["records"])
        record["verified"] = True
        self.graph.edges.remove(("comparison", "REFERENCES", "nb-validation-single"))
        self.assertFalse(query(self.graph, "best-model")["records"])

    def test_times(self):
        original = self.graph.nodes["baseline"]
        earlier = original["recorded_at"]
        later = self.graph.nodes["review"]["recorded_at"]
        self.assertTrue(visible(original, later, earlier))
        self.assertFalse(visible(original, later, later))
        correction = self.graph.nodes["baseline-closed"]
        self.assertTrue(visible(correction, earlier, later))
        self.assertFalse(visible(correction, later, later))
        self.assertFalse(query(self.graph, "best-model", earlier, later)["records"])
        original["valid_until"] = earlier
        with self.assertRaises(ValueError):
            self.graph.validate()

    def test_report(self):
        report = context(self.graph, "M1")
        self.assertEqual(len(report["results"]), 6)
        self.assertEqual(report["sections"]["Decision evidence"],
                         ["lr-validation-single", "nb-validation-single"])
        self.assertEqual(report["sections"]["Next questions"], ["next"])
        with self.assertRaises(ValueError):
            context(self.graph, "no-such-milestone")

    def test_roundtrip(self):
        data = self.graph.dump()
        self.assertEqual(Graph.load(json.loads(json.dumps(data))).dump(), data)
        data["version"] = "9"
        with self.assertRaises(ValueError):
            Graph.load(data)

    def test_edges(self):
        for edge in [("nb", "PRODUCES", "lr"), ("nb", "RELATED_TO", "lr"),
                     ("review", "SELECTS", "ghost"), ("review", "SELECTS", "lr")]:
            with self.subTest(edge=edge), self.assertRaises(ValueError):
                self.graph.link(*edge)
                self.graph.validate()
            self.graph.edges.remove(edge)

    def test_identity(self):
        before = self.graph.dump()
        node = self.graph.nodes["nb"]
        self.graph.add(node)
        self.graph.link("review", "SELECTS", "nb")
        self.assertEqual(self.graph.dump(), before)
        with self.assertRaises(ValueError):
            self.graph.add(dict(node, label="conflict"))
        with self.assertRaises(ValueError):
            check_id("../escape")

    def test_invalid_records(self):
        for field, value in [("verified", 1), ("source", ""), ("kind", "invalid"),
                             ("properties", {"value": float("nan")}),
                             ("properties", {"value": True}), ("valid_from", "2020-01-01")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                graph = Graph.load(self.graph.dump())
                graph.nodes["nb-validation-single-f1"][field] = value
                graph.validate()

    def test_csv(self):
        path = Path("templates/dataset.csv")
        graph = Graph()
        dataset(graph, path, "2026-01-01T00:00:00Z")
        before = graph.dump()
        dataset(graph, path, "2026-01-02T00:00:00Z")
        self.assertEqual(graph.dump(), before)
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / "bad.csv"
            bad.write_text(path.read_text() + "004,Please fix my invoice,billing,synthetic,test\n")
            with self.assertRaisesRegex(ValueError, "leakage"):
                tickets(bad)

    def test_csv_keeps_sources_of_duplicate_texts(self):
        graph = Graph()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "channels.csv"
            path.write_text(
                "id,text,label,source,split\n"
                "1,Missing invoice,billing,email,train\n"
                "2,missing  INVOICE,billing,chat,train\n"
                "3,Missing invoice,billing,chat,train\n"
            )
            version, rows = dataset(graph, path, "2026-01-01T00:00:00Z")
            self.assertEqual(len(rows), 1)
            self.assertEqual(graph.nodes[version]["properties"]["rows"], 1)
            split = graph.related(version, "HAS_SPLIT")[0]
            self.assertEqual(graph.nodes[split]["properties"]["rows"], 1)
            sources = graph.related(version, "COLLECTED_FROM")
            self.assertEqual(sorted(graph.nodes[k]["label"] for k in sources), ["chat", "email"])
            before = graph.dump()
            dataset(graph, path, "2026-01-02T00:00:00Z")
            self.assertEqual(graph.dump(), before)

            # An earlier import kept only the first channel. Replay repairs its lineage.
            missing = next(k for k in sources if graph.nodes[k]["label"] == "chat")
            graph.edges.remove((version, "COLLECTED_FROM", missing))
            del graph.nodes[missing]
            dataset(graph, path, "2026-01-03T00:00:00Z")
            restored = graph.related(version, "COLLECTED_FROM")
            self.assertEqual(sorted(graph.nodes[k]["label"] for k in restored), ["chat", "email"])
            self.assertEqual(graph.nodes[version]["properties"]["rows"], 1)
            graph.validate()

    def test_metrics(self):
        rows = [dict(text="a", label="yes"), dict(text="b", label="no")]
        scores = benchmark(lambda batch: ["yes"] * len(batch), rows, "batch")
        self.assertAlmostEqual(scores["f1"], 1 / 3)
        self.assertEqual(scores["accuracy"], 0.5)
        self.assertGreater(scores["rate"], 0)
