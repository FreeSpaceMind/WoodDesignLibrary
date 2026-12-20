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
            stiffeners = []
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
                    stiffeners.append(q)                   # a rail or edge strip glued under its length
            key = (letters.get(id(p), p.name), p.name, round(hi - lo, 3), tuple(q.name for q in stiffeners), lb_ft, what)
            groups.setdefault(key, (p, hi - lo, stiffeners, []))[3].append(p.tag)
    out = []
    for (letter, name, _, _, lb_ft, what), (p, span, stiffeners, tags) in groups.items():
        tags = [t for t in tags if t]
        label = f"{letter} {name}" + (f" ({', '.join(tags)})" if tags else "")
        la, wa, ta = p.axes
        E, wood = _modulus(design.materials[p.material])
        # Section: the shelf plus anything glued under its length, acting together (transformed section).
        layers = [(E, p.size[wa], p.size[ta], p.size[ta] / 2)]
        for q in stiffeners:
            Eq, _ = _modulus(design.materials[q.material])
            layers.append((Eq, q.size[wa], q.size[ta], -q.size[ta] / 2))
        loose = {j["parts"] for j in design.joints if j["kind"] == "fig8"}
        glued = not any((q.name, p.name) in loose for q in stiffeners)
        ea = sum(e * b * h for e, b, h, _ in layers)
        ybar = sum(e * b * h * y for e, b, h, y in layers) / ea
        if glued:
            EI = sum(e * (b * h ** 3 / 12 + b * h * (y - ybar) ** 2) for e, b, h, y in layers)
        else:   # held with fasteners that let it slide: each piece bends on its own
            EI = sum(e * b * h ** 3 / 12 for e, b, h, _ in layers)
        w = lb_ft / 12
        defl = 5 * w * span ** 4 / (384 * EI) * CREEP
        per_ft = defl / (span / 12)
        level = "ok" if per_ft <= SAG_LIMIT else "warn"
        what_is = f"{fmt_in(p.size[ta])} {wood.lower()}"
        if stiffeners:
            names = []
            for q in stiffeners:
                nm = q.name.lower()
                n_same = sum(1 for r in stiffeners if r.name == q.name)
                nm = f"{n_same} {nm}s" if n_same > 1 else f"the {nm}"
                if nm not in names:
                    names.append(nm)
            what_is += (" with " + " and ".join(names) + (" glued under it" if glued else
                        " under it (fastened, not glued, so not counted as one beam)"))
        text = (f"{fmt_in(span)} span of {what_is}, under {lb_ft:g} lb per foot of {what}: "
                f"about {defl:.3f}\" of sag after months, {per_ft:.4f}\" per foot "
                f"({'under' if level == 'ok' else 'over'} the {SAG_LIMIT}\"/ft where sag starts to show).")
        if stiffeners:
            mid = p.origin[wa] + p.size[wa] / 2
            sides = {q.origin[wa] + q.size[wa] / 2 < mid for q in stiffeners}
            if len(sides) == 1:
                text += (f" That assumes the whole shelf bends with the {stiffeners[0].name.lower()}; the "
                         f"{'back' if True in sides else 'front'} edge, away from it, sags somewhat more.")
        elif level == "warn":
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


def _mortise_box(m):
    """A mortise as an axis-aligned box (lo, hi) in the part's own coordinates."""
    k = next(i for i in range(3) if abs(m["n"][i]) > 0.5)
    w = next(i for i in range(3) if abs(m["along"][i]) > 0.5)
    lo, hi = list(m["at"]), list(m["at"])
    for i in range(3):
        if i == k:
            end = m["at"][i] + m["n"][i] * m["depth"]
            lo[i], hi[i] = min(m["at"][i], end), max(m["at"][i], end)
        else:
            half = m["length"] / 2 if i == w else m["d"] / 2
            lo[i], hi[i] = m["at"][i] - half, m["at"][i] + half
    return lo, hi, k


def tenon_fit(design) -> list[dict]:
    n = sum(1 for j in design.joints if j["kind"] == "tenon")
    if not n:
        return []
    out, thin, through, clash = [], {}, {}, set()
    for p in design.parts:
        boxes = []
        for m in p.joinery:
            if m["kind"] != "mortise":
                continue
            lo, hi, k = _mortise_box(m)
            wall = min(min(lo[i], p.size[i] - hi[i]) for i in range(3) if i != k)
            if wall < EDGE_WALL - 1e-6:
                thin.setdefault(p.name, wall)
            left = p.size[k] - hi[k] if m["n"][k] > 0 else lo[k]     # wood beyond the bottom of the mortise
            if left < EDGE_WALL - 1e-6:
                through.setdefault(p.name, p.size[k])
            boxes.append((lo, hi))
        for i in range(len(boxes)):
            for j in range(i):
                (a0, a1), (b0, b1) = boxes[i], boxes[j]
                if all(min(a1[x], b1[x]) - max(a0[x], b0[x]) > -1e-6 for x in range(3)):
                    clash.add(p.name)
    for name, wall in thin.items():
        out.append(dict(level="warn", title=f"Tenons: {name}",
                        text=f"Only {fmt_in(max(wall, 0), 32)} of wood beside a mortise. Use a thinner or narrower tenon."))
    for name, size in through.items():
        out.append(dict(level="warn", title=f"Tenons: {name}",
                        text=f"A mortise leaves less than {fmt_in(EDGE_WALL)} at the bottom in this {fmt_in(size)} part. "
                             "Cut it shallower."))
    for name in sorted(clash):
        out.append(dict(level="warn", title=f"Tenons: {name}",
                        text="Two mortises run into each other inside this part. Make them shallower or move one."))
    if not out:
        out.append(dict(level="ok", title="Tenons",
                        text=f"All {n} loose tenons have at least {fmt_in(EDGE_WALL)} of wood around their mortises, "
                             "no mortise breaks through, and none run into each other."))
    return out


def hardware_counts(design) -> list[dict]:
    """The joinery placed in the model against the hardware list, so the two can't drift apart."""
    out = []
    for kind, words, label in (("dowel", ("dowel",), "dowels"), ("pocket", ("pocket",), "pocket screws"),
                               ("fig8", ("figure-8",), "figure-8 fasteners"), ("tenon", ("tenon",), "loose tenons")):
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
    return sag(design, items) + dowel_fit(design) + tenon_fit(design) + stock(design, items) + hardware_counts(design)


def report_md(found: list[dict]) -> str:
    mark = {"ok": "OK", "warn": "Check", "info": "Note"}
    return "\n".join(f"- **{mark[f['level']]}: {f['title']}.** {f['text']}" for f in found)
