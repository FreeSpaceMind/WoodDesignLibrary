"""Assembly-instruction pictures: line-art 3/4 views of a design, step by step, as SVG.

Every part is drawn as a solid (a box, a prism from its profile, or a faceted cylinder),
back faces culled, parts painted far to near. Parts added in a step are drawn bold and
labelled with their cut-list letter; parts already in place are drawn pale.
"""
from __future__ import annotations

import math
from html import escape

from .model import Design, Part, Step
from .stability import hull

VIEWS = {"front": (-0.6, -1.0, 0.75), "back": (0.6, 1.0, 0.75), "back left": (-0.6, 1.0, 0.75), "under": (-0.6, -1.0, -0.8),
         "left": (-1.0, -0.3, 0.35)}         # nearly side-on, for close-ups of angled cuts
LIGHT = (-0.45, -0.7, 1.0)
FONT = "font-family='Helvetica, Arial, sans-serif'"


def _norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / n for x in v)


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def faces(p: Part) -> list[tuple[list, bool]]:
    """The part's faces in world space: [(points, soft)], soft = no edge lines (cylinder sides)."""
    out = []
    if p.shape == "cylinder":
        la = p.length_axis
        a, b = [i for i in range(3) if i != la]
        c, s = p.local_center, p.size
        n = 20
        rings = []
        for end in (-0.5, 0.5):
            ring = []
            for k in range(n):
                ang = 2 * math.pi * k / n
                q = list(c)
                q[la] += end * s[la]
                q[a] += math.cos(ang) * s[a] / 2
                q[b] += math.sin(ang) * s[b] / 2
                ring.append(p.to_world(tuple(q)))
            rings.append(ring)
        if not any(f.get("type") == "open_ends" for f in p.features):
            out += [(rings[0], False), (rings[1], False)]
        out += [([rings[0][k], rings[0][(k + 1) % n], rings[1][(k + 1) % n], rings[1][k]], True) for k in range(n)]
        return out
    la, wa, ta = p.axes
    sec = p.section()
    if sec:                                     # a bevelled board: its cross-section run along the length
        def at(u, v, w):
            q = list(p.origin)
            q[la] += u
            q[wa] += v
            q[ta] += w
            return p.to_world(tuple(q))
        ends = [[at(u, v, w) for v, w in sec] for u in (0, p.size[la])]
        m = len(sec)
        out += [(ends[0], False), (ends[1], False)]
        out += [([ends[0][i], ends[0][(i + 1) % m], ends[1][(i + 1) % m], ends[1][i]], False) for i in range(m)]
        return out
    prof = p.profile or [(0, 0), (p.size[la], 0), (p.size[la], p.size[wa]), (0, p.size[wa])]

    def pt(u, v, w):
        q = list(p.origin)
        q[la] += u
        q[wa] += v
        q[ta] += w
        return p.to_world(tuple(q))
    caps = [[pt(u, v, w) for u, v in prof] for w in (0, p.size[ta])]
    out += [(caps[0], False), (caps[1], False)]
    m = len(prof)
    out += [([caps[0][i], caps[0][(i + 1) % m], caps[1][(i + 1) % m], caps[1][i]], False) for i in range(m)]
    return out


def _circle(cu, cv, d, n=16):
    return [(cu + d / 2 * math.cos(2 * math.pi * k / n), cv + d / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)]


