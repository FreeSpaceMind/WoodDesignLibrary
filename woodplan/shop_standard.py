"""The shop cart standard: shared sizes and connectors, so carts couple together, anything made for the
tool wall hangs on any cart, and a benchtop tool bought later bolts to a plate that drops onto any cart.

A design uses it by importing the constants and calling the helpers, which add the parts (or props)
in the right places. Every size is from the floor or from a cart's face, never from the cart's own frame,
so carts of different builds still line up.

  Casters      3" locking casters, plate mounted 4" off the floor (CASTER_H).
  Tops         every cart that couples has its top surface at 36" (WORK_H, the workbench's height), and
               its top overhangs the body 1-1/2" on every face that couples or carries rails: flush with
               the hitch blocks' and rails' faces, so coupled carts make one continuous surface with no
               gap and no step. 39" (ROUTER_H) is the router table's, and only for outfeed and infeed
               supports standing beside it; nothing couples at that height.
  Rails        the tool wall's square-lip rail: a 1x4 over a 1x2 spacer along its bottom edge, 1-1/2"
               proud of the face, leaving a slot 3/4" wide and 2" deep behind the rail's top half.
               Bottom edges 16", 24", 32" and 40" off the floor (the wall's 8" pitch); a cart has those
               its face has room for. Holders hang with the top of their back 5" above a rail's bottom.
  Hitch        two 6" 2x4 blocks laid flat on a face, 1-1/2" proud (flush with the rails), bottoms
               10-1/4" off the floor. On a side they start 1" and 13" from the front edge (a side at least
               20" deep); on the front or back they sit 3" to 9" either side of the middle (at least 18"
               wide). A toggle draw latch on the blocks' tops pulls two carts tight. Right sides and backs
               carry the latches, left sides and fronts the keepers: any cart's right couples to any cart's
               left, and any back to any front.
  Tool plate   16" deep x 24" wide, 3/4" plywood (three from a 2' x 4' panel, one crosscut each). A cart
               that takes tools has a two-layer top: a sub-top 3/4" under the surface, and on it a layer of
               1x boards that frames the plate: one along each side (full depth) and one or more across the
               back. The plate drops into the opening at the front, flush with the boards and with the
               top's front edge, and two 1/4-20 knobs through its front corners into T-nuts in the
               sub-top hold it down. A tool bolts to a plate; changing tools is two knobs. The boards are
               whole widths, never ripped, so such a top comes in set sizes (top_size()).
"""
from __future__ import annotations

from .finishes import species as wood
from .model import Design, Material, Part, fmt_in

CASTER_H = 4.0
WORK_H = 36.0
ROUTER_H = 39.0

T = 0.75
TOP_OVERHANG = 1.5                    # = HITCH_PROUD = RAIL_PROUD: coupled tops butt
RAIL_W, SPACER_W = 3.5, 1.5           # the rail (1x4) and the spacer under it (1x2)
RAIL_PROUD = 2 * T
RAIL_PITCH = 8.0
RAIL_Z = (16.0, 24.0, 32.0, 40.0)     # rail bottom edges above the floor
HOLDER_TOP = RAIL_W + SPACER_W        # a holder's back plate tops out this far above its rail's bottom
LIP_W = 2.5                           # a holder's lip (1x3)
HOLDER_LIFT = 1.5                     # room above a holder to lift its lip over a rail

HITCH_Z = 10.25                       # hitch block bottoms
HITCH_L, HITCH_H, HITCH_PROUD = 6.0, 3.5, 1.5
HITCH_SIDE = (1.0, 13.0)              # block starts from the front edge, on a side
HITCH_END = 3.0                       # blocks 3" to 9" either side of the middle, on a front or back
LATCH_SIDES = ("right", "back")       # these carry the latches; left and front the keepers

PLATE_W, PLATE_D = 24.0, 16.0
PLATE_CLR = 1 / 16                    # each side, in the pocket
KNOB_IN = 1.5                         # knob centres in from the plate's front corners

FACES = ("left", "right", "front", "back")
BOARD_W = {"1x2": 1.5, "1x3": 2.5, "1x4": 3.5, "1x6": 5.5, "1x8": 7.25, "1x10": 9.25, "1x12": 11.25}


