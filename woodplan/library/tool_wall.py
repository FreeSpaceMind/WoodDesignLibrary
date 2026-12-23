"""Tool wall: square-lip rails on the wall, and holders that hang anywhere on them.

Like a French cleat wall, but with no 45 deg rips: every cut is a square crosscut, so it suits a handsaw.
Each rail is a 1x4 screwed to the studs over a 1x2 spacer along its bottom edge, which leaves a slot
3/4" wide and 2" deep behind the rail's top half. Each holder has a lip (a 1x3, behind a 1x2 filler) at
the top of its back that drops into a slot; its weight pulls it down and in, against the rails. Lift
a holder out and hang it somewhere else whenever the shop changes. Clamps can simply clamp onto a rail.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Shop"

PARAMS = {
    "width": 48.0,       # rail length: 48" spans four studs at 16" centres
    "rows": 4,
    "pitch": 8.0,        # rail spacing, bottom to bottom
    "species": "Pine",
}

VARIANTS = {
    "default": ("4' wide, 4 rails", {}),
    "8ft": ("8' wide, 6 rails", {"width": 96.0, "rows": 6}),
}

T = 0.75
W2, W3, W4, W6, W10 = 1.5, 2.5, 3.5, 5.5, 9.25
SLOT = (W2, W4)          # the slot behind a rail: from the spacer's top to the rail's top (relative)
DOWEL = 0.5


def _hanger(d, name, x0, w, top, grp):
    """The lip and its filler behind the top of a holder's back plate (whose back face is at y = -2*T)."""
    d.add(Part(f"{name} filler", (x0, -2 * T, top - W2), (w, T, W2), "1x2", grain="x", group=grp,
               notes="Behind the back plate's top: it bridges the rail."),
          Part(f"{name} lip", (x0, -T, top - W3), (w, T, W3), "1x3", grain="x", group=grp,
               notes="Behind the filler: drops 1\" into the slot behind a rail."))
    d.glue(f"{name} lip", f"{name} filler")
    d.screws(f"{name} lip", f"{name} filler", n=2, length=2.0)