def voids(p: Part) -> list[tuple[list, float, float]]:
    """Material removed by the part's features: [(outline in (u, v), w from, w to)].

    u runs along the length, v across the width, w through the thickness, as on the part drawings.
    """
    if p.shape == "cylinder":
        return []
    from .model import stadium
    la, wa, ta = p.axes
    L, W, T = p.size[la], p.size[wa], p.size[ta]
    rect = lambda u0, v0, u1, v1: [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    out = []
    for f in p.features:
        t = f.get("type")
        if t == "notch":
            sh = f["depth"] * math.tan(math.radians(f.get("lean", 0)))   # angled notch: walls lean toward +u
            for u in f["at"]:
                if f.get("edge", "top") == "top":
                    pts = [(u - sh, W - f["depth"]), (u + f["w"] - sh, W - f["depth"]), (u + f["w"], W), (u, W)]
                else:
                    pts = [(u, 0), (u + f["w"], 0), (u + f["w"] + sh, f["depth"]), (u + sh, f["depth"])]
                out.append((pts, 0, T))
        elif t == "dado":
            w0, w1 = (T - f["depth"], T) if f.get("face", "far") == "far" else (0, f["depth"])
            out += [(rect(u, 0, u + f["w"], W), w0, w1) for u in f["at"]]
        elif t == "corner_notch":
            a, b = f["size"]
            out += [(rect(u0, v0, u0 + a, v0 + b), 0, T) for u0 in (0, L - a) for v0 in (0, W - b)]
        elif t == "rect_cutout":
            (u, v), (cw, ch) = f["at"], f["size"]
            out.append((rect(u, v, u + cw, v + ch), 0, T))
        elif t == "end_slot":
            out.append((rect(L - f["depth"], 0, L, W), (T - f["width"]) / 2, (T + f["width"]) / 2))
        elif t == "slot":
            out.append((stadium(f["a"], f["b"], f["d"], 8), 0, T))
        elif t in ("hole", "hole_row"):
            u, v = f["at"]
            out += [(_circle(u + i * f.get("pitch", 0), v, f["d"]), 0, T) for i in range(f.get("count", 1))]
        elif t == "holes":
            out += [(_circle(u, v, f["d"]), 0, T) for u, v in f["at"]]
        elif t == "pocket":
            out.append(([tuple(q) for q in f["pts"]], *f.get("w", (0, T))))
    return out


class Camera:
    def __init__(self, view: str = "front"):
        self.e = _norm(VIEWS[view])
        f = tuple(-x for x in self.e)
        self.r = _norm((f[1], -f[0], 0.0))
        self.u = _cross(self.r, f)

    def project(self, q):
        return _dot(q, self.r), -_dot(q, self.u)

    def depth(self, q):
        return _dot(q, self.e)


def _inside(q, clips, tol=1e-6) -> bool:
    return all(_dot(n, q) - v >= -tol for n, v, *_ in clips)


def _area(poly) -> float:
    pts = [q for q, _ in poly]
    acc = [0.0, 0.0, 0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        c = _cross(a, b)
        acc = [x + y for x, y in zip(acc, c)]
    return math.sqrt(sum(x * x for x in acc)) / 2


def _void_centres(p: Part, offset) -> list:
    """Each cut-out's middle in world space, to tell which part sits in it: [(point, round hole,
    [outward normals of its open sides], its corners if it opens on a face, else None)]."""
    la, wa, ta = p.axes
    L, W, T = p.size[la], p.size[wa], p.size[ta]
    prof = p.profile or [(0, 0), (L, 0), (L, W), (0, W)]
    ub = (min(u for u, _ in prof), max(u for u, _ in prof))
    vb = (min(v for _, v in prof), max(v for _, v in prof))
    eps = 1e-6

    def world(u, v, w):
        q = list(p.origin)
        q[la] += u
        q[wa] += v
        q[ta] += w
        return tuple(a + b for a, b in zip(p.to_world(tuple(q)), offset))
    out = []
    for outline, w0, w1 in voids(p):
        cu = sum(u for u, _ in outline) / len(outline)
        cv = sum(v for _, v in outline) / len(outline)
        cw = (w0 + w1) / 2
        c = world(cu, cv, cw)
        d = lambda du, dv, dw: _norm(_sub(world(cu + du, cv + dv, cw + dw), c))
        opens = ([d(0, 0, -1)] if w0 < eps else []) + ([d(0, 0, 1)] if w1 > T - eps else [])
        on_face = len(opens) == 1                # a lap, dado or rabbet: open on one face
        if not opens:                           # open only where it runs out of an edge (an end slot)
            us, vs = [u for u, _ in outline], [v for _, v in outline]
            opens = [n for n, edge in ((d(-1, 0, 0), min(us) < ub[0] + eps), (d(1, 0, 0), max(us) > ub[1] - eps),
                                       (d(0, -1, 0), min(vs) < vb[0] + eps), (d(0, 1, 0), max(vs) > vb[1] - eps))
                     if edge]
        corners = [world(u, v, w) for u, v in outline for w in (w0, w1)]
        out.append((c, len(outline) > 8, opens, corners if on_face else None))
    return out


def _seam(a, b, clips, pad=0.02):
    """The stretch of a cut edge a-b that lies against the part it was cut for (in that part's own
    frame, so a tilted part doesn't claim its whole bounding box), or None."""
    t0, t1 = 0.0, 1.0
    for c in clips:
        if len(c) < 4:
            return None
        q, off = c[2], c[3]

        def local(x):
            x = tuple(x[n] - off[n] for n in range(3))
            if q.rotate:
                piv = q.pivot or q.local_center
                r = q.rotation
                d = _sub(x, piv)
                x = tuple(piv[i] + sum(r[k][i] * d[k] for k in range(3)) for i in range(3))
            return x
        la, lb = local(a), local(b)
        for k in range(3):
            lo, hi = q.origin[k] - pad, q.origin[k] + q.size[k] + pad
            d = lb[k] - la[k]
            if abs(d) < 1e-12:
                if not lo <= la[k] <= hi:
                    return None
                continue
            ta, tb = (lo - la[k]) / d, (hi - la[k]) / d
            t0, t1 = max(t0, min(ta, tb)), min(t1, max(ta, tb))
    if t1 - t0 < 1e-6:
        return None
    return tuple(tuple(a[n] + t * (b[n] - a[n]) for n in range(3)) for t in (t0, t1))


def _clip(pts, clips):
    """Clip a 3D polygon to the half-spaces `clips` [(normal, value, ...): keep normal . q >= value].
    Returns [(point, cut)] where cut means the edge from this point to the next lies on a clip plane,
    or None if nothing is left."""
    poly = [(q, False) for q in pts]
    for nrm, v, *_ in clips:
        out = []
        m = len(poly)
        for i in range(m):
            a, fa = poly[i]
            b, _ = poly[(i + 1) % m]
            da, db = _dot(nrm, a) - v, _dot(nrm, b) - v
            if da >= 0:
                out.append((a, fa))
            if (da >= 0) != (db >= 0):
                t = da / (da - db)
                x = tuple(a[n] + t * (b[n] - a[n]) for n in range(3))
                out.append((x, da >= 0 or fa))
        poly = [pq for i, pq in enumerate(out) if i == 0 or _sub(pq[0], out[i - 1][0]) != (0.0, 0.0, 0.0)]
        if len(poly) < 3:
            return None
    return poly


def _part_svg(p: Part, cam: Camera, tf, offset=(0, 0, 0), style="new", others=(), marks=True, clips=()) -> list[str]:
    """SVG for one part: visible faces shaded, then a bold silhouette. With `clips`, only the piece of
    the part inside those half-spaces, with no lines where it was cut (see draw_order)."""
    centre = tuple(a + b for a, b in zip(p.center, offset))
    open_tube = p.shape == "cylinder" and any(f.get("type") == "open_ends" for f in p.features)
    drawn, rim = [], []
    for pts, soft in faces(p):
        pts = [tuple(a + b for a, b in zip(q, offset)) for q in pts]
        n = _norm(_cross(_sub(pts[1], pts[0]), _sub(pts[2], pts[0])))
        mid = tuple(sum(c) / len(pts) for c in zip(*pts))
        if _dot(n, _sub(mid, centre)) < 0:
            n = tuple(-x for x in n)
        cut = None
        if clips:
            poly = _clip(pts, clips)
            if poly is None:
                continue
            pts, cut = [q for q, _ in poly], [c for _, c in poly]
            rim += pts
            mid = tuple(sum(c) / len(pts) for c in zip(*pts))
        facing = _dot(n, cam.e)
        if facing <= 1e-6 and not open_tube:
            continue
        drawn.append((cam.depth(mid), pts, n, soft, cut))
    drawn.sort(key=lambda t: t[0])
    lum = _norm(LIGHT)
    pale = style == "old"
    out = []
    for _, pts, n, soft, cut in drawn:
        k = 0.55 + 0.45 * max(0.0, _dot(n, lum))
        if pale:
            g = round(232 + 18 * k)
            fill, stroke, sw = f"rgb({g},{g},{g})", "#b8b8b8", 0.5
        else:
            g = round(196 + 59 * k)
            fill, stroke, sw = f"rgb({g},{g},{min(255, g + 2)})", "#222", 0.7
        poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in (tf(cam.project(q)) for q in pts))
        if soft or (cut and any(cut)):
            out.append(f"<polygon points='{poly}' fill='{fill}' stroke='{fill}' stroke-width='0.6'/>")
            if not soft:                           # the part's own edges only, not where the piece was cut
                xy = [tf(cam.project(q)) for q in pts]
                d = "".join(f"M{xy[i][0]:.1f},{xy[i][1]:.1f}L{xy[(i + 1) % len(xy)][0]:.1f},{xy[(i + 1) % len(xy)][1]:.1f}"
                            for i in range(len(xy)) if not cut[i])
                for i in range(len(pts)):          # where it was cut, it meets the other part: draw that bit
                    if cut[i]:
                        seg = _seam(pts[i], pts[(i + 1) % len(pts)], clips)
                        if seg:
                            (x0, y0), (x1, y1) = (tf(cam.project(q)) for q in seg)
                            d += f"M{x0:.1f},{y0:.1f}L{x1:.1f},{y1:.1f}"
                if d:
                    out.append(f"<path d='{d}' fill='none' stroke='{stroke}' stroke-width='{sw}' stroke-linecap='round'/>")
        else:
            out.append(f"<polygon points='{poly}' fill='{fill}' stroke='{stroke}' stroke-width='{sw}' stroke-linejoin='round'/>")
    out += _voids_svg(p, cam, tf, offset, pale, others, clips)
    if marks:
        out += _joinery_svg(p, cam, tf, offset, pale, others, clips)
    colour, width = ('#b0b0b0', 0.8) if pale else ('#111', 1.6)
    if not clips:
        sil = hull([tf(cam.project(tuple(a + b for a, b in zip(q, offset)))) for q in p.points(20)])
        out.append(f"<polygon points='{' '.join(f'{x:.1f},{y:.1f}' for x, y in sil)}' fill='none' "
                   f"stroke='{colour}' stroke-width='{width}' stroke-linejoin='round'/>")
    elif rim:
        # The piece's outline, less the stretches that lie on a cut plane (the rest of the part carries on there).
        on = {}
        for q in rim:
            x, y = tf(cam.project(q))
            on.setdefault((round(x, 6), round(y, 6)), set()).update(
                i for i, (nrm, v, *_) in enumerate(clips) if abs(_dot(nrm, q) - v) < 1e-6)
        sil = hull([xy for xy in on])
        d = "".join(f"M{a[0]:.1f},{a[1]:.1f}L{b[0]:.1f},{b[1]:.1f}"
                    for a, b in zip(sil, sil[1:] + sil[:1]) if not (on.get(a, set()) & on.get(b, set())))
        if d:
            out.append(f"<path d='{d}' fill='none' stroke='{colour}' stroke-width='{width}' stroke-linecap='round'/>")
    return out


def _joinery_svg(p: Part, cam, tf, offset, pale, others=(), clips=()) -> list[str]:
    """Dowel holes, screw holes, pocket holes and recesses on the faces we can see."""
    from . import joinery
    out = []
    for kind, c, n, along, m in joinery.marks_world(p):
        if _dot(n, cam.e) >= -1e-6:               # the hole's mouth faces away from us
            continue
        if clips and not _inside(tuple(a + b for a, b in zip(c, offset)), clips):
            continue
        outside = tuple(c[i] - n[i] * 0.05 for i in range(3))
        if any(_contains(o, outside) for o in others):
            continue                               # a neighbouring part covers it
        pts = [tuple(a + b for a, b in zip(q, offset)) for q in joinery.outline(kind, c, n, along, m)]
        poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in (tf(cam.project(q)) for q in pts))
        if kind == "recess":
            fill, stroke = ("#e4e4e4", "#aaa") if pale else ("#bdbdbd", "#222")
        else:
            fill, stroke = ("#c8c8c8", "#aaa") if pale else ("#333", "#111")
        out.append(f"<polygon points='{poly}' fill='{fill}' stroke='{stroke}' stroke-width='0.6'/>")
    return out


