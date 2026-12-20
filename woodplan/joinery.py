"""Joinery placed from where parts touch: dowels, pocket screws, plain screws, figure-8 fasteners.

Each call finds every pair of parts (one from `a`, one from `b`) that touch face to face, and
spaces the fasteners evenly along the contact. It records:

* marks on the parts (`part.joinery`): holes and recesses, stored relative to the part's
  origin so they move with the part when a picture lays it out flat;
* fastener objects on the design (`design.joints`): dowels and screws as segments in world
  space, for the 3D view's joinery mode.

Only parts that are not rotated can be joined this way.
"""
from __future__ import annotations

import math

EPS = 1e-3


def _box(p):
    if p.rotate:
        raise ValueError(f"joinery needs unrotated parts; {p.name} {p.tag} is rotated")
    return [p.origin[i] for i in range(3)], [p.origin[i] + p.size[i] for i in range(3)]


def contact(a, b):
    """(axis, sign, plane, rect) if a's face touches b's: sign = +1 if b is on a's + side; rect = [(lo, hi)] on the other axes."""
    alo, ahi = _box(a)
    blo, bhi = _box(b)
    for k in range(3):
        for sign, pa, pb in ((1, ahi[k], blo[k]), (-1, alo[k], bhi[k])):
            if abs(pa - pb) > EPS:
                continue
            rect = []
            for i in range(3):
                if i == k:
                    continue
                lo, hi = max(alo[i], blo[i]), min(ahi[i], bhi[i])
                if hi - lo < EPS:
                    break
                rect.append((i, lo, hi))
            else:
                return k, sign, pa, rect
    return None


def _ix(design, a, b):
    """Indices of the two joined parts in design.parts (the 3D view moves a joint with them)."""
    find = lambda q: next(i for i, p in enumerate(design.parts) if p is q)
    return {"ia": find(a), "ib": find(b)}


def _pairs(design, a_ref, b_ref):
    out = []
    for a in design.find(a_ref):
        for b in design.find(b_ref):
            if a is not b:
                c = contact(a, b)
                if c:
                    out.append((a, b, c))
    if not out:
        raise ValueError(f"no {a_ref!r} touches a {b_ref!r}")
    return out


def _unit(k, s=1):
    v = [0.0, 0.0, 0.0]
    v[k] = float(s)
    return tuple(v)


def _mark(part, kind, c, n, d, depth, **kw):
    off = tuple(c[i] - part.origin[i] for i in range(3))
    part.joinery.append(dict(kind=kind, at=off, n=n, d=d, depth=depth, **kw))


def _spots(rect, n, along=None):
    """n points spaced evenly along the longer side of the contact (or the given axis), centred on the other."""
    (i0, lo0, hi0), (i1, lo1, hi1) = rect
    if along is None:
        along = i0 if hi0 - lo0 >= hi1 - lo1 else i1
    (ia, la, ha), (ib, lb, hb) = ((i0, lo0, hi0), (i1, lo1, hi1)) if along == i0 else ((i1, lo1, hi1), (i0, lo0, hi0))
    pts = []
    for j in range(n):
        p = [0.0, 0.0, 0.0]
        p[ia] = la + (ha - la) * (j + 0.5) / n
        p[ib] = (lb + hb) / 2
        pts.append(p)
    return pts


def dowels(design, a_ref, b_ref, n=2, d=0.25, length=1.25, group=None):
    """Dowels across every joint where an `a` part's face meets a `b` part's face."""
    for a, b, (k, s, plane, rect) in _pairs(design, a_ref, b_ref):
        # Into a face, stop 1/4" short of breaking through; the rest of the dowel goes into the other part.
        db = min(length / 2, b.size[k] - 0.25)
        da = min(length - db, a.size[k] - 0.25)
        if da + db < length - 1e-6:
            db = min(length - da, b.size[k] - 0.25)
        for p in _spots(rect, n):
            p[k] = plane
            c = tuple(p)
            _mark(a, "bore", c, _unit(k, -s), d, da, dowel=length)
            _mark(b, "bore", c, _unit(k, s), d, db, dowel=length)
            design.joints.append(dict(kind="dowel", d=d, group=group or a.group, **_ix(design, a, b), length=length, fits=da + db >= length - 1e-6,
                                      a=tuple(c[i] - s * da * (i == k) for i in range(3)),
                                      b=tuple(c[i] + s * db * (i == k) for i in range(3))))


