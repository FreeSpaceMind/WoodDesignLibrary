"""Write every output for a design into a folder, and the library page.

library.html (from `build --all`) holds every design: a browsable grid of cards,
each opening to tabs for the 3D model, BOM & tools, drawings and instructions,
with a stain editor in the 3D view. project.html is the same page with just one
design. plan.md, the SVG sheets and cutlist.csv carry the same content for
printing or other tools.
"""
from __future__ import annotations

import dataclasses
import math
import json
import re
from html import escape
from pathlib import Path

from . import bom, checks, cutting, drawings, explode, finishes, joinery, layout, motion, pictures, stability
from .model import Design, Hardware, Step, fmt_in, stadium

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
        self.checks = checks.run(design, self.items)
        self.layout = layout.layout(design, self.items)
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
    out += ["", "## Shopping list", "", "### Lumber and sheet goods", "", bom.buy_list_md(p.buys, p.items), "",
            "### Hardware and supplies", "", bom.hardware_md(d, p.supplies), "",
            "## Cut list", "", bom.cut_list_md(p.items, d), ""]
    for head, opt in (("Tools", False), ("Helpful tools", True)):
        tl = [(t, u) for t, u, o in d.tools if o == opt]
        if tl:
            out += [f"### {head}", "", "| Tool | Used for |", "|---|---|"] + [f"| {t} | {u} |" for t, u in tl] + [""]
    if d.steps:
        out += ["## Build steps", ""]
        phases = dict(d.phases)
        for i, (s, (old, add, focus)) in enumerate(zip(d.steps, pictures.step_parts(d, d.steps)), 1):
            if i - 1 in phases:
                out += ["", f"### {phases[i - 1]}", ""]
            out.append(f"{i}. {s}")
            out += [f"   - {ln}" for ln in layout.step_lines(_step_layout(p, s, add, focus))]
        out.append("")
    if p.layout:
        out += ["## Joint layout", "", layout.md(p.layout), ""]
    out += ["## Finish", ""] + [f"- {n}" for n in p.finish_notes] + [""]
    out += ["## Weight and stability", "", stability.report_md(p.stab), ""]
    if p.checks:
        out += ["## Checks", "", checks.report_md(p.checks), ""]
    if d.notes:
        out += ["## Notes", ""] + [f"- {n}" for n in d.notes] + [""]
    return "\n".join(out)


def _step_layout(p: Plan, st, add, focus) -> list:
    """The joint layout rows a step needs: every mark of its close-up kind, or for a marking-out step
    (parts shown on the bench) every mark on those parts."""
    if not isinstance(st, Step) or not st.marks:
        return []
    if isinstance(st.zoom, str):
        return layout.select(p.layout, kinds=st.zoom)
    if focus and not add and not st.as_built:
        letters = {c.letter for c in p.items for inst in c.instances for f in focus if inst is f}
        return layout.select(p.layout, letters=letters)
    return []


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


def _tools_html(d: Design) -> str:
    """Tools in two lists: what the build needs, and what makes it easier."""
    html = []
    for head, opt in (("Must have", False), ("Helpful", True)):
        tl = [(t, u) for t, u, o in d.tools if o == opt]
        if tl:
            html.append(f"<h3>{head}</h3><ul class=tools>" + "".join(
                f"<li><b>{escape(t)}</b>" + (f"<div class=muted>{_inline(u)}</div>" if u else "") + "</li>" for t, u in tl)
                + "</ul>")
    return "".join(html)


def _bom_html(p: Plan) -> str:
    """Shopping first (what to buy), then cutting diagrams and the cut list (what to cut), then tools.
    Tables go wide on a desktop and print; phones get the same rows as cards."""
    d = p.d
    html = ["<h2>Shopping list</h2><h3>Lumber and sheet goods</h3><ul class=buy>"]
    for b in p.buys:
        m = b["material"]
        html.append(f"<li><b>{escape(m.description)}</b>: {escape(b['summary'])}"
                    + (f"<div class=muted>{_inline(b['note'])}</div>" if b["note"] else "") + "</li>")
    html.append("</ul><p class=muted>Buy at least one extra board of each stock for defects, test cuts and mistakes.</p>")
    html.append("<h3>Hardware and supplies</h3><ul class='buy hwlist'>")
    for h in d.hardware + p.supplies:
        html.append(f"<li>{pictures.hardware_icon(h.description)}<div><b>×{h.qty}</b> {escape(h.description)}"
                    + (f"<div class=muted>{_inline(h.notes)}</div>" if h.notes else "") + "</div></li>")
    html.append("</ul>")
    diag = cutting.diagrams(p.buys, p.items)
    if diag:
        html.append("<h2>Cutting diagrams</h2><p class=muted>To scale. Each part is marked with its cut-list letter; "
                    "hatched areas are waste. Parts narrower than the board are ripped to width. "
                    "On sheets the face grain runs left to right and dashed lines are the rip cuts, made first. "
                    "Tap a diagram to zoom.</p>")
        for head, svg in diag:
            html.append(f"<div class='cutting zoomable' data-title='{escape(head)}'><h3>{escape(head)}</h3>{svg}</div>")
    cut, cards = [], []
    for c in p.items:
        T, W = (f"Ø {fmt_in(c.t)}", "—") if c.shape == "cylinder" else (fmt_in(c.t), fmt_in(c.w))
        L = fmt_in(c.l) + (f" <span class=muted>(cut {fmt_in(c.l + c.cut_extra)})</span>" if c.cut_extra else "")
        mat = escape(d.materials[c.material].description)
        cut.append([f"<b class=letter>{c.letter}</b>", escape(c.name), c.qty, T, W, L, mat, _inline(c.notes)])
        size = f"{T} x {L}" if c.shape == "cylinder" else f"{T} x {W} x {L}"
        cards.append(f"<div class=row><div class=hd><b class=letter>{c.letter}</b> <b>{escape(c.name)}</b>"
                     f"<span class=qty>×{c.qty}</span></div><div class=size>{size}</div>"
                     f"<div class=muted>{mat}</div>" + (f"<div class=note>{_inline(c.notes)}</div>" if c.notes else "")
                     + "</div>")
    html += ["<h2>Cut list</h2><p class=muted>Thickness x width x length, in inches.</p>",
             "<div class='wide cuts'>", _table(["Part", "Name", "Qty", "T", "W", "L", "Material", "Notes"], cut, numeric=(2,)),
             "</div><div class='narrow rows'>", "".join(cards), "</div>"]
    if d.tools:
        html += ["<h2>Tools</h2>", _tools_html(d)]
    return "".join(html)


def _layout_html(p: Plan) -> str:
    rows, cards = [], []
    for g in p.layout:
        lines = []
        for k, r in enumerate(g["rows"]):
            cells = layout.describe(r)
            rows.append([f"<b>{escape(layout.title(g))}</b>" if k == 0 else ""] + [escape(x) for x in cells])
            where, what, line, centres, depth = cells
            lines.append(f"<li><b>{escape(where)}</b>: {escape(what)}"
                         + "".join(f"<div><span class=muted>{lab}</span> {escape(v)}</div>"
                                   for lab, v in (("Centre line", line), ("Centres", centres), ("Depth", depth)) if v)
                         + "</li>")
        cards.append(f"<div class=row><div class=hd><b>{escape(layout.title(g))}</b></div><ul>{''.join(lines)}</ul></div>")
    return ("<h2>Joint layout</h2>" + f"<p class=muted>Every joint, for reference. {escape(layout.MARK_TIP)}</p>"
            + "<div class='wide lay-table'>"
            + _table(["Part", "Where", "What", "Centre line", "Centres along it", "Depth"], rows)
            + "</div><div class='narrow rows'>" + "".join(cards) + "</div>")