def build(width, rows, pitch, species):
    sp = wood(species)
    W, n, P = width, int(rows), pitch
    if not 24 <= W <= 96:
        raise ValueError("width 24\" to 96\": one 8' board per rail at most")
    if not 2 <= n <= 8:
        raise ValueError("2 to 8 rails")
    if not 6 <= P <= 12:
        raise ValueError("pitch 6\" to 12\": room for a holder's lip between rails, close enough to be flexible")
    studs = int(W // 16) + 1
    d = Design(
        title="Tool Wall",
        description=(f"{fmt_in(W)} wall of {n} square-lip rails with hang-anywhere holders: a shelf, a chisel and "
                     "screwdriver rack, and a peg board. All square crosscuts from 1x boards."),
        species=sp.name, stain="Clear",
        params=dict(size=f"{fmt_in(W)} wide x {fmt_in((n - 1) * P + W4)} high", rails=f"{n}, every {fmt_in(P)}",
                    holders="shelf, tool rack, peg board"),
    )
    d.wall_mounted = True
    board = lambda key, w, note=None: d.add_material(Material(
        key, f"{key} {sp.name} S4S", "board", T, w, lengths=(48, 72, 96), color=sp.color, density=sp.density, notes=note))
    board("1x4", W4, "Rails: straight ones")
    board("1x2", W2, "Spacers behind the rails; fillers in the holders")
    board("1x3", W3, "The holders' lips")
    board("1x6", W6, "Holder backs, shelf and brackets")
    board("1x10", W10, "The peg board's back")
    d.add_material(Material("dowel", f"Pegs: {fmt_in(DOWEL)} hardwood dowel, cut 4\" long", "purchased", DOWEL,
                            color="#d9c49a", weight=0.05, notes="Two 36\" dowels make all of them"))

    # x along the wall, y out of it (the wall's face at y = 0, everything at y < 0), z up from the
    # lowest rail's bottom edge.
    for r in range(n):
        z = r * P
        g = dict(group="rails")
        d.add(Part("Spacer", (0, -T, z), (W, T, W2), "1x2", tag=str(r + 1), grain="x", **g,
                   notes="Flush with the rail's bottom edge, behind it."),
              Part("Rail", (0, -2 * T, z), (W, T, W4), "1x4", tag=str(r + 1), grain="x", **g,
                   notes=f"Two 3\" screws into every stud ({studs} studs), through the spacer."))
    d.glue("Rail", "Spacer")

    # Holders hang with the top of their back plate at the rail's top + 1-1/2": the lip's bottom is then
    # 1" above the slot's floor, and the plate rests against the rail's face.
    def top_at(row):
        return (row - 1) * P + W4 + W2

    # Shelf: a 1x6 back, a 1x6 shelf on top, two triangle brackets. Top rail, left.
    sw, row = 16.0, n
    t = top_at(row)
    x0 = 2.0
    g = "shelf"
    d.add(Part("Shelf back", (x0, -3 * T, t - W6), (sw, T, W6), "1x6", grain="x", group=g),
          Part("Shelf", (x0, -3 * T - W6 + T, t), (sw, W6, T), "1x6", grain="x", group=g,
               notes="On top of the back, flush at the back; screwed down into the back's top edge."))
    bl = W6 - T
    for side, bx in (("left", x0), ("right", x0 + sw - T)):
        d.add(Part("Shelf bracket", (bx, -3 * T - bl, t - W6), (T, bl, W6), "1x6", tag=side, grain="y",
                   thick="x", shape="prism", profile=[(0, W6), (bl, W6), (bl, 0)], group=g,
                   notes=f"A {fmt_in(bl)} piece of 1x6 sawn corner to corner: two brackets. Square corner up "
                         "against the back and shelf."))
    _hanger(d, "Shelf", x0, sw, t, g)
    d.screws("Shelf", "Shelf back", n=3, length=1.5)
    d.screws("Shelf back", "Shelf bracket", n=1, length=1.5)
    d.screws("Shelf", "Shelf bracket", n=1, length=1.5)

    # Tool rack: a 1x6 back and a 1x4 bar on top with a row of holes, on two brackets. Second rail, right.
    rw, row = 14.0, max(2, n - 1)
    t = top_at(row)
    x0 = W - rw - 4.0
    g = "tool rack"
    nh = int((rw - 1.5) // 1.5)
    holes = [(0.75 + 1.5 * i + (rw - 1.5 - 1.5 * (nh - 1)) / 2, W4 - 1.75) for i in range(nh)]
    d.add(Part("Rack back", (x0, -3 * T, t - W6), (rw, T, W6), "1x6", grain="x", group=g),
          Part("Rack bar", (x0, -3 * T - W4 + T, t), (rw, W4, T), "1x4", grain="x", group=g,
               features=[dict(type="holes", at=holes, d=0.875, each=False,
                              label=f"{nh} holes 7/8\" on 1-1/2\" centres, 1-3/4\" from the back edge")],
               notes="Chisels and screwdrivers drop through the holes, handles up."))
    bl = W4 - T
    for side, bx in (("left", x0), ("right", x0 + rw - T)):
        d.add(Part("Rack bracket", (bx, -3 * T - bl, t - W6), (T, bl, W6), "1x6", tag=side, grain="y",
                   thick="x", shape="prism", profile=[(0, W6), (bl, W6), (bl, 0)], group=g,
                   notes=f"A {fmt_in(bl)} piece of 1x6 sawn corner to corner: two brackets."))
    _hanger(d, "Rack", x0, rw, t, g)
    d.screws("Rack bar", "Rack back", n=3, length=1.5)

    # Peg board: a 1x6 back with two rows of dowel pegs, angled slightly up. Bottom rail.
    pw, row = 16.0, 1
    t = top_at(row) + P          # hangs from rail 2, its back running down over rail 1
    x0 = 6.0
    g = "peg board"
    d.add(Part("Peg back", (x0, -3 * T, t - W10), (pw, T, W10), "1x10", grain="x", group=g,
               notes="Two rows of 1/2\" peg holes, 2-1/2\" and 7\" down from the top."))
    _hanger(d, "Peg", x0, pw, t, g)
    for i, px in enumerate([x0 + 2.0, x0 + 5.0, x0 + 8.0, x0 + 11.0, x0 + 14.0]):
        for j, pz in enumerate((t - 2.5, t - 7.0)):
            d.add(Part("Peg", (px - DOWEL / 2, -3 * T - 3.5, pz - DOWEL / 2), (DOWEL, 3.5 + T / 2, DOWEL), "dowel",
                       tag=f"{j + 1}.{i + 1}", shape="cylinder", grain="y", group=g,
                       notes="Glued into a 1/2\" hole 3/8\" deep, drilled 10 deg up so tools don't slide off."))

    d.add_material(Material("wall", "Your wall", "prop", color="#ece7df"))
    d.prop(Part("Wall", (-6.0, 0, -12.0), (W + 12.0, 0.5, (n - 1) * P + W4 + 24.0), "wall", grain="z",
                group="in place"))

    n_rail_screws = 2 * studs * n
    d.add_hardware("#10 x 3\" wood or construction screws", n_rail_screws, "Rails through spacers into studs, two per stud")
    d.add_hardware("#8 x 1-1/4\" wood screws", 2 * n, "Spacers to the rails before hanging: two per rail")
    d.add_hardware("#8 x 2\" wood screws", 6, "Lips through fillers, two per holder")
    d.add_hardware("#8 x 1-1/2\" wood screws", 10, "Shelf and rack bar down into their backs, brackets")
    d.add_hardware("Wood glue (PVA)", 1)
    d.add_tool("Ryoba or other handsaw, with the saw guide", "Crosscuts; the brackets' diagonal")
    d.add_tool("Stud finder, 4' level, tape", "Finding studs, levelling the rails")
    d.add_tool("Drill: countersink, 7/8\" spade or Forstner, 1/2\" bit", "Screw holes, the rack's holes, peg holes")

    d.phase("Rails")
    d.step(f"**Cut the rails and spacers** {fmt_in(W)} long: {n} of each, from 1x4 and 1x2. Glue and screw each spacer "
           "behind its rail, bottom edges flush, from the back with 1-1/4\" screws near the ends and middle.",
           focus=["Rail/1", "Spacer/1"], marks=False, hardware=[("#8 x 1-1/4\" screws", 2 * n)])
    d.step(f"**Mark the studs** and level a line for the bottom rail. Screw it on with two 3\" screws into every "
           f"stud, through rail and spacer, spacer against the wall. Then the rest, every {fmt_in(P)} up, measured "
           "bottom edge to bottom edge: cut a spacer block that length and the spacing takes care of itself.",
           add=["Spacer", "Rail"], explode=(0, -3, 0), hardware=[("#10 x 3\" screws", n_rail_screws)])
    d.phase("Holders")
    d.step("**Every holder hangs the same way:** a 1x2 filler glued behind the top of its back, then a 1x3 lip behind "
           "that, glued and screwed through both, flush at the top. The lip drops into a rail's slot.",
           focus=["Shelf back", "Shelf filler", "Shelf lip"], explode=(0, 2, 0),
           hardware=[("#8 x 2\" screws", 2), ("Wood glue", 1)])
    d.step(f"**Shelf:** a 16\" 1x6 back, a 16\" 1x6 shelf screwed down onto its top edge, and two triangle brackets: "
           f"a {fmt_in(W6 - T)} piece of 1x6 sawn corner to corner makes both. Glue and screw them under the ends.",
           add=["Shelf", "Shelf back", "Shelf bracket", "Shelf filler", "Shelf lip"])
    d.step(f"**Tool rack:** the same, with a 1x4 bar instead of the shelf, drilled with {nh} holes 7/8\" before you "
           "fix it. Chisels and screwdrivers drop in, handles up.",
           add=["Rack back", "Rack bar", "Rack bracket", "Rack filler", "Rack lip"])
    d.step("**Peg board:** a 16\" 1x10 back drilled for two rows of 1/2\" pegs, "
           "angled 10 deg up, 3/8\" deep, glued in. Hang saws, squares and mallets on them.",
           add=["Peg back", "Peg filler", "Peg lip", "Peg"])
    d.step("**Hang them:** lift each holder so its lip is over a rail's slot, push it to the wall and let it drop. "
           "Move them whenever you like.", props=True)

    d.height_marks = []
    d.notes = [
        "Rails screwed to studs carry a lot: two #10 screws per stud hold well over 100 lb. The holders are the "
        "weak point: keep heavy tools on the bottom shelf of the workbench.",
        "Make more holders whenever you need them: any box, shelf or bar with the same filler and lip on the back.",
        "Bar clamps and F-clamps can clamp straight onto a rail, no holder needed.",
        "On drywall, the spacer keeps the rail off the wall, so it doesn't matter if the wall isn't flat.",
    ]
    return d


def details(design):
    return []