def tenons(design, a_ref, b_ref, n=1, thick=0.25, width=1.0, into_b=0.5, into_a=1.0, group=None):
    """Loose tenons: a round-ended mortise in each part, `into_a` deep in the `a` part (usually its end)
    and `into_b` deep in the `b` part (usually a face). The tenon's width runs along the longer side
    of the joint, its thickness across the shorter."""
    for a, b, (k, s, plane, rect) in _pairs(design, a_ref, b_ref):
        (i0, lo0, hi0), (i1, lo1, hi1) = rect
        if abs((hi0 - lo0) - (hi1 - lo1)) < 1e-3:
            along = 2 if 2 in (i0, i1) else i0      # square joint: stand the tenon upright
        else:
            along = i0 if hi0 - lo0 > hi1 - lo1 else i1
        for p in _spots(rect, n, along):
            p[k] = plane
            c = tuple(p)
            kw = dict(along=_unit(along), length=width)
            _mark(a, "mortise", c, _unit(k, -s), thick, into_a, **kw)
            _mark(b, "mortise", c, _unit(k, s), thick, into_b, **kw)
            design.joints.append(dict(kind="tenon", d=thick, w=width, group=group or a.group, **_ix(design, a, b), wdir=_unit(along),
                                      a=tuple(c[i] - s * into_a * (i == k) for i in range(3)),
                                      b=tuple(c[i] + s * into_b * (i == k) for i in range(3))))


def _face_axis(design, a, k, face):
    """The axis and sign of the face of `a` the pockets are drilled in."""
    named = {"down": (2, -1), "up": (2, 1), "front": (1, -1), "back": (1, 1), "left": (0, -1), "right": (0, 1)}
    if face in named:
        return named[face]
    if face in ("inside", "outside"):
        lo, hi = design.extent()
        ax = min((i for i in range(3) if i != k and i != 2), key=lambda i: a.size[i])
        mid = (lo[ax] + hi[ax]) / 2
        toward = 1 if a.origin[ax] + a.size[ax] / 2 < mid else -1
        return ax, toward if face == "inside" else -toward
    raise ValueError(f"unknown face {face!r}")


def pocket_screws(design, a_ref, b_ref, n=2, face="inside", screw=1.25, group=None):
    """Pocket holes drilled in `face` of each `a` part, screwing into the `b` part it butts against."""
    for a, b, (k, s, plane, rect) in _pairs(design, a_ref, b_ref):
        fa, fs = _face_axis(design, a, k, face)
        t = a.size[fa]
        others = [r for r in rect if r[0] != fa]
        along = others[0][0] if others else None
        for p in _spots(rect, n, along):
            p[k] = plane
            p[fa] = a.origin[fa] + (a.size[fa] if fs > 0 else 0)          # on the pocket face
            dist = 0.9 + 0.9 * t                                           # opening centre back from the joint
            c = list(p)
            c[k] -= s * dist
            _mark(a, "pocket", tuple(c), _unit(fa, -fs), 0.375, t * 0.6, along=_unit(k, s), length=1.1)
            start = list(p)
            start[k] -= s * dist * 0.55
            start[fa] -= fs * t * 0.3
            end = list(p)
            end[k] += s * (screw - dist * 0.45)
            end[fa] -= fs * t * 0.6
            design.joints.append(dict(kind="screw", via="pocket", d=0.16, group=group or a.group, **_ix(design, a, b), a=tuple(start), b=tuple(end)))