def _instructions_html(p: Plan) -> str:
    d = p.d
    letters = {id(inst): c.letter for c in p.items for inst in c.instances}
    bought = {}
    for part in d.parts:
        if d.materials[part.material].kind == "purchased":
            bought.setdefault(part.name, []).append(part)
    flat = {c.letter: pictures.lie_flat(c.instances[0]) for c in p.items}   # as on the bench, so length reads as length
    scale = pictures.part_scale(list(flat.values()) + [ps[0] for ps in bought.values()])
    html = ["<h2>What's in it</h2><p class=muted>Drawn to the same scale; small parts also get an enlarged view.</p><div class=inv>"]
    for c in p.items:
        size = (f"Ø {fmt_in(c.t)} x {fmt_in(c.l)}" if c.shape == "cylinder"
                else f"{fmt_in(c.t)} x {fmt_in(c.w)} x {fmt_in(c.l)}")
        html.append(f"<div class=card>{pictures.part_picture(flat[c.letter], letters, scale=scale)}"
                    f"<div><b class=letter>{c.letter}</b> <b>×{c.qty}</b> {escape(c.name)}"
                    f"<div class=muted>{size}</div></div></div>")
    for name, ps in bought.items():
        html.append(f"<div class=card>{pictures.part_picture(ps[0], letters, scale=scale)}"
                    f"<div><b>×{len(ps)}</b> {escape(name)}<div class=muted>bought</div></div></div>")
    html.append("</div><p class=muted>Hardware, supplies and tools are on the "
                "<a href='#' data-tab='bom'>BOM &amp; tools</a> tab.</p>")

    phases = dict(d.phases)
    html.append("<h2>Steps</h2><div class=stepgrid>")
    for i, (st, (old, add, focus)) in enumerate(zip(d.steps, pictures.step_parts(d, d.steps)), 1):
        if i - 1 in phases:
            html.append(f"<h3 class=phase>{escape(phases[i - 1])}</h3>")
        pic = pictures.step_picture(d, st, old, add, focus, letters) if isinstance(st, Step) else None
        chips = []
        counts: dict[str, int] = {}
        qty = {c.letter: c.qty for c in p.items}
        for part in (focus or add):
            key = letters.get(id(part)) or part.name
            counts[key] = counts.get(key, 0) + 1
        if focus and isinstance(st, Step) and not st.as_built:   # prep steps apply to every piece of that letter
            counts = {k: qty.get(k, n) for k, n in counts.items()}
        for key, n in counts.items():
            chips.append(f"<span class=chip>{'<b class=letter>' + key + '</b>' if len(key) <= 2 else escape(key)} ×{n}</span>")
        for desc, n in (st.hardware if isinstance(st, Step) else []):
            chips.append(f"<span class=chip>{pictures.hardware_icon(desc)}×{n} <span class=muted>{escape(desc)}</span></span>")
        lay = layout.step_lines(_step_layout(p, st, add, focus))
        html.append(f"<div class='step{'' if pic else ' text'}'><div class=num>{i}</div><div class=body>"
                    + (f"<div class=pic>{pic}</div>" if pic else "")
                    + (f"<div class=chips>{''.join(chips)}</div>" if chips else "")
                    + f"<p>{_inline(str(st))}</p>"
                    + (f"<ul class=lay>{''.join(f'<li>{_inline(x)}</li>' for x in lay)}</ul>" if lay else "")
                    + "</div></div>")
    html.append("</div>")
    if p.layout:
        html.append(_layout_html(p))
    html += ["<h2>Finish</h2><ul>"] + [f"<li>{_inline(n)}</li>" for n in p.finish_notes] + ["</ul>"]
    stab_lines = [ln[2:] for ln in stability.report_md(p.stab).splitlines() if ln.startswith("- ")]
    html += ["<h2>Weight and stability</h2><ul>"] + [f"<li>{_inline(s)}</li>" for s in stab_lines] + ["</ul>"]
    if not p.stab.wall:
        html.append("<p class=muted>Static estimates. Anything under about 5 lb deserves an anti-tip strap or a heavier base.</p>")
    if p.checks:
        icon = {"ok": "<span class='ck ok'>&#10003;</span>", "warn": "<span class='ck warn'>!</span>",
                "info": "<span class='ck info'>i</span>"}
        html += ["<h2>Checks</h2><ul class=checks>"] + [
            f"<li>{icon[f['level']]}<b>{escape(f['title'])}.</b> {_inline(f['text'])}</li>" for f in p.checks] + ["</ul>"]
    if d.notes:
        html += ["<h2>Notes</h2><ul>"] + [f"<li>{_inline(n)}</li>" for n in d.notes] + ["</ul>"]
    return "".join(html)


def _tags(d: Design) -> dict:
    """Short tags for the library card: how it goes together, and any tool you might not own."""
    kinds = {j["kind"] + ("-pocket" if j.get("via") == "pocket" else "") for j in d.joints}
    feats = {f.get("type") for part in d.parts for f in part.features}
    joinery = [name for key, name in (("tenon", "Loose tenons"), ("dowel", "Dowels"), ("screw-pocket", "Pocket screws"))
               if key in kinds]
    joinery += [name for key, name in (("dado", "Dados"), ("notch", "Notches"), ("end_slot", "Open slot")) if key in feats]
    special = ("Loose-tenon joiner", "Pocket-hole jig", "Router", "Drill press", "Table saw", "Bandsaw")
    tools = []
    for t, _, opt in d.tools:
        plain = re.sub(r"\(.*?\)", "", t)
        if opt or " or " in plain:     # a tool with an alternative is not one you must own
            continue
        tools += [k for k in special if plain.lower().startswith(k.lower()) and k not in tools]
    return {"joinery": joinery, "tools": tools}


def _figure(m) -> str:
    """Which grain pattern the 3D view draws for a material."""
    t = m.description.lower()
    if m.kind == "prop" and any(k in t for k in ("iron", "steel")):
        return "steel"
    if m.kind == "purchased":
        return "steel" if any(k in t for k in ("steel", "nut", "rod", "plate")) else ""
    fig = ("oak" if "oak" in t or "ash" in t else "walnut" if "walnut" in t or "cherry" in t
           else "fir" if "fir" in t or "pine" in t else "maple")
    return ("ply-" if m.kind == "sheet" else "") + fig


