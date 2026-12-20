"""Joint layout: where every mortise, hole, pocket and recess goes, measured from named faces.

For each part letter in the cut list, the marks the joinery placed on it are grouped into rows:

    where     which face ("inside face", "each end", "top edge"), and how many of them
    what      mortise 1/4" x 1" upright, 1/4" dowel hole, pocket hole, 3/4" recess
    across    where the centre sits across that face: "centred" or "5/8" from the outside face",
              which is the fence setting on a loose-tenon joiner or doweling jig
    at        the centres along it, from a named end or edge
    depth     how deep

Faces are named relative to the whole piece: a face pointing toward its middle is "inside", away
is "outside"; horizontal faces are "top" and "bottom". Identical pieces that lay out the same share
a row set; mirror-image pieces usually do too, because every distance is from a named face.
"""
from __future__ import annotations

from .model import fmt_in

TOL = 1 / 64


def _centre(design):
    """Middle of the footprint (what stands on the floor) across, and of the whole piece up and down,
    so "inside" means toward the middle of the base even when something overhangs it."""
    lo, hi = design.extent()
    feet = [p for p in design.parts if p.bounds(2)[0] < 1e-3] or design.parts
    mid = [(min(p.bounds(i)[0] for p in feet) + max(p.bounds(i)[1] for p in feet)) / 2 for i in range(2)]
    return mid + [(lo[2] + hi[2]) / 2]


def _side(dc, part, axis, sign) -> str:
    """Name of the part's side facing `sign` along `axis`."""
    if axis == 2:
        return "top" if sign > 0 else "bottom"
    pc = part.origin[axis] + part.size[axis] / 2
    if abs(dc[axis] - pc) < 0.05:                       # on the centre line: name it by direction
        return ("left", "right")[sign > 0] if axis == 0 else ("front", "back")[sign > 0]
    return "inside" if (dc[axis] - pc) * sign > 0 else "outside"


def _noun(part, axis) -> str:
    la, wa, ta = part.axes
    if axis == la:
        return "end"
    if axis == ta or abs(part.size[wa] - part.size[ta]) < 1e-6:
        return "face"
    return "edge"


def _measure(dc, part, axis, x, nearest=False):
    """(reference, distance) for coordinate x (from the part's origin) along `axis`."""
    s = part.size[axis]
    if axis == 2:
        # Heights: from the bottom on uprights, on parts standing on the floor (their bottoms are
        # flush and sloped tops are no use), and otherwise from the top, which is flush under a top.
        if axis == part.axes[0] or part.origin[2] < 1e-3 or part.shape == "prism":
            return ("bottom " + _noun(part, 2), x)
        return ("top " + _noun(part, 2), s - x)
    if axis == part.axes[0] and not nearest:            # lengths: from the lower end
        return (f"{_side(dc, part, axis, -1)} end", x)
    near = -1 if x <= s - x else 1
    return (f"{_side(dc, part, axis, near)} {_noun(part, axis)}", x if near < 0 else s - x)


def _coord(dc, part, axis, x, end_face=False, nearest=False):
    """Like _measure, but a centred coordinate is tagged "centre...|ref" so it can read "centred"
    when it stands alone and as a distance in a list of several."""
    ref, dist = _measure(dc, part, axis, x, nearest)
    if abs(x - part.size[axis] / 2) < TOL:
        tag = (" in the thickness" if axis == part.axes[2] else " in the width") if end_face else " across the face"
        return (f"centre{tag}|{ref}", dist)
    return ref, dist


def _fmt(coords) -> str:
    """'2-1/4", 17-1/4" from the bottom end; centred' for a list of (ref, dist)."""
    coords = list(coords)
    if len({c for c in coords}) == 1 and coords[0][0].startswith("centre"):
        return "centred" + coords[0][0].split("|")[0][6:]
    by_ref: dict[str, list] = {}
    for ref, dist in coords:
        by_ref.setdefault(ref.split("|")[-1], []).append(dist)
    return "; ".join(", ".join(fmt_in(x) for x in sorted(set(ds))) + f" from the {ref}" for ref, ds in by_ref.items())


def _what(m, part) -> tuple[str, str]:
    kind = m["kind"]
    if kind == "mortise":
        al = next(i for i in range(3) if abs(m["along"][i]) > 0.5)
        way = "upright" if al == 2 else ("lengthwise" if al == part.axes[0] else "across")
        return f"mortise {fmt_in(m['d'])} x {fmt_in(m['length'])}, {way}", fmt_in(m["depth"])
    if kind == "bore":
        if "dowel" in m:
            return f"{fmt_in(m['d'])} dowel hole", fmt_in(m["depth"])
        return f"screw hole, {fmt_in(m['d'])} countersink", "through"
    if kind == "pocket":
        return "pocket hole", "jig"
    if kind == "recess":
        return f"{fmt_in(m['d'])} recess (Forstner)", fmt_in(m["depth"])
    return kind, fmt_in(m.get("depth", 0))


