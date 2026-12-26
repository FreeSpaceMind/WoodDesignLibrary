"""Cart standard: the shared heights, rails, hitch and tool plate that let shop carts couple and share fixtures.

Not a cart: the standard every cart follows, shown on two stand-in carts, with the two things you make
once for it: a story stick that marks every standard height on any cart, and a tool plate (make one per
benchtop tool). The sizes live in woodplan/shop_standard.py, which the cart designs import.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan import shop_standard as S
from woodplan.finishes import plywood_for, species as wood

CATEGORY = "Shop"

PARAMS = {
    "species": "Pine",        # the story stick
}

T = 0.75
STICK_L = 44.0         # past the top rail mark (40") with room to hold


def build(species):
    sp = wood(species)
    ply = plywood_for(species)
    d = Design(
        title="Cart Standard",
        description=("The shop's cart standard: 3\" locking casters, 36\" and 39\" surfaces, the tool wall's rails on "
                     "cart sides, a latched hitch at one height on every cart, and a 16\" x 24\" tool plate that drops "
                     "onto any cart top. Make the story stick once and a plate per tool."),
        species=sp.name, stain="Clear",
        params=dict(casters=f"3\" locking, plates {fmt_in(S.CASTER_H)} up",
                    surfaces=f"{fmt_in(S.WORK_H)} work, {fmt_in(S.ROUTER_H)} router and outfeed",
                    rails=", ".join(fmt_in(z) for z in S.RAIL_Z) + " (bottom edges)",
                    hitch=f"{fmt_in(S.HITCH_Z)} to {fmt_in(S.HITCH_Z + S.HITCH_H)}",
                    tool_plate=f"{fmt_in(S.PLATE_W)} W x {fmt_in(S.PLATE_D)} D"),
    )
    d.add_material(Material("1x2", f"1x2 {sp.name} S4S", "board", T, 1.5, lengths=(48, 72, 96), color=sp.color,
                            density=sp.density, notes="The story stick: a straight one"))
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}, a 2' x 4' project panel", "sheet", T, sheet=(48, 24),
                            color=ply.color, density=ply.density,
                            notes="Three plates from one panel, one 24\" crosscut each"))
    # The stand-ins: prop materials, so nothing of theirs reaches the cut list.
    prop = lambda key, desc, color, op=1.0: d.add_material(Material(key, desc, "prop", color=color, opacity=op))
    prop("cart", "Any cart", "#c9ccd1", 0.55)
    prop("show 1x4", "Rail", "#c8a06a")
    prop("show 1x2", "Spacer or cleat", "#b89060")
    prop("show 2x4", "Hitch block", "#b07a43")
    prop("wheel", "3\" locking caster", "#3a3a3a")

    # Two stand-in carts, coupled: A at work height, B (deeper) at router height, their fronts in line.
    A = dict(x=0.0, w=S.pocket_width() + 0.875, dp=20.0, top=S.WORK_H, tag="A")
    gap = 2 * S.HITCH_PROUD
    B = dict(x=A["w"] + gap, w=20.0, dp=24.0, top=S.ROUTER_H, tag="B")
    for c in (A, B):
        x, w, dp, top, tag = c["x"], c["w"], c["dp"], c["top"], c["tag"]
        g = f"cart {tag}"
        d.prop(Part("Cart", (x, 0, S.CASTER_H), (w, dp, top - T - S.CASTER_H), "cart", tag=tag, grain="z", group=g),
               Part("Cart top", (x, 0, top - T), (w, dp, T), "cart", tag=tag, grain="x", group=g))
        for k, (cx, cy) in enumerate(((x + 2, 2), (x + w - 2, 2), (x + 2, dp - 2), (x + w - 2, dp - 2))):
            d.prop(Part("Caster", (cx - 1.25, cy - 1.25, 0), (2.5, 2.5, S.CASTER_H), "wheel", tag=f"{tag}{k}",
                        shape="cylinder", grain="z", group=g))
    face = lambda c, side: (S.Face(side, c["x"] if side == "left" else c["x"] + c["w"], 0.0, c["dp"])
                            if side in ("left", "right") else
                            S.Face(side, 0.0 if side == "front" else c["dp"], c["x"], c["w"]))
    shown = dict(put=d.prop, prefix="show ")
    S.add_rails(d, face(A, "left"), S.rail_heights(A["top"] - T), group="cart A", **shown)
    S.add_rails(d, face(A, "back"), S.rail_heights(A["top"] - T), group="cart A", **shown)
    S.add_hitch(d, face(A, "right"), group="cart A", **shown)
    S.add_hitch(d, face(B, "left"), group="cart B", **shown)
    S.add_hitch(d, face(B, "back"), group="cart B", **shown)
    S.add_rails(d, face(B, "right"), S.rail_heights(B["top"] - T), group="cart B", **shown)
    px0 = (A["w"] - S.pocket_width()) / 2
    S.add_plate_pocket(d, px0, 0.0, A["top"], group="cart A", **shown)

    # What you make: the story stick, standing beside cart A, and a tool plate in A's pocket.
    d.add(Part("Story stick", (-8.0, 2.0, 0), (1.5, T, STICK_L), "1x2", grain="z", thick="y", group="story stick",
               notes="Stand it on the floor beside any cart and mark across from its lines."),
          Part("Tool plate", S.plate_origin(px0, 0.0, A["top"]), (S.PLATE_W, S.PLATE_D, T), "ply", grain="y",
               group="tool plate",
               notes=f"Knob holes {fmt_in(S.KNOB_IN)} in from the front corners. Bolt a tool on, centred."))

    d.motion("Roll the carts apart").stage("Cart/B", "Cart top/B", "Caster/B*", "Rail/right*", "Hitch block/left*",
                                           "Hitch block/back*", move=(10.0, 0, 0))

    d.add_hardware("1/4-20 flat-head bolts, washers and nuts", 4, "A tool to its plate: countersunk from below so the "
                   "plate sits flat. Length to suit the tool's base")
    d.add_tool("Ryoba or other handsaw, with the saw guide", "Crosscutting the stick and the plates")
    d.add_tool("Drill, countersink, 5/16\" bit", "Knob and bolt holes")
    d.add_tool("Square and pencil", "The story stick's lines")

    marks = [(S.CASTER_H, "caster plates"), (S.HITCH_Z, "hitch bottom"), (S.HITCH_Z + S.HITCH_H, "hitch top")] + \
            [(z, "rail") for z in S.RAIL_Z] + [(S.WORK_H, "work"), (S.ROUTER_H, "router")]
    d.phase("Make")
    d.step("**The story stick:** crosscut a straight 1x2 to 44\". From its bottom end, square a line across and label "
           "it at each height: " + "; ".join(f"{fmt_in(z)} {lab}" for z, lab in sorted(marks)) + ". Stood on the "
           "floor beside any cart it marks them all, whatever the cart's own frame.", focus=["Story stick"],
           marks=False)
    d.step(f"**A tool plate:** crosscut a 2' x 4' panel into three {fmt_in(S.PLATE_D)} x {fmt_in(S.PLATE_W)} plates. "
           f"Drill 5/16\" {fmt_in(S.KNOB_IN)} in from each front corner for the knobs. Set the tool on it, centred and "
           "square to the front, mark its base's holes and bolt it on with flat-head bolts countersunk from below.",
           focus=["Tool plate"], marks=False)
    d.phase("On every cart")
    d.step(f"**Casters and heights:** 3\" locking casters with plates {fmt_in(S.CASTER_H)} off the floor, so coupled "
           f"carts sit level. Work surfaces at {fmt_in(S.WORK_H)}; the router table, and anything holding work coming "
           f"off it, at {fmt_in(S.ROUTER_H)}.", picture=False)
    d.step(f"**Rails** on any face that has room: the tool wall's 1x4 over a 1x2 spacer, bottom edges at "
           + ", ".join(fmt_in(z) for z in S.RAIL_Z) + " off the floor (mark them from the stick), screwed into the "
           f"cart's frame. Anything made for the tool wall hangs on them. **Hitch blocks**: two 6\" 2x4s flat on each "
           f"face that couples, bottoms at {fmt_in(S.HITCH_Z)}, on a side {fmt_in(S.HITCH_SIDE[0])} and "
           f"{fmt_in(S.HITCH_SIDE[1])} from the front edge, on a front or back {fmt_in(S.HITCH_END)} either side of "
           "the middle. Right sides and backs get the draw latches, left sides and fronts the keepers.",
           props=True)
    d.step(f"**A tool-plate pocket** on a cart top that takes tools: two 1x2 cleats along the sides and one across the "
           f"back, flat, leaving {fmt_in(S.PLATE_CLR)} each side of the plate, the plate's front flush with the top's. "
           f"T-nuts under the knob holes, from below.", picture=False)
    d.step("**Coupling:** roll the carts together, right side to left side (or back to front), so the hitch blocks "
           "meet. Lock all the casters, then flip the latches over the keepers and snap them shut.", picture=False)

    d.height_marks = marks
    d.notes = [
        "Every size is from the floor or from a cart's face, never from its frame, so carts of different builds "
        "still line up. A cart that can't meet a size (a side too short for both hitch blocks) leaves that "
        "connector off that face rather than moving it.",
        "A coupled face can carry rails, but no holders: they're in the way of the other cart. Rails and hitch "
        f"blocks stand {fmt_in(S.HITCH_PROUD)} proud, so coupled carts meet on both.",
        f"The tool plate's {fmt_in(S.PLATE_W)} x {fmt_in(S.PLATE_D)} fits most benchtop tools' bases (planers, drill "
        "presses, sanders, grinders). Check a tool's base before buying; a bigger one needs its own stand.",
        "The design files: woodplan/shop_standard.py has the sizes and helpers that add rails, hitch blocks and the "
        "plate pocket to a cart design.",
    ]
    return d


def details(design):
    return []
