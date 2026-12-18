# 3 · Treat the ontology as a contract

Begin with a question. To ask which experiments depend on a dataset revision, give
the revision its own identity. A dataset name alone cannot distinguish two exports.

Open [the schema](../ontology/ml-research.yaml). It uses the JSON subset of YAML.
Each entity maps required property names to scalar types. All nodes also carry
an ID, type, label, source, verification flag, kind and two time intervals.
The JSONL importer uses Pydantic for the envelope and the ontology for domain checks.

```yaml
entities:
  MetricResult:
    value: number
relationships:
  MEASURES: [MetricResult, Metric, 1]
```

The final `1` caps outgoing `MEASURES` links per result. The validator additionally
requires one for each metric result. IDs are stable within a named project.
Unknown properties and relationships fail validation.

Run `uv run research-graph validate`. Expect schema version `1.0.0` and counts for
the selected snapshot. An empty store validates the schema alone.

**Pitfall** — Adding a required field breaks old snapshots. Provide a migration and
[record the change](../ontology/CHANGELOG.md) before bumping the schema version.
**Exercise** — Model training energy as a metric in joules. Explain why this needs
a new metric instance and no new entity type.
