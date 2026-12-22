"""2D shop drawings as SVG (ANSI B, 17 x 11 in, landscape).

Views use third-angle projection with painter's-algorithm hidden-surface removal:
parts are filled and drawn far-to-near, so nearer parts cover farther ones.
"""
from __future__ import annotations

import datetime
import math
from html import escape

from .bom import CutItem
from .model import Design, Part, fmt_in
from .stability import hull

DPI = 96
SHEET_W, SHEET_H = 17 * DPI, 11 * DPI
MARGIN = 0.4 * DPI
NICE_SCALES = [1, 2, 3, 4, 6, 8, 10, 12, 16, 20, 24]
INK = "#222"
DIM = "#1d4f91"
FONT = "font-family='Helvetica, Arial, sans-serif'"

# view name -> (u axis, v axis, depth axis, nearer-is-larger?)
VIEWS = {
    "front": (0, 2, 1, False),   # looking from -Y; smaller Y is nearer
    "right": (1, 2, 0, True),    # looking from +X
    "top":   (0, 1, 2, True),    # looking down from +Z
}


class Svg:
    def __init__(self, w=SHEET_W, h=SHEET_H):
        self.w, self.h = w, h
        self.items: list[str] = []
        self.defs: list[str] = []
        self._clip = 0

    def add(self, s: str):
        self.items.append(s)

    def line(self, x1, y1, x2, y2, color=INK, width=1.0, dash=None):
        d = f" stroke-dasharray='{dash}'" if dash else ""
        self.add(f"<line x1='{x1:.2f}' y1='{y1:.2f}' x2='{x2:.2f}' y2='{y2:.2f}' stroke='{color}' stroke-width='{width}'{d}/>")

    def rect(self, x, y, w, h, fill="none", stroke=INK, width=1.0, dash=None, extra=""):
        d = f" stroke-dasharray='{dash}'" if dash else ""
        self.add(f"<rect x='{x:.2f}' y='{y:.2f}' width='{w:.2f}' height='{h:.2f}' fill='{fill}' "
                 f"stroke='{stroke}' stroke-width='{width}'{d} {extra}/>")

    def text(self, x, y, s, size=11, anchor="start", color=INK, weight="normal", rotate=None):
        r = f" transform='rotate({rotate} {x:.2f} {y:.2f})'" if rotate is not None else ""
        self.add(f"<text x='{x:.2f}' y='{y:.2f}' font-size='{size}' text-anchor='{anchor}' fill='{color}' "
                 f"font-weight='{weight}' {FONT}{r}>{escape(s)}</text>")

    def clip(self, x, y, w, h) -> str:
        self._clip += 1
        cid = f"clip{self._clip}"
        self.defs.append(f"<clipPath id='{cid}'><rect x='{x:.2f}' y='{y:.2f}' width='{w:.2f}' height='{h:.2f}'/></clipPath>")
        return cid

    def render(self) -> str:
        return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{self.w / DPI}in' height='{self.h / DPI}in' "
                f"viewBox='0 0 {self.w} {self.h}'>"
                "<defs><marker id='arr' viewBox='0 0 10 10' refX='10' refY='5' markerWidth='7' markerHeight='7' "
                f"orient='auto-start-reverse'><path d='M0,1 L10,5 L0,9 z' fill='{DIM}'/></marker>{''.join(self.defs)}</defs>"
                f"<rect width='100%' height='100%' fill='white'/>{''.join(self.items)}</svg>")

    # --- dimensions -------------------------------------------------------
    def dim_h(self, x1, x2, y_ref, y_dim, value, label=None):
        """Horizontal dimension between x1 and x2; extension lines from y_ref to y_dim."""
        ext = 4 if y_dim > y_ref else -4
        self.line(x1, y_ref, x1, y_dim + ext, DIM, 0.6)
        self.line(x2, y_ref, x2, y_dim + ext, DIM, 0.6)
        self.add(f"<line x1='{x1:.2f}' y1='{y_dim:.2f}' x2='{x2:.2f}' y2='{y_dim:.2f}' stroke='{DIM}' "
                 "stroke-width='0.8' marker-start='url(#arr)' marker-end='url(#arr)'/>")
        self.text((x1 + x2) / 2, y_dim - 4, label or fmt_in(value), 11, "middle", DIM)

    def dim_v(self, y1, y2, x_ref, x_dim, value, label=None):
        ext = 4 if x_dim > x_ref else -4
        self.line(x_ref, y1, x_dim + ext, y1, DIM, 0.6)
        self.line(x_ref, y2, x_dim + ext, y2, DIM, 0.6)
        self.add(f"<line x1='{x_dim:.2f}' y1='{y1:.2f}' x2='{x_dim:.2f}' y2='{y2:.2f}' stroke='{DIM}' "
                 "stroke-width='0.8' marker-start='url(#arr)' marker-end='url(#arr)'/>")
        self.text(x_dim - 5, (y1 + y2) / 2, label or fmt_in(value), 11, "middle", DIM, rotate=-90)


