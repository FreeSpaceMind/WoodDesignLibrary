"""Sawbench: a low, knock-down bench to kneel on while hand-sawing, from home-center 2x lumber.

Knee height, so you can hold a board down with a knee and saw with both hands on the saw. A 2x8 top on
two A-frames of splayed 2x4 legs, with a 2x4 stretcher between them. The frames bolt to cleats under the
top and the stretcher to the frames, all with plastic knobs, so it comes apart without tools into a top,
two flat frames and a stretcher. No sheet goods to cut. Make two and lay 2x4s across them, and it's a
station for cutting plywood: both sides of every cut supported, so nothing sags onto the saw or breaks
off at the end.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Shop"

PARAMS = {
    "height": 21.0,      # to the top: about knee height (21" suits someone 6' tall)
    "length": 30.0,      # the top
    "spread": 18.0,      # the legs' footprint across, at the floor
    "pair": False,       # two benches, shown set up with 2x4s as a plywood-cutting station
    "species": "Douglas fir",
}

VARIANTS = {
    "default": ("One sawbench, 21\" high", {}),
    "pair": ("A pair, set up for cutting plywood", {"pair": True}),
}

TH = 1.5           # 2x stock
W8, W4 = 7.25, 3.5  # 2x8 and 2x4 / 1x4 widths
T1 = 0.75          # 1x4
INSET = 3.0        # frames in from the ends of the top: room for clamps, and to saw past the end
RAIL_Z = 6.0       # lower rail bottom above the floor; the stretcher lines up with it
KNOB_D, KNOB_T = 1.5, 0.6
GAP_PAIR = 30.0    # between the two benches, centre to centre, as a cutting station


def _splay(spread, leg_h):
    """Leg angle from vertical so the two legs' tops just meet at the centre."""
    lo, hi = 0.0, math.radians(30)
    for _ in range(60):
        a = (lo + hi) / 2
        if spread / 2 - W4 / math.cos(a) - leg_h * math.tan(a) > 0:
            lo = a
        else:
            hi = a
    return lo