def _cuts(part) -> list:
    """The part's notches, dados, cutouts and holes as prisms to subtract in the 3D view: each is
    {"pts": outline at its near face, "dir": the extrusion}, in the mesh's own frame (centred on the part,
    before rotation). Cutters overshoot the part's faces a little so the subtraction leaves no skins."""
    if part.shape == "cylinder":
        return []
    la, wa, ta = part.axes
    L, W, T = part.size[la], part.size[wa], part.size[ta]
    eps = 0.02
    prism = part.shape == "prism"        # extruded from its outline: (u, v) in the outline's plane, w from 0
    if prism:
        L, W = max(u for u, _ in part.profile), max(v for _, v in part.profile)

    def out(x, hi):   # push a coordinate on a face of the part just outside it
        return -eps if abs(x) < 1e-6 else hi + eps if abs(x - hi) < 1e-6 else x
    cuts = []
    feats = [f for f in part.features if not (prism and f.get("type") == "slot")]   # the viewer cuts prism slots itself
    flip = prism and (la, wa, ta) not in ((0, 1, 2), (1, 2, 0), (2, 0, 1))   # matrix4 runs w backwards then
    for pts, w0, w1 in pictures.voids(dataclasses.replace(part, features=feats)):
        if flip:
            w0, w1 = T - w1, T - w0
        w0, w1 = out(w0, T), out(w1, T)
        local = []
        for u, v in pts:
            q = [0.0, 0.0, 0.0]
            if prism:
                q = [out(u, L), out(v, W), w0]
            else:
                q[la], q[wa], q[ta] = out(u, L) - L / 2, out(v, W) - W / 2, w0 - T / 2
            local.append([round(x, 4) for x in q])
        d = [0.0, 0.0, 0.0]
        d[2 if prism else ta] = round(w1 - w0, 4)
        cuts.append({"pts": local, "dir": d})
    for f in part.features:                  # bevelled edges: a wedge the whole length, past both ends
        if f.get("type") != "bevel" or prism:
            continue
        cv, cw = f["corner"]
        v, w = cv * W, cw * T
        sv, sw = (1 if cv == 0 else -1), (1 if cw == 0 else -1)
        a, b = (v + sv * f["dv"], w), (v, w + sw * f["dw"])
        k = eps / max(math.hypot(a[0] - b[0], a[1] - b[1]), 1e-6)
        tri = [(v - sv * eps, w - sw * eps), (a[0] + (a[0] - b[0]) * k, a[1] + (a[1] - b[1]) * k),
               (b[0] + (b[0] - a[0]) * k, b[1] + (b[1] - a[1]) * k)]
        local = []
        for vv, ww in tri:
            q = [0.0, 0.0, 0.0]
            q[la], q[wa], q[ta] = -L / 2 - eps, vv - W / 2, ww - T / 2
            local.append([round(x, 4) for x in q])
        d = [0.0, 0.0, 0.0]
        d[la] = round(L + 2 * eps, 4)
        cuts.append({"pts": local, "dir": d})
    return cuts


def design_payload(design_id: str, p: Plan) -> dict:
    """Everything the page needs for one design."""
    d = p.d
    letters = {id(inst): c.letter for c in p.items for inst in c.instances}
    parts = []
    offsets = explode.offsets(d)
    for part, off in zip(d.parts + d.props, offsets + [(0.0, 0.0, 0.0)] * len(d.props)):
        m = d.materials[part.material]
        t, w, l = part.dims
        dims = f"Ø {fmt_in(t)} x {fmt_in(l)}" if part.shape == "cylinder" else f"{fmt_in(t)} x {fmt_in(w)} x {fmt_in(l)}"
        parts.append({
            "label": part.name + (f" ({part.tag})" if part.tag else "") + (" (not part of this build)" if m.kind == "prop" else ""),
            "letter": letters.get(id(part), ""),
            "dims": dims, "material": m.description,
            "size": part.size, "matrix": part.matrix4(), "shape": part.shape, "axis": part.length_axis,
            "open": any(f.get("type") == "open_ends" for f in part.features),
            "profile": part.profile, "depth": part.size[part.axes[2]],
            "holes": [stadium(f["a"], f["b"], f["d"]) for f in part.features if f.get("type") == "slot"],
            "color": m.color, "opacity": m.opacity, "glow": m.glow, "stainable": m.takes_stain, "group": part.group,
            "cuts": _cuts(part),
            "explode": off, "figure": _figure(m), "thick": part.axes[2] if part.shape != "prism" else 2,
            "grain": part.length_axis if part.shape != "prism" else 0,
            "marks": [{"kind": kind, "pts": [[round(x - n[i] * 0.012, 4) for i, x in enumerate(q)]
                                             for q in joinery.outline(kind, c, n, al, mk)]}
                      for kind, c, n, al, mk in joinery.marks_world(part)],
        })

    def unique_ids(svg, k):  # several SVGs share one page, so their marker/clip ids must not collide
        return re.sub(r"(id='|url\(#)(arr|clip\d+)", lambda mm: f"{mm.group(1)}{design_id}s{k}{mm.group(2)}", svg)
    sheets = "<p class='muted screen-only'>Tap a sheet to open it full screen and zoom.</p>" + "".join(
        f"<figure class=zoomable data-title='{name}'>{unique_ids(svg, k)}<figcaption>{name}</figcaption></figure>"
                     for k, (name, svg) in enumerate(p.sheets.items()))
    return {
        "id": design_id, "title": d.title, "description": d.description, "size": p.size,
        "weight": round(p.stab.weight), "species": d.species or "", "nparts": sum(c.qty for c in p.items),
        "stain": finishes.stain(d.stain).name,
        "thumb": pictures.thumbnail(d),
        "tags": _tags(d),
        "groups": sorted({x.group for x in d.parts + d.props}),
        "model": {"parts": parts, "joints": [j for j in d.joints if j["kind"] != "glue"],
                  "gaps": explode.gaps(d), "motions": motion.export(d)},
        "bom": f"<p>{_inline(d.description)}</p>" + _bom_html(p),
        "drawings": sheets,
        "instructions": _instructions_html(p),
    }


