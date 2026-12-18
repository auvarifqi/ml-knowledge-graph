# Security and research data

Use synthetic examples in issues and pull requests. Keep credentials, raw research
data, local snapshots and generated reports out of Git. The importer stores source
names and record metadata, which can themselves be sensitive. Inspect reports
before sharing them. Treat imported Markdown, labels and evidence as untrusted input.

Use a dedicated, disposable Neo4j database. This starter assumes a single writer
and replaces records inside the selected namespace. It has no authorization layer.
Never expose the demo service publicly. To disclose a vulnerability, use GitHub
private vulnerability reporting if available, or request a private contact in a
public issue without publishing sensitive details.