def _contains(p: Part, q, tol=0.02) -> bool:
    """Is world point q inside part p's (unrotated) bounding box?"""
    if p.rotate:
        piv = p.pivot or p.local_center
        r = p.rotation
        d = _sub(q, piv)
        q = tuple(piv[i] + sum(r[k][i] * d[k] for k in range(3)) for i in range(3))   # R transposed
    return all(p.origin[i] - tol <= q[i] <= p.origin[i] + p.size[i] + tol for i in range(3))


def _voids_svg(p: Part, cam, tf, offset, pale, others=(), clips=()) -> list[str]:
    """Draw cut-outs as cavities: the opening first, then the inside walls and floor that face the viewer."""
    la, wa, ta = p.axes
    L, W, T = p.size[la], p.size[wa], p.size[ta]
    prof = p.profile or [(0, 0), (L, 0), (L, W), (0, W)]
    pu = [u for u, _ in prof]
    pv = [v for _, v in prof]
    ub, vb = (min(pu), max(pu)), (min(pv), max(pv))
    eps = 1e-6

    def world(u, v, w):
        q = list(p.origin)
        q[la] += u
        q[wa] += v
        q[ta] += w
        return tuple(a + b for a, b in zip(p.to_world(tuple(q)), offset))
    out = []
    lum = _norm(LIGHT)
    for outline, w0, w1 in voids(p):
        m = len(outline)
        faces_ = [([world(u, v, w0) for u, v in outline], w0 < eps),
                  ([world(u, v, w1) for u, v in outline], w1 > T - eps)]
        for i in range(m):
            (u0, v0), (u1, v1) = outline[i], outline[(i + 1) % m]
            on_edge = ((abs(u0 - u1) < eps and (abs(u0 - ub[0]) < eps or abs(u0 - ub[1]) < eps))
                       or (abs(v0 - v1) < eps and (abs(v0 - vb[0]) < eps or abs(v0 - vb[1]) < eps)))
            faces_.append(([world(u0, v0, w0), world(u1, v1, w0), world(u1, v1, w1), world(u0, v0, w1)], on_edge))
        centre = tuple(sum(c) / len(c) for c in zip(*(q for f, _ in faces_ for q in f)))
        if clips:
            faces_ = [([q for q, _ in poly], opening) for pts, opening in faces_
                      for poly in [_clip(pts, clips)] if poly and _area(poly) > 1e-6]
        drawn_open, inner = [], []
        for pts, opening in faces_:
            n = _norm(_cross(_sub(pts[1], pts[0]), _sub(pts[2], pts[0])))
            mid = tuple(sum(c) / len(pts) for c in zip(*pts))
            if _dot(n, _sub(mid, centre)) < 0:
                n = tuple(-x for x in n)
            toward = _dot(n, cam.e) > 1e-6        # outward from the void, toward the viewer
            if opening and toward:
                drawn_open.append(pts)
            elif not opening and not toward:
                inner.append((cam.depth(mid), pts, tuple(-x for x in n)))
        if not drawn_open:
            continue                               # the cut is on a face we can't see
        # The inside walls are seen only through the openings: clip them to those, or a deep cut's far
        # walls spill past its mouth and read as a peg standing out of the board.
        opens = [" ".join(f"{x:.1f},{y:.1f}" for x, y in (tf(cam.project(q)) for q in pts)) for pts in drawn_open]
        cid = f"vc{next(_clip_ids)}"
        out.append(f"<clipPath id='{cid}'>" + "".join(f"<polygon points='{o}'/>" for o in opens) + "</clipPath>")
        out += [f"<polygon points='{o}' fill='white' stroke='none'/>" for o in opens]
        out.append(f"<g clip-path='url(#{cid})'>")
        for _, pts, n in sorted(inner, key=lambda t: t[0]):
            k = 0.55 + 0.45 * max(0.0, _dot(n, lum))
            g = round((215 if pale else 150) + (35 if pale else 70) * k)
            poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in (tf(cam.project(q)) for q in pts))
            out.append(f"<polygon points='{poly}' fill='rgb({g},{g},{g})' stroke='{'#bbb' if pale else '#222'}' "
                       f"stroke-width='{0.5 if pale else 0.7}' stroke-linejoin='round'/>")
        out.append("</g>")
        out += [f"<polygon points='{o}' fill='none' stroke='{'#bbb' if pale else '#222'}' stroke-width='{0.5 if pale else 0.7}' "
                "stroke-linejoin='round'/>" for o in opens]
    return out