PAGE_CSS = """
  :root { --ink:#2b241c; --muted:#7a6f63; --line:#e3ddd3; --accent:#8a5a2b; --bg:#f4f1ec; }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; font: 14px/1.5 system-ui, -apple-system, sans-serif; color: var(--ink); background: #fff; }
  header { display: flex; align-items: center; gap: 12px; padding: 10px 18px; border-bottom: 1px solid var(--line); background: #fff;
           position: sticky; top: 0; z-index: 5; flex-wrap: wrap; min-height: 54px; }
  header h1 { font-size: 17px; margin: 0; white-space: nowrap; }
  header .meta { color: var(--muted); font-size: 13px; min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
  @media screen and (min-width: 701px) {   /* one row: the size and version give way before the tabs wrap */
    header { flex-wrap: nowrap; } header nav, header .btn { flex-shrink: 0; } #variant, #choices { min-width: 80px; flex-shrink: 1; }
  }
  button, select, input { font: inherit; }
  .btn { border: 1px solid var(--line); background: #fff; padding: 6px 14px; border-radius: 6px; cursor: pointer; }
  .btn.on { background: var(--ink); color: #fff; border-color: var(--ink); }
  .btn.small { padding: 2px 8px; font-size: 12px; }
  nav { display: flex; gap: 4px; margin-left: auto; }
  .btn.action { border-color: var(--accent); color: var(--accent); font-weight: 600; }
  .btn.action:hover { background: var(--accent); color: #fff; }
  .short, .brk { display: none; }
  #variant, #choices select { border: 1px solid var(--line); border-radius: 6px; padding: 5px 8px; background: #fff; max-width: 260px; }
  #choices { display: flex; gap: 6px; } #choices.hidden { display: none; } #choices select { max-width: 190px; min-width: 0; }
  #home { max-width: 1200px; margin: 0 auto; padding: 24px; }
  #home h2 { border: none; margin: 4px 0 4px; font-size: 22px; }
  .search { margin: 10px 0 20px; padding: 8px 12px; width: 320px; max-width: 100%; border: 1px solid var(--line); border-radius: 6px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 18px; }
  .cats { display: flex; flex-wrap: wrap; gap: 6px; margin: -8px 0 14px; } .cats:empty { display: none; }
  .chip { border: 1px solid var(--line); background: #fff; border-radius: 16px; padding: 4px 14px; font-size: 13px; cursor: pointer; }
  .chip.on { background: var(--ink); color: #fff; border-color: var(--ink); }
  h3.cat { font-size: 16px; margin: 22px 0 10px; } h3.cat:first-child { margin-top: 4px; } h3.cat .muted { font-weight: normal; font-size: 13px; }
  .grid .card { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; cursor: pointer; background: #fff;
          transition: box-shadow .15s, transform .15s; display: flex; flex-direction: column; }
  .grid .card:hover { box-shadow: 0 4px 14px rgba(0,0,0,.12); transform: translateY(-2px); }
  .grid .thumb { background: #faf8f4; display: flex; justify-content: center; align-items: center; padding: 6px; }
  .grid .thumb { height: 220px; }
  .grid .thumb svg { width: 100%; height: 100%; display: block; }
  .grid .body { padding: 10px 14px 14px; flex: 1; display: flex; flex-direction: column; }
  .grid h3 { margin: 0 0 4px; font-size: 15px; }
  .grid p { margin: 0 0 8px; font-size: 13px; color: #4b4339; }
  .tags { display: flex; flex-wrap: wrap; gap: 4px; margin: 0 0 8px; }
  .tag { font-size: 11px; padding: 1px 8px; border-radius: 10px; background: #f3e9dc; color: #6b4520; white-space: nowrap; }
  .tag.tool { background: #e9ecef; color: #3d4650; }
  .grid .facts { font-size: 12px; color: var(--muted); margin-top: auto; }
  section.tab { display: none; } section.tab.on { display: block; }
  #tab-3d { position: fixed; top: var(--header-h, 54px); left: 0; right: 0; bottom: 0; } #tab-3d.on { display: block; }
  #view { position: absolute; inset: 0; background: var(--bg); }
  .panel { position: absolute; background: rgba(255,255,255,.93); border-radius: 8px; padding: 10px 14px; box-shadow: 0 1px 4px rgba(0,0,0,.15); }
  #controls { top: 12px; left: 12px; width: 300px; }
  #controls .row { display: flex; align-items: center; gap: 8px; margin: 6px 0; flex-wrap: wrap; }
  #controls label { font-size: 13px; }
  #controls input[type=range] { flex: 1; }
  #controls input[type=color] { width: 44px; height: 28px; padding: 0; border: 1px solid var(--line); border-radius: 4px; }
  .swatches { display: flex; gap: 4px; flex-wrap: wrap; margin: 4px 0 2px; }
  .swatches span { width: 20px; height: 20px; border-radius: 4px; border: 1px solid rgba(0,0,0,.2); cursor: pointer; }
  .swatches span.on { outline: 2px solid var(--ink); outline-offset: 1px; }
  #info { bottom: 12px; left: 12px; min-width: 220px; } #info span { color: var(--muted); font-size: 12px; }
  #motions { top: 12px; right: 12px; display: flex; flex-direction: column; gap: 6px; padding: 8px 10px; }
  #motions.hidden { display: none; }
  #motions .mlabel { font-size: 12px; color: var(--muted); }
  #motions button.on { background: var(--ink, #222); color: #fff; }
  #controls-toggle { display: none; }
  @media screen and (max-width: 700px) {
    header { gap: 6px 8px; padding: 8px 10px; }
    header h1 { font-size: 15px; flex: 1; min-width: 0; order: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    #lib-btn { order: 0; padding: 4px 10px; }
    #print-btn { order: 2; padding: 4px 10px; }
    .long { display: none; } .short { display: inline; }
    .brk { display: block; flex-basis: 100%; height: 0; order: 3; } .brk.b2 { order: 5; }
    header .meta { font-size: 12px; order: 4; }
    #variant { order: 4; flex: 1; min-width: 0; max-width: none; padding: 3px 6px; font-size: 13px; }
    #choices { order: 4; flex: 1 1 100%; min-width: 0; gap: 4px; }
    #choices select { flex: 1; min-width: 0; max-width: none; padding: 3px 4px; font-size: 13px; }
    nav { margin-left: 0; width: 100%; order: 6; gap: 0; border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }
    nav .btn { flex: 1; white-space: nowrap; padding: 6px 4px; border: none; border-radius: 0; font-size: 13px; }
    nav .btn + .btn { border-left: 1px solid var(--line); }
    .grid { grid-template-columns: 1fr; gap: 10px; }
    .grid .card { flex-direction: row; }
    .grid .card:hover { transform: none; }
    .grid .thumb { width: 118px; height: auto; flex: none; padding: 6px 4px; }
    .grid .thumb svg { max-height: 190px; }
    .grid .body { padding: 8px 10px 10px; }
    .grid p { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; font-size: 12.5px; }
    .grid h3 { font-size: 14px; }
    .search { width: 100%; margin: 8px 0 12px; }
    #controls { top: 8px; left: 8px; right: 8px; width: auto; max-height: calc(100% - 90px); overflow-y: auto; padding: 8px 10px; }
    #controls-toggle { display: block; width: 100%; text-align: left; }
    #controls:not(.open) #controls-body { display: none; }
    #info { left: 8px; right: 8px; bottom: 8px; min-width: 0; font-size: 13px; }
    #motions { top: auto; bottom: 56px; left: 8px; right: 8px; flex-direction: row; flex-wrap: wrap; align-items: center; }
    .doc { padding: 4px 12px 40px; }
    table { display: block; overflow-x: auto; }
    #home { padding: 14px; }
  }
  .doc { max-width: 1100px; margin: 0 auto; padding: 8px 24px 60px; }
  h2 { font-size: 18px; margin: 28px 0 10px; border-bottom: 2px solid var(--ink); padding-bottom: 4px; }
  h3 { font-size: 15px; margin: 20px 0 8px; }
  table { border-collapse: collapse; width: 100%; font-size: 13px; }
  th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }
  th { background: #faf8f4; } td.n, th.n { text-align: right; }
  .muted { color: var(--muted); font-size: 12px; }
  ul.buy { padding-left: 18px; } ul.buy li { margin-bottom: 10px; }
  .cutting svg { display: block; max-width: 100%; height: auto; margin: 4px 0 10px; }
  .zoomable { cursor: zoom-in; }
  ul.hwlist { list-style: none; padding: 0; } ul.hwlist li { display: flex; gap: 8px; align-items: flex-start; }
  ul.hwlist svg { width: 30px; height: 30px; flex: none; }
  ul.tools { padding-left: 18px; } ul.tools li { margin-bottom: 8px; }
  .narrow { display: none; }
  .cuts td:nth-child(n+3):nth-child(-n+6) { white-space: nowrap; }
  .rows .row { border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px; margin: 8px 0; font-size: 13px; }
  .rows .hd { display: flex; align-items: center; gap: 6px; }
  .rows .qty { margin-left: auto; font-weight: 700; }
  .rows .size { font-weight: 600; margin: 2px 0; }
  .rows .note { margin-top: 4px; color: #4b4339; }
  .rows ul { padding-left: 18px; margin: 6px 0 0; } .rows li { margin: 4px 0; } .rows li .muted { margin-right: 4px; }
  @media screen and (max-width: 700px) { .wide { display: none; } .narrow { display: block; } }
  ol.steps li { margin-bottom: 10px; }
  .inv { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 10px; }
  .inv .card { border: 1px solid var(--line); border-radius: 6px; padding: 6px 8px 8px; font-size: 13px; }
  .inv svg { width: 100%; height: auto; display: block; }
  .letter { display: inline-block; min-width: 22px; height: 22px; line-height: 20px; border: 1.5px solid #111; border-radius: 50%;
            text-align: center; font-size: 13px; background: #fff; }
  .hw { display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0; }
  .chip { display: inline-flex; align-items: center; gap: 4px; border: 1px solid var(--line); border-radius: 18px;
          padding: 2px 10px 2px 4px; font-size: 13px; background: #fff; }
  .chip svg { width: 26px; height: 26px; }
  details.tools { margin: 8px 0 4px; } details.tools summary { cursor: pointer; font-weight: 600; }
  .stepgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(380px, 1fr)); gap: 16px; align-items: start; }
  .step { border: 1px solid var(--line); border-radius: 8px; padding: 10px 14px 12px; position: relative; break-inside: avoid; }
  .stepgrid h3.phase { grid-column: 1 / -1; margin: 18px 0 -4px; font-size: 16px; color: var(--accent);
                       border-bottom: 1px solid var(--line); padding-bottom: 3px; }
  .stepgrid h3.phase:first-child { margin-top: 0; }
  .step.text { grid-column: 1 / -1; display: flex; gap: 12px; align-items: baseline; padding: 8px 14px; background: #faf8f4; }
  .step.text .num { font-size: 22px; flex: none; }
  .step.text p { margin: 0; }
  .step .num { font-size: 34px; font-weight: 800; line-height: 1; }
  .step .pic svg { width: 100%; height: auto; display: block; }
  .step ul.lay { margin: 6px 0 0; padding-left: 18px; font-size: 12.5px; color: #4b4339; }
  .step ul.lay li { margin: 2px 0; }
  .lay-table { overflow-x: auto; } .lay-table td { font-size: 13px; }
  .step .chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 4px 0 6px; }
  .step p { margin: 4px 0 0; font-size: 14px; line-height: 1.45; }
  @media screen and (max-width: 700px) {
    .stepgrid { grid-template-columns: 1fr; gap: 12px; }
    .step { padding: 8px 10px 10px; }
    .step .num { font-size: 26px; }
    .inv { grid-template-columns: repeat(2, 1fr); gap: 8px; }
    .inv .card { font-size: 12px; padding: 4px 6px 6px; }
    .inv svg { max-height: 84px; }
    h2 { font-size: 17px; margin-top: 22px; }
  }
  #zoom { position: fixed; inset: 0; z-index: 50; background: #fff; touch-action: none; }
  #zoom-stage { position: absolute; inset: 0 0 52px 0; overflow: hidden; }
  #zoom-stage svg { position: absolute; left: 0; top: 0; max-width: none; border: none; margin: 0; }
  #zoom-bar { position: absolute; left: 0; right: 0; bottom: 0; height: 52px; display: flex; align-items: center; gap: 6px;
              padding: 0 10px; border-top: 1px solid var(--line); background: #fff; }
  #zoom-bar .btn { min-width: 44px; height: 38px; font-size: 18px; padding: 0 10px; }
  #zoom-title { flex: 1; min-width: 0; font-size: 13px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  ul.checks { list-style: none; padding: 0; } ul.checks li { margin: 6px 0; padding-left: 28px; position: relative; }
  .ck { position: absolute; left: 0; top: 1px; width: 20px; height: 20px; border-radius: 50%; text-align: center;
        font-weight: 700; font-size: 12px; line-height: 20px; color: #fff; }
  .ck.ok { background: #4c8a4a; } .ck.warn { background: #c0632b; } .ck.info { background: #7a6f63; }
  figure { margin: 18px 0 30px; } figure svg { width: 100%; height: auto; border: 1px solid var(--line); }
  figcaption { font-size: 12px; color: var(--muted); }
  code { background: #f3efe8; padding: 1px 4px; border-radius: 3px; }
  .hidden { display: none !important; }
  .print-only { display: none; }
  @media print {
    @page { size: letter; margin: 0.45in; }
    @page sheet { size: letter landscape; margin: 0.35in; }
    html, body { height: auto; font-size: 11px; }
    * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    header nav, header .btn, #variant, #choices, #tab-3d, #home, details.tools, #zoom, .screen-only { display: none !important; }
    .print-only { display: inline; }
    header { position: static; border-bottom: 2px solid var(--ink); padding: 0 0 6px; min-height: 0; }
    header h1 { font-size: 20px; }
    header .meta { display: block !important; width: 100%; font-size: 12px; }
    section.tab { display: block !important; break-before: page; }
    #tab-bom { break-before: auto; }
    .doc { max-width: none; padding: 0; }
    h2 { margin: 16px 0 8px; break-after: avoid; } h3, h2 + p { break-after: avoid; }
    .cutting { break-inside: avoid; }
    tr, li, .cutting svg, .inv .card { break-inside: avoid; }
    thead { display: table-header-group; }
    #tab-drawings figure { page: sheet; break-before: page; margin: 0; }
    #tab-drawings figure svg { border: none; width: 100%; height: auto; max-height: 7.4in; }
    #tab-drawings figure:first-child { break-before: auto; }
    .stepgrid { display: block; }   /* grid items split across pages; inline blocks never do */
    .stepgrid .step { display: inline-block; width: calc(50% - 6px); vertical-align: top; margin: 0 0 10px; }
    .stepgrid .step:nth-of-type(odd) { margin-right: 8px; }
    .stepgrid .step.text { display: flex; width: 100%; margin-right: 0; }
    .step { break-inside: avoid; padding: 6px 10px 8px; }
    .step .num { font-size: 24px; }
    .step p { font-size: 11px; }
    .inv { grid-template-columns: repeat(4, 1fr); }
    .card:hover { box-shadow: none; transform: none; }
    .stepgrid h3.phase { break-after: avoid; margin-top: 8px; }
    .step.text { padding: 4px 10px; } .step.text .num { font-size: 18px; }
  }
"""

