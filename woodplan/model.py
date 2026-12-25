"""Core data model.

Conventions
-----------
* Units are inches; weights are pounds.
* World axes: X = width (left -> right), Y = depth (front -> back), Z = height (floor up).
* A part is a board (`shape="box"`), a round part (`shape="cylinder"`, whose axis runs
  along its length), or a board cut to an outline (`shape="prism"`): `profile` is a list of
  (u, v) points on its face, u along the length and v across the width, measured from the
  part's origin corner, and the outline is extruded through the thickness. Keep profiles
  convex (tapers, angled ends, clipped corners); the drawings outline the convex hull. It is first placed axis-aligned: `origin` is its min corner and `size`
  its extent along X, Y and Z. Then it can be rotated with `rotate`, a list of
  (axis, degrees) applied in order about `pivot` (default: the part's center).
  Rotation follows the right-hand rule: ("y", -10) tilts the +X end of a part up by 10 degrees.
* Rounded corners: build the outline with `rounded_profile` (the corners are arcs, so the
  outline stays convex). A `{"type": "radius"}` feature labels the radius on the part drawing.
* A `{"type": "slot"}` feature (round-ended, drilled at each end and sawn between) is also cut
  out of a prism's 3D geometry and drawn on the assembly views.
* A `{"type": "bevel", "corner": (v side, w side), "dv": ..., "dw": ...}` feature planes a long
  edge of a board at an angle: it takes the triangle with legs `dv` (across the width) and `dw`
  (through the thickness) off the corner at v = 0 or W (side 0 or 1) and w = 0 or T, the whole
  length. It shows in the pictures, the drawings and the 3D view (the record stand's back stop).
* Notches, holes and slots are `features` in the part's own face coordinates
  (u = along length, v = across width). They show on part drawings but are not cut out
  of the 3D geometry.
"""
from __future__ import annotations

import math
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


# ------------------------------------------------------------------ 3D math
def _rot(axis: str, deg: float):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return {
        "x": ((1, 0, 0), (0, c, -s), (0, s, c)),
        "y": ((c, 0, s), (0, 1, 0), (-s, 0, c)),
        "z": ((c, -s, 0), (s, c, 0), (0, 0, 1)),
    }[axis]


def _matmul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _apply(m, v):
    return tuple(sum(m[i][k] * v[k] for k in range(3)) for i in range(3))


IDENTITY = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def _arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def rounded_profile(length: float, width: float, r: float, corners=("far_low", "far_high"), n: int = 8) -> list:
    """Outline of a length x width board with some corners rounded to radius r.

    Corners are named by their end of the length (near = u 0, far = u length) and side of the
    width (low = v 0, high = v width). Points run counter-clockwise from (0, 0).
    """
    L, W = length, width
    spec = [("near_low", (0, 0), (r, r), 180), ("far_low", (L, 0), (L - r, r), 270),
            ("far_high", (L, W), (L - r, W - r), 0), ("near_high", (0, W), (r, W - r), 90)]
    pts = []
    for name, corner, centre, start in spec:
        if name in corners and r > 0:
            pts += _arc(*centre, r, start, start + 90, n)
        else:
            pts.append(corner)
    return pts


def stadium(a: tuple, b: tuple, d: float, n: int = 10) -> list:
    """Outline of a round-ended slot of width d whose end centres are a and b."""
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    return _arc(*b, d / 2, ang - 90, ang + 90, n) + _arc(*a, d / 2, ang + 90, ang + 270, n)


@dataclass
class Material:
    key: str
    description: str
    kind: str = "board"          # "board" (bought by length), "sheet" (plywood), "purchased", or "prop"
                                 # (something shown with the piece but not part of it, see Design.prop)
    thickness: float = 0.75      # actual thickness of the stock (diameter, for dowels)
    width: float | None = None   # actual width of board stock
    lengths: tuple = (96,)       # board lengths you can buy
    sheet: tuple = (24, 24)      # sheet size for sheet goods
    color: str = "#d9b98c"       # unfinished colour for the preview and drawings
    opacity: float = 1.0
    glow: bool = False
    density: float | None = None  # lb per cubic inch, for weight and stability
    weight: float | None = None   # lb per item, for purchased items
    stainable: bool | None = None  # default: wood (board/sheet) yes, purchased no
    notes: str = ""

    @property
    def takes_stain(self) -> bool:
        return self.stainable if self.stainable is not None else self.kind in ("board", "sheet")


