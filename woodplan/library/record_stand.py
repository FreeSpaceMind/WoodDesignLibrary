"""Record stand: minimalist open LP holder, four sticks joined with cross-laps.

Two low side rails run front to back; the records' bottom edges rest across them. A tall back
stop, leaning back like the records, holds them up, and a front lip, taller than the rails, stops
their bottom edges sliding forward. Each joint is a half-lap (the rails notched from the top, the
lip and stop from the bottom; the stop's notches are angled), so all four pieces sit on the table
and the ends stick out past every joint. No fasteners; just glue.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

PARAMS = {
    "rail_spacing": 10.5,   # outside to outside of the side rails; records (12-3/8") overhang them
    "inner_length": 7.0,    # between the lip and the back stop; about 50 LPs
    "side_height": 1.5,     # side rails (a 1x2); the records sit on these
    "lip_height": 2.5,      # front lip (a 1x3): stands 1" above the rails
    "stop_fraction": 0.67,  # back stop top above the rails, as a fraction of an LP's height
    "stop_angle": 15.0,     # back stop leans back this far from vertical
    "overhang": 0.75,       # how far every piece runs past the joints
    "species": "Walnut",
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


def build(rail_spacing, inner_length, side_height, lip_height, stop_fraction, stop_angle, overhang, species):
    sp = wood(species)
    if not 8 <= rail_spacing <= 12:
        raise ValueError("rail spacing 8\" to 12\": the records have to sit across both rails")
    if lip_height < side_height + 0.5:
        raise ValueError("the front lip must stand at least 1/2\" above the side rails to stop the records")
    if not 0.5 <= stop_fraction <= 0.85:
        raise ValueError("stop_fraction 0.5 to 0.85: under half an LP's height won't hold them up")
    if not 5 <= stop_angle <= 25:
        raise ValueError("stop_angle 5 to 25 degrees")
    if not 0.5 <= overhang <= 2:
        raise ValueError("overhang 1/2\" to 2\"")
    OH, S = overhang, side_height
    lap = S / 2                                   # each half of a cross-lap
    a = math.radians(stop_angle)
    # Back stop: a board leaning back, pivoting on its bottom back edge, which sits on the floor at
    # y = yp. Its bottom edge is bevelled at the lean angle so it sits flat.
    rise = stop_fraction * LP                    # top of the stop above the rails
    stop_w = math.ceil((rise + S - T * math.sin(a)) / math.cos(a) * 8) / 8   # board width (along its slope)
    stop_top = stop_w * math.cos(a) + T * math.sin(a)   # front top edge, where the records lean
    yp = OH + T + inner_length + T               # floor line of the stop's back face
    cross_len = rail_spacing + 2 * OH
    records = int(inner_length / RECORD)
    xs = (OH, OH + rail_spacing - T)             # side rails
    # Where the stop's faces cross the top of a rail, measured from the rail's front end:
    notch_front = yp - T * math.cos(a) + (S - T * math.sin(a)) * math.tan(a)
    notch_w = T / math.cos(a)
    stop_notch = lap / math.cos(a)               # notch depth along the stop's face
    side_len = math.ceil((notch_front + notch_w + OH) * 8) / 8   # rail runs on past the angled notch

    d = Design(
        title="Record Stand",
        description=(f"Minimal open stand for about {records} LPs: four {sp.name.lower()} sticks joined with "
                     "cross-laps. Records rest on the side rails, lean on the tall back stop, and the front lip "
                     "keeps them from sliding forward."),
        species=sp.name, stain="Clear",
        params=dict(rail_spacing=rail_spacing, inner_length=inner_length, capacity=f"about {records} LPs",
                    rails=side_height, lip=lip_height,
                    stop=f"{fmt_in(rise)} above the rails ({stop_fraction:.0%} of an LP), leaning {stop_angle:g} deg",
                    species=sp.name),
    )
    keys = {}
    for name, h in (("side", side_height), ("lip", lip_height), ("stop", stop_w)):
        key, w = _board(h)
        keys[name] = key
        if key not in d.materials:
            d.add_material(Material(key, f"{key} {sp.name} S4S", "board", T, w, lengths=(24, 36, 48, 72, 96),
                                    color=sp.color, density=sp.density))

    side_note = "Scribe the angled notch from the stop itself. Cut both rails taped together."
    for tag, x in zip(("left", "right"), xs):
        d.add(Part("Side rail", (x, 0, 0), (T, side_len, S), keys["side"], tag=tag, grain="y",
                   features=[{"type": "notch", "at": [OH, round(notch_front, 4)], "w": T, "depth": lap, "edge": "top",
                              "label": f"Both {fmt_in(lap)} deep. Lip notch square; stop notch {fmt_in(notch_w)} wide, "
                                       f"angled {stop_angle:g} deg back"}],
                   notes=side_note))
    at = [OH, OH + rail_spacing - T]
    d.add(Part("Front lip", (0, OH, 0), (cross_len, T, lip_height), keys["lip"], grain="x",
               features=[{"type": "notch", "at": at, "w": T, "depth": lap, "edge": "bottom"}],
               notes=f"Notch {fmt_in(T)} wide x {fmt_in(lap)} deep from the bottom at both joints."))
    d.add(Part("Back stop", (0, yp - T, 0), (cross_len, T, stop_w), keys["stop"], grain="x",
               rotate=[("x", -stop_angle)], pivot=(0, yp, 0),
               features=[{"type": "notch", "at": at, "w": T, "depth": round(stop_notch, 4), "edge": "bottom"}],
               notes=f"Bevel the bottom edge {stop_angle:g} deg so it sits flat leaning back. Notches square to the face."))
    d.height_marks = [(S, "rails"), (lip_height, "lip"), (stop_top, "stop")]

    d.add_hardware("Wood glue (PVA)", 1, "A thin coat on the cheeks of each lap")
    d.add_hardware("Cork or felt pads, 1/2\"", 8, "Under the ends, to protect the table")

    d.add_tool("Tape measure, combination square, marking gauge, marking knife or sharp pencil", "Layout")
    d.add_tool("Miter saw or handsaw", "Cutting the sticks to length")
    d.add_tool("Table saw or circular saw with a guide, blade tilted", f"Ripping the stop to width and the {stop_angle:g} deg bevel on its bottom edge")
    d.add_tool("Sliding bevel", "Laying out the angled notches")
    d.add_tool(f"Circular saw or table saw with the blade set to {fmt_in(lap)} deep, or a handsaw",
               "Lap notches: several kerfs, then clean out")
    d.add_tool("3/4\" chisel and mallet", "Clearing and flattening the notches")
    d.add_tool("4 small clamps", "Glue-up")
    d.add_tool("Sanding block; 1/16\" roundover or a few strokes of sandpaper", "Easing the edges so jackets don't scuff")

    d.steps = [
        f"**Cut the sticks:** two side rails at {fmt_in(side_len)} from {keys['side']}, the front lip at "
        f"{fmt_in(cross_len)} from {keys['lip']}, and the back stop at {fmt_in(cross_len)} from {keys['stop']}"
        + (f", ripped to {fmt_in(stop_w)} wide." if stop_w < _board(stop_w)[1] - 1e-6 else ".")
        + f" Bevel the stop's bottom edge at {stop_angle:g} deg (set the saw blade to {stop_angle:g} deg).",
        f"**Lay out the lip notches.** Tape the two side rails together and mark the lip notch across both at once, "
        f"{fmt_in(OH)} from the front end, {fmt_in(T)} wide. Mark the lip's notches {fmt_in(OH)} from each end. "
        f"Set a marking gauge to {fmt_in(lap)} (half the rail height) and mark the depth: rails from the top, "
        "lip and stop from the bottom.",
        f"**Lay out the stop notches.** Cut the stop's two notches first ({fmt_in(T)} wide, {fmt_in(stop_notch)} "
        f"deep, square to its face, {fmt_in(OH)} from each end). Set a sliding bevel to {stop_angle:g} deg from "
        f"vertical. On the rails, mark the stop notch's front line {fmt_in(notch_front)} from the front end at the top, "
        "carry both lines down the faces with the bevel, leaning back, and check by holding the stop in place.",
        "**Cut the notches.** Saw the two walls of each notch to the depth line (on the angled ones, follow the "
        "bevel lines with a handsaw), add a few kerfs between them, then knock the waste out and pare the bottom "
        "flat with the chisel. Aim for a snug push fit: test each joint and pare a little at a time.",
        f"**Dry-fit** all four joints on a flat surface. Every piece should sit on the table, with the lip "
        f"standing {fmt_in(lip_height - S)} above the rails and the stop leaning back {stop_angle:g} deg, its top "
        f"{fmt_in(stop_top - S)} above them.",
        "**Sand to 180** and ease every edge, especially the tops of the rails where the records sit, "
        "the inside of the lip, and the top of the stop.",
        "**Glue-up.** A thin coat of glue on the notch cheeks, push the joints home, check square across the "
        "diagonals and clamp lightly while it dries.",
        "**Finish** with hardwax oil or a wipe-on poly, then add the pads under the ends.",
    ]
    d.notes = [
        f"Holds about {records} records in outer sleeves. Their bottom edges rest across the two rails "
        f"(the jackets overhang them by about {fmt_in((LP - rail_spacing) / 2)} each side), the lip "
        f"({fmt_in(lip_height - S)} above the rails) keeps them from sliding forward, and they lean back on the "
        f"stop, whose top is {fmt_in(stop_top - S)} above the rails ({(stop_top - S) / LP:.0%} of an LP's height).",
        "With only a few records in it, the front ones lean further back. That's fine; a shorter inner_length "
        "suits a smaller collection.",
        "Cross-laps hold up well with glue alone: the joint has plenty of side-grain glue surface "
        "and the pieces lock each other in two directions.",
    ]
    return d
