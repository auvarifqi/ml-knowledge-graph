# Contributing

Start with a research question and a small synthetic fixture. Describe which answer
changes and what evidence should support it. Never include customer data or credentials.

1. Create a branch and run `uv sync`.
2. Update the ontology, its changelog and migration guidance together when changing the contract.
3. Add positive, negative and missing-evidence tests. Keep both storage adapters equivalent.
4. Run `uv run ruff check .` and `uv run pytest -q`. To exercise database parity,
   start the disposable Neo4j service as described in the README.
5. Include a minimal reproduction, expected answer and relevant docs in your pull request.

Use original material with the MIT license. Link to external reading instead of copying it.
