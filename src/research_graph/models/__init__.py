"""Portable graph records and ontology constraints."""

import json
import math
import re
from datetime import datetime, timezone

from research_graph import resource

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,159}")
KINDS = {"observation", "statement", "inference", "hypothesis", "decision", "outcome"}


def check_id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError(f"Invalid identifier {value!r}")
    return value


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Expected ISO timestamp")
    result = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    if result.tzinfo is None:
        raise ValueError("Use a timezone-aware timestamp")
    return result.astimezone(timezone.utc)


def visible(node, valid_at, known_at):
    """Both intervals are half-open. A missing end denotes infinity."""
    for at, start, end in [
        (valid_at, "valid_from", "valid_until"), (known_at, "recorded_at", "superseded_at")
    ]:
        if instant(at) < instant(node[start]) or (
            node.get(end) and instant(at) >= instant(node[end])
        ):
            return False
    return True


def typed(value, kind):
    if kind == "number":
        return type(value) in (float, int) and math.isfinite(value)
    if kind == "integer":
        return type(value) is int and value >= 0
    return kind == "string" and isinstance(value, str) and bool(value.strip())


def ontology():
    path = resource("ontology/ml-research.yaml", "ontology.yaml")
    try:
        import yaml

        from research_graph.ingestion.contract import Ontology
    except ImportError:  # The bundled YAML uses the JSON subset for offline inspection.
        schema = json.loads(path.read_text())
    else:
        schema = Ontology.model_validate(yaml.safe_load(path.read_text())).model_dump()
    for name, props in schema["entities"].items():
        check_id(name)
        if not set(props.values()) <= {"string", "integer", "number"}:
            raise ValueError(f"Invalid property type in {name}")
    for name, rule in schema["relationships"].items():
        if (not re.fullmatch("[A-Z_]+", name) or len(rule) not in (2, 3)
                or any(t not in schema["entities"] for t in rule[:2])
                or (len(rule) == 3 and rule[2] != 1)):
            raise ValueError(f"Invalid relationship {name}")
    return schema


class Graph:
    def __init__(self):
        self.schema = ontology()
        self.nodes = {}
        self.edges = set()

    def add(self, node):
        key = check_id(node["id"])
        if key in self.nodes and self.nodes[key] != node:
            raise ValueError(f"Conflicting record {key}. Use a new version ID.")
        self.nodes[key] = node

    def link(self, source, relation, target):
        self.edges.add((check_id(source), check_id(relation), check_id(target)))

    def related(self, key, relation, reverse=False):
        return sorted(a if reverse else b for a, r, b in self.edges
                      if r == relation and (b if reverse else a) == key)

    def ids(self, entity):
        return sorted(k for k, n in self.nodes.items() if n["type"] == entity)

    def validate(self):
        for key, node in self.nodes.items():
            fields = self.schema["entities"].get(node["type"])
            attrs = node["properties"]
            if fields is None or set(attrs) != set(fields) or any(
                not typed(attrs[p], kind) for p, kind in fields.items()
            ):
                raise ValueError(f"Invalid properties for {key}")
            if node["kind"] not in KINDS or type(node["verified"]) is not bool:
                raise ValueError(f"Invalid provenance for {key}")
            if not all(typed(node[p], "string") for p in ("label", "source")):
                raise ValueError(f"Missing source or label for {key}")
            for start, end in [("valid_from", "valid_until"), ("recorded_at", "superseded_at")]:
                lower = instant(node[start])
                if node.get(end) is not None and instant(node[end]) <= lower:
                    raise ValueError(f"Invalid interval for {key}")
        seen = set()
        for a, rel, b in self.edges:
            if a not in self.nodes or b not in self.nodes:
                raise ValueError(f"Dangling edge {a} {rel} {b}")
            rule = self.schema["relationships"].get(rel)
            if not rule or [self.nodes[a]["type"], self.nodes[b]["type"]] != rule[:2]:
                raise ValueError(f"Invalid edge {a} {rel} {b}")
            if len(rule) == 3 and (a, rel) in seen:
                raise ValueError(f"Cardinality exceeded for {a} {rel}")
            seen.add((a, rel))
        for entity, required in {
            "Evaluation": ("EVALUATED_ON", "INFERRED_WITH", "USES_SPLIT"),
            "MetricResult": ("MEASURES",),
        }.items():
            for key in self.ids(entity):
                if any((key, rel) not in seen for rel in required):
                    raise ValueError(f"Incomplete {entity} {key}")
        return self

    def dump(self):
        self.validate()
        return {"version": self.schema["version"], "nodes": list(self.nodes.values()),
                "edges": [list(e) for e in sorted(self.edges)]}

    @classmethod
    def load(cls, data):
        graph = cls()
        if data["version"] != graph.schema["version"]:
            raise ValueError("Migrate snapshot to current ontology version")
        for node in data["nodes"]:
            graph.add(node)
        for edge in data["edges"]:
            graph.link(*edge)
        return graph.validate()