PAGE_JS = r"""
const LIB = window.WOODPLAN_LIBRARY;
const PRESETS = window.WOODPLAN_STAINS;
const $ = (s) => document.querySelector(s);
const single = LIB.length === 1;
let current = null;

// ---------------------------------------------------------------- stains
// Presets can be edited in place (edits are remembered); custom stains can be saved and deleted.
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('woodplan.' + k)) ?? d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem('woodplan.' + k, JSON.stringify(v)); } catch (e) {} },
};
let custom = store.get('customStains', []);
let edits = store.get('presetEdits', {});
const stainList = () => [
  ...PRESETS.map((s) => ({ ...s, ...(edits[s.name] || {}), preset: true, edited: !!edits[s.name] })),
  ...custom.map((s) => ({ ...s, custom: true })),
];
const findStain = (name) => stainList().find((s) => s.name === name) || stainList()[0];
let stainName = null;
let stainPicked = false;  // once the user picks a stain, it follows them across designs

function renderStainUI() {
  const sel = $('#stain');
  sel.innerHTML = '';
  const g1 = document.createElement('optgroup'); g1.label = 'Presets';
  const g2 = document.createElement('optgroup'); g2.label = 'My stains';
  for (const s of stainList()) (s.custom ? g2 : g1).appendChild(new Option(s.name + (s.edited ? ' (edited)' : ''), s.name));
  sel.appendChild(g1);
  if (custom.length) sel.appendChild(g2);
  sel.value = stainName;
  const sw = $('#swatches');
  sw.innerHTML = '';
  for (const s of stainList()) {
    const span = document.createElement('span');
    span.title = s.name;
    span.style.background = s.color || 'repeating-linear-gradient(45deg,#fff,#fff 3px,#ddd 3px,#ddd 6px)';
    span.className = s.name === stainName ? 'on' : '';
    span.onclick = () => selectStain(s.name);
    sw.appendChild(span);
  }
  const s = findStain(stainName);
  $('#stain-color').value = s.color || '#c49a5c';
  $('#stain-color').disabled = !s.color && !s.custom;
  $('#stain-strength').value = Math.round((s.strength || 0) * 100);
  $('#stain-strength-val').textContent = Math.round((s.strength || 0) * 100) + '%';
  $('#stain-reset').classList.toggle('hidden', !s.edited);
  $('#stain-delete').classList.toggle('hidden', !s.custom);
  $('#stain-note').textContent = s.notes || '';
}
function applyStain() {
  const s = findStain(stainName);
  window.woodplan.setStain(s.color ? { color: s.color, strength: s.strength } : null);
}
function selectStain(name) { stainName = name; stainPicked = true; renderStainUI(); applyStain(); }
function editStain(changes) {
  const s = findStain(stainName);
  if (s.custom) {
    custom = custom.map((c) => (c.name === s.name ? { ...c, ...changes } : c));
    store.set('customStains', custom);
  } else {
    edits[s.name] = { ...(edits[s.name] || {}), color: s.color || '#c49a5c', strength: s.strength, ...changes };
    store.set('presetEdits', edits);
  }
  stainPicked = true;
  renderStainUI(); applyStain();
}
function renderMotions(ms) {
  const box = $('#motions');
  box.classList.toggle('hidden', !ms.length);
  box.innerHTML = ms.length ? '<span class="mlabel">Show how it moves</span>' + ms.map((m, i) =>
    `<button class="btn small" data-m="${i}">&#9654; ${m.label}</button>`).join('') : '';
  for (const b of box.querySelectorAll('button')) b.onclick = () => {
    const out = window.woodplan.playMotion(+b.dataset.m);
    b.classList.toggle('on', out);
    b.innerHTML = (out ? '&#9664; ' : '&#9654; ') + ms[+b.dataset.m].label;
  };
}
function setupStainUI() {
  $('#stain').onchange = (e) => selectStain(e.target.value);
  $('#stain-color').oninput = (e) => editStain({ color: e.target.value, strength: Math.max(findStain(stainName).strength, 0.3) });
  $('#stain-strength').oninput = (e) => editStain({ strength: e.target.value / 100 });
  $('#stain-reset').onclick = () => { delete edits[stainName]; store.set('presetEdits', edits); renderStainUI(); applyStain(); };
  $('#stain-delete').onclick = () => {
    custom = custom.filter((c) => c.name !== stainName); store.set('customStains', custom);
    selectStain(PRESETS[0].name);
  };
  $('#stain-save').onclick = () => {
    const s = findStain(stainName);
    const name = (prompt('Name for this stain:', s.custom ? s.name : s.name + ' custom') || '').trim();
    if (!name) return;
    if (PRESETS.some((p) => p.name === name)) { alert('That name is a preset. Pick another.'); return; }
    custom = custom.filter((c) => c.name !== name).concat([{ name, color: s.color || '#c49a5c', strength: s.strength || 0.5 }]);
    store.set('customStains', custom);
    if (s.preset && s.edited) { delete edits[s.name]; store.set('presetEdits', edits); }  // the copy keeps the edit
    selectStain(name);
  };
}

// ------------------------------------------------------------- library
// Categories, in this order; a design's module sets CATEGORY.
const CATS = [['Home', 'Furniture and home'], ['Shop', 'Shop furniture and storage'], ['Jigs', 'Jigs and workholding']];
let homeCat = '';
function renderCats() {
  const have = new Set(LIB.map((d) => d.category || 'Other'));
  const cats = CATS.filter(([k]) => have.has(k)).concat([...have].filter((k) => !CATS.some(([c]) => c === k)).map((k) => [k, k]));
  if (cats.length < 2) { $('#cats').innerHTML = ''; return cats; }
  $('#cats').innerHTML = [['', 'All']].concat(cats).map(([k]) => `<button class="chip${k === homeCat ? ' on' : ''}" data-cat="${k}">${k || 'All'}</button>`).join('');
  for (const b of document.querySelectorAll('#cats .chip')) b.onclick = () => { homeCat = b.dataset.cat; renderHome($('#search').value); };
  return cats;
}
function renderHome(filter = '') {
  const f = filter.toLowerCase();
  const cats = renderCats();
  const hits = LIB.filter((d) => (d.title + ' ' + d.description + ' ' + d.species + ' ' + (d.category || '')).toLowerCase().includes(f)
    && (!homeCat || (d.category || 'Other') === homeCat));
  const groups = cats.length < 2 ? [[null, hits]] : cats.map(([k, label]) => [label, hits.filter((d) => (d.category || 'Other') === k)]).filter(([, ds]) => ds.length);
  $('#grid').innerHTML = groups.map(([label, ds]) => (label ? `<h3 class="cat">${label} <span class="muted">${ds.length}</span></h3>` : '')
    + '<div class="grid">' + ds.map((d) => `<div class="card" data-id="${d.id}"><div class="thumb">${d.thumb}</div><div class="body">
      <h3>${d.title}</h3><p>${d.description}</p>
      <div class="tags">${(d.tags?.joinery || []).map((t) => `<span class="tag">${t}</span>`).join('')}${(d.tags?.tools || []).map((t) => `<span class="tag tool">${t}</span>`).join('')}</div>
      <div class="facts">${d.size} · ~${d.weight} lb · ${d.nparts} parts${d.species ? ' · ' + d.species : ''}${(d.variants || []).length > 1 ? ' · ' + d.variants.length + ' versions' : ''}</div></div></div>`).join('') + '</div>').join('')
    || '<p class="muted">No designs match.</p>';
  for (const c of document.querySelectorAll('#grid .card')) c.onclick = () => go(c.dataset.id, '3d', 'default');
}

// ------------------------------------------------------------- variants
// Ready-made versions of a design. project.html carries them inline; library.html loads
// variants/<id>--<key>.js the first time one is picked.
const VAR = window.WOODPLAN_VARIANTS || {};
const waiting = {};
window.WOODPLAN_ADD_VARIANT = (p) => {
  const k = p.id + '--' + p.variant;
  VAR[k] = p;
  (waiting[k] || []).forEach((f) => f(p));
  delete waiting[k];
};
function getVariant(d, key) {
  if (!key || key === 'default' || !(d.variants || []).some((v) => v.key === key)) return Promise.resolve(d);
  const k = d.id + '--' + key;
  if (VAR[k]) return Promise.resolve(VAR[k]);
  return new Promise((resolve, reject) => {
    (waiting[k] = waiting[k] || []).push(resolve);
    if (waiting[k].length > 1) return;
    const sc = document.createElement('script');
    sc.src = `variants/${k}.js`;
    sc.onerror = () => { delete waiting[k]; reject(new Error('Could not load ' + sc.src)); };
    document.head.appendChild(sc);
  });
}
// A design with options (size, frame width, ...) gets one picker per option. The first is never
// greyed out: picking it moves the others to the nearest version that exists. A value of a later
// option that doesn't exist with the earlier picks is greyed out, with its note saying why.
const sameChoice = (a, b) => Object.keys(a).every((k) => a[k] === b[k]);
function pickChoice(base, cur, name, val) {
  const names = base.options.map((o) => o.name);
  let best = null, bs = -1;
  for (const x of base.variants) {
    if (x.choice[name] !== val) continue;
    const s = names.reduce((t, n, i) => t + (n !== name && x.choice[n] === cur[n] ? 2 ** (names.length - i) : 0), 0);
    if (s > bs) { bs = s; best = x; }
  }
  const tab = document.querySelector('#design-nav button.on')?.dataset.tab || '3d';
  if (best) go(current.id, tab, best.key);
}
function renderChoices(base, v) {
  const box = $('#choices');
  box.innerHTML = base.options.map((o, i) => `<select data-opt="${o.name}" title="${o.label}" aria-label="${o.label}">`
    + o.values.map((val) => {
      const ok = i === 0 || base.variants.some((x) => sameChoice(x.choice, { ...v.choice, [o.name]: val.key }));
      return `<option value="${val.key}"${ok ? '' : ' disabled'}>${val.label}${ok || !val.note ? '' : ' · ' + val.note}</option>`;
    }).join('') + '</select>').join('');
  for (const s of box.querySelectorAll('select')) {
    s.value = v.choice[s.dataset.opt];
    s.onchange = () => pickChoice(base, v.choice, s.dataset.opt, s.value);
  }
}
function renderVariants(base, p) {
  const sel = $('#variant');
  const vs = base.variants || [];
  const opts = !!(base.options && vs.length > 1);
  $('#choices').classList.toggle('hidden', !opts);
  if (opts) renderChoices(base, vs.find((x) => x.key === (p.variant || 'default')) || vs[0]);
  sel.classList.toggle('hidden', opts || vs.length < 2);
  sel.innerHTML = vs.map((v) => `<option value="${v.key}">${v.label}</option>`).join('');
  sel.value = p.variant || 'default';
  const v = vs.find((x) => x.key === (p.variant || 'default'));
  $('#variant-label').textContent = vs.length > 1 && v ? 'Version: ' + v.label : '';
}

function showDesign(d, tab) {
  const vkey = (x) => x.id + '--' + (x.variant || 'default');
  if (!current || vkey(current) !== vkey(d)) {
    current = d;
    $('#title').textContent = d.title;
    $('#meta').textContent = `${d.size} (W x D x H) · about ${d.weight} lb`;
    $('#bom').innerHTML = d.bom;
    $('#drawings').innerHTML = d.drawings;
    $('#instructions').innerHTML = d.instructions;
    $('#groups').innerHTML = d.groups.map((g) => `<label><input type="checkbox" data-group="${g}" checked> ${g}</label>`).join(' ');
    for (const box of document.querySelectorAll('#groups input'))
      box.onchange = () => window.woodplan.setGroupVisible(box.dataset.group, box.checked);
    if (!stainPicked) stainName = d.stain;
    window.woodplan.load(d.model);
    renderMotions(d.model.motions || []);
    renderStainUI(); applyStain();
  }
  renderVariants(LIB.find((x) => x.id === d.id) || d, d);
  $('#home').classList.add('hidden');
  $('#lib-btn').classList.toggle('hidden', single);
  $('#design-nav').classList.remove('hidden');
  $('#print-btn').classList.remove('hidden');
  $('#meta').classList.remove('hidden');
  for (const b of document.querySelectorAll('#design-nav button[data-tab]')) b.classList.toggle('on', b.dataset.tab === tab);
  for (const s of document.querySelectorAll('section.tab')) s.classList.toggle('on', s.id === 'tab-' + tab);
  fitHeader();
  if (tab !== '3d') window.scrollTo(0, 0);
}

function route() {
  const h = new URLSearchParams(location.hash.slice(1));
  const d = LIB.find((x) => x.id === h.get('design')) || (single ? LIB[0] : null);
  if (d) {
    const tab = h.get('tab') || '3d';
    getVariant(d, h.get('v')).then((p) => showDesign(p, tab), (e) => { alert(e.message); showDesign(d, tab); });
    return;
  }
  current = null;
  $('#variant').classList.add('hidden');
  $('#choices').classList.add('hidden');
  $('#title').textContent = 'Design Library';
  $('#home').classList.remove('hidden');
  $('#lib-btn').classList.add('hidden');
  $('#design-nav').classList.add('hidden');
  $('#print-btn').classList.add('hidden');
  $('#meta').classList.add('hidden');
  for (const s of document.querySelectorAll('section.tab')) s.classList.remove('on');
}
function go(id, tab, v) {
  if (v === undefined && current && current.id === id) v = current.variant;
  location.hash = id ? `design=${id}` + (v && v !== 'default' ? `&v=${v}` : '') + `&tab=${tab}` : '';
}

// ------------------------------------------------------------- zoom
// Tap a drawing or cutting diagram to open it full screen: drag to pan, pinch or wheel to zoom,
// double-tap to zoom in or back out. The phone's back button closes it.
const Z = { s: 1, x: 0, y: 0, w: 0, h: 0, svg: null, pts: new Map(), last: null, tap: 0 };
function zApply() {
  Z.svg.style.width = Z.w * Z.s + 'px'; Z.svg.style.height = Z.h * Z.s + 'px';
  Z.svg.style.transform = `translate(${Z.x}px, ${Z.y}px)`;
}
function zFit() {
  const st = $('#zoom-stage'), W = st.clientWidth, H = st.clientHeight, r = Z.ratio;
  Z.w = Math.min(W - 16, (H - 16) / r); Z.h = Z.w * r; Z.s = 1;
  Z.x = (W - Z.w) / 2; Z.y = (H - Z.h) / 2; zApply();
}
function zAt(f, cx, cy) {
  const ns = Math.min(Math.max(Z.s * f, 1), 12); f = ns / Z.s;
  Z.x = cx - (cx - Z.x) * f; Z.y = cy - (cy - Z.y) * f; Z.s = ns; zApply();
}
function zOpen(el) {
  const src = el.querySelector('svg'); if (!src) return;
  const r = src.getBoundingClientRect(); Z.ratio = r.height / r.width;
  Z.svg = src.cloneNode(true); Z.svg.removeAttribute('width'); Z.svg.removeAttribute('height');
  $('#zoom-stage').replaceChildren(Z.svg);
  $('#zoom-title').textContent = el.dataset.title || '';
  $('#zoom').classList.remove('hidden'); document.body.style.overflow = 'hidden';
  zFit(); history.pushState({ zoom: 1 }, '');
}
function zHide() { $('#zoom').classList.add('hidden'); document.body.style.overflow = ''; Z.pts.clear(); }
function zClose() { if (history.state && history.state.zoom) history.back(); else zHide(); }
function setupZoom() {
  const st = $('#zoom-stage'), mid = () => [st.clientWidth / 2, st.clientHeight / 2];
  const local = (e) => { const r = st.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const pair = () => { const [a, b] = [...Z.pts.values()];
    return { d: Math.hypot(a[0] - b[0], a[1] - b[1]), c: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] }; };
  st.addEventListener('pointerdown', (e) => {
    st.setPointerCapture(e.pointerId); Z.pts.set(e.pointerId, local(e));
    Z.last = Z.pts.size === 2 ? pair() : null;
    if (Z.pts.size === 1) {
      const now = Date.now(), p = local(e);
      if (now - Z.tap < 300) { if (Z.s > 1.05) zFit(); else zAt(3, p[0], p[1]); Z.tap = 0; } else Z.tap = now;
    }
  });
  st.addEventListener('pointermove', (e) => {
    if (!Z.pts.has(e.pointerId)) return;
    const prev = Z.pts.get(e.pointerId), p = local(e);
    Z.pts.set(e.pointerId, p);
    if (Z.pts.size === 1) { Z.x += p[0] - prev[0]; Z.y += p[1] - prev[1]; zApply(); }
    else if (Z.pts.size === 2 && Z.last) {
      const now = pair();
      Z.x += now.c[0] - Z.last.c[0]; Z.y += now.c[1] - Z.last.c[1];
      zAt(now.d / Math.max(Z.last.d, 1), now.c[0], now.c[1]); Z.last = now;
    }
  });
  const up = (e) => { Z.pts.delete(e.pointerId); Z.last = Z.pts.size === 2 ? pair() : null; };
  st.addEventListener('pointerup', up); st.addEventListener('pointercancel', up);
  st.addEventListener('wheel', (e) => { e.preventDefault(); const p = local(e); zAt(Math.exp(-e.deltaY * 0.0015), p[0], p[1]); },
                      { passive: false });
  for (const b of document.querySelectorAll('#zoom-bar [data-z]')) b.onclick = () => {
    const z = b.dataset.z;
    if (z === 'close') zClose(); else if (z === 'fit') zFit(); else zAt(z === 'in' ? 1.6 : 1 / 1.6, ...mid());
  };
  window.addEventListener('popstate', () => { if (!$('#zoom').classList.contains('hidden')) zHide(); });
  window.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !$('#zoom').classList.contains('hidden')) zClose(); });
  window.addEventListener('resize', () => { if (!$('#zoom').classList.contains('hidden')) zFit(); });
  document.addEventListener('click', (e) => {
    const z = e.target.closest('.doc .zoomable');
    if (z) { zOpen(z); return; }
    const a = e.target.closest('.doc a[data-tab]');
    if (a && current) { e.preventDefault(); go(current.id, a.dataset.tab); }
  });
}

// Keep the 3D view just below the header, whatever height it wraps to.
function fitHeader() {
  document.documentElement.style.setProperty('--header-h', document.querySelector('header').offsetHeight + 'px');
  window.woodplan.resize();
}

function start() {
  setupStainUI();
  setupZoom();
  $('#joinery').onchange = (e) => window.woodplan.setJoinery(e.target.checked);
  $('#explode').oninput = (e) => window.woodplan.setExplode(e.target.value / 100);
  $('#controls-toggle').onclick = () => $('#controls').classList.toggle('open');
  new ResizeObserver(fitHeader).observe(document.querySelector('header'));
  window.addEventListener('resize', fitHeader);
  renderHome();
  $('#search').oninput = (e) => renderHome(e.target.value);
  $('#lib-btn').onclick = () => go(null);
  $('#print-btn').onclick = () => window.print();
  $('#variant').onchange = (e) => {
    const tab = document.querySelector('#design-nav button.on')?.dataset.tab || '3d';
    go(current.id, tab, e.target.value);
  };
  for (const b of document.querySelectorAll('#design-nav button[data-tab]')) b.onclick = () => go(current.id, b.dataset.tab);
  window.addEventListener('hashchange', route);
  route();
}
if (window.woodplan) start(); else window.addEventListener('woodplan-ready', start);
"""


