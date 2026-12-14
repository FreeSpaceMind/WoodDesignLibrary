"""Write every output for a design into a folder.

project.html is the one file to open: a self-contained page with tabs for the
3D model (with stain preview), the BOM, the drawings and the instructions.
plan.md, the SVG sheets and cutlist.csv carry the same content for printing or
other tools.
"""
from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path

from . import bom, drawings, finishes, stability
from .model import Design, Hardware, fmt_in

ASSETS = Path(__file__).parent / "assets"


# --------------------------------------------------------------- content
class Plan:
    """Everything derived from a design, computed once and rendered twice (markdown, HTML)."""

    def __init__(self, design: Design, details=None):
        self.d = design
        self.items = bom.cut_list(design)
        self.buys = bom.buy_list(design, self.items)
        self.finish_notes, supplies = finishes.finish_advice(design)
        self.supplies = [Hardware(*s) for s in supplies]
        self.stab = stability.analyze(design)
        n_parts = drawings.parts_sheet_count(self.items)
        total = 1 + n_parts
        self.sheets = {"sheet1-assembly.svg": drawings.assembly_sheet(design, total, details)}
        for i, svg in enumerate(drawings.parts_sheets(design, self.items, 2, total), 2):
            self.sheets[f"sheet{i}-parts.svg"] = svg
        lo, hi = design.extent()
        self.size = " x ".join(fmt_in(hi[i] - lo[i]) for i in range(3))


