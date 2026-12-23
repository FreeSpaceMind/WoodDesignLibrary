"""Console table: long narrow table on a 2x2 frame with a 2x10 top, in any length up to about 8'.

All construction lumber from a home center: 2x10 top, 2x4 aprons, 2x2 legs and stretchers.
The aprons and stretchers join the legs with glued loose tenons (cut with a loose-tenon joiner such
as Kreg's or Festool's Domino); the top is held with figure-8 fasteners so it can move with the seasons.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Home"

PARAMS = {
    "length": 72.0,          # top length; the frame follows
    "height": 30.0,
    "end_overhang": 1.0,     # top past the legs at each end
    "side_overhang": 0.5,    # top past the legs front and back
    "stretcher_z": 3.0,      # bottom of the low stretchers above the floor
    "species": "Douglas fir",
}

# Ready-built alternatives shown on the web page ({key: (label, parameter changes)}).
VARIANTS = {
    "48": ("48\" long", {"length": 48.0}),
    "60": ("60\" long", {"length": 60.0}),
    "default": ("72\" long", {}),
    "96": ("96\" long", {"length": 96.0}),
    "pine": ("72\" long, pine", {"species": "Pine"}),
}

TH = 1.5                     # actual thickness of 2x stock
TOP_W, APRON_H, LEG = 9.25, 3.5, 1.5   # 2x10, 2x4, 2x2
# Loose tenons. Check these against your joiner's cutters and tenon stock. In the 1-1/2" legs the
# mortises from the two directions are only INTO_LEG deep, so they don't meet in the middle.
TENON_T, TENON_W, INTO_LEG, INTO_RAIL = 0.25, 1.0, 0.5, 1.0


def build(length, height, end_overhang, side_overhang, stretcher_z, species):
    sp = wood(species)
    L, H, D = length, height, TOP_W
    frame_len = L - 2 * end_overhang
    frame_d = D - 2 * side_overhang
    span = frame_len - 2 * LEG
    if not 36 <= L <= 100:
        raise ValueError("length must be 36\" to 100\": the low stretchers have to come from one 8' 2x2, "
                         "and a longer single span would need a middle leg")
    if stretcher_z + TH > H - TH - APRON_H - 6:
        raise ValueError("stretchers too high")

    d = Design(
        title="Console Table",
        description=(f"{fmt_in(L)} long, {fmt_in(D)} deep console on a 2x2 frame with a solid 2x10 top. "
                     "All home-center construction lumber."),
        species=sp.name, stain="Provincial",
        params=dict(length=L, height=H, depth=f"{fmt_in(D)} (one 2x10)", end_overhang=end_overhang,
                    side_overhang=side_overhang, stretcher_z=stretcher_z, species=sp.name),
    )
    board = lambda key, w, lengths: d.add_material(Material(
        key, f"{key} {sp.name}", "board", TH, w, lengths=lengths, color=sp.color, density=sp.density))
    board("2x10", TOP_W, (96, 120, 144))
    board("2x4", APRON_H, (96, 120))
    board("2x2", LEG, (96,))

    x0, x1 = end_overhang, L - end_overhang
    y0, y1 = side_overhang, D - side_overhang
    leg_h = H - TH
    for tag, x, y in [("front left", x0, y0), ("front right", x1 - LEG, y0),
                      ("back left", x0, y1 - LEG), ("back right", x1 - LEG, y1 - LEG)]:
        d.add(Part("Leg", (x, y, 0), (LEG, LEG, leg_h), "2x2", tag=tag, grain="z"))

    az = leg_h - APRON_H
    end_len = frame_d - 2 * LEG
    apron_note = "Two loose tenons each end."
    d.add(
        Part("Long apron", (x0 + LEG, y0, az), (span, TH, APRON_H), "2x4", tag="front", grain="x", notes=apron_note),
        Part("Long apron", (x0 + LEG, y1 - TH, az), (span, TH, APRON_H), "2x4", tag="back", grain="x", notes=apron_note),
        Part("End apron", (x0, y0 + LEG, az), (TH, end_len, APRON_H), "2x4", tag="left", grain="y", notes=apron_note),
        Part("End apron", (x1 - TH, y0 + LEG, az), (TH, end_len, APRON_H), "2x4", tag="right", grain="y", notes=apron_note),
    )
    st_note = "One loose tenon each end."
    d.add(
        Part("Stretcher", (x0 + LEG, y0, stretcher_z), (span, LEG, LEG), "2x2", tag="front", grain="x", group="stretchers", notes=st_note),
        Part("Stretcher", (x0 + LEG, y1 - LEG, stretcher_z), (span, LEG, LEG), "2x2", tag="back", grain="x", group="stretchers", notes=st_note),
        Part("End rail", (x0, y0 + LEG, stretcher_z), (LEG, end_len, LEG), "2x2", tag="left", grain="y", group="stretchers", notes=st_note),
        Part("End rail", (x1 - LEG, y0 + LEG, stretcher_z), (LEG, end_len, LEG), "2x2", tag="right", grain="y", group="stretchers", notes=st_note),
    )
    d.add(Part("Top", (0, 0, leg_h), (L, D, TH), "2x10", grain="x", group="top",
               notes="Pick the straightest, flattest 2x10 you can find; crown up if it has any."))

    d.height_marks = [(stretcher_z + LEG, "stretcher top"), (az, "apron bottom"), (H, "top")]
    d.load_points = [("front edge of the top", (L / 2, 0, H))]

    n_fig8 = 2 * max(2, math.ceil(span / 16)) + 2
    tenon = dict(thick=TENON_T, width=TENON_W, into_b=INTO_LEG, into_a=INTO_RAIL)
    for part, n in (("Long apron", 2), ("End apron", 2), ("Stretcher", 1), ("End rail", 1)):
        d.tenons(part, "Leg", n=n, **tenon)
    n_tenons = sum(1 for j in d.joints if j["kind"] == "tenon")
    tenon_desc = f"Loose tenons, {fmt_in(TENON_T)} x {fmt_in(TENON_W)} x {fmt_in(INTO_LEG + INTO_RAIL)}"
    d.fig8("Long apron", "Top", n=(n_fig8 - 2) // 2)
    d.fig8("End apron", "Top", n=1)
    d.load("Top", 15, "lamps and books")
    d.add_hardware(tenon_desc, n_tenons, "Aprons (2 per end) and stretchers (1 per end). Buy the joiner's tenon stock "
                   "or cut them from strip; the size depends on your cutter")
    d.add_hardware("Figure-8 tabletop fasteners, with screws", n_fig8, "About every 16\" along the long aprons, one per end apron")
    d.add_hardware("Wood glue (PVA)", 1)
    d.add_hardware("Felt pads", 4)

    d.add_tool("Tape measure, combination square, pencil", "Layout")
    d.add_tool("Miter saw with a stop block, or circular saw and speed square", "Crosscuts, with identical lengths for matching parts")
    d.add_tool(f"Loose-tenon joiner (Kreg, Festool Domino or similar) with a {fmt_in(TENON_T)} cutter", "Mortises for the frame joints")
    d.add_tool("Drill and 3/4\" Forstner bit", "Shallow recesses for the figure-8 fasteners")
    d.add_tool("4 bar clamps (24\"+) and 2 long clamps or a strap", "Frame glue-up")
    d.add_tool("Random orbit sander, 80 to 180 grit", "Construction lumber needs more sanding than hardwood")
    d.add_tool("Hand plane", "Flattening the top and removing mill marks", optional=True)

    d.phase("Prepare and cut")
    d.step("**Choose and acclimate the lumber.** Construction lumber is often wet. Pick straight, flat boards with few "
           "knots, and stack them indoors with spacers for 1-2 weeks before cutting. Check the 2x2s especially; if "
           "they're poor, rip straight 2x4s in half instead (table saw).", picture=False)
    d.step(f"**Cut the frame parts** with a stop block: 4 legs at {fmt_in(leg_h)}, long aprons and stretchers at "
           f"{fmt_in(span)}, end aprons and end rails at {fmt_in(end_len)}. Cut the top to {fmt_in(L)}.",
           focus=["Leg/front left", "Long apron/front", "End apron/left", "Stretcher/front", "End rail/left"], marks=False)
    d.step("**Sand all faces to 120 before assembly.** Mill marks and printed grade stamps are much easier to remove now.",
           picture=False)
    d.phase("Joinery")
    d.step(f"**Cut the mortises.** Mark every joint across the meeting parts with the frame dry-clamped, then cut: "
           f"two in each end of every apron and one in each end of every stretcher and end rail, {fmt_in(INTO_RAIL)} deep; "
           f"the matching ones in the legs only {fmt_in(INTO_LEG)} deep, so the two mortises at each corner don't meet "
           "inside the leg. Register the joiner off the outside faces so everything comes out flush.",
           focus=["Leg/front left", "Long apron/front", "End apron/left", "Stretcher/front", "End rail/left"], zoom="mortise")
    d.phase("Assemble")
    d.step("**Build the two end frames.** For each end, glue the tenons in and clamp an end apron (flush with the leg tops) and an "
           f"end rail (bottom at {fmt_in(stretcher_z)}) between two legs. Use a spacer block to set the rail height.",
           add=["Leg", "End apron", "End rail"], hardware=[("Loose tenons", 2 * (2 * 2 + 2)), ("Wood glue", 1)])
    d.step("**Join the end frames** with the long aprons and stretchers, flat on the floor. Check square across the "
           "diagonals and check the legs stand on a flat floor without rocking before the glue sets.",
           add=["Long apron", "Stretcher"], explode=(0, -8, 0),
           hardware=[("Loose tenons", 2 * (2 * 2 + 2)), ("Wood glue", 1)])
    d.step("**Cut the figure-8 recesses** in the top edges of the aprons with the Forstner bit so the fasteners sit flush.",
           focus=["Long apron", "End apron"], hardware=[("Figure-8 fasteners", n_fig8)], zoom="recess")
    d.step(f"**Attach the top** upside down on a blanket: centre the frame, {fmt_in(end_overhang)} in from each end, and "
           "screw the fasteners into the underside. Don't glue the top.", add=["Top"], explode=(0, 0, 8),
           hardware=[("Figure-8 fasteners", n_fig8)])
    d.phase("Finish")
    d.step("**Finish-sand to 180, stain and finish.** Fir is blotchy; the conditioner listed in the supplies matters.",
           hardware=[("Felt pads", 4)])
    d.notes = [
        "The top is one solid 2x10. It shrinks and swells across its width with humidity; the figure-8 fasteners "
        "pivot to allow that. Screwing it down tight can split it.",
        "Length changes everything except the end frames. Up to 100\" works as a single section; longer needs a middle leg.",
        "At 9-1/4\" deep the table is narrow. It belongs against a wall, and an anti-tip strap is a good idea if kids "
        "can climb on it.",
    ]
    return d


def details(design):
    leg = next(p for p in design.parts if p.name == "Leg" and p.tag == "front left")
    top = next(p for p in design.parts if p.name == "Top")
    x0 = leg.origin[0]
    H = top.bounds(2)[1]
    st = next(p for p in design.parts if p.name == "Stretcher")
    sz = st.origin[2]
    return [
        {"title": "TOP CORNER", "view": "front", "box": (-0.5, x0 + 7, H - 6.5, H + 0.5), "scale": 4,
         "dims": [("v", H - 1.5 - 3.5, H - 1.5, x0 + 7, x0 + 7.8), ("v", H - 1.5, H, x0 + 7, x0 + 7.8),
                  ("h", 0, x0, H, H + 0.4)]},
        {"title": "STRETCHER", "view": "front", "box": (-0.5, x0 + 7, -0.5, sz + 3.5), "scale": 4,
         "dims": [("v", 0, sz, x0 + 4, x0 + 4.6), ("v", sz, sz + 1.5, x0 + 7, x0 + 7.8)]},
    ]