def _lighten(hex_color: str, f: float = 0.35) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (int(c + (255 - c) * f) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def _draw_view(svg: Svg, design: Design, view: str, ox: float, oy: float, s: float, clip=None):
    """Draw a projected view. (ox, oy) is the screen position of model (u=0, v=0)."""
    ua, va, da, near_large = VIEWS[view]

    def depth_key(p: Part):
        lo, hi = p.bounds(da)
        return hi if near_large else -lo

    g = f"<g clip-path='url(#{clip})'>" if clip else "<g>"
    svg.add(g)
    purchased = []
    for p in sorted(design.parts, key=depth_key):
        mat = design.materials[p.material]
        # Outline = convex hull of the projected corners (box) or rims (cylinder).
        # That is exact for any rotation of a box, and for cylinders seen side-on or end-on.
        pts = hull([(ox + q[ua] * s, oy - q[va] * s) for q in p.points(32)])
        poly = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        if mat.kind == "purchased":
            purchased.append(poly)
        else:
            svg.add(f"<polygon points='{poly}' fill='{_lighten(mat.color)}' stroke='{INK}' stroke-width='0.9'/>")
            if p.axes[2] == da and not p.rotate:
                for q in _slot_outlines(p):
                    pts2 = " ".join(f"{ox + w[ua] * s:.2f},{oy - w[va] * s:.2f}" for w in q)
                    svg.add(f"<polygon points='{pts2}' fill='white' stroke='{INK}' stroke-width='0.9'/>")
    for poly in purchased:
        svg.add(f"<polygon points='{poly}' fill='none' stroke='#999' stroke-width='0.8' stroke-dasharray='6 3'/>")
    if view != "top":  # floor line
        lo, hi = design.extent()
        svg.line(ox + (lo[ua] - 2) * s, oy, ox + (hi[ua] + 2) * s, oy, INK, 1.4)
    svg.add("</g>")


def _slot_outlines(p: Part) -> list:
    """World-space outlines of a part's through slots (on its near face; it's a through cut)."""
    from .model import stadium
    la, wa, _ = p.axes
    out = []
    for f in p.features:
        if f.get("type") == "slot":
            pts = []
            for u, v in stadium(f["a"], f["b"], f["d"]):
                q = list(p.origin)
                q[la] += u
                q[wa] += v
                pts.append(tuple(q))
            out.append(pts)
    return out


def _view_size(design: Design, view: str):
    ua, va, _, _ = VIEWS[view]
    lo, hi = design.extent()
    return hi[ua] - lo[ua], hi[va] - lo[va], lo[ua], lo[va]


def _pick_scale(model_len: float, paper_len: float) -> int:
    for n in NICE_SCALES:
        if model_len / n <= paper_len / DPI:
            return n
    return NICE_SCALES[-1]


def _title_block(svg: Svg, design: Design, sheet_name: str, n: int, total: int, scale_note: str):
    w, h = 5.2 * DPI, 1.15 * DPI
    x, y = SHEET_W - MARGIN - w, SHEET_H - MARGIN - h
    svg.rect(x, y, w, h, stroke=INK, width=1.4)
    svg.line(x, y + 0.45 * DPI, x + w, y + 0.45 * DPI)
    svg.line(x + w * 0.6, y + 0.45 * DPI, x + w * 0.6, y + h)
    svg.text(x + 10, y + 30, design.title, 20, weight="bold")
    svg.text(x + 10, y + 0.45 * DPI + 22, sheet_name, 14, weight="bold")
    svg.text(x + 10, y + 0.45 * DPI + 42, scale_note, 11)
    svg.text(x + 10, y + 0.45 * DPI + 58, "Units: inches. Do not scale the drawing; use the dimensions.", 9, color="#555")
    svg.text(x + w * 0.6 + 10, y + 0.45 * DPI + 22, f"Sheet {n} of {total}", 12)
    svg.text(x + w * 0.6 + 10, y + 0.45 * DPI + 42, datetime.date.today().isoformat(), 11)
    svg.rect(MARGIN / 2, MARGIN / 2, SHEET_W - MARGIN, SHEET_H - MARGIN, stroke=INK, width=1.6)


def assembly_sheet(design: Design, total_sheets: int, details: list | None = None) -> str:
    svg = Svg()
    W, H, _, _ = _view_size(design, "front")
    D, _, _, _ = _view_size(design, "right")
    lo, hi = design.extent()

    avail_h = SHEET_H - 2 * MARGIN - 1.3 * DPI
    # Front and side views share one scale and must fit side by side, leaving the
    # right-hand ~4" for the top view and details, plus room for labels and dimensions.
    avail_w = SHEET_W - 2 * MARGIN - (1.6 + 1.3 + 0.6 + 4.2) * DPI
    n = max(_pick_scale(H, avail_h), _pick_scale(W + D, avail_w))
    s = DPI / n
    base_y = MARGIN + 0.6 * DPI + H * s  # floor line on paper

    # Front elevation, with height marks as ordinate dimensions on the left.
    fx = MARGIN + 1.6 * DPI
    _draw_view(svg, design, "front", fx - lo[0] * s, base_y + lo[2] * s, s)
    svg.text(fx + W * s / 2, base_y + 0.75 * DPI, "FRONT", 12, "middle", weight="bold")
    svg.dim_h(fx, fx + W * s, base_y + 4, base_y + 0.35 * DPI, W)
    ord_x = fx - 0.35 * DPI
    svg.line(ord_x, base_y, ord_x, base_y - H * s, DIM, 0.6)
    for z, label in [(0, "0")] + list(design.height_marks):
        y = base_y - z * s
        svg.line(ord_x - 4, y, fx - 3, y, DIM, 0.6, dash="2 2")
        svg.text(ord_x - 8, y + 4, f"{fmt_in(z)}" + (f"  {label}" if label != "0" else ""), 10, "end", DIM)

    # Right side elevation.
    rx = fx + W * s + 1.3 * DPI
    _draw_view(svg, design, "right", rx - lo[1] * s, base_y + lo[2] * s, s)
    svg.text(rx + D * s / 2, base_y + 0.75 * DPI, "RIGHT SIDE", 12, "middle", weight="bold")
    svg.dim_h(rx, rx + D * s, base_y + 4, base_y + 0.35 * DPI, D)
    svg.dim_v(base_y, base_y - H * s, rx + D * s + 3, rx + D * s + 0.45 * DPI, H)

    # Top view at a larger scale.
    tn = _pick_scale(max(W, D), 3.0 * DPI)
    ts = DPI / tn
    tx, ty = rx + D * s + 1.3 * DPI, MARGIN + 0.9 * DPI
    _draw_view(svg, design, "top", tx - lo[0] * ts, ty + D * ts + lo[1] * ts, ts)
    svg.text(tx + W * ts / 2, ty + D * ts + 0.75 * DPI, f"TOP  (1:{tn})", 12, "middle", weight="bold")
    svg.dim_h(tx, tx + W * ts, ty + D * ts + 4, ty + D * ts + 0.35 * DPI, W)
    svg.dim_v(ty + D * ts, ty, tx + W * ts + 3, tx + W * ts + 0.4 * DPI, D)
    svg.text(tx + W * ts / 2, ty - 8, "BACK", 9, "middle", color="#666")

    # Enlarged details, stacked in a column right of the top view.
    # dict(title, view, box=(u0, u1, v0, v1), scale=n, dims=[(kind, a, b, ref, pos), ...])
    # "v" dims span v=a..b with extension lines from u=ref to a dim line at u=pos; "h" likewise.
    # If they don't fit there, they flow in rows below the top view instead.
    details = details or []
    sizes = [((d["box"][1] - d["box"][0]) * DPI / d.get("scale", 2),
              (d["box"][3] - d["box"][2]) * DPI / d.get("scale", 2)) for d in details]
    column_x = tx + W * ts + 1.2 * DPI
    in_column = all(column_x + bw <= SHEET_W - MARGIN for bw, _ in sizes)
    dx, dy = (column_x, MARGIN + 0.6 * DPI) if in_column else (tx, ty + D * ts + 1.2 * DPI)
    row_h = 0.0
    for det, (bw, bh) in zip(details, sizes):
        u0, u1, v0, v1 = det["box"]
        dn = det.get("scale", 2)
        ds = DPI / dn
        if not in_column and dx + bw > SHEET_W - MARGIN:
            dx, dy, row_h = tx, dy + row_h + 0.9 * DPI, 0.0
        X = lambda u: dx + (u - u0) * ds
        Y = lambda v: dy + (v1 - v) * ds
        cid = svg.clip(dx, dy, bw, bh)
        _draw_view(svg, design, det["view"], X(0), Y(0), ds, clip=cid)
        svg.rect(dx, dy, bw, bh, stroke="#999", width=0.8, dash="4 3")
        for kind, a, b, ref, pos in det.get("dims", []):
            if kind == "v":
                svg.dim_v(Y(a), Y(b), X(ref), X(pos), b - a)
            else:
                svg.dim_h(X(a), X(b), Y(ref), Y(pos), b - a)
        svg.text(dx + bw / 2, dy + bh + 0.32 * DPI, f"{det['title']}  (1:{dn})", 11, "middle", weight="bold")
        if in_column:
            dy += bh + 0.8 * DPI
        else:
            dx += bw + 1.0 * DPI
            row_h = max(row_h, bh)

    _title_block(svg, design, "Assembly", 1, total_sheets, f"Front & side 1:{n}")
    return svg.render()


# ----------------------------------------------------------------- part sheets
COLS, ROWS = 3, 3


def parts_sheet_count(items: list[CutItem]) -> int:
    return max(1, -(-len(items) // (COLS * ROWS)))


def _part_cell(svg: Svg, design: Design, c: CutItem, x0: float, y0: float, cw: float, ch: float):
    mat = design.materials[c.material]
    svg.text(x0, y0 + 16, f"{c.letter}", 18, weight="bold")
    svg.text(x0 + 26, y0 + 16, f"{c.name}  x{c.qty}", 13, weight="bold")
    size = f"{fmt_in(c.t)} dia" if c.shape == "cylinder" else f"{fmt_in(c.t)} thick"
    svg.text(x0 + 26, y0 + 31, f"{size}, {mat.description}", 10, color="#444")
    note_y = y0 + 44
    if c.cut_extra:
        svg.text(x0 + 26, note_y, f"Cut {fmt_in(c.l + c.cut_extra)} long, trim to {fmt_in(c.l)}", 10, color="#a33")
        note_y += 13

    left, right = x0 + 0.45 * DPI, x0 + cw - 0.55 * DPI
    stacked = sum(1 for f in c.features if f["type"] in ("hole", "hole_row", "rect_cutout", "end_slot", "slot", "dado", "holes", "radius", "bevel"))
    stacked += sum(len(f["at"]) - 1 for f in c.features if f["type"] == "notch")
    top, bottom = note_y + (0.3 + 0.2 * max(stacked, 1)) * DPI, y0 + ch - 0.6 * DPI
    s = min((right - left) / c.l, (bottom - top) / c.w)
    pw, ph = c.l * s, c.w * s
    px, py = left, top

    # Outline, including corner notches if any.
    notch = next((f for f in c.features if f["type"] == "corner_notch"), None)
    fill = _lighten(mat.color)
    if c.shape == "prism":
        prof = c.instances[0].profile
        pts = " ".join(f"{px + u * s:.2f},{py + ph - v * s:.2f}" for u, v in prof)
        svg.add(f"<polygon points='{pts}' fill='{fill}' stroke='{INK}'/>")
        eps = 1e-6 if not any(f["type"] == "radius" for f in c.features) else -1  # radii: label instead
        # Dimension what the overall size doesn't: heights along the left end, and
        # where the outline leaves the top edge, measured from the right end.
        for v in sorted({v for u, v in prof if u < eps and eps < v < c.w - eps} if eps > 0 else ()):
            svg.dim_v(py + ph - v * s, py + ph, px, px - 0.25 * DPI, v)
        for v in sorted({v for u, v in prof if u > c.l - eps and eps < v < c.w - eps} if eps > 0 else ()):
            svg.dim_v(py + ph - v * s, py + ph, px + pw, px + pw + 0.6 * DPI, v)
        for u in sorted({u for u, v in prof if v > c.w - eps and eps < u < c.l - eps} if eps > 0 else ()):
            svg.dim_h(px + u * s, px + pw, py, py - 0.25 * DPI, c.l - u)
        for u in sorted({u for u, v in prof if v < eps and eps < u < c.l - eps} if eps > 0 else ()):
            svg.dim_h(px, px + u * s, py + ph, py + ph + 0.55 * DPI, u)
    elif c.shape == "cylinder":
        svg.rect(px, py, pw, ph, fill=fill, extra=f"rx='{min(ph / 2, 6):.1f}'")
        svg.line(px, py + ph / 2, px + pw, py + ph / 2, "#999", 0.6, dash="8 3 2 3")  # centre line
    elif notch:
        a, b = notch["size"]
        a, b = a * s, b * s
        pts = [(px + a, py), (px + pw - a, py), (px + pw - a, py + b), (px + pw, py + b),
               (px + pw, py + ph - b), (px + pw - a, py + ph - b), (px + pw - a, py + ph),
               (px + a, py + ph), (px + a, py + ph - b), (px, py + ph - b), (px, py + b), (px + a, py + b)]
        svg.add(f"<polygon points='{' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)}' fill='{fill}' stroke='{INK}'/>")
        svg.dim_h(px + pw - a, px + pw, py + b, py - 0.2 * DPI, notch["size"][0])
        svg.dim_v(py, py + b, px + a, px - 0.2 * DPI, notch["size"][1])
        svg.text(px + pw / 2, py + ph / 2, f"notch 4 corners", 10, "middle", "#666")
    else:
        svg.rect(px, py, pw, ph, fill=fill)

    above = 0  # stacks dimension lines above the part so they don't overlap
    notch_labels = 0
    pocket_labels = set()
    circle = lambda cx, cy, d: svg.add(f"<circle cx='{cx:.2f}' cy='{cy:.2f}' r='{max(d / 2 * s, 2):.2f}' "
                                       f"fill='white' stroke='{INK}'/>")
    for f in c.features:
        t = f["type"]
        if t in ("hole", "hole_row"):
            u, v = f["at"]
            pitch, count = f.get("pitch", 0), f.get("count", 1)
            for i in range(count):
                circle(px + (u + i * pitch) * s, py + ph - v * s, f["d"])
            cx, cy = px + u * s, py + ph - v * s
            label = f.get("label", f"{fmt_in(f['d'])} hole")
            if count > 1:
                label = f"{count}x {label}, {fmt_in(pitch)} apart"
            ly = py + ph + (0.5 + 0.15 * above) * DPI   # below the overall-length dimension
            right_side = cx > px + pw * 0.6
            lx = cx - 10 if right_side else cx + 10
            svg.line(cx, cy, lx, ly - 3, DIM, 0.6)
            svg.text(lx + (-2 if right_side else 2), ly, label, 9, "end" if right_side else "start", DIM)
            svg.dim_h(px, cx, py, py - (0.22 + 0.2 * above) * DPI, u)
            above += 1
        elif t == "end_slot":
            # Slot sawn into the far (right-hand) end, through the thickness. Shown hidden (dashed).
            # On this face the slot is behind the near cheek and runs the full width: draw it hidden.
            w, dep = f["width"], f["depth"]
            sy = py + ph - 1
            svg.rect(px + pw - dep * s, py, dep * s, ph, fill="none", stroke=INK, width=0.9, dash="4 2")
            svg.dim_h(px + pw - dep * s, px + pw, py, py - (0.22 + 0.2 * above) * DPI, dep)
            ly = py + ph + (0.5 + 0.15 * above) * DPI
            svg.line(px + pw - dep * s / 2, sy + w * s, px + pw - dep * s / 2 - 10, ly - 3, DIM, 0.6)
            svg.text(px + pw - dep * s / 2 - 12, ly, f.get("label", f"{fmt_in(w)} slot"), 9, "end", DIM)
            above += 1
        elif t == "radius":
            # Label the arc at the given corner: (u, v) of the corner the radius replaces.
            u, v = f["corner"]
            r = f["r"]
            k = 0.2929  # 1 - cos 45: where the arc crosses the corner's diagonal
            ax = px + (u + (-1 if u > 0 else 1) * r * k) * s
            ay = py + ph - (v + (-1 if v > 0 else 1) * r * k) * s
            lx, ly = ax + 16, ay + (-16 if v > 0 else 16)
            svg.line(ax, ay, lx, ly, DIM, 0.6)
            svg.text(lx + 2, ly + (0 if v > 0 else 8), f"R {fmt_in(r)}", 9, color=DIM)
            if "label" in f:
                svg.text(px + 2, py - 0.08 * DPI - 13 * above, f["label"], 9, color=DIM)
                above += 1
        elif t == "slot":
            # Round-ended through slot: drill the two ends, saw between, sand.
            from .model import stadium
            a, b, d = f["a"], f["b"], f["d"]
            pts = " ".join(f"{px + u * s:.2f},{py + ph - v * s:.2f}" for u, v in stadium(a, b, d))
            svg.add(f"<polygon points='{pts}' fill='white' stroke='{INK}'/>")
            span = abs(b[1] - a[1]) + abs(b[0] - a[0])
            svg.text(px + 2, py - 0.08 * DPI - 13 * above, f.get("label", f"{fmt_in(d)} x {fmt_in(span + d)} slot, "
                     f"centre {fmt_in(a[0])} from the left end"), 9, color=DIM)
            above += 1
        elif t == "dado":
            # Dado across the width on one face. Positions are to its lower edge, from u = 0.
            for u in f["at"]:
                svg.rect(px + u * s, py, f["w"] * s, ph, fill="#c9b79a", stroke=INK, width=0.6)
                svg.text(px + u * s - 2, py + ph - 3, fmt_in(u), 8, color=DIM, rotate=-90)
            svg.text(px + 2, py - 0.08 * DPI - 13 * above, f.get("label", f"{len(f['at'])} dados {fmt_in(f['w'])} wide x "
                     f"{fmt_in(f['depth'])} deep; positions to the lower edge"), 9, color=DIM)
            above += 1
        elif t == "notch":
            # Notches cut into one long edge ("top" = v at the width, "bottom" = v 0), e.g. cross-laps.
            w, dep, top_edge = f["w"], f["depth"], f.get("edge", "top") == "top"
            sh = dep * math.tan(math.radians(f.get("lean", 0)))   # angled walls lean toward +u
            for u in f["at"]:
                if top_edge:
                    q = [(u - sh, c.w - dep), (u + w - sh, c.w - dep), (u + w, c.w), (u, c.w)]
                else:
                    q = [(u, 0), (u + w, 0), (u + w + sh, dep), (u + sh, dep)]
                pts = " ".join(f"{px + a * s:.2f},{py + ph - b * s:.2f}" for a, b in q)
                svg.add(f"<polygon points='{pts}' fill='white' stroke='{INK}' stroke-width='0.9'/>")
            for k, u in enumerate(f["at"]):
                svg.dim_h(px, px + u * s, py, py - (0.22 + 0.2 * (above + k)) * DPI, u)
            u0 = f["at"][-1]
            svg.dim_h(px + u0 * s, px + (u0 + w) * s, py, py - (0.22 + 0.2 * above) * DPI, w)
            ya, yb = (py, py + dep * s) if top_edge else (py + ph - dep * s, py + ph)
            svg.dim_v(ya, yb, px, px - 0.25 * DPI, dep)
            ly = py + ph + 0.42 * DPI + 12 * notch_labels   # under the length dimension, one line each
            notch_labels += 1
            svg.text(px + pw / 2, ly, f.get("label", f"{len(f['at'])} notches {fmt_in(w)} x {fmt_in(dep)} deep, "
                     f"from the {'top' if top_edge else 'bottom'}"), 9, "middle", DIM)
            above += len(f["at"])
        elif t == "bevel":
            # A long edge planed at an angle: dashed where the bevel meets the far face, with its label.
            cv, cw_ = f["corner"]
            v = f["dv"] if cv == 0 else c.w - f["dv"]
            svg.line(px, py + ph - v * s, px + pw, py + ph - v * s, INK, 0.8, dash="5 3")
            svg.text(px + 2, py - 0.08 * DPI - 13 * above, f.get("label", f"bevel {fmt_in(f['dv'])}"), 9, color=DIM)
            above += 1
        elif t == "holes":
            # Several holes; each position is written beside it, unless "each": False (a regular grid,
            # whose label gives the spacing).
            for u, v in f["at"]:
                circle(px + u * s, py + ph - v * s, f["d"])
                if f.get("each", True):
                    svg.text(px + u * s + max(f["d"] / 2 * s, 2) + 3, py + ph - v * s + 3, fmt_in(u), 8, color=DIM)
            svg.text(px + 2, py - 0.08 * DPI - 13 * above, f.get("label", f"{len(f['at'])}x {fmt_in(f['d'])} holes"), 9, color=DIM)
            above += 1
        elif t == "pocket":
            # Any outline cut to a depth from one face (a rabbet, a spline kerf), or through.
            w0, w1 = f.get("w", (0, c.t))
            through = w0 < 1e-6 and w1 > c.t - 1e-6
            pts = " ".join(f"{px + u * s:.2f},{py + ph - v * s:.2f}" for u, v in f["pts"])
            hidden = "" if w0 < 1e-6 or w1 > c.t - 1e-6 else " stroke-dasharray='3 2'"   # inside: hidden
            svg.add(f"<polygon points='{pts}' fill='{'white' if through else 'none' if hidden else '#c9b79a'}' "
                    f"stroke='{INK}' stroke-width='0.7'{hidden}/>")
            label = f.get("label", "pocket")
            if label not in pocket_labels:        # one line for the same cut at both ends
                pocket_labels.add(label)
                ly = py + ph + 0.42 * DPI + 12 * notch_labels   # under the length dimension
                notch_labels += 1
                svg.text(px + pw / 2, ly, label, 9, "middle", DIM)
        elif t == "rect_cutout":
            u, v, w, h = f["at"] + f["size"]
            svg.rect(px + u * s, py + ph - (v + h) * s, w * s, h * s, fill="white")
            svg.text(px + (u + w / 2) * s, py + ph - (v + h / 2) * s + 4, f.get("label", "cut out"), 9, "middle", "#666")
            svg.dim_h(px + u * s, px + (u + w) * s, py + ph - (v + h) * s, py - (0.22 + 0.2 * above) * DPI, w)
            svg.dim_h(px, px + u * s, py + ph - (v + h) * s, py - (0.22 + 0.2 * above) * DPI, u)
            svg.dim_v(py + ph - (v + h) * s, py + ph - v * s, px + (u + w) * s, px + pw + 0.6 * DPI, h)
            svg.dim_v(py + ph - v * s, py + ph, px + (u + w) * s, px + pw + 0.6 * DPI, v)
            above += 1

    svg.dim_h(px, px + pw, py + ph, py + ph + 0.3 * DPI, c.l)
    svg.dim_v(py, py + ph, px + pw, px + pw + 0.3 * DPI, c.w)
    if c.notes:
        svg.text(x0, y0 + ch - 6, c.notes[:110], 9, color="#555")


def parts_sheets(design: Design, items: list[CutItem], first_sheet_no: int, total: int) -> list[str]:
    per = COLS * ROWS
    out = []
    for k in range(parts_sheet_count(items)):
        svg = Svg()
        cw = (SHEET_W - 2 * MARGIN) / COLS
        ch = (SHEET_H - 2 * MARGIN - 1.3 * DPI) / ROWS
        for i, c in enumerate(items[k * per:(k + 1) * per]):
            col, row = i % COLS, i // COLS
            x0, y0 = MARGIN + col * cw, MARGIN + row * ch
            svg.rect(x0 - 6, y0 - 4, cw - 8, ch - 8, stroke="#ddd", width=0.6)
            _part_cell(svg, design, c, x0 + 4, y0 + 4, cw - 20, ch - 16)
        _title_block(svg, design, "Parts", first_sheet_no + k, total, "Parts not to a common scale")
        out.append(svg.render())
    return out


def thumbnail(design: Design, w: int = 240, h: int = 260) -> str:
    """Small front elevation for library cards."""
    W, H, u0, v0 = _view_size(design, "front")
    s = min((w - 20) / W, (h - 20) / H)
    svg = Svg(w, h)
    ox = (w - W * s) / 2 - u0 * s
    oy = h - 10 + v0 * s
    _draw_view(svg, design, "front", ox, oy, s)
    out = svg.render()
    return out.replace(f"width='{w / DPI}in' height='{h / DPI}in'", f"width='{w}' height='{h}'")
