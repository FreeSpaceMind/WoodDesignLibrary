"""Record stand: minimalist open LP holder, four sticks joined with cross-laps.

Two side rails run front to back and two cross pieces run side to side: a low front lip and a
taller back stop. Each joint is a half-lap (one piece notched from the top, the other from the
bottom), so the frame lies flat and the ends stick out past every joint. Records stand on the
table inside the frame and lean back against the stop. No fasteners; just glue.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

PARAMS = {
    "inner_width": 12.75,   # between the side rails; LP jackets are 12-3/8"
    "inner_length": 7.0,    # between the lip and the back stop; about 50 LPs
    "lip_height": 1.5,      # front lip and side rails (a 1x2)
    "stop_height": 2.5,     # back stop (a 1x3)
    "overhang": 0.75,       # how far every piece runs past the joints
    "species": "Walnut",
}

T = 0.75
RECORD = 0.13   # inches per LP in an outer sleeve


def build(inner_width, inner_length, lip_height, stop_height, overhang, species):
    sp = wood(species)
    if inner_width < 12.75:
        raise ValueError("inner width under 12-3/4\" won't fit LP jackets")
    if stop_height < lip_height:
        raise ValueError("the back stop should be at least as tall as the lip")
    if not 0.5 <= overhang <= 2:
        raise ValueError("overhang 1/2\" to 2\"")
    OH, H = overhang, lip_height
    lap = H / 2                                   # each half of a cross-lap
    side_len = inner_length + 2 * T + 2 * OH
    cross_len = inner_width + 2 * T + 2 * OH
    W = cross_len
    records = int(inner_length / RECORD)
    xs = (OH, OH + T + inner_width)              # side rails
    ys = (OH, OH + T + inner_length)             # lip, back stop

    d = Design(
        title="Record Stand",
        description=(f"Minimal open stand for about {records} LPs: four {sp.name.lower()} sticks joined with "
                     "cross-laps, a low lip at the front and a stop at the back."),
        species=sp.name, stain="Clear",
        params=dict(inner=f"{fmt_in(inner_width)} wide x {fmt_in(inner_length)} deep",
                    capacity=f"about {records} LPs", lip=lip_height, stop=stop_height, species=sp.name),
    )
    lengths = (24, 36, 48, 72, 96)
    d.add_material(Material("1x2", f"1x2 {sp.name} S4S", "board", T, 1.5, lengths=lengths,
                            color=sp.color, density=sp.density))
    stop_key = "1x2" if stop_height <= 1.5 else "1x3" if stop_height <= 2.5 else "1x4"
    if stop_key != "1x2":
        d.add_material(Material(stop_key, f"{stop_key} {sp.name} S4S", "board", T,
                                {"1x3": 2.5, "1x4": 3.5}[stop_key], lengths=lengths,
                                color=sp.color, density=sp.density))

    side_note = (f"Notch {fmt_in(T)} wide x {fmt_in(lap)} deep from the top at both joints. "
                 "Cut both rails taped together so the notches match.")
    for tag, x in zip(("left", "right"), xs):
        d.add(Part("Side rail", (x, 0, 0), (T, side_len, H), "1x2", tag=tag, grain="y",
                   features=[{"type": "notch", "at": [OH, OH + T + inner_length], "w": T, "depth": lap, "edge": "top"}],
                   notes=side_note))
    under = {"type": "notch", "at": [OH, OH + T + inner_width], "w": T, "depth": lap, "edge": "bottom"}
    cross_note = f"Notch {fmt_in(T)} wide x {fmt_in(lap)} deep from the bottom at both joints."
    d.add(Part("Front lip", (0, ys[0], 0), (cross_len, T, H), "1x2", grain="x",
               features=[dict(under)], notes=cross_note))
    d.add(Part("Back stop", (0, ys[1], 0), (cross_len, T, stop_height), stop_key, grain="x",
               features=[dict(under)], notes=cross_note))
    d.height_marks = [(H, "lip"), (stop_height, "stop")]

    d.add_hardware("Wood glue (PVA)", 1, "A thin coat on the cheeks of each lap")
    d.add_hardware("Cork or felt pads, 1/2\"", 8, "Under the ends, to protect the table")

    d.add_tool("Tape measure, combination square, marking knife or sharp pencil", "Layout")
    d.add_tool("Miter saw or handsaw", "Cutting the sticks to length")
    d.add_tool(f"Circular saw or table saw with the blade set to {fmt_in(lap)} deep, or a handsaw", "Lap notches: several kerfs, then clean out")
    d.add_tool("3/4\" chisel and mallet", "Clearing and flattening the notches")
    d.add_tool("4 small clamps", "Glue-up")
    d.add_tool("Sanding block; 1/16\" roundover or a few strokes of sandpaper", "Easing the edges so jackets don't scuff")

    d.steps = [
        f"**Cut the sticks:** two side rails at {fmt_in(side_len)} from 1x2, the front lip at {fmt_in(cross_len)} from 1x2, "
        f"and the back stop at {fmt_in(cross_len)} from {stop_key}.",
        f"**Lay out the laps.** Tape the two side rails together and mark both notches across them at once: "
        f"{fmt_in(OH)} from each end, {fmt_in(T)} wide. Do the same on the lip and stop, {fmt_in(OH)} from each end. "
        "Set a marking gauge to half the 1x2 height and mark the depth on both faces. Side rails are notched "
        "from the top, the lip and stop from the bottom.",
        f"**Cut the notches.** Saw the two walls of each notch to the depth line, add a few kerfs between them, "
        "then knock the waste out and pare the bottom flat with the chisel. Aim for a snug push fit: test each "
        "joint and pare a little at a time.",
        "**Dry-fit** all four joints on a flat surface. All four pieces should sit flat on the table with "
        "the top of the lip flush with the side rails.",
        "**Sand to 180**, ease every edge, especially the lip and the top of the stop where records slide.",
        "**Glue-up.** A thin coat of glue on the notch cheeks, push the joints home, check square across the "
        "diagonals and clamp lightly while it dries.",
        "**Finish** with hardwax oil or a wipe-on poly, then add the pads under the ends.",
    ]
    d.notes = [
        f"Holds about {records} records in outer sleeves. They stand on the table inside the frame and lean back; "
        "a nearly empty stand lets the last few lean further. Make inner_length shorter if you keep fewer.",
        "Cross-laps hold up well with glue alone because the joint has a lot of side-grain glue surface "
        "and the pieces lock each other in two directions.",
    ]
    return d
