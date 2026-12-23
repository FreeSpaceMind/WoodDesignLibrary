"""Shelf floor lamp: square four-leg tower with three open shelves and a box shade.

Legs are solid 1-1/2" square hardwood; aprons and crossbar are 1x2 (3/4" x 1-1/2");
shelves are 3/4" plywood that sit inside the aprons, flush with their tops.
Aprons join the legs with loose tenons; the crossbar drops into notches in the top
front and back aprons (a housed lap), so it needs no screws.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import plywood_for, species as wood

CATEGORY = "Home"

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

# Loose tenons for the apron-to-leg joints: thickness, width, depth into the leg, depth into the apron.
# Check these against the cutter sizes your joiner actually offers.
TENON_T, TENON_W, INTO_LEG, INTO_APRON = 0.25, 1.0, 0.5, 1.0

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
    apron_note = f"One {fmt_in(TENON_T)} x {fmt_in(TENON_W)} loose tenon each end, centred"
    lap_u = W / 2 - stock_w / 2 - leg          # crossbar notch position along the top front/back aprons
    lap = {"type": "notch", "at": [round(lap_u, 4)], "w": stock_w, "depth": stock_t, "edge": "top",
           "label": f"Notch {fmt_in(stock_w)} wide x {fmt_in(stock_t)} deep for the crossbar, centred"}
    for lvl, top in enumerate(levels + [frame_height], 1):
        z0 = top - apron_h
        label = "top" if top == frame_height else f"level {lvl}"
        fx = [dict(lap)] if top == frame_height else []
        d.add(
            Part("Apron", (leg, apron_inset, z0), (apron_len, stock_t, apron_h), "1x2", tag=f"front, {label}",
                 notes=apron_note, features=list(fx)),
            Part("Apron", (leg, D - apron_inset - stock_t, z0), (apron_len, stock_t, apron_h), "1x2", tag=f"back, {label}",
                 notes=apron_note, features=list(fx)),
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

    # --- crossbar carrying the lamp socket, lying flat, flush with the top; its ends drop into
    # notches in the top front and back aprons and run through to their outside faces.
    bar = D - 2 * apron_inset
    d.add(Part("Crossbar", (W / 2 - stock_w / 2, apron_inset, frame_height - stock_t), (stock_w, bar, stock_t), "1x2",
               grain="y",
               features=[{"type": "hole", "at": (bar / 2, stock_w / 2), "d": 7 / 16,
                          "label": "7/16\" thru, for 1/8IP lamp pipe"}],
               notes="Ends sit in notches in the top front and back aprons, flush with their outside faces."))

    d.add(Part("Shade", (0, 0, frame_height), (W, D, shade_height), "shade", group="shade"))
    d.height_marks = [(z, "shelf") for z in levels] + [(frame_height, "frame top"),
                                                       (frame_height + shade_height, "shade top")]

    # --- joinery
    d.tenons("Apron", "Leg", n=1, thick=TENON_T, width=TENON_W, into_b=INTO_LEG, into_a=INTO_APRON)
    d.pocket_screws("Shelf", "Apron", n=2, face="down")
    d.load("Shelf", 20, "books")

    # --- hardware
    n_levels = len(levels) + 1
    n_tenons = sum(1 for j in d.joints if j["kind"] == "tenon")
    d.add_hardware(f"Loose tenons, {fmt_in(TENON_T)} x {fmt_in(TENON_W)} x {fmt_in(INTO_LEG + INTO_APRON)}", n_tenons,
                   "Aprons to legs; buy ready-made or rip your own from the same species")
    d.add_hardware("1-1/4\" coarse-thread pocket screws", len(levels) * 8, "Shelves to aprons")
    d.add_hardware("Wood glue (PVA, e.g. Titebond II)", 1)
    d.add_hardware("UL-listed lamp wiring kit: socket, 8-12 ft cord, plug", 1, "Pull-chain socket or a cord with an inline switch")
    d.add_hardware("1/8IP threaded lamp pipe, 4\" long, with 2 locknuts and 2 washers", 1)
    d.add_hardware("LED A19 bulb, 9 W or less (60 W equivalent)", 1, "Keep it cool near wood and fabric")
    d.add_hardware("Cord clips", 6, "Run the cord down the inside corner of a back leg")
    d.add_hardware("Felt pads or furniture glides", 4)
    d.add_hardware("Furniture anti-tip strap", 1, "Recommended for a tall, narrow piece")

    # --- tools
    d.add_tool("Tape measure, combination square, pencil", "Layout")
    d.add_tool("Digital calipers", "Checking the actual stock sizes", optional=True)
    d.add_tool("Miter saw with a stop block (or circular saw and speed square)", "Crosscutting legs, aprons and crossbar to identical lengths")
    d.add_tool("Circular saw and straightedge guide, or table saw", "Cutting the plywood shelves")
    d.add_tool("Jigsaw or handsaw", "Notching the shelf corners")
    d.add_tool("Loose-tenon joiner (Kreg, Festool Domino or similar) with a 1/4\" cutter", "Apron-to-leg mortises")
    d.add_tool("Handsaw or bandsaw and a sharp 3/4\" chisel", "Crossbar notches in the top aprons")
    d.add_tool("Pocket-hole jig and driver", "Shelves")
    d.add_tool("7/16\" drill bit (brad-point or Forstner)", "Lamp pipe hole")
    d.add_tool("4 bar clamps, 18\" or longer", "Glue-ups")
    d.add_tool("Random orbit sander", "Sanding before assembly")
    d.add_tool("Screwdriver and wire stripper", "Wiring the socket")

    lv = ", ".join(f"{z - apron_h:g}\"" for z in levels + [frame_height])
    modules = ["Apron/front, *", "Apron/back, *", "Shelf", "Crossbar"]
    d.phase("Prepare and cut")
    d.step(f"**Check your stock.** Measure the legs ({fmt_in(leg)} square) and 1x2s ({fmt_in(stock_t)} x {fmt_in(stock_w)}) "
           "with calipers. If they differ, rerun with `--set leg=... --set stock_t=... --set stock_w=...`. "
           "Sight down each board and reject bowed or twisted ones.", picture=False)
    d.step("**Cut the legs** to length with a stop block so all four are identical.", focus=["Leg"], marks=False)
    d.step(f"**Cut the aprons and crossbar** with a stop block so all {4 * n_levels} aprons are identical. This matters more than "
           "the exact number.", focus=["Apron/front, level 1", "Apron/front, top", "Crossbar"], marks=False)
    d.phase("Joinery")
    d.step(f"**Cut the mortises** with the loose-tenon joiner: one centred in each apron end, {fmt_in(INTO_APRON)} deep, "
           f"and a matching one in the leg, {fmt_in(INTO_LEG)} deep. Apron bottoms sit at {lv} from the floor; reference "
           f"the joiner's fence off the outside face of the leg and shim it {fmt_in(apron_inset)} so the setback comes out "
           "right. Mark the legs as a set of four and label every joint.",
           focus=["Leg/front left", "Apron/front, level 1"], zoom="mortise")
    d.step(f"**Notch the top front and back aprons** for the crossbar: {fmt_in(stock_w)} wide and {fmt_in(stock_t)} deep, "
           "centred. Saw the two walls on the waste side of the line, chop out the waste with a chisel, and pare to a snug "
           "fit on the crossbar itself rather than to the pencil line.",
           focus=["Apron/front, top", "Crossbar"], zoom=False, marks=False)
    d.step("**Cut the shelves** from plywood, notch the corners with a jigsaw or handsaw, and drill pocket holes on the "
           "underside (2 per edge). Drill the 7/16\" hole in the centre of the crossbar.", focus=["Shelf/level 1", "Crossbar"])
    d.phase("Assemble")
    d.step("**Sand every part to 180 grit** before assembly and break the sharp edges.", picture=False)
    d.step("**Build the level modules.** For each shelf, glue and screw it between a front and a back apron, flat on "
           "the bench with the tops flush. At the top level, glue the crossbar into the notches of the top front and "
           "back aprons so it sits flush on top and at both outside faces.",
           focus=["Apron/front, level 1", "Apron/back, level 1", "Shelf/level 1"], as_built=True,
           hardware=[("Pocket screws", len(levels) * 4), ("Wood glue", 1)])
    d.step("**Build the two side frames.** Lay two legs on the bench with their outside faces down. Glue the tenons "
           "into the side aprons, then glue the aprons into the legs, "
           f"side aprons in place, resting each apron on a {fmt_in(apron_inset)} shim so it sits back from the face of "
           "the legs. Cut spacer blocks to the gaps between levels so every apron lands in the same spot.",
           add=["Leg", "Apron/left, *", "Apron/right, *"], hardware=[("Loose tenons", n_levels * 4), ("Wood glue", 1)])
    d.step("**Join the frames.** Stand one side frame up, glue and tenon the level modules into it, then add the second "
           "side frame. Clamp, check square by measuring the diagonals, and drive the pocket screws from each shelf "
           "into the side aprons.", add=modules, explode=(0, -14, 0),
           hardware=[("Loose tenons", n_levels * 4), ("Pocket screws", len(levels) * 4), ("Wood glue", 1)])
    d.phase("Finish and wire")
    d.step("**Stain and finish** before wiring (see Finish).", picture=False)
    d.step("**Wire it.** Pass the lamp pipe through the crossbar with a washer and locknut on each side, and assemble "
           "the socket following the kit (the ribbed, neutral wire goes to the silver screw). Clip the cord down the "
           "inside back corner, set the shade on top, and add felt pads and the anti-tip strap.",
           add=["Shade"], explode=(0, 0, 8),
           hardware=[("Lamp wiring kit and pipe", 1), ("LED bulb", 1), ("Cord clips", 6), ("Felt pads", 4)])
    d.notes = [
        "The apron setback leaves a shadow line, so a slightly misaligned apron doesn't show.",
        "Aprons join the legs with loose tenons, not pocket screws, because each shelf covers the inside face of its "
        "apron where a pocket hole would go. Tenons also register the parts, so the aprons can't slide while clamping. "
        f"Sizes are set by TENON_T, TENON_W, INTO_LEG and INTO_APRON at the top of the design; match them to your joiner.",
        "The crossbar is a housed lap: only the aprons are notched, because the crossbar is already thin (3/4\") and "
        "lies flat. Its end grain shows on the front and back top aprons, under the shade.",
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