@dataclass
class Part:
    name: str                    # parts with the same name+size+material are grouped in the cut list
    origin: tuple
    size: tuple
    material: str
    tag: str = ""                # instance label, e.g. "front, level 2"
    grain: str | None = None     # world axis (before rotation) the length runs along; default = longest
    features: list = field(default_factory=list)
    notes: str = ""
    cut_extra: float = 0.0       # extra length to cut before trimming to final size
    group: str = "frame"         # used for show/hide in the preview
    shape: str = "box"           # "box", "cylinder" or "prism"
    profile: list | None = None  # prism outline [(u, v), ...] on the length x width face
    rotate: list = field(default_factory=list)  # [(axis, degrees), ...]
    pivot: tuple | None = None   # world point to rotate about; default = part center
    joinery: list = field(default_factory=list)  # holes and recesses from Design.dowels() etc.
    thick: str | None = None     # world axis of the thickness, for square stock where it is ambiguous
                                 # (features' w direction: through-holes, the width of an end slot)

    @property
    def length_axis(self) -> int:
        if self.grain:
            return "xyz".index(self.grain)
        return max(range(3), key=lambda i: self.size[i])

    @property
    def dims(self) -> tuple:
        """(thickness, width, length) of the finished part. For a cylinder: (dia, dia, length)."""
        la = self.length_axis
        rest = sorted(self.size[i] for i in range(3) if i != la)
        if self.shape == "cylinder":
            return rest[0], rest[0], self.size[la]
        return rest[0], rest[1], self.size[la]

    @property
    def axes(self) -> tuple:
        """World axes (before rotation) of the length, width and thickness."""
        la = self.length_axis
        if self.thick:
            ta = "xyz".index(self.thick)
            return la, next(i for i in range(3) if i not in (la, ta)), ta
        rest = sorted((i for i in range(3) if i != la), key=lambda i: self.size[i])
        return la, rest[1], rest[0]

    @property
    def volume(self) -> float:
        t, w, l = self.dims
        if self.shape == "cylinder":
            return math.pi * t * t / 4 * l
        if self.shape == "prism":
            pts = self.profile
            area = abs(sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts)))) / 2
            return area * t
        return t * w * l

    @property
    def local_center(self) -> tuple:
        """Center before rotation."""
        return tuple(o + s / 2 for o, s in zip(self.origin, self.size))

    @property
    def rotation(self):
        m = IDENTITY
        for axis, deg in self.rotate:
            m = _matmul(_rot(axis, deg), m)
        return m

    def to_world(self, p: tuple) -> tuple:
        """Map a point given in the unrotated pose to world coordinates."""
        if not self.rotate:
            return tuple(p)
        piv = self.pivot or self.local_center
        r = _apply(self.rotation, tuple(a - b for a, b in zip(p, piv)))
        return tuple(a + b for a, b in zip(r, piv))

    @property
    def center(self) -> tuple:
        return self.to_world(self.local_center)

    def section(self) -> list | None:
        """A bevelled board's cross-section [(v, w)], counter-clockwise; None for a plain one."""
        bevels = [f for f in self.features if f.get("type") == "bevel"]
        if self.shape != "box" or not bevels:
            return None
        _, wa, ta = self.axes
        W, T = self.size[wa], self.size[ta]
        out = []
        for cv, cw in ((0, 0), (1, 0), (1, 1), (0, 1)):      # corners, counter-clockwise
            b = next((f for f in bevels if tuple(f["corner"]) == (cv, cw)), None)
            v, w = cv * W, cw * T
            if not b:
                out.append((v, w))
                continue
            sv, sw = (1 if cv == 0 else -1), (1 if cw == 0 else -1)
            pv, pw = (v + sv * b["dv"], w), (v, w + sw * b["dw"])
            out += [pw, pv] if (cv, cw) in ((0, 0), (1, 1)) else [pv, pw]
        close = lambda a, b: abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9
        return [q for i, q in enumerate(out) if not close(q, out[i - 1])]   # a full-thickness bevel meets a corner

    def points(self, segments: int = 24) -> list[tuple]:
        """Outline points in world space: box corners, or the rims of a cylinder."""
        c, s = self.local_center, self.size
        sec = self.section()
        if sec:
            la, wa, ta = self.axes
            pts = []
            for v, w in sec:
                for u in (0, s[la]):
                    p = list(self.origin)
                    p[la] += u
                    p[wa] += v
                    p[ta] += w
                    pts.append(self.to_world(tuple(p)))
            return pts
        if self.shape == "prism":
            la, wa, ta = self.axes
            pts = []
            for u, v in self.profile:
                for w in (0, s[ta]):
                    p = list(self.origin)
                    p[la] += u
                    p[wa] += v
                    p[ta] += w
                    pts.append(self.to_world(tuple(p)))
            return pts
        if self.shape == "cylinder":
            la = self.length_axis
            a, b = [i for i in range(3) if i != la]
            pts = []
            for end in (-0.5, 0.5):
                for k in range(segments):
                    ang = 2 * math.pi * k / segments
                    p = list(c)
                    p[la] += end * s[la]
                    p[a] += math.cos(ang) * s[a] / 2
                    p[b] += math.sin(ang) * s[b] / 2
                    pts.append(self.to_world(tuple(p)))
            return pts
        return [self.to_world((c[0] + sx * s[0] / 2, c[1] + sy * s[1] / 2, c[2] + sz * s[2] / 2))
                for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]

    def bounds(self, axis: int) -> tuple:
        if not self.rotate:
            return self.origin[axis], self.origin[axis] + self.size[axis]
        vals = [p[axis] for p in self.points(12)]
        return min(vals), max(vals)

    def matrix4(self) -> list:
        """Column-major 4x4 transform for three.js.

        Boxes and cylinders: places a part centred on the origin.
        Prisms: maps the profile's (u, v) and the extrusion depth w to world space.
        """
        r = self.rotation
        if self.shape == "prism":
            la, wa, ta = self.axes
            e = lambda i: tuple(1.0 if k == i else 0.0 for k in range(3))
            cols = [_apply(r, e(la)), _apply(r, e(wa)), _apply(r, e(ta))]
            o = list(self.origin)
            # Keep the matrix a pure rotation (det +1) so normals and lighting stay right.
            m = (e(la), e(wa), e(ta))
            det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                   + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
            if det < 0:
                cols[2] = tuple(-x for x in cols[2])
                o[ta] += self.size[ta]
            t = self.to_world(tuple(o))
            return [*cols[0], 0, *cols[1], 0, *cols[2], 0, *t, 1]
        t = self.center
        return [r[0][0], r[1][0], r[2][0], 0,
                r[0][1], r[1][1], r[2][1], 0,
                r[0][2], r[1][2], r[2][2], 0,
                t[0], t[1], t[2], 1]