def draw_order(shown: list, cam: Camera) -> list:
    """Back to front, for painting: [(part, offset, style, clips)].

    Two parts whose boxes don't overlap have a plane between them, and the one on the eye's side of it
    is in front; that holds however big or long they are, where comparing centres does not (a long
    shelf's centre sits behind the side panel that hides its end). Parts that run into each other (a
    rail in a notch, a boom through a slot, a pin through both) can't be put in one order: each is in
    front in places. The one that sits more inside the other goes first, and then every piece of either
    part that pokes out past the other's box on the eye's side is painted again, clipped to that side:
    a plane separates that piece from the other part, so it is in front wherever they cross.
    """
    e = cam.e

    def box(p, o, clips=()):
        lo, hi = [], []
        for k in range(3):
            a, b = p.bounds(k)
            lo.append(a + o[k]); hi.append(b + o[k])
        if clips:                               # the piece's own extent
            pts = [q for f, _ in faces(p) for poly in [_clip([tuple(x + y for x, y in zip(q, o)) for q in f], clips)]
                   if poly for q, _ in poly]
            if not pts:
                return None
            lo = [min(q[k] for q in pts) for k in range(3)]
            hi = [max(q[k] for q in pts) for k in range(3)]
        corners = [cam.project((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        return (lo, hi, min(c[0] for c in corners), max(c[0] for c in corners),
                min(c[1] for c in corners), max(c[1] for c in corners))

    def on_page(bi, bj):
        return not (bi[3] <= bj[2] or bj[3] <= bi[2] or bi[5] <= bj[4] or bj[5] <= bi[4])

    def gap(bi, bj):
        return max((max(bj[0][k] - bi[1][k], bi[0][k] - bj[1][k]), k) for k in range(3))

    items = [(p, o, st, (), None) for p, o, st in shown]
    boxes = [box(p, o) for p, o, _ in shown]
    cuts = [_void_centres(p, o) for p, o, _ in shown]
    root = list(range(len(shown)))
    depth, vol = [], []

    def measure(bx):
        depth.append(cam.depth(tuple((a + b) / 2 for a, b in zip(bx[0], bx[1]))))
        vol.append(max(1e-9, (bx[1][0] - bx[0][0]) * (bx[1][1] - bx[0][1]) * (bx[1][2] - bx[0][2])))
    for bx in boxes:
        measure(bx)

    def sits_in(a, b, filled=None):
        """Is item a in one of item b's part's cut-outs? "hole" for a round one (a pin or dowel).
        `filled` collects whether a fills that cut-out completely (a lap): then it's certain."""
        p, o, _, clips, _ = items[a]
        for c, hole, opens, ends in cuts[root[b]]:
            if _contains(p, tuple(x - y for x, y in zip(c, o))) and _inside(c, clips, 0.02):
                if filled is not None and ends and all(_contains(p, tuple(x - y for x, y in zip(q, o))) for q in ends):
                    filled.append(True)
                if hole or not any(_dot(n, e) > 1e-6 for n in opens):
                    return "hidden"             # a pin in its hole, or a cut whose mouth faces away
                return "cut"
        return None

    hulls = {}

    def hull(k):
        """Part k's outline faces as planes, [(outward normal, offset)], and its corners (world, offset)."""
        if k not in hulls:
            q, o, _ = shown[k]
            fs = [[tuple(x + y for x, y in zip(c, o)) for c in f] for f, _ in faces(q)]
            pts = [c for f in fs for c in f]
            mid = tuple(sum(c[n] for c in pts) / len(pts) for n in range(3))
            planes = []
            for f in fs if q.shape != "cylinder" else []:
                nrm = _norm(_cross(_sub(f[1], f[0]), _sub(f[2], f[0])))
                if _dot(nrm, _sub(f[0], mid)) < 0:
                    nrm = tuple(-x for x in nrm)
                planes.append((nrm, _dot(nrm, f[0])))
            hulls[k] = (planes, pts)
        return hulls[k]

    def plane_between(i, j):
        """True if a face of i or j has the other wholly beyond it and j is on the eye's side, False the
        other way round, None if no face separates them. Sure, for convex parts that only touch (the
        two halves of a miter), where their boxes overlap."""
        for a, b, j_out in ((i, j, True), (j, i, False)):
            for nrm, v in hull(a)[0]:
                if all(_dot(nrm, c) >= v - 1e-6 for c in hull(b)[1]):
                    t = _dot(nrm, e)
                    if abs(t) < 1e-9:
                        return None
                    return (t > 0) == j_out
        return None

    def j_in_front(i, j, sure=None):
        """True / False, or None when it doesn't matter (they don't overlap on the page). `sure` collects
        whether it was certain (a plane between them) rather than a guess."""
        bi, bj = boxes[i], boxes[j]
        if not on_page(bi, bj):
            return None
        for a, b, front in ((i, j, False), (j, i, True)):
            if any(c[4] == root[b] for c in items[a][3]):
                if sure is not None:            # a piece cut off on our side of the other part's face
                    sure.append(True)
                return front
        g, k = gap(bi, bj)
        if g > -1e-6:                           # separated along k: j is past i if lj > hi
            # Every axis they're apart along gives an answer; if two disagree, each is in front of the
            # other wherever they overlap on the page, so they don't (a handle above one arm, behind it).
            says = {(bj[0][n] - bi[1][n] >= bi[0][n] - bj[1][n]) == (e[n] > 0)
                    for n in range(3) if abs(e[n]) > 1e-9 and max(bj[0][n] - bi[1][n], bi[0][n] - bj[1][n]) > -1e-6}
            if len(says) != 1:
                return None
            if sure is not None:
                sure.append(True)
            return says.pop()
        i, j = root[i], root[j]                 # pieces follow their parts, so the guesses agree
        sep = plane_between(i, j)               # two mitered pieces: the miter is the plane
        if sep is not None:
            if sure is not None:
                sure.append(True)
            return sep
        bi, bj = boxes[i], boxes[j]
        # j in a cut in i (a slot, notch, dado) that opens toward us: i first, so j shows in the cut.
        # A pin in a hole, or a part in a cut that opens away from us, is the other way round: it's
        # hidden but for what sticks out, which is drawn again as pieces.
        full = []
        si, sj = sits_in(i, j, full), sits_in(j, i, full)
        if sj or si:
            if len(full) == 2 and sure is not None:   # each fills a cut in the other: a lap joint
                sure.append(True)
            return sj == "cut" or si == "hidden"
        ov = 1.0                                # otherwise the one more inside the other goes first
        for k in range(3):
            ov *= min(bi[1][k], bj[1][k]) - max(bi[0][k], bj[0][k])
        fi, fj = ov / vol[i], ov / vol[j]
        return depth[j] > depth[i] if abs(fi - fj) < 1e-9 else fi > fj

    def corners(bx):
        return [(x, y, z) for x in (bx[0][0], bx[1][0]) for y in (bx[0][1], bx[1][1]) for z in (bx[0][2], bx[1][2])]

    def faces_toward(j):
        """The planes of part j's faces that look toward the eye: [(outward normal, offset)]. For a
        turned part these are its own faces, not its loose bounding box."""
        q, o, _ = shown[j]
        w = lambda c: tuple(x + y for x, y in zip(q.to_world(c), o))
        lo, hi = q.origin, tuple(a + b for a, b in zip(q.origin, q.size))
        out = []
        for k in range(3):
            a = list(lo); b = list(lo); b[k] = hi[k]
            nrm = _norm(_sub(w(tuple(b)), w(tuple(a))))
            for sg, pt in ((-1, w(tuple(a))), (1, w(tuple(b)))):
                nn = tuple(sg * x for x in nrm)
                if _dot(nn, e) > 1e-6:
                    out.append((nn, _dot(nn, pt)))
        return out

    # Pieces of the part drawn first that stick out past the other's faces toward the eye.
    seen = set()
    for i in range(len(shown)):
        for j in range(len(shown)):
            if i == j or not on_page(boxes[i], boxes[j]) or gap(boxes[i], boxes[j])[0] > -1e-6:
                continue
            if not j_in_front(i, j):
                continue                        # j goes first; its pieces are made when i, j swap
            for nrm, v in faces_toward(j):
                key = (i, tuple(round(x, 5) for x in nrm), round(v, 5))
                if key in seen:
                    continue
                seen.add(key)
                clips = ((nrm, v, shown[j][0], shown[j][1], j),)
                bx = box(shown[i][0], shown[i][1], clips)
                if bx is None or max(_dot(nrm, c) for c in corners(bx)) - v < 1e-3:
                    continue
                if on_page(bx, boxes[j]):
                    items.append((*shown[i], clips, i))
                    boxes.append(bx)
                    root.append(i)
                    measure(bx)
    n = len(items)
    behind = [set() for _ in range(n)]          # behind[j]: items that must be drawn before j
    guessed = set()                             # (before, after) pairs that were only guesses
    for i in range(n):
        for j in range(i + 1, n):
            if root[i] == root[j]:
                if items[j][4] is not None and items[i][4] is None:
                    behind[j].add(i)            # a piece goes over its own part
                continue
            sure = []
            jf = j_in_front(i, j, sure)
            if jf is not None:
                a, b = (i, j) if jf else (j, i)
                behind[b].add(a)
                if not sure:
                    guessed.add((a, b))
    order, done = [], set()
    while len(order) < n:
        ready = [k for k in range(n) if k not in done and behind[k] <= done]
        if not ready:                           # a loop: drop guesses before certainties, farthest first
            rest = [k for k in range(n) if k not in done]
            ready = [k for k in rest if all((a, k) in guessed for a in behind[k] - done)] or rest
            ready = [min(ready, key=lambda k: depth[k])]
        k = min(ready, key=lambda k: (depth[k], items[k][4] is not None))
        order.append(k); done.add(k)
    return [items[k][:4] for k in order]


def _anchor(p, off, cam, tf, order):
    """Where a callout touches part `p`: its centre, unless parts drawn over it hide that, then the
    nearest point of the part (pulled in from its corners) that is still in view."""
    from .stability import hull, _inside_dist
    over, after = [], False
    for q, o, _, _ in order:
        if q is p:
            after = True
        elif after:
            hl = hull([tf(cam.project(tuple(a + b for a, b in zip(r, o)))) for r in q.points(12)])
            if len(hl) >= 3:
                over.append(hl)
    hidden = lambda pt: any(all(_inside_dist(pt, hl[i - 1], hl[i]) > 1 for i in range(len(hl))) for hl in over)
    at = lambda r: tf(cam.project(tuple(a + b for a, b in zip(r, off))))
    c = at(p.center)
    if not hidden(c):
        return c
    for k in (0.25, 0.5, 0.75):
        pts = sorted((at(tuple(ci + (ri - ci) * k for ci, ri in zip(p.center, r))) for r in p.points(12)),
                     key=lambda pt: math.hypot(pt[0] - c[0], pt[1] - c[1]))
        for pt in pts:
            if not hidden(pt):
                return pt
    return c


def picture(design: Design, old: list, new: list, letters: dict, *, explode=None, view="front",
            w: int = 460, h: int = 330, labels: bool = True, window=None, zoom=None, marks: bool = True,
            detail=None, arrows=(),
            margin: float | None = None) -> str:
    """Draw `old` parts pale and `new` parts bold (pulled out by `explode`), labelling the new ones.

    `window` = (world point, radius) frames just that area (for close-ups). With `zoom`, holes too
    small to read get a round close-up inset, as in flat-pack instructions.
    """
    cam = Camera(view)
    off = tuple(explode) if explode else (0.0, 0.0, 0.0)
    shown = [(p, (0.0, 0.0, 0.0), "old") for p in old] + [(p, off, "new") for p in new]
    pts = [cam.project(tuple(a + b for a, b in zip(q, o))) for p, o, _ in shown for q in p.points(12)]
    if explode:
        pts += [cam.project(p.center) for p in new]
    if window:
        c, r = window
        pts = [cam.project(tuple(c[i] + r * (j == i) * sg for i in range(3))) for j in range(3) for sg in (-1, 1)]
    x0, x1 = min(x for x, _ in pts), max(x for x, _ in pts)
    y0, y1 = min(y for _, y in pts), max(y for _, y in pts)
    m = margin if margin is not None else 4 if window else 44
    s = min((w - 2 * m) / max(x1 - x0, 1e-6), (h - 2 * m) / max(y1 - y0, 1e-6))
    ox = (w - (x1 - x0) * s) / 2 - x0 * s
    oy = (h - (y1 - y0) * s) / 2 - y0 * s
    tf = lambda q: (ox + q[0] * s, oy + q[1] * s)

    body, order = [], draw_order(shown, cam)
    for p, o, style, clips in order:
        settled = [q for q, oo, _ in shown if q is not p and oo == (0.0, 0.0, 0.0)] if o == (0.0, 0.0, 0.0) else []
        body += _part_svg(p, cam, tf, o, style, settled, marks, clips)
    if explode:
        for p in new:
            a, b = tf(cam.project(tuple(x + y for x, y in zip(p.center, off)))), tf(cam.project(p.center))
            body.append(f"<line x1='{a[0]:.1f}' y1='{a[1]:.1f}' x2='{b[0]:.1f}' y2='{b[1]:.1f}' stroke='#111' "
                        "stroke-width='0.9' stroke-dasharray='5 4'/>")

    for a, b in arrows:   # how parts moved, for a motion's pose: [(from, to)] world points
        (ax, ay), (bx, by) = tf(cam.project(a)), tf(cam.project(b))
        L = math.hypot(bx - ax, by - ay)
        if L < 8:
            continue
        ux, uy = (bx - ax) / L, (by - ay) / L
        body.append(f"<line x1='{ax:.1f}' y1='{ay:.1f}' x2='{bx - ux * 6:.1f}' y2='{by - uy * 6:.1f}' stroke='#b4462b' "
                    "stroke-width='1.6' stroke-dasharray='6 4'/>")
        body.append(f"<polygon points='{bx:.1f},{by:.1f} {bx - ux * 10 - uy * 5:.1f},{by - uy * 10 + ux * 5:.1f} "
                    f"{bx - ux * 10 + uy * 5:.1f},{by - uy * 10 - ux * 5:.1f}' fill='#b4462b'/>")

    # One callout per letter (or name, for bought parts), pushed out from the middle of the picture.
    seen, bubbles = set(), []
    cx, cy = w / 2, h / 2
    for p in (new if labels else []):
        label = letters.get(id(p)) or p.name
        if label in seen:
            continue
        seen.add(label)
        ax, ay = _anchor(p, off, cam, tf, order)
        dx, dy = ax - cx, ay - cy
        d = math.hypot(dx, dy) or 1.0
        bx, by = ax + dx / d * 34, ay + dy / d * 34
        if d < 20:
            bx, by = ax + 34, ay - 30
        bubbles.append([label, ax, ay, min(max(bx, 16), w - 16), min(max(by, 16), h - 16)])
    bubbles.sort(key=lambda mk: mk[4])
    for i in range(1, len(bubbles)):   # keep bubbles from sitting on each other
        for j in range(i):
            if abs(bubbles[i][3] - bubbles[j][3]) < 30 and abs(bubbles[i][4] - bubbles[j][4]) < 30:
                bubbles[i][4] = min(bubbles[j][4] + 30, h - 14)
    for label, ax, ay, bx, by in bubbles:
        body.append(f"<line x1='{ax:.1f}' y1='{ay:.1f}' x2='{bx:.1f}' y2='{by:.1f}' stroke='#111' stroke-width='0.8'/>")
        body.append(f"<circle cx='{ax:.1f}' cy='{ay:.1f}' r='2' fill='#111'/>")
        if len(label) <= 2:
            body.append(f"<circle cx='{bx:.1f}' cy='{by:.1f}' r='12' fill='white' stroke='#111' stroke-width='1.4'/>")
            body.append(f"<text x='{bx:.1f}' y='{by + 5:.1f}' font-size='14' font-weight='bold' text-anchor='middle' {FONT}>"
                        f"{escape(label)}</text>")
        else:
            tw = 6.2 * len(label) + 10
            body.append(f"<rect x='{bx - tw / 2:.1f}' y='{by - 10:.1f}' width='{tw:.1f}' height='20' rx='10' fill='white' "
                        "stroke='#111' stroke-width='1.2'/>")
            body.append(f"<text x='{bx:.1f}' y='{by + 4:.1f}' font-size='11' text-anchor='middle' {FONT}>{escape(label)}</text>")
    if detail and not window:                    # a close-up the step asked for: (world point, radius)
        body += _inset(design, [p for p, _, _ in shown], detail[0], detail[1], cam, tf, letters,
                       detail[2] if len(detail) > 2 else view, w, h)
    elif zoom and marks and not window:
        body += _zoom_inset(design, shown, cam, tf, s, letters, view, w, h, zoom)
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}'>"
            + "".join(body) + "</svg>")


_inset_ids = iter(range(10 ** 9))
_clip_ids = iter(range(10 ** 9))


def _inset(design, parts, cw, radius, cam, tf, letters, view, w, h, size=150) -> list[str]:
    """A round close-up, top right, of the area within `radius` of world point `cw`, with a pointer.
    `view` may differ from the main picture's, to look at a cut more squarely."""
    body = picture(design, [], parts, letters, view=view, w=size, h=size, labels=False,
                   window=(cw, radius), zoom=False)
    inner = body[body.index(">") + 1:-len("</svg>")]
    k = next(_inset_ids)
    ix, iy = w - size - 4, 4
    px_, py_ = tf(cam.project(cw))
    r = size / 2 - 2
    cx, cy = ix + size / 2, iy + size / 2
    dx, dy = px_ - cx, py_ - cy
    dd = math.hypot(dx, dy) or 1
    return [f"<line x1='{px_:.1f}' y1='{py_:.1f}' x2='{cx + dx / dd * r:.1f}' y2='{cy + dy / dd * r:.1f}' "
            "stroke='#111' stroke-width='0.9'/>",
            f"<circle cx='{px_:.1f}' cy='{py_:.1f}' r='9' fill='none' stroke='#111' stroke-width='1.2'/>",
            f"<clipPath id='zc{k}'><circle cx='{size / 2}' cy='{size / 2}' r='{r:.1f}'/></clipPath>",
            f"<circle cx='{cx:.1f}' cy='{cy:.1f}' r='{r:.1f}' fill='white'/>",
            f"<svg x='{ix}' y='{iy}' width='{size}' height='{size}' viewBox='0 0 {size} {size}'>"
            f"<g clip-path='url(#zc{k})'>{inner}</g></svg>",
            f"<circle cx='{cx:.1f}' cy='{cy:.1f}' r='{r:.1f}' fill='none' stroke='#111' stroke-width='1.6'/>"]


def _zoom_inset(design, shown, cam, tf, scale, letters, view, w, h, kind_pref=True, size=150):
    """A round close-up of the first visible joinery on a new part, if it draws too small to read."""
    from . import joinery
    for p, o, style in shown:
        if style != "new":
            continue
        for kind, c, n, along, m in joinery.marks_world(p):
            if _dot(n, cam.e) >= -1e-6 or m["d"] * scale >= 7:
                continue
            if isinstance(kind_pref, str) and kind != kind_pref:
                continue
            cw = tuple(a + b for a, b in zip(c, o))
            return _inset(design, [p], cw, 2.2 + 2 * m["d"], cam, tf, letters, view, w, h, size)
    return []


def _bench_pose(p: Part, prefer=None) -> Part:
    """Turn a part to lie flat on the bench, with its pocket holes or recesses (else drilled holes) facing up.

    `prefer` names the mark kind to face up; False means none, so the part just lies flat."""
    import dataclasses
    from . import joinery
    best, best_score = p, None
    for k, rot in enumerate([[], [("x", 90)], [("x", -90)], [("x", 180)], [("y", 90)], [("y", -90)]]):
        q = dataclasses.replace(p, rotate=rot, pivot=p.origin) if rot else p
        lo, hi = q.bounds(2)
        flat = hi - lo < min(p.size) + 1e-3
        up = [kind for kind, _, n, _, _ in joinery.marks_world(q) if n[2] < -0.9]
        lx = q.bounds(0)
        along_x = lx[1] - lx[0] > p.size[p.length_axis] - 1e-3
        face = (prefer,) if isinstance(prefer, str) else () if prefer is False else ("pocket", "recess", "mortise")
        score = (4 * any(kd in face for kd in up) + 2 * flat + any(kd == "bore" for kd in up), along_x, -k)
        if best_score is None or score > best_score:
            best, best_score = q, score
    return best


def lie_flat(p: Part) -> Part:
    """A part lying flat on its widest face, long way across, for the inventory."""
    return _bench_pose(p, prefer=False)


def laid_out(parts: list, letters: dict, prefer=None) -> list:
    """One part per letter, laid flat side by side as if on a bench (for cutting and marking steps)."""
    import dataclasses
    seen, out, y = set(), [], 0.0
    for p in parts:
        key = letters.get(id(p)) or p.name
        if key in seen:
            continue
        seen.add(key)
        q = p if p.rotate else _bench_pose(p, prefer)
        lo = [q.bounds(i)[0] for i in range(3)]
        hi = [q.bounds(i)[1] for i in range(3)]
        q = dataclasses.replace(q, origin=(q.origin[0] - lo[0], q.origin[1] - lo[1] + y, q.origin[2] - lo[2]),
                                pivot=None if q.pivot is None else (q.pivot[0] - lo[0], q.pivot[1] - lo[1] + y, q.pivot[2] - lo[2]))
        letters[id(q)] = letters.get(id(p), "")
        out.append(q)
        y += hi[1] - lo[1] + max(2.0, 0.15 * (hi[0] - lo[0]))
    return out


def step_parts(design: Design, steps: list) -> list[tuple[list, list, list]]:
    """For each step: (parts already in place, parts added now, parts shown alone)."""
    placed, out = [], []
    for st in steps:
        if not isinstance(st, Step):
            out.append(([], [], []))
            continue
        add = [p for ref in st.add for p in design.find(ref)]
        focus = [p for ref in st.focus for p in design.find(ref)]
        out.append((list(placed), add, focus))
        placed += [p for p in add if p not in placed]
    return out


def step_picture(design: Design, st: Step, old: list, add: list, focus: list, letters: dict) -> str | None:
    if not isinstance(st, Step) or not st.picture:
        return None
    if st.pose:
        from . import motion
        moved = motion.posed(design, st.pose)
        letters = dict(letters)
        shown = design.parts + design.props
        for p in shown:
            if id(p) in moved:
                letters[id(moved[id(p)])] = letters.get(id(p), "")
        still = [p for p in shown if id(p) not in moved]
        new = [moved[id(p)] for p in shown if id(p) in moved]
        groups = {}   # one arrow per set of parts that moved together
        for p in shown:
            if id(p) in moved:
                a0, a1 = p.center, moved[id(p)].center
                groups.setdefault(tuple(round(y - x, 1) for x, y in zip(a0, a1)), []).append((a0, a1))
        arrows = [(tuple(sum(c[0][i] for c in g) / len(g) for i in range(3)),
                   tuple(sum(c[1][i] for c in g) / len(g) for i in range(3))) for g in groups.values()]
        few = len({letters.get(id(q)) or q.name for q in new}) <= 4    # more callouts than that is clutter
        return picture(design, still, new, letters, view=st.view, marks=False, detail=st.detail, arrows=arrows,
                       labels=few)
    if st.props:
        return picture(design, design.parts, design.props, letters, view=st.view, marks=False, detail=st.detail)
    if focus:
        letters = dict(letters)   # laid_out adds the copies' letters; keep them out of the caller's map
        shown = focus if st.as_built else laid_out(focus, letters, st.zoom if st.marks else False)
        zoom = True if st.zoom is None else st.zoom
        return picture(design, [], shown, letters, view=st.view, zoom=zoom, marks=st.marks, detail=st.detail)
    if add:
        return picture(design, old, add, letters, explode=st.explode, view=st.view, zoom=st.zoom, marks=st.marks,
                       detail=st.detail)
    return picture(design, [], design.parts, letters, view=st.view, labels=False, marks=st.marks)


def part_scale(parts: list, w: int = 200, h: int = 130) -> float:
    """One scale (px per inch) that fits the biggest of `parts`, so inventory pictures compare by size."""
    cam = Camera("front")
    s = float("inf")
    for p in parts:
        pts = [cam.project(q) for q in p.points(12)]
        pw = max(x for x, _ in pts) - min(x for x, _ in pts)
        ph = max(y for _, y in pts) - min(y for _, y in pts)
        s = min(s, (w - 20) / max(pw, 1e-6), (h - 20) / max(ph, 1e-6))
    return s


def part_picture(p: Part, letters: dict, w: int = 200, h: int = 130, scale: float | None = None,
                 small: float = 45) -> str:
    """One part on its own, for the inventory. No callout: the letter goes beside it in the page.
    With `scale` (from part_scale) every part is drawn to the same scale; otherwise it fills the box.
    A part that comes out under `small` px across at that scale is drawn true size on the left, with
    an enlarged inset beside it."""
    cam = Camera("front")
    pts = [cam.project(q) for q in p.points(12)]
    x0, x1 = min(x for x, _ in pts), max(x for x, _ in pts)
    y0, y1 = min(y for _, y in pts), max(y for _, y in pts)
    m = 10

    def draw(s, cx, cy):
        ox, oy = cx - (x0 + x1) / 2 * s, cy - (y0 + y1) / 2 * s
        return _part_svg(p, cam, lambda q: (ox + q[0] * s, oy + q[1] * s), marks=False)

    fit = lambda bw, bh: min((bw - 2 * m) / max(x1 - x0, 1e-6), (bh - 2 * m) / max(y1 - y0, 1e-6))
    if not scale:
        body = draw(fit(w, h), w / 2, h / 2)
    elif max(x1 - x0, y1 - y0) * scale >= small:
        body = draw(scale, w / 2, h / 2)
    else:
        bx, bw = w * 0.36, w * 0.62              # the inset box, right of the true-size part
        tx = w * 0.17
        body = draw(scale, tx, h / 2)
        body.append(f"<line x1='{tx + 8:.1f}' y1='{h / 2:.1f}' x2='{bx:.1f}' y2='{h / 2:.1f}' stroke='#999' "
                    "stroke-width='0.8' stroke-dasharray='3 3'/>")
        body.append(f"<rect x='{bx:.1f}' y='4' width='{bw:.1f}' height='{h - 8}' rx='8' fill='#fbfaf7' "
                    "stroke='#999' stroke-width='0.8' stroke-dasharray='3 3'/>")
        body += draw(fit(bw, h - 22), bx + bw / 2, h / 2 + 6)
        body.append(f"<text x='{bx + 7:.1f}' y='19' font-size='13' fill='#7a6f63' {FONT}>enlarged</text>")
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}'>{''.join(body)}</svg>"


