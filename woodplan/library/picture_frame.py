"""Picture frame: a rabbeted moulding mitered at the corners and keyed with splines, sized from the glass.

Four pieces of 1x2 (ripped to 5/8" or 7/8" for slim frames; 1x3 for wide and big ones) with a rabbet along the back inside edge, mitered and glued,
then each corner is kerfed across and a thin contrasting spline glued in: the spline carries the
joint, since end grain to end grain holds almost nothing. The glass, an optional mat, the picture
and a backing board drop into the rabbet from behind and are held by framing points. A half-lapped
version is a variant: square cuts, stronger, the end grain shows on two edges.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Home"

PARAMS = {
    "glass_width": 8.0,      # the glass (and backing) you buy: the frame is sized from it
    "glass_height": 10.0,
    "mat_opening": None,     # (w, h) of the window in a mat, or None for no mat
    "joint": "spline",       # "spline" (mitered, keyed with splines) or "half_lap"
    "frame_width": "standard",  # face width: "slim" 5/8", "thin" 7/8", "standard" 1-1/2", "wide" 2-1/2" (see WIDTHS)
    "rabbet_width": None,    # how far the rabbet runs under the face (the lip over the glass edge); None: 1/4" slim, else 3/8"
    "rabbet_depth": 0.375,   # room for glass, mat, picture and backing
    "species": "Walnut",
    "spline_species": "Hard maple",
}

# The site offers every combination of these that builds: a size, a frame width and a joint.
OPTIONS = {
    "size": ("Size", [
        ("5x7", "5 x 7", dict(glass_width=5.0, glass_height=7.0, mat_opening=None)),
        ("8x10", "8 x 10", dict(glass_width=8.0, glass_height=10.0, mat_opening=None)),
        ("11x14", "11 x 14, matted for 8 x 10", dict(glass_width=11.0, glass_height=14.0, mat_opening=(7.5, 9.5))),
        ("lp", "LP jacket, 12-1/2\" square", dict(glass_width=12.5, glass_height=12.5, mat_opening=None)),
        ("16x20", "16 x 20", dict(glass_width=16.0, glass_height=20.0, mat_opening=None)),
    ]),
    "width": ("Frame width", [
        ("slim", "5/8\" slim", dict(frame_width="slim"), "glass up to 10\""),
        ("thin", "7/8\" thin", dict(frame_width="thin"), "glass up to 14\""),
        ("standard", "1-1/2\" standard", dict(frame_width="standard"), "glass up to 16\""),
        ("wide", "2-1/2\" wide", dict(frame_width="wide")),
    ]),
    "joint": ("Joint", [
        ("spline", "Miters, walnut", dict(joint="spline", species="Walnut")),
        ("half_lap", "Laps, oak", dict(joint="half_lap", species="White oak")),
    ]),
}

T = 0.75
GAP = 1 / 16          # clearance round the glass in the rabbet, each side
GLASS_T = 0.09        # 2 mm glass or 3/32" acrylic
MAT_T = 0.055         # 4-ply mat board
BACK_T = 0.125        # 1/8" hardboard
KERF = 0.125          # a full-kerf table saw blade, and the splines to fill it
GLASS_DENSITY = 0.09  # lb/in^3
BOARDS = [("1x2", 1.5), ("1x3", 2.5)]
# frame_width: (face width, board it comes from, longest glass side it suits). The narrow ones are ripped
# from a 1x2; past their limit the rails look and feel flimsy, and the wood behind the rabbet gets too thin.
WIDTHS = {"slim": (0.625, "1x2", 10.0), "thin": (0.875, "1x2", 14.0),
          "standard": (1.5, "1x2", 16.0), "wide": (2.5, "1x3", 24.0)}


def _clip(poly, keep):
    """Convex polygon `poly` [(x, z)] cut down to the half-planes in `keep`: [(a, b, c)] with a x + b z <= c."""
    for a, b, c in keep:
        out = []
        for i, p in enumerate(poly):
            q = poly[i - 1]
            fp, fq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
            if fq <= 1e-9:
                if fp <= 1e-9:
                    out.append(p)
                else:
                    t = fq / (fq - fp)
                    out.append((q[0] + t * (p[0] - q[0]), q[1] + t * (p[1] - q[1])))
            elif fp <= 1e-9:
                t = fq / (fq - fp)
                out += [(q[0] + t * (p[0] - q[0]), q[1] + t * (p[1] - q[1])), p]
        poly = out
        if not poly:
            break
    dedup = [p for i, p in enumerate(poly) if math.dist(p, poly[i - 1]) > 1e-6]
    return [(round(x, 5), round(z, 5)) for x, z in dedup]


def _halves(rect):
    x0, z0, x1, z1 = rect
    return [(-1, 0, -x0), (1, 0, x1), (0, -1, -z0), (0, 1, z1)]


def build(glass_width, glass_height, mat_opening, joint, frame_width, rabbet_width, rabbet_depth, species,
          spline_species):
    sp, ks = wood(species), wood(spline_species)
    gw, gh = glass_width, glass_height
    if not (3 <= min(gw, gh) and max(gw, gh) <= 24):
        raise ValueError("glass 3\" to 24\" a side: past 24\" use wider, deeper moulding than a 1x3")
    if joint not in ("spline", "half_lap"):
        raise ValueError("joint is \"spline\" or \"half_lap\"")
    if frame_width not in WIDTHS:
        raise ValueError(f"frame_width is one of {', '.join(WIDTHS)}")
    W, key, longest = WIDTHS[frame_width]
    board_w = dict(BOARDS)[key]
    ripped = W < board_w
    if max(gw, gh) > longest:
        raise ValueError(f"a {fmt_in(W)} frame suits glass up to {fmt_in(longest)} a side; pick a wider frame")
    if rabbet_width is None:
        rabbet_width = 0.25 if W < 0.75 else 0.375
    if not 0.25 <= rabbet_width <= 0.5:
        raise ValueError("rabbet width 1/4\" to 1/2\"")
    if W - rabbet_width < 0.375 - 1e-6:
        raise ValueError(f"rabbet width at most {fmt_in(W - 0.375)} on a {fmt_in(W)} frame, to leave 3/8\" of wood behind it")
    stack = GLASS_T + (MAT_T if mat_opening else 0) + 0.02 + BACK_T   # 0.02: the picture itself
    if not stack + 0.03 <= rabbet_depth <= T / 2 + 1e-6:
        raise ValueError(f"rabbet depth {fmt_in(stack + 0.03, 32)} (glass, mat, picture, backing) to {fmt_in(T / 2)} "
                         "(leave half the stock in front)")
    if mat_opening and not (mat_opening[0] <= gw - 2 and mat_opening[1] <= gh - 2):
        raise ValueError("the mat window should leave at least a 1\" border all round")
    rw, rd = rabbet_width, rabbet_depth
    RW, RH = gw + 2 * GAP, gh + 2 * GAP              # the hole in the back, where the glass drops in
    OW, OH = RW - 2 * rw + 2 * W, RH - 2 * rw + 2 * W   # outside
    sight = (RW - 2 * rw, RH - 2 * rw)                # what you see through the front
    shown = mat_opening or sight
    lap = joint == "half_lap"

    d = Design(
        title="Picture Frame",
        description=(f"{sp.name} frame" + (f", {fmt_in(W)} moulding," if ripped else "")
                     + f" for {fmt_in(gw)} x {fmt_in(gh)} glass"
                     + (f", matted to a {fmt_in(mat_opening[0])} x {fmt_in(mat_opening[1])} window" if mat_opening else "")
                     + ". " + ("Half-lapped corners." if lap else
                               f"Mitered corners keyed with {ks.name.lower()} splines.")
                     + " Glass, picture and backing drop into a rabbet from behind."),
        species=sp.name, stain="Clear",
        params=dict(glass=f"{fmt_in(gw)} x {fmt_in(gh)}", outside=f"{fmt_in(OW)} x {fmt_in(OH)}",
                    opening=f"{fmt_in(sight[0])} x {fmt_in(sight[1])} through the front",
                    mat=f"{fmt_in(mat_opening[0])} x {fmt_in(mat_opening[1])} window" if mat_opening else "none",
                    stock=f"{key} {sp.name}" + (f", ripped to {fmt_in(W)}" if ripped else ""), joint="half laps" if lap else f"miters, {ks.name.lower()} splines",
                    rabbet=f"{fmt_in(rw)} wide x {fmt_in(rd)} deep"),
    )
    d.add_material(Material(key, f"{key} {sp.name} S4S", "board", T, board_w, lengths=(48, 72, 96),
                            color=sp.color, density=sp.density))

    # The frame stands in the X-Z plane, front face at y = 0, the rabbet in the back (y = T).
    # Top rail and right stile are the bottom rail and left stile turned 180 deg about the frame's centre,
    # which keeps the rabbet at the back: they are the same part.
    centre = (OW / 2, T / 2, OH / 2)
    turn = dict(rotate=[("y", 180)], pivot=centre)
    rabbet = _halves((W - rw, W - rw, OW - W + rw, OH - W + rw))     # (x, z) of the rabbet, frame coordinates
    a = math.floor(0.75 * W * 16) / 16                             # spline legs, along each outside edge
    kerf_w = ((T - KERF) / 2, (T + KERF) / 2)

    if not lap:
        rail_xz = [(0, 0), (OW, 0), (OW - W, W), (W, W)]
        stile_xz = [(0, 0), (W, W), (W, OH - W), (0, OH)]
        kerfs = [_clip([(0, 0), (a, 0), (0, a)], []), _clip([(OW, 0), (OW, a), (OW - a, 0)], []),
                 _clip([(0, OH), (0, OH - a), (a, OH)], [])]

        def feats(piece, uv):
            out = [dict(type="pocket", pts=[uv(x, z) for x, z in _clip(piece, rabbet)], w=(T - rd, T),
                        label=f"Rabbet {fmt_in(rw)} x {fmt_in(rd)} deep, back face, along the inside edge")]
            for k in kerfs:
                pts = _clip(k, _edges(piece))
                if len(pts) >= 3:
                    out.append(dict(type="pocket", pts=[uv(x, z) for x, z in pts], w=kerf_w,
                                    label=f"Spline kerf {fmt_in(KERF)} wide, centred, {fmt_in(a / math.sqrt(2))} "
                                          "deep across each corner (cut after glue-up)"))
            return out
        rail_f = feats(rail_xz, lambda x, z: (x, z))
        stile_f = feats(stile_xz, lambda x, z: (z, x))
        miter = "45 deg miter both ends, long point on the outside edge"
        d.add(
            Part("Rail", (0, 0, 0), (OW, T, W), key, tag="bottom", grain="x", thick="y", shape="prism",
                 profile=rail_xz, features=rail_f, notes=f"{miter}; {fmt_in(OW)} long point to point"),
            Part("Rail", (0, 0, 0), (OW, T, W), key, tag="top", grain="x", thick="y", shape="prism",
                 profile=rail_xz, features=rail_f, notes=f"{miter}; {fmt_in(OW)} long point to point", **turn),
            Part("Stile", (0, 0, 0), (W, T, OH), key, tag="left", grain="z", thick="y", shape="prism",
                 profile=[(z, x) for x, z in stile_xz], features=stile_f,
                 notes=f"{miter}; {fmt_in(OH)} long point to point"),
            Part("Stile", (0, 0, 0), (W, T, OH), key, tag="right", grain="z", thick="y", shape="prism",
                 profile=[(z, x) for x, z in stile_xz], features=stile_f,
                 notes=f"{miter}; {fmt_in(OH)} long point to point", **turn),
        )
        d.add_material(Material("spline", f"{fmt_in(KERF)} x 1-1/2\" {ks.name.lower()} strip, about 12\" long", "board",
                                KERF, 1.5, lengths=(12, 24), color=ks.color, density=ks.density,
                                notes="Rip it on the table saw to fit the kerf snugly, or buy hobby-shop strip"))
        # One triangle per corner, right angle at the outside corner, turned about that corner.
        spl = [(0, 0), (a, 0), (0, a)]
        for tag, (cx, cz), ang in (("bottom left", (0, 0), 0), ("bottom right", (OW, 0), -90),
                                   ("top right", (OW, OH), 180), ("top left", (0, OH), 90)):
            d.add(Part("Spline", (cx, kerf_w[0], cz), (a, KERF, a), "spline", tag=tag, grain="x", thick="y",
                       shape="prism", profile=spl, rotate=[("y", ang)] if ang else [], pivot=(cx, T / 2, cz),
                       group="splines", notes="Grain along the long edge, across the joint. Cut oversize, trim flush."))
    else:
        # Stiles run through on the face, as on a door: the rails are lapped on the front, the stiles on
        # the back, so in the corners the rail's back half carries the rabbet.
        rail_f = [dict(type="dado", at=[0, OW - W], w=W, depth=T / 2, face="near",
                       label=f"Half laps {fmt_in(W)} long x {fmt_in(T / 2)} deep, front face, both ends"),
                  dict(type="pocket", pts=[(W - rw, W - rw), (OW - W + rw, W - rw), (OW - W + rw, W), (W - rw, W)],
                       w=(T - rd, T),
                       label=f"Rabbet {fmt_in(rw)} x {fmt_in(rd)}, routed after glue-up")]
        stile_f = [dict(type="dado", at=[0, OH - W], w=W, depth=T / 2, face="far",
                        label=f"Half laps {fmt_in(W)} long x {fmt_in(T / 2)} deep, back face, both ends"),
                   dict(type="pocket", pts=[(W, W - rw), (OH - W, W - rw), (OH - W, W), (W, W)],
                        w=(T - rd, T), label=f"Rabbet {fmt_in(rw)} x {fmt_in(rd)}, routed after glue-up")]
        d.add(
            Part("Rail", (0, 0, 0), (OW, T, W), key, tag="bottom", grain="x", thick="y", features=rail_f,
                 notes=f"Square ends, {fmt_in(OW)} long. Laps on the front face."),
            Part("Rail", (0, 0, 0), (OW, T, W), key, tag="top", grain="x", thick="y", features=rail_f,
                 notes=f"Square ends, {fmt_in(OW)} long. Laps on the front face.", **turn),
            Part("Stile", (0, 0, 0), (W, T, OH), key, tag="left", grain="z", thick="y", features=stile_f,
                 notes=f"Square ends, {fmt_in(OH)} long. Laps on the back face."),
            Part("Stile", (0, 0, 0), (W, T, OH), key, tag="right", grain="z", thick="y", features=stile_f,
                 notes=f"Square ends, {fmt_in(OH)} long. Laps on the back face.", **turn),
        )

    # What goes in the rabbet, front to back: glass, mat, (picture), backing.
    gx, gz = W - rw + GAP, W - rw + GAP
    y = T - rd
    d.add_material(Material("glass", f"Glass or acrylic, {fmt_in(gw)} x {fmt_in(gh)}, 2 mm (3/32\")", "purchased",
                            color="#bfd8e0", opacity=0.25, density=GLASS_DENSITY,
                            notes="Hardware stores cut both to size. Acrylic is lighter and won't shatter; "
                                  "get UV-filtering if the picture matters."))
    d.add(Part("Glass", (gx, y, gz), (gw, GLASS_T, gh), "glass", group="glazing"))
    y += GLASS_T
    if mat_opening:
        mw, mh = mat_opening
        d.add_material(Material("mat", f"Mat board {fmt_in(gw)} x {fmt_in(gh)}, window {fmt_in(mw)} x {fmt_in(mh)}",
                                "purchased", color="#f4f1e8", density=0.03,
                                notes="Frame shops cut mats to order; precut ones come in the common sizes. "
                                      "The window is 1/4\" smaller than the print each way so it overlaps."))
        bx, bz = (gw - mw) / 2, (gh - mh) / 2
        d.add(Part("Mat", (gx, y, gz), (gw, MAT_T, gh), "mat", group="glazing", shape="prism", thick="y", grain="x",
                   profile=[(0, 0), (gw, 0), (gw, gh), (0, gh)],
                   features=[dict(type="pocket", pts=[(bx, bz), (bx + mw, bz), (bx + mw, bz + mh), (bx, bz + mh)],
                                  label="window")]))
        y += MAT_T
    y += 0.02
    d.add_material(Material("backing", f"Backing board, {fmt_in(gw)} x {fmt_in(gh)}, 1/8\" hardboard or acid-free foam board",
                            "purchased", color="#8b6f4e", density=0.036,
                            notes="Score and snap hardboard with a utility knife, or cut it on the table saw"))
    d.add(Part("Backing", (gx, y, gz), (gw, BACK_T, gh), "backing", group="glazing"))
    back_y = y + BACK_T
    d.height_marks = [(OH, "top")]

    # ------------------------------------------------------------- hardware
    per_side = lambda n: max(2, round(n / 4))
    points = 2 * per_side(gw) + 2 * per_side(gh)
    big = gw * gh > 200
    d.add_hardware("Flexible framing points (or glazier's push points)", points,
                   "Hold the backing in; about every 4\", two a side at least")
    if big:
        d.add_hardware("D-rings with #4 x 3/8\" screws", 2, "On the stiles, a third of the way down")
        d.add_hardware("Picture wire, 30 lb", 1, f"About {math.ceil((OW + 6) / 12)} ft")
    else:
        d.add_hardware("Sawtooth hanger with nails", 1, "Centred on the top rail")
    d.add_hardware("Felt or rubber bumpers, 3/8\"", 2, "Bottom back corners, so it hangs flat and doesn't mark the wall")
    d.add_hardware("Wood glue (PVA)", 1)

    d.add_tool("Combination square, tape measure, pencil", "Layout")
    if lap:
        d.add_tool("Table saw with a dado stack, or a miter saw with a depth stop", "Half laps; or a handsaw and chisel")
        d.add_tool("Router with a bearing-guided rabbeting bit", f"The rabbet, {fmt_in(rw)} wide, after glue-up")
        d.add_tool("Sharp 1/2\" chisel", "Squaring the routed rabbet's corners")
        d.add_tool("4 bar clamps or spring clamps", "Glue-up")
    else:
        d.add_tool("Router table with a straight bit, or a table saw", "The rabbet, along the whole board before mitering")
        d.add_tool("Miter saw with a stop block (or a miter sled)", "45 deg miters; check the angle on scrap first")
        d.add_tool("Band clamp (strap clamp) with corner blocks", "Glue-up: pulls all four miters at once")
        d.add_tool("Table saw with a spline jig (the Spline Jig in this library)",
                   "Spline kerfs; or cut them with a fine handsaw to a line")
        d.add_tool("Shooting board with a 45 deg fence (the Shooting Board in this library) and a hand plane",
                   "Truing miters that don't quite close", optional=True)
        d.add_tool("Flush-cut saw", "Trimming the splines")
    d.add_tool("Random orbit sander or sanding block, 120 to 220", "Sanding")
    d.add_tool("Framing point driver", "Driving the points; a flat screwdriver pushes them in too", optional=True)

    frame = ["Rail/bottom", "Rail/top", "Stile/left", "Stile/right"]
    d.phase("Prepare and cut")
    d.step(f"**Pick straight stock.** A frame shows every twist: sight down the {key}s and use the straightest "
           f"length. The four pieces need {fmt_in(2 * OW + 2 * OH)}; buy a foot more so you can cut a test corner first."
           + (f" Rip it to {fmt_in(W)} wide on the table saw (use a push stick: it's a narrow rip) and plane or "
              "sand the sawn edge; that edge goes inside, where the rabbet takes most of it." if ripped else ""),
           picture=False)
    if not lap:
        d.step(f"**Cut the rabbet along the whole board first,** while it's long and easy to hold: "
               f"{fmt_in(rw)} in from one edge and {fmt_in(rd)} deep, on the back face. Two passes on a router table "
               "or two table-saw cuts (one into the face, one into the edge).",
               focus=["Rail/bottom"], as_built=True, view="back",
               detail=((W + 0.4, T - rd / 2, W - rw / 2), 0.9, "back"))
        d.step(f"**Miter the four pieces.** Set the saw to 45 deg and check it on scrap: two offcuts should make a "
               f"square corner. Cut the rails {fmt_in(OW)} and the stiles {fmt_in(OH)}, long point to long point, "
               "rabbet down and inside. Use a stop block so each pair is identical; that matters more than the exact "
               f"length. The rabbet edges should measure {fmt_in(RW)} and {fmt_in(RH)}: the glass plus 1/16\" each side.",
               focus=frame, marks=False)
        d.phase("Glue up")
        d.step("**Dry-fit with the band clamp.** Every miter should close with no gap on the face. If one won't, "
               "a few strokes on the shooting board fix small errors; take them off the longer pair.",
               picture=False)
        d.step("**Glue the corners.** Size the end grain with a thin coat of glue, wait a minute, then glue again, "
               "pull the band clamp tight and check that the diagonals match. Wipe the squeeze-out with a damp rag, "
               "especially in the rabbet. Leave it a couple of hours.",
               add=frame, explode=(0, 0, 0), hardware=[("Wood glue", 1)])
        d.phase("Splines")
        d.step(f"**Cut the spline kerfs.** Set the blade {fmt_in(a / math.sqrt(2))} high and the fence so the kerf is "
               f"centred on the thickness. Stand the frame corner-down in the spline jig and push it through at each corner. "
               "The kerf stays well clear of the rabbet.",
               focus=frame, as_built=True, detail=((0, T / 2, a / 2), 0.8))
        d.step(f"**Glue in the splines,** grain along the long edge so it runs across the joint. Cut the triangles a "
               "little big, glue them home, and when dry trim them flush with the flush-cut saw and sand.",
               add=["Spline/bottom left", "Spline/bottom right", "Spline/top right", "Spline/top left"],
               explode=(0, -1.5, 0), hardware=[("Wood glue", 1)])
    else:
        d.step(f"**Cut the four pieces square,** rails {fmt_in(OW)} and stiles {fmt_in(OH)}, with a stop block "
               "so each pair matches.", focus=frame, marks=False)
        d.step(f"**Cut the half laps,** {fmt_in(W)} long and exactly half the thickness ({fmt_in(T / 2)}) deep: on the "
               "front face of the rails and the back face of the stiles, so the stiles run through on the face. Set the depth on scrap until two pieces lap "
               "flush, then make a few passes with the dado stack (or saw the shoulder and pare out the waste).",
               focus=frame, as_built=True, view="back")
        d.phase("Glue up")
        d.step("**Glue and clamp the laps,** one clamp across each corner, and check the diagonals match.",
               add=frame, hardware=[("Wood glue", 1)])
        d.step(f"**Rout the rabbet** with the frame face down: {fmt_in(rw)} wide, {fmt_in(rd)} deep, in two passes. "
               "The bit leaves round corners; square them with the chisel so the glass fits.",
               focus=frame, as_built=True, view="back")
    d.phase("Finish and fit")
    d.step("**Sand to 220 and finish.** Ease the outside edges. Leave the rabbet unfinished, or just sealed, so "
           "nothing off-gasses onto the picture.", picture=False)
    d.step("**Fit the glass and picture.** Clean both sides of the glass and drop it in, then "
           + ("the mat, " if mat_opening else "")
           + "the picture face down and the backing board. Press the framing points into the rabbet wall, "
             "just behind the backing, about every 4\".",
           add=["Glass"] + (["Mat"] if mat_opening else []) + ["Backing"], explode=(0, 4, 0), view="back",
           hardware=[("Flexible framing points", points)])
    if big:
        d.step(f"**Hang it.** Screw a D-ring to each stile a third of the way down and string the wire between them "
               "with a little slack. Stick a bumper on each bottom corner.",
               view="back", hardware=[("D-rings", 2), ("Picture wire", 1), ("Felt bumpers", 2)])
    else:
        d.step("**Hang it.** Nail the sawtooth hanger to the centre of the top rail on the back, and stick a "
               "bumper on each bottom corner.", view="back",
               hardware=[("Sawtooth hanger", 1), ("Felt bumpers", 2)])
    d.notes = [
        f"Sized from the glass: the rabbet hole is the glass plus 1/16\" each side. The front opening is "
        f"{fmt_in(sight[0])} x {fmt_in(sight[1])}, so the lip covers {fmt_in(rw - GAP)} of each edge of "
        + ("the mat." if mat_opening else "the picture: leave that much border, or use a mat."),
        (f"Order the mat {fmt_in(gw)} x {fmt_in(gh)} outside with a {fmt_in(shown[0])} x {fmt_in(shown[1])} window: "
         "1/4\" smaller than the print each way, so it overlaps the edges." if mat_opening else
         f"A mat keeps the picture off the glass, which is kinder to photos and prints. Order it {fmt_in(gw)} x "
         f"{fmt_in(gh)} outside with a window 1/4\" smaller than the print each way; it fits behind the glass."),
        "Buy the glass first and measure it: \"8 x 10\" glass can be 1/32\" either way, and the frame should fit "
        "what you have.",
        "Splines are what hold a mitered frame together: a glued miter alone is end grain to end grain and "
        "breaks with a knock. Half laps need no splines and are stronger, but the end grain shows on the edges.",
        (f"A {fmt_in(W)} frame is a 1x2 ripped down, for a lighter, gallery look. It suits glass up to "
         f"{fmt_in(longest)}; handle the glued frame gently until the splines are in." if ripped else
         f"A {fmt_in(W)} frame is a full-width {key}; it suits glass up to {fmt_in(longest)}. Narrower frames are "
         "ripped from a 1x2 (5/8\" for glass to 10\", 7/8\" to 14\"); 16 x 20 and up needs the 2-1/2\" 1x3."),
    ]
    return d


def _edges(poly):
    """Half-planes (a, b, c), a x + b z <= c, bounding a counter-clockwise convex polygon [(x, z)]."""
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])) < 0:
        poly = poly[::-1]
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, b = q[1] - p[1], p[0] - q[0]          # outward normal of a counter-clockwise edge
        out.append((a, b, a * p[0] + b * p[1]))
    return out
