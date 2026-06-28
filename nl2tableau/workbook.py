"""[4] Fill a template .twb's text tokens.

Field BINDINGS are handled by the placeholder-column trick in extract.py, so
here we only substitute human-facing text tokens that the template author left
in place: {{TITLE}}, {{DIM1_CAPTION}}, {{MEAS1_CAPTION}}, ...

The .twb is extracted from the template .twbx by packager.py and passed in as
text. We keep this pure-string so it is trivially testable.
"""
from __future__ import annotations

from .schema import VizSpec


def fill_twb(twb_xml: str, spec: VizSpec) -> str:
    tokens = {"{{TITLE}}": _xml_escape(spec.title)}
    for i, dim in enumerate(spec.dimensions, start=1):
        tokens[f"{{{{DIM{i}_CAPTION}}}}"] = _xml_escape(dim)
    for i, meas in enumerate(spec.measures, start=1):
        tokens[f"{{{{MEAS{i}_CAPTION}}}}"] = _xml_escape(f"{meas.agg} {meas.column}")

    out = twb_xml
    for token, value in tokens.items():
        out = out.replace(token, value)
    return out


def _xml_escape(s: str) -> str:
    return (
        s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        .replace('"', "&quot;").replace("'", "&apos;")
    )
