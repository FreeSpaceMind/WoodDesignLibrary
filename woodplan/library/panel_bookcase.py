"""Panel bookcase: plywood sides with rounded tops and shelves in dados; steel rods across the back optional.

Mid-century lines with an industrial touch. The sides and shelves come from one 4x8 sheet of
3/4" plywood with the edges left showing. The shelves sit in 1/4" dados cut with a router. A solid
1x2 front edge glued under each shelf above the bottom one stops it sagging under books
(`front_edge`). Solid rails glued under the shelves (bottom, top, and one in the middle) stiffen it against racking,
and the top rail is where it screws to the wall. Optionally, steel tubes on threaded rod act as
book stops at the back, with acorn nuts showing on the outside (`steel_rods`); they are
decorative, so with them the middle rail is left out.
"""
from woodplan import Design, Material, Part, fmt_in, rounded_profile
from woodplan.finishes import STEEL_DENSITY, plywood_for, species as wood

CATEGORY = "Home"

PARAMS = {
    "width": 32.0,       # outside, side to side
    "height": 60.0,
    "shelves": 5,        # including the bottom and top shelves
    "lp_shelf": False,   # True: bottom opening tall enough for LP records, the rest evenly spaced above it
    "radius": 3.0,       # top corners of the sides
    "ears": 4.0,         # how far the sides rise above the top shelf
    "hand_slots": True,  # round-ended slot through the top of each side
    "steel_rods": False, # black steel tubes across the back (decorative); off adds a middle rail
    "front_edge": True,  # solid 1x2 glued under the front of each shelf (not the bottom) against sag
    "species": "White oak",
}

# Ready-built alternatives shown on the web page ({key: (label, parameter changes)}).
VARIANTS = {
    "default": ("32\" wide, 60\" tall, 5 shelves", {}),
    "small": ("24\" wide, 48\" tall, 4 shelves", {"width": 24.0, "height": 48.0, "shelves": 4}),
    "tall": ("32\" wide, 72\" tall, 6 shelves", {"height": 72.0, "shelves": 6}),
    "wide": ("40\" wide, 60\" tall", {"width": 40.0}),
    "lp": ("Tall bottom shelf for LPs", {"lp_shelf": True}),
    "steel": ("With steel rods", {"steel_rods": True}),
    "walnut": ("Walnut", {"species": "Walnut"}),
}

T = 0.75            # plywood
DEPTH = 11.875      # four rips from a 48" sheet with 1/8" kerfs
DADO = 0.25         # dado depth
KICK = 3.5          # bottom shelf height above the floor (1x4 rail under it)
RAIL_H = 3.5        # 1x4
RAIL_T = 0.75
LP_CLEAR = 13.5     # LP jackets are 12-3/8"; room to tip them out (under the front edge)
EDGE_T, EDGE_H = 0.75, 1.5   # 1x2 front edge, on edge
TUBE_OD = 0.5
ROD = 0.375
NUT_D, NUT_L = 0.69, 0.45
SLOT_D = 1.25