def site_html(payloads: list[dict], title: str = "Design Library", inline_variants: list[dict] = ()) -> str:
    stains = [{"name": s.name, "color": s.color, "strength": s.strength, "notes": s.notes} for s in finishes.STAINS.values()]
    bundle = (ASSETS / "viewer.bundle.js").read_text()
    lib = json.dumps(payloads).replace("</", "<\\/")
    inline = "".join(f"window.WOODPLAN_VARIANTS[{json.dumps(v['id'] + '--' + v['variant'])}] = "
                     + json.dumps(v).replace("</", "<\\/") + ";" for v in inline_variants)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><style>{PAGE_CSS}</style></head>
<body>
<header><button id="lib-btn" class="btn" title="Back to the library"><span class="long">&larr; Library</span><span class="short">&larr;</span></button><h1 id="title">{escape(title)}</h1>
<i class="brk"></i><div id="meta" class="meta"></div><select id="variant" class="hidden" title="Version"></select><div id="choices" class="hidden"></div><i class="brk b2"></i>
<nav id="design-nav" class="hidden"><button class="btn" data-tab="3d"><span class="long">3D model</span><span class="short">3D</span></button><button class="btn" data-tab="bom"><span class="long">BOM &amp; tools</span><span class="short">BOM</span></button><button class="btn" data-tab="drawings">Drawings</button><button class="btn" data-tab="instructions"><span class="long">Instructions</span><span class="short">Steps</span></button></nav>
<button class="btn action hidden" id="print-btn" title="Shopping list, cut list, cutting diagrams, drawings and instructions, ready to print or save as PDF">&#9113; Print</button>
<span id="variant-label" class="print-only meta"></span></header>

