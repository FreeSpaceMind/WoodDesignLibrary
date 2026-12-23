"""Weight, centre of gravity and static tip-over checks.

The support footprint is the convex hull of every part that touches the floor.
For each edge of that footprint we take moments about it:
  * sideways push: the horizontal force at the top of the piece that tips it
    over the weakest edge;
  * load points: the extra downward pull at a named point (e.g. a hanging shade)
    that tips it. A point inside the footprint can't tip it by pulling down.
These are static, rigid-body estimates. They ignore the floor, wobble and
someone leaning on it, so treat small numbers as a warning, not a guarantee.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .model import Design


def hull(points):
    """Convex hull (counter-clockwise) of 2D points, monotone chain."""
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in points))
    if len(pts) <= 2:
        return pts
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _inside_dist(p, a, b):
    """Signed distance from p to edge a->b of a CCW polygon; positive = inside."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    return (ex * (p[1] - a[1]) - ey * (p[0] - a[0])) / math.hypot(ex, ey)


@dataclass
class Report:
    weight: float
    cg: tuple
    footprint: list
    cg_margin: float                  # distance from CG to the nearest footprint edge (negative = falls over)
    side_push: float                  # lb at the top of the piece to tip it over the weakest edge
    top: float
    loads: list = field(default_factory=list)   # (label, lb to tip, or None if it can't)
    missing: list = field(default_factory=list)  # materials with no density/weight
    wall: bool = False                           # wall-mounted: no tipping check

    @property
    def stable(self) -> bool:
        return self.cg_margin > 0


def analyze(design: Design) -> Report:
    total, mx, my, mz = 0.0, 0.0, 0.0, 0.0
    missing = set()
    # Props normally weigh nothing here; one given a `weight` (a router table riding on a cart) counts,
    # and the push to tip it is then measured at its top if that is higher.
    heavy = [p for p in design.props if design.materials[p.material].weight is not None]
    for p in design.parts + heavy:
        m = design.materials[p.material]
        if m.weight is not None:
            w = m.weight
        elif m.density is not None:
            w = p.volume * m.density
        else:
            missing.add(m.description)
            continue
        c = p.center
        total += w
        mx, my, mz = mx + w * c[0], my + w * c[1], mz + w * c[2]
    cg = (mx / total, my / total, mz / total)
    if design.wall_mounted:
        return Report(total, cg, [], 0.0, 0.0, 0.0, [], sorted(missing), wall=True)

    floor = [pt[:2] for p in design.parts if p.bounds(2)[0] < 0.01 for pt in p.points(12) if pt[2] < 0.01]
    fp = hull(floor)
    edges = list(zip(fp, fp[1:] + fp[:1]))
    _, hi = design.extent()
    top = max([hi[2]] + [p.bounds(2)[1] for p in heavy])

    margins = [_inside_dist(cg[:2], a, b) for a, b in edges]
    margin = min(margins)
    loads = []
    for label, pt in design.load_points:
        need = None
        for (a, b), d_cg in zip(edges, margins):
            d_p = _inside_dist(pt[:2], a, b)
            if d_p < 0 and d_cg > 0:
                f = total * d_cg / -d_p
                need = f if need is None else min(need, f)
        loads.append((label, need))
    return Report(total, cg, fp, margin, total * max(margin, 0) / top, top, loads, sorted(missing))


def report_md(r: Report) -> str:
    out = [f"- **Weight:** about {r.weight:.0f} lb"
           + (f" (not counting {', '.join(r.missing)})" if r.missing else "")]
    if r.wall:
        out.append("- **Wall-mounted:** screwed to the studs, so there's nothing to tip. What it holds is limited by "
                   "the screws and the rails, not by balance.")
        return "\n".join(out)
    out += [
           f"- **Centre of gravity:** {r.cg[2]:.0f}\" above the floor, {r.cg_margin:.1f}\" inside the nearest edge of the footprint"]
    if not r.stable:
        out.append("- **UNSTABLE: the centre of gravity is outside the footprint. It will fall over on its own.**")
    out.append(f"- **Sideways push to tip it**, applied at the top ({r.top:.0f}\"): about {r.side_push:.1f} lb")
    for label, f in r.loads:
        out.append(f"- **Extra downward pull at the {label} to tip it:** "
                   + ("it can't tip that way (the point is over the footprint)" if f is None else f"about {f:.1f} lb"))
    out.append("\nThese are static estimates. Anything under about 5 lb deserves an anti-tip strap or a heavier base.")
    return "\n".join(out)