class Face:
    """One face of a cart: `side` is left, right, front or back; `plane` the face's world x (left or
    right) or y (front or back); `start` and `length` the face's extent along it (y for a side, x for
    the front or back). Local u runs along the face (+y on a side, +x on the front or back), v out of
    it, z up."""

    def __init__(self, side: str, plane: float, start: float, length: float):
        if side not in FACES:
            raise ValueError(f"side must be one of {FACES}")
        self.side, self.plane, self.start, self.length = side, plane, start, length

    @property
    def on_side(self) -> bool:
        return self.side in ("left", "right")

    @property
    def grain(self) -> str:
        return "y" if self.on_side else "x"

    @property
    def normal(self) -> str:
        return "x" if self.on_side else "y"

    def box(self, u0, lu, v0, lv, z0, lz):
        """(origin, size) of a box at local u, v, z."""
        out = self.side in ("right", "back")
        n = self.plane + v0 if out else self.plane - v0 - lv
        a = self.start + u0
        if self.on_side:
            return (n, a, z0), (lv, lu, lz)
        return (a, n, z0), (lu, lv, lz)


def _board(d: Design, key: str, w: float, note: str = "", prefix: str = "") -> str:
    """The board material `key` (with `prefix`, which a design can point at its own materials, e.g.
    props), added if the design hasn't one."""
    full = prefix + key
    if full not in d.materials:
        sp = wood(d.species or "Douglas fir")
        t = 1.5 if key.startswith("2x") else T
        d.add_material(Material(full, f"{key} {sp.name} S4S", "board", t, w, lengths=(48, 72, 96),
                                color=sp.color, density=sp.density, notes=note))
    return full


def rail_heights(top: float, bottom: float = 0.0) -> list:
    """The standard rail heights usable under `top` (world z of whatever is above the face: the
    underside of the cart top's overhang): a holder hung there still lifts clear of the rail."""
    return [z for z in RAIL_Z if z >= bottom and z + HOLDER_TOP + HOLDER_LIFT <= top]


def add_rails(d: Design, face: Face, heights, *, group: str = "rails", put=None, u0: float = 0.0,
              length: float | None = None, prefix: str = "") -> list:
    """A rail (and its spacer) along `face` at each of `heights` (bottom edges, from RAIL_Z)."""
    for z in heights:
        if z not in RAIL_Z:
            raise ValueError(f"rail at {fmt_in(z)}: the standard heights are {', '.join(fmt_in(r) for r in RAIL_Z)}")
    m4 = _board(d, "1x4", RAIL_W, "Rails", prefix)
    m2 = _board(d, "1x2", SPACER_W, "Spacers behind the rails", prefix)
    put = put or d.add
    L = face.length - u0 if length is None else length
    parts = []
    for z in heights:
        tag = f"{face.side} {fmt_in(z)}"
        o, s = face.box(u0, L, 0, T, z, SPACER_W)
        parts.append(Part("Rail spacer", o, s, m2, tag=tag, grain=face.grain, thick=face.normal, group=group,
                          notes="Flush with the rail's bottom edge, against the cart."))
        o, s = face.box(u0, L, T, T, z, RAIL_W)
        parts.append(Part("Rail", o, s, m4, tag=tag, grain=face.grain, thick=face.normal, group=group,
                          notes=f"Bottom edge {fmt_in(z)} off the floor: the shop standard."))
    put(*parts)
    return parts


def hitch_spots(face: Face) -> list:
    """Where the two hitch blocks start along `face` (local u)."""
    if face.on_side:
        if face.length < HITCH_SIDE[1] + HITCH_L + 1.0:
            raise ValueError(f"a hitch side needs to be {fmt_in(HITCH_SIDE[1] + HITCH_L + 1.0)} deep")
        return list(HITCH_SIDE)       # from the front edge, which is where a side's u starts
    if face.length < 2 * (HITCH_END + HITCH_L):
        raise ValueError(f"a hitch front or back needs to be {fmt_in(2 * (HITCH_END + HITCH_L))} wide")
    mid = face.length / 2
    return [mid - HITCH_END - HITCH_L, mid + HITCH_END]


