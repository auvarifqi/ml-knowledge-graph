# {{ milestone.id }} · {{ milestone.label }}

## Benchmark results

| Evaluation ID | Macro F1 | Accuracy | p95 ms/request | Texts/s |
|---|---:|---:|---:|---:|
{% for key, metrics in results -%}
| `{{ key }}` |{% for metric in ['f1', 'accuracy', 'p95', 'rate'] %} {{ "%.4f"|format(metrics[metric]) if metric in metrics else 'unknown' }} |{% endfor %}
{% else %}
Insufficient evidence.
{% endfor %}
Each evaluation links to its metric records through `REPORTS`. Compare latency only
at like request sizes. Timing depends on the machine and current load.
{% for heading, ids in sections.items() %}
## {{ heading }}

{% for key in ids -%}
{% set n = nodes[key] -%}
- **{{ n.label }}** · `{{ key }}` · {{ n.kind }}{% if not n.verified %} (unverified){% endif %} · source `{{ n.source }}`
{% for prop, value in n.properties.items() %}  - {{ prop }} = {{ value }}
{% endfor -%}
{% else -%}
Insufficient evidence.
{% endfor -%}
{% endfor %}
## Limitations

Evidence is limited to the datasets and configurations above. A small benchmark
cannot establish production readiness. Inspect unverified findings before reuse.
