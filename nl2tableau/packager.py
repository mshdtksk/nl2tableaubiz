"""[5] Assemble dashboard.twbx from a template .twbx + fresh data.

A .twbx is just a zip: one .twb at the root plus a Data/ tree containing the
.hyper extract. Instead of hand-writing the fragile connection XML, we reuse a
template .twbx that was built ONCE in Tableau Desktop (so its connection paths
are guaranteed correct), and swap two things:
  - the .twb  -> the token-filled version
  - the .hyper-> the freshly built extract (same internal path)
Everything else (preferences, images) is copied through verbatim.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

from .workbook import fill_twb
from .schema import VizSpec


def _entry_by_suffix(names: list[str], suffix: str) -> str:
    matches = [n for n in names if n.lower().endswith(suffix)]
    if not matches:
        raise ValueError(f"Template .twbx has no '{suffix}' entry")
    # The root .twb is the shallowest; the .hyper is the deepest under Data/.
    return min(matches, key=lambda n: n.count("/")) if suffix == ".twb" \
        else max(matches, key=lambda n: n.count("/"))


def build_twbx(template_twbx: str | Path, hyper_path: str | Path,
               spec: VizSpec, out_path: str | Path) -> Path:
    template_twbx, hyper_path, out_path = map(Path, (template_twbx, hyper_path, out_path))
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(template_twbx) as zin:
        names = zin.namelist()
        twb_name = _entry_by_suffix(names, ".twb")
        hyper_name = _entry_by_suffix(names, ".hyper")
        filled_twb = fill_twb(zin.read(twb_name).decode("utf-8"), spec)
        passthrough = {n: zin.read(n) for n in names if n not in (twb_name, hyper_name)}

    new_hyper = hyper_path.read_bytes()
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zout:
        zout.writestr(twb_name, filled_twb)
        zout.writestr(hyper_name, new_hyper)
        for name, data in passthrough.items():
            zout.writestr(name, data)
    return out_path
