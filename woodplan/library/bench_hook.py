"""Bench hook: a board that hooks over the bench's front edge so you can crosscut small parts by hand.

A base with a hook strip under its front edge and a fence on top at the back. Push the hook against
the bench's edge and the work against the fence, hold both with one hand, and saw with the other: the
harder you push, the tighter it holds. The fence stops short of one end, so the saw cuts into the base,
not the fence; the hook stops short of the other end, so flipped over it works left-handed.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Jigs"

PARAMS = {
    "length": 12.0,      # along the fence
    "species": "Poplar",
}

VARIANTS = {
    "default": ("12\", for small parts", {}),
    "long": ("16\", for wider boards", {"length": 16.0}),
}

T = 0.75
DEPTH = 7.25         # a 1x8, front to back
STRIP = 1.5          # 1x2: the fence and the hook
SHORT = 1.0          # how far the fence (and hook) stop short of an end


def build(length, species):
    sp = wood(species)
    L = length
    if not 9 <= L <= 20:
        raise ValueError("length 9\" to 20\"")
    d = Design(
        title="Bench Hook",
        description=(f"{fmt_in(L)} {sp.name.lower()} bench hook for crosscutting small parts with a handsaw; flip it "
                     "over for the other hand."),
        species=sp.name, stain="Clear",
        params=dict(size=f"{fmt_in(L)} x {fmt_in(DEPTH)}", fence=f"stops {fmt_in(SHORT)} short of the right end",
                    flips="left-handed upside down"),
    )
    d.add_material(Material("1x8", f"1x8 {sp.name} S4S", "board", T, DEPTH, lengths=(24, 48),
                            color=sp.color, density=sp.density, notes="Flat: no cup"))
    d.add_material(Material("1x2", f"1x2 {sp.name} S4S", "board", T, STRIP, lengths=(24, 48),
                            color=sp.color, density=sp.density))
    # x along the bench, y away from you, z up. Right-handed: the saw works at the right-hand end.
    d.add(Part("Base", (0, 0, 0), (L, DEPTH, T), "1x8", grain="x",
               notes="The saw cuts into it past the fence's end; when it's chewed up, flip the hook over."),
          Part("Fence", (0, DEPTH - STRIP, T), (L - SHORT, STRIP, T), "1x2", grain="x",
               notes=f"On top at the back, flush at the left, {fmt_in(SHORT)} short of the right end. Its front face "
                     "must be square to the base's right-hand end."),
          Part("Hook", (SHORT, 0, -T), (L - SHORT, STRIP, T), "1x2", grain="x",
               notes=f"Underneath at the front, flush at the right, {fmt_in(SHORT)} short of the left end; hooks "
                     "over the bench's front edge."))
    d.glue("Fence", "Base")
    d.glue("Hook", "Base")
    d.screws("Base", "Fence", n=2, length=1.25)
    d.screws("Base", "Hook", n=2, length=1.25)
    d.load_points = []

    # In use: on the bench's front edge, a small board against the fence, a ryoba at the right-hand end.
    d.add_material(Material("bench", "Your workbench", "prop", color="#d8c49a"))
    d.add_material(Material("work", "Your workpiece", "prop", color="#c9a57a"))
    d.add_material(Material("saw", "Ryoba, steel blade", "prop", color="#9aa3ab"))
    d.prop(Part("Workbench top", (-8.0, STRIP, -0.75), (L + 16.0, 14.0, 0.75), "bench", grain="x", group="in use"),
           Part("Workbench apron", (-8.0, STRIP, -0.75 - 3.5), (L + 16.0, 1.5, 3.5), "bench", grain="x",
                group="in use"))
    d.prop(Part("Workpiece", (L - SHORT - 7.0, DEPTH - STRIP - 3.5, T), (9.5, 3.5, T), "work", grain="x",
                group="in use"),
           Part("Ryoba", (L - SHORT + 0.1, -2.0, T - 0.6), (0.03, 9.0, 3.5), "saw", grain="y", thick="x",
                rotate=[("x", -20)], pivot=(L - SHORT, DEPTH / 2, T), group="in use"))

    d.add_hardware("#8 x 1-1/4\" flat-head wood screws", 4, "Up through the base at the far ends, away from the saw")
    d.add_hardware("Wood glue (PVA)", 1)
    d.add_tool("Ryoba or other handsaw, and the saw guide", "Three crosscuts")
    d.add_tool("Combination or speed square", "Setting the fence square")
    d.add_tool("Drill with a countersink bit", "Screw holes")

    d.phase("Make it")
    d.step(f"**Cut the parts:** the base {fmt_in(L)} from the 1x8; the fence and hook {fmt_in(L - SHORT)} each "
           "from the 1x2. Square ends matter on the base: its right-hand end is the reference.",
           focus=["Base", "Fence", "Hook"], marks=False)
    d.step("**Glue and screw the fence on,** flush with the back and the left end, its front face square to the "
           "base's right-hand end: check with a square before the glue grabs. Screws from underneath, near the "
           "left end and the middle, so the saw never meets one.", add=["Base", "Fence"], explode=(0, 0, 2),
           hardware=[("Screws", 2), ("Wood glue", 1)])
    d.step("**Glue and screw the hook on** underneath, flush with the front and the right end, screws down "
           "through the base near the right end and the middle, countersunk.", add=["Hook"], explode=(0, 0, -2),
           hardware=[("Screws", 2), ("Wood glue", 1)])
    d.phase("Use it")
    d.step("**Crosscut:** hook it over the bench's front edge, hold the work against the fence with your left hand "
           "(that also pushes the hook against the bench), and saw just past the fence's end. Start the cut on the "
           "far corner with a few light strokes, then lower the saw. Left-handed: turn it over.", props=True)
    d.notes = [
        "The saw cuts into the base beside the fence's end. When that's worn, turn the hook over: it works the same "
        "way from the other end, and with the other hand.",
        "Wax the base's underside and the hook's face if it skates, or glue sandpaper to the hook.",
    ]
    return d


def details(design):
    return []
