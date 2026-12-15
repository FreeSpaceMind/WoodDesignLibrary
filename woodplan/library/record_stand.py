"""Record stand: minimalist open LP holder, four sticks joined with cross-laps.

Two low side rails run front to back; the records' bottom edges rest across them. A tall back
stop holds the records up as they lean back, and a front lip, taller than the rails, stops their
bottom edges sliding forward. Each joint is a half-lap (the rails notched from the top, the lip
and stop from the bottom), so all four pieces sit flat on the table and the ends stick out past
every joint. No fasteners; just glue.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

PARAMS = {
    "rail_spacing": 10.5,   # outside to outside of the side rails; records (12-3/8") overhang them
    "inner_length": 7.0,    # between the lip and the back stop; about 50 LPs
    "side_height": 1.5,     # side rails (a 1x2); the records sit on these
    "lip_height": 2.5,      # front lip (a 1x3): stands 1" above the rails
    "stop_height": 5.5,     # back stop (a 1x6): stands 4" above the rails
    "overhang": 0.75,       # how far every piece runs past the joints
    "species": "Walnut",
}

T = 0.75
RECORD = 0.13    # inches per LP in an outer sleeve
LP = 12.375      # LP jacket
BOARDS = [("1x2", 1.5), ("1x3", 2.5), ("1x4", 3.5), ("1x6", 5.5), ("1x8", 7.25)]


def _board(h):
    for key, w in BOARDS:
        if h <= w + 1e-6:
            return key, w
    raise ValueError(f"{fmt_in(h)} is taller than a 1x8 (7-1/4\")")


def build(rail_spacing, inner_length, side_height, lip_height, stop_height, overhang, species):
    sp = wood(species)
    if not 8 <= rail_spacing <= 12:
        raise ValueError("rail spacing 8\" to 12\": the records have to sit across both rails")
    if lip_height < side_height + 0.5:
        raise ValueError("the front lip must stand at least 1/2\" above the side rails to stop the records")
    if stop_height < side_height + 3:
        raise ValueError("the back stop should stand at least 3\" above the side rails to hold the records up")
    if not 0.5 <= overhang <= 2:
        raise ValueError("overhang 1/2\" to 2\"")
    OH, S = overhang, side_height
    lap = S / 2                                   # each half of a cross-lap
    side_len = inner_length + 2 * T + 2 * OH
    cross_len = rail_spacing + 2 * OH
    records = int(inner_length / RECORD)
    xs = (OH, OH + rail_spacing - T)             # side rails
    ys = (OH, OH + T + inner_length)             # lip, back stop

    d = Design(
        title="Record Stand",
        description=(f"Minimal open stand for about {records} LPs: four {sp.name.lower()} sticks joined with "
                     "cross-laps. Records rest on the side rails, lean on the tall back stop, and the front lip "
                     "keeps them from sliding forward."),
        species=sp.name, stain="Clear",
        params=dict(rail_spacing=rail_spacing, inner_length=inner_length, capacity=f"about {records} LPs",
                    rails=side_height, lip=lip_height, stop=stop_height, species=sp.name),
    )
    keys = {}
    for name, h in (("side", side_height), ("lip", lip_height), ("stop", stop_height)):
        key, w = _board(h)
        keys[name] = key
        if key not in d.materials:
            d.add_material(Material(key, f"{key} {sp.name} S4S", "board", T, w, lengths=(24, 36, 48, 72, 96),
                                    color=sp.color, density=sp.density))

    side_note = (f"Notch {fmt_in(T)} wide x {fmt_in(lap)} deep from the top at both joints. "
                 "Cut both rails taped together so the notches match.")
    for tag, x in zip(("left", "right"), xs):
        d.add(Part("Side rail", (x, 0, 0), (T, side_len, S), keys["side"], tag=tag, grain="y",
                   features=[{"type": "notch", "at": [OH, OH + T + inner_length], "w": T, "depth": lap, "edge": "top"}],
                   notes=side_note))
    under = {"type": "notch", "at": [OH, OH + rail_spacing - T], "w": T, "depth": lap, "edge": "bottom"}
    cross_note = f"Notch {fmt_in(T)} wide x {fmt_in(lap)} deep from the bottom at both joints."
    d.add(Part("Front lip", (0, ys[0], 0), (cross_len, T, lip_height), keys["lip"], grain="x",
               features=[dict(under)], notes=cross_note))
    d.add(Part("Back stop", (0, ys[1], 0), (cross_len, T, stop_height), keys["stop"], grain="x",
               features=[dict(under)], notes=cross_note))
    d.height_marks = [(S, "rails"), (lip_height, "lip"), (stop_height, "stop")]

    d.add_hardware("Wood glue (PVA)", 1, "A thin coat on the cheeks of each lap")
    d.add_hardware("Cork or felt pads, 1/2\"", 8, "Under the ends, to protect the table")

    d.add_tool("Tape measure, combination square, marking gauge, marking knife or sharp pencil", "Layout")
    d.add_tool("Miter saw or handsaw", "Cutting the sticks to length")
    d.add_tool(f"Circular saw or table saw with the blade set to {fmt_in(lap)} deep, or a handsaw",
               "Lap notches: several kerfs, then clean out")
    d.add_tool("3/4\" chisel and mallet", "Clearing and flattening the notches")
    d.add_tool("4 small clamps", "Glue-up")
    d.add_tool("Sanding block; 1/16\" roundover or a few strokes of sandpaper", "Easing the edges so jackets don't scuff")

    d.steps = [
        f"**Cut the sticks:** two side rails at {fmt_in(side_len)} from {keys['side']}, the front lip at "
        f"{fmt_in(cross_len)} from {keys['lip']}, and the back stop at {fmt_in(cross_len)} from {keys['stop']}.",
        f"**Lay out the laps.** Tape the two side rails together and mark both notches across them at once: "
        f"{fmt_in(OH)} from each end, {fmt_in(T)} wide. Mark the lip and stop the same way, {fmt_in(OH)} from each "
        f"end. Set a marking gauge to {fmt_in(lap)} (half the rail height) and mark the depth on both faces: the "
        "rails are notched from the top, the lip and stop from the bottom.",
        "**Cut the notches.** Saw the two walls of each notch to the depth line, add a few kerfs between them, "
        "then knock the waste out and pare the bottom flat with the chisel. Aim for a snug push fit: test each "
        "joint and pare a little at a time.",
        f"**Dry-fit** all four joints on a flat surface. Every piece should sit flat on the table, with the lip "
        f"standing {fmt_in(lip_height - S)} and the stop {fmt_in(stop_height - S)} above the rails.",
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
        f"stop ({fmt_in(stop_height - S)} above the rails).",
        "With only a few records in it, the front ones lean further back. That's fine; a shorter inner_length "
        "suits a smaller collection.",
        "Cross-laps hold up well with glue alone: the joint has plenty of side-grain glue surface "
        "and the pieces lock each other in two directions.",
    ]
    return d
