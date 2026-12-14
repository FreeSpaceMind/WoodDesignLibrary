"""Core data model.

Conventions
-----------
* Units are inches.
* World axes: X = width (left -> right), Y = depth (front -> back), Z = height (floor up).
* Every part is an axis-aligned rectangular board: `origin` is its min corner and
  `size` its extent along X, Y, Z. Notches, holes, etc. are described as
  `features` in the part's own face coordinates (u = along length, v = across width)
  so they show up on part drawings, but they are not cut out of the 3D geometry.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction


def fmt_in(x: float, denom: int = 16, unit: str = '"') -> str:
    """Format inches as a carpenter's fraction, e.g. 1.5 -> 1-1/2"."""
    neg = x < 0
    f = Fraction(round(abs(x) * denom), denom)
    whole, rem = divmod(f.numerator, f.denominator)
    if rem == 0:
        s = f"{whole}"
    elif whole == 0:
        s = f"{Fraction(rem, f.denominator)}"
    else:
        s = f"{whole}-{Fraction(rem, f.denominator)}"
    return ("-" if neg else "") + s + unit


def fmt_ft_in(x: float) -> str:
    feet, inches = divmod(round(x * 16) / 16, 12)
    if feet == 0:
        return fmt_in(inches)
    return f"{int(feet)}' {fmt_in(inches)}" if inches else f"{int(feet)}'"


@dataclass
class Material:
    key: str
    description: str
    kind: str = "board"          # "board" (dimensional stock), "sheet" (plywood) or "purchased"
    thickness: float = 0.75      # actual thickness of the stock
    width: float | None = None   # actual width of board stock
    lengths: tuple = (96,)       # board lengths you can buy
    sheet: tuple = (24, 24)      # sheet size for sheet goods
    color: str = "#d9b98c"       # preview colour
    opacity: float = 1.0
    glow: bool = False
    notes: str = ""


@dataclass
class Part:
    name: str                    # parts with the same name+size+material are grouped in the cut list
    origin: tuple
    size: tuple
    material: str
    tag: str = ""                # instance label, e.g. "front, level 2"
    grain: str | None = None     # world axis the length/grain runs along; default = longest
    features: list = field(default_factory=list)
    notes: str = ""
    cut_extra: float = 0.0       # extra length to cut before trimming to final size
    group: str = "frame"         # used for show/hide in the preview

    @property
    def length_axis(self) -> int:
        if self.grain:
            return "xyz".index(self.grain)
        return max(range(3), key=lambda i: self.size[i])

    @property
    def dims(self) -> tuple:
        """(thickness, width, length) of the finished part."""
        la = self.length_axis
        rest = sorted(self.size[i] for i in range(3) if i != la)
        return rest[0], rest[1], self.size[la]

    @property
    def center(self) -> tuple:
        return tuple(o + s / 2 for o, s in zip(self.origin, self.size))

    def bounds(self, axis: int) -> tuple:
        return self.origin[axis], self.origin[axis] + self.size[axis]


@dataclass
class Hardware:
    description: str
    qty: int
    notes: str = ""


@dataclass
class Design:
    title: str
    description: str = ""
    params: dict = field(default_factory=dict)
    materials: dict = field(default_factory=dict)
    parts: list = field(default_factory=list)
    hardware: list = field(default_factory=list)
    steps: list = field(default_factory=list)      # build steps (markdown strings)
    notes: list = field(default_factory=list)      # design notes / safety / options
    height_marks: list = field(default_factory=list)  # (z, label) shown on the front elevation

    def add_material(self, m: Material) -> Material:
        self.materials[m.key] = m
        return m

    def add(self, *parts: Part) -> None:
        for p in parts:
            if p.material not in self.materials:
                raise KeyError(f"part {p.name!r} uses unknown material {p.material!r}")
            self.parts.append(p)

    def add_hardware(self, description: str, qty: int, notes: str = "") -> None:
        self.hardware.append(Hardware(description, qty, notes))

    def extent(self) -> tuple:
        lo = [min(p.origin[i] for p in self.parts) for i in range(3)]
        hi = [max(p.origin[i] + p.size[i] for p in self.parts) for i in range(3)]
        return tuple(lo), tuple(hi)