def _param(v):
    return fmt_in(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


def plan_md(p: Plan) -> str:
    d = p.d
    out = [f"# {d.title}", "", d.description, "",
           f"**Overall size (W x D x H):** {p.size} · **Weight:** about {p.stab.weight:.0f} lb", "",
           "**Files:** [project page (3D, BOM, drawings, instructions)](project.html) · "
           + " · ".join(f"[{f}]({f})" for f in p.sheets) + " · [cutlist.csv](cutlist.csv)", "",
           "## Parameters", "", "| Parameter | Value |", "|---|---|"]
    out += [f"| `{k}` | {_param(v)} |" for k, v in d.params.items()]
    out += ["", "## Cut list", "", bom.cut_list_md(p.items, d), "",
            "## Shopping list", "", "### Lumber and parts", "", bom.buy_list_md(p.buys, p.items), "",
            "### Hardware and supplies", "", bom.hardware_md(d, p.supplies), ""]
    if d.tools:
        out += ["### Tools", "", "| Tool | Used for |", "|---|---|"] + [f"| {t} | {u} |" for t, u in d.tools] + [""]
    if d.steps:
        out += ["## Build steps", ""] + [f"{i}. {s}" for i, s in enumerate(d.steps, 1)] + [""]
    out += ["## Finish", ""] + [f"- {n}" for n in p.finish_notes] + [""]
    out += ["## Weight and stability", "", stability.report_md(p.stab), ""]
    if d.notes:
        out += ["## Notes", ""] + [f"- {n}" for n in d.notes] + [""]
    return "\n".join(out)


# ------------------------------------------------------------------ HTML
def _inline(s: str) -> str:
    """The small bit of markdown the designs use: **bold**, `code`, [text](url)."""
    s = escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return re.sub(r"\[(.+?)\]\((.+?)\)", r"<a href='\2'>\1</a>", s)


def _table(headers, rows, numeric=()):
    th = "".join(f"<th{' class=n' if i in numeric else ''}>{h}</th>" for i, h in enumerate(headers))
    body = "".join("<tr>" + "".join(f"<td{' class=n' if i in numeric else ''}>{c}</td>" for i, c in enumerate(r))
                   + "</tr>" for r in rows)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def _bom_html(p: Plan) -> str:
    d = p.d
    cut = []
    for c in p.items:
        T, W = (f"Ø {fmt_in(c.t)}", "—") if c.shape == "cylinder" else (fmt_in(c.t), fmt_in(c.w))
        L = fmt_in(c.l) + (f" <span class=muted>(cut {fmt_in(c.l + c.cut_extra)})</span>" if c.cut_extra else "")
        cut.append([f"<b>{c.letter}</b>", escape(c.name), c.qty, T, W, L,
                    escape(d.materials[c.material].description), _inline(c.notes)])
    html = ["<h2>Cut list</h2>", _table(["Part", "Name", "Qty", "T", "W", "L", "Material", "Notes"], cut, numeric=(2,))]
    html.append("<h2>Shopping list</h2><h3>Lumber and parts</h3><ul class=buy>")
    for b in p.buys:
        m = b["material"]
        html.append(f"<li><b>{escape(m.description)}</b>: {escape(b['summary'])}"
                    + (f"<div class=muted>{_inline(b['note'])}</div>" if b["note"] else ""))
        if b["layout"]:
            html.append("<div class=boards>")
            for bl, cuts in b["layout"]:
                used = 0.0
                segs = []
                for L, letter in cuts:
                    segs.append(f"<span style='width:{L / bl * 100:.2f}%' title='{letter} {fmt_in(L)}'>{letter} {fmt_in(L)}</span>")
                    used += L + bom.KERF
                html.append(f"<div class=board><em>{bl / 12:g}'</em><div class=bar>{''.join(segs)}</div></div>")
            html.append("</div>")
        html.append("</li>")
    html.append("</ul><p class=muted>Buy at least one extra board of each stock for defects, test cuts and mistakes.</p>")
    hw = [[h.qty, escape(h.description), _inline(h.notes)] for h in d.hardware + p.supplies]
    html += ["<h3>Hardware and supplies</h3>", _table(["Qty", "Item", "Notes"], hw, numeric=(0,))]
    if d.tools:
        html += ["<h3>Tools</h3>", _table(["Tool", "Used for"], [[escape(t), _inline(u)] for t, u in d.tools])]
    return "".join(html)


def _instructions_html(p: Plan) -> str:
    d = p.d
    html = ["<h2>Build steps</h2><ol class=steps>"] + [f"<li>{_inline(s)}</li>" for s in d.steps] + ["</ol>"]
    html += ["<h2>Finish</h2><ul>"] + [f"<li>{_inline(n)}</li>" for n in p.finish_notes] + ["</ul>"]
    stab_lines = [ln[2:] for ln in stability.report_md(p.stab).splitlines() if ln.startswith("- ")]
    html += ["<h2>Weight and stability</h2><ul>"] + [f"<li>{_inline(s)}</li>" for s in stab_lines] + ["</ul>"]
    html.append("<p class=muted>Static estimates. Anything under about 5 lb deserves an anti-tip strap or a heavier base.</p>")
    if d.notes:
        html += ["<h2>Notes</h2><ul>"] + [f"<li>{_inline(n)}</li>" for n in d.notes] + ["</ul>"]
    return "".join(html)


def project_html(p: Plan) -> str:
    d = p.d
    letters = {id(inst): c.letter for c in p.items for inst in c.instances}
    parts = []
    for part in d.parts:
        m = d.materials[part.material]
        t, w, l = part.dims
        dims = f"Ø {fmt_in(t)} x {fmt_in(l)}" if part.shape == "cylinder" else f"{fmt_in(t)} x {fmt_in(w)} x {fmt_in(l)}"
        parts.append({
            "label": part.name + (f" ({part.tag})" if part.tag else ""), "letter": letters.get(id(part), ""),
            "dims": dims, "material": m.description,
            "size": part.size, "matrix": part.matrix4(), "shape": part.shape, "axis": part.length_axis,
            "open": any(f.get("type") == "open_ends" for f in part.features),
            "color": m.color, "opacity": m.opacity, "glow": m.glow, "stainable": m.takes_stain, "group": part.group,
        })
    stains = [{"name": s.name, "color": s.color, "strength": s.strength} for s in finishes.STAINS.values()]
    model = {"parts": parts, "stains": stains, "stain": finishes.stain(d.stain).name}
    groups = sorted({x.group for x in d.parts})
    toggles = "".join(f"<label><input type='checkbox' data-group='{g}' checked> {escape(g)}</label>" for g in groups)
    def unique_ids(svg, k):  # several SVGs share one page, so their marker/clip ids must not collide
        return re.sub(r"(id='|url\(#)(arr|clip\d+)", lambda m: f"{m.group(1)}s{k}{m.group(2)}", svg)
    sheets = "".join(f"<figure>{unique_ids(svg, k)}<figcaption><a download='{name}' href='{name}'>{name}</a></figcaption></figure>"
                     for k, (name, svg) in enumerate(p.sheets.items()))
    bundle = (ASSETS / "viewer.bundle.js").read_text()
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(d.title)}</title>
<style>
  :root {{ --ink:#2b241c; --muted:#7a6f63; --line:#e3ddd3; --accent:#8a5a2b; --bg:#f4f1ec; }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; height: 100%; font: 14px/1.5 system-ui, -apple-system, sans-serif; color: var(--ink); background: #fff; }}
  header {{ display: flex; align-items: center; gap: 24px; padding: 10px 18px; border-bottom: 1px solid var(--line); background: #fff;
           position: sticky; top: 0; z-index: 5; flex-wrap: wrap; }}
  header h1 {{ font-size: 17px; margin: 0; }}
  header .meta {{ color: var(--muted); font-size: 13px; }}
  nav {{ display: flex; gap: 4px; margin-left: auto; }}
  nav button {{ border: 1px solid var(--line); background: #fff; padding: 6px 14px; border-radius: 6px; cursor: pointer; font: inherit; }}
  nav button.on {{ background: var(--ink); color: #fff; border-color: var(--ink); }}
  section {{ display: none; }} section.on {{ display: block; }}
  #tab-3d {{ position: fixed; top: 54px; left: 0; right: 0; bottom: 0; }} #tab-3d.on {{ display: block; }}
  #view {{ position: absolute; inset: 0; background: var(--bg); }}
  .panel {{ position: absolute; background: rgba(255,255,255,.9); border-radius: 8px; padding: 10px 14px; box-shadow: 0 1px 4px rgba(0,0,0,.15); }}
  #controls {{ top: 12px; left: 12px; }} #controls label {{ margin-right: 10px; }} #controls select {{ font: inherit; }}
  #info {{ bottom: 12px; left: 12px; min-width: 220px; }} #info span {{ color: var(--muted); font-size: 12px; }}
  .doc {{ max-width: 1100px; margin: 0 auto; padding: 8px 24px 60px; }}
  h2 {{ font-size: 18px; margin: 28px 0 10px; border-bottom: 2px solid var(--ink); padding-bottom: 4px; }}
  h3 {{ font-size: 15px; margin: 20px 0 8px; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
  th, td {{ text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }}
  th {{ background: #faf8f4; }} td.n, th.n {{ text-align: right; }}
  .muted {{ color: var(--muted); font-size: 12px; }}
  ul.buy {{ padding-left: 18px; }} ul.buy li {{ margin-bottom: 10px; }}
  .boards {{ margin: 6px 0 0; }}
  .board {{ display: flex; align-items: center; gap: 8px; margin: 3px 0; }} .board em {{ width: 28px; color: var(--muted); font-size: 12px; }}
  .bar {{ flex: 1; display: flex; gap: 2px; background: repeating-linear-gradient(45deg,#eee,#eee 4px,#f8f8f8 4px,#f8f8f8 8px);
          border: 1px solid #ccc; height: 22px; border-radius: 3px; overflow: hidden; }}
  .bar span {{ background: #e6c999; border-right: 1px solid #a07a46; font-size: 11px; line-height: 20px; padding-left: 4px;
              white-space: nowrap; overflow: hidden; }}
  ol.steps li {{ margin-bottom: 10px; }}
  figure {{ margin: 18px 0 30px; }} figure svg {{ width: 100%; height: auto; border: 1px solid var(--line); }}
  figcaption {{ font-size: 12px; color: var(--muted); }}
  code {{ background: #f3efe8; padding: 1px 4px; border-radius: 3px; }}
  @media print {{
    header nav, #tab-3d {{ display: none !important; }}
    section {{ display: block !important; }} header {{ position: static; }}
    figure {{ page-break-before: always; }} figure svg {{ border: none; }}
  }}
</style></head>
<body>
<header><h1>{escape(d.title)}</h1><div class="meta">{p.size} (W x D x H) · about {p.stab.weight:.0f} lb</div>
<nav><button data-tab="3d" class="on">3D model</button><button data-tab="bom">BOM &amp; tools</button>
<button data-tab="drawings">Drawings</button><button data-tab="instructions">Instructions</button></nav></header>

<section id="tab-3d" class="on"><div id="view"></div>
<div id="controls" class="panel"><div>Stain: <select id="stain"></select></div><div>Show: {toggles}</div>
<div class="muted">Drag to orbit, scroll to zoom, right-drag to pan</div></div>
<div id="info" class="panel">Click a part for details</div></section>

<section id="tab-bom"><div class="doc"><p>{_inline(d.description)}</p>{_bom_html(p)}</div></section>
<section id="tab-drawings"><div class="doc">{sheets}</div></section>
<section id="tab-instructions"><div class="doc">{_instructions_html(p)}</div></section>

<script>
for (const b of document.querySelectorAll('nav button')) b.addEventListener('click', () => {{
  for (const x of document.querySelectorAll('nav button')) x.classList.toggle('on', x === b);
  for (const s of document.querySelectorAll('section')) s.classList.toggle('on', s.id === 'tab-' + b.dataset.tab);
  window.dispatchEvent(new Event('resize'));
}});
window.WOODPLAN_MODEL = {json.dumps(model)};
</script>
<script>{bundle}</script>
</body></html>"""


def build_all(design: Design, outdir: Path, details: list | None = None) -> list[Path]:
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("sheet*-*.svg"):
        old.unlink()
    old = outdir / "preview.html"
    if old.exists():
        old.unlink()
    p = Plan(design, details)
    files = dict(p.sheets)
    files["project.html"] = project_html(p)
    files["cutlist.csv"] = bom.cut_list_csv(p.items, design)
    files["plan.md"] = plan_md(p)
    written = []
    for name, content in files.items():
        (outdir / name).write_text(content)
        written.append(outdir / name)
    return written
