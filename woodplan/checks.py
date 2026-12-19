"""Buildability checks: will it sag, can the stock make the parts, do the joints fit.

Each check returns findings: {"level": "ok" | "warn" | "info", "title", "text"}.

Shelf sag uses the simply supported beam formula, deflection = 5 w L^4 / (384 E I), with
the load spread evenly, times 1.5 for creep under a load left on for months. 0.02" of sag per
foot of span is about where a shelf starts to look bowed. Loads are declared by the design with
`design.load(...)`, e.g. 20 lb per running foot for a shelf of hardcover books.
"""
from __future__ import annotations

from .finishes import PLYWOOD, SPECIES
from .model import fmt_in

CREEP = 1.5
SAG_LIMIT = 0.02   # inches per foot of span
EDGE_WALL = 0.125  # least wood left around a dowel hole


def _modulus(material) -> tuple[float, str]:
    t = material.description.lower()
    if "plywood" in t or material.kind == "sheet":
        for s in PLYWOOD.values():
            if s.name.lower().split(" plywood")[0] in t:
                return s.modulus, s.name
        return 1.0e6, "plywood"
    for key, s in SPECIES.items():
        if key in t:
            return s.modulus, s.name
    return 1.2e6, "wood (assumed)"


def _overlap(lo0, hi0, lo1, hi1):
    return min(hi0, hi1) - max(lo0, lo1)


def sag(design, items) -> list[dict]:
    groups: dict = {}
    letters = {id(i): c.letter for c in items for i in c.instances}
    for ref, lb_ft, what in design.loads:
        for p in design.find(ref):
            if p.rotate:
                continue
            la, wa, ta = p.axes
            L0, L1 = p.origin[la], p.origin[la] + p.size[la]
            lo, hi = L0, L1
            stiffener = None
            for q in design.parts:
                if q is p or q.rotate:
                    continue
                # Overlap in the other two axes: does q touch or hold p?
                if any(_overlap(p.origin[i], p.origin[i] + p.size[i], q.origin[i], q.origin[i] + q.size[i]) < -1e-3
                       for i in range(3) if i != la):
                    continue
                q0, q1 = q.origin[la], q.origin[la] + q.size[la]
                if L0 - 1e-3 <= q1 <= L0 + p.size[la] * 0.1:
                    lo = max(lo, q1)                       # support at the low end (dado engagement counts)
                elif L1 - p.size[la] * 0.1 <= q0 <= L1 + 1e-3:
                    hi = min(hi, q0)
                elif (abs(q.origin[ta] + q.size[ta] - p.origin[ta]) < 1e-3 and q.size[ta] >= 1.5 * p.size[ta]
                      and _overlap(q0, q1, L0, L1) > 0.8 * p.size[la]):
                    stiffener = q                          # a rail glued under its length
            key = (letters.get(id(p), p.name), p.name, round(hi - lo, 3), stiffener.name if stiffener else None, lb_ft, what)
            groups.setdefault(key, (p, hi - lo, stiffener, []))[3].append(p.tag)
    out = []
    for (letter, name, _, stiff, lb_ft, what), (p, span, stiffener, tags) in groups.items():
        tags = [t for t in tags if t]
        label = f"{letter} {name}" + (f" ({', '.join(tags)})" if tags else "")
        if stiffener is not None:
            out.append(dict(level="ok", title=f"Sag: {label}",
                            text=f"Carried along its length by a {stiffener.name.lower()}, so it sags far less than a free span. "
                                 "Not calculated."))
            continue
        la, wa, ta = p.axes
        E, wood = _modulus(design.materials[p.material])
        w = lb_ft / 12
        I = p.size[wa] * p.size[ta] ** 3 / 12
        defl = 5 * w * span ** 4 / (384 * E * I) * CREEP
        per_ft = defl / (span / 12)
        level = "ok" if per_ft <= SAG_LIMIT else "warn"
        text = (f"{fmt_in(span)} span of {fmt_in(p.size[ta])} {wood.lower()} under {lb_ft:g} lb per foot of {what}: "
                f"about {defl:.3f}\" of sag after months, {per_ft:.3f}\" per foot "
                f"({'under' if level == 'ok' else 'over'} the {SAG_LIMIT}\"/ft where sag starts to show).")
        if level == "warn":
            text += (" Options: glue a 3/4\" x 1-1/2\" solid-wood strip on edge under the front, "
                     "narrow the case, or load it lighter.")
        out.append(dict(level=level, title=f"Sag: {label}", text=text))
    return out


