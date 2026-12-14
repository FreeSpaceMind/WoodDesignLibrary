"""Write every output for a design into a folder."""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

from . import bom, drawings
from .model import Design, fmt_in

ASSETS = Path(__file__).parent / "assets"


def preview_html(design: Design) -> str:
    parts = []
    for p in design.parts:
        m = design.materials[p.material]
        t, w, l = p.dims
        parts.append({
            "label": p.name + (f" ({p.tag})" if p.tag else ""),
            "dims": f"{fmt_in(t)} x {fmt_in(w)} x {fmt_in(l)}",
            "material": m.description,
            "origin": p.origin, "size": p.size,
            "color": m.color, "opacity": m.opacity, "glow": m.glow,
            "group": p.group,
        })
    groups = sorted({p.group for p in design.parts})
    toggles = "".join(f"<label><input type='checkbox' data-group='{g}' checked> {escape(g)}</label>" for g in groups)
    lo, hi = design.extent()
    size = " x ".join(fmt_in(hi[i] - lo[i]) for i in range(3))
    bundle = (ASSETS / "viewer.bundle.js").read_text()
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(design.title)} preview</title>
<style>
  html, body {{ margin: 0; height: 100%; font: 14px/1.4 system-ui, sans-serif; color: #2b241c; }}
  #view {{ position: fixed; inset: 0; }}
  .panel {{ position: fixed; background: rgba(255,255,255,.88); border-radius: 8px; padding: 10px 14px;
           box-shadow: 0 1px 4px rgba(0,0,0,.15); }}
  #head {{ top: 12px; left: 12px; }} #head h1 {{ font-size: 16px; margin: 0 0 2px; }}
  #head label {{ margin-right: 10px; }}
  #info {{ bottom: 12px; left: 12px; min-width: 200px; }} #info span {{ color: #666; font-size: 12px; }}
</style></head>
<body><div id="view"></div>
<div id="head" class="panel"><h1>{escape(design.title)}</h1><div>W x D x H: {size}</div>
<div>Show: {toggles}</div><div style="color:#777;font-size:12px">Drag to orbit, scroll to zoom, right-drag to pan</div></div>
<div id="info" class="panel">Click a part for details</div>
<script>window.WOODPLAN_MODEL = {json.dumps({"parts": parts})};</script>
<script>{bundle}</script>
</body></html>"""


def plan_md(design: Design, items, buys, sheet_files: list[str]) -> str:
    lo, hi = design.extent()
    params = "\n".join(f"| `{k}` | {fmt_in(v) if isinstance(v, (int, float)) else v} |" for k, v in design.params.items())
    out = [f"# {design.title}", "", design.description, "",
           f"**Overall size (W x D x H):** {' x '.join(fmt_in(hi[i] - lo[i]) for i in range(3))}", "",
           "**Files:** [3D preview](preview.html) · " + " · ".join(f"[{f}]({f})" for f in sheet_files)
           + " · [cutlist.csv](cutlist.csv)", "",
           "## Parameters", "", "| Parameter | Value |", "|---|---|", params, "",
           "## Cut list", "", bom.cut_list_md(items, design), "",
           "## Shopping list", "", "### Lumber", "", bom.buy_list_md(buys, items), "",
           "### Hardware and supplies", "", bom.hardware_md(design), ""]
    if design.steps:
        out += ["## Build steps", ""] + [f"{i}. {s}" for i, s in enumerate(design.steps, 1)] + [""]
    if design.notes:
        out += ["## Notes", ""] + [f"- {n}" for n in design.notes] + [""]
    return "\n".join(out)


def build_all(design: Design, outdir: Path, details: list | None = None) -> list[Path]:
    outdir.mkdir(parents=True, exist_ok=True)
    items = bom.cut_list(design)
    buys = bom.buy_list(design, items)

    n_parts = drawings.parts_sheet_count(items)
    total = 1 + n_parts
    sheets = {"sheet1-assembly.svg": drawings.assembly_sheet(design, total, details)}
    for i, svg in enumerate(drawings.parts_sheets(design, items, 2, total), 2):
        sheets[f"sheet{i}-parts.svg"] = svg

    written = []
    for name, content in sheets.items():
        (outdir / name).write_text(content)
        written.append(outdir / name)
    files = {
        "preview.html": preview_html(design),
        "cutlist.csv": bom.cut_list_csv(items, design),
        "plan.md": plan_md(design, items, buys, list(sheets)),
    }
    for name, content in files.items():
        (outdir / name).write_text(content)
        written.append(outdir / name)
    return written
