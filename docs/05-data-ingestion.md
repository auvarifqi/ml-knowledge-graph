# 5 · Bring your own research

Keep private data outside the repository. Import labels, source descriptions and
artifact references only after checking that sharing them is appropriate.

## Register a labeled CSV

```bash
uv run research-graph import-csv templates/dataset.csv --name lab
uv run research-graph query dataset-lineage --name lab
```

Use UTF-8 with the exact [header](../templates/dataset.csv). IDs are stable strings.
Split values are `train`, `validation` and `test`. The importer hashes original bytes,
normalizes case and whitespace for duplicate detection, drops repeated equivalent
examples and rejects label conflicts or duplicate text across splits. If the same
ticket appears in chat and email, it counts once in its split and the version links
to both sources. Inspect the printed version ID. Re-importing identical bytes keeps
the existing version and restores source links missed by earlier imports.
A different export produces a new digest even if its semantics are unchanged.

## Connect an existing run

Save a working copy of [experiment.jsonl](../templates/experiment.jsonl) outside Git.
Before the first import, add a second outgoing edge to the first record, replacing
`VERSION_ID` with the digest-prefixed ID returned above.

```json
{"relation":"USES_DATASET","target":"VERSION_ID"}
```

```bash
uv run research-graph import-jsonl /path/to/runs.jsonl --name lab
uv run research-graph query experiments --name lab
```

Expect `trial-01` linked to its training method and the registered version. Forward
references within a file are allowed. Every target must exist by validation time.
A failed import leaves the stored snapshot unchanged. Repeating identical records
and links is safe. Use a new ID to record a revised assertion.

## Record a milestone

Use [the decision template](../templates/decision.json) as a single compact JSONL
line. Link the decision to candidate checkpoints, evidence and an outcome. Add
`MilestoneReport → SUMMARIZES → Milestone` and `MilestoneReport → DOCUMENTS → Decision`.
Then run `uv run research-graph report --milestone M1 --name lab` for a milestone
whose ID is `M1`. Missing sections explicitly indicate insufficient evidence.

**Pitfall** — File paths alone can point to different bytes over time.
**Exercise** — Change one ticket in a private copy and register both versions.
Trace which version each run actually used.
