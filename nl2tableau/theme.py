"""Curated, clean dashboard themes.

Used two ways:
  - the Streamlit live preview colors/fonts come from here
  - the same hex values are the design spec for building the matching Tableau
    templates (see templates/README.md), so preview and .twbx stay consistent.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


def slug(name: str) -> str:
    """Theme name -> filename-safe slug, e.g. 'Clean Light' -> 'clean_light'."""
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


@dataclass(frozen=True)
class Theme:
    name: str
    palette: list[str]   # categorical series colors (first = primary)
    accent: str          # KPI / highlight color
    grid: str            # gridline / axis color
    text: str            # primary text
    bg: str              # canvas background
    font: str            # font family

    @property
    def primary(self) -> str:
        return self.palette[0]


THEMES: dict[str, Theme] = {
    "Clean Light": Theme(
        name="Clean Light",
        palette=["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2"],
        accent="#4C78A8", grid="#ECECEC", text="#2B2B2B", bg="#FFFFFF",
        font="Inter, 'Segoe UI', sans-serif",
    ),
    "Ocean": Theme(
        name="Ocean",
        palette=["#0B6E99", "#1CA8C9", "#48C9B0", "#F4A261", "#2A9D8F", "#264653"],
        accent="#0B6E99", grid="#E6EEF2", text="#11353F", bg="#FBFEFF",
        font="Inter, 'Segoe UI', sans-serif",
    ),
    "Warm Editorial": Theme(
        name="Warm Editorial",
        palette=["#C44536", "#E09F3E", "#335C67", "#9E2A2B", "#A68A64", "#540B0E"],
        accent="#C44536", grid="#F0E9E3", text="#2D2424", bg="#FFFDF9",
        font="Georgia, 'Times New Roman', serif",
    ),
}

DEFAULT_THEME = "Clean Light"
