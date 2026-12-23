"""Router cart: a rolling plywood base that carries a benchtop router table at a comfortable height.

Built around a Kreg PRS2100 benchtop router table, a compact router (Makita RT0701C) and a 4-gallon
shop vac (DeWalt DXV04T). The cart is a plywood box on total-lock casters, as small as the router
table's splayed feet allow: the vac stands in an open bay on the left, three drawers on the right
hold bits, the router and accessories, and two lidded boxes sit inside the router table's stand,
either side of the router. Saws hang on a rail across the back, the hose wraps on the left side,
and an outlet strip and automatic vacuum switch go on the right.

The router table's stand dimensions are estimates from photos: measure yours (`stand_*` parameters)
before cutting the stand boxes and foot blocks.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import plywood_for

CATEGORY = "Shop"

PARAMS = {
    "router_height": 39.0,     # router table surface above the floor: about 6" below your elbow
    "caster_height": 4.0,      # mounting height of the casters (3" wheels are about 4")
    "stand_height": 16.0,      # router table surface above the bottom of its feet
    "stand_feet": (28.25, 20.0),   # the router table stand's footprint at the feet, width x depth
    "stand_top": (24.0, 16.0),     # its table top
    "stretcher_top": 4.25,     # top of the stand's lower stretchers, above its feet
    "apron_bottom": 13.25,     # underside of the stand's apron rails, above its feet
    "vac": (13.0, 19.75, 15.25),   # shop vac width x length x height
    "species": "Birch",
}

T = 0.75          # 3/4" plywood: carcass, drawer fronts
TH = 0.5          # 1/2" plywood: drawer and stand-box sides
TQ = 0.25         # 1/4" plywood: back, drawer and box bottoms, lids
LEG = 1.75        # router table stand: leg and stretcher width (estimate)
SLIDE = 0.5       # side-mount drawer slide clearance, each side
SLIDE_L = 20.0    # drawer slide length (and drawer box depth)
MOTOR_D = 3.4     # compact router motor diameter
MOTOR_L = 7.0     # how far it hangs below the table top
AIR = 2.0         # clear air round the router motor
GAP = 1 / 16      # between drawer fronts
TENON_T, TENON_W, INTO_EDGE, INTO_FACE = 0.25, 1.0, 0.75, 0.375
# Drawer openings, bottom to top: (label, opening height). The top one holds the bit block.
DRAWERS = [("accessories", 6.25), ("router", 7.0), ("bits", 4.25)]
BIT_HOLE = 9 / 32  # a loose fit for 1/4" shanks


def build(router_height, caster_height, stand_height, stand_feet, stand_top, stretcher_top, apron_bottom, vac,
          species):
    ply = plywood_for(species)
    fw, fd = stand_feet
    tw, td = stand_top
    vw, vl, vh = vac
    top_z = router_height - stand_height          # the cart top, where the router table's feet stand
    W, D = math.ceil((fw + 0.5) * 4) / 4, math.ceil((max(fd, vl + 0.5) + 0.75) * 4) / 4
    case_d = D - TQ                                # sides, top and bottom; the back covers their back edges
    inner_h = top_z - caster_height - 2 * T
    if not 34 <= router_height <= 44:
        raise ValueError("router height 34\" to 44\": about 5-6\" below your elbow")
    if inner_h < vh + 1.0:
        raise ValueError(f"only {fmt_in(inner_h)} inside for a {fmt_in(vh)} vac: raise the router height or "
                         "use smaller casters")
    drawers = list(DRAWERS)                        # the bottom drawer takes up whatever height is left
    drawers[0] = (drawers[0][0], inner_h - sum(h for _, h in DRAWERS[1:]))
    if drawers[0][1] < 4:
        raise ValueError("not enough height for three drawers: raise the router height")

    bay = vw + 1.0                                 # vac bay, inside
    div_x = T + bay
    dbay0, dbay1 = div_x + T, W - T                # drawer bay, inside
    dbay = dbay1 - dbay0
    if dbay < 9:
        raise ValueError(f"drawer bay only {fmt_in(dbay)} wide: the vac takes too much of the width")
    z0, zb, zt = caster_height, caster_height + T, top_z - T

    d = Design(
        title="Router Cart",
        description=(f"Rolling base for a benchtop router table, {fmt_in(W)} x {fmt_in(D)}: the table surface at "
                     f"{fmt_in(router_height)}, a shop vac bay, three drawers and two boxes inside the table's stand."),
        species=ply.name, stain="Clear",
        params=dict(footprint=f"{fmt_in(W)} W x {fmt_in(D)} D (saws on the back add about 2\")",
                    cart_top=f"{fmt_in(top_z)} high", router_table=f"{fmt_in(router_height)} high",
                    vac_bay=f"{fmt_in(bay)} W x {fmt_in(inner_h)} H x {fmt_in(case_d)} D",
                    drawers=f"{fmt_in(dbay - 2 * SLIDE)} wide inside the slides; "
                            + ", ".join(f"{lab} {fmt_in(h)}" for lab, h in reversed(drawers)) + " openings"),
    )
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}", "sheet", T, sheet=(96, 48),
                            color=ply.color, density=ply.density))
    d.add_material(Material("ply12", f"1/2\" {ply.name.lower()}", "sheet", TH, sheet=(48, 48),
                            color=ply.color, density=ply.density, notes="A 4' x 4' half sheet"))
    d.add_material(Material("ply14", f"1/4\" {ply.name.lower()}", "sheet", TQ, sheet=(48, 48),
                            color=ply.color, density=ply.density, notes="A 4' x 4' half sheet"))
    d.add_material(Material("caster", "3\" total-lock swivel caster, plate mount, 150 lb or more", "purchased",
                            color="#3a3a3a", weight=1.0,
                            notes="Total-lock: the brake stops the swivel as well as the wheel, so the cart "
                                  "doesn't creep while you feed stock"))

    # ------------------------------------------------------------------ case
    case = dict(group="case")
    d.add(Part("Bottom", (0, 0, z0), (W, case_d, T), "ply", grain="x",
               notes="The casters bolt through it.", **case))
    d.add(Part("Top", (0, 0, zt), (W, case_d, T), "ply", grain="x",
               notes="The router table stands on it.", **case))
    for tag, x in (("left", 0.0), ("right", W - T)):
        d.add(Part("Side", (x, 0, zb), (T, case_d, inner_h), "ply", tag=tag, grain="z", **case))
    d.add(Part("Divider", (div_x, 0, zb), (T, case_d, inner_h), "ply", grain="z",
               notes="Between the vac bay and the drawers.", **case))
    vent = [dict(type="slot", a=(1.0 + T + 1.5, h), b=(T + bay - 1.5, h), d=0.75,
                 label="Vent slots behind the vac, 3/4\" wide") for h in (5.0, 8.0, 11.0)]
    back_h = top_z - z0
    d.add(Part("Back", (0, case_d, z0), (W, TQ, back_h), "ply14", grain="x", thick="y", shape="prism",
               profile=[(0, 0), (W, 0), (W, back_h), (0, back_h)], features=vent, **case,
               notes="Glued and nailed on: it squares the case. Vent slots behind the vac."))

    # Saw rail across the back, hose cleats on the left side.
    d.add(Part("Saw rail", (0, D, top_z - 3.5), (W, T, 3.0), "ply", grain="x", group="fit-out",
               notes="Screwed through the back into the sides' and divider's back edges. Hooks for saws."))
    for tag, zc in (("upper", top_z - 3.0), ("lower", z0 + 4.0)):
        d.add(Part("Hose cleat", (-T, case_d / 2 - 4.0, zc - 1.25), (T, 8.0, 2.5), "ply", tag=tag, grain="y",
                   group="fit-out", notes="Wrap the vac hose and cord round the pair."))

    # ------------------------------------------------------------------ drawers
    box_w = dbay - 2 * SLIDE
    end_w = box_w - 2 * TH
    front_x0, front_x1 = div_x, W                   # full overlay over the divider and right side
    z = zb
    cuts = []
    for i, (lab, h) in enumerate(drawers):
        box_h = h - 0.75
        bz = z + 0.25
        dx = dbay0 + SLIDE
        dr = dict(group="drawers")
        d.add(Part("Drawer bottom", (dx, 0, bz), (box_w, SLIDE_L, TQ), "ply14", tag=lab, grain="y", **dr))
        for side, x in (("left", dx), ("right", dx + box_w - TH)):
            d.add(Part("Drawer side", (x, 0, bz + TQ), (TH, SLIDE_L, box_h - TQ), "ply12", tag=f"{lab}, {side}",
                       grain="y", **dr))
        for end, y in (("front", 0.0), ("back", SLIDE_L - TH)):
            d.add(Part("Drawer end", (dx + TH, y, bz + TQ), (end_w, TH, box_h - TQ), "ply12", tag=f"{lab}, {end}",
                       grain="x", **dr))
        lo = z0 if i == 0 else z + GAP
        hi = top_z if i == len(drawers) - 1 else z + h - GAP
        d.add(Part("Drawer front", (front_x0, -T, lo), (front_x1 - front_x0, T, hi - lo), "ply", tag=lab, grain="x",
                   notes="Full overlay; screwed on from inside the box. A pull centred near the top.", **dr))
        cuts.append((lab, z, h, bz, box_h))
        z += h
    # Bit block in the top drawer: a grid of holes for 1/4" shanks.
    lab, oz, oh, bz, box_h = cuts[-1]
    bb_w, bb_d = end_w, 9.0
    cols, rows = int((bb_w - 1.0) // 1.5) + 1, int((bb_d - 1.0) // 1.5) + 1
    holes = [(0.5 + (bb_d - 1.0 - (rows - 1) * 1.5) / 2 + r * 1.5 + 0.0, 0.5 + (bb_w - 1.0 - (cols - 1) * 1.5) / 2 + c * 1.5)
             for r in range(rows) for c in range(cols)]
    d.add(Part("Bit block", (dbay0 + SLIDE + TH, SLIDE_L - TH - bb_d, bz + TQ), (bb_w, bb_d, T), "ply", grain="y",
               group="drawers", features=[dict(type="holes", at=holes, d=BIT_HOLE, each=False,
                                               label=f"{len(holes)} holes {fmt_in(BIT_HOLE, 32)}, 5/8\" deep, on a 1-1/2\" grid, "
                                                     f"{rows} rows of {cols}, centred")],
               notes=f"{len(holes)} bits; glued to the drawer bottom at the back, the front half left clear for wrenches."))

    # ------------------------------------------------------------------ boxes inside the stand
    kx0, ky0 = (W - fw) / 2, (case_d - fd) / 2
    xc, yc = W / 2, ky0 + fd / 2
    lean_y = (fd - td) / 2
    box_total = apron_bottom - stretcher_top - 1.5   # lifts in over the stretcher with room to tilt
    box_hh = box_total - TH                          # walls; the 1/2" lid sits on them
    at = stretcher_top + box_total                   # the box's top as it passes the legs
    opening = fd - 2 * LEG - 2 * lean_y * at / (stand_height - 1.0)
    sb_d = math.floor((opening - 0.75) * 4) / 4
    sb_x0 = kx0 + LEG + 0.25
    sb_w = math.floor((xc - MOTOR_D / 2 - AIR - sb_x0) * 4) / 4
    if sb_w < 5 or sb_d < 8 or box_hh < 4:
        raise ValueError("no room for boxes inside the router table's stand: check the stand_* measurements")
    sb = dict(group="stand boxes")
    for tag, x in (("left", sb_x0), ("right", W - sb_x0 - sb_w)):
        y0 = yc - sb_d / 2
        d.add(Part("Box bottom", (x, y0, top_z), (sb_w, sb_d, TQ), "ply14", tag=tag, grain="y", **sb))
        for wall, wx in (("outer", x if tag == "left" else x + sb_w - TH), ("inner", x + sb_w - TH if tag == "left" else x)):
            d.add(Part("Box side", (wx, y0, top_z + TQ), (TH, sb_d, box_hh - TQ), "ply12", tag=f"{tag}, {wall}",
                       grain="y", thick="x", shape="prism",
                       profile=[(0, 0), (sb_d, 0), (sb_d, box_hh - TQ), (0, box_hh - TQ)],
                       features=[dict(type="slot", a=(sb_d / 2 - 1.5, box_hh - TQ - 1.25),
                                      b=(sb_d / 2 + 1.5, box_hh - TQ - 1.25), d=1.0,
                                      label="Hand hole 1\" x 4\", centred, 1-1/4\" below the top")],
                       notes="Both sides get a hand hole, so the boxes are interchangeable.", **sb))
        for end, y in (("front", y0), ("back", y0 + sb_d - TH)):
            d.add(Part("Box end", (x + TH, y, top_z + TQ), (sb_w - 2 * TH, TH, box_hh - TQ), "ply12",
                       tag=f"{tag}, {end}", grain="x", **sb))
        d.add(Part("Box lid", (x, y0, top_z + box_hh), (sb_w, sb_d, TH), "ply12", tag=tag, grain="y",
                   notes="Lift-off; the cleats underneath keep it from sliding. Keeps the chips out.", **sb))
        for end, y in (("front", y0 + TH), ("back", y0 + sb_d - TH - 0.5)):
            d.add(Part("Lid cleat", (x + TH + 0.0625, y + 0.0625 if end == "front" else y - 0.0625,
                                     top_z + box_hh - 0.5), (sb_w - 2 * TH - 0.125, 0.5, 0.5), "ply12",
                       tag=f"{tag}, {end}", grain="x", **sb))

    # Foot blocks: an L inside each foot of the router table keeps it from walking.
    foot = LEG
    # The L wraps the inner corner of the foot: one arm against each inside face. Drawn for the front-left
    # foot with the corner at (foot, foot), and turned about that corner for the others.
    blk = [(0, foot), (foot, foot), (foot, 0), (foot + T, 0), (foot + T, foot + T), (0, foot + T)]
    for tag, (cx_, cy_, ang) in {"front left": (kx0 + foot, ky0 + foot, 0),
                                 "front right": (kx0 + fw - foot, ky0 + foot, 90),
                                 "back right": (kx0 + fw - foot, ky0 + fd - foot, 180),
                                 "back left": (kx0 + foot, ky0 + fd - foot, 270)}.items():
        d.add(Part("Foot block", (cx_ - foot, cy_ - foot, top_z), (foot + T, foot + T, T), "ply", tag=tag, grain="x",
                   thick="z", shape="prism", profile=blk, rotate=[("z", ang)] if ang else [],
                   pivot=(cx_, cy_, top_z), group="fit-out",
                   notes="Glued and screwed to the top, tight against the inside faces of the foot."))

    # Casters, inset under the corners.
    for tag, (cx, cy) in {"front left": (2.0, 2.0), "front right": (W - 2.0, 2.0),
                          "back left": (2.0, case_d - 2.0), "back right": (W - 2.0, case_d - 2.0)}.items():
        r = 1.5
        wheel = [(1.75 + r * math.cos(math.pi + a * math.pi / 8), 1.5 + r * math.sin(math.pi + a * math.pi / 8))
                 for a in range(9)]
        prof = wheel + [(1.75 + 0.9, z0 - 0.25), (3.5, z0 - 0.25), (3.5, z0), (0, z0), (0, z0 - 0.25),
                        (1.75 - 0.9, z0 - 0.25)]
        d.add(Part("Caster", (cx - 1.75, cy - 1.0, 0), (3.5, 2.0, z0), "caster", tag=tag, grain="x", thick="y",
                   shape="prism", profile=[(round(u, 4), round(v, 4)) for u, v in prof], group="casters"))

    # ------------------------------------------------------------------ the router table, router and vac
    d.add_material(Material("stand", "Router table stand, blue steel", "prop", color="#2350c8"))
    d.add_material(Material("rtop", "Router table top (Kreg PRS2100, 26 lb)", "prop", color="#c9ccd0", weight=26.0))
    d.add_material(Material("plate", "Insert plate", "prop", color="#1c1c1c"))
    d.add_material(Material("fence", "Router table fence", "prop", color="#b9bec4"))
    d.add_material(Material("router", "Compact router (Makita RT0701C)", "prop", color="#16878a", weight=4.5))
    d.add_material(Material("vac", "Shop vac (DeWalt DXV04T)", "prop", color="#f2b705", weight=13.2))
    d.add_material(Material("vaclid", "Shop vac lid", "prop", color="#222222"))
    rt = dict(group="router table")
    lh = stand_height - 1.0
    lean_x = (fw - tw) / 2
    ax, ay = math.degrees(math.atan2(lean_x, lh)), math.degrees(math.atan2(lean_y, lh))
    legs = []
    for sx in (0, 1):
        for sy in (0, 1):
            x = kx0 if sx == 0 else kx0 + fw - LEG
            y = ky0 if sy == 0 else ky0 + fd - LEG
            px, py = x + LEG / 2, y + LEG / 2
            legs.append(Part("Router table", (x, y, top_z), (LEG, LEG, lh), "stand", tag="leg", grain="z", thick="x",
                             rotate=[("y", ax if sx == 0 else -ax), ("x", -ay if sy == 0 else ay)],
                             pivot=(px, py, top_z), **rt))
    d.prop(*legs)
    sh = 3.0
    for tag, y in (("front", ky0 + 0.25), ("back", ky0 + fd - 0.5)):
        d.prop(Part("Router table", (kx0 + LEG, y, top_z + stretcher_top - sh), (fw - 2 * LEG, 0.25, sh), "stand",
                    tag=f"{tag} stretcher", grain="x", **rt))
    for tag, x in (("left", kx0 + 0.25), ("right", kx0 + fw - 0.5)):
        d.prop(Part("Router table", (x, ky0 + LEG, top_z + stretcher_top - sh), (0.25, fd - 2 * LEG, sh), "stand",
                    tag=f"{tag} stretcher", grain="y", **rt))
    tx0, ty0 = xc - tw / 2, yc - td / 2
    az = top_z + apron_bottom
    for tag, y in (("front", ty0 + 1.0), ("back", ty0 + td - 1.25)):
        d.prop(Part("Router table", (tx0 + 1.0, y, az), (tw - 2.0, 0.25, lh - apron_bottom), "stand", tag=f"{tag} apron",
                    grain="x", **rt))
    for tag, x in (("left", tx0 + 1.0), ("right", tx0 + tw - 1.25)):
        d.prop(Part("Router table", (x, ty0 + 1.25, az), (0.25, td - 2.5, lh - apron_bottom), "stand", tag=f"{tag} apron",
                    grain="y", **rt))
    d.prop(Part("Router table", (tx0, ty0, top_z + lh), (tw, td, 1.0), "rtop", tag="top", grain="x", **rt))
    py_c = ty0 + td / 2 - 1.0                        # plate a little forward of centre (from the photos)
    d.prop(Part("Router table", (xc - 11.75 / 2, py_c - 9.25 / 2, router_height), (11.75, 9.25, 0.04), "plate",
                tag="insert plate", grain="x", **rt))
    d.prop(Part("Router table", (xc - 14.0, py_c + 1.5, router_height), (28.0, 1.75, 4.25), "fence", tag="fence", grain="x", **rt))
    d.prop(Part("Router", (xc - MOTOR_D / 2, py_c - MOTOR_D / 2, top_z + lh - MOTOR_L), (MOTOR_D, MOTOR_D, MOTOR_L),
                "router", shape="cylinder", grain="z", **rt))
    vx, vy = T + (bay - vw) / 2, 0.5
    d.prop(Part("Shop vac", (vx, vy, zb), (vw, vl, vh - 3.0), "vac", grain="y", group="vac"),
           Part("Shop vac", (vx, vy, zb + vh - 3.0), (vw, vl, 3.0), "vaclid", tag="lid", grain="y", group="vac"))

    # ------------------------------------------------------------------ joinery
    for a in ("Side", "Divider"):
        for b in ("Bottom", "Top"):
            d.tenons(a, b, n=3, thick=TENON_T, width=TENON_W, into_b=INTO_FACE, into_a=INTO_EDGE)
    n_tenons = sum(1 for j in d.joints if j["kind"] == "tenon")
    d.glue("Back", "Side")
    d.glue("Drawer side", "Drawer end")
    d.glue("Drawer bottom", "Drawer side")
    d.screws("Drawer end/*front", "Drawer front", n=2, length=1.0)
    d.glue("Bit block", "Drawer bottom")
    d.glue("Box side", "Box end")
    d.glue("Box bottom", "Box side")
    d.glue("Lid cleat", "Box lid")
    d.screws("Hose cleat", "Side", n=2, length=1.25)

    d.add_hardware(f"Loose tenons, {fmt_in(TENON_T)} x {fmt_in(TENON_W)} x {fmt_in(INTO_EDGE + INTO_FACE)}", n_tenons,
                   "Sides and divider to the top and bottom. Check the depths against your joiner's settings: "
                   "3/8\" into the 3/4\" panel faces leaves 3/8\" of wood.")
    d.add_hardware("1/4\"-20 x 1-1/4\" carriage bolts, washers and nylon-insert nuts", 16, "Casters, 4 each")
    d.add_hardware(f"{fmt_in(SLIDE_L)} side-mount full-extension drawer slides (pair)", len(drawers),
                   "1/2\" clearance each side; 75 lb or more")
    d.add_hardware("Drawer pulls with screws", len(drawers))
    d.add_hardware("#8 x 1\" pan-head screws", 4 * len(drawers), "Fronts on from inside the boxes")
    d.add_hardware("#8 x 1-1/4\" wood screws", 4 + 8 + 4, "Hose cleats, foot blocks, saw rail")
    d.add_hardware("1\" (18 ga) brad nails", 1, "Back, drawer and box assembly, with glue")
    d.add_hardware("Screw-in hooks or saw hangers", 4, "On the saw rail")
    d.add_hardware("Outlet strip, 15 A, with a 12 or 14 gauge cord", 1, "On the right side. One cord to the wall")
    d.add_hardware("Automatic vacuum switch", 1, "On the right side. The router plugs into it, the vac into its vac "
                                                  "outlet. Check its rating covers both nameplates")
    d.add_hardware("Wood glue (PVA)", 1)

    d.add_tool("Track saw or circular saw with a straightedge guide", "Breaking down the plywood")
    d.add_tool("Table saw", "Ripping drawer and box parts to width; or the track saw", optional=True)
    d.add_tool("Loose-tenon joiner", "Case joints")
    d.add_tool("Drill, 9/32\" brad-point bit with a depth stop, 5/16\" bit, 3/4\" and 1\" Forstner bits",
               "Bit block, caster bolts, vent slot and hand-hole ends")
    d.add_tool("Jigsaw", "Between the drilled ends of the vent slots and hand holes")
    d.add_tool("Brad nailer, or hammer and nail set", "Back, drawers and boxes")
    d.add_tool("4 bar clamps, 30\" or longer; framing square", "Case glue-up")
    d.add_tool("Drawer slide jig or a spacer block", "Mounting the slides level", optional=True)

    # ------------------------------------------------------------------ steps
    case_parts = ["Bottom", "Top", "Side", "Divider"]
    d.phase("Cut")
    d.step(f"**Measure your router table first.** The stand sizes here come from photos: check the footprint at the feet "
           f"({fmt_in(fw)} x {fmt_in(fd)}), the height of the lower stretchers ({fmt_in(stretcher_top)}) and the underside "
           f"of the apron ({fmt_in(apron_bottom)}), and change them before cutting. Measure the vac too: it should fit "
           f"{fmt_in(vw)} x {fmt_in(vl)} x {fmt_in(vh)}.", picture=False)
    d.step(f"**Break down the 3/4\" sheet:** the top and bottom at {fmt_in(W)} x {fmt_in(case_d)}, two sides and the "
           f"divider at {fmt_in(case_d)} x {fmt_in(inner_h)}, the drawer fronts, saw rail, hose cleats, foot blocks and "
           "bit block. Mark the front edge of every case panel.", focus=case_parts, marks=False)
    d.step("**Cut the 1/2\" and 1/4\" parts:** drawer and stand-box sides and ends, bottoms, lids, cleats and the back.",
           picture=False)
    d.phase("Joinery")
    d.step(f"**Cut the mortises for {n_tenons} loose tenons:** three in each end of the sides and divider, and the "
           "matching ones in the top and bottom. Lay the top on the bottom, mark the side and divider positions on both "
           "at once, then cut. Keep the joiner's fence against the front edge every time.",
           focus=case_parts, zoom="mortise")
    d.step("**Drill and cut the vent slots** in the back: drill each end with the 3/4\" Forstner bit and jigsaw between. "
           "**Drill the bit block,** 9/32\" and 5/8\" deep with a depth stop, on a grid 1-1/2\" apart.",
           focus=["Back", "Bit block"])
    d.phase("Case")
    d.step("**Glue up the case.** Bottom on the bench, glue and tenons in, then the sides and divider, then the top. "
           "Clamp across at the front and back and check the diagonals match.",
           add=case_parts, explode=(0, 0, 6), hardware=[("Loose tenons", n_tenons), ("Wood glue", 1)])
    d.step("**Glue and nail on the back.** Square the case to it before the glue grabs: line it up with the top and "
           "one side, then nail every 4\" round the edges and into the divider.",
           add=["Back"], explode=(0, 6, 0), view="back", hardware=[("Brad nails", 1), ("Wood glue", 1)])
    d.step("**Bolt on the casters.** Lay the case on its back, set each caster 1/4\" in from the corners, mark and "
           "drill 5/16\" through the bottom, and drive the carriage bolts down from inside (the square necks bite into the "
           "plywood), with washers and nuts under the caster plates.",
           add=["Caster"], explode=(0, 0, -3), view="under", hardware=[("Carriage bolts", 16)])
    d.phase("Drawers")
    d.step(f"**Assemble the three drawer boxes:** ends between the sides, glued and nailed, then the bottom glued and "
           f"nailed underneath, which squares the box. Outside width {fmt_in(box_w)}: measure the bay "
           f"({fmt_in(dbay)}) and take off exactly what your slides need.",
           focus=["Drawer side/router*", "Drawer end/router*", "Drawer bottom/router"], as_built=True,
           hardware=[("Brad nails", 1), ("Wood glue", 1)])
    d.step("**Glue the bit block** into the back of the top drawer, against the back end.",
           focus=["Drawer bottom/bits", "Drawer side/bits*", "Drawer end/bits*", "Bit block"], as_built=True,
           hardware=[("Wood glue", 1)])
    d.step("**Mount the slides and put the drawers in.** Cabinet members on the divider and the right side, level, at "
           + ", ".join(f"{fmt_in(bz - zb + (TQ + bh) / 2)}" for _, _, _, bz, bh in cuts)
           + " above the bottom (the centre of each box side), drawer members centred on the box sides.",
           add=["Drawer bottom", "Drawer side", "Drawer end", "Bit block"], explode=(0, -8, 0),
           hardware=[(f"{fmt_in(SLIDE_L)} drawer slides", len(drawers))])
    d.step("**Hang the drawer fronts.** With the drawers in, stick each front on with double-sided tape, 1/16\" gaps "
           "between them, flush with the right side and the top. Pull the drawer and screw the front on from inside.",
           add=["Drawer front"], explode=(0, -4, 0), hardware=[("#8 x 1\" screws", 4 * len(drawers)),
                                                                ("Drawer pulls", len(drawers))])
    d.phase("Stand boxes")
    d.step(f"**Build the two stand boxes,** {fmt_in(sb_w)} x {fmt_in(sb_d)} x {fmt_in(box_hh)} tall: the hand holes "
           "first (two 1\" holes and a jigsaw cut), then ends between the sides, glued and nailed, and the bottom "
           "underneath. Glue the cleats under the lids so they drop inside the ends.",
           focus=["Box side/left*", "Box end/left*", "Box bottom/left", "Box lid/left", "Lid cleat/left*"],
           as_built=True, hardware=[("Brad nails", 1), ("Wood glue", 1)])
    d.phase("Fit out")
    d.step("**Screw on the saw rail and hose cleats,** and the outlet strip and vacuum switch on the right side, "
           "about 4\" below the top.", add=["Saw rail", "Hose cleat"],
           hardware=[("#8 x 1-1/4\" screws", 8), ("Saw hooks", 4), ("Outlet strip", 1), ("Vacuum switch", 1)])
    d.step("**Finish** with two coats of wipe-on polyurethane, more on the top. Wax the drawer and box bottoms.",
           picture=False)
    d.step("**Set the router table on the cart** and screw an L-shaped foot block inside each foot, snug against it, "
           "so it can't walk. Slide in the stand boxes over the side stretchers, and roll the vac into its bay "
           "with the hose inlet facing out.",
           add=["Foot block", "Box bottom", "Box side", "Box end", "Box lid", "Lid cleat"], hardware=[("#8 x 1-1/4\" screws", 8)])
    d.step("**In use:** lock all four casters, plug the router into the vacuum switch and the switch into the strip. "
           "The vac starts with the router.", props=True)

    d.height_marks = [(top_z, "cart top"), (router_height, "router table")]
    d.notes = [
        f"Height: the router table's surface is {fmt_in(router_height)}, about 6\" below the elbow of someone 6' tall. "
        "Stand at it with your arms at your sides before building: change `router_height` if it feels wrong.",
        f"The stand boxes lift in over the side stretchers through the open ends of the stand: {fmt_in(box_total)} "
        f"tall with the lid, so there's {fmt_in(apron_bottom - stretcher_top - box_total)} to spare. They leave "
        f"{fmt_in(AIR)} of air round the router motor and room to reach its height knob.",
        "Weight and tip check include the router table, router and vac (the stand's 26 lb top counts at "
        f"{fmt_in(router_height)}). Lock all four casters when routing.",
        "Electrical: the RT0701C draws about 6.5 A; check the vac's nameplate. Router plus vac should stay under the "
        "vacuum switch's rating and your circuit's 15 A.",
    ]
    return d


def details(design):
    return []
