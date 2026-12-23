"""Record stand: minimalist open LP holder, two cross pieces dropped into notches in two rails.

Two low side rails run front to back; the records' bottom edges rest across them. A tall back
stop, leaning back like the records, holds them up, and a front lip, taller than the rails, stops
their bottom edges sliding forward. Only the rails are notched: the lip and stop drop into
notches cut part-way down from the top of each rail, so they stand clear of the table and only
the rails touch it. Their ends stick out past the rails. No fasteners; just glue.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Home"

PARAMS = {
    "rail_spacing": 10.5,   # outside to outside of the side rails; records (12-3/8") overhang them
    "inner_length": 7.0,    # between the lip and the back stop; about 50 LPs
    "side_height": 1.5,     # side rails (a 1x2); the records sit on these
    "notch_depth": 1.0,     # how far the lip and stop drop into the rails
    "lip_height": 2.5,      # front lip board (a 1x3)
    "stop_fraction": 0.67,  # back stop top above the rails, as a fraction of an LP's height
    "stop_angle": 15.0,     # back stop leans back this far from vertical
    "overhang": 0.75,       # how far every piece runs past the joints
    "species": "Walnut",
}

# Ready-built alternatives shown on the web page ({key: (label, parameter changes)}).
VARIANTS = {
    "default": ("About 50 LPs, walnut", {}),
    "long": ("About 80 LPs", {"inner_length": 10.5}),
    "oak": ("White oak", {"species": "White oak"}),
    "upright": ("Steeper stop (8 deg)", {"stop_angle": 8.0}),
}

T = 0.75
RECORD = 0.13    # inches per LP in an outer sleeve
LP = 12.375      # LP jacket
BOARDS = [("1x2", 1.5), ("1x3", 2.5), ("1x4", 3.5), ("1x6", 5.5), ("1x8", 7.25), ("1x10", 9.25), ("1x12", 11.25)]


def _board(h):
    for key, w in BOARDS:
        if h <= w + 1e-6:
            return key, w
    raise ValueError(f"{fmt_in(h)} is wider than a 1x12 (11-1/4\")")


def build(rail_spacing, inner_length, side_height, notch_depth, lip_height, stop_fraction, stop_angle,
          overhang, species):
    sp = wood(species)
    S, OH = side_height, overhang
    g = S - notch_depth                           # the lip and stop sit this far above the table
    if not 8 <= rail_spacing <= 12:
        raise ValueError("rail spacing 8\" to 12\": the records have to sit across both rails")
    if not 0.4 * S <= notch_depth <= S - 0.375:
        raise ValueError(f"notch depth {fmt_in(0.4 * S)} to {fmt_in(S - 0.375)}: leave at least 3/8\" of rail under it")
    if g + lip_height < S + 0.5:
        raise ValueError("the front lip must stand at least 1/2\" above the side rails to stop the records")
    if not 0.5 <= stop_fraction <= 0.85:
        raise ValueError("stop_fraction 0.5 to 0.85: under half an LP's height won't hold them up")
    if not 5 <= stop_angle <= 25:
        raise ValueError("stop_angle 5 to 25 degrees")
    if not 0.5 <= overhang <= 2:
        raise ValueError("overhang 1/2\" to 2\"")

    a = math.radians(stop_angle)
    # Back stop: a board leaning back. Its bottom edge is bevelled at the lean angle and sits on the
    # bottom of the rail notches (height g); its back bottom corner is at y = yp.
    rise = stop_fraction * LP                    # top of the stop above the rails
    # The bevel makes the front face longer than the back by T tan a: rip the board to the long point.
    bevel = T * math.tan(a)
    stock_w = math.ceil(((rise + S - g - T * math.sin(a)) / math.cos(a) + bevel) * 8) / 8
    stop_w = stock_w - bevel                     # back face, from the bevel up, along its slope
    stop_top = g + stop_w * math.cos(a) + T * math.sin(a)   # front top edge, where the records lean
    yp = OH + T + inner_length + T
    # The stop's notch in each rail: where its faces cross the notch bottom and the rail top.
    back_bot = yp
    front_bot = yp - T / math.cos(a)
    back_top = yp + notch_depth * math.tan(a)
    front_top = front_bot + notch_depth * math.tan(a)
    side_len = math.ceil((back_top + OH) * 8) / 8   # rail runs on past the angled notch
    cross_len = rail_spacing + 2 * OH
    records = int(inner_length / RECORD)
    xs = (OH, OH + rail_spacing - T)             # side rails

    d = Design(
        title="Record Stand",
        description=(f"Minimal open stand for about {records} LPs. Records rest on two {sp.name.lower()} rails, "
                     "lean on a tall back stop, and a front lip keeps them from sliding forward. The lip and stop "
                     "drop into notches in the rails."),
        species=sp.name, stain="Clear",
        params=dict(rail_spacing=rail_spacing, inner_length=inner_length, capacity=f"about {records} LPs",
                    rails=side_height, notch_depth=notch_depth, lip=f"{fmt_in(g + lip_height - S)} above the rails",
                    stop=f"{fmt_in(stop_top - S)} above the rails ({(stop_top - S) / LP:.0%} of an LP), "
                         f"leaning {stop_angle:g} deg",
                    species=sp.name),
    )
    keys = {}
    for name, h in (("side", side_height), ("lip", lip_height), ("stop", stock_w)):
        key, w = _board(h)
        keys[name] = key
        if key not in d.materials:
            d.add_material(Material(key, f"{key} {sp.name} S4S", "board", T, w, lengths=(24, 36, 48, 72, 96),
                                    color=sp.color, density=sp.density))

    for tag, x in zip(("left", "right"), xs):
        d.add(Part("Side rail", (x, 0, 0), (T, side_len, S), keys["side"], tag=tag, grain="y",
                   features=[{"type": "notch", "at": [OH], "w": T, "depth": notch_depth, "edge": "top",
                              "label": f"Lip notch, square, {fmt_in(notch_depth)} deep"},
                             {"type": "notch", "at": [round(front_top, 4)], "w": round(T / math.cos(a), 4),
                              "depth": notch_depth, "edge": "top", "lean": stop_angle,
                              "label": f"Stop notch, angled {stop_angle:g} deg back, {fmt_in(notch_depth)} deep"}],
                   notes="Scribe the angled notch from the stop itself. Cut both rails taped together."))
    d.add(Part("Front lip", (0, OH, g), (cross_len, T, lip_height), keys["lip"], grain="x",
               notes=f"No notches: drops into the rails. Sits {fmt_in(g)} off the table."))
    # Placed upright with its back face at y = yp, then leaned back about the bevel's back edge, so the
    # bevel lies flat on the notch bottoms at height g.
    d.add(Part("Back stop", (0, yp - T, g - bevel), (cross_len, T, stock_w), keys["stop"], grain="x",
               rotate=[("x", -stop_angle)], pivot=(0, yp, g),
               features=[{"type": "bevel", "corner": (0, 1), "dv": round(bevel, 4), "dw": T,
                          "label": f"Bottom edge bevelled {stop_angle:g} deg, long point at the front"}],
               notes=f"No notches. Bevel the bottom edge {stop_angle:g} deg (long point at the front face) so it "
                     "sits flat in the rail notches."))
    d.height_marks = [(S, "rails"), (g + lip_height, "lip"), (stop_top, "stop")]

    d.add_hardware("Wood glue (PVA)", 1, "In the rail notches")
    d.add_hardware("Cork or felt pads, 1/2\"", 4, "Under the rail ends, to protect the table")

    d.add_tool("Tape measure, combination square, marking gauge, marking knife or sharp pencil", "Layout")
    d.add_tool("Miter saw or handsaw", "Cutting the pieces to length")
    d.add_tool("Table saw or circular saw with a guide, blade tilted",
               f"Ripping the stop to width and the {stop_angle:g} deg bevel on its bottom edge")
    d.add_tool("Sliding bevel", "Laying out the angled notches")
    d.add_tool("Handsaw (a fine-tooth pull saw is easiest); or a table saw with the blade "
               f"set {fmt_in(notch_depth)} high for the square notches", "Notch walls, then kerfs to clear the waste")
    d.add_tool("3/4\" chisel and mallet", "Clearing and flattening the notches")
    d.add_tool("2 bar clamps", "Glue-up")
    d.add_tool("Sanding block; 1/16\" roundover or a few strokes of sandpaper", "Easing the edges so jackets don't scuff")

    rip = f", ripped to {fmt_in(stock_w)} wide" if stock_w < _board(stock_w)[1] - 1e-6 else ""
    d.phase("Prepare and cut")
    d.step(f"**Cut the pieces:** two side rails at {fmt_in(side_len)} from {keys['side']}, the front lip at "
           f"{fmt_in(cross_len)} from {keys['lip']}, and the back stop at {fmt_in(cross_len)} from {keys['stop']}{rip}. "
           f"Bevel the stop's bottom edge at {stop_angle:g} deg (tilt the saw blade to {stop_angle:g} deg), "
           "long point on the front face, so it stands leaning back with the bevel flat on the bench.",
           focus=["Back stop"], as_built=True, detail=((0, yp - T / 2, g + 0.4), 1.1, "left"))
    d.phase("Joinery")
    d.step(f"**Mark the lip notches.** Tape the two rails together and mark across both at once, {fmt_in(OH)} from "
           f"the front end, {fmt_in(T)} wide. Set a marking gauge to {fmt_in(notch_depth)} and mark the depth on both faces.",
           focus=["Side rail"])
    d.step(f"**Mark the stop notches.** Set a sliding bevel to {stop_angle:g} deg from vertical. On top of the rails the "
           f"notch runs from {fmt_in(front_top)} to {fmt_in(back_top)} from the front end; carry both lines down the faces, "
           f"leaning back, to the {fmt_in(notch_depth)} depth line. Hold the stop in place to check.",
           focus=["Side rail/left"], as_built=True,
           detail=((xs[0], (front_bot + back_top) / 2, S - notch_depth / 2), 1.4, "left"))
    d.step("**Cut the notches.** Saw the walls to the depth line (follow the bevel lines on the angled ones), add a few "
           "kerfs between them, knock out the waste and pare the bottom flat. Test with the actual piece and pare "
           "a little at a time until it's a snug push fit.", picture=False)
    d.phase("Assemble")
    d.step("**Sand to 180** and ease every edge, especially the tops of the rails where the records sit, the inside "
           "of the lip and the top of the stop.", picture=False)
    d.step(f"**Lay out the rails** on a flat surface, notches up, {fmt_in(rail_spacing)} apart outside to outside.",
           add=["Side rail"])
    d.step(f"**Glue in the lip.** Glue in the front notches and drop the lip in. It sits {fmt_in(g)} off the table "
           f"and stands {fmt_in(g + lip_height - S)} above the rails.",
           add=["Front lip"], explode=(0, 0, 3.0), hardware=[("Wood glue", 1)])
    d.step(f"**Glue in the back stop,** leaning back {stop_angle:g} deg on its bevel. Check square across the "
           "diagonals and clamp the rails lightly against the lip and stop while the glue dries.",
           add=["Back stop"], explode=(0, 0, 4.0), hardware=[("Wood glue", 1)])
    d.phase("Finish")
    d.step("**Finish** with hardwax oil or a wipe-on poly, then stick the pads under the rail ends.",
           hardware=[("Cork or felt pads", 4)])
    d.notes = [
        f"Holds about {records} records in outer sleeves. Their bottom edges rest across the two rails "
        f"(the jackets overhang them by about {fmt_in((LP - rail_spacing) / 2)} each side), the lip "
        f"({fmt_in(g + lip_height - S)} above the rails) keeps them from sliding forward, and they lean back on the "
        f"stop, whose top is {fmt_in(stop_top - S)} above the rails ({(stop_top - S) / LP:.0%} of an LP's height).",
        "Only the rails touch the table; the lip and stop sit in the notches above it.",
        "The joint relies on glue in the notches, partly on the rail's end grain, so it isn't as strong as a "
        "full cross-lap. The records push the stop down and back into its notches rather than out of them, so "
        "it's ample for this load; just don't lift the stand by the back stop.",
        "With only a few records in it, the front ones lean further back. That's fine; a shorter inner_length "
        "suits a smaller collection.",
    ]
    return d