@dataclass
class Hardware:
    description: str
    qty: int
    notes: str = ""


@dataclass
class Step:
    """One build step, drawn as a picture in the instructions.

    Parts are named as "Name" (every part with that name) or "Name/tag" (one of them).
    * `add`: parts joined to the assembly in this step. The picture shows everything added so
      far, with this step's parts drawn bold and labelled.
    * `focus`: parts worked on by themselves (cutting, marking, drilling); the picture shows
      only them, one of each, laid side by side (or in place, with `as_built`). With neither, the
      picture shows the finished piece.
    * `explode`: an (x, y, z) offset in inches; the new parts are drawn pulled out by it, with
      dashed lines to where they go.
    * `hardware`: (description, qty) shown beside the picture.
    * `view`: "front" (from the front left, the default), "back" (from the back right), "back left" or "under".
    * `detail`: ((x, y, z), radius[, view]) in the piece's own coordinates (so use it with `as_built` or
      `add`): a round close-up of that spot, for a cut too small to read in the whole picture. The view
      may be "left" (nearly side-on) to show an angle squarely.
    * `props`: show the piece in use: the design's props (see Design.prop) drawn bold and named,
      the piece itself pale.
    * `picture`: False for a text-only step.
    """
    text: str
    add: list = field(default_factory=list)
    focus: list = field(default_factory=list)
    hardware: list = field(default_factory=list)
    explode: tuple | None = None
    view: str = "front"
    picture: bool = True
    as_built: bool = False   # draw `focus` parts where they sit in the piece, not laid out side by side
    marks: bool = True       # draw joinery holes (False for steps before they are drilled)
    zoom: str | bool | None = None  # close-up of small holes: None = auto on focus steps, False = never,
                                    # or "pocket" / "bore" / "recess" to pick which holes to show
    detail: tuple | None = None  # ((x, y, z), radius[, view]): a round close-up of that spot, e.g. an angled cut
    props: bool = False      # show the piece in use, with the design's props
    pose: str | None = None  # a motion's label: draw the piece with that motion played to its end

    def __str__(self):
        return self.text