def add_hitch(d: Design, face: Face, *, group: str = "hitch", put=None, prefix: str = "") -> list:
    """The two hitch blocks on `face`, with their latches (right and back) or keepers (left and front)."""
    mat = _board(d, "2x4", 3.5, "Hitch blocks", prefix)
    put = put or d.add
    latch = face.side in LATCH_SIDES
    parts = []
    for k, u in enumerate(hitch_spots(face)):
        o, s = face.box(u, HITCH_L, 0, HITCH_PROUD, HITCH_Z, HITCH_H)
        parts.append(Part("Hitch block", o, s, mat, tag=f"{face.side} {('front', 'back')[k] if face.on_side else ('left', 'right')[k]}",
                          grain=face.grain, thick=face.normal, group=group,
                          notes=(f"Flat on the {face.side}, bottom {fmt_in(HITCH_Z)} off the floor, "
                                 f"{fmt_in(HITCH_PROUD)} proud. Its top carries a draw latch's "
                                 + ("latch." if latch else "keeper."))))
    put(*parts)
    if put == d.add and latch:      # each comes with its keeper, which goes on the next cart's blocks
        d.add_hardware("Toggle draw latch, about 3\", with its keeper", 2,
                       f"Latches on the {face.side} hitch blocks' tops; their keepers go on the "
                       + ("left" if face.side == "right" else "front") + " blocks of the cart it couples to")
    return parts


def top_size(side: str = "1x3", back=("1x6",)) -> tuple:
    """(width, depth) of a cart top, overhang included, whose top layer frames a tool plate with `side`
    boards along the sides and the `back` boards across the back."""
    for k in (side, *back):
        if k not in BOARD_W:
            raise ValueError(f"top-layer boards are whole 1x widths: {', '.join(BOARD_W)}")
    return (PLATE_W + 2 * PLATE_CLR + 2 * BOARD_W[side], PLATE_D + PLATE_CLR + sum(BOARD_W[k] for k in back))


def add_plate_pocket(d: Design, x0: float, y0: float, sub_z: float, *, side: str = "1x3", back=("1x6",),
                     group: str = "tool plate", put=None, prefix: str = "") -> list:
    """The top layer of a cart top that takes a tool plate, on a sub-top whose surface is at sub_z (so
    the top surface is sub_z + 3/4") and whose front-left corner, overhang included, is at x0, y0. The
    sub-top is the cart's own part, of the size top_size(side, back). Returns the boards; the plate
    itself goes at plate_origin()."""
    w, dp = top_size(side, back)
    sw = BOARD_W[side]
    put = put or d.add
    ms = _board(d, side, sw, "Top layer: along the sides of the tool plate", prefix)
    parts = [Part("Top board", (x0, y0, sub_z), (sw, dp, T), ms, tag="left", grain="y", group=group,
                  notes="Along the top's left edge, full depth: the plate's left side."),
             Part("Top board", (x0 + w - sw, y0, sub_z), (sw, dp, T), ms, tag="right", grain="y", group=group,
                  notes="Along the top's right edge, full depth: the plate's right side.")]
    y = y0 + PLATE_D + PLATE_CLR
    for k, b in enumerate(back):
        mb = _board(d, b, BOARD_W[b], "Top layer: behind the tool plate", prefix)
        parts.append(Part("Top board", (x0 + sw, y, sub_z), (w - 2 * sw, BOARD_W[b], T), mb, tag=f"back {k + 1}",
                          grain="x", group=group,
                          notes="Across the back between the side boards" + (": the plate's stop." if k == 0 else ".")))
        y += BOARD_W[b]
    put(*parts)
    if put == d.add:
        d.add_hardware("1/4-20 T-nuts", 2, f"In the sub-top, under the tool plate's front corners, {fmt_in(KNOB_IN)} in")
        d.add_hardware("1/4-20 star knobs with 1-1/2\" studs", 2, "Hold the tool plate down")
    return parts


def plate_origin(x0: float, y0: float, sub_z: float, side: str = "1x3") -> tuple:
    return (x0 + BOARD_W[side] + PLATE_CLR, y0, sub_z)


def hanger(d: Design, name: str, x0: float, w: float, top: float, grp: str) -> None:
    """The lip and its filler behind the top of a holder's back plate, for a holder hanging on a wall or on
    the front of a cart (rails' face at y = -2*T, the holder's back face against it). A holder for the
    other faces is the same parts turned to face them."""
    _board(d, "1x2", SPACER_W, "Fillers")
    _board(d, "1x3", LIP_W, "The holders' lips")
    d.add(Part(f"{name} filler", (x0, -2 * T, top - SPACER_W), (w, T, SPACER_W), "1x2", grain="x", group=grp,
               notes="Behind the back plate's top: it bridges the rail."),
          Part(f"{name} lip", (x0, -T, top - LIP_W), (w, T, LIP_W), "1x3", grain="x", group=grp,
               notes="Behind the filler: drops 1\" into the slot behind a rail."))
    d.glue(f"{name} lip", f"{name} filler")
    d.screws(f"{name} lip", f"{name} filler", n=2, length=2.0)
