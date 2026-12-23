"""Spline jig: a cradle that rides the table saw fence and holds a frame corner-down for spline kerfs.

A plywood plate slides along the rip fence. Two 1x3 arms on its face make a 90 deg V; the frame sits
in the V, face against the plate, so the blade comes up square into each corner, centred on the
thickness. The bottom of the V gets kerfed the first time you use it: that's expected. Made for the
picture frame in this library, and any mitered box or frame up to about 1x3 moulding.
"""
import math

from woodplan import Design, Material, Part, fmt_in
from woodplan.finishes import plywood_for, species as wood

CATEGORY = "Jigs"

PARAMS = {
    "arm_length": 9.0,         # along the inside of each arm: how much of the frame's edges it carries
    "plate_height": 10.0,      # taller holds a bigger frame steadier
    "frame_thickness": 0.75,   # of the frames you'll kerf: sets the fence
    "kerf": 0.125,             # blade kerf
    "species": "Poplar",       # the arms and handle; any straight hardwood
}

VARIANTS = {
    "default": ("For frames from 5x7 to 16x20", {}),
    "large": ("Long arms, for big frames", {"arm_length": 12.0, "plate_height": 12.0}),
}

T = 0.75
W3 = 2.5   # 1x3


def build(arm_length, plate_height, frame_thickness, kerf, species):
    sp, ply = wood(species), plywood_for("birch")
    Li, PH = arm_length, plate_height
    if not 6 <= Li <= 16:
        raise ValueError("arm length 6\" to 16\"")
    rise = Li / math.sqrt(2)                       # top of the arms above the table
    if PH < rise + 2:
        raise ValueError(f"plate at least {fmt_in(rise + 2)} tall: 2\" above the arms for your hands")
    if not 0.5 <= frame_thickness <= 1.5:
        raise ValueError("frame thickness 1/2\" to 1-1/2\"")
    reach = (Li + W3) / math.sqrt(2)               # each arm, from the centre
    PL = math.ceil((2 * reach + 2) * 2) / 2        # an inch past the arms each end
    xc = PL / 2
    fence = T + (frame_thickness - kerf) / 2       # fence to the near face of the blade

    d = Design(
        title="Spline Jig",
        description=(f"Table saw cradle for spline kerfs: a {fmt_in(PL)} x {fmt_in(PH)} plywood plate rides the "
                     f"fence and two {sp.name.lower()} arms hold the frame corner-down at 45 deg."),
        species=sp.name, stain="Clear",
        params=dict(plate=f"{fmt_in(PL)} x {fmt_in(PH)}", arms=f"{fmt_in(Li)} along the inside",
                    fence=f"{fmt_in(fence, 32)} to the blade, for {fmt_in(frame_thickness)} frames",
                    species=sp.name),
    )
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}", "sheet", T, sheet=(24, 24),
                            color=ply.color, density=ply.density))
    d.add_material(Material("1x3", f"1x3 {sp.name} S4S", "board", T, W3, lengths=(48, 72),
                            color=sp.color, density=sp.density))

    # x along the fence (the way it's pushed), z up; the fence is behind (+y), the arms on the front face.
    # Each arm is a 1x3 with one end mitered 45 deg so it stands on the table, its long point at the V.
    arm = dict(grain="x", thick="y", shape="prism", profile=[(0, 0), (Li, 0), (Li, W3), (W3, W3)],
               pivot=(xc, T / 2, 0), group="arms",
               notes=f"45 deg miter on the bottom end; {fmt_in(Li)} on the long (inside) edge, square at the top")
    d.add(
        Part("Plate", (0, T, 0), (PL, T, PH), "ply", grain="x", thick="y",
             notes="Factory edge down: it runs on the saw table, so it must be straight and square to the face"),
        Part("Arm", (xc, 0, 0), (Li, T, W3), "1x3", tag="left", rotate=[("y", -135)], **arm),
        Part("Arm", (xc, 0, 0), (Li, T, W3), "1x3", tag="right", rotate=[("y", -135), ("z", 180)], **arm),
        Part("Handle", (xc - 3, 2 * T, PH - W3), (6, T, W3), "1x3", grain="x", thick="y",
             notes="On the fence side, above the fence. Round the edges"),
    )
    d.height_marks = [(PH, "top of plate"), (rise, "top of arms")]

    # In use: an 8 x 10 picture frame (1x2, mitered) standing corner-down in the V, face against the
    # plate, and the saw's rip fence behind. Turned 45 deg about the corner in the V.
    fw = wood("Walnut")
    d.add_material(Material("frame", "Your picture frame", "prop", color=fw.color, density=fw.density))
    d.add_material(Material("fence", "Table saw rip fence", "prop", color="#c9ccd0"))
    OW, OH, W, Tf = 10.375, 12.375, 1.5, frame_thickness
    tilt = dict(thick="y", shape="prism", rotate=[("y", -45)], pivot=(xc, Tf / 2, 0), group="in use")
    d.prop(
        Part("Frame", (xc, 0, 0), (OW, Tf, W), "frame", tag="bottom", grain="x",
             profile=[(0, 0), (OW, 0), (OW - W, W), (W, W)], **tilt),
        Part("Frame", (xc, 0, OH - W), (OW, Tf, W), "frame", tag="top", grain="x",
             profile=[(W, 0), (OW - W, 0), (OW, W), (0, W)], **tilt),
        Part("Frame", (xc, 0, 0), (W, Tf, OH), "frame", tag="left", grain="z",
             profile=[(0, 0), (W, W), (OH - W, W), (OH, 0)], **tilt),
        Part("Frame", (xc + OW - W, 0, 0), (W, Tf, OH), "frame", tag="right", grain="z",
             profile=[(0, W), (W, 0), (OH - W, 0), (OH, W)], **tilt),
        Part("Rip fence", (-4, 2 * T, 0), (PL + 8, 2.5, 2.75), "fence", grain="x", group="in use"),
    )

    d.add_hardware("#8 x 1-1/4\" flat-head wood screws", 8, "Through the plate into the arms and handle, countersunk")
    d.add_hardware("Wood glue (PVA)", 1)
    d.add_hardware("Paste wax", 1, "On the plate's back and bottom edge so it slides")
    d.add_hardware("Toggle clamp, 200 lb, with screws", 1, "Optional: holds the frame against the plate")

    d.add_tool("Table saw or circular saw with a straightedge guide", "Cutting the plate")
    d.add_tool("Miter saw", "45 deg ends on the arms")
    d.add_tool("Speed square and combination square, pencil", "Laying out the V")
    d.add_tool("Drill/driver with a countersink bit", "Screws, flush or below the plate's back")
    d.add_tool("2 clamps", "Holding the arms while the screws go in")
    d.add_tool("Table saw", "Using the jig: it rides the rip fence")

    d.phase("Cut the parts")
    d.step(f"**Cut the plate** {fmt_in(PL)} x {fmt_in(PH)} from 3/4\" plywood, with a factory edge along the bottom. "
           "That edge runs on the saw table and the back face on the fence, so check both are flat and square "
           "to each other.", focus=["Plate"], marks=False)
    d.step(f"**Cut the arms and handle.** Miter one end of each arm at 45 deg, then cut it {fmt_in(Li)} long on the "
           "long point, square at the other end. The handle is a 6\" piece of the same 1x3.",
           focus=["Arm/left", "Arm/right", "Handle"], marks=False)
    d.phase("Assemble")
    d.step(f"**Lay out the V.** Mark the centre of the plate's bottom edge, {fmt_in(xc)} from either end. From it, "
           "draw two lines up at 45 deg with the speed square: they must meet at exactly 90 deg, or the kerfs "
           "won't be square to the miters.", add=["Plate"])
    d.step("**Glue and screw the arms on,** their inside edges on the lines and the mitered ends flat on the "
           "bottom edge, meeting at the centre mark. Drive the screws from the back, countersunk below the "
           "surface so nothing scratches the fence, and keep them more than 3\" above the bottom edge, clear "
           "of the blade.", add=["Arm/left", "Arm/right"], explode=(0, -3, 0),
           hardware=[("#8 x 1-1/4\" flat-head wood screws", 6), ("Wood glue", 1)])
    d.step("**Screw the handle to the back, at the top,** so it clears the top of your fence. Round its edges and "
           "wax the plate's back and bottom edge.", add=["Handle"], explode=(0, 3, 0), view="back",
           hardware=[("#8 x 1-1/4\" flat-head wood screws", 2), ("Paste wax", 1)])
    d.phase("Use it")
    d.step(f"**Set the saw.** Fence {fmt_in(fence, 32)} from the near face of the blade, so a {fmt_in(kerf)} kerf "
           f"lands centred in a {fmt_in(frame_thickness)} frame (plate {fmt_in(T)}, plus half the frame, less half "
           "the kerf). Raise the blade to the kerf depth the frame plan gives, measured from the table. The guard "
           "has to come off; a riving knife that sits below the blade's top can stay.", picture=False)
    d.step("**Cut a test corner first:** glue up two offcuts, kerf them, and check the kerf is centred by flipping "
           "the piece and cutting again. If the two cuts don't line up, nudge the fence half the difference. "
           "Then sit each corner of the frame in the V, face against the plate, hold frame and plate together "
           "above the arms, and push the jig through, past the blade, before you lift the frame out.",
           props=True)
    d.notes = [
        "The first cut kerfs the bottom of the V. That kerf is now your zero: line the frame's corner up over it.",
        "Frames of a different thickness only change the fence setting (the frame_thickness parameter).",
        "Hands stay on the plate and the frame above the arms, never in line with the blade. A toggle clamp "
        "on the plate face is worth adding if you'll cut a lot of corners.",
        "The same jig cuts keys in mitered box corners: stand the box in the V the same way.",
    ]
    return d
