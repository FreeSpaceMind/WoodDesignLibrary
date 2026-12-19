"""Cutting diagrams: where each part comes out of each board and sheet, drawn to scale as SVG.

Boards are packed end to end (bom._first_fit). Sheets are packed in rip strips: the sheet is
first ripped along its length into strips as wide as the widest part in each, then each strip is
crosscut into parts. That is how a sheet is broken down with a circular or track saw, and it keeps
the face grain running along each part's length.
"""
from __future__ import annotations

from html import escape

from .model import fmt_in

KERF = 0.125
FONT = "font-family='Helvetica, Arial, sans-serif'"
HATCH = ("<pattern id='{id}' width='6' height='6' patternUnits='userSpaceOnUse' patternTransform='rotate(45)'>"
         "<rect width='6' height='6' fill='#f4f1ec'/><line x1='0' y1='0' x2='0' y2='6' stroke='#cfc6b8' stroke-width='2'/></pattern>")


def pack_sheets(panels: list[tuple[float, float, str]], sheet: tuple) -> list[list[dict]]:
    """Pack (length, width, letter) panels onto sheets in rip strips.

    Returns one list per sheet of strips: {"w": strip width, "y": offset across the sheet,
    "parts": [(x, length, width, letter, turned)]}. Parts keep their length along the sheet's
    length (the face grain) unless they only fit turned.
    """
    SL, SW = max(sheet), min(sheet)
    items = []
    for l, w, letter in panels:
        turned = False
        if l > SL + 1e-6 or w > SW + 1e-6:
            l, w, turned = w, l, True
            if l > SL + 1e-6 or w > SW + 1e-6:
                raise ValueError(f"panel {fmt_in(l)} x {fmt_in(w)} does not fit a {fmt_in(SL)} x {fmt_in(SW)} sheet")
        items.append((l, w, letter, turned))
    items.sort(key=lambda t: (-t[1], -t[0]))
    sheets: list[list[dict]] = []
    for l, w, letter, turned in items:
        placed = False
        # An existing strip of the same width (within 1/2") first, then any wider strip with room.
        for exact in (True, False):
            for strips in sheets:
                for s in strips:
                    used = sum(p[1] for p in s["parts"]) + KERF * len(s["parts"])
                    if w <= s["w"] + 1e-6 and (s["w"] - w < 0.5) == exact and used + l <= SL + 1e-6:
                        s["parts"].append((used, l, w, letter, turned))
                        placed = True
                        break
                if placed:
                    break
            if placed:
                break
        if placed:
            continue
        for strips in sheets:                      # a new strip on a sheet with room across
            y = sum(s["w"] + KERF for s in strips)
            if y + w <= SW + 1e-6:
                strips.append({"w": w, "y": y, "parts": [(0.0, l, w, letter, turned)]})
                break
        else:
            sheets.append([{"w": w, "y": 0.0, "parts": [(0.0, l, w, letter, turned)]}])
    return sheets


def _label(x, y, w, h, letter, dims, small=False):
    """Letter and size centred in a piece, shrunk or dropped to fit."""
    out = []
    cx, cy = x + w / 2, y + h / 2
    if h >= 26 and w >= 40:
        out.append(f"<text x='{cx:.1f}' y='{cy - 1:.1f}' font-size='13' font-weight='bold' text-anchor='middle' {FONT}>{escape(letter)}</text>")
        out.append(f"<text x='{cx:.1f}' y='{cy + 12:.1f}' font-size='10' text-anchor='middle' fill='#4b4339' {FONT}>{escape(dims)}</text>")
    elif w >= 60:
        out.append(f"<text x='{cx:.1f}' y='{cy + 4:.1f}' font-size='11' text-anchor='middle' {FONT}><tspan font-weight='bold'>{escape(letter)}</tspan> {escape(dims)}</text>")
    else:
        out.append(f"<text x='{cx:.1f}' y='{cy + 4:.1f}' font-size='11' font-weight='bold' text-anchor='middle' {FONT}>{escape(letter)}</text>")
    return out


