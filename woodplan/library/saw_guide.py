"""Saw guide: a plywood T-square that hooks over a panel's edge and guides a handsaw square across it.

A straight plywood fence with a head screwed square under one end. Hook the head over the panel's
edge, line the fence up with the cut line, clamp it, and saw with the saw's blade against the fence:
the cut comes out straight and square without marking it twice. It's wood, so a Japanese saw's set
teeth only score it instead of dulling on aluminium. Without the head (just the fence, clamped at both
ends), it's the guide for long rips, and the router's straightedge when trimming to a line.
"""
from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import plywood_for

PARAMS = {
    "length": 30.0,     # the fence: the longest cut it guides, plus room for clamps
    "fence_width": 3.5,
    "head_length": 12.0,
    "species": "Birch",
}

VARIANTS = {
    "default": ("30\", for panels up to 24\" across", {}),
    "sheet": ("52\", across a full 4' sheet", {"length": 52.0, "head_length": 16.0}),
}

T = 0.75
HEAD_W = 3.0


def build(length, fence_width, head_length, species):
    ply = plywood_for(species)
    L, FW, HL = length, fence_width, head_length
    if not 18 <= L <= 60:
        raise ValueError("length 18\" to 60\"")
    if not 2.5 <= FW <= 6:
        raise ValueError("fence width 2-1/2\" to 6\"")
    if not FW + 3 <= HL <= 24:
        raise ValueError(f"head {fmt_in(FW + 3)} to 24\": it must reach well past the fence to register")
    d = Design(
        title="Saw Guide",
        description=(f"{fmt_in(L)} plywood T-square for straight, square handsaw crosscuts in panels; the fence alone "
                     "is a rip guide and a router straightedge."),
        species=ply.name, stain="Clear",
        params=dict(fence=f"{fmt_in(L)} x {fmt_in(FW)}", head=f"{fmt_in(HL)} x {fmt_in(HEAD_W)}",
                    cuts=f"panels up to about {fmt_in(L - 6)} across"),
    )
    sheet = (48, 24) if L <= 46 else (96, 24)
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}", "sheet", T, sheet=sheet,
                            color=ply.color, density=ply.density,
                            notes=f"An offcut {fmt_in(sheet[1])} x {fmt_in(sheet[0])} is plenty, with a factory edge"))
    # x along the fence, y across it (the saw runs along y = 0, the guiding edge), z up. The head hangs
    # under the fence's left end, flush with the guiding edge, and reaches back past it.
    d.add(Part("Fence", (0, 0, T), (L, FW, T), "ply", grain="x",
               notes="The edge at the front is the guiding edge: a factory edge of the sheet, dead straight. "
                     "Mark it and never cut it."))
    d.add(Part("Head", (0, 0, 0), (HEAD_W, HL, T), "ply", grain="y",
               notes="Glued and screwed under the fence's end, exactly square to the guiding edge, flush with it."))
    d.screws("Fence", "Head", n=4, length=1.25)
    d.glue("Fence", "Head")
    d.height_marks = []

    # In use: on a panel, a ryoba against the guiding edge.
    d.add_material(Material("panel", "Your plywood panel", "prop", color="#e6cfa0"))
    d.add_material(Material("saw", "Ryoba, steel blade", "prop", color="#9aa3ab"))
    d.add_material(Material("handle", "Ryoba handle, rattan-wrapped", "prop", color="#a8794a"))
    pw, pd = L - 6.0, 16.0
    d.prop(Part("Panel", (HEAD_W, -6.0, 0), (pw, pd, T), "panel", grain="x", group="in use"))
    d.prop(Part("Ryoba", (L / 2 - 4.0, -0.03, -1.5), (9.5, 0.03, 4.0), "saw", grain="x", thick="y",
                rotate=[("y", -20)], pivot=(L / 2, 0, T), group="in use"),
           Part("Ryoba", (L / 2 + 5.0, -0.6, 3.0), (11.0, 1.0, 1.0), "handle", shape="cylinder", grain="x",
                rotate=[("y", -20)], pivot=(L / 2, 0, T), group="in use"))

    d.add_hardware("#8 x 1-1/4\" flat-head wood screws", 4, "Fence to head, countersunk, well back from the guiding edge")
    d.add_hardware("Wood glue (PVA)", 1)
    d.add_hardware("Clamps (F-style or quick-grip), 6\" or more", 2, "One at each end when cutting")
    d.add_tool("Ryoba or other handsaw", "Cutting the parts (keep the factory edge for the fence)")
    d.add_tool("Framing square, or a known-square drafting triangle", "Setting the head square")
    d.add_tool("Drill with a countersink bit", "Screw holes")

    d.phase("Make it")
    d.step(f"**Cut the fence from a factory edge.** Rip a strip {fmt_in(FW)} wide keeping one factory edge: that edge "
           f"guides the saw, so mark it and never cut it. Crosscut it to {fmt_in(L)}. Cut the head {fmt_in(HEAD_W)} x "
           f"{fmt_in(HL)} from the offcut.", focus=["Fence", "Head"], marks=False)
    d.step("**Glue and screw the head under one end,** flush with the guiding edge and dead square to it: hold a "
           "framing square against both while the glue grabs, then drive the screws, well back from the guiding "
           "edge.", add=["Fence", "Head"], explode=(0, 0, 2), hardware=[("Screws", 4), ("Wood glue", 1)])
    d.step("**Check it's square** before you trust it: on a wide panel with a straight edge, hook the head on and "
           "draw a line along the guiding edge. Flip the panel over (or hook on from the other side) and draw again "
           "from the same mark. If the lines don't coincide, plane the head's inside edge until they do.",
           picture=False)
    d.phase("Use it")
    d.step("**Crosscut:** hook the head over the panel's edge, line the guiding edge up with the keep side of the "
           "line (the kerf goes in the waste), clamp both ends, and saw with the blade flat against the fence. Low "
           "angle, short light strokes to start, then full strokes.", props=True,
           hardware=[("Clamps", 2)])
    d.step("**Rip or trim to a line:** use the fence on its own, clamped at both ends. Saw about 1/16\" outside the "
           "line, then run a flush-trim router bit's bearing along the same fence to finish the edge straight and "
           "square.", picture=False)
    d.notes = [
        "The head registers off the panel's edge, so the cut is only as square as that edge. On a factory edge, "
        "or one you've trimmed straight, it's square.",
        "Japanese saws cut on the pull: put the fence on the side you keep and stand so the pull brings the saw "
        "along it.",
    ]
    return d


def details(design):
    return []
