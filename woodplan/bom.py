"""Cut list, lumber buy list and hardware list."""
from __future__ import annotations

import csv
import io
import string
from dataclasses import dataclass, field

from .model import Design, Part, fmt_in, fmt_ft_in

KERF = 0.125  # saw kerf allowance between pieces cut from one board


@dataclass
class CutItem:
    letter: str
    name: str
    material: str
    t: float
    w: float
    l: float
    cut_extra: float
    features: list
    notes: str
    shape: str = "box"
    instances: list = field(default_factory=list)

    @property
    def qty(self) -> int:
        return len(self.instances)


def _key(p: Part) -> tuple:
    t, w, l = p.dims
    r = lambda v: round(v * 64)
    return (p.name, p.material, p.shape, r(t), r(w), r(l), repr(p.features), repr(p.profile))


def cut_list(design: Design) -> list[CutItem]:
    """Group identical parts. Purchased items (e.g. a lamp shade) are left out."""
    items: dict[tuple, CutItem] = {}
    for p in design.parts:
        if design.materials[p.material].kind == "purchased":
            continue
        k = _key(p)
        if k not in items:
            t, w, l = p.dims
            items[k] = CutItem("", p.name, p.material, t, w, l, p.cut_extra, p.features, p.notes, p.shape)
        items[k].instances.append(p)
    ordered = sorted(items.values(), key=lambda c: (c.material, -c.l * c.w))
    letters = list(string.ascii_uppercase) + [a + b for a in string.ascii_uppercase for b in string.ascii_uppercase]
    for c, letter in zip(ordered, letters):
        c.letter = letter
    return ordered


def _first_fit(pieces: list[tuple[float, str]], stock_lengths: tuple) -> list[tuple[float, list[tuple[float, str]]]]:
    """First-fit-decreasing 1D packing of (length, letter) pieces. Returns [(board_length, [pieces])]."""
    boards: list[tuple[float, list]] = []
    longest = max(stock_lengths)
    for piece in sorted(pieces, reverse=True):
        L = piece[0]
        if L > longest:
            raise ValueError(f"piece {fmt_in(L)} is longer than the longest stock board {fmt_in(longest)}")
        for i, (bl, cuts) in enumerate(boards):
            used = sum(c[0] for c in cuts) + KERF * len(cuts)
            if used + L <= bl:
                cuts.append(piece)
                break
        else:
            boards.append((longest, [piece]))
    # Shrink each board to the shortest stock length that still holds its cuts.
    out = []
    for bl, cuts in boards:
        need = sum(c[0] for c in cuts) + KERF * (len(cuts) - 1)
        fit = min((s for s in stock_lengths if s >= need), default=bl)
        out.append((fit, cuts))
    return out


def _shelf_pack(pieces: list[tuple[float, float]], sheet: tuple) -> int:
    """Very simple row packing to estimate how many sheets are needed."""
    SW, SH = max(sheet), min(sheet)
    sheets, x, y, row_h = 1, 0.0, 0.0, 0.0
    for w, h in sorted(((max(p), min(p)) for p in pieces), key=lambda p: -p[1]):
        if w > SW or h > SH:
            raise ValueError(f"panel {fmt_in(w)} x {fmt_in(h)} does not fit a {fmt_in(SW)} x {fmt_in(SH)} sheet")
        if x + w > SW:
            x, y, row_h = 0.0, y + row_h + KERF, 0.0
        if y + h > SH:
            sheets, x, y, row_h = sheets + 1, 0.0, 0.0, 0.0
        x += w + KERF
        row_h = max(row_h, h)
    return sheets


def buy_list(design: Design, items: list[CutItem]) -> list[dict]:
    out = []
    for key, mat in design.materials.items():
        mine = [c for c in items if c.material == key]
        if not mine:
            continue
        if mat.kind == "board":
            pieces = [(c.l + c.cut_extra, c.letter) for c in mine for _ in range(c.qty)]
            boards = _first_fit(pieces, mat.lengths)
            rips = [c.letter for c in mine if mat.width and c.w < mat.width - 1e-6]
            counts: dict[float, int] = {}
            for bl, _ in boards:
                counts[bl] = counts.get(bl, 0) + 1
            out.append({
                "material": mat,
                "summary": ", ".join(f"{n} x {fmt_ft_in(bl)}" for bl, n in sorted(counts.items())),
                "layout": boards,
                "note": (f"Rip parts {', '.join(rips)} to width." if rips else ""),
            })
        elif mat.kind == "sheet":
            panels = [(c.l, c.w) for c in mine for _ in range(c.qty)]
            n = _shelf_pack(panels, mat.sheet)
            out.append({
                "material": mat,
                "summary": f"{n} sheet{'s' if n > 1 else ''} {fmt_in(mat.sheet[0])} x {fmt_in(mat.sheet[1])}",
                "layout": None,
                "note": "",
            })
    for key, mat in design.materials.items():
        if mat.kind == "purchased":
            n = sum(1 for p in design.parts if p.material == key)
            out.append({"material": mat, "summary": f"{n} (purchase or build)", "layout": None, "note": mat.notes})
    return out


def cut_list_csv(items: list[CutItem], design: Design) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Part", "Name", "Qty", "Thickness (in)", "Width (in)", "Length (in)",
                "Rough length (in)", "Material", "Notes"])
    for c in items:
        w.writerow([c.letter, c.name, c.qty, f"{c.t:.4f}", f"{c.w:.4f}", f"{c.l:.4f}",
                    f"{c.l + c.cut_extra:.4f}", design.materials[c.material].description, c.notes])
    return buf.getvalue()


def cut_list_md(items: list[CutItem], design: Design) -> str:
    rows = ["| Part | Name | Qty | T | W | L | Material | Notes |",
            "|---|---|---:|---|---|---|---|---|"]
    for c in items:
        L = fmt_in(c.l) + (f" (cut {fmt_in(c.l + c.cut_extra)})" if c.cut_extra else "")
        T, W = (f"Ø {fmt_in(c.t)}", "—") if c.shape == "cylinder" else (fmt_in(c.t), fmt_in(c.w))
        rows.append(f"| **{c.letter}** | {c.name} | {c.qty} | {T} | {W} | {L} | "
                    f"{design.materials[c.material].description} | {c.notes} |")
    return "\n".join(rows)


def buy_list_md(buys: list[dict], items: list[CutItem]) -> str:
    lines = []
    for b in buys:
        m = b["material"]
        lines.append(f"- **{m.description}**: {b['summary']}" + (f"  \n  {b['note']}" if b["note"] else ""))
        if b["layout"]:
            for i, (bl, cuts) in enumerate(b["layout"], 1):
                labels = [f"{letter} {fmt_in(L)}" for L, letter in cuts]
                waste = bl - sum(L for L, _ in cuts) - KERF * (len(cuts) - 1)
                lines.append(f"  - Board {i} ({fmt_ft_in(bl)}): " + " | ".join(labels) + f"  (offcut {fmt_in(waste)})")
    lines.append("\nBuy at least one extra board of each stock for defects, test cuts and mistakes.")
    return "\n".join(lines)


def hardware_md(design: Design, extra=()) -> str:
    rows = ["| Qty | Item | Notes |", "|---:|---|---|"]
    for h in design.hardware + list(extra):
        rows.append(f"| {h.qty} | {h.description} | {h.notes} |")
    return "\n".join(rows)