<main id="home" class="hidden"><h2>Design library</h2><div class="muted">{len(payloads)} design{'s' if len(payloads) != 1 else ''}. Tap one to open it.</div>
<input id="search" class="search" placeholder="Search designs, e.g. lamp, oak"><div id="cats" class="cats"></div><div id="grid"></div></main>

<section id="tab-3d" class="tab"><div id="view"></div>
<div id="controls" class="panel">
  <button id="controls-toggle" class="btn small">Stain &amp; view options &#9662;</button>
  <div id="controls-body">
  <div class="row"><label>Stain</label><select id="stain" style="flex:1"></select></div>
  <div id="swatches" class="swatches"></div>
  <div class="row"><label>Colour</label><input id="stain-color" type="color">
    <label>Strength</label><input id="stain-strength" type="range" min="0" max="100"><span id="stain-strength-val" class="muted"></span></div>
  <div class="row"><button id="stain-save" class="btn small">Save as my stain…</button><button id="stain-reset" class="btn small">Reset preset</button>
    <button id="stain-delete" class="btn small">Delete</button></div>
  <div id="stain-note" class="muted"></div>
  <div class="row" id="groups"></div>
  <div class="row"><label><input type="checkbox" id="joinery"> See-through: show tenons, dowels, screws and fasteners</label></div>
  <div class="row"><label for="explode">Explode</label><input id="explode" type="range" min="0" max="100" value="0"></div>
  <div class="muted">Drag to orbit, scroll or pinch to zoom, right-drag or two-finger drag to pan. Stain is a preview; the shopping list uses the stain chosen at build time.</div>
  </div>
