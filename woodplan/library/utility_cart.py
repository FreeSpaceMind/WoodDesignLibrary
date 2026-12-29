"""Utility cart: a rolling bench to the shop cart standard, with a tool plate in its top and two shelves.

A 2x4 frame on 3" locking casters, its top at 36" and overhanging 1-1/2" all round so it butts into any
other standard cart's top. The top is two layers: 1x boards across the frame, and on them 1x boards
framing a 16" x 24" tool plate that sits flush at the front. Leave the plate blank and it's a bench;
bolt a benchtop tool to another plate and it's that tool's stand. Hitch blocks on both sides couple it
to other carts, the standard rails on the sides and back take anything made for the tool wall, and
two slatted shelves hold bins. Built from 2x4 and 1x boards with square crosscuts, and one plywood plate.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan import shop_standard as S
from woodplan.finishes import plywood_for, species as wood

CATEGORY = "Shop"

PARAMS = {
    "species": "Douglas fir",
}

T1, TH, W2, W3, W4, W6, W8 = 0.75, 1.5, 1.5, 2.5, 3.5, 5.5, 7.25
SIDE, BACK = "1x3", ("1x8",)          # the top layer's boards round the plate: sets the top's size


def build(species):
    sp = wood(species)
    ply = plywood_for(species)
    o = S.TOP_OVERHANG
    tw, td = S.top_size(SIDE, BACK)               # the top, overhang included
    W, D = tw - 2 * o, td - 2 * o                 # the frame: the body's outside faces
    z0 = S.CASTER_H
    top = S.WORK_H
    sub_z = top - T1                              # the sub-top's surface
    under = sub_z - T1                            # its underside: the posts and top rails stop here
    zt = under - W4                               # top rails' bottom
    zm = 16.0                                     # mid shelf rails' bottom
    post_h = under - z0 - TH
    d = Design(
        title="Utility Cart",
        description=(f"{fmt_in(tw)} x {fmt_in(td)} rolling bench to the shop cart standard: top at {fmt_in(top)} "
                     "with a flush tool plate, hitch blocks both sides, tool-wall rails, two shelves. 2x4 and 1x "
                     "boards, square crosscuts."),
        species=sp.name, stain="Clear",
        params=dict(top=f"{fmt_in(tw)} x {fmt_in(td)} at {fmt_in(top)}",
                    tool_plate=f"{fmt_in(S.PLATE_W)} x {fmt_in(S.PLATE_D)}, flush at the front",
                    shelves=f"{fmt_in(W - 2 * TH)} wide: {fmt_in(zm - z0 - TH - T1)} and "
                            f"{fmt_in(zt - zm - W4 - T1)} clear",
                    couples="both sides", rails=f"sides and back, at {fmt_in(16)} and {fmt_in(24)}"),
    )
    board = lambda key, t, w, note="": d.add_material(Material(
        key, f"{key} {sp.name}" + ("" if key.startswith("2x") else " S4S"), "board", t, w, lengths=(48, 72, 96),
        color=sp.color, density=sp.density, notes=note))
    board("2x4", TH, W4, "Straight ones for the posts")
    board("1x2", T1, W2)
    board("1x3", T1, W3)
    board("1x4", T1, W4)
    board("1x6", T1, W6)
    board("1x8", T1, W8)
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}, a 2' x 4' project panel", "sheet", T1, sheet=(48, 24),
                            color=ply.color, density=ply.density, notes="The tool plate: two more plates from the rest"))
    d.add_material(Material("caster", "3\" total-lock swivel caster, plate mount", "purchased", color="#3a3a3a",
                            weight=1.0, notes="The standard: all four lock"))

    # x across, y front to back (front at y = 0), z up; the body (posts' outside faces) is 0..W, 0..D.
    g = dict(group="frame")
    for side, x in (("left", 0.0), ("right", W - W4)):
        d.add(Part("Base side", (x, 0, z0), (W4, D, TH), "2x4", tag=side, grain="y", **g,
                   notes="Flat. The casters screw under its ends; the posts stand on it."))
    slats = 2
    gap = (D - 2 * W4 - slats * W6) / (slats + 1)
    for i in range(slats):
        d.add(Part("Floor slat", (0, W4 + gap + i * (W6 + gap), z0 + TH), (W, W6, T1), "1x6", tag=str(i + 1),
                   grain="x", group="shelves", notes="Across the base sides, between the posts: the bottom shelf."))
    for tag, x, y in (("front left", 0, 0), ("front right", W - TH, 0), ("back left", 0, D - W4),
                      ("back right", W - TH, D - W4)):
        d.add(Part("Post", (x, y, z0 + TH), (TH, W4, post_h), "2x4", tag=tag, grain="z", thick="x", **g,
                   notes="On the base sides, the wide face to the side; screwed up into from below."))
    for side, x in (("left", TH), ("right", W - 2 * TH)):
        d.add(Part("Shelf rail", (x, 0, zm), (TH, D, W4), "2x4", tag=side, grain="y", thick="x", **g,
                   notes="On edge inside the posts: carries the middle shelf."),
              Part("Top rail", (x, 0, zt), (TH, D, W4), "2x4", tag=side, grain="y", thick="x", **g,
                   notes="On edge inside the posts, flush with their tops: carries the top."))
    n = 3
    sgap = (D - n * W6) / (n + 1)
    for i in range(n):
        d.add(Part("Shelf board", (TH, sgap + i * (W6 + sgap), zm + W4), (W - 2 * TH, W6, T1), "1x6", tag=str(i + 1),
                   grain="x", group="shelves", notes="Across the shelf rails, between the posts."))

    # The top: a sub-top of 1x boards across the frame, the full top size, and on it the shop standard's
    # top layer, which frames the tool plate.
    y = -o
    for i, (key, w) in enumerate((("1x8", W8), ("1x8", W8), ("1x8", W8), ("1x2", W2))):
        d.add(Part("Sub-top", (-o, y, under), (tw, w, T1), key, tag=str(i + 1), grain="x", group="top",
                   notes=("Front edge 1-1/2\" past the posts: the top's overhang." if i == 0 else
                          "Its back edge is the top's back edge." if i == 3 else "Edge to edge with the one in front.")))
        y += w
    S.add_plate_pocket(d, -o, -o, sub_z, side=SIDE, back=BACK, group="top")
    d.add(Part("Tool plate", S.plate_origin(-o, -o, sub_z, SIDE), (S.PLATE_W, S.PLATE_D, T1), "ply", grain="y",
               group="tool plate",
               notes=f"Blank: a bench top. Knob holes 5/16\", {fmt_in(S.KNOB_IN)} in from the front corners."))

    # The standard's connectors: hitch blocks both sides (keepers left, latches right), rails on the sides and back.
    faces = {"left": S.Face("left", 0.0, 0.0, D), "right": S.Face("right", W, 0.0, D),
             "back": S.Face("back", D, 0.0, W)}
    S.add_hitch(d, faces["left"])
    S.add_hitch(d, faces["right"])
    heights = S.rail_heights(under)
    for side in ("left", "right", "back"):
        S.add_rails(d, faces[side], heights)

    for tag, (cx, cy) in {"front left": (W4 / 2, 2.0), "front right": (W - W4 / 2, 2.0),
                          "back left": (W4 / 2, D - 2.0), "back right": (W - W4 / 2, D - 2.0)}.items():
        r = 1.5
        wheel = [(1.75 + r * math.cos(math.pi + a * math.pi / 8), 1.5 + r * math.sin(math.pi + a * math.pi / 8))
                 for a in range(9)]
        prof = wheel + [(2.65, z0 - 0.25), (3.5, z0 - 0.25), (3.5, z0), (0, z0), (0, z0 - 0.25), (0.85, z0 - 0.25)]
        d.add(Part("Caster", (cx - 1.75, cy - 1.0, 0), (3.5, 2.0, z0), "caster", tag=tag, grain="x", thick="y",
                   shape="prism", profile=[(round(u, 4), round(v, 4)) for u, v in prof], group="casters"))

    d.screws("Base side", "Post", n=2, length=3.0)
    d.screws("Floor slat", "Base side", n=2, length=1.5)
    d.screws("Shelf rail", "Post", n=2, length=3.0)
    d.screws("Top rail", "Post", n=2, length=3.0)
    d.screws("Shelf board", "Shelf rail", n=2, length=1.5)
    d.screws("Sub-top", "Top rail", n=2, length=1.5)
    d.screws("Top board", "Sub-top", n=2, length=1.25)
    d.screws("Hitch block", "Post", n=2, length=3.0)
    d.screws("Rail spacer", "Post", n=2, length=3.0)    # 3" screws through rail and spacer into the post
    d.screws("Rail spacer", "Rail", n=2, length=1.25)
    d.glue("Rail", "Rail spacer")
    d.glue("Top board", "Sub-top")
    screws = [j for j in d.joints if j["kind"] == "screw"]
    L = lambda j: sum((p - q) ** 2 for p, q in zip(j["a"], j["b"])) ** 0.5
    n3 = sum(1 for j in screws if L(j) > 2.0)
    n15 = sum(1 for j in screws if 1.4 < L(j) <= 2.0)
    n125 = len(screws) - n3 - n15
    d.add_hardware("#10 x 3\" construction screws", n3, "Frame, hitch blocks, rails into the posts")
    d.add_hardware("#8 x 1-1/2\" wood screws", n15, "Slats, shelf boards and the sub-top")
    d.add_hardware("#8 x 1-1/4\" wood screws", n125, "The top layer into the sub-top; spacers to the rails")
    d.add_hardware("#10 x 3/4\" pan-head screws or lag screws", 16, "Casters, four each")
    d.add_hardware("Wood glue (PVA)", 1, "The top layer, and the rails to their spacers")
    d.add_tool("Ryoba or other handsaw, with the saw guide", "Square crosscuts")
    d.add_tool("Drill, countersink, 5/16\" bit", "Screw holes; the knob holes and T-nut holes")
    d.add_tool("Square and clamps", "Holding the frame square while you screw it")
    d.add_tool("The story stick (Cart Standard)", "Marking the hitch and rail heights")

    top_layer = ["Top board"]
    d.phase("Cut")
    d.step(f"**Cut the 2x4s:** two base sides, two shelf rails and two top rails {fmt_in(D)}; four posts "
           f"{fmt_in(post_h)}; four hitch blocks {fmt_in(S.HITCH_L)}.",
           focus=["Base side/left", "Shelf rail/left", "Post/front left", "Hitch block/left front"], marks=False)
    d.step(f"**Cut the 1x boards:** the sub-top, three 1x8s and a 1x2 {fmt_in(tw)}; the top layer, two 1x3s "
           f"{fmt_in(td)} and a 1x8 {fmt_in(tw - 2 * W3)}; two 1x6 floor slats {fmt_in(W)} and three shelf boards "
           f"{fmt_in(W - 2 * TH)}; rails (1x4) and spacers (1x2), two each {fmt_in(D)} for the sides and {fmt_in(W)} "
           "for the back.",
           focus=["Sub-top/1", "Top board/left", "Top board/back 1", "Floor slat/1", "Shelf board/1",
                  "Rail/left 16\"", "Rail spacer/left 16\""], marks=False)
    d.phase("Frame")
    d.step(f"**Base:** the two base sides flat and parallel, {fmt_in(W)} apart outside to outside. Screw the floor "
           f"slats across them between where the posts will stand ({fmt_in(W4)} in from each end), and check the "
           "diagonals match.", add=["Base side", "Floor slat"])
    d.step("**Casters** under the base sides' ends, 2\" in. Then stand the posts on the corners, wide faces to the "
           "sides, and screw up into each from below.", add=["Caster", "Post"], view="under")
    d.step(f"**Rails:** the top rails on edge inside the posts, flush with their tops; the shelf rails the same way, "
           f"bottoms {fmt_in(zm)} off the floor. Two 3\" screws through each post into each rail's end. Keep the "
           "posts square to the base as you go.", add=["Top rail", "Shelf rail"])
    d.step(f"**Middle shelf:** three 1x6s across the shelf rails, spaced evenly, screwed down.", add=["Shelf board"])
    d.phase("Top")
    d.step(f"**Sub-top:** the three 1x8s and the 1x2 across the frame, edge to edge, overhanging {fmt_in(o)} at the "
           "front, back and both sides. Screw each down into the top rails and posts.", add=["Sub-top"])
    d.step(f"**Top layer:** glue and screw a 1x3 along each side, full depth, flush with the sub-top's edges, and the "
           f"1x8 across the back between them. Set the tool plate in the opening to check its {fmt_in(S.PLATE_CLR)} "
           "each side before the glue sets. Screw from above, countersunk below the surface.",
           add=top_layer + ["Tool plate"], explode=(0, 0, 3))
    d.step(f"**Knobs:** with the plate in place, drill 5/16\" through it and the sub-top, {fmt_in(S.KNOB_IN)} in from "
           "its front corners. Lift the plate out, tap a T-nut into each hole from below, and the knobs hold it "
           "down.", picture=False)
    d.phase("The standard")
    d.step(f"**Hitch blocks:** stand the story stick beside the cart and mark {fmt_in(S.HITCH_Z)} on the posts. "
           f"Two 2x4 blocks flat on each side, their bottoms on the mark, {fmt_in(S.HITCH_SIDE[0])} and "
           f"{fmt_in(S.HITCH_SIDE[1])} from the front edge: each laps over a post, so two 3\" screws go through it "
           "into the post. The draw latches go on the right-hand blocks' tops; their keepers go on the left-hand blocks of "
           "whichever cart couples on that side. This cart's left blocks get the keepers from that cart's latches.", add=["Hitch block"])
    d.step(f"**Rails:** glue and screw a spacer behind each rail, bottom edges flush. Then screw them across the posts "
           f"on both sides and the back, bottoms at {fmt_in(heights[0])} and {fmt_in(heights[1])} (from the stick), "
           "two 3\" screws into each post.", add=["Rail spacer", "Rail"])

    d.motion("Lift out the tool plate").stage("Tool plate", move=(0, 0, 2.0)).stage("Tool plate", move=(0, -14.0, 0))
    d.phase("In use")
    d.step("**Swapping the plate:** undo the two knobs, lift the plate's front an inch and slide it out the front. "
           "Drop the next one in against the back board and knob it down.", pose="Lift out the tool plate")

    d.notes = [
        "Coupling: roll it against another standard cart, right side to left side, so the hitch blocks meet; lock "
        "the casters and snap the latches. The tops butt into one surface at 36\".",
        f"Shelves: the bottom one has {fmt_in(zm - z0 - TH - T1)} clear under the shelf rails, the middle one "
        f"{fmt_in(zt - zm - W4 - T1)} under the top rails; both are {fmt_in(W - 2 * TH)} wide between the posts "
        f"and {fmt_in(D)} deep. Bins slide in from the front.",
        "Tool plates: make them in the Cart Standard design. A tool heavier than about 60 lb on this cart raises "
        "its centre of gravity: roll it gently, and lock the casters before using the tool.",
        "Holders: anything made for the tool wall hangs on the side and back rails. On a side that's coupled to "
        "another cart, leave the rails empty.",
    ]
    return d


def details(design):
    return []
