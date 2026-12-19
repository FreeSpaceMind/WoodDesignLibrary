"""Shelf floor lamp: square four-leg tower with three open shelves and a box shade.

Legs are solid 1-1/2" square hardwood; aprons and crossbar are 1x2 (3/4" x 1-1/2");
shelves are 3/4" plywood that sit inside the aprons, flush with their tops.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import plywood_for, species as wood

PARAMS = {
    "width": 11.0,           # outside width = depth (square footprint)
    "frame_height": 46.0,    # top of the wooden tower
    "shade_height": 16.0,
    "shelf_tops": [3.0, 18.0, 33.0],  # height of each shelf's top surface from the floor
    "leg": 1.5,              # actual size of the square leg stock
    "stock_t": 0.75,         # actual thickness of the 1x2 stock
    "stock_w": 1.5,          # actual width of the 1x2 stock
    "panel_t": 0.75,         # plywood shelf thickness
    "apron_inset": 0.25,     # setback of aprons from the outside face of the legs
    "species": "Red oak",
}

# Ready-built alternatives shown on the web page ({key: (label, parameter changes)}).
VARIANTS = {
    "default": ("46\" frame, three shelves", {}),
    "short": ("36\" frame, two shelves", {"frame_height": 36.0, "shade_height": 12.0, "shelf_tops": [3.0, 18.0]}),
    "wide": ("14\" square", {"width": 14.0}),
    "walnut": ("Walnut", {"species": "Walnut"}),
}


def build(width, frame_height, shade_height, shelf_tops, leg, stock_t, stock_w, panel_t, apron_inset, species):
    W = D = width
    sp = wood(species)
    ply = plywood_for(species)
    apron_h = stock_w
    notch = leg - (apron_inset + stock_t)
    if notch <= 0:
        raise ValueError("apron inset + stock thickness must be less than the leg size")
    levels = sorted(shelf_tops)
    if levels[0] < apron_h:
        raise ValueError("lowest shelf is too low for its apron")

    d = Design(
        title="Shelf Floor Lamp",
        description=(f"Square tower lamp with {['no', 'one', 'two', 'three', 'four', 'five'][min(len(levels), 5)]} "
                     "open shelves and a box shade. "
                     f"Solid {sp.name.lower()} frame, {ply.name.lower()} shelves."),
        species=sp.name,
        params=dict(width=width, frame_height=frame_height, shade_height=shade_height,
                    shelf_tops=", ".join(f"{z:g}\"" for z in levels), legs=f"{fmt_in(leg)} square",
                    aprons=f"1x2 ({fmt_in(stock_t)} x {fmt_in(stock_w)})", species=sp.name),
    )
    d.add_material(Material("leg", f"{fmt_in(leg)} square {sp.name} S4S", "board", leg, leg, lengths=(48, 96),
                            color=sp.color, density=sp.density,
                            notes="Sold as hardwood squares or 2x2 S4S. If you can't find it, have the yard rip 8/4 stock."))
    d.add_material(Material("1x2", f"1x2 {sp.name} S4S", "board", stock_t, stock_w, lengths=(72, 96),
                            color=sp.color, density=sp.density))
    d.add_material(Material("ply", f"{fmt_in(panel_t)} {ply.name.lower()}", "sheet", panel_t, sheet=(24, 24),
                            color=ply.color, density=ply.density))
    d.add_material(Material("shade", f"Box lampshade {W:g}\" x {D:g}\" x {shade_height:g}\" tall", "purchased",
                            color="#fff4d6", opacity=0.55, glow=True, weight=1.5,
                            notes="Off-the-shelf square shades rarely come in this size; plan to build one."))

    # --- legs
    for name, x0, y0 in [("front left", 0, 0), ("front right", W - leg, 0),
                         ("back left", 0, D - leg), ("back right", W - leg, D - leg)]:
        d.add(Part("Leg", (x0, y0, 0), (leg, leg, frame_height), "leg", tag=name, grain="z"))

    # --- aprons at each shelf level and at the top
    apron_len = W - 2 * leg
    apron_note = "Two 1/4\" dowels each end, 3/8\" from top and bottom edges"
    for lvl, top in enumerate(levels + [frame_height], 1):
        z0 = top - apron_h
        label = "top" if top == frame_height else f"level {lvl}"
        d.add(
            Part("Apron", (leg, apron_inset, z0), (apron_len, stock_t, apron_h), "1x2", tag=f"front, {label}", notes=apron_note),
            Part("Apron", (leg, D - apron_inset - stock_t, z0), (apron_len, stock_t, apron_h), "1x2", tag=f"back, {label}", notes=apron_note),
            Part("Apron", (apron_inset, leg, z0), (stock_t, apron_len, apron_h), "1x2", tag=f"left, {label}", notes=apron_note),
            Part("Apron", (W - apron_inset - stock_t, leg, z0), (stock_t, apron_len, apron_h), "1x2", tag=f"right, {label}", notes=apron_note),
        )

    # --- shelves
    inner = apron_inset + stock_t
    shelf = W - 2 * inner
    for lvl, top in enumerate(levels, 1):
        d.add(Part("Shelf", (inner, inner, top - panel_t), (shelf, shelf, panel_t), "ply", tag=f"level {lvl}",
                   group="shelves", features=[{"type": "corner_notch", "size": (notch, notch)}],
                   notes="Two pocket holes per edge on the underside."))

    # --- crossbar carrying the lamp socket, lying flat, flush with the top
    d.add(Part("Crossbar", (W / 2 - stock_w / 2, inner, frame_height - stock_t), (stock_w, shelf, stock_t), "1x2",
               grain="y",
               features=[{"type": "hole", "at": (shelf / 2, stock_w / 2), "d": 7 / 16,
                          "label": "7/16\" thru, for 1/8IP lamp pipe"}],
               notes="One pocket hole each end on the underside."))

    d.add(Part("Shade", (0, 0, frame_height), (W, D, shade_height), "shade", group="shade"))
    d.height_marks = [(z, "shelf") for z in levels] + [(frame_height, "frame top"),
                                                       (frame_height + shade_height, "shade top")]

    # --- joinery
    d.dowels("Apron", "Leg", n=2)
    d.pocket_screws("Shelf", "Apron", n=2, face="down")
    d.pocket_screws("Crossbar", "Apron", n=1, face="down")
    d.load("Shelf", 20, "books")

    # --- hardware
    n_levels = len(levels) + 1
    d.add_hardware("1/4\" x 1-1/4\" fluted dowels", n_levels * 4 * 2 * 2, "Aprons to legs; buy a bag of 100")
    d.add_hardware("1-1/4\" coarse-thread pocket screws", len(levels) * 8, "Shelves to aprons")
    d.add_hardware("1-1/4\" fine-thread pocket screws", 2, "Crossbar to top aprons")
    d.add_hardware("Wood glue (PVA, e.g. Titebond II)", 1)
    d.add_hardware("UL-listed lamp wiring kit: socket, 8-12 ft cord, plug", 1, "Pull-chain socket or a cord with an inline switch")
    d.add_hardware("1/8IP threaded lamp pipe, 4\" long, with 2 locknuts and 2 washers", 1)
    d.add_hardware("LED A19 bulb, 9 W or less (60 W equivalent)", 1, "Keep it cool near wood and fabric")
    d.add_hardware("Cord clips", 6, "Run the cord down the inside corner of a back leg")
    d.add_hardware("Felt pads or furniture glides", 4)
    d.add_hardware("Furniture anti-tip strap", 1, "Recommended for a tall, narrow piece")

    # --- tools
    d.add_tool("Tape measure, combination square, pencil", "Layout")
    d.add_tool("Digital calipers", "Checking the actual stock sizes")
    d.add_tool("Miter saw with a stop block (or circular saw and speed square)", "Crosscutting legs, aprons and crossbar to identical lengths")
    d.add_tool("Circular saw and straightedge guide, or table saw", "Cutting the plywood shelves")
    d.add_tool("Jigsaw or handsaw", "Notching the shelf corners")
    d.add_tool("Doweling jig, drill, 1/4\" brad-point bit with depth stop", "Apron-to-leg joints")
    d.add_tool("Pocket-hole jig and driver", "Shelves and crossbar")
    d.add_tool("7/16\" drill bit (brad-point or Forstner)", "Lamp pipe hole")
    d.add_tool("4 bar clamps, 18\" or longer", "Glue-ups")
    d.add_tool("Random orbit sander", "Sanding before assembly")
    d.add_tool("Screwdriver and wire stripper", "Wiring the socket")

    lv = ", ".join(f"{z - apron_h:g}\"" for z in levels + [frame_height])
    modules = ["Apron/front, *", "Apron/back, *", "Shelf", "Crossbar"]
    d.step(f"**Check your stock.** Measure the legs ({fmt_in(leg)} square) and 1x2s ({fmt_in(stock_t)} x {fmt_in(stock_w)}) "
           "with calipers. If they differ, rerun with `--set leg=... --set stock_t=... --set stock_w=...`. "
           "Sight down each board and reject bowed or twisted ones.", picture=False)
    d.step("**Cut the legs** to length with a stop block so all four are identical.", focus=["Leg"], marks=False)
    d.step(f"**Cut the aprons and crossbar** with a stop block so all {4 * n_levels} aprons are identical. This matters more than "
           "the exact number.", focus=["Apron/front, level 1", "Crossbar"], marks=False)
    d.step("**Drill dowel holes** in both ends of each apron and the matching holes in the legs, using a doweling jig. "
           f"Apron bottoms sit at {lv} from the floor. Mark the legs as a set of four and label every joint.",
           focus=["Leg/front left", "Apron/front, level 1"])
    d.step("**Cut the shelves** from plywood, notch the corners with a jigsaw or handsaw, and drill pocket holes on the "
           "underside (2 per edge). Drill the 7/16\" hole in the centre of the crossbar and a pocket hole on the "
           "underside of each end.", focus=["Shelf/level 1", "Crossbar"])
    d.step("**Sand every part to 180 grit** before assembly and break the sharp edges.", picture=False)
    d.step("**Build the level modules.** For each shelf, glue and screw it between a front and a back apron, flat on "
           "the bench with the tops flush. Do the same at the top level with the crossbar between the top front and "
           "back aprons.", focus=["Apron/front, level 1", "Apron/back, level 1", "Shelf/level 1"], as_built=True,
           hardware=[("Pocket screws", len(levels) * 4 + 2), ("Wood glue", 1)])
    d.step("**Build the two side frames.** Lay two legs on the bench with their outside faces down. Glue and dowel the "
           f"side aprons in place, resting each apron on a {fmt_in(apron_inset)} shim so it sits back from the face of "
           "the legs. Cut spacer blocks to the gaps between levels so every apron lands in the same spot.",
           add=["Leg", "Apron/left, *", "Apron/right, *"], hardware=[("Fluted dowels", n_levels * 8), ("Wood glue", 1)])
    d.step("**Join the frames.** Stand one side frame up, glue and dowel the level modules into it, then add the second "
           "side frame. Clamp, check square by measuring the diagonals, and drive the pocket screws from each shelf "
           "into the side aprons.", add=modules, explode=(0, -14, 0),
           hardware=[("Fluted dowels", n_levels * 8), ("Pocket screws", len(levels) * 4), ("Wood glue", 1)])
    d.step("**Stain and finish** before wiring (see Finish).", picture=False)
    d.step("**Wire it.** Pass the lamp pipe through the crossbar with a washer and locknut on each side, and assemble "
           "the socket following the kit (the ribbed, neutral wire goes to the silver screw). Clip the cord down the "
           "inside back corner, set the shade on top, and add felt pads and the anti-tip strap.",
           add=["Shade"], explode=(0, 0, 8),
           hardware=[("Lamp wiring kit and pipe", 1), ("LED bulb", 1), ("Cord clips", 6), ("Felt pads", 4)])
    d.notes = [
        "The apron setback leaves a shadow line, so a slightly misaligned apron doesn't show.",
        "Aprons join the legs with dowels, not pocket screws, because each shelf covers the inside face of its apron "
        "where a pocket hole would go. A Domino with 5 x 30 tenons can replace the dowels.",
        "Plywood shelves don't expand or shrink with humidity, and their edges are hidden inside the aprons.",
        "Electrical: use a UL-listed kit and an LED bulb. Make sure nothing presses on the cord.",
    ]
    return d


def details(design):
    first = float(design.params["shelf_tops"].split(",")[0].strip('" '))
    leg = next(p for p in design.parts if p.name == "Leg").size[0]
    apron = next(p for p in design.parts if p.name == "Apron")
    inset, t = apron.origin[1], apron.size[1]
    ah = apron.size[2]
    return [
        {"title": "FOOT & BASE APRON", "view": "front", "box": (-0.5, 4.5, -0.3, first + 1.0), "scale": 2,
         "dims": [("v", 0, first - ah, leg, 2.6), ("v", first - ah, first, 4.5, 4.9)]},
        {"title": "TOP CORNER, PLAN", "view": "top", "box": (-0.5, 4.5, -0.5, 3.5), "scale": 2,
         "dims": [("h", 0, leg, leg, -0.35), ("v", 0, inset, 3.0, 4.9), ("v", inset, inset + t, 3.0, 4.9)]},
    ]