def stock(design, items) -> list[dict]:
    out = []
    for c in items:
        m = design.materials[c.material]
        if m.kind != "board":
            continue
        longest = max(m.lengths)
        need = c.l + c.cut_extra
        if m.width and c.w > m.width + 1e-6 and c.shape != "cylinder":
            out.append(dict(level="warn", title=f"Stock: {c.letter} {c.name}",
                            text=f"{fmt_in(c.w)} wide, but {m.description} is only {fmt_in(m.width)}. Glue up a panel or use wider stock."))
        if need > 0.9 * longest:
            out.append(dict(level="info", title=f"Stock: {c.letter} {c.name}",
                            text=f"{fmt_in(need)} long uses most of a {longest / 12:g}' board. Pick a board clear of defects along "
                                 "its whole length, or buy longer."))
    return out


def dowel_fit(design) -> list[dict]:
    out = []
    bad_edge, bad_len = {}, 0
    for p in design.parts:
        for m in p.joinery:
            if m["kind"] != "bore" or "dowel" not in m:
                continue
            k = next(i for i in range(3) if abs(m["n"][i]) > 0.5)
            wall = min(min(m["at"][i], p.size[i] - m["at"][i]) for i in range(3) if i != k) - m["d"] / 2
            if wall < EDGE_WALL - 1e-6:
                bad_edge.setdefault(p.name, wall)
    for j in design.joints:
        if j["kind"] == "dowel" and not j.get("fits", True):
            bad_len += 1
    n = sum(1 for j in design.joints if j["kind"] == "dowel")
    if not n:
        return []
    for name, wall in bad_edge.items():
        out.append(dict(level="warn", title=f"Dowels: {name}",
                        text=f"Only {fmt_in(max(wall, 0), 32)} of wood beside a dowel hole. It may split out; "
                             "use a smaller dowel or move the holes in."))
    if bad_len:
        out.append(dict(level="warn", title="Dowels: length",
                        text=f"{bad_len} dowels are longer than the two parts can take without a hole breaking through. "
                             "Use shorter dowels."))
    if not out:
        out.append(dict(level="ok", title="Dowels",
                        text=f"All {n} dowel holes leave at least {fmt_in(EDGE_WALL)} of wood around them, "
                             "and none breaks through a face."))
    return out


def hardware_counts(design) -> list[dict]:
    """The joinery placed in the model against the hardware list, so the two can't drift apart."""
    out = []
    for kind, words, label in (("dowel", ("dowel",), "dowels"), ("pocket", ("pocket",), "pocket screws"),
                               ("fig8", ("figure-8",), "figure-8 fasteners")):
        placed = sum(1 for j in design.joints
                     if (j["kind"] == kind) or (kind == "pocket" and j.get("via") == "pocket"))
        listed = sum(h.qty for h in design.hardware if any(w in h.description.lower() for w in words))
        if not placed:
            continue
        if listed and listed != placed:
            out.append(dict(level="warn", title=f"Hardware: {label}",
                            text=f"The model places {placed} {label} but the hardware list has {listed}."))
    return out


def run(design, items) -> list[dict]:
    return sag(design, items) + dowel_fit(design) + stock(design, items) + hardware_counts(design)


def report_md(found: list[dict]) -> str:
    mark = {"ok": "OK", "warn": "Check", "info": "Note"}
    return "\n".join(f"- **{mark[f['level']]}: {f['title']}.** {f['text']}" for f in found)
