"""Exploded-view offsets for the 3D view.

Parts that touch face to face are pushed apart along the contact's normal. Where a tenon, dowel
or screw joins them they are also kept lined up across it, so the fastener floats in the gap
pointing at both holes; parts that only rest on each other (a top on figure-8s, a shade) just
lift off. Parts that overlap (laps, dados, notches, a crossbar in its notches) are pulled apart
along the axis that frees them soonest, upward on a tie. Each axis is solved by weighted least
squares, so a piece whose parts can't all separate cleanly gets a reasonable compromise.

A design can override any pair with `design.explode_hint(part, off, direction)` where this
guesswork goes wrong (a post in a sleeve, a pin through a hole).

Offsets are in units of one gap; the viewer multiplies each axis by `gaps(design)` and the
slider position. Boxes are world-aligned bounds, so rotated parts are treated by their bounds.
"""
from __future__ import annotations

EPS = 1e-3
TIE = {"tenon": 3.0, "dowel": 3.0, "screw": 1.0, "glue": 3.0}   # how strongly a joint keeps its parts lined up
LOCK = 1.0       # overlapping parts stay lined up on axes where one sits inside the other (a shelf in its dados)
HINT = 3.0       # how strongly a hinted part stays lined up with what it comes off
LOOSE = 0.3      # weight of the gap between touching parts that no joint ties together
REG = 1e-3       # pulls parts with no neighbours to stay put


def _boxes(design):
    out = []
    for p in design.parts:
        b = [p.bounds(i) for i in range(3)]
        out.append(([lo for lo, _ in b], [hi for _, hi in b]))
    return out


def relations(boxes) -> list[tuple[int, int, int, int]]:
    """(i, j, axis, sign): part j comes off part i along `axis` in direction `sign`."""
    out = []
    for i, (lo1, hi1) in enumerate(boxes):
        for j in range(i + 1, len(boxes)):
            lo2, hi2 = boxes[j]
            ov = [min(hi1[k], hi2[k]) - max(lo1[k], lo2[k]) for k in range(3)]
            if any(o < -EPS for o in ov):
                continue
            touch = [k for k in range(3) if abs(ov[k]) <= EPS]
            if len(touch) == 1:                      # face to face
                k = touch[0]
                out.append((i, j, k, 1 if hi1[k] <= lo2[k] + EPS else -1))
                continue
            if touch:                                # edge or corner contact only
                continue
            # Overlapping: free along an axis where neither sits strictly inside the other.
            cands = []
            for k in range(3):
                inside = (lo1[k] > lo2[k] + EPS and hi1[k] < hi2[k] - EPS) or (lo2[k] > lo1[k] + EPS and hi2[k] < hi1[k] - EPS)
                up, down = hi1[k] - lo2[k], hi2[k] - lo1[k]   # travel for j to clear i going + or -
                cands.append((inside, round(min(up, down), 3), k != 2, k, 1 if up <= down else -1))
            _, _, _, k, sign = min(cands)
            out.append((i, j, k, sign))
    return out


def _solve(a, b):
    n = len(b)
    m = [row[:] + [b[r]] for r, row in enumerate(a)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[piv] = m[piv], m[c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            if f:
                for k in range(c, n + 1):
                    m[r][k] -= f * m[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][k] * x[k] for k in range(r + 1, n))) / m[r][r]
    return x


def offsets(design) -> list[list[float]]:
    """Per part, [dx, dy, dz] in gaps."""
    boxes = _boxes(design)
    rel = relations(boxes)
    n = len(boxes)
    # Hints replace whatever was worked out between those parts.
    hinted = {}
    for parts, off, k, s in getattr(design, "explode_hints", []):
        for a in parts:
            for b in off:
                if a != b:
                    hinted[(min(a, b), max(a, b))] = (b, a, k, s) if k is not None else None
    rel = [r for r in rel if (r[0], r[1]) not in hinted] + [h for h in hinted.values() if h]
    tie, glued = {}, {}
    for j in design.joints:
        if j["kind"] == "glue":
            glued[tuple(sorted((j["ia"], j["ib"])))] = True
        if "ia" in j:
            key = tuple(sorted((j["ia"], j["ib"])))
            tie[key] = max(tie.get(key, 0.0), TIE.get(j["kind"], 0.0))
    over = {}
    for i, j, *_ in rel:
        (lo1, hi1), (lo2, hi2) = boxes[i], boxes[j]
        if all(min(hi1[k], hi2[k]) - max(lo1[k], lo2[k]) > EPS for k in range(3)):
            over[(i, j)] = {k for k in range(3) if (lo1[k] > lo2[k] + EPS and hi1[k] < hi2[k] - EPS)
                            or (lo2[k] > lo1[k] + EPS and hi2[k] < hi1[k] - EPS)}
    cols = []
    for axis in range(3):
        a = [[REG if r == c else 0.0 for c in range(n)] for r in range(n)]
        b = [0.0] * n
        for i, j, k, sign in rel:
            key = (min(i, j), max(i, j))
            if key in hinted:
                w, t = (1.0, float(sign)) if k == axis else (HINT, 0.0)
                a[i][i] += w; a[j][j] += w; a[i][j] -= w; a[j][i] -= w
                b[j] += w * t; b[i] -= w * t
                continue
            t_w = tie.get((i, j), 0.0)
            if k == axis and glued.get((i, j)):
                w, t = t_w, 0.0                      # glued parts come apart as one piece
            elif k == axis:
                w, t = (1.0 if t_w or (i, j) in over else LOOSE), float(sign)
            else:
                w, t = max(t_w, LOCK if axis in over.get((i, j), ()) else 0.0), 0.0
            if not w:
                continue
            a[i][i] += w; a[j][j] += w; a[i][j] -= w; a[j][i] -= w
            b[j] += w * t; b[i] -= w * t
        cols.append(_solve(a, b))
    # Keep what stands on the floor on the floor.
    floor = [cols[2][i] for i, (lo, _) in enumerate(boxes) if lo[2] < EPS] or cols[2]
    base = min(floor)
    cols[2] = [z - base for z in cols[2]]
    return [[round(cols[k][i], 3) for k in range(3)] for i in range(n)]


def gaps(design) -> list[float]:
    """Inches per gap on each axis at full explode: a quarter of the piece's size, 2-1/2" to 6"."""
    lo, hi = design.extent()
    return [round(min(6.0, max(2.5, 0.25 * (hi[k] - lo[k]))), 2) for k in range(3)]
