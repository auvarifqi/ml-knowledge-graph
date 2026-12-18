import argparse
import json
from pathlib import Path

from research_graph.demo import now, run
from research_graph.evaluation import evaluate
from research_graph.ingestion import dataset, records
from research_graph.models import check_id
from research_graph.reporting import render
from research_graph.retrieval import QUESTIONS, query, search
from research_graph.storage import LocalStore, Neo4jStore


def main():
    parser = argparse.ArgumentParser(description="Explore a named research graph")
    commands = parser.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--backend", choices=["local", "neo4j"], default="local")
    common.add_argument("--name", default="demo", help="Named snapshot for one project")
    for command in ("demo", "validate", "evaluate"):
        commands.add_parser(command, parents=[common])
    question = commands.add_parser("query", parents=[common])
    question.add_argument("question", choices=QUESTIONS)
    question.add_argument("--valid-at")
    question.add_argument("--known-at")
    lookup = commands.add_parser("search", parents=[common])
    lookup.add_argument("text")
    report = commands.add_parser("report", parents=[common])
    report.add_argument("--milestone", default="M1")
    for command in ("import-csv", "import-jsonl"):
        importer = commands.add_parser(command, parents=[common])
        importer.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        store = (LocalStore if args.backend == "local" else Neo4jStore)(args.name)
        graph = store.load()
        command = args.command
        if command == "demo":
            if graph.nodes:
                parser.error("Snapshot already exists. Use --name with a fresh run name.")
            graph = run()
            store.save(graph)
        elif command == "import-csv":
            version, _ = dataset(graph, args.path, now())
            store.save(graph)
            print(version)
        elif command == "import-jsonl":
            records(graph, args.path)
            store.save(graph)
        elif not graph.nodes and command != "validate":
            parser.error("Empty snapshot. Run demo or import records first.")

        if command in ("demo", "report"):
            milestone = check_id(getattr(args, "milestone", "M1"))
            path = Path(".research-graph") / args.backend / args.name / (milestone + ".md")
            content = render(graph, milestone)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            print(path)
        if command == "query":
            result = query(graph, args.question, args.valid_at, args.known_at)
        elif command == "search":
            result = search(graph, args.text)
        elif command == "evaluate":
            result = evaluate(graph)
        else:
            graph.validate()
            result = dict(ontology=graph.schema["version"], nodes=len(graph.nodes),
                          edges=len(graph.edges))
        print(json.dumps(result, indent=2))
        if command == "evaluate" and result["passed"] != result["total"]:
            raise SystemExit(1)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
