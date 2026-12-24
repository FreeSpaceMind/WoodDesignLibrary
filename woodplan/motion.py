"""Motions: parts that move in use (see Design.motion). Resolves them for the 3D view, and poses
copies of the parts at a motion's end for the step pictures."""
from dataclasses import replace

from .model import Design, Part, _apply, _rot


def _resolve(design: Design, m) -> list:
    """[(parts, move, turn, pivot)] with the refs looked up."""
    return [([p for r in refs for p in design.find_shown(r)], move, turn, pivot)
            for refs, move, turn, pivot in m.stages]


def find(design: Design, label: str):
    for m in design.motions:
        if m.label == label:
            return m
    raise KeyError(f"no motion {label!r} in {design.title}")


def export(design: Design) -> list:
    """For the page: part indices into parts + props, as the 3D view numbers its meshes."""
    shown = design.parts + design.props
    index = {id(p): i for i, p in enumerate(shown)}
    out = []
    for m in design.motions:
        stages = []
        for parts, move, turn, pivot in _resolve(design, m):
            st = {"parts": [index[id(p)] for p in parts]}
            if move is not None:
                st["move"] = list(move)
            else:
                st["turn"] = {"axis": turn[0], "deg": turn[1], "pivot": list(pivot)}
            stages.append(st)
        out.append({"label": m.label, "stages": stages})
    return out


def _moved(p: Part, v) -> Part:
    piv = p.pivot if p.pivot is not None else (p.local_center if p.rotate else None)
    return replace(p, origin=tuple(a + b for a, b in zip(p.origin, v)),
                   pivot=tuple(a + b for a, b in zip(piv, v)) if piv is not None else None)


def _turned(p: Part, axis: str, deg: float, pivot) -> Part:
    if not p.rotate:
        return replace(p, rotate=[(axis, deg)], pivot=tuple(pivot))
    pp = p.pivot or p.local_center
    r = _apply(_rot(axis, deg), tuple(a - b for a, b in zip(pp, pivot)))
    t = tuple(r[i] + pivot[i] - pp[i] for i in range(3))
    q = replace(p, rotate=list(p.rotate) + [(axis, deg)], pivot=tuple(pp))
    return _moved(q, t)


def posed(design: Design, label: str) -> dict:
    """{id(original part): copy at the motion's end} for every part or prop it moves."""
    out = {}
    for parts, move, turn, pivot in _resolve(design, find(design, label)):
        for p in parts:
            q = out.get(id(p), p)
            out[id(p)] = _moved(q, move) if move is not None else _turned(q, turn[0], turn[1], pivot)
    return out
