"""Generate starter Tableau templates from the placeholder-column contract.

    python tools/make_templates.py            # default theme only
    python tools/make_templates.py --all-themes

What it produces under templates/:
  _seed/seed.csv              always — connect to THIS in Tableau Desktop
  _seed/seed.hyper            if pantab is installed
  <chart>.twbx                if pantab is installed (default theme)
  <chart>_<theme>.twbx        with --all-themes
  _scaffold/<chart>.twb       always — raw XML for inspection / manual packaging

⚠️ The .twbx files are BEST-EFFORT scaffolds. Open each once in Tableau Desktop
to validate, beautify, and re-save. If one won't open, build the sheet by hand
against _seed/seed.csv using columns DIM1/MEAS1 and put {{TITLE}} in the title.
The runtime only requires that contract — not this exact XML.
"""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pandas as pd

# Allow running from repo root without install.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nl2tableau.theme import DEFAULT_THEME, THEMES, slug          # noqa: E402
from nl2tableau.twb_template import HYPER_REL, HYPER_TABLE, build_twb  # noqa: E402

TEMPLATES = Path("templates")
SEED_DIR = TEMPLATES / "_seed"
SCAFFOLD_DIR = TEMPLATES / "_scaffold"
CHARTS = ["bar", "line", "kpi"]


def seed_frame() -> pd.DataFrame:
    rows = []
    cats = ["Alpha", "Beta", "Gamma", "Delta"]
    for i, c in enumerate(cats):
        rows.append({"DIM1": c, "DIM2": "G1" if i % 2 else "G2",
                     "MEAS1": 1000 * (i + 1), "MEAS2": 50 * (i + 1)})
    return pd.DataFrame(rows)


def write_seed() -> bool:
    SEED_DIR.mkdir(parents=True, exist_ok=True)
    df = seed_frame()
    df.to_csv(SEED_DIR / "seed.csv", index=False)
    try:
        import pantab
        pantab.frame_to_hyper(df, SEED_DIR / "seed.hyper", table=HYPER_TABLE)
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  (pantab unavailable: {e}) -> seed.hyper skipped; .twbx not packaged")
        return False


def check_well_formed(xml: str, label: str) -> None:
    try:
        ET.fromstring(xml)
    except ET.ParseError as e:
        raise SystemExit(f"Generated XML for {label} is not well-formed: {e}")


def package_twbx(twb_xml: str, hyper: Path, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{out.stem}.twb", twb_xml)
        z.writestr(HYPER_REL, hyper.read_bytes())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all-themes", action="store_true",
                    help="also emit <chart>_<theme>.twbx for every theme")
    args = ap.parse_args()

    SCAFFOLD_DIR.mkdir(parents=True, exist_ok=True)
    have_hyper = write_seed()

    themes = list(THEMES.values()) if args.all_themes else [THEMES[DEFAULT_THEME]]
    for chart in CHARTS:
        for theme in themes:
            xml = build_twb(chart, theme)
            check_well_formed(xml, f"{chart}/{theme.name}")
            # raw .twb for inspection
            (SCAFFOLD_DIR / f"{chart}_{slug(theme.name)}.twb").write_text(xml, encoding="utf-8")
            if have_hyper:
                default = theme.name == DEFAULT_THEME
                name = f"{chart}.twbx" if default else f"{chart}_{slug(theme.name)}.twbx"
                package_twbx(xml, SEED_DIR / "seed.hyper", TEMPLATES / name)
                if args.all_themes and default:
                    package_twbx(xml, SEED_DIR / "seed.hyper",
                                 TEMPLATES / f"{chart}_{slug(theme.name)}.twbx")

    print("Done. All generated XML is well-formed.")
    print(f"  seed:      {SEED_DIR}/seed.csv" + ("  + seed.hyper" if have_hyper else ""))
    print(f"  scaffolds: {SCAFFOLD_DIR}/*.twb")
    if have_hyper:
        print(f"  templates: {TEMPLATES}/*.twbx  (OPEN EACH IN TABLEAU TO VALIDATE)")
    else:
        print("  Install pantab to also package .twbx, or build from seed.csv in Tableau.")


if __name__ == "__main__":
    main()
