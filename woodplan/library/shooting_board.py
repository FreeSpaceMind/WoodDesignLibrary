"""Shooting board: a hand-plane jig with 90 and 45 deg fences for truing ends and miters.

A plywood bed sits on a wider base; the step between them is the runway for a hand plane lying on its
side. The work lies on the bed against a fence with its end just over the edge, and the plane shaves
it dead square, or at exactly 45 deg against the second fence. That's how miters that don't quite
close (the picture frame's) get fixed: a few thousandths at a time. A cleat underneath hooks the bench.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import plywood_for, species as wood

CATEGORY = "Jigs"

PARAMS = {
    "length": 18.0,        # along the runway: the plane's travel
    "bed_width": 9.5,      # where the work lies
    "runway": 4.0,         # for the plane on its side
    "species": "Hard maple",   # the square fence and cleat: hard and stable
}

VARIANTS = {
    "default": ("18\", for frames and small boxes", {}),
    "long": ("24\", for a longer plane", {"length": 24.0, "bed_width": 11.0}),
}

T = 0.75
W3, LEG = 2.5, 5.5


def build(length, bed_width, runway, species):
    sp, ply = wood(species), plywood_for("birch")
    L, B, R = length, bed_width, runway
    if not 14 <= L <= 30:
        raise ValueError("length 14\" to 30\"")
    if not 6 <= B <= 14:
        raise ValueError("bed width 6\" to 14\"")
    if not 3 <= R <= 6:
        raise ValueError("runway 3\" to 6\": wider than the plane is thick, narrow enough to keep it on track")
    BW = B + R
    leg = LEG                                      # the 45 deg fence: a plywood right triangle
    y45 = L / 2 - leg / 2 - 1                      # where its face meets the shooting edge
    if y45 + leg > L - W3 - 2.5:
        raise ValueError("too short for both fences: lengthen it")

    d = Design(
        title="Shooting Board",
        description=(f"{fmt_in(L)} shooting board with a 90 deg {sp.name.lower()} fence and a 45 deg plywood one, for "
                     "truing board ends and picture-frame miters with a hand plane."),
        species=sp.name, stain="Clear",
        params=dict(size=f"{fmt_in(BW)} x {fmt_in(L)}", bed=f"{fmt_in(B)} wide", runway=f"{fmt_in(R)} wide",
                    fences=f"90 deg {sp.name}, 45 deg plywood"),
    )
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}", "sheet", T, sheet=(24, 24),
                            color=ply.color, density=ply.density))
    d.add_material(Material("1x3", f"1x3 {sp.name} S4S", "board", T, W3, lengths=(48,),
                            color=sp.color, density=sp.density))

    # x across (the bed on the left, the runway on the right, for a right-handed planer), y away from
    # you (the plane's travel), z up. The shooting edge is the bed's right edge, x = B.
    d.add(
        Part("Base", (0, 0, 0), (BW, L, T), "ply", grain="y"),
        Part("Bed", (0, 0, T), (B, L, T), "ply", grain="y",
             notes="Right-hand edge is the shooting edge: use a factory edge, dead straight"),
        Part("Cleat", (0, 0, -T), (BW, W3, T), "1x3", grain="x",
             notes="Under the front edge: hooks over the front of the bench"),
        Part("Fence 90", (0, L - W3, 2 * T), (B, W3, T), "1x3", grain="x",
             notes="Square to the shooting edge; its end gets planed flush on the first stroke"),
        Part("Fence 45", (B - leg, y45, 2 * T), (leg, leg, T), "ply", grain="x", thick="z", shape="prism",
             profile=[(leg, 0), (leg, leg), (0, leg)],
             notes=f"Right triangle, {fmt_in(leg)} legs, from the plywood offcut; the long side is the fence, at 45 deg"),
    )
    d.height_marks = [(2 * T, "bed")]

    # In use: a frame rail (1x2, 10" long) against the 45 deg fence, its end at the shooting edge, and a
    # jack plane on its side on the runway, sole against the bed's edge, part way through a stroke.
    fw = wood("Walnut")
    d.add_material(Material("work", "Your workpiece", "prop", color=fw.color, density=fw.density))
    d.add_material(Material("plane", "Hand plane, cast iron", "prop", color="#4a5560"))
    d.add_material(Material("tote", "Plane handle", "prop", color="#8a4b2b"))
    r, wl, ww = 2 ** -0.5, 10.0, 1.5                 # rail: along the fence face from the shooting edge
    corners = [(B, y45 - ww / r), (B, y45), (B - wl * r, y45 + wl * r), (B - (wl + ww) * r, y45 + (wl - ww) * r)]
    x0, y0 = min(x for x, _ in corners), min(y for _, y in corners)
    pw, ph = 2.25, 2.375                             # plane body: height lies along x, sole width along z
    py0 = 1.0
    d.prop(
        Part("Workpiece", (x0, y0, 2 * T), (B - x0, max(y for _, y in corners) - y0, T), "work", grain="x",
             thick="z", shape="prism", profile=[(x - x0, y - y0) for x, y in corners], group="in use"),
        Part("Hand plane", (B, py0, T), (pw, 14, ph), "plane", grain="y", group="in use",
             notes="On its side: sole against the bed's edge"),
        Part("Hand plane", (B + pw, py0 + 1, T + 0.6), (1.75, 3.25, 0.75), "tote", tag="tote", grain="y",
             group="in use"),
        Part("Hand plane", (B + pw, py0 + 11.2, T + ph / 2 - 0.8), (1.5, 1.6, 1.6), "tote", tag="knob",
             grain="x", shape="cylinder", group="in use"),
    )

    d.add_hardware("#8 x 1-1/4\" flat-head wood screws", 14, "Bed to base 6, cleat 3, fences 5")
    d.add_hardware("Wood glue (PVA)", 1, "Bed to base and cleat only; the fences are screwed so they can be trued")
    d.add_hardware("Paste wax", 1, "On the runway and the plane's side")

    d.add_tool("Table saw or circular saw with a straightedge guide", "Cutting the plywood")
    d.add_tool("Miter saw", "Cutting the fence triangle and the 1x3")
    d.add_tool("Combination square, 45 deg miter square or speed square", "Setting the fences; check the square first")
    d.add_tool("Drill/driver with a countersink bit", "Screws from underneath")
    d.add_tool("Hand plane with its sides square to the sole: a No. 5 jack, a low-angle jack or a block plane",
               "Using it; a heavy plane cuts steadier")
    d.add_tool("4 clamps", "Bed to base glue-up")

    d.phase("Cut the parts")
    d.step(f"**Cut the base** {fmt_in(BW)} x {fmt_in(L)} **and the bed** {fmt_in(B)} x {fmt_in(L)} from 3/4\" plywood. "
           "Keep a factory edge along one long side of the bed: that's the shooting edge, and everything is set "
           "from it.", focus=["Base", "Bed"], marks=False)
    d.step(f"**Cut the cleat and fences.** Cleat {fmt_in(BW)} and square fence {fmt_in(B)} from the 1x3, and a "
           f"right triangle with {fmt_in(leg)} legs from the plywood offcut: cut a {fmt_in(leg)} square, then cut "
           "it corner to corner. Check the fence edges are straight: they register the work.",
           focus=["Cleat", "Fence 90", "Fence 45"], marks=False)
    d.phase("Assemble")
    d.step(f"**Glue the bed onto the base,** flush at the left, front and back, which leaves a {fmt_in(R)} runway on "
           "the right. Clamp it flat, then screw up through the base, keeping the screws an inch back from the "
           "shooting edge.", add=["Base", "Bed"], explode=(0, 0, 3),
           hardware=[("#8 x 1-1/4\" flat-head wood screws", 6), ("Wood glue", 1)])
    d.step("**Glue and screw the cleat** under the front edge, flush with the front, so it hooks over the bench.",
           add=["Cleat"], explode=(0, 0, -3), view="under",
           hardware=[("#8 x 1-1/4\" flat-head wood screws", 3), ("Wood glue", 1)])
    d.step("**Fit the square fence.** One screw near the shooting edge first, then set the fence square to the "
           "edge with the combination square and drive two more. Screws only, no glue, so it can be trued later. "
           "Let its end overhang the edge: the plane trims it flush on the first stroke, and that end then shows "
           "exactly where the plane cuts.", add=["Fence 90"], explode=(0, 0, 3),
           hardware=[("#8 x 1-1/4\" flat-head wood screws", 3)])
    d.step("**Fit the 45 deg fence** the same way: long side toward you, its corner at the shooting edge, set at "
           "45 deg to the edge with the miter square, then two screws.", add=["Fence 45"], explode=(0, 0, 3),
           hardware=[("#8 x 1-1/4\" flat-head wood screws", 2)])
    d.phase("True it and use it")
    d.step("**Test the fences.** Shoot the ends of a scrap and check it with the square. For the 45, shoot four "
           "short miters and dry-fit them into a frame: any gap tells you which way the fence is off, and a "
           "paper shim behind one end of it, or reseating a screw, fixes it. Wax the runway.",
           picture=False, hardware=[("Paste wax", 1)])
    d.step("**To shoot:** plane on its side on the runway, sole against the bed's edge, blade set fine. Hold the "
           "work against the fence with its end just past the edge, push the plane along with your right hand "
           "and stop when it stops cutting. Flip the work face-down for the opposite miter.", props=True)
    d.notes = [
        "A miter that's off by half a degree leaves a gap you can see on every corner of a frame. The shooting "
        "board fixes that after the saw: take the same few strokes off each piece of a pair so they stay equal.",
        "The runway wears as the plane rubs it. When the shooting edge gets rounded, plane or sand a fresh "
        "edge on the bed; the fences can be reset with their screws.",
        "Left-handed: build it mirrored, with the runway on the left.",
    ]
    return d
