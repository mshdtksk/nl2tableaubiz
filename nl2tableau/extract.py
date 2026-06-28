"""[3] DataFrame -> .hyper extract via pantab.

We rename the query columns to the template's placeholder names (DIM1, DIM2,
MEAS1, ...) so the Tableau template never needs its field bindings rewritten —
only the extract's column names change. This is the key trick that keeps the
.twb editing trivial. See templates/README.md for the placeholder contract.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .schema import VizSpec

HYPER_TABLE = "Extract"   # must match the table name baked into the templates


def placeholder_rename(df: pd.DataFrame, spec: VizSpec) -> pd.DataFrame:
    mapping: dict[str, str] = {}
    for i, dim in enumerate(spec.dimensions, start=1):
        mapping[dim] = f"DIM{i}"
    for i, meas in enumerate(spec.measures, start=1):
        mapping[meas.alias] = f"MEAS{i}"
    return df.rename(columns=mapping)


def write_hyper(df: pd.DataFrame, spec: VizSpec, out_path: str | Path) -> Path:
    import pantab  # lazy: only needed when actually building an extract
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    renamed = placeholder_rename(df, spec)
    # frame_to_hyper overwrites the file; one table named HYPER_TABLE.
    pantab.frame_to_hyper(renamed, out_path, table=HYPER_TABLE)
    return out_path
