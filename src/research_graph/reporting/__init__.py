from research_graph import resource
from research_graph.models import check_id
from research_graph.retrieval import follow


def context(graph, milestone):
    if check_id(milestone) not in graph.ids("Milestone"):
        raise ValueError("Unknown milestone")
    reports = graph.related(milestone, "SUMMARIZES", reverse=True)
    decisions = follow(graph, reports, "DOCUMENTS")
    evaluations = set(follow(graph, decisions, "SUPPORTED_BY", "REFERENCES"))
    selected = follow(graph, decisions, "SELECTS")
    candidates = set(selected + follow(graph, decisions, "CONSIDERS"))
    runs = sorted({k for c in candidates for k in graph.related(c, "PRODUCES", reverse=True)})
    evaluations.update(follow(graph, candidates, "EVALUATED_BY"))
    results = []
    for key in sorted(evaluations):
        metrics = {}
        for result in graph.related(key, "REPORTS"):
            metric = graph.related(result, "MEASURES")[0]
            metrics[metric] = graph.nodes[result]["properties"]["value"]
        results.append((key, metrics))
    findings = sorted({f for e in evaluations for f in graph.related(e, "DERIVED_FROM", True)})
    projects = graph.related(milestone, "TRACKS", True)
    sections = {
        "Objective": follow(graph, projects, "ASKS"),
        "Hypotheses": follow(graph, runs, "TESTS"),
        "Dataset versions": follow(graph, runs, "USES_DATASET"),
        "Collection": follow(graph, runs, "USES_DATASET", "COLLECTED_FROM"),
        "Training runs": runs,
        "Training methods": follow(graph, runs, "TRAINED_WITH"),
        "Inference methods": follow(graph, evaluations, "INFERRED_WITH"),
        "Hardware": follow(graph, evaluations, "RUNS_ON"),
        "Decisions": decisions,
        "Constraints": follow(graph, decisions, "LIMITED_BY"),
        "Selected checkpoints": selected,
        "Decision evidence": follow(graph, decisions, "SUPPORTED_BY", "REFERENCES"),
        "Outcomes": follow(graph, decisions, "RESULTS_IN"),
        "Findings": findings,
        "Failed runs": [k for k in runs if graph.nodes[k]["properties"]["status"] == "failed"],
        "Next questions": follow(graph, findings, "SUGGESTS"),
        "Documents": follow(graph, reports, "CITES"),
    }
    return dict(milestone=graph.nodes[milestone], nodes=graph.nodes, sections=sections,
                results=results)


def render(graph, milestone):
    from jinja2 import Environment, StrictUndefined

    template = resource("templates/milestone.md", "milestone.md").read_text()
    return Environment(undefined=StrictUndefined, keep_trailing_newline=True).from_string(
        template).render(**context(graph, milestone))
