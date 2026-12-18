# Research graph review checklist

Before merging a new research workflow, choose one question and trace an answer
from raw artifact to decision.

| Review area | A useful check |
|---|---|
| Scope | Each new relationship supports a named competency question. |
| Identity | A rerun has a new ID. Replaying identical inputs adds no duplicate edges. |
| Dataset | Capture the checksum, collection method, annotation policy and split membership. |
| Training | Record code revision, environment, seed, transformation fit scope and parameters. |
| Inference | Specify device, precision, request size, warm-up and timing boundary. |
| Evaluation | Compare like benchmark versions and identical splits. Give each metric a unit. |
| Provenance | Store artifact IDs and distinguish observations, statements and inferences. |
| Time | Preserve the previous assertion and test both sides of the correction boundary. |
| Decisions | List rejected options, selection constraint, supporting results and subsequent outcome. |
| Reports | Include negative results, uncertainty, unknowns and the next testable question. |
| Agent writes | Review proposed facts before promotion. Version new relationship types in Git. |
| Privacy | Keep raw examples, secrets and private reports outside the published repository. |

## Adapting to a new domain

For speech recognition, keep the experiment and selection paths. Replace tickets with
versioned audio manifests and split by speaker before training. Store word error rate
as a metric and declare that lower is better. Add language, channel and normalization
policy to the benchmark contract. Define a new selection rule and independent answer
key. Leave the ticket classifier as a regression fixture.

For large deployments, enforce unique keys and access control in the database,
store model artifacts outside the graph and retain immutable evidence links.
Use SHACL for an RDF projection when interoperability requires it.
