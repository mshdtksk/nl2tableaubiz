"""[1] Natural language -> VizSpec.

This is the ONLY non-deterministic step. We give the model the live table
schema so it can only reference real columns, and we re-validate the result
against that schema before trusting it.
"""
from __future__ import annotations

from .llm import LLM
from .schema import ColumnInfo, Filter, Measure, VizSpec

_SYSTEM = """You convert a business question into a STRICT JSON visualization spec.
Output ONLY a JSON object, no prose. Schema:
{
  "chart_type": "bar" | "line" | "kpi",
  "title": string,
  "table": string,                      // must be one of the provided tables
  "dimensions": [string],               // group-by columns (exact names)
  "measures": [{"column": string, "agg": "SUM|AVG|MIN|MAX|COUNT|COUNT_DISTINCT"}],
  "filters": [{"column": string, "op": "in|not_in|between|gte|lte|eq", "values": [...]}],
  "limit": integer | null
}
Rules:
- Use ONLY column names that appear in the provided schema. Never invent columns.
- "kpi" = a single headline number: no dimensions, exactly one measure.
- "line" implies a time/ordered dimension first.
- Prefer SUM for additive numeric measures; COUNT/COUNT_DISTINCT for row/entity counts."""


def parse_intent(llm: LLM, question: str, table: str, columns: list[ColumnInfo]) -> VizSpec:
    schema_txt = "\n".join(f"  - {c.name} ({c.data_type})" for c in columns)
    user = (
        f"Table: {table}\nColumns:\n{schema_txt}\n\n"
        f"Question: {question}\n\nReturn the JSON spec."
    )
    raw = llm.json(_SYSTEM, user)

    spec = VizSpec(
        chart_type=raw["chart_type"],
        title=raw.get("title") or question,
        table=raw.get("table", table),
        dimensions=list(raw.get("dimensions") or []),
        measures=[Measure(column=m["column"], agg=m.get("agg", "SUM"))
                  for m in (raw.get("measures") or [])],
        filters=[Filter(column=f["column"], op=f["op"], values=f.get("values", []))
                 for f in (raw.get("filters") or [])],
        limit=raw.get("limit"),
    )
    spec.validate(columns)   # raises on hallucinated columns / shape errors
    return spec
