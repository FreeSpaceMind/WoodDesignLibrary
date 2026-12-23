"""Workbench: a long, narrow bench for small-parts work, with two tool shelves underneath.

A 3/4" x 18" edge-glued panel top on a 2x4 frame, all home-center stock, screwed and glued. The front
apron is flush with the top, so the frame and shelves use the full 18" depth; clamp through the top and
apron together (a clamp needs about 4-1/4" plus the work). The top overhangs the ends for short
clamps. It's held down with figure-8 fasteners so
the panel can move across its width with the seasons (glue or tight screws would crack it). Two
slatted 1x6 shelves: the lower one is tall enough for a knocked-down sawbench (its two frames lying
flat, its top on them); the upper one is for hand tools.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Shop"

PARAMS = {
    "length": 48.0,      # the top panel: 48, 72 or 96 (the panel lengths stores sell)
    "height": 36.0,
    "front_overhang": 0.0,   # flush: clamp through the top and the front apron
    "end_overhang": 3.0,
    "species": "Douglas fir",    # the frame
    "top_species": "Pine",       # the edge-glued panel and shelf slats
}

VARIANTS = {
    "default": ("4', portable", {}),
    "6ft": ("6'", {"length": 72.0}),
    "8ft": ("8'", {"length": 96.0}),
}

T1, TH, W4, W6 = 0.75, 1.5, 3.5, 5.5
D = 18.0                 # the panel's width
LOW = (1.5, 5.0)         # lower shelf rails, bottom and top
LOW_CLEAR = 13.75        # above the lower shelf's slats: a sawbench's frames and top, stacked
SLAT_GAP = 0.25


def build(length, height, front_overhang, end_overhang, species, top_species):
    sp, tp = wood(species), wood(top_species)
    L, H, OH, EO = length, height, front_overhang, end_overhang
    if L not in (48.0, 72.0, 96.0):
        raise ValueError("length 48, 72 or 96: the lengths edge-glued panels come in, so the top needs no cut")
    if not 30 <= H <= 40:
        raise ValueError("height 30\" to 40\"")
    if not (OH == 0 or 1.5 <= OH <= 4):
        raise ValueError("front overhang 0 (flush) or 1-1/2\" to 4\": enough for a clamp's jaw, not so much it tips "
                         "forward")
    if not 2 <= EO <= 6:
        raise ValueError("end overhang 2\" to 6\"")
    leg_h = H - T1
    az = leg_h - W4                          # apron bottom
    s1 = LOW[1] + T1                         # lower shelf surface
    mid = (s1 + LOW_CLEAR, s1 + LOW_CLEAR + W4)
    s2 = mid[1] + T1
    if az - s2 < 6:
        raise ValueError("too low for the upper shelf: raise the height")
    fd = D - OH                              # frame depth, front of the front apron to the back
    inner = fd - 2 * TH                      # between the aprons
    long_l = L - 2 * EO
    middle = L > 60
    xm = L / 2 - TH / 2
    # Clear bays between the end rails (and the middle legs' rails), for cross members and slats.
    bays = [(EO + 2 * TH, L - EO - 2 * TH)] if not middle else [(EO + 2 * TH, xm), (xm + 2 * TH, L - EO - 2 * TH)]

    d = Design(
        title="Workbench",
        description=(f"{fmt_in(L)} x 18\" bench for small-parts work: an edge-glued panel top on a 2x4 frame, "
                     "two slatted tool shelves, room underneath for a knocked-down sawbench."),
        species=sp.name, stain="Clear",
        params=dict(size=f"{fmt_in(L)} x 18\" x {fmt_in(H)} high", top="3/4\" x 18\" edge-glued panel",
                    overhang=(f"{fmt_in(OH)} front, " if OH else "flush front, ") + f"{fmt_in(EO)} ends",
                    shelves=f"{fmt_in(az - s2)} and {fmt_in(mid[0] - s1)} clear", legs=6 if middle else 4),
    )
    d.add_material(Material("panel", f"3/4\" x 18\" edge-glued {tp.name.lower()} panel", "board", T1, D,
                            lengths=(48, 72, 96), color=tp.color, density=tp.density,
                            notes="Sight along it for twist and cup before you buy; it gets no cuts"))
    d.add_material(Material("2x4", f"2x4 {sp.name}", "board", TH, W4, lengths=(96,), color=sp.color,
                            density=sp.density, notes="Straight ones; let them sit in the shop a week or two first"))
    d.add_material(Material("1x6", f"1x6 {tp.name} S4S", "board", T1, W6, lengths=(96,), color=tp.color,
                            density=tp.density, notes="Shelf slats"))

    grp = dict(group="frame")
    legx = [EO, L - EO - TH] + ([xm] if middle else [])
    names = ["left", "right", "middle"]
    rail_x = [EO + TH, L - EO - 2 * TH] + ([xm + TH] if middle else [])
    levels = [("top", az), ("upper", mid[0]), ("lower", LOW[0])]
    for nm, x, rx in zip(names, legx, rail_x):
        for side, y in (("front", OH + TH), ("back", D - TH - W4)):
            d.add(Part("Leg", (x, y, 0), (TH, W4, leg_h), "2x4", tag=f"{nm} {side}", grain="z", **grp))
        for lv, z in levels:
            d.add(Part("End rail", (rx, OH + TH, z), (TH, inner, W4), "2x4", tag=f"{nm}, {lv}", grain="y",
                       notes="On edge, glued and screwed to the inside faces of the two legs.", **grp))
    for side, y in (("front", OH), ("back", D - TH)):
        d.add(Part("Apron", (EO, y, az), (long_l, TH, W4), "2x4", tag=side, grain="x",
                   notes="Flush with the leg tops; screwed into the legs' edges and the end rails' ends.", **grp))
        for lv, z in levels[1:]:
            d.add(Part("Shelf rail", (EO, y, z), (long_l, TH, W4), "2x4", tag=f"{side}, {lv}", grain="x", **grp))
    k = 0
    for x0, x1 in bays:
        n = max(1, math.ceil((x1 - x0) / 16) - 1)
        for i in range(n):
            cx = x0 + (x1 - x0) * (i + 1) / (n + 1) - TH / 2
            k += 1
            d.add(Part("Cross member", (cx, OH + TH, az), (TH, inner, W4), "2x4", tag=str(k), grain="y",
                       notes="Stiffens the top between the ends; screwed through the aprons into its ends.", **grp))
    n_slats = 0
    for lv, z in (("lower", LOW[1]), ("upper", mid[1])):
        for bi, (x0, x1) in enumerate(bays):
            bw = x1 - x0
            n = int((bw + SLAT_GAP) // (W6 + SLAT_GAP))
            g = (bw - n * W6) / (n - 1)
            for i in range(n):
                n_slats += 1
                d.add(Part("Slat", (x0 + i * (W6 + g), OH, z), (W6, fd, T1), "1x6", tag=f"{lv} {n_slats}", grain="y",
                           group=f"{lv} shelf", notes="Across the shelf rails, two screws at each end."))
    d.add(Part("Top", (0, 0, leg_h), (L, D, T1), "panel", grain="x", group="top",
               notes=(f"Overhangs {fmt_in(OH)} at the front and " if OH else "Flush at the front and back; overhangs ")
                     + f"{fmt_in(EO)} at the ends for clamping. Figure-8 "
                     "fasteners only: no glue, so it can move across its width."))

    d.screws("Leg", "End rail", n=2, length=3.0)
    d.glue("Leg", "End rail")
    d.screws("Apron", "Leg", n=2, length=3.0)
    d.screws("Shelf rail", "Leg", n=2, length=3.0)
    d.screws("Apron", "End rail", n=2, length=3.0)
    d.screws("Shelf rail", "End rail", n=2, length=3.0)
    d.screws("Apron", "Cross member", n=2, length=3.0)
    d.screws("Slat", "Shelf rail", n=2, length=1.25)
    n_f8 = math.ceil(long_l / 16)
    d.fig8("Apron", "Top", n=n_f8)
    d.fig8("End rail/*top", "Top", n=1)
    d.fig8("Cross member", "Top", n=1)
    count = lambda kind, via=None: sum(1 for j in d.joints if j["kind"] == kind and j.get("via") == via)
    n_screws = sum(1 for j in d.joints if j["kind"] == "screw")
    n_slat_screws = 4 * n_slats
    d.load("Top", 40, "tools and work")
    d.load_points = [("front edge of the top", (L / 2, 0, H))]

    d.add_hardware("#9 x 3\" construction screws", n_screws - n_slat_screws, "The frame, two per joint")
    d.add_hardware("#8 x 1-1/4\" wood screws", n_slat_screws, "Slats, two each end")
    d.add_hardware("Figure-8 tabletop fasteners, with screws", count("fig8"),
                   "Top to the aprons, end rails and cross members")
    d.add_hardware("Wood glue (PVA)", 1, "Legs to end rails")
    d.add_tool("Ryoba or other handsaw, with the saw guide", "Crosscuts; cut matching parts together")
    d.add_tool("Speed square or combination square", "Marking and checking square")
    d.add_tool("Drill, countersink, 3/4\" Forstner bit", "Screw holes; the figure-8 recesses")
    d.add_tool("Clamps, 4 or more", "Holding parts while you screw them")

    n_end = len(legx)
    cm = [p for p in d.parts if p.name == "Cross member"]
    d.phase("Cut")
    d.step(f"**Cut the 2x4s,** matching parts together: {2 * n_end} legs {fmt_in(leg_h)}, {3 * n_end} end rails "
           f"{fmt_in(inner)}, {len(cm)} cross members {fmt_in(inner)}, six long rails (two aprons, four shelf rails) "
           f"{fmt_in(long_l)}. Then {n_slats} 1x6 slats {fmt_in(fd)}. The top needs no cutting.",
           focus=["Leg/left front", "End rail/left, top", "Apron/front", "Slat/lower 1"], marks=False)
    d.phase("Frame")
    d.step(f"**Build the end frames** flat on the floor: two legs, {fmt_in(inner - 2 * W4)} apart inside, "
           "and three end rails glued and screwed across them: one flush with the tops, the upper shelf rail with "
           f"its bottom {fmt_in(mid[0])} up, the lower one {fmt_in(LOW[0])} up. Check each is square."
           + (" The middle frame is the same." if middle else ""),
           add=[f"Leg/{n} *" for n in names[:n_end]] + ["End rail"],
           hardware=[("#9 x 3\" screws", 12 * n_end), ("Wood glue", 1)])
    d.step("**Join the frames** with the aprons and shelf rails, two screws through each rail into each leg's edge "
           "and each end rail's end. Stand it up on a flat floor and check it doesn't rock before the last screws.",
           add=["Apron", "Shelf rail"], explode=(0, -6, 0))
    d.step("**Cross members** between the aprons, flush with their tops, screwed through the aprons.",
           add=["Cross member"])
    d.step("**Screw the slats on** across the shelf rails, spaced evenly, flush with the rails' outside faces.",
           add=["Slat"], hardware=[("#8 x 1-1/4\" screws", n_slat_screws)])
    d.phase("Top")
    d.step("**Recess the figure-8s** into the tops of the aprons, end rails and cross members with the Forstner "
           "bit, so they sit flush. Screw each down into its rail.", focus=["Apron/front"], zoom="recess",
           hardware=[("Figure-8 fasteners", count("fig8"))])
    d.step(f"**Fit the top:** lay it on, " + (f"{fmt_in(OH)} over the front, " if OH else "flush with the front apron, ")
           + f"{fmt_in(EO)} over each end, flush at the back, and screw up through the fasteners into it with short screws. No glue.", add=["Top"],
           explode=(0, 0, 4))
    d.step("**Finish** with two coats of oil or wipe-on poly on the top, and wax if you like: glue drips pop off it.",
           picture=False)

    # Stored: a knocked-down sawbench on the lower shelf (its frames flat, its top on them).
    d.add_material(Material("sb", "Sawbench, knocked down", "prop", color=sp.color))
    x0 = bays[0][0] + 0.5
    d.prop(Part("Sawbench frames", (x0, 0, s1), (19.5, D, 6.0), "sb", grain="x", group="stored"),
           Part("Sawbench top", (x0, D - 7.75, s1 + 6.0), (30.0, 7.25, 5.0), "sb", grain="x", group="stored"))
    d.step("**Storing the sawbench:** knock it down and lay its two A-frames flat on the lower shelf, 6\" high, with "
           "its top (cleats down) and stretcher on them. A pair fits too: four frames stacked 12\" high on the lower "
           "shelf, the two tops and stretchers on the upper shelf.", props=True)

    d.height_marks = [(s1, "lower shelf"), (s2, "upper shelf"), (H, "top")]
    d.notes = [
        "Clamping: through the top and front apron together, anywhere but the 3-1/2\" at each leg. That takes "
        "4-1/4\" plus the work, so 6\" F-clamps or quick-grips; small clamps go on the end overhangs. The flush "
        "front also takes a board clamped against it for edge work.",
        "Free-standing and narrow, so it's light to move but can tip if you push it hard sideways. Heavy tools on the lower shelf help; screwing the back apron to a wall stud makes it "
        "solid where it lives.",
        "The top is a solid-wood panel: it grows and shrinks across its 18\" with the seasons. The figure-8s let it; "
        "glue or tight screws through it would crack it.",
        "Add tool holders, hooks and a power strip anywhere on the aprons, legs and end frames.",
    ]
    return d


def details(design):
    return []