def board_svg(uid: str, bl: float, stock_w: float, cuts: list, widths: dict, scale: float, label: str) -> str:
    """One board, to scale: parts left to right with kerfs, rip waste and the offcut hatched."""
    px = lambda v: v * scale
    H = max(px(stock_w), 16)
    top, left = 18, 2
    W = px(bl)
    out = [f"<defs>{HATCH.format(id=uid + 'h')}</defs>",
           f"<text x='{left}' y='12' font-size='11' fill='#7a6f63' {FONT}>{escape(label)}</text>",
           f"<rect x='{left}' y='{top}' width='{W:.1f}' height='{H:.1f}' fill='url(#{uid}h)' stroke='#7a6f63' stroke-width='1'/>"]
    x = 0.0
    for L, letter in cuts:
        w = min(widths.get(letter, stock_w), stock_w)
        h = max(px(w), 16) if w >= stock_w - 1e-6 else max(px(w), 12)
        y = top + H - h
        out.append(f"<rect x='{left + px(x):.1f}' y='{y:.1f}' width='{px(L):.1f}' height='{h:.1f}' fill='#ecd3a6' "
                   "stroke='#8a5a2b' stroke-width='1'/>")
        dims = fmt_in(L) + ("" if w >= stock_w - 1e-6 else f" x {fmt_in(w)}")
        out += _label(left + px(x), y, px(L), h, letter, dims)
        x += L + KERF
    off = bl - x + KERF
    if px(off) > 70:
        out.append(f"<text x='{left + px(x) + px(off) / 2:.1f}' y='{top + H / 2 + 4:.1f}' font-size='10' text-anchor='middle' "
                   f"fill='#7a6f63' {FONT}>offcut {fmt_in(off)}</text>")
    sw = max(W + 4, 6 * len(label))
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {sw:.0f} {top + H + 2:.0f}' "
            f"width='{sw:.0f}' height='{top + H + 2:.0f}'>" + "".join(out) + "</svg>")


def sheet_svg(uid: str, sheet: tuple, strips: list[dict], scale: float, label: str) -> str:
    """One sheet, to scale, with the rip lines dimensioned down the left side."""
    SL, SW = max(sheet), min(sheet)
    px = lambda v: v * scale
    left, top = 54, 20
    W, H = px(SL), px(SW)
    out = [f"<defs>{HATCH.format(id=uid + 'h')}</defs>",
           f"<text x='{left}' y='13' font-size='11' fill='#7a6f63' {FONT}>{escape(label)}</text>",
           f"<rect x='{left}' y='{top}' width='{W:.1f}' height='{H:.1f}' fill='url(#{uid}h)' stroke='#7a6f63' stroke-width='1'/>"]
    for s in strips:
        y = top + px(s["y"])
        out.append(f"<line x1='{left - 6}' y1='{y:.1f}' x2='{left - 6}' y2='{y + px(s['w']):.1f}' stroke='#7a6f63' stroke-width='1'/>")
        out.append(f"<text x='{left - 9}' y='{y + px(s['w']) / 2 + 4:.1f}' font-size='10' text-anchor='end' fill='#4b4339' {FONT}>"
                   f"{fmt_in(s['w'])}</text>")
        if s["y"] + s["w"] < SW - 0.2:
            yl = y + px(s["w"] + KERF / 2)
            out.append(f"<line x1='{left - 3}' y1='{yl:.1f}' x2='{left + W + 3:.1f}' y2='{yl:.1f}' stroke='#8a5a2b' "
                       "stroke-width='0.8' stroke-dasharray='6 3'/>")
        for x, l, w, letter, turned in s["parts"]:
            out.append(f"<rect x='{left + px(x):.1f}' y='{y:.1f}' width='{px(l):.1f}' height='{px(w):.1f}' fill='#ecd3a6' "
                       "stroke='#8a5a2b' stroke-width='1'/>")
            out += _label(left + px(x), y, px(l), px(w), letter, f"{fmt_in(l)} x {fmt_in(w)}" + (" (turned)" if turned else ""))
    sw = max(left + W + 6, 7 * len(label) + left)
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {sw:.0f} {top + H + 4:.0f}' "
            f"width='{sw:.0f}' height='{top + H + 4:.0f}'>" + "".join(out) + "</svg>")


def diagrams(buys: list[dict], items: list) -> list[tuple[str, str]]:
    """[(heading, svg)] for every board and sheet in the shopping list, at one scale for boards."""
    widths = {c.letter: (c.w if c.shape != "cylinder" else c.t) for c in items}
    out = []
    longest = max([bl for b in buys if b["layout"] for bl, _ in b["layout"]] + [96])
    bscale = 760 / longest     # one scale for every board: an 8' board is full width
    for bi, b in enumerate(buys):
        m = b["material"]
        if m.kind == "board" and b["layout"]:
            stock_w = m.width or m.thickness
            svgs = [board_svg(f"cb{bi}_{i}", bl, stock_w, cuts, widths, bscale,
                              f"Board {i} · {bl / 12:g}' {m.description}")
                    for i, (bl, cuts) in enumerate(b["layout"], 1)]
            out.append((m.description, "".join(svgs)))
        elif m.kind == "sheet" and b.get("sheets"):
            svgs = [sheet_svg(f"cs{bi}_{i}", m.sheet, strips, 760 / max(96, max(m.sheet)),
                              f"Sheet {i} of {len(b['sheets'])} · {fmt_in(max(m.sheet))} x {fmt_in(min(m.sheet))} {m.description}")
                    for i, strips in enumerate(b["sheets"], 1)]
            out.append((m.description, "".join(svgs)))
    return out