def screws(design, a_ref, b_ref, n=2, length=1.5, group=None):
    """Screws driven through each `a` part into the `b` part on its face, countersunk on a's far face."""
    for a, b, (k, s, plane, rect) in _pairs(design, a_ref, b_ref):
        t = a.size[k]
        for p in _spots(rect, n):
            p[k] = plane - s * t
            c = tuple(p)
            _mark(a, "bore", c, _unit(k, s), 0.35, 0.12)
            end = list(p)
            end[k] += s * length
            design.joints.append(dict(kind="screw", d=0.16, group=group or a.group, **_ix(design, a, b), a=c, b=tuple(end)))


def fig8(design, a_ref, b_ref, n=2, d=0.75, face="inside", group=None):
    """Figure-8 fasteners: shallow recesses in the edge of each `a` part where `b` (a top) sits on it."""
    for a, b, (k, s, plane, rect) in _pairs(design, a_ref, b_ref):
        fa, fs = _face_axis(design, a, k, face)
        along = next(r[0] for r in rect if r[0] != fa)
        for p in _spots(rect, n, along):
            p[k] = plane
            p[fa] = a.origin[fa] + (a.size[fa] if fs > 0 else 0) - fs * (d / 2 - 0.12)
            _mark(a, "recess", tuple(p), _unit(k, -s), d, 0.125)
            q = list(p)
            q[fa] += fs * d          # second lobe, past the apron face, screws up into the top
            design.joints.append(dict(kind="fig8", d=d, group=group or a.group, **_ix(design, a, b), a=tuple(p), b=tuple(q),
                                      n=_unit(k, s),
                                      parts=(a.name, b.name)))


def glue(design, a_ref, b_ref, group=None):
    """Parts glued face to face with no fastener (an edging strip, a glued-up sleeve). Nothing is
    drawn; the exploded 3D view keeps them together."""
    for a, b, _ in _pairs(design, a_ref, b_ref):
        design.joints.append(dict(kind="glue", group=group or a.group, **_ix(design, a, b)))


def marks_world(part):
    """The part's joinery marks in world space: [(kind, centre, inward normal, along, mark)]."""
    from .model import _apply
    r = part.rotation
    out = []
    for m in part.joinery:
        c = part.to_world(tuple(part.origin[i] + m["at"][i] for i in range(3)))
        n = _apply(r, m["n"])
        al = _apply(r, m["along"]) if "along" in m else None
        out.append((m["kind"], c, n, al, m))
    return out


def basis(n, along=None):
    """Two unit vectors spanning the plane normal to n (the first along `along` if given)."""
    if along is None:
        ref = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
        along = (n[1] * ref[2] - n[2] * ref[1], n[2] * ref[0] - n[0] * ref[2], n[0] * ref[1] - n[1] * ref[0])
    l = math.sqrt(sum(x * x for x in along)) or 1.0
    e1 = tuple(x / l for x in along)
    e2 = (n[1] * e1[2] - n[2] * e1[1], n[2] * e1[0] - n[0] * e1[2], n[0] * e1[1] - n[1] * e1[0])
    return e1, e2


def outline(kind, c, n, along, m, k=14):
    """World-space outline of a mark: a circle, or a stadium for a pocket hole."""
    e1, e2 = basis(n, along)
    r = m["d"] / 2
    pts = []
    if kind in ("pocket", "mortise"):
        half = m["length"] / 2 - r
        for end, a0 in ((half, -90), (-half, 90)):
            for j in range(k // 2 + 1):
                t = math.radians(a0 + 180 * j / (k // 2))
                pts.append(tuple(c[i] + (end + r * math.cos(t)) * e1[i] + r * math.sin(t) * e2[i] for i in range(3)))
        return pts
    return [tuple(c[i] + r * math.cos(2 * math.pi * j / k) * e1[i] + r * math.sin(2 * math.pi * j / k) * e2[i]
                  for i in range(3)) for j in range(k)]
