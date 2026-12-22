"""Sawbench: a low, knock-down plywood bench to kneel on while hand-sawing, that stores flat.

Knee height, so you can hold a board down with a knee and saw with both hands on the saw. A doubled
3/4" plywood top, two splayed panel legs and a stretcher. The legs bolt to cleats under the top and
the stretcher to the legs, all with plastic knobs, so it comes apart without tools into a bundle
about 4" thick. Make two and lay 2x4s across them, and it's a station for cutting plywood: both sides
of every cut supported, so nothing sags onto the saw or breaks off at the end.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import plywood_for

PARAMS = {
    "height": 21.0,      # to the top: about knee height (21" suits someone 6' tall)
    "length": 30.0,
    "width": 8.0,        # the top
    "spread": 18.0,      # the legs' footprint across, at the floor
    "pair": False,       # two benches, shown set up with 2x4s as a plywood-cutting station
    "species": "Birch",
}

VARIANTS = {
    "default": ("One sawbench, 21\" high", {}),
    "pair": ("A pair, set up for cutting plywood", {"pair": True}),
}

T = 0.75
CLEAT_H = 3.0      # cleat height under the top (the legs bolt to them)
STR_H = 4.0        # stretcher height (on edge)
STR_Z = 6.0        # stretcher bottom above the floor
INSET = 4.0        # legs in from the ends of the top: room for clamps
KNOB_D, KNOB_T = 1.5, 0.6
GAP_PAIR = 30.0    # between the two benches, centre to centre, as a cutting station


def build(height, length, width, spread, pair, species):
    ply = plywood_for(species)
    H, L, W, S = height, length, width, spread
    if not 16 <= H <= 26:
        raise ValueError("height 16\" to 26\": about knee height")
    if not 24 <= L <= 40:
        raise ValueError("length 24\" to 40\"")
    if not 6 <= W <= 12:
        raise ValueError("width 6\" to 12\"")
    if not W + 6 <= S <= 2 * H:
        raise ValueError(f"spread {fmt_in(W + 6)} to {fmt_in(2 * H)}: wide enough to be steady sideways")
    leg_h = H - 2 * T
    top_w = W - 1.0                         # the legs' top edge, under the top with 1/2" each side
    notch = (S - 8.0) / 2                   # foot cut-out: 4" feet at each corner
    span = L - 2 * INSET - 2 * T            # between the legs
    n = 2 if pair else 1

    d = Design(
        title="Sawbench",
        description=(f"{'A pair of' if pair else 'A'} {fmt_in(H)}-high knock-down sawbench{'es' if pair else ''}, "
                     f"{fmt_in(L)} x {fmt_in(W)} on top, from 3/4\" plywood. Knobs instead of glue at the legs, so "
                     "it stores flat."),
        species=ply.name, stain="Clear",
        params=dict(height=fmt_in(H), top=f"{fmt_in(L)} x {fmt_in(W)}, doubled", spread=fmt_in(S),
                    benches=n, stores=f"about {fmt_in(L)} x {fmt_in(S)} x 4\" flat"),
    )
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}", "sheet", T, sheet=(48, 48),
                            color=ply.color, density=ply.density, notes="A 4' x 4' half sheet"))
    d.add_material(Material("knob", "Plastic star knob, 1/4\"-20", "purchased", color="#222222", weight=0.05,
                            notes="Four with threaded holes (for the carriage bolts), two with a 2-1/2\" threaded "
                                  "stud (into the stretcher's cross dowels) per bench"))

    cy = W / 2
    # The foot cut-out is part of the outline (2-1/2" high, angled sides), so it stands on four feet.
    leg_prof = [(0, 0), (0, notch), (2.5, notch + 1.5), (2.5, S - notch - 1.5), (0, S - notch), (0, S),
                (leg_h, (S + top_w) / 2), (leg_h, (S - top_w) / 2)]
    for b in range(n):
        oy = b * GAP_PAIR
        k = f"{b + 1}, " if pair else ""
        grp = dict(group=f"bench {b + 1}" if pair else "frame")
        for layer, z in (("lower", H - 2 * T), ("upper", H - T)):
            d.add(Part("Top", (0, oy, z), (L, W, T), "ply", tag=k + layer, grain="x",
                       notes="Two layers glued face to face; the upper one gets sawn into over the years.", **grp))
        for side, x in (("left", INSET), ("right", L - INSET - T)):
            d.add(Part("Leg", (x, oy + cy - S / 2, 0), (T, S, leg_h), "ply", tag=k + side, grain="z", thick="x",
                       shape="prism", profile=leg_prof,
                       notes=f"Splayed sides; the top edge sits against the underside of the top. Foot cut-out "
                             f"{fmt_in(S - 2 * notch)} wide x 2-1/2\" high, so it stands on four feet.", **grp))
            cx = x + T if side == "left" else x - 2 * T
            for layer, dx in (("outer", 0.0), ("inner", T)):
                xx = cx + dx if side == "left" else cx + T - dx
                d.add(Part("Cleat", (xx, oy + cy - top_w / 2, H - 2 * T - CLEAT_H), (T, top_w, CLEAT_H), "ply",
                           tag=f"{k}{side}, {layer}", grain="y",
                           notes="Two layers glued together, then glued and screwed under the top, tight against "
                                 "the leg's inside face.", **grp))
        d.add(Part("Stretcher", (INSET + T, oy + cy - T / 2, STR_Z), (span, T, STR_H), "ply", tag=k.rstrip(", "),
                   grain="x", notes="On edge, centred. A cross dowel in each end takes the knob's stud.", **grp))
        # Knobs: two per leg on the cleat side (carriage bolts through leg and cleats), one outside each leg
        # (stud into the stretcher).
        for side, x in (("left", INSET), ("right", L - INSET - T)):
            inner = x + T + 2 * T if side == "left" else x - 2 * T - KNOB_T
            outer = x - KNOB_T if side == "left" else x + T
            for dy in (-top_w / 4, top_w / 4):
                d.add(Part("Knob", (inner, oy + cy + dy - KNOB_D / 2, H - 2 * T - CLEAT_H / 2 - KNOB_D / 2),
                           (KNOB_T, KNOB_D, KNOB_D), "knob", tag=f"{k}{side}, cleat", shape="cylinder", grain="x",
                           group="knobs"))
            d.add(Part("Knob", (outer, oy + cy - KNOB_D / 2, STR_Z + STR_H / 2 - KNOB_D / 2), (KNOB_T, KNOB_D, KNOB_D),
                       "knob", tag=f"{k}{side}, stretcher", shape="cylinder", grain="x", group="knobs"))

    for b in range(n):
        k = f"{b + 1}, " if pair else ""
        d.glue(f"Top/{k}upper", f"Top/{k}lower")
        d.glue(f"Cleat/{k}*outer", f"Cleat/{k}*inner")
        d.screws(f"Top/{k}lower", f"Cleat/{k}*outer", n=2, length=1.25)

    d.add_hardware("1/4\"-20 x 2-1/2\" carriage bolts with washers", 4 * n, "Legs to the cleats, two per leg")
    d.add_hardware("1/4\"-20 cross dowels (barrel nuts), 10 mm", 2 * n, "In the stretcher ends")
    d.add_hardware("#8 x 1-1/4\" wood screws", 8 * n, "Cleats to the lower top layer, before the upper layer goes on")
    d.add_hardware("Wood glue (PVA)", 1)
    d.add_tool("Ryoba or other handsaw, with a guide batten", "Cutting the plywood (or have the store rip it)")
    d.add_tool("Jigsaw or coping saw", "The foot cut-outs; or a handsaw and chisel")
    d.add_tool("Drill, 1/4\" and 10 mm bits; doweling jig or square block", "Bolt holes; the cross-dowel holes")
    d.add_tool("Clamps, 4 or more", "Laminating the top and cleats")
    d.add_tool("Router with a 1/8\" roundover bit", "Easing the top edges", optional=True)

    k1 = "1, " if pair else ""
    rep = " Make both benches' parts together." if pair else ""
    d.phase("Cut")
    d.step(f"**Cut the parts:** two tops {fmt_in(L)} x {fmt_in(W)}, two legs {fmt_in(S)} wide x {fmt_in(leg_h)} high, "
           f"four cleats {fmt_in(top_w)} x {fmt_in(CLEAT_H)} and a stretcher {fmt_in(span)} x {fmt_in(STR_H)}.{rep}",
           focus=[f"Top/{k1}upper", f"Leg/{k1}left", f"Cleat/{k1}left, outer", f"Stretcher/{k1.rstrip(', ')}" if pair
                  else "Stretcher"], marks=False)
    d.step(f"**Taper the legs.** Mark the top edge {fmt_in(top_w)} wide, centred, and draw lines to the bottom "
           "corners. Saw both legs clamped together, then mark and cut the foot cut-out: two angled saw cuts and a "
           "straight one, or a jigsaw.", focus=[f"Leg/{k1}left"])
    d.phase("Glue")
    d.step("**Glue the cleats in pairs,** face to face, clamped, edges flush.", focus=[f"Cleat/{k1}left*"],
           as_built=True, hardware=[("Wood glue", 1)])
    d.step(f"**Fix the cleats to the lower top layer,** {fmt_in(INSET + T)} in from each end so a leg fits snugly "
           "against each, square across the top. Glue, and screw down through the layer into each cleat.",
           add=[f"Top/{k1}lower", f"Cleat/{k1}*"], explode=(0, 0, -3), hardware=[("#8 x 1-1/4\" screws", 8)])
    d.step("**Glue the upper layer on,** covering the screws, with plenty of clamps (or screws from below through "
           "the lower layer into it, removed when dry). Flush all round.", add=[f"Top/{k1}upper"], explode=(0, 0, 3),
           hardware=[("Wood glue", 1)])
    d.phase("Drill and assemble")
    d.step(f"**Drill for the knobs.** Hold each leg against its cleats, top edge tight to the top, and drill two "
           f"1/4\" holes through leg and both cleats, {fmt_in(top_w / 2)} apart. Drill a 1/4\" hole through each leg "
           f"for the stretcher, {fmt_in(STR_Z + STR_H / 2)} up and centred.", picture=False)
    d.step("**Cross dowels in the stretcher.** Drill 1/4\" into the centre of each end, 1-1/2\" deep, then a 10 mm "
           "hole across the face 1\" from the end to meet it. Check the knob's stud reaches the cross dowel through "
           "the leg.", focus=[f"Stretcher/{k1.rstrip(', ')}" if pair else "Stretcher"],
           hardware=[("Cross dowels", 2)])
    d.step("**Assemble:** carriage bolts through the legs from outside, knobs on inside the cleats; then the "
           "stretcher between the legs, knobs on the studs from outside. Snug, not cranked.",
           add=[f"Leg/{k1}*", f"Stretcher/{k1.rstrip(', ')}" if pair else "Stretcher", f"Knob/{k1}*"],
           hardware=[("Carriage bolts", 4), ("Knobs", 6)])
    d.step("**Ease the edges and finish** with a coat of oil or wax. Leave the top bare if you like: it's a work "
           "surface." + (" Then make the second bench the same way." if pair else ""), picture=False)

    if pair:
        # As a plywood-cutting station: three 2x4s across both benches, a half sheet on them.
        d.add_material(Material("2x4", "2x4 (8')", "prop", color="#d8c49a"))
        d.add_material(Material("sheet", "Your plywood sheet", "prop", color="#e6cfa0"))
        y_span = GAP_PAIR + W + 12.0
        y0 = -6.0
        for tag, x in (("left", L / 2 - 14.0), ("middle", L / 2 - 0.75), ("right", L / 2 + 12.5)):
            d.prop(Part("2x4", (x, y0, H), (1.5, y_span, 3.5), "2x4", tag=tag, grain="y", group="cutting station"))
        d.prop(Part("Plywood sheet", (L / 2 - 24.0, y0 + 1.0, H + 3.5), (48.0, y_span - 2.0, T), "sheet", grain="x",
                    group="cutting station"))
        d.step("**Cutting plywood:** set the benches about 30\" apart, lay three 2x4s across them, one each side of the "
               "cut line and one beyond, and the sheet on top. Clamp a straight batten along the line and saw against "
               "it; both pieces stay supported to the end of the cut.", props=True)

    d.height_marks = [(H, "top")]
    d.notes = [
        f"Height: {fmt_in(H)}, about knee height for someone 6' tall. Lower is easier to kneel on, higher easier on "
        "the back: change `height`.",
        f"Stores flat: undo six knobs and it's a top, two legs and a stretcher, about {fmt_in(L)} x {fmt_in(S)} x 4\".",
        "Saw past the end or the side of the top, or into the 2x4s, never into the top's centre: the doubled top is "
        "thick, but it's the bench's strength.",
    ]
    return d


def details(design):
    return []
