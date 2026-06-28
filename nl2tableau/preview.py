"""Altair preview that mirrors what the generated .twbx will show.

Tableau itself can't render in a browser, so this gives the user a styled,
themed preview of the spec+data before they download the .twbx. The chart uses
the placeholder-renamed columns (DIM1/MEAS1) so it always matches the extract.
"""
from __future__ import annotations

import altair as alt
import pandas as pd

from .extract import placeholder_rename
from .schema import VizSpec
from .theme import Theme


def _apply_theme(chart: alt.Chart, theme: Theme) -> alt.Chart:
    return (
        chart.configure_view(strokeWidth=0)
        .configure_axis(grid=True, gridColor=theme.grid, domainColor=theme.grid,
                        labelColor=theme.text, titleColor=theme.text,
                        labelFont=theme.font, titleFont=theme.font)
        .configure_title(color=theme.text, font=theme.font, fontSize=18, anchor="start")
    )


def build_preview(spec: VizSpec, df: pd.DataFrame, theme: Theme):
    """Return an Altair chart for bar/line, or ('kpi', value) for KPI specs."""
    data = placeholder_rename(df, spec)

    if spec.chart_type == "kpi":
        value = float(data["MEAS1"].iloc[0]) if len(data) else 0.0
        return ("kpi", value)

    dim0 = spec.dimensions[0]
    is_time = any(k in dim0.upper() for k in ("DATE", "MONTH", "YEAR"))
    x = alt.X("DIM1:" + ("T" if is_time else "N"),
              title=dim0, sort=None if is_time else "-y")
    y = alt.Y("MEAS1:Q", title=f"{spec.measures[0].agg} {spec.measures[0].column}")

    if spec.chart_type == "line":
        mark = alt.Chart(data).mark_line(
            color=theme.primary, strokeWidth=3,
            point=alt.OverlayMarkDef(color=theme.primary))
    else:  # bar
        mark = alt.Chart(data).mark_bar(color=theme.primary, cornerRadiusEnd=3)

    chart = (mark.encode(x=x, y=y, tooltip=list(data.columns))
             .properties(title=spec.title, height=380, background=theme.bg))
    return _apply_theme(chart, theme)