def build(height, length, spread, pair, species):
    sp = wood(species)
    H, L, S = height, length, spread
    if not 16 <= H <= 26:
        raise ValueError("height 16\" to 26\": about knee height")
    if not 24 <= L <= 40:
        raise ValueError("length 24\" to 40\"")
    leg_h = H - TH
    a = _splay(S, leg_h)
    deg = math.degrees(a)
    if not 8 <= deg <= 20:
        raise ValueError(f"spread {fmt_in(S)} gives a {deg:.0f} deg splay: keep it 8 to 20 deg")
    ta, ca = math.tan(a), math.cos(a)
    long_pt = (W4 * math.sin(a) + leg_h) / ca      # leg length, long point to long point
    top_span = 2 * (S / 2 - leg_h * ta)            # across both legs' tops
    rail_half = S / 2 - RAIL_Z * ta                # half the lower rail's length, at its bottom edge
    span = L - 2 * INSET - 2 * TH - 2 * T1         # stretcher, between the lower rails
    cleat_l = W8 - 1.0
    n = 2 if pair else 1
    cy = W8 / 2

    d = Design(
        title="Sawbench",
        description=(f"{'A pair of' if pair else 'A'} {fmt_in(H)}-high knock-down sawbench{'es' if pair else ''}: "
                     f"a 2x8 top on splayed 2x4 legs, all home-center lumber. Knobs instead of glue at the frames, "
                     "so it stores flat."),
        species=sp.name, stain="Clear",
        params=dict(height=fmt_in(H), top=f"2x8, {fmt_in(L)} long", spread=fmt_in(S), splay=f"{deg:.0f} deg",
                    benches=n, stores=f"top, two {fmt_in(S)} frames and a stretcher"),
    )
    board = lambda key, t, w, lengths, note=None: d.add_material(Material(
        key, f"{key} {sp.name}", "board", t, w, lengths=lengths, color=sp.color, density=sp.density, notes=note))
    board("2x8", TH, W8, (96,), "Pick a straight, dry board with no knots near the ends; one 8' board makes three tops")
    board("2x4", TH, W4, (96,), "Straight ones: sight down each board at the store")
    board("1x4", T1, W4, (48, 96))
    d.add_material(Material("knob", "Plastic star knob, 1/4\"-20", "purchased", color="#222222", weight=0.05,
                            notes="Per bench: four with threaded holes (on the carriage bolts), two with a 2\" "
                                  "threaded stud (into the stretcher's cross dowels)"))

    # x along the bench, y across, z up. Each A-frame stands in the y-z plane: two legs leaning in until
    # their tops meet, a 2x4 top rail and a 1x4 lower rail on the inside face. The legs are cut at the
    # same angle at both ends (parallel), so they stand flat and sit flat under the top.
    for b in range(n):
        oy = b * GAP_PAIR
        c = oy + cy
        k = f"{b + 1}, " if pair else ""
        grp = dict(group=f"bench {b + 1}" if pair else "frame")
        d.add(Part("Top", (0, oy, leg_h), (L, W8, TH), "2x8", tag=k.rstrip(", "), grain="x",
                   notes="Saw past its ends or sides, not into the middle.", **grp))
        for end, x, inward in (("left", INSET, 1), ("right", L - INSET - TH, -1)):
            kk = f"{k}{end}"
            # Legs: a parallelogram (both ends at the splay angle), leaned in about its outer foot.
            for sgn in (1, -1):     # +y leg, -y leg
                yfoot = c + sgn * S / 2
                # All four legs are the same piece; the front ones are turned over (180 deg about z first).
                prof = [(W4 * ta, 0), (long_pt, 0), (leg_h / ca, W4), (0, W4)]
                if sgn > 0:
                    org, rot = (x, yfoot - W4, 0), [("x", deg)]
                else:
                    org, rot = (x - TH, yfoot - W4, 0), [("z", 180), ("x", -deg)]
                d.add(Part("Leg", org, (TH, W4, long_pt), "2x4", tag=f"{kk}, {'back' if sgn > 0 else 'front'}",
                           grain="z", thick="x", shape="prism", profile=prof, rotate=rot,
                           pivot=(x, yfoot, 0),
                           notes=f"Both ends cut at {deg:.1f} deg, parallel; {fmt_in(long_pt)} long point to long "
                                 "point.", **grp))
            xr = x + TH if inward > 0 else x - TH
            d.add(Part("Top rail", (xr, c - top_span / 2, leg_h - W4), (TH, top_span, W4), "2x4", tag=kk, grain="y",
                       notes="Glued and screwed to the inside of both legs, flush with their tops.", **grp))
            xl = x + TH if inward > 0 else x - T1
            dt = W4 * ta
            d.add(Part("Lower rail", (xl, c - rail_half, RAIL_Z), (T1, 2 * rail_half, W4), "1x4", tag=kk, grain="y",
                       thick="x", shape="prism", profile=[(0, 0), (2 * rail_half, 0), (2 * rail_half - dt, W4), (dt, W4)],
                       notes=f"Ends cut at {deg:.1f} deg, flush with the legs' outside edges. Glued and screwed to "
                             "the inside of both legs.", **grp))
            xc = xr + TH if inward > 0 else xr - TH
            d.add(Part("Cleat", (xc, c - cleat_l / 2, leg_h - W4), (TH, cleat_l, W4), "2x4", tag=kk, grain="y",
                       notes="Screwed under the top, tight against the frame's top rail; the frame bolts to it.",
                       **grp))
            # Knobs: two on the cleat (carriage bolts through leg, top rail and cleat), one on the lower rail's
            # outside face, between the legs (its stud into the stretcher's cross dowel).
            xk = xc + TH if inward > 0 else xc - KNOB_T
            for dy in (-1.5, 1.5):
                d.add(Part("Knob", (xk, c + dy - KNOB_D / 2, leg_h - W4 / 2 - KNOB_D / 2), (KNOB_T, KNOB_D, KNOB_D),
                           "knob", tag=f"{kk}, cleat", shape="cylinder", grain="x", group="knobs"))
            xs = xl - KNOB_T if inward > 0 else xl + T1
            d.add(Part("Knob", (xs, c - KNOB_D / 2, RAIL_Z + W4 / 2 - KNOB_D / 2), (KNOB_T, KNOB_D, KNOB_D), "knob",
                       tag=f"{kk}, stretcher", shape="cylinder", grain="x", group="knobs"))
        d.add(Part("Stretcher", (INSET + TH + T1, c - TH / 2, RAIL_Z), (span, TH, W4), "2x4", tag=k.rstrip(", "),
                   grain="x", notes="On edge, centred. A cross dowel in each end takes the knob's stud.", **grp))

    for b in range(n):
        k = f"{b + 1}, " if pair else ""
        d.screws(f"Top/{b + 1}" if pair else "Top", f"Cleat/{k}*", n=2, length=3.0)

    d.add_hardware("1/4\"-20 x 5-1/2\" carriage bolts with washers", 4 * n, "Through leg, top rail and cleat")
    d.add_hardware("1/4\"-20 cross dowels (barrel nuts), 10 mm", 2 * n, "In the stretcher ends")
    d.add_hardware("#9 x 2-1/2\" construction screws", 8 * n, "Rails to legs, two per joint")
    d.add_hardware("Wood glue (PVA)", 1, "Rails to legs")
    d.add_tool("Ryoba or other handsaw, and the saw guide", "All the cuts")
    d.add_tool("Sliding bevel, or a speed square", f"Marking the {deg:.0f} deg leg cuts")
    d.add_tool("Drill: 1/4\" and 10 mm bits, countersink", "Bolt and cross-dowel holes; screws")
    d.add_tool("Clamps, 2 or more", "Holding a frame while you screw it, and a frame to its cleat to drill")

    k1 = "1, " if pair else ""
    t1 = "Top/1" if pair else "Top"
    s1 = "Stretcher/1" if pair else "Stretcher"
    rep = " Double everything for the second bench." if pair else ""
    d.phase("Cut")
    d.step(f"**Cut the square parts:** the top {fmt_in(L)} from the 2x8; from 2x4s two top rails {fmt_in(top_span)}, "
           f"two cleats {fmt_in(cleat_l)} and the stretcher {fmt_in(span)}.{rep}",
           focus=[t1, f"Top rail/{k1}left", f"Cleat/{k1}left", s1], marks=False)
    d.step(f"**Cut the legs.** Set a sliding bevel to {deg:.1f} deg from square (or use the speed square's degree "
           f"scale). Cut one end of a 2x4 at that angle, measure {fmt_in(long_pt)} along the long edge, and cut the "
           "other end parallel to the first. Use it as the pattern for the other three. Cut the two 1x4 lower rails "
           f"{fmt_in(2 * rail_half)} long on their long edge, ends angled inward the same way.",
           focus=[f"Leg/{k1}left, back", f"Lower rail/{k1}left"], marks=False)
    d.phase("Frames")
    d.step(f"**Build each A-frame flat on the floor.** Lay two legs with their tops touching and their feet "
           f"{fmt_in(S)} apart outside to outside. Glue and screw the top rail across them, flush with the tops, "
           f"then the lower rail with its bottom edge {fmt_in(RAIL_Z)} up, flush with the legs' outside edges.",
           add=[f"Leg/{k1}left*", f"Top rail/{k1}left", f"Lower rail/{k1}left"],
           hardware=[("Construction screws, 2-1/2\"", 8), ("Wood glue", 1)])
    d.step(f"**Screw the cleats under the top,** {fmt_in(INSET + TH + TH)} in from each end so a frame's top rail "
           "fits snugly outside each. Square across the top, two 3\" screws down through the top into each, "
           "countersunk well below the surface.", add=[t1, f"Cleat/{k1}*"], view="under")
    d.phase("Drill and assemble")
    d.step("**Drill for the bolts.** Clamp each frame against its cleat, legs tight under the top, and drill two 1/4\" "
           "holes 3\" apart, centred, through leg, top rail and cleat. Drill a 1/4\" hole through each lower rail "
           f"at its centre, {fmt_in(RAIL_Z + W4 / 2)} up, for the stretcher.", picture=False)
    d.step("**Cross dowels in the stretcher.** Drill 1/4\" into the centre of each end, 1-1/2\" deep, then a 10 mm "
           "hole down through the top edge 1\" from the end to meet it. Check the knob's stud reaches the cross "
           "dowel through the rail.", focus=[s1], hardware=[("Cross dowels", 2)])
    d.step("**Assemble:** carriage bolts through the legs from outside, knobs inside the cleats; then the stretcher "
           "between the lower rails, knobs on the studs from outside. Snug, not cranked.",
           add=[f"Leg/{k1}*", f"Top rail/{k1}*", f"Lower rail/{k1}*", s1, f"Knob/{k1}*"],
           hardware=[("Carriage bolts", 4), ("Knobs", 6)])
    d.step("**Ease the edges and finish** with a coat of oil or wax, or leave it bare: it's a work surface."
           + (" Then make the second bench the same way." if pair else ""), picture=False)

    if pair:
        # As a plywood-cutting station: three 2x4s across both benches, a half sheet on them.
        d.add_material(Material("2x4p", "2x4 (8')", "prop", color="#d8c49a"))
        d.add_material(Material("sheet", "Your plywood sheet", "prop", color="#e6cfa0"))
        y_span = GAP_PAIR + W8 + 12.0
        y0 = -6.0
        for tag, x in (("left", L / 2 - 14.0), ("middle", L / 2 - 0.75), ("right", L / 2 + 12.5)):
            d.prop(Part("2x4", (x, y0, H), (TH, y_span, W4), "2x4p", tag=tag, grain="y", group="cutting station"))
        d.prop(Part("Plywood sheet", (L / 2 - 24.0, y0 + 1.0, H + W4), (48.0, y_span - 2.0, 0.75), "sheet", grain="x",
                    group="cutting station"))
        d.step("**Cutting plywood:** set the benches about 30\" apart, lay three 2x4s across them, one each side of the "
               "cut line and one beyond, and the sheet on top. Clamp a straight batten along the line and saw against "
               "it; both pieces stay supported to the end of the cut.", props=True)

    d.height_marks = [(H, "top")]
    d.notes = [
        f"Height: {fmt_in(H)}, about knee height for someone 6' tall. Lower is easier to kneel on, higher easier on "
        "the back: change `height`.",
        "Stores flat: undo six knobs and it's a top (with its cleats), two A-frames and a stretcher.",
        "Saw past the ends or sides of the top, or into the 2x4s, not into the middle: the top screws are near "
        "the ends, over the cleats.",
        "Construction lumber is often still damp: let it sit in the shop a week or two before you cut it, and check "
        "it's still straight.",
    ]
    return d


def details(design):
    return []