def hardware_icon(desc: str) -> str:
    """A small glyph for a hardware line, chosen by keyword."""
    d = desc.lower()
    g = "fill='none' stroke='#111' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'"
    if "glue" in d:
        body = (f"<path d='M14 12 h12 v22 a3 3 0 0 1 -3 3 h-6 a3 3 0 0 1 -3 -3 z' {g}/>"
                f"<path d='M17 12 l3 -8 l3 8' {g}/>")
    elif "dowel" in d or "pin" in d:
        body = (f"<rect x='15' y='4' width='10' height='32' rx='4' {g}/>"
                + "".join(f"<line x1='18' y1='{y}' x2='22' y2='{y + 4}' stroke='#111' stroke-width='1'/>" for y in range(9, 30, 5)))
    elif "nut" in d:
        body = f"<polygon points='20,6 32,13 32,27 20,34 8,27 8,13' {g}/><circle cx='20' cy='20' r='5' {g}/>"
    elif "washer" in d:
        body = f"<circle cx='20' cy='20' r='13' {g}/><circle cx='20' cy='20' r='5' {g}/>"
    elif "screw" in d or "bolt" in d or "rod" in d:
        body = (f"<path d='M11 6 h18' {g}/><path d='M14 6 v4 h12 v-4' {g}/><path d='M17 10 v22 l3 5 l3 -5 v-22' {g}/>"
                + "".join(f"<line x1='16' y1='{y}' x2='24' y2='{y - 2}' stroke='#111' stroke-width='1'/>" for y in range(15, 32, 4)))
    elif "fastener" in d or "bracket" in d or "clip" in d:
        body = f"<circle cx='14' cy='20' r='7' {g}/><circle cx='27' cy='20' r='6' {g}/><path d='M20 20 h1' {g}/>"
    elif "pad" in d or "felt" in d or "cork" in d:
        body = f"<ellipse cx='20' cy='22' rx='13' ry='6' {g}/><path d='M7 22 v-4 a13 6 0 0 1 26 0 v4' {g}/>"
    elif "cord" in d or "socket" in d or "bulb" in d or "lamp" in d:
        body = (f"<path d='M20 4 a9 9 0 0 1 6 16 v5 h-12 v-5 a9 9 0 0 1 6 -16 z' {g}/>"
                f"<path d='M15 29 h10 M16 33 h8' {g}/>")
    else:
        body = f"<rect x='8' y='10' width='24' height='20' rx='3' {g}/><path d='M8 16 h24' {g}/>"
    return f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40' width='34' height='34'>{body}</svg>"


def thumbnail(design: Design, w: int = 240) -> str:
    """The finished piece from the front left, for library cards: as tall as the piece needs, within limits."""
    cam = Camera("front")
    pts = [cam.project(q) for p in design.parts + design.props for q in p.points(12)]
    pw = max(x for x, _ in pts) - min(x for x, _ in pts)
    ph = max(y for _, y in pts) - min(y for _, y in pts)
    h = int(min(max(w * ph / max(pw, 1e-6), w * 0.6), w * 1.5))
    return picture(design, [], design.parts + design.props, {}, w=w, h=h, labels=False, marks=False, margin=8)