</div>
<div id="motions" class="panel hidden"></div>
<div id="info" class="panel">Tap a part for details</div></section>
<section id="tab-bom" class="tab"><div class="doc" id="bom"></div></section>
<section id="tab-drawings" class="tab"><div class="doc" id="drawings"></div></section>
<section id="tab-instructions" class="tab"><div class="doc" id="instructions"></div></section>
<div id="zoom" class="hidden"><div id="zoom-stage"></div><div id="zoom-bar"><span id="zoom-title"></span>
<button class="btn" data-z="out" title="Zoom out">&minus;</button><button class="btn" data-z="fit" title="Fit" style="font-size:13px">Fit</button>
<button class="btn" data-z="in" title="Zoom in">+</button><button class="btn" data-z="close" title="Close">&#10005;</button></div></div>

<script>window.WOODPLAN_LIBRARY = {lib}; window.WOODPLAN_STAINS = {json.dumps(stains)};
window.WOODPLAN_VARIANTS = {{}};
{inline}</script>
<script>{PAGE_JS}</script>
<script>{bundle}</script>
</body></html>"""


def build_all(design: Design, outdir: Path, details: list | None = None, design_id: str | None = None,
              variants: list | None = None, variant_payloads: list | None = None, options: list | None = None):
    """Write one design's outputs. Returns (written paths, page payload for the library).

    `variants` lists the ready-made versions ({key, label}) for the page's picker; their payloads
    are inlined into project.html and written as separate files for the library. With `options`
    ([{name, label, values: [{key, label, note}]}], and a `choice` {name: key} on each variant) the page
    shows one picker per option instead.
    """
    outdir.mkdir(parents=True, exist_ok=True)
    for stale in list(outdir.glob("sheet*-*.svg")) + [outdir / "preview.html"]:
        if stale.exists():
            stale.unlink()
    p = Plan(design, details)
    payload = design_payload(design_id or outdir.name, p)
    if variants:
        payload["variants"] = variants
        payload["variant"] = "default"
    if options:
        payload["options"] = options
    files = dict(p.sheets)
    files["project.html"] = site_html([payload], design.title, variant_payloads or [])
    files["cutlist.csv"] = bom.cut_list_csv(p.items, design)
    files["plan.md"] = plan_md(p)
    written = []
    for name, content in files.items():
        (outdir / name).write_text(content)
        written.append(outdir / name)
    return written, payload


def build_library(outdir: Path, payloads: list[dict], variant_payloads: list[dict] = ()) -> Path:
    """library.html, plus variants/<design>--<variant>.js, loaded only when someone picks that version."""
    vdir = outdir / "variants"
    vdir.mkdir(parents=True, exist_ok=True)
    for stale in vdir.glob("*.js"):
        stale.unlink()
    for v in variant_payloads:
        (vdir / f"{v['id']}--{v['variant']}.js").write_text(
            "window.WOODPLAN_ADD_VARIANT(" + json.dumps(v).replace("</", "<\\/") + ");\n")
    path = outdir / "library.html"
    path.write_text(site_html(payloads))
    return path
