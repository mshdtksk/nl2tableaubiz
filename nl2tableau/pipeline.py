"""Orchestrates [1]->[5], decomposed so a UI can show each stage.

NL path:     build_spec_from_nl -> execute -> assemble
Manual path: (caller builds VizSpec) -> execute -> assemble

Data access goes through a DataSource (Snowflake in prod, CSV/DuckDB in demo),
so the same pipeline runs with or without credentials.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .datasource import CsvSource, DataSource
from .extract import write_hyper
from .intent import parse_intent
from .llm import LLM
from .packager import build_twbx
from .schema import ColumnInfo, VizSpec
from .snowflake_client import SnowflakeClient
from .sql_gen import build_sql

_ENV = re.compile(r"\$\{([^}]+)\}")


def _expand(obj):
    if isinstance(obj, str):
        return _ENV.sub(lambda m: os.environ.get(m.group(1), ""), obj)
    if isinstance(obj, dict):
        return {k: _expand(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_expand(v) for v in obj]
    return obj


def load_config(path: str | Path) -> dict:
    import yaml  # lazy: demo mode without config.yaml doesn't need pyyaml
    return _expand(yaml.safe_load(Path(path).read_text()))


def make_source(cfg: dict) -> DataSource:
    """Build the data source named by cfg['source'] ('snowflake' | 'demo')."""
    kind = cfg.get("source", "snowflake")
    if kind == "demo":
        demo = cfg.get("demo", {})
        return CsvSource(demo.get("csv_path", "data/sample_sales.csv"),
                         demo.get("table", "SALES"))
    return SnowflakeClient(cfg["snowflake"])


# ---- individual stages -----------------------------------------------------

def build_spec_from_nl(cfg: dict, source: DataSource, question: str, table: str) -> VizSpec:
    llm = LLM(**cfg["llm"])
    columns = source.list_columns(table)
    return parse_intent(llm, question, table, columns)


def execute(cfg: dict, source: DataSource, spec: VizSpec) -> tuple[str, pd.DataFrame]:
    sql = build_sql(spec, max_rows=cfg["guardrails"]["max_rows"])
    return sql, source.run_query(sql)


def pick_template(templates_dir: str | Path, chart_type: str,
                  theme_slug: str | None = None) -> Path:
    """Prefer a theme-specific template, fall back to the chart default."""
    tdir = Path(templates_dir)
    candidates = []
    if theme_slug:
        candidates.append(tdir / f"{chart_type}_{theme_slug}.twbx")
    candidates.append(tdir / f"{chart_type}.twbx")
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError(
        f"No template found for '{chart_type}' (looked for {[str(c) for c in candidates]}). "
        f"Generate one with `python tools/make_templates.py` then validate it in "
        f"Tableau Desktop (see templates/README.md)."
    )


def assemble(cfg: dict, spec: VizSpec, df: pd.DataFrame,
             theme_slug: str | None = None) -> Path:
    out_dir = Path(cfg["output_dir"])
    hyper = write_hyper(df, spec, out_dir / "work" / "data.hyper")
    template = pick_template(cfg["templates_dir"], spec.chart_type, theme_slug)
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", spec.title)[:60] or "dashboard"
    return build_twbx(template, hyper, spec, out_dir / f"{safe}.twbx")


# ---- convenience wrapper (CLI) --------------------------------------------

@dataclass
class Result:
    spec: VizSpec
    sql: str
    rows: int
    twbx_path: Path


def run(question: str, table: str, config_path: str | Path = "config.yaml") -> Result:
    cfg = load_config(config_path)
    source = make_source(cfg)
    spec = build_spec_from_nl(cfg, source, question, table)
    sql, df = execute(cfg, source, spec)
    twbx = assemble(cfg, spec, df)
    return Result(spec=spec, sql=sql, rows=len(df), twbx_path=twbx)
