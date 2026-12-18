# Knowledge Graph for ML Research

**A practical guide and Python starter kit for ML researchers and engineers.**

A team has two classifiers, six benchmark runs and one milestone review. Three months
later, someone asks why a particular checkpoint won. Can they find the exact dataset,
compare the alternatives and recover the decision without rerunning training?

Build that history from scratch with 49 synthetic support tickets, a CPU and Python.
Then adapt the same graph to your own experiments.

[Quickstart](#quickstart) · [20 research questions](docs/02-competency-questions.md) · [Ontology](ontology/ml-research.yaml) · [Two-week guide](docs/learning-roadmap.md) · [Reading list](docs/references.md)

```mermaid
flowchart LR
    S[Sources] --> V[Dataset version]
    V --> T[Training split]
    T --> E[Experiment]
    E --> C[Checkpoint]
    C --> B[Evaluation]
    I[Inference method] --> B
    B --> R[Metrics]
    B --> A[Evidence]
    A --> D[Decision]
    D --> M[Milestone report]
    D --> N[Next question]
    style V fill:#dbeafe,stroke:#2563eb,color:#172554
    style D fill:#fef3c7,stroke:#d97706,color:#451a03
    style M fill:#dcfce7,stroke:#16a34a,color:#052e16
```

## Quickstart

Use [uv](https://docs.astral.sh/uv/getting-started/installation/) and Python 3.11 or newer.
The first sync downloads dependencies. Training and retrieval run locally without API keys.

```bash
git clone https://github.com/auvarifqi/ml-knowledge-graph.git
cd ml-knowledge-graph
uv sync --python 3.11
uv run research-graph demo
uv run research-graph query best-model
uv run research-graph report --milestone M1
uv run research-graph evaluate
```

Open `.research-graph/local/demo/M1.md`. The report cites graph IDs for each evaluation
and identifies the winning checkpoint when at least one meets the latency constraint.
Expect **20 of 20** scenario checks. Rerun with `demo --name second` to preserve the first
snapshot. Pass `--name second` to subsequent commands to query that run.

| Investigate | Command after `uv run research-graph` | Expected answer |
|---|---|---|
| Which data entered training? | `query dataset-lineage` | One content digest, 48 distinct texts and links to splits |
| What was compared? | `query validation-results` | Bayes and logistic regression, each in single and batch mode |
| Why was a checkpoint selected? | `query evidence` | Both single-request validation evaluations |
| What changed? | `query decision-history` | The original baseline, corrected interval and review |
| What else should we try? | `query next-question` | Test ambiguous tickets from a new source |
| What failed? | `query failed-experiments` | Insufficient evidence |

Read the [experiment protocol](examples/text-classification/README.md) and
[example milestone excerpt](examples/text-classification/milestone-example.md).
Timing depends on your machine. This is a teaching dataset.

## Choose a learning path

| Goal | Start here | Then try |
|---|---|---|
| Design the model | [Fundamentals](docs/01-fundamentals.md) → [Competency questions](docs/02-competency-questions.md) | [Ontology](docs/03-ontology-engineering.md) → [Graph modeling](docs/04-graph-modeling.md) |
| Organize experiments | [Import data](docs/05-data-ingestion.md) → [Time](docs/06-temporal-knowledge.md) | [Record decisions](docs/07-decision-tracing.md) |
| Build agent tools | [Retrieval](docs/08-retrieval-and-context.md) → [Agent integration](docs/09-agent-integration.md) | [Evaluation](docs/10-evaluation.md) |
| Adapt the starter | [Best practices](docs/best-practices.md) | [Templates](templates/) and [contribution guide](CONTRIBUTING.md) |

## Bring your own records

```bash
uv run research-graph import-csv templates/dataset.csv --name lab
uv run research-graph import-jsonl templates/experiment.jsonl --name lab
uv run research-graph validate --name lab
uv run research-graph query experiments --name lab
```

CSV registers a version and splits. JSONL registers typed nodes and their outgoing
edges. Link an experiment to the version ID printed by the CSV import. These imports
catalog existing work. The demo trains on its own bundled dataset.
Use [the ingestion tutorial](docs/05-data-ingestion.md) to build a connected project.

## Explore in Neo4j

Start Docker and use a dedicated local database. In a POSIX shell generate a temporary
password and keep the same shell for subsequent commands. Keep the password for the
lifetime of the database volume.

```bash
export NEO4J_PASSWORD="$(openssl rand -hex 18)"
docker compose up -d --wait
uv run research-graph demo --backend neo4j
uv run research-graph query evidence --backend neo4j
uv run research-graph evaluate --backend neo4j
uv run pytest -q
docker compose down
```

Use [Neo4j Browser](http://localhost:7474) with user `neo4j` and the password in your
environment. Try the [Cypher examples](queries/research.cypher) while the service runs.
The CLI reads exported variables. To reuse a volume across shells, keep the original
password privately and export it again. See [.env.example](.env.example).

## How it works

```mermaid
flowchart TD
    A[CSV and JSONL] --> C[Validation and identity checks]
    B[scikit-learn demo] --> C
    O[Versioned ontology] --> C
    C --> G[Graph snapshot]
    G --> L[(Local NetworkX JSON)]
    G --> N[(Neo4j)]
    L --> Q[Typed queries and text search]
    N --> Q
    Q --> T[Python agent tools]
    G --> M[Markdown reports]
    G --> E[Competency tests]
```

Both stores load a named snapshot into memory. Use one writer per project. For large
corpora, move traversal and ranking into the database. Graphiti, vector databases,
LLMs and autonomous execution are extension topics in the guide.

## Development

```bash
uv run ruff check .
uv run pytest -q
uv build
```

Set `NEO4J_PASSWORD` only when the test database is running. The core protocol tests
also work without installed dependencies via
`PYTHONPATH=src python3 -m unittest discover -s tests -p test_core.py`.

[MIT license](LICENSE) · [Security and data handling](SECURITY.md)