@dataclass
class Motion:
    """Something that moves in use: a drawer pulled out, a gate lifted off. A list of stages played
    in order; each moves some parts (and props) by `move` inches, or turns them `turn` = (axis,
    degrees) about the world point `pivot`. The 3D view animates it; a step with `pose` shows its end."""
    label: str
    stages: list = field(default_factory=list)   # (refs, move | None, (axis, deg) | None, pivot | None)

    def stage(self, *refs: str, move: tuple | None = None, turn: tuple | None = None,
              pivot: tuple | None = None) -> "Motion":
        if (move is None) == (turn is None):
            raise ValueError("a stage moves or turns, one of the two")
        if turn is not None and pivot is None:
            raise ValueError("a turn needs a pivot")
        self.stages.append((list(refs), move, turn, pivot))
        return self


@dataclass
class Design:
    title: str
    description: str = ""
    params: dict = field(default_factory=dict)
    materials: dict = field(default_factory=dict)
    parts: list = field(default_factory=list)
    hardware: list = field(default_factory=list)
    steps: list = field(default_factory=list)      # build steps: Step, or plain markdown strings
    notes: list = field(default_factory=list)      # design notes / safety / options
    height_marks: list = field(default_factory=list)  # (z, label) shown on the front elevation
    load_points: list = field(default_factory=list)   # (label, (x, y, z)): how hard a pull here tips it
    wall_mounted: bool = False   # hangs on a wall: the stability report gives the weight, no tipping check
    tools: list = field(default_factory=list)      # (tool, what it's used for, optional)
    phases: list = field(default_factory=list)     # (index of the first step, heading), see phase()
    spares: list = field(default_factory=list)     # parts you make that aren't in the assembly, see spare()
    props: list = field(default_factory=list)      # shown with the piece in use, not part of it, see prop()
    species: str | None = None    # main wood, used for finishing advice
    stain: str | None = None      # set by the CLI / output stage
    joints: list = field(default_factory=list)     # fasteners for the 3D view, from dowels(), pocket_screws() ...
    loads: list = field(default_factory=list)      # (part ref, lb per running foot, what) for the sag check
    explode_hints: list = field(default_factory=list)  # (part indices, off-part indices, axis, sign*gaps), see explode_hint()
    motions: list = field(default_factory=list)    # Motion, see motion()

    def add_material(self, m: Material) -> Material:
        self.materials[m.key] = m
        return m

    def add(self, *parts: Part) -> None:
        for p in parts:
            if p.material not in self.materials:
                raise KeyError(f"part {p.name!r} uses unknown material {p.material!r}")
            self.parts.append(p)

    def add_tool(self, tool: str, use: str = "", optional: bool = False) -> None:
        """A tool the build needs. `optional` for one that helps but has a way round it."""
        self.tools.append((tool, use, optional))

    def spare(self, *parts: Part) -> None:
        """Parts made but not built in (the boom lamp's other wedges): in the cut list and inventory,
        not in the 3D view, drawings, weight or checks. Place them anywhere; only their size matters."""
        for p in parts:
            if p.material not in self.materials:
                raise KeyError(f"part {p.name!r} uses unknown material {p.material!r}")
            self.spares.append(p)

    def prop(self, *parts: Part) -> None:
        """Things shown with the piece to say how it's used (a frame in a jig, a plane on a shooting
        board): in the preview picture, the 3D view (their own group) and steps with `props=True`, never
        in the cut list, shopping list, drawings, weight, size or checks. Give them a material of kind
        "prop" for their colour. One whose material has a `weight` (lb each) does count in the stability
        check, pushed at its top: a router table riding on a cart."""
        for p in parts:
            if p.material not in self.materials:
                raise KeyError(f"part {p.name!r} uses unknown material {p.material!r}")
            self.props.append(p)

    def motion(self, label: str) -> Motion:
        """A movement in use, built up with .stage(): see Motion."""
        m = Motion(label)
        self.motions.append(m)
        return m

    def find_shown(self, ref: str) -> list:
        """Like find(), over the built parts and the props."""
        from fnmatch import fnmatchcase
        name, _, tag = ref.partition("/")
        found = [p for p in self.parts + self.props if p.name == name and (not tag or fnmatchcase(p.tag, tag))]
        if not found:
            raise KeyError(f"no part or prop {ref!r} in {self.title}")
        return found

    def phase(self, name: str) -> None:
        """Start a group of build steps under a heading ("Cut", "Joinery", "Assemble", "Finish")."""
        self.phases.append((len(self.steps), name))

    def step(self, text: str, **kw) -> Step:
        st = Step(text, **kw)
        self.steps.append(st)
        return st

    def find(self, ref: str) -> list:
        """Parts named "Name" or "Name/tag"; the tag may use * wildcards ("Apron/front*")."""
        from fnmatch import fnmatchcase
        name, _, tag = ref.partition("/")
        found = [p for p in self.parts + self.spares if p.name == name and (not tag or fnmatchcase(p.tag, tag))]
        if not found:
            raise KeyError(f"no part {ref!r} in {self.title}")
        return found

    def load(self, ref: str, lb_per_ft: float, what: str = "books") -> None:
        """Declare what a shelf carries, for the sag check (20 lb per foot is a shelf of hardcover books)."""
        self.loads.append((ref, lb_per_ft, what))

    # Joinery: found from where the parts touch. See woodplan.joinery.
    def dowels(self, a: str, b: str, n: int = 2, d: float = 0.25, length: float = 1.25):
        from . import joinery
        joinery.dowels(self, a, b, n, d, length)

    def tenons(self, a: str, b: str, n: int = 1, thick: float = 0.25, width: float = 1.0,
               into_b: float = 0.5, into_a: float = 1.0):
        from . import joinery
        joinery.tenons(self, a, b, n, thick, width, into_b, into_a)

    def pocket_screws(self, a: str, b: str, n: int = 2, face: str = "inside", screw: float = 1.25):
        from . import joinery
        joinery.pocket_screws(self, a, b, n, face, screw)

    def screws(self, a: str, b: str, n: int = 2, length: float = 1.5):
        from . import joinery
        joinery.screws(self, a, b, n, length)

    def explode_hint(self, part, off, direction: str = "up", gaps: float = 1.0):
        """Say how `part` comes off `off` in the exploded 3D view, where working it out from how the
        parts touch goes wrong (a post in a sleeve, a pin through a hole, a tilted boom in a slot).
        Either may be a list of refs. `direction` is up, down, left, right, front or back; `gaps` how
        far, in gaps. The parts stay lined up across that direction. direction=None unlinks them, so
        neither drags the other (a pin that comes out of one part but also passes through another)."""
        dirs = {"up": (2, 1), "down": (2, -1), "right": (0, 1), "left": (0, -1), "back": (1, 1), "front": (1, -1)}
        idx = lambda refs: [next(i for i, q in enumerate(self.parts) if q is p)
                            for r in ([refs] if isinstance(refs, str) else refs) for p in self.find(r)]
        if direction is None:
            self.explode_hints.append((idx(part), idx(off), None, 0.0))
            return
        if direction not in dirs:
            raise ValueError(f"direction must be one of {', '.join(dirs)} or None")
        axis, sign = dirs[direction]
        self.explode_hints.append((idx(part), idx(off), axis, sign * gaps))

    def glue(self, a: str, b: str):
        from . import joinery
        joinery.glue(self, a, b)

    def fig8(self, a: str, b: str, n: int = 2, face: str = "inside"):
        from . import joinery
        joinery.fig8(self, a, b, n, face=face)

    def add_hardware(self, description: str, qty: int, notes: str = "") -> None:
        self.hardware.append(Hardware(description, qty, notes))

    def extent(self) -> tuple:
        lo = [min(p.bounds(i)[0] for p in self.parts) for i in range(3)]
        hi = [max(p.bounds(i)[1] for p in self.parts) for i in range(3)]
        return tuple(lo), tuple(hi)
