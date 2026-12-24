"""Moxon vise: a portable twin-screw vise that clamps on the bench, for sawing and planing board ends and edges.

Two jaws and two threaded rods. The rear jaw stands on a base that you clamp to the bench, its face flush
with the bench's front edge; the front jaw hangs in front on the rods, so a board held upright between
them runs down past the bench's front. Nuts set into the back of the rear jaw take the rods; turning a
wooden handwheel on each rod pushes the front jaw closed. It raises the work about 7" above the bench,
which saves your back when sawing joints, and it stores on a shelf.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import species as wood

CATEGORY = "Jigs"

PARAMS = {
    "length": 24.0,      # the jaws
    "species": "Douglas fir",
}

VARIANTS = {
    "default": ("24\": boards up to about 17\" wide", {}),
    "short": ("18\": boards up to about 11\" wide", {"length": 18.0}),
}

TH, W6 = 1.5, 5.5      # 2x6
ROD_D = 0.75           # 3/4"-10 threaded rod
ROD_L = 12.0
SCREW_IN = 3.0         # rods in from the jaws' ends
WHEEL = 5.5            # handwheel: an octagon from the 2x6
OPEN = 0.75            # shown holding a 3/4" board


def build(length, species):
    sp = wood(species)
    L = length
    if not 16 <= L <= 32:
        raise ValueError("length 16\" to 32\"")
    span = L - 2 * SCREW_IN
    cap = span - ROD_D - 0.25
    zr = TH + W6 / 2                    # rod height above the bench
    d = Design(
        title="Moxon Vise",
        description=(f"{fmt_in(L)} twin-screw Moxon vise from a 2x6 and threaded rod: holds boards upright for "
                     f"sawing and planing, up to about {fmt_in(cap)} wide. Clamps onto the bench."),
        species=sp.name, stain="Clear",
        params=dict(jaws=f"{fmt_in(L)} x {fmt_in(W6)}", capacity=f"about {fmt_in(cap)} between the screws",
                    opens="about 3\"", height="7\" above the bench"),
    )
    d.add_material(Material("2x6", f"2x6 {sp.name}", "board", TH, W6, lengths=(96,), color=sp.color,
                            density=sp.density, notes="The straightest, flattest one, with no knots where the jaws meet; "
                                                     "or 8/4 hard maple if you want it to last a lifetime"))
    d.add_material(Material("rod", "Threaded rod, 3/4\"-10, 12\" long, zinc", "purchased", ROD_D, color="#9aa3ab",
                            weight=1.0, notes="Or cut a 36\" rod in three; file the cut ends"))

    rod_y0 = -OPEN - TH - TH - 1.0      # front end of each rod: past the handwheel
    oct8 = [(WHEEL * (0.5 + 0.5 * math.cos(math.radians(22.5 + 45 * i)) / math.cos(math.radians(22.5))),
             WHEEL * (0.5 + 0.5 * math.sin(math.radians(22.5 + 45 * i)) / math.cos(math.radians(22.5))))
            for i in range(8)]
    oct8 = [(min(max(u, 0), WHEEL), min(max(v, 0), WHEEL)) for u, v in oct8]
    holes = [(SCREW_IN, W6 / 2), (L - SCREW_IN, W6 / 2)]
    # x along the jaws, y away from you (the bench's front edge at y = 0), z up from the bench top.
    d.add(Part("Base", (0, 0, 0), (L, W6, TH), "2x6", grain="x",
               notes="Flat on the bench; clamp its back edge down at each end."),
          Part("Rear jaw", (0, 0, TH), (L, TH, W6), "2x6", grain="x", thick="y",
               features=[dict(type="holes", at=holes, d=ROD_D + 1 / 16, label="Two 13/16\" holes for the rods, "
                                                                          "with a hex-nut recess on the back")],
               notes="On edge on the base, front face flush with the base's front edge (and the bench's)."),
          Part("Front jaw", (0, -OPEN - TH, TH), (L, TH, W6), "2x6", grain="x", thick="y",
               features=[dict(type="holes", at=holes, d=1.0, label="Two 1\" holes: loose, so the jaw can rack "
                                                                  "a little to grip tapered work")],
               notes="Hangs on the rods; ease the top front edge so the saw clears it."))
    for side, x in (("left", SCREW_IN), ("right", L - SCREW_IN)):
        d.add(Part("Handwheel", (x - WHEEL / 2, -OPEN - TH - TH, zr - WHEEL / 2), (WHEEL, TH, WHEEL), "2x6",
                   tag=side, grain="x", thick="y", shape="prism", profile=oct8,
                   notes="An octagon: a 5-1/2\" square from the 2x6 with its corners sawn off. A nut on each face, "
                         "tightened against each other with the wheel between, and epoxied."))
        d.add(Part("Screw", (x - ROD_D / 2, rod_y0, zr - ROD_D / 2), (ROD_D, ROD_L, ROD_D), "rod", tag=side,
                   shape="cylinder", grain="y"))
    d.screws("Base", "Rear jaw", n=3, length=2.5)
    d.glue("Base", "Rear jaw")

    d.add_material(Material("bench", "Your workbench", "prop", color="#d8c49a"))
    d.add_material(Material("work", "Your workpiece", "prop", color="#c9a57a"))
    d.prop(Part("Workbench top", (-6.0, 0, -0.75), (L + 12.0, 16.0, 0.75), "bench", grain="x", group="in use"),
           Part("Workbench apron", (-6.0, 0, -0.75 - 3.5), (L + 12.0, 1.5, 3.5), "bench", grain="x", group="in use"))
    d.prop(Part("Workpiece", (L / 2 - 4.0, -OPEN, -12.0), (8.0, OPEN, TH + W6 + 12.0 + 1.5), "work", grain="z",
                group="in use"))

    d.add_hardware("Hex nuts, 3/4\"-10", 6, "Two set into the rear jaw; one each side of each wheel")
    d.add_hardware("Flat washers, 3/4\"", 2, "Between each wheel and the front jaw")
    d.add_hardware("Two-part epoxy", 1, "Nuts into the jaw and onto the wheels")
    d.add_hardware("#9 x 2-1/2\" construction screws", 3, "Up through the base into the rear jaw")
    d.add_hardware("Wood glue (PVA)", 1)
    d.add_hardware("Clamps, 6\" or more", 2, "To hold it on the bench; any you have")
    d.add_hardware("Suede, cork or rubber shelf liner", 1, "Optional: glued to the jaw faces for grip")
    d.add_tool("Ryoba or other handsaw, with the saw guide", "Cutting the jaws and the wheels' corners")
    d.add_tool("Drill: 13/16\" and 1\" spade or Forstner bits, 1-1/8\" Forstner", "Rod holes; the nut recesses")
    d.add_tool("Chisel", "Squaring the nut recesses to fit the hex nuts", optional=True)
    d.add_tool("Two wrenches, 1-1/8\"", "Locking the nuts on the wheels")

    d.phase("Cut")
    d.step(f"**Cut the 2x6:** three pieces {fmt_in(L)} (base, rear jaw, front jaw) and two 5-1/2\" squares for the "
           "handwheels. Saw the corners off the squares to make octagons: mark 1-5/8\" in from each corner along "
           "both edges and saw between the marks.", focus=["Base", "Rear jaw", "Front jaw", "Handwheel/left"],
           marks=False)
    d.phase("Drill")
    d.step(f"**Drill the jaws together.** Clamp the front jaw to the rear jaw, ends and edges flush, and drill "
           f"13/16\" through both, {fmt_in(SCREW_IN)} from each end and centred on the width. Then open the front "
           "jaw's holes to 1\" so it can rack a little.", focus=["Rear jaw", "Front jaw"])
    d.step("**Set the nuts in the rear jaw.** On its back face, bore a 1-1/8\" recess 5/8\" deep over each hole, "
           "square it to the nut's flats with a chisel, and epoxy a nut in, threaded onto a rod (waxed, so it "
           "doesn't glue) to keep it aligned. Leave the rod in until it cures.", focus=["Rear jaw"],
           hardware=[("Hex nuts", 2), ("Epoxy", 1)])
    d.step("**Fix a nut each side of each wheel,** centred: drill the wheel 13/16\", thread a nut on the rod, the "
           "wheel, then a second nut, and tighten the two nuts hard against the wheel with two wrenches. Epoxy "
           "them for good measure.", focus=["Handwheel/left", "Screw/left"], hardware=[("Hex nuts", 4)])
    d.phase("Assemble")
    d.step("**Glue and screw the rear jaw onto the base,** front faces flush, square: screws up through the base, "
           "clear of the rod holes.", add=["Base", "Rear jaw"], explode=(0, 0, 2),
           hardware=[("Construction screws", 3), ("Wood glue", 1)])
    d.step("**Fit the front jaw and screws:** slide the front jaw on, a washer, then thread each rod into its "
           "nut in the rear jaw from the front.", add=["Front jaw", "Handwheel", "Screw"], explode=(0, -4, 0),
           hardware=[("Washers", 2)])
    d.step("**Use it:** set it on the bench with the jaws over the front edge, flush, and clamp the base down at "
           "each end. Drop a board between the jaws to the height you want and spin both wheels in; a quarter-"
           "turn more to lock. Open by backing the wheels off and pulling the jaw.", props=True)
    (d.motion("Open the jaws")
     .stage("Front jaw", "Handwheel", move=(0, -2.0, 0))
     .stage("Workpiece", move=(0, 0, 14.0)))

    d.notes = [
        "Faster: wind the wheels with a spin, then lock with a quarter turn each. If the jaw sticks when "
        "opening, pull its ends forward; a spring on each rod between the jaws pushes it open by itself.",
        "Line the jaws with suede, cork or rubber shelf liner for grip without marking the work.",
        "It works best with the jaws over a flush-front bench (like the Workbench in this library), so a long "
        "board can pass down in front of it.",
    ]
    return d


def details(design):
    return []