def build(width, height, shelves, lp_shelf, radius, ears, hand_slots, steel_rods, species, front_edge=True):
    sp = wood(species)
    ply = plywood_for(species)
    W, H, D, n = width, height, DEPTH, int(shelves)
    inner = W - 2 * T
    if not 20 <= W <= 40:
        raise ValueError("width must be 20\" to 40\": past about 32\" the plywood shelves start to sag under books")
    if not 2 <= n <= 8:
        raise ValueError("2 to 8 shelves")
    if not 1.5 <= radius <= ears:
        raise ValueError(f"radius must be 1-1/2\" to the ear height ({fmt_in(ears)})")

    # Shelf positions (z of the underside). Bottom on the kick rail, top below the ears.
    bottom_z = KICK
    top_z = H - ears - T
    zs = [bottom_z]
    if lp_shelf and n > 2:
        zs.append(bottom_z + T + LP_CLEAR + (EDGE_H if front_edge else 0))
    m = n - len(zs)                       # shelves still to place, the top one included
    pitch = (top_z - zs[-1]) / m
    zs += [zs[-1] + pitch * (i + 1) for i in range(m)]
    clears = [b - a - T - (EDGE_H if front_edge else 0) for a, b in zip(zs, zs[1:])]   # at the front
    if min(clears) < 7.5:
        raise ValueError(f"shelves only {fmt_in(min(clears))} apart: use fewer shelves or more height")

    d = Design(
        title="Panel Bookcase",
        description=(f"{fmt_in(W)} wide x {fmt_in(H)} tall plywood bookcase with rounded tops, {n} shelves"
                     + (" and black steel rods across the back." if steel_rods else ".")),
        species=ply.name, stain="Clear",
        params=dict(size=f"{fmt_in(W)} W x {fmt_in(D)} D x {fmt_in(H)} H", shelves=n,
                    openings=", ".join(fmt_in(c) for c in clears), radius=radius,
                    steel_rods="yes" if steel_rods else "no", front_edge="yes" if front_edge else "no",
                    species=sp.name),
    )
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}", "sheet", T, sheet=(96, 48),
                            color=ply.color, density=ply.density))
    d.add_material(Material("1x4", f"1x4 {sp.name} S4S", "board", RAIL_T, RAIL_H, lengths=(48, 72, 96),
                            color=sp.color, density=sp.density))
    if front_edge:
        d.add_material(Material("1x2", f"1x2 {sp.name} S4S", "board", EDGE_T, EDGE_H, lengths=(48, 72, 96),
                                color=sp.color, density=sp.density))
    if steel_rods:
        tube_w = 3.14159 * (TUBE_OD ** 2 - (TUBE_OD - 0.07) ** 2) / 4 * inner * STEEL_DENSITY
        rod_w = 3.14159 * ROD ** 2 / 4 * (W + 1) * STEEL_DENSITY * 0.8
        d.add_material(Material("tube", "1/2\" OD steel tube (rod runs inside)", "purchased", TUBE_OD,
                                color="#2a2a2a", weight=tube_w + rod_w,
                                notes=f"Cut to {fmt_in(inner)} from 36\" lengths. Check that 3/8\" threaded rod slides inside before buying."))
        d.add_material(Material("nut", "3/8\"-16 acorn nut, black", "purchased", NUT_D, color="#1c1c1c", weight=0.03))

    # --- sides -----------------------------------------------------------
    rod_zs = [z + T + 1.25 for z in zs[:-1]] if steel_rods else []  # rod centres 1-1/4" above each shelf but the top
    rod_v = D - 1.0
    slot_u = H - ears / 2
    side_feats = [
        {"type": "radius", "corner": (H, 0), "r": radius, "label": f"Both top corners {fmt_in(radius)} radius"},
        {"type": "dado", "at": [round(z, 4) for z in zs], "w": T, "depth": DADO,
         "label": f"{n} dados {fmt_in(T)} wide x {fmt_in(DADO)} deep on the inside face, front to back; "
                  "positions to the lower edge"},
    ]
    if steel_rods:
        side_feats.append({"type": "holes", "at": [(z, rod_v) for z in rod_zs], "d": 7 / 16,
                           "label": f"7/16\" holes, {fmt_in(D - rod_v)} from the back edge, positions to centre"})
    if hand_slots:
        half = D / 2 - 3.0
        side_feats.append({"type": "slot", "a": (slot_u, D / 2 - half), "b": (slot_u, D / 2 + half), "d": SLOT_D,
                           "label": f"{fmt_in(SLOT_D)} x {fmt_in(2 * half + SLOT_D)} hand slot, centred, "
                                    f"{fmt_in(slot_u)} from the bottom"})
    prof = rounded_profile(H, D, radius, corners=("far_low", "far_high"))
    side_note = "Make a mirrored pair: dados on the inside faces. Cut and rout both sides clamped together."
    for tag, x, inside in (("left", 0.0, "far"), ("right", W - T, "near")):
        feats = [dict(f, face=inside) if f["type"] == "dado" else dict(f) for f in side_feats]
        d.add(Part("Side", (x, 0, 0), (T, D, H), "ply", tag=tag, grain="z", shape="prism", profile=prof,
                   features=feats, notes=side_note, group="sides"))

    # --- shelves and rails --------------------------------------------------
    shelf_len = inner + 2 * DADO
    for i, z in enumerate(zs):
        tag = "bottom" if i == 0 else "top" if i == n - 1 else f"shelf {i + 1}"
        d.add(Part("Shelf", (T - DADO, 0, z), (shelf_len, D, T), "ply", tag=tag, grain="x", group="shelves",
                   notes=f"Fits {fmt_in(DADO)} into each side."))
    if front_edge:
        for i, z in enumerate(zs[1:], 1):
            tag = "top" if i == n - 1 else f"shelf {i + 1}"
            d.add(Part("Shelf edge", (T, 0, z - EDGE_H), (inner, EDGE_T, EDGE_H), "1x2", tag=tag, grain="x",
                       group="shelves", notes="On edge, glued under the front of the shelf, flush with its front edge. "
                                              "Glue only: the long glue line is stronger than the plywood."))
    d.add(Part("Kick rail", (T, 1.0, 0), (inner, RAIL_T, RAIL_H), "1x4", grain="x",
               notes="Set back 1\" under the bottom shelf. Glue to the shelf; 2 pocket screws each end, from the back."))
    d.add(Part("Wall rail", (T, D - RAIL_T, top_z - RAIL_H), (inner, RAIL_T, RAIL_H), "1x4", grain="x",
               notes="Flush with the back edge under the top shelf. Glue to the shelf; pocket screws from the back. "
                     "Screw to a wall stud through this rail."))
    mid = n // 2 if not steel_rods and n >= 4 else None
    if mid is not None:
        d.add(Part("Back rail", (T, D - RAIL_T, zs[mid] - RAIL_H), (inner, RAIL_T, RAIL_H), "1x4", grain="x",
                   notes=f"Flush with the back edge under shelf {mid + 1}. Glue to the shelf; pocket screws from the back."))
    rails = 2 + (mid is not None)

    # --- steel -----------------------------------------------------------------
    for i, z in enumerate(rod_zs):
        d.add(Part("Tube", (T, rod_v - TUBE_OD / 2, z - TUBE_OD / 2), (inner, TUBE_OD, TUBE_OD), "tube",
                   tag=f"{i + 1}", shape="cylinder", grain="x", group="steel"))
        for x in (-NUT_L, W):
            d.add(Part("Acorn nut", (x, rod_v - NUT_D / 2, z - NUT_D / 2), (NUT_L, NUT_D, NUT_D), "nut",
                       shape="cylinder", grain="x", group="steel"))

    d.height_marks = [(z + T, f"shelf {i + 1}") for i, z in enumerate(zs)]
    d.load("Shelf", 20, "hardcover books")
    if front_edge:
        d.glue("Shelf edge", "Shelf")
    for rail in ("Kick rail", "Wall rail") + (("Back rail",) if mid is not None else ()):
        d.glue(rail, "Shelf")

    for rail in ("Kick rail", "Wall rail") + (("Back rail",) if mid is not None else ()):
        d.pocket_screws(rail, "Side", n=2, face="back")

    nr = len(rod_zs)
    if steel_rods:
        d.add_hardware("3/8\"-16 threaded rod, 36\" (zinc or black)", nr, f"One per tube, cut to {fmt_in(W + 0.75)}")
        d.add_hardware("3/8\" flat washers, black", 2 * nr, "Under the acorn nuts")
    d.add_hardware("1-1/4\" fine-thread pocket screws", 4 * rails, "Rails to the sides")
    d.add_hardware("2-1/2\" cabinet or wood screws", 2, "Wall rail into a stud")
    d.add_hardware("Wood glue (PVA)", 1)
    if steel_rods:
        d.add_hardware("Matte black spray paint or cold-blue", 1, "For the tubes and rods, if not bought black")

    d.add_tool("Circular saw with a straightedge guide, or a track saw", "Breaking down the plywood sheet")
    d.add_tool("Router with a 3/4\" straight bit (or a 23/32\" plywood bit) and a straightedge", "Dados")
    d.add_tool("Jigsaw; can or bucket lid to trace the radius", "Rounded corners and the hand slots")
    if steel_rods or hand_slots:
        d.add_tool("Drill" + (", 7/16\" bit" if steel_rods else "") + (f"; {fmt_in(SLOT_D)} Forstner bit or hole saw" if hand_slots else ""),
                   "; ".join(x for x, on in (("Rod holes", steel_rods), ("the ends of the hand slots", hand_slots)) if on))
    d.add_tool("Flush-trim bit or sanding block; 1/8\" roundover bit", "Smoothing the curves; easing edges", optional=True)
    if steel_rods:
        d.add_tool("Hacksaw or angle grinder with cut-off wheel, metal file", "Cutting the tube and threaded rod")
    d.add_tool("Pocket-hole jig", "Rails")
    d.add_tool("4 bar or pipe clamps, 36\" or longer; framing square", "Glue-up")
    d.add_tool("Stud finder, level", "Anchoring it to the wall")

    lp = f" The bottom opening is {fmt_in(clears[0])} for LPs." if lp_shelf and n > 2 else ""
    rail_names = "kick rail, back rail and wall rail" if mid is not None else "kick rail and wall rail"
    rail_refs = ["Kick rail", "Wall rail"] + (["Back rail"] if mid is not None else [])
    d.phase("Prepare and cut")
    d.step(f"**Break down the sheet.** Rip four strips {fmt_in(D)} wide from the 48\" side. Crosscut two sides at "
           f"{fmt_in(H)} and {n} shelves at {fmt_in(shelf_len)}. Mark the good face and the front edge of each.",
           focus=["Side", "Shelf/bottom"])
    d.step("**Lay out the sides as a mirrored pair,** inside faces toward each other, bottoms aligned. "
           "Mark every dado across both at once so they can't disagree.",
           focus=["Side/left", "Side/right"], as_built=True)
    d.phase("Joinery and shaping")
    d.step(f"**Rout the dados** {fmt_in(DADO)} deep, front to back, with the router running against a clamped "
           "straightedge. Test the fit on scrap first: plywood is usually under 3/4\", so a plywood bit or two passes "
           "gives a snug fit.", picture=False)
    d.step(f"**Round the top corners.** Trace a {fmt_in(radius)} radius with a can or lid, cut just outside the line with "
           "a jigsaw, and sand or flush-trim to the line. Trace the first side's curve onto the second so they match."
           + (" **Cut the hand slots:** drill each end with the Forstner bit, half through from each face so it "
              "doesn't tear out, then jigsaw between the holes and sand smooth." if hand_slots else ""),
           focus=["Side/left"])
    if steel_rods:
        d.step(f"**Drill the rod holes,** 7/16\", {fmt_in(D - rod_v)} from the back edge, through both sides clamped together.",
               picture=False)
    d.step(f"**Cut the {rails} rails** to {fmt_in(inner)} and drill two pocket holes in each end on the back face."
           + (f" Cut {n - 1} front edge strips from 1x2, also {fmt_in(inner)}." if front_edge else ""),
           focus=rail_refs + (["Shelf edge"] if front_edge else []), marks=True)
    if steel_rods:
        d.step("**Cut the tubes and rods.** Cut tube with a hacksaw or cut-off wheel, square the ends with a file, and "
               "paint or blacken them along with the rods.", focus=["Tube/1"],
               hardware=[("3/8\" threaded rod", nr), ("Black spray paint", 1)])
    d.phase("Assemble")
    d.step("**Sand everything to 180**, ease the edges, and dry-fit.", picture=False)
    if front_edge:
        d.step(f"**Glue a front edge under every shelf but the bottom one,** on edge, flush with the shelf's front edge "
               f"and centred so it stops {fmt_in(DADO)} short of each end (those ends go into the dados). Clamp every "
               "8\" or so and wipe off the squeeze-out. Let it dry before the glue-up.",
               focus=["Shelf/shelf 2", "Shelf edge/shelf 2"], as_built=True, hardware=[("Wood glue", 1)])
    d.step("**Start the glue-up with the left side.** Lay it on the floor or on blocks, inside face up, "
           "front edge toward you.", add=["Side/left"])
    d.step("**Glue the shelves into it,** glue in each dado, front edges flush with the side's front edge.",
           add=["Shelf"] + (["Shelf edge"] if front_edge else []), explode=(8, 0, 0), hardware=[("Wood glue", 1)])
    d.step("**Add the other side**"
           + (", slide the tubes in and thread the rods through; snug the nuts to pull everything tight. "
              if steel_rods else " and clamp across the case at every shelf. ")
           + "Check square across the diagonals.",
           add=["Side/right"] + (["Tube", "Acorn nut"] if steel_rods else []), explode=(8, 0, 0),
           hardware=[("Wood glue", 1)] + ([("3/8\" threaded rod", nr), ("Washers", 2 * nr)] if steel_rods else []))
    d.step(f"**Glue and screw the {rail_names}** under their shelves while the glue is wet, screws from the back.",
           add=rail_refs, explode=(0, 8, 0), view="back",
           hardware=[("Pocket screws", 4 * rails), ("Wood glue", 1)])
    d.phase("Finish and install")
    d.step("**Finish.** Clear hardwax oil or water-based polyurethane. The exposed plywood edges are part of the look: "
           "sand them well and seal them with an extra coat.", picture=False)
    d.step("**Anchor it to the wall.** Find a stud and drive two screws through the wall rail. Do this before loading it.",
           view="back", hardware=[("2-1/2\" screws", 2)])
    d.notes = [
        f"Openings, bottom to top: {', '.join(fmt_in(c) for c in clears)}"
        + (" (at the front, under the shelf edges)." if front_edge else ".") + lp,
        f"Shelf span is {fmt_in(inner)} between the sides. Bare 3/4\" plywood starts to sag visibly under a full "
        "load of books past roughly 30\"; " + ("the solid front edges are what let it span this far." if front_edge
                                               else "see the sag check below before loading it with books."),
        "Always anchor a bookcase this tall to the wall. The tip check below assumes it is free-standing.",
    ]
    if steel_rods:
        d.notes.append("The steel is decorative and stops books sliding off the back; the glued dados and rails "
                       "hold the case. The threaded rods only need to be snug: over-tightening crushes the "
                       "plywood under the washers.")
    else:
        d.notes.append("Options: `steel_rods` adds black steel tubes across the back as book stops, "
                       "in place of the middle rail.")
    return d


def details(design):
    return []
