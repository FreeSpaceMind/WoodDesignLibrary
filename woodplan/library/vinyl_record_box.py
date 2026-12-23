"""Vinyl record box: open-top crate for LPs with sloped sides, tall at the back and low at the front.

Every wall is a stock board width, so there are no rips: sides and back are 1x12, the front
is 1x6, and the bottom is 3/4" plywood. Corners are glued with loose tenons; the bottom is held
with pocket screws from underneath, so no fasteners show.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import plywood_for, species as wood

CATEGORY = "Home"

PARAMS = {
    "inner_width": 13.25,    # LP jackets are 12-3/8" square; this leaves room for outer sleeves
    "inner_length": 15.0,    # front to back inside; about 1/8" per record in a sleeve
    "back_height": 11.25,    # = a 1x12's actual width
    "front_height": 5.5,     # = a 1x6's actual width
    "flat": 4.0,             # level stretch of the side's top edge at the back, before the slope
    "bottom_lift": 0.25,     # bottom sits this far above the table so the walls carry it, not the plywood
    "species": "Red oak",
}

# Ready-built alternatives shown on the web page ({key: (label, parameter changes)}).
VARIANTS = {
    "default": ("15\" long, about 115 LPs", {}),
    "long": ("24\" long, about 180 LPs", {"inner_length": 24.0}),
    "walnut": ("Walnut", {"species": "Walnut"}),
}

T = 0.75
W6, W12 = 5.5, 11.25
RECORD = 0.13   # inches per LP in an outer sleeve
# Loose tenons at the corners: thickness, width, depth into the side, depth into the front/back.
# The side is only 3/4" thick, so 1/2" deep leaves 1/4" of wood outside. Match these to your joiner.
TENON_T, TENON_W, INTO_SIDE, INTO_END = 0.25, 1.5, 0.5, 1.0


def build(inner_width, inner_length, back_height, front_height, flat, bottom_lift, species):
    sp = wood(species)
    ply = plywood_for(species)
    if back_height > W12 + 1e-6 or front_height > back_height:
        raise ValueError(f"back height can't exceed a 1x12 ({fmt_in(W12)}), and the front must be lower than the back")
    if inner_width < 12.75:
        raise ValueError("inner width under 12-3/4\" won't fit LP jackets")
    SL = inner_length + 2 * T                 # side length
    W = inner_width + 2 * T
    slope = math.degrees(math.atan2(back_height - front_height, SL - flat))
    records = int(inner_length / RECORD)

    d = Design(
        title="Vinyl Record Box",
        description=(f"Open-top LP crate with sloped sides, about {records} records. "
                     f"Solid {sp.name.lower()} walls, plywood bottom."),
        species=sp.name, stain="Special walnut",
        params=dict(inner=f"{fmt_in(inner_width)} wide x {fmt_in(inner_length)} long",
                    back_height=back_height, front_height=front_height, flat=flat,
                    slope=f"{slope:.1f} deg", capacity=f"about {records} LPs", species=sp.name),
    )
    d.add_material(Material("1x12", f"1x12 {sp.name} S4S", "board", T, W12, lengths=(48, 72, 96),
                            color=sp.color, density=sp.density))
    d.add_material(Material("1x6", f"1x6 {sp.name} S4S", "board", T, W6, lengths=(48, 72, 96),
                            color=sp.color, density=sp.density))
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}", "sheet", T, sheet=(24, 24), color=ply.color, density=ply.density))

    side_prof = [(0, 0), (SL, 0), (SL, back_height), (SL - flat, back_height), (0, front_height)]
    side_note = (f"Cut the slope at {slope:.1f} deg from the top edge, starting {fmt_in(flat)} from the back. "
                 "Tape both sides together and cut them as a pair.")
    d.add(
        Part("Side", (0, 0, 0), (T, SL, back_height), "1x12", tag="left", grain="y", shape="prism",
             profile=side_prof, notes=side_note),
        Part("Side", (W - T, 0, 0), (T, SL, back_height), "1x12", tag="right", grain="y", shape="prism",
             profile=side_prof, notes=side_note),
        Part("Front", (T, 0, 0), (inner_width, T, front_height), "1x6", grain="x",
             notes="Two loose tenons each end."),
        Part("Back", (T, SL - T, 0), (inner_width, T, back_height), "1x12", grain="x",
             notes="Three loose tenons each end."),
        Part("Bottom", (T, T, bottom_lift), (inner_width, inner_length, T), "ply", group="bottom",
             notes="Pocket holes on the underside: 3 along each side, 2 at each end."),
    )
    d.height_marks = [(front_height, "front"), (back_height, "back")]

    tenon = dict(thick=TENON_T, width=TENON_W, into_b=INTO_SIDE, into_a=INTO_END)
    d.tenons("Front", "Side", n=2, **tenon)
    d.tenons("Back", "Side", n=3, **tenon)
    n_tenons = sum(1 for j in d.joints if j["kind"] == "tenon")
    d.pocket_screws("Bottom", "Side", n=3, face="down")
    d.pocket_screws("Bottom", "Front", n=2, face="down")
    d.pocket_screws("Bottom", "Back", n=2, face="down")

    d.add_hardware(f"Loose tenons, {fmt_in(TENON_T)} x {fmt_in(TENON_W)} x {fmt_in(INTO_SIDE + INTO_END)}", n_tenons,
                   f"Corners. Only {fmt_in(INTO_SIDE)} deep into the sides so nothing breaks through")
    d.add_hardware("1-1/4\" fine-thread pocket screws", 10, "Bottom to the walls")
    d.add_hardware("Wood glue (PVA)", 1)
    d.add_hardware("Felt pads", 4, "Under the corners, to protect the furniture it sits on")

    d.add_tool("Tape measure, combination square, sliding bevel, pencil", "Layout; set the bevel to the slope angle")
    d.add_tool("Circular saw with a straightedge guide, or a track saw", f"The {slope:.0f} deg slope on the sides, and crosscutting 1x12")
    d.add_tool("Miter saw (a 12\" slider handles 1x12 in one pass)", "Crosscuts; otherwise use the circular saw", optional=True)
    d.add_tool("Block plane or sanding block", "Truing the sloped edges to the line")
    d.add_tool("Loose-tenon joiner (Kreg, Festool Domino or similar) with a 1/4\" cutter", "Corner joints")
    d.add_tool("Pocket-hole jig and driver", "Bottom")
    d.add_tool("4 bar clamps, 18\" or longer", "Glue-up")
    d.add_tool("Random orbit sander; router with 1/8\" roundover (optional)", "Sanding and easing the edges")

    d.phase("Prepare and cut")
    d.step("**Check your stock.** Sight down the 1x12s: wide boards often cup. Use the flattest for the sides, "
           "and put any cup facing out so the clamps pull it flat.", picture=False)
    d.step(f"**Cut the parts to length:** sides {fmt_in(SL)}, back and front {fmt_in(inner_width)}.",
           focus=["Side/left", "Back", "Front"], marks=False)
    d.step(f"**Cut the slope.** Mark the front height ({fmt_in(front_height)}) on the front end of one side, and a point "
           f"{fmt_in(flat)} from the back on the top edge. Tape the two sides together and cut the line with a guided "
           "circular saw. Plane or sand to the line so both match.", focus=["Side/left", "Side/right"], as_built=True, marks=False)
    d.step(f"**Cut the bottom** from plywood, {fmt_in(inner_width)} x {fmt_in(inner_length)}, and drill the pocket "
           "holes on its underside.", focus=["Bottom"])
    d.phase("Joinery")
    d.step("**Cut the mortises:** two in each end of the front, three in each end of the back, and the matching "
           f"ones in the inside face of the sides. Set the depth to {fmt_in(INTO_SIDE)} in the sides so nothing breaks "
           f"through the 3/4\" stock, and {fmt_in(INTO_END)} in the end grain of the front and back. Register the "
           "joiner off the bottom edge of every part so the bottoms come out flush.",
           focus=["Side/left", "Front", "Back"], zoom="mortise")
    d.phase("Assemble")
    d.step("**Sand everything to 180** and dry-fit the box.", picture=False)
    d.step("**Start the glue-up with the left side,** inside face up.", add=["Side/left"])
    d.step("**Glue the front and back into it,** glue and a tenon in every mortise.", add=["Front", "Back"],
           explode=(6, 0, 0), hardware=[("Loose tenons", n_tenons // 2), ("Wood glue", 1)])
    d.step("**Add the other side,** clamp, and check square across the diagonals.",
           add=["Side/right"], explode=(8, 0, 0), hardware=[("Loose tenons", n_tenons // 2), ("Wood glue", 1)])
    d.step(f"**Fit the bottom.** Turn the box over, slide the bottom in on {fmt_in(bottom_lift)} spacers so it stands "
           "just above the bench, then drive the pocket screws.",
           add=["Bottom"], explode=(0, 0, -8), view="under", hardware=[("Pocket screws", 10)])
    d.phase("Finish")
    d.step("**Ease the edges**, especially the top of the sloped sides where your hands go. Stain and finish, "
           "then add felt pads.", hardware=[("Felt pads", 4)])
    d.notes = [
        f"Capacity is about {records} records in outer sleeves (roughly 1/8\" each). A full box of LPs weighs "
        f"around {records * 0.5:.0f} lb on top of the box itself, so lift it from underneath, not by the sides.",
        "The bottom sits slightly above the table. The walls rest on the surface, so the plywood is never "
        "pried off its screws by an uneven table.",
        "Changing the inner length changes capacity. Up to about 24\" inside still fits on one 8' 1x12 for both sides and the back.",
    ]
    return d

