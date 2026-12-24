"""Dust cart: a rolling stand for a shop vac and a cyclone separator, with the auto switch and power.

The vac (a DeWalt DXV04T, 4 gallons) rides low between the posts and slides out the front; a 5-gallon
bucket with an Oneida Dust Deputy 2.5 cyclone on its lid sits on a slatted shelf above, held in a
collar. The cyclone drops almost all the chips into the bucket before they reach the vac, so the vac's
filter stays clean and its suction stays up. An automatic vacuum switch and an outlet strip on the
side start the vac with whatever tool is plugged in. A frame of 2x2, 2x4 and 1x boards: square
crosscuts only.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Shop"

PARAMS = {
    "vac": (13.0, 19.75, 15.25),     # width x length x height (DeWalt DXV04T)
    "bucket": (12.0, 14.5),          # 5-gallon bucket: diameter at the rim x height
    "cyclone_h": 16.5,               # cyclone above the bucket's lid (Dust Deputy 2.5 kit: about 32" overall)
    "caster_height": 4.0,
    "species": "Douglas fir",
}

T1, TH, W2, W4, W6 = 0.75, 1.5, 1.5, 3.5, 5.5


def build(vac, bucket, cyclone_h, caster_height, species):
    sp = wood(species)
    vw, vl, vh = vac
    bd, bh = bucket
    z0 = caster_height
    W = math.ceil((vw + 0.5 + 2 * (TH + T1)) * 4) / 4          # posts and lower rails each side
    gap = W - 2 * TH - 2 * TH                                   # between the collar's 2x4s
    if gap < bd - 0.01:
        W = math.ceil((bd + 4 * TH) * 4) / 4
        gap = W - 4 * TH
    D = math.ceil((vl + 0.75 + 2 * TH) * 4) / 4
    zf = z0 + TH + T1                         # floor slats' top: the vac stands here
    rail_lo = zf + vh + 0.75                  # shelf rails' bottom
    zs = rail_lo + W4 + T1                    # shelf top: the bucket stands here
    collar = (zs + W6, zs + W6 + W4)          # on the 1x6 side walls
    top = collar[1]
    by1 = D - TH - T1                         # the bucket's back stop
    by0 = by1 - gap                           # its front stop
    d = Design(
        title="Dust Cart",
        description=(f"{fmt_in(W)} x {fmt_in(D)} rolling stand for a shop vac below and a bucket cyclone above, "
                     "with the auto switch and outlet strip on the side. 2x and 1x lumber, square cuts."),
        species=sp.name, stain="Clear",
        params=dict(footprint=f"{fmt_in(W)} x {fmt_in(D)}", height=f"{fmt_in(top)} to the frame, about "
                    f"{fmt_in(zs + bh + 1 + cyclone_h)} to the cyclone's top",
                    vac_bay=f"{fmt_in(W - 2 * TH - 2 * T1)} W x {fmt_in(rail_lo - zf)} H",
                    bucket=f"{fmt_in(bd)} collar, 5-gallon"),
    )
    for key, t, w, note in (("2x4", TH, W4, None), ("2x2", TH, W2, "Straight ones"),
                            ("1x4", T1, W4, None), ("1x6", T1, W6, None)):
        d.add_material(Material(key, f"{key} {sp.name}" + (" S4S" if key.startswith("1x") else ""), "board", t, w,
                                lengths=(48, 72, 96), color=sp.color, density=sp.density, notes=note))
    d.add_material(Material("caster", "3\" swivel caster, plate mount, two with brakes", "purchased",
                            color="#3a3a3a", weight=1.0))
    d.add_material(Material("strip", "Outlet strip, 15 A, 12 or 14 gauge cord", "purchased", color="#e8e8e8",
                            weight=1.0, notes="One cord to the wall"))
    d.add_material(Material("switch", "Automatic vacuum switch (i-Socket, Linder or similar)", "purchased",
                            color="#2a2a2a", weight=0.5,
                            notes="The tool plugs into it, the vac into its vac outlet. Check its rating covers "
                                  "both nameplates"))

    g = dict(group="frame")
    # x across, y front to back (the vac slides out at y = 0), z up.
    for side, x in (("left", 0.0), ("right", W - W4)):
        d.add(Part("Base side", (x, 0, z0), (W4, D, TH), "2x4", tag=side, grain="y", **g,
                   notes="Flat. The casters screw under its ends."))
    for end, y in (("front", 0.0), ("back", D - W2)):
        d.add(Part("Base end", (W4, y, z0), (W - 2 * W4, W2, TH), "2x2", tag=end, grain="x", **g,
                   notes="Between the sides; screwed through the sides into its ends. The floor slats do the bracing."))
    n = 3
    sg = (D - 2 * TH - n * W6) / (n - 1)
    for i in range(n):
        d.add(Part("Floor slat", (0, TH + i * (W6 + sg), z0 + TH), (W, W6, T1), "1x6", tag=str(i + 1), grain="x",
                   group="floor"))
    for tag, x, y in (("front left", 0, 0), ("front right", W - TH, 0), ("back left", 0, D - TH),
                      ("back right", W - TH, D - TH)):
        d.add(Part("Post", (x, y, z0 + TH), (TH, TH, top - z0 - TH), "2x2", tag=tag, grain="z", **g,
                   notes="Stands on the base frame; screwed up into from below."))
    for side, x in (("left", TH), ("right", W - TH - T1)):
        d.add(Part("Lower rail", (x, 0, zf), (T1, D, W4), "1x4", tag=side, grain="y", **g,
                   notes="Inside the posts: keeps the vac from wandering sideways."))
        d.add(Part("Shelf rail", (x, 0, rail_lo), (T1, D, W4), "1x4", tag=side, grain="y", **g))
    for side, x in (("left", TH), ("right", W - 2 * TH)):
        d.add(Part("Collar side", (x, 0, collar[0]), (TH, D, W4), "2x4", tag=side, grain="y", **g,
                   notes=f"On edge inside the posts: the two leave {fmt_in(gap)} for the bucket."))
    for end, y in (("front", by0 - T1), ("back", by1)):
        d.add(Part("Collar end", (2 * TH, y, collar[0]), (gap, T1, W4), "1x4", tag=end, grain="x", **g,
                   notes="Between the collar sides; the back one is the handle." if end == "back" else
                   "Between the collar sides: the bucket's front stop."))
    sw = W - 2 * TH
    sl = dict(group="shelf")
    for tag, y in (("front", 0.0), ("back", W6)):
        d.add(Part("Bin floor", (TH, y, zs - T1), (sw, W6, T1), "1x6", tag=tag, grain="x", **sl,
                   notes="Two 1x6s butted edge to edge: the solid floor of the accessory bin."))
    for i, y in enumerate((D - 2 * W6, D - W6)):
        d.add(Part("Shelf slat", (TH, y, zs - T1), (sw, W6, T1), "1x6", tag=str(i + 1), grain="x", **sl))
    # Accessory bin: 1x6 walls inside the posts under the collar, a 1x6 and 1x4 front, a low 1x6 back.
    bn = dict(group="bin")
    inner0, inner1 = TH + T1, W - TH - T1          # the side walls' inside faces
    for side, x in (("left", TH), ("right", W - TH - T1)):
        d.add(Part("Side wall", (x, 0, zs), (T1, D, W6), "1x6", tag=side, grain="y", thick="x", **bn,
                   notes="On the shelf boards, screwed to the posts; the collar side sits on it."))
    for tag, z, h, m in (("lower", zs, W6, "1x6"), ("upper", zs + W6, W4, "1x4")):
        d.add(Part("Front wall", (0, -T1, z), (W, T1, h), m, tag=tag, grain="x", thick="y", **bn,
                   notes="Screwed to the front posts and the side walls' front edges; the two boards finish level "
                         "with the collar. The vac still slides out below."))
    bin_d = by0 - T1                                          # back of the bin: the collar's front end
    d.add(Part("Bin back", (inner0, bin_d - T1, zs), (inner1 - inner0, T1, W6), "1x6", grain="x", thick="y", **bn,
               notes="On the bin floor's back edge, screwed through the side walls; stops small parts reaching "
                     "the bucket."))
    sb_z = zf + 7.0
    d.add(Part("Side board", (W, 0, sb_z), (T1, D, W6), "1x6", grain="y", group="power",
               notes="On the right posts, outside: the switch and outlet strip screw to it."))
    d.add(Part("Outlet strip", (W + T1, 2.0, sb_z + 1.0), (1.5, 11.0, 1.75), "strip", grain="y", group="power"),
          Part("Vacuum switch", (W + T1, 14.5, sb_z + 0.75), (2.0, 4.0, 4.0), "switch", grain="y", group="power"))
    for tag, (cx, cy) in {"front left": (W4 / 2, 2.0), "front right": (W - W4 / 2, 2.0),
                          "back left": (W4 / 2, D - 2.0), "back right": (W - W4 / 2, D - 2.0)}.items():
        r = 1.5
        wheel = [(1.75 + r * math.cos(math.pi + a * math.pi / 8), 1.5 + r * math.sin(math.pi + a * math.pi / 8))
                 for a in range(9)]
        prof = wheel + [(2.65, z0 - 0.25), (3.5, z0 - 0.25), (3.5, z0), (0, z0), (0, z0 - 0.25), (0.85, z0 - 0.25)]
        d.add(Part("Caster", (cx - 1.75, cy - 1.0, 0), (3.5, 2.0, z0), "caster", tag=tag, grain="x", thick="y",
                   shape="prism", profile=[(round(u, 4), round(v, 4)) for u, v in prof], group="casters"))

    d.screws("Base side", "Base end", n=2, length=3.0)
    d.screws("Base side", "Post", n=1, length=3.0)
    d.screws("Lower rail", "Post", n=2, length=1.5)
    d.screws("Shelf rail", "Post", n=2, length=1.5)
    d.screws("Collar side", "Post", n=2, length=2.5)
    d.screws("Collar side", "Collar end", n=2, length=3.0)
    d.screws("Floor slat", "Base side", n=2, length=1.25)
    d.screws("Shelf slat", "Shelf rail", n=2, length=1.25)
    d.screws("Bin floor", "Shelf rail", n=2, length=1.25)
    d.screws("Side wall", "Post", n=2, length=1.5)
    d.screws("Front wall", "Post", n=3, length=1.5)
    d.screws("Front wall", "Side wall", n=2, length=1.5)
    d.screws("Side wall", "Bin back", n=2, length=1.5)
    d.screws("Side board", "Post", n=2, length=1.5)

    # The vac, bucket and cyclone.
    d.add_material(Material("vac", "Shop vac (DeWalt DXV04T)", "prop", color="#f2b705", weight=13.2))
    d.add_material(Material("vaclid", "Shop vac lid", "prop", color="#222222"))
    d.add_material(Material("bucket", "5-gallon bucket and lid", "prop", color="#e9e4d8", weight=2.5))
    d.add_material(Material("cyclone", "Cyclone separator (Oneida Dust Deputy 2.5)", "prop", color="#d43c2c",
                            weight=2.5))
    vx = (W - vw) / 2
    d.prop(Part("Shop vac", (vx, 0.5, zf), (vw, vl, vh - 3.0), "vac", grain="y", group="vac"),
           Part("Shop vac", (vx, 0.5, zf + vh - 3.0), (vw, vl, 3.0), "vaclid", tag="lid", grain="y", group="vac"))
    bx, byc = W / 2, (by0 + by1) / 2
    d.prop(Part("Bucket", (bx - bd / 2 + 0.4, byc - bd / 2 + 0.4, zs), (bd - 0.8, bd - 0.8, bh), "bucket",
                shape="cylinder", grain="z", group="cyclone"),
           Part("Cyclone", (bx - 4.5, byc - 4.5, zs + bh + 1.0), (9.0, 9.0, cyclone_h), "cyclone", shape="cylinder",
                grain="z", group="cyclone"))

    d.add_hardware("#10 x 3\" construction screws", 24, "Base frame, posts to the base, collar")
    d.add_hardware("#8 x 1-1/2\" wood screws", 48, "Rails, walls and side board")
    d.add_hardware("#8 x 1-1/4\" wood screws", 24, "Slats")
    d.add_hardware("#10 x 3/4\" pan-head screws or lag screws", 16, "Casters, four each")
    d.add_hardware("Wood glue (PVA)", 1, "Base frame and post joints")
    d.add_hardware("Oneida Dust Deputy 2.5 cyclone, with a 5-gallon bucket and lid", 1,
                   "The DIY cyclone (about $55) plus any 5-gallon bucket, or the Deluxe kit with its bucket")
    d.add_hardware("Hose adapter, 1-7/8\" vac hose to 2-1/2\" cyclone port", 1, "Check your hose's cuff first")
    d.add_hardware("2-1/2\" cuffed vac hose, 6' or more", 1, "Cyclone inlet to the tool: the router table fence's "
                   "port is 2-1/2\"")
    d.add_hardware("Hose and cord hooks", 2, "On the back posts")
    d.add_tool("Ryoba or other handsaw, with the saw guide", "Square crosscuts")
    d.add_tool("Drill and countersink", "Screw holes")
    d.add_tool("Square and clamps", "Holding the frame square while you screw it")

    d.phase("Cut")
    d.step(f"**Cut everything square:** base sides {fmt_in(D)} from 2x4; four posts "
           f"{fmt_in(top - z0 - TH)} and two base ends {fmt_in(W - 2 * W4)} from 2x2; four 1x4 rails and two 2x4 collar sides {fmt_in(D)}; two 1x4 collar "
           f"ends {fmt_in(gap)}; 1x6 floor slats {fmt_in(W)}, three; four 1x6 shelf boards {fmt_in(sw)}; a 1x6 "
           f"side board {fmt_in(D)}; two 1x6 side walls {fmt_in(D)}, a 1x6 and a 1x4 front wall {fmt_in(W)}, a 1x6 bin back "
           f"{fmt_in(inner1 - inner0)}.", focus=["Base side/left", "Post/front left", "Shelf rail/left", "Collar end/front",
                                   "Floor slat/1", "Bin floor/front", "Side wall/left", "Front wall/upper"], marks=False)
    d.phase("Build")
    d.step("**Base frame:** ends between the sides, flat, glued and screwed through the sides with 3\" screws. Check "
           "the diagonals. Screw the floor slats across it.", add=["Base side", "Base end", "Floor slat"])
    d.step(f"**Casters** under the base sides' ends, 2\" in, the braked pair at the front. Then stand the posts on "
           "the corners and screw up into each from below with a 3\" screw.", add=["Caster", "Post"], view="under")
    d.step(f"**Rails:** the lower rails on the floor slats inside the posts, the shelf rails with their bottoms "
           f"{fmt_in(rail_lo - zf)} above the floor (a spacer stick makes it quick), screwed into the posts. Check the "
           "posts stay square as you go.", add=["Lower rail", "Shelf rail"])
    d.step("**Shelf:** two 1x6s butted together across the shelf rails at the front, the first flush with the posts' "
           "front faces: the bin floor. Two more 1x6s butted at the back for the bucket.", add=["Bin floor", "Shelf slat"])
    d.step("**Bin walls:** the 1x6 side walls on the shelf boards against the posts' inside faces, screwed into the "
           "posts. The front wall across the front posts, the 1x6 at the bottom level with the shelf's top, the 1x4 "
           "above it. "
           "The 1x6 bin back on the bin floor's back edge, screwed through the side walls.",
           add=["Side wall", "Front wall", "Bin back"])
    d.step(f"**Collar:** the 2x4 collar sides on edge on top of the side walls, screwed into the posts, then the "
           f"collar ends between them, {fmt_in(gap)} apart, the back one flush with the back.",
           add=["Collar side", "Collar end"])
    d.step("**Power:** screw the side board across the right posts, then the outlet strip and vacuum switch to it. "
           "Hooks on the back posts for the hose and cord.", add=["Side board", "Outlet strip", "Vacuum switch"])
    d.step("**Load it:** vac in from the front, hose inlet forward. Bucket and cyclone in the collar. Short hose from "
           "the cyclone's top outlet down to the vac; the long hose from the cyclone's side inlet to the tool. Plug "
           "the vac into the switch's vac outlet, the switch into the strip, the tool into the switch.", props=True)
    d.height_marks = [(zs, "shelf"), (top, "collar")]
    d.notes = [
        "The vac's tank hardly fills with a cyclone in front of it: empty the bucket instead, when it's about "
        "two-thirds full. A full bucket of chips adds 10 lb or so up high, so roll the cart gently then.",
        "Electrical: the RT0701C router draws about 6.5 A; check the vac's nameplate. Tool plus vac should stay under "
        "the switch's rating and your circuit's 15 A.",
        f"Accessory bin: {fmt_in(inner1 - inner0)} wide x {fmt_in(bin_d - T1)} deep x {fmt_in(W6 + W4)} tall, in front "
        "of the bucket, for nozzles, brushes and adapters. Long wands won't fit: hang them on the back posts.",
        "Sizes: measure your vac and bucket and change `vac` and `bucket` before cutting.",
    ]
    return d


def details(design):
    return []
