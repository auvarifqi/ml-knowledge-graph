"""CSV ingestion keeps raw text out of the knowledge graph."""

import csv
import hashlib
import json
from collections import Counter
from io import StringIO

from research_graph.models import check_id


def tickets(path):
    digest, rows, _ = _read_tickets(path)
    return digest, rows


def _read_tickets(path):
    raw = path.read_bytes()
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    columns = ["id", "text", "label", "source", "split"]
    if reader.fieldnames != columns:
        raise ValueError(f"Expected columns {columns}")
    rows, texts, seen = {}, {}, {}
    sources = set()
    for row in reader:
        if None in row or not all(v and v.strip() for v in row.values()):
            raise ValueError(f"Incomplete CSV line {reader.line_num}")
        row = {k: v.strip() for k, v in row.items()}
        key = check_id(row["id"])
        if row["split"] not in {"train", "validation", "test"}:
            raise ValueError(f"Bad split for {key}")
        if key in seen and seen[key] != row:
            raise ValueError(f"Conflicting row {key}")
        seen[key] = row
        sources.add(row["source"])
        text = " ".join(row["text"].casefold().split())
        if text in texts:
            if texts[text] != (row["label"], row["split"]):
                raise ValueError(f"Label conflict or split leakage for {key}")
            continue
        rows[key] = row
        texts[text] = (row["label"], row["split"])
    if not rows:
        raise ValueError("Empty dataset")
    return hashlib.sha256(raw).hexdigest(), list(rows.values()), sources


def dataset(graph, path, recorded_at):
    digest, rows, sources = _read_tickets(path)
    version = "tickets-" + digest
    source = f"sha256:{digest}"

    def add(key, entity, label, **props):
        graph.add(dict(id=key, type=entity, label=label, properties=props,
                       source=source if key != "tickets" else "dataset-registry",
                       kind="observation", verified=True,
                       recorded_at=recorded_at, valid_from=recorded_at))

    if "tickets" not in graph.nodes:
        add("tickets", "Dataset", "Labeled texts")
    if version not in graph.nodes:
        add(version, "DatasetVersion", path.name, sha256=digest, rows=len(rows))
        graph.link("tickets", "HAS_VERSION", version)
        for split, count in Counter(r["split"] for r in rows).items():
            add(f"{version}-{split}", "DataSplit", split, rows=count)
            graph.link(version, "HAS_SPLIT", f"{version}-{split}")

    # Re-importing an older snapshot restores missing sources without renumbering them.
    known = {graph.nodes[k]["label"] for k in graph.related(version, "COLLECTED_FROM")}
    index = 0
    for name in sorted(sources - known):
        while f"{version}-source-{index}" in graph.nodes:
            index += 1
        key = f"{version}-source-{index}"
        add(key, "DataSource", name)
        graph.link(version, "COLLECTED_FROM", key)
    return version, rows


def records(graph, path):
    """Each JSONL row holds a node and optional outgoing edges. Forward links are allowed."""
    from research_graph.ingestion.contract import Record

    for line in path.read_text().splitlines():
        if line.strip():
            record = Record.model_validate(json.loads(line))
            graph.add(record.model_dump(exclude={"edges"}, exclude_none=True))
            for edge in record.edges:
                graph.link(record.id, edge.relation, edge.target)
    return graph.validate()
