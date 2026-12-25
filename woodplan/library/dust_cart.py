"""Dust cart: a rolling stand for a shop vac and a cyclone separator, with the auto switch and power.

The vac (a DeWalt DXV04T, 4 gallons) rides low between the posts and slides out the front; a 5-gallon
bucket with an Oneida Dust Deputy 2.5 cyclone on its lid sits on a slatted shelf above, held in a
collar. The cyclone drops almost all the chips into the bucket before they reach the vac, so the vac's
filter stays clean and its suction stays up. An automatic vacuum switch and an outlet strip on the
side start the vac with whatever tool is plugged in. In front of the bucket a box pulls out the
front for nozzles and adapters. Built from 2x4 and 1x6 only, with square crosscuts.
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

T1, TH, W4, W6 = 0.75, 1.5, 3.5, 5.5
CLR = 0.125       # round the sliding box


def build(vac, bucket, cyclone_h, caster_height, species):
    sp = wood(species)
    vw, vl, vh = vac
    bd, bh = bucket
    z0 = caster_height
    W = math.ceil((vw + 0.5 + 2 * (TH + T1)) * 4) / 4          # posts and lower rails each side
    if W - 4 * TH < bd:
        W = math.ceil((bd + 4 * TH) * 4) / 4
    gap = W - 4 * TH                          # between the collar sides
    box_w = W - 2 * TH - 2 * CLR              # the box: between the front posts, riding on the shelf rails
    box_d = 2 * W6                            # two 1x6 bottom boards, front to back
    bxx = TH + CLR                            # its left side
    stop_y = box_d + CLR                      # the front bucket rest behind it is its stop
    by0 = stop_y + TH
    by1 = by0 + gap
    D = by1                                   # the gate goes on outside the back posts
    if D < vl + 2.0:
        raise ValueError("the vac is longer than the cart: check `vac`")
    zf = z0 + TH + T1                         # floor slats' top: the vac stands here
    rail_lo = zf + vh + 0.75                  # shelf rails' bottom
    zr = rail_lo + W4                         # shelf rails' top: the box rides on them
    zs = zr + TH                              # the bucket rests' top: the bucket stands here
    box_h = T1 + 2 * W6                       # a 1x6 bottom and walls two 1x6s high
    collar = (zs + bh - 0.5 - W4, zs + bh - 0.5)   # just under the bucket's rim, where it's widest
    if collar[0] - zr < box_h + 0.25:
        raise ValueError("the box doesn't clear the collar: check `bucket`")
    top = collar[1]
    d = Design(
        title="Dust Cart",
        description=(f"{fmt_in(W)} x {fmt_in(D)} rolling stand for a shop vac below and a bucket cyclone above, "
                     "with a pull-out accessory box and the auto switch on the side. 2x4 and 1x6 only."),
        species=sp.name, stain="Clear",
        params=dict(footprint=f"{fmt_in(W)} x {fmt_in(D)}", height=f"{fmt_in(top)} to the frame, about "
                    f"{fmt_in(zs + bh + 1 + cyclone_h)} to the cyclone's top",
                    vac_bay=f"{fmt_in(W - 2 * TH - 2 * T1)} W x {fmt_in(rail_lo - zf)} H",
                    box=f"{fmt_in(box_w - 2 * T1)} W x {fmt_in(box_d - 2 * T1)} D x {fmt_in(2 * W6)} H inside",
                    bucket=f"{fmt_in(gap)} collar, 5-gallon"),
    )
    d.add_material(Material("2x4", f"2x4 {sp.name}", "board", TH, W4, lengths=(48, 72, 96), color=sp.color,
                            density=sp.density, notes="Straight ones for the posts"))
    d.add_material(Material("1x6", f"1x6 {sp.name} S4S", "board", T1, W6, lengths=(48, 72, 96), color=sp.color,
                            density=sp.density))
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
    for i, y in enumerate((W4, D - W4 - W6)):       # between the posts, which stand on the base sides
        d.add(Part("Floor slat", (0, y, z0 + TH), (W, W6, T1), "1x6", tag=str(i + 1), grain="x",
                   group="floor", notes="Two screws into each base side: the slats tie the base together and keep "
                                        "it square."))
    post_h = top - z0 - TH
    for tag, x, y in (("front left", 0, 0), ("front right", W - TH, 0), ("back left", 0, D - W4),
                      ("back right", W - TH, D - W4)):
        d.add(Part("Post", (x, y, z0 + TH), (TH, W4, post_h), "2x4", tag=tag, grain="z", thick="x", **g,
                   notes="On the base sides, the wide face to the side; screwed up into from below."))
    for side, x in (("left", TH), ("right", W - TH - T1)):
        d.add(Part("Lower rail", (x, 0, zf), (T1, D, W6), "1x6", tag=side, grain="y", thick="x", **g,
                   notes="Inside the posts: keeps the vac from wandering sideways."))
    for side, x in (("left", TH), ("right", W - 2 * TH)):
        d.add(Part("Shelf rail", (x, 0, rail_lo), (TH, D, W4), "2x4", tag=side, grain="y", thick="x", **g,
                   notes="On edge inside the posts."))
        d.add(Part("Collar side", (x, 0, collar[0]), (TH, D, W4), "2x4", tag=side, grain="y", thick="x", **g,
                   notes=f"On edge inside the posts: the two leave {fmt_in(gap)} for the bucket."))
    d.add(Part("Collar end", (2 * TH, stop_y, collar[0]), (gap, TH, W4), "2x4", tag="front", grain="x",
               thick="y", **g, notes="Between the collar sides: the bucket's front stop."))
    d.add(Part("Gate", (0, D, collar[0]), (W, TH, W4), "2x4", grain="x", thick="y", group="gate",
               notes="Across the back posts' back edges: the back of the collar and the handle. A bolt through the "
                     "left end is its pivot; pull the pin at the right end and it swings down, and the bucket slides "
                     "out the back."))
    sw = W - 2 * TH
    sl = dict(group="shelf")
    for tag, y in (("front", stop_y), ("back", by1 - W4)):
        d.add(Part("Bucket rest", (TH, y, zr), (sw, W4, TH), "2x4", tag=tag, grain="x", **sl,
                   notes="Flat across the shelf rails. The front one is also the box's stop." if tag == "front"
                   else "Flat across the shelf rails."))
    # The box: a bottom of two 1x6s across, walls two 1x6s high on it. Its walls ride on the shelf rails' top
    # edges, between the front posts and under the collar sides.
    bx = dict(group="box")
    for tag, y in (("front", 0.0), ("back", W6)):
        d.add(Part("Box bottom", (bxx, y, zr), (box_w, W6, T1), "1x6", tag=tag, grain="x", **bx))
    ew = box_w - 2 * T1
    hole = [dict(type="slot", a=(ew / 2 - 1.75, W6 - 1.5), b=(ew / 2 + 1.75, W6 - 1.5), d=1.0,
                 label="Hand hole 1\" x 4-1/2\", centred, 1-1/2\" below the top")]
    for c, course in enumerate(("lower", "upper")):
        z = zr + T1 + c * W6
        for side, x in (("left", bxx), ("right", bxx + box_w - T1)):
            d.add(Part("Box side", (x, 0, z), (T1, box_d, W6), "1x6", tag=f"{course} {side}", grain="y",
                       thick="x", **bx))
        for end, y in (("front", 0.0), ("back", box_d - T1)):
            handle = course == "upper" and end == "front"
            d.add(Part("Box end", (bxx + T1, y, z), (ew, T1, W6), "1x6", tag=f"{course} {end}", grain="x",
                       thick="y", shape="prism", profile=[(0, 0), (ew, 0), (ew, W6), (0, W6)],
                       features=hole if handle else [], **bx,
                       notes="The hand hole: pull it out and carry it to the bench." if handle else ""))
    # Power on the right shelf rail's outside face, between the posts: the strip finishes flush with them.
    px = W - TH
    d.add(Part("Outlet strip", (px, W4 + 0.5, rail_lo + (W4 - 1.75) / 2), (1.5, 11.0, 1.75), "strip", grain="y",
               group="power"),
          Part("Vacuum switch", (px, W4 + 12.0, rail_lo - 0.25), (2.0, 4.0, 4.0), "switch", grain="y", group="power"))
    # The gate pivots on a bolt through its left end and the post, and a pin at the right end latches it.
    # Both sit 3/4" under the gate's top: hanging, the gate is then behind the left post, clear of the bucket,
    # and above the collar sides' screws.
    pin_z = collar[1] - 0.75
    d.add_material(Material("pivot", "3/8\" x 6\" hex bolt, two washers and a nylon lock nut", "purchased",
                            color="#9aa0a6", weight=0.25, notes="Snug the nut so the gate turns but doesn't rattle"))
    d.add_material(Material("pin", "3/8\" x 5\" pull pin: a hitch pin (no clip needed) or 3/8\" steel rod",
                            "purchased", color="#9aa0a6", weight=0.1,
                            notes="Tie it to the gate with a short cord so it can't wander"))
    d.add(Part("Gate pivot", (TH / 2 - 3 / 16, D + TH + 0.375 - 6.0, pin_z - 3 / 16), (0.375, 6.0, 0.375), "pivot",
               shape="cylinder", grain="y", group="gate"),
          Part("Gate pin", (W - TH / 2 - 3 / 16, D + TH + 0.5 - 5.0, pin_z - 3 / 16), (0.375, 5.0, 0.375), "pin",
               shape="cylinder", grain="y", group="gate"))
    for tag, (cx, cy) in {"front left": (W4 / 2, 2.0), "front right": (W - W4 / 2, 2.0),
                          "back left": (W4 / 2, D - 2.0), "back right": (W - W4 / 2, D - 2.0)}.items():
        r = 1.5
        wheel = [(1.75 + r * math.cos(math.pi + a * math.pi / 8), 1.5 + r * math.sin(math.pi + a * math.pi / 8))
                 for a in range(9)]
        prof = wheel + [(2.65, z0 - 0.25), (3.5, z0 - 0.25), (3.5, z0), (0, z0), (0, z0 - 0.25), (0.85, z0 - 0.25)]
        d.add(Part("Caster", (cx - 1.75, cy - 1.0, 0), (3.5, 2.0, z0), "caster", tag=tag, grain="x", thick="y",
                   shape="prism", profile=[(round(u, 4), round(v, 4)) for u, v in prof], group="casters"))

    d.screws("Base side", "Post", n=2, length=3.0)
    d.screws("Lower rail", "Post", n=2, length=1.5)
    d.screws("Shelf rail", "Post", n=2, length=3.0)
    d.screws("Collar side", "Post", n=2, length=3.0)
    d.screws("Collar side", "Collar end", n=2, length=3.0)
    d.screws("Floor slat", "Base side", n=2, length=1.5)
    d.screws("Bucket rest", "Shelf rail", n=2, length=3.0)
    d.screws("Box side", "Box end", n=2, length=1.5)
    d.screws("Box bottom", "Box side", n=2, length=1.5)
    d.screws("Box bottom", "Box end", n=2, length=1.5)
    d.glue("Box side", "Box end")
    d.glue("Box bottom", "Box side")
    d.glue("Box bottom", "Box end")
    longs = sum(1 for j in d.joints if j["kind"] == "screw"
                and sum((p - q) ** 2 for p, q in zip(j["a"], j["b"])) ** 0.5 > 2.5)
    shorts = sum(1 for j in d.joints if j["kind"] == "screw") - longs

    # The vac, bucket and cyclone.
    d.add_material(Material("vac", "Shop vac (DeWalt DXV04T)", "prop", color="#f2b705", weight=13.2))
    d.add_material(Material("vaclid", "Shop vac lid", "prop", color="#222222"))
    d.add_material(Material("bucket", "5-gallon bucket and lid", "prop", color="#e9e4d8", weight=2.5))
    d.add_material(Material("cyclone", "Cyclone separator (Oneida Dust Deputy 2.5)", "prop", color="#d43c2c",
                            weight=2.5))
    vx = (W - vw) / 2
    d.prop(Part("Shop vac", (vx, 0.5, zf), (vw, vl, vh - 3.0), "vac", grain="y", group="vac"),
           Part("Shop vac", (vx, 0.5, zf + vh - 3.0), (vw, vl, 3.0), "vaclid", tag="lid", grain="y", group="vac"))
    bcx, byc = W / 2, (by0 + by1) / 2
    d.prop(Part("Bucket", (bcx - bd / 2 + 0.4, byc - bd / 2 + 0.4, zs), (bd - 0.8, bd - 0.8, bh), "bucket",
                shape="cylinder", grain="z", group="cyclone"),
           Part("Cyclone", (bcx - 4.5, byc - 4.5, zs + bh + 1.0), (9.0, 9.0, cyclone_h), "cyclone", shape="cylinder",
                grain="z", group="cyclone"))

    d.add_hardware("#10 x 3\" construction screws", longs, "Base, posts, rails and collar")
    d.add_hardware("#8 x 1-1/2\" wood screws", shorts, "Slats, lower rails and box")
    d.add_hardware("#10 x 3/4\" pan-head screws or lag screws", 16, "Casters, four each")
    d.add_hardware("Wood glue (PVA)", 1, "The box")
    d.add_hardware("Paste wax", 1, "Under the box and on the shelf rails it slides on")
    d.add_hardware("Self-adhesive felt strip", 1, "Optional: inside the collar if the bucket rattles")
    d.add_hardware("Oneida Dust Deputy 2.5 cyclone, with a 5-gallon bucket and lid", 1,
                   "The DIY cyclone (about $55) plus any 5-gallon bucket, or the Deluxe kit with its bucket")
    d.add_hardware("Hose adapter, 1-7/8\" vac hose to 2-1/2\" cyclone port", 1, "Check your hose's cuff first")
    d.add_hardware("2-1/2\" cuffed vac hose, 6' or more", 1, "Cyclone inlet to the tool: the router table fence's "
                   "port is 2-1/2\"")
    d.add_hardware("Hose and cord hooks", 3, "Two on the back posts' outside faces (the gate hangs behind the left one); one on the front left post for the short vac hose")
    d.add_tool("Ryoba or other handsaw, with the saw guide", "Square crosscuts")
    d.add_tool("Drill, countersink and a 1\" spade or Forstner bit", "Screw holes; the box's hand hole")
    d.add_tool("3/8\" drill bit", "The gate's bolt hole (through the gate and the left post) and pin hole "
               "(through the gate and 3\" into the right post)")
    d.add_tool("Jigsaw or coping saw", "Between the hand hole's ends")
    d.add_tool("Square and clamps", "Holding the frame square while you screw it")

    d.phase("Cut")
    d.step(f"**Cut the 2x4s:** base sides, shelf rails and collar sides {fmt_in(D)}, two of each; four posts "
           f"{fmt_in(post_h)}; a collar end {fmt_in(gap)}; the gate {fmt_in(W)}; two bucket "
           f"rests {fmt_in(sw)}.",
           focus=["Base side/left", "Post/front left", "Collar end", "Gate", "Bucket rest/front"],
           marks=False)
    d.step(f"**Cut the 1x6s:** two floor slats {fmt_in(W)}, two lower rails {fmt_in(D)}; for the box, two bottoms {fmt_in(box_w)}, four sides {fmt_in(box_d)} and four "
           f"ends {fmt_in(ew)}. Drill and saw the hand hole in one end, the upper front.",
           focus=["Floor slat/1", "Lower rail/left", "Box bottom/front", "Box side/lower left",
                  "Box end/upper front"], marks=False)
    d.phase("Frame")
    d.step(f"**Base:** lay the two base sides flat and parallel, {fmt_in(W)} apart outside to outside. Screw the two floor "
           f"slats across them, {fmt_in(W4)} in from each end so the posts can stand on the base sides, two screws "
           "into each side. Check the "
           "diagonals match before the last screws.", add=["Base side", "Floor slat"])
    d.step("**Casters** under the base sides' ends, 2\" in, the braked pair at the front. Then stand the posts on "
           "the corners, wide faces to the sides, and screw up into each from below.", add=["Caster", "Post"],
           view="under")
    d.step(f"**Rails:** the 1x6 lower rails on the floor slats inside the posts; the 2x4 shelf rails on edge, their "
           f"bottoms {fmt_in(rail_lo - zf)} above the floor (a spacer stick makes it quick). Check the posts stay "
           "square as you go.", add=["Lower rail", "Shelf rail"])
    d.step(f"**Bucket rests:** two 2x4s flat across the shelf rails, screwed down with 3\" screws: the front one "
           f"{fmt_in(stop_y)} from the front (it stops the box), the back one flush with the back. The bucket's foot bridges the gap between them. "
           "The open front stretch of the shelf rails is the box's runway.", add=["Bucket rest"])
    d.step(f"**Collar:** the collar sides on edge inside the posts, their tops {fmt_in(collar[1] - zs)} above the "
           f"shelf, just under the bucket's rim; the front collar end between them, {fmt_in(gap)} from the back. Screw "
           "through the collar sides into its ends.", add=["Collar side", "Collar end"])
    d.step(f"**Gate:** clamp the gate across the back posts' back edges, flush with the collar sides' tops. "
           f"{fmt_in(0.75)} down from its top, over the centre of each post, drill {fmt_in(0.375)}: at the left right "
           "through the gate and the post, at the right through the gate and 3\" into the post. Bolt the left end "
           "with a washer each side and the lock nut, snug enough that the gate turns without flopping. Swing the "
           "gate up and push the pin in; tie the pin to the gate.",
           add=["Gate", "Gate pivot", "Gate pin"])
    d.phase("Box and power")
    d.step(f"**Box:** the two bottom boards side by side, the lower sides on them and the lower ends between, then the "
           f"upper course the same way, glued and screwed. Wax its underside and the shelf rails' tops, and "
           f"slide it in from the front, between the front posts, until it meets the front bucket rest. It clears the "
           f"collar sides by {fmt_in(collar[0] - zr - box_h)}.",
           add=["Box bottom", "Box side", "Box end"], explode=(0, -8, 0))
    d.step("**Power:** screw the outlet strip and vacuum switch to the outside of the right shelf rail, between the "
           "posts: the strip sits flush with them. Hooks on the back posts for the hose and cord, and one on the front "
           "left post for the short vac hose.", add=["Outlet strip", "Vacuum switch"])
    d.step("**Load it:** vac in from the front, hose inlet forward. Bucket and cyclone in the collar. Short hose from "
           "the cyclone's top outlet down the outside of the front left post (its hook keeps it clear of the box) "
           "to the vac; the long hose from the cyclone's side inlet to the tool. Plug "
           "the vac into the switch's vac outlet, the switch into the strip, the tool into the switch.", props=True)
    # How it moves in use: the 3D view plays these, and the steps below show where they end.
    box_parts = ("Box bottom", "Box side", "Box end")
    d.motion("Pull out the box").stage(*box_parts, move=(0, -(box_d - 2.5), 0))
    (d.motion("Empty the bucket")
     .stage("Gate pin", move=(0, 4.0, 0))
     .stage("Gate", "Gate pin", turn=("y", 90), pivot=(TH / 2, D, pin_z))
     .stage("Bucket", "Cyclone", move=(0, gap, 0)))
    d.motion("Roll out the vac").stage("Shop vac", move=(0, -(vl - 4.0), 0))
    d.phase("In use")
    d.step(f"**The box** pulls straight out the front by its hand hole; it has no stop, so the last "
           f"{fmt_in(2.5)} lifts it clear to take to the bench.", pose="Pull out the box")
    d.step("**Emptying the bucket:** unhook the short hose from the cyclone's top, pull the gate's pin and let it "
           "swing down on its bolt, then slide the bucket, cyclone and all, back off the rests and lift it down from shelf "
           "height. Put it back the same way, swing the gate up and pin it.", pose="Empty the bucket", view="back left")
    d.step("**The vac** rolls out the front for its filter or to use on its own: unplug it from the switch and "
           "unhook its hose first.", pose="Roll out the vac")
    d.height_marks = [(zs, "shelf"), (top, "collar")]
    d.notes = [
        "The vac's tank hardly fills with a cyclone in front of it: empty the bucket instead, when it's about "
        "two-thirds full. Unhook the short hose from the cyclone's top, pull the gate's pin and let it swing down, "
        "and slide the bucket, cyclone and all, back across the shelf: you pick it up at shelf height instead of "
        "lifting it over the collar. A full bucket of chips adds 10 lb or so up high, so roll the cart gently then.",
        f"Accessory box: {fmt_in(ew)} wide x {fmt_in(box_d - 2 * T1)} deep x {fmt_in(2 * W6)} tall inside, pulling out "
        "the front, for nozzles, brushes and adapters. It has no stop on the way out: lift it out and take it to the "
        "bench. Long wands won't fit: hang them on the back posts.",
        f"Bucket fit: 5-gallon buckets taper, about 10-1/4\" at the foot to 12\" at the rim. The collar is "
        f"{fmt_in(gap)} wide just under the rim, so measure yours there and add a strip of felt or a thin batten "
        "inside the collar if it rattles.",
        "Electrical: the RT0701C router draws about 6.5 A; check the vac's nameplate. Tool plus vac should stay under "
        "the switch's rating and your circuit's 15 A.",
        "Sizes: measure your vac and bucket and change `vac` and `bucket` before cutting.",
    ]
    return d


def details(design):
    return []