def _rows(design, dc, part) -> list[tuple]:
    """(where, faces, what, line, centres, depth) rows for one part."""
    la, wa, ta = part.axes
    by_face: dict[tuple, list] = {}
    for m in part.joinery:
        k = next(i for i in range(3) if abs(m["n"][i]) > 0.5)
        out = -m["n"][k]                                # the face the mark is on points this way
        what, depth = _what(m, part)
        by_face.setdefault((k, out, what, depth), []).append(m)
    rows: dict[tuple, int] = {}
    for (k, out, what, depth), ms in by_face.items():
        end = k == la
        face = f"{_side(dc, part, k, out)} end" if end else f"{_side(dc, part, k, out)} {_noun(part, k)}"
        a_ax, b_ax = (wa, ta) if end else (la, next(i for i in range(3) if i not in (k, la)))
        r32 = lambda c: (c[0], round(c[1] * 32) / 32)
        pts = [(r32(_coord(dc, part, a_ax, m["at"][a_ax], end)), r32(_coord(dc, part, b_ax, m["at"][b_ax], end)), m) for m in ms]
        # One row per centre line: hold whichever coordinate has fewer distinct values.
        hold = 1 if len({b for _, b, _ in pts}) <= len({a for a, _, _ in pts}) else 0
        h_ax = (a_ax, b_ax)[hold]
        lines: dict[tuple, list] = {}
        for p in pts:
            line = r32(_coord(dc, part, h_ax, p[2]["at"][h_ax], end, nearest=True))   # one line: from the nearer end
            lines.setdefault(line, []).append(p[1 - hold])
        for line, others in lines.items():
            key = (face, what, _fmt([line]), _fmt(others), depth)
            rows[key] = rows.get(key, 0) + 1
    out = [(face, n, what, line, cs, depth) for (face, what, line, cs, depth), n in rows.items()]
    # The same layout at both ends of a part: say "each end" once.
    merged, used = [], set()
    for i, r in enumerate(out):
        if i in used:
            continue
        twin = next((j for j, q in enumerate(out) if j > i and j not in used and q[0] != r[0]
                     and r[0].endswith(" end") and q[0].endswith(" end") and q[1:] == r[1:]), None)
        if twin is not None:
            used.add(twin)
            r = ("each end",) + r[1:]
        merged.append(r)
    return sorted(merged)


def layout(design, items) -> list[dict]:
    """[{letter, name, qty, tags, rows}] for every cut-list part that has joinery marks.
    A letter appears more than once when its pieces lay out differently (then `tags` says which)."""
    dc = _centre(design)
    out = []
    for c in items:
        groups: dict[tuple, list] = {}
        for p in c.instances:
            if p.rotate or not p.joinery:
                continue
            groups.setdefault(tuple(_rows(design, dc, p)), []).append(p)
        for rows, ps in groups.items():
            out.append({"letter": c.letter, "name": c.name, "qty": len(ps), "rows": list(rows),
                        "tags": [p.tag for p in ps] if len(groups) > 1 else [],
                        "kinds": {m["kind"] for p in ps for m in p.joinery}})
    return out


def describe(row) -> tuple[str, str, str, str, str]:
    """(where, what, centre line, centres along it, depth) as text."""
    face, n, what, line, centres, depth = row
    where = face if face == "each end" or n == 1 else f"{n} {face}s"
    return where, what, line, centres, depth


def select(groups, kinds=None, letters=None) -> list[dict]:
    """The groups (and rows) for one step: only these mark kinds and/or these part letters."""
    want = None if kinds is None else ({kinds} if isinstance(kinds, str) else set(kinds))
    out = []
    for g in groups:
        if letters is not None and g["letter"] not in letters:
            continue
        rows = [r for r in g["rows"] if want is None or _kind_of(r[2]) in want]
        if rows:
            out.append({**g, "rows": rows})
    return out


def _kind_of(what: str) -> str:
    if what.startswith("mortise"):
        return "mortise"
    if "recess" in what:
        return "recess"
    if what.startswith("pocket"):
        return "pocket"
    return "bore"


def title(g) -> str:
    return f"{g['letter']} {g['name']}" + (f" ({', '.join(g['tags'])})" if g["tags"] else "") + f" ×{g['qty']}"


MARK_TIP = ("Lay out from the named faces, not with a tape on every piece: dry-clamp the parts that meet, "
            "square a centre line across both at once, and set the joiner's fence to the distance in the "
            "\"centre line\" column once for every piece that shares it.")


def step_lines(groups) -> list[str]:
    """Compact lines for a step card: one per row, markdown."""
    out = []
    for g in groups:
        for r in g["rows"]:
            where, what, line, centres, depth = describe(r)
            deep = "" if depth in ("jig", "through") else f", {depth} deep"
            if centres.startswith("centred") and line.startswith("centred"):
                at = "Centred both ways"
            else:
                at = f"{line[0].upper()}{line[1:]}; {centres}"
            out.append(f"**{title(g)}**, {where}: {what}{deep}. {at}.")
    return out


def md(groups) -> str:
    if not groups:
        return ""
    lines = [MARK_TIP, "", "| Part | Where | What | Centre line | Centres along it | Depth |", "|---|---|---|---|---|---|"]
    for g in groups:
        for i, r in enumerate(g["rows"]):
            where, what, line, centres, depth = describe(r)
            lines.append(f"| {title(g) if i == 0 else ''} | {where} | {what} | {line} | {centres} | {depth} |")
    return "\n".join(lines)
