"""Shelf floor lamp: a square four-leg tower with open shelves and a box shade on top.

Built almost entirely from 1x2 S4S hardwood (actual 3/4" x 1-1/2"):
legs are two 1x2s glued face to face, and aprons and the crossbar are 1x2s cut
to length. Shelves are 3/4" plywood that sit inside the aprons, flush with their tops.
"""
from woodplan import Design, Material, Part, fmt_in

PARAMS = {
    "width": 11.0,           # outside width = depth (square footprint)
    "frame_height": 46.0,    # top of the wooden tower
    "shade_height": 16.0,
    "shelf_tops": [3.0, 18.0, 33.0],  # height of each shelf's top surface from the floor
    "stock_t": 0.75,         # actual thickness of the 1x2 stock
    "stock_w": 1.5,          # actual width of the 1x2 stock
    "panel_t": 0.75,         # plywood shelf thickness
    "apron_inset": 0.25,     # setback of aprons from the outside face of the legs
    "species": "Poplar",
}


def build(width, frame_height, shade_height, shelf_tops, stock_t, stock_w, panel_t, apron_inset, species):
    W = D = width
    leg = 2 * stock_t                  # two laminations
    if abs(leg - stock_w) > 1e-6:
        raise ValueError("legs are two laminations, so stock width must equal twice its thickness")
    apron_h = stock_w
    notch = leg - (apron_inset + stock_t)
    if notch <= 0:
        raise ValueError("apron inset + stock thickness must be less than the leg size")
    levels = sorted(shelf_tops)
    if levels[0] < apron_h:
        raise ValueError("lowest shelf is too low for its apron")

    d = Design(
        title="Shelf Floor Lamp",
        description=("Square tower lamp with three open shelves and a box shade. "
                     "Frame from 1x2 hardwood, shelves from 3/4\" plywood."),
        params=dict(width=width, frame_height=frame_height, shade_height=shade_height,
                    shelf_tops=", ".join(f"{z:g}\"" for z in levels), stock=f"1x2 {species} ({stock_t}\" x {stock_w}\")",
                    panel_t=panel_t, apron_inset=apron_inset),
    )
    d.add_material(Material("1x2", f"1x2 {species} S4S", "board", stock_t, stock_w, lengths=(72, 96),
                            color="#e2c391"))
    d.add_material(Material("ply", f"{fmt_in(panel_t)} birch plywood", "sheet", panel_t, sheet=(24, 24),
                            color="#ead2a6"))
    d.add_material(Material("shade", f"Box lampshade {W:g}\" x {D:g}\" x {shade_height:g}\" tall", "purchased",
                            color="#fff4d6", opacity=0.55, glow=True,
                            notes="Off-the-shelf square shades rarely come in this exact size; plan to build one (next design)."))

    # --- legs: two laminations each, glued along a joint parallel to the X axis
    for name, x0, y0 in [("front left", 0, 0), ("front right", W - leg, 0),
                         ("back left", 0, D - leg), ("back right", W - leg, D - leg)]:
        for i in range(2):
            d.add(Part("Leg lamination", (x0 + i * stock_t, y0, 0), (stock_t, leg, frame_height), "1x2",
                       tag=f"{name} leg, {i + 1}/2", grain="z", cut_extra=1.0,
                       notes="Glue two face to face; trim the pair to final length after the glue dries."))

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

    # --- shelves: fit inside the aprons, tops flush, corners notched around the legs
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

    # --- shade
    d.add(Part("Shade", (0, 0, frame_height), (W, D, shade_height), "shade", group="shade"))

    d.height_marks = [(z, "shelf") for z in levels] + [(frame_height, "frame top"),
                                                       (frame_height + shade_height, "shade top")]

    # --- hardware
    n_levels = len(levels) + 1
    d.add_hardware("1/4\" x 1-1/4\" fluted dowels", n_levels * 4 * 2 * 2, "Aprons to legs; buy a bag of 100")
    d.add_hardware("1-1/4\" coarse-thread pocket screws", len(levels) * 8, "Shelves to aprons")
    d.add_hardware("1-1/4\" fine-thread pocket screws", 2, "Crossbar to top aprons")
    d.add_hardware("Wood glue (PVA, e.g. Titebond II)", 1)
    d.add_hardware("UL-listed lamp wiring kit: socket, 8-12 ft cord, plug", 1, "Pull-chain socket or a cord with an inline switch")
    d.add_hardware("1/8IP threaded lamp pipe, 4\" long, with 2 locknuts and 2 washers", 1, "Sets the bulb near mid-height of the shade")
    d.add_hardware("LED A19 bulb, 9 W or less (60 W equivalent)", 1, "Keep it cool near wood and fabric")
    d.add_hardware("Cord clips", 6, "Run the cord down the inside corner of a back leg")
    d.add_hardware("Felt pads or furniture glides", 4)
    d.add_hardware("Furniture anti-tip strap", 1, "Recommended: tall and narrow, about 1:5.6 base to height")
    d.add_hardware("Sandpaper 120/150/180 and finish (water-based poly or hardwax oil)", 1)

    lv = ", ".join(f"{z - apron_h:g}\"" for z in levels + [frame_height])
    d.steps = [
        f"**Check your stock.** Measure the actual 1x2s with calipers. The plan assumes {stock_t}\" x {stock_w}\". "
        "If yours differ, rerun with `--set stock_t=... --set stock_w=...`. Sight down each board and reject bowed or twisted ones.",
        "**Cut the leg laminations** (part A) to their rough length using a stop block.",
        "**Glue up the legs.** Spread glue on one face, clamp each pair every 6\" with the edges flush, and let it dry overnight. "
        "Scrape or sand the glue line, then gang the four legs together and trim both ends square to the final length.",
        "**Cut the aprons and crossbar** with a stop block so all 16 aprons are identical. This matters more than the exact number.",
        "**Drill dowel holes** in both ends of each apron and the matching holes in the legs, using a doweling jig. "
        f"Apron bottoms sit at {lv} from the floor. Mark the legs as a set of four and label every joint.",
        "**Cut the shelves** from plywood, notch the corners with a jigsaw or handsaw, and drill pocket holes on the underside (2 per edge). "
        "Drill the 7/16\" hole in the center of the crossbar and a pocket hole on the underside of each end.",
        "**Sand every part to 180 grit** before assembly and break the sharp edges. Sanding inside an assembled tower is miserable.",
        "**Build the level modules.** For each shelf, glue and screw it between a front and a back apron, flat on the bench with the tops flush. "
        "Do the same at the top level with the crossbar between the top front and back aprons.",
        "**Build the two side frames.** Lay two legs on the bench with their outside faces down. Glue and dowel the side aprons in place, "
        f"resting each apron on a {apron_inset}\" shim so it sits back from the face of the legs. "
        "Cut spacer blocks to the gaps between levels so every apron lands in the same spot.",
        "**Join the frames.** Stand one side frame up, glue and dowel the level modules into it, then add the second side frame. "
        "Clamp, and check that it is square by measuring the diagonals. Drive the pocket screws from each shelf into the side aprons.",
        "**Finish** the wood before wiring: 2-3 coats, with a light sanding between coats.",
        "**Wire it.** Pass the lamp pipe through the crossbar with a washer and locknut on each side, and assemble the socket following the kit "
        "(the ribbed, neutral wire goes to the silver screw). Clip the cord down the inside back corner, set the shade on top, "
        "and add felt pads and the anti-tip strap.",
    ]
    d.notes = [
        "The 1/4\" apron setback leaves a shadow line, so a slightly misaligned apron doesn't show.",
        "Aprons join the legs with dowels, not pocket screws, because each shelf covers the inside face of its apron where a pocket hole would go. "
        "If you own a Domino, 5 x 30 tenons can replace the dowels.",
        "Plywood shelves don't expand or shrink with humidity, and their edges are hidden inside the aprons. "
        "Solid wood would need room to move.",
        "Option: before gluing up the back-right leg, rout a 3/8\" x 1/4\" groove down the middle of one lamination's mating face. "
        "That makes a hidden channel for the cord.",
        "Electrical: use a UL-listed kit and an LED bulb. Make sure nothing presses on the cord.",
    ]
    return d


def details(design):
    p = design.params
    leg = 1.5
    inset = p["apron_inset"]
    first = float(p["shelf_tops"].split(",")[0].strip('" '))
    return [
        {"title": "FOOT & BASE APRON", "view": "front", "box": (-0.5, 4.5, -0.3, first + 1.0), "scale": 2,
         "dims": [("v", 0, first - 1.5, leg, 2.6), ("v", first - 1.5, first, 4.5, 4.9)]},
        {"title": "TOP CORNER, PLAN", "view": "top", "box": (-0.5, 4.5, -0.5, 3.5), "scale": 2,
         "dims": [("h", 0, leg, leg, -0.35), ("v", 0, inset, 3.0, 4.9), ("v", inset, inset + 0.75, 3.0, 4.9)]},
    ]
