"""Boom floor lamp: height-adjustable post in a sleeve, with a sloped boom carrying a pendant drum shade.

The base keeps an 11" x 11" footprint. Because the shade hangs out past it, the post
sits toward the back of the base and a steel plate is hidden underneath.

Joinery, all from solid stock (no laminating):
* The post is solid 8/4 stock. The boom drops into a slot sawn down from the top
  (two saw cuts, then cut out the waste, square at the bottom) and pivots on a 3/8" pin.
  It rests on a small loose wedge in the slot bottom; a set of wedges at different
  angles (`wedges`) sets the boom angle: pull the pin, swap the wedge.
* The sleeve is four ripped 1x4s glued in a pinwheel around a hollow center.
* The sleeve passes through a single plywood deck and stands on the steel plate.
  A collar of 1x3s around it, glued to the sleeve and screwed up through the deck, keeps it upright.
* The base band corners are joined with one loose tenon each.
"""
import math

from woodplan import Design, Material, Part, fmt_in, stability
from woodplan.finishes import STEEL_DENSITY, plywood_for, species as wood

# Loose tenons at the base band corners: thickness, width, depth into the front/back band, depth into the end.
# Match these to your joiner.
TENON_T, TENON_W, INTO_BAND, INTO_END = 0.25, 1.5, 0.5, 1.0

CATEGORY = "Home"

PARAMS = {
    "footprint": 11.0,        # base is footprint x footprint
    "pivot_low": 52.0,        # height of the boom pin at the lowest setting
    "height_adjust": 12.0,    # total height adjustment
    "height_step": 2.0,       # spacing of the adjustment holes
    "setting": 6.0,           # how far the post is raised in the model and drawings
    "boom_angle": 8.0,        # degrees above horizontal, as built and shown: one of the wedges
    "wedges": (0, 4, 8, 12),  # the wedge set, degrees
    "reach": 28.0,            # post center to where the shade hangs, measured horizontally
    "tail": 8.0,              # boom behind the post center, measured along the boom
    "shade_d": 14.0,
    "shade_h": 8.0,
    "shade_drop": 10.0,       # boom underside to top of shade
    "sleeve_h": 24.0,
    "post": 1.75,             # solid square post (8/4 stock)
    "plate_t": 0.5,           # steel plate under the base; 0 to leave it out
    "species": "Red oak",
}

# Ready-built alternatives shown on the web page ({key: (label, parameter changes)}).
VARIANTS = {
    "default": ("28\" reach, steel plate", {}),
    "short": ("20\" reach", {"reach": 20.0}),
    "noplate": ("No steel plate", {"plate_t": 0.0}),
    "walnut": ("Walnut", {"species": "Walnut"}),
}

T = 0.75             # actual thickness of 1x stock
W3, W4 = 2.5, 3.5    # actual widths of 1x3 and 1x4
CLEAR = 1 / 16       # total sliding clearance of the post in the sleeve
PIN_D = 3 / 8
PIN_HOLE = "25/64\" thru for 3/8\" pin"
MIN_WEDGE = 0.25    # thin end of the steepest wedge


def build(footprint, pivot_low, height_adjust, height_step, setting, boom_angle, wedges, reach, tail,
          shade_d, shade_h, shade_drop, sleeve_h, post, plate_t, species):
    args = dict(locals())
    F = footprint
    sp = wood(species)
    ply = plywood_for(species)
    if not 0 <= setting <= height_adjust or abs(setting / height_step - round(setting / height_step)) > 1e-6:
        raise ValueError(f"setting must be a multiple of {height_step:g} between 0 and {height_adjust:g}")
    if sleeve_h - 2 - height_adjust < 8:
        raise ValueError("sleeve too short: keep at least 8\" of post inside it at the highest setting")
    if boom_angle not in wedges:
        raise ValueError(f"boom_angle must be one of the wedges {wedges}")
    if not 0 <= min(wedges) <= max(wedges) <= 20:
        raise ValueError("wedges from 0 to 20 degrees")
    if post - T < 0.75:
        raise ValueError("post too thin: the slot would leave cheeks under 3/8\" thick")

    d = Design(
        title="Boom Floor Lamp",
        description=(f"Height-adjustable post-and-boom lamp with a {shade_d:g}\" pendant drum shade "
                     f"reaching {reach:g}\" from the post, on an {F:g}\" square weighted base."),
        species=sp.name,
    )
    d.add_material(Material("post", f"8/4 {sp.name}, ripped to {fmt_in(post)} square", "board", post, post,
                            lengths=(72, 96), color=sp.color, density=sp.density,
                            notes="Rip from an 8/4 board, or ask the lumberyard to rip it for you."))
    d.add_material(Material("1x3", f"1x3 {sp.name} S4S", "board", T, W3, lengths=(72, 96), color=sp.color, density=sp.density))
    d.add_material(Material("1x4", f"1x4 {sp.name} S4S", "board", T, W4, lengths=(72, 96), color=sp.color, density=sp.density))
    d.add_material(Material("dowel", "3/8\" hardwood dowel", "board", PIN_D, PIN_D, lengths=(36,), color="#e2c08d",
                            density=sp.density))
    d.add_material(Material("ply", f"3/4\" {ply.name.lower()}", "sheet", T, sheet=(24, 24), color=ply.color, density=ply.density))
    d.add_material(Material("steel", f"Steel plate {fmt_in(F - 2.5)} x {fmt_in(F - 2.5)} x {fmt_in(plate_t)}",
                            "purchased", color="#6f7479", density=STEEL_DENSITY,
                            notes="Online metal suppliers cut to size. Have them drill and countersink four holes, or drill them yourself."))
    d.add_material(Material("shade", f"Drum shade {shade_d:g}\" dia x {shade_h:g}\" tall, pendant (uno) fitter",
                            "purchased", color="#2e2e2e", opacity=0.97, weight=1.0))
    d.add_material(Material("cord", "Plug-in pendant cord set with inline switch, UL listed, 15 ft", "purchased",
                            color="#222", weight=0.5, notes="E26 socket included"))

    # ---------------------------------------------------------------- base
    band_h = W3
    core = F - 2 * T
    deck_z = band_h - T                      # single plywood deck, flush with the top of the band
    ix = post + CLEAR                        # sleeve opening (square)
    ox = ix + 2 * T                          # sleeve outside
    sx0 = 2 * T + 0.25                       # collar sits 1/4" inside the band
    sy0 = F / 2 - ox / 2
    px, py = sx0 + T + ix / 2, F / 2         # post center
    sleeve_z = deck_z                        # sleeve passes through the deck and stands on the plate

    d.add(
        Part("Base band", (0, 0, 0), (F, T, band_h), "1x3", tag="front", group="base"),
        Part("Base band", (0, F - T, 0), (F, T, band_h), "1x3", tag="back", group="base"),
        Part("Base band end", (0, T, 0), (T, core, band_h), "1x3", tag="left", group="base"),
        Part("Base band end", (F - T, T, 0), (T, core, band_h), "1x3", tag="right", group="base"),
        Part("Base deck", (T, T, deck_z), (core, core, T), "ply", group="base",
             features=[{"type": "rect_cutout", "at": (sx0 - T, sy0 - T), "size": (ox + 1 / 32, ox + 1 / 32),
                        "label": "sleeve"}],
             notes="Drill the cutout corners and cut between them with a jigsaw. Test-fit: snug, no slop."),
    )
    if plate_t > 0:
        ps = F - 2.5
        d.add(Part("Steel plate", ((F - ps) / 2, (F - ps) / 2, deck_z - plate_t), (ps, ps, plate_t), "steel", group="base"))

    # Collar around the sleeve, standing on the deck.
    cz = deck_z + T
    d.add(
        Part("Collar", (sx0 - T, sy0 - T, cz), (ox + 2 * T, T, W3), "1x3", tag="front", grain="x", group="base"),
        Part("Collar", (sx0 - T, sy0 + ox, cz), (ox + 2 * T, T, W3), "1x3", tag="back", grain="x", group="base"),
        Part("Collar end", (sx0 - T, sy0, cz), (T, ox, W3), "1x3", tag="left", grain="y", group="base"),
        Part("Collar end", (sx0 + ox, sy0, cz), (T, ox, W3), "1x3", tag="right", grain="y", group="base"),
    )

    # --------------------------------------------------------------- sleeve
    pin_u = sleeve_h - 2.0
    hole = [{"type": "hole", "at": (pin_u, T + ix / 2), "d": 25 / 64, "label": PIN_HOLE}]
    for (x, y), (dx, dy), tag, feats in [
        ((sx0, sy0), (ix + T, T), "front", hole),
        ((sx0 + ix + T, sy0), (T, ix + T), "right", []),
        ((sx0 + T, sy0 + ix + T), (ix + T, T), "back", hole),
        ((sx0, sy0 + T), (T, ix + T), "left", []),
    ]:
        d.add(Part("Sleeve wall" + (", drilled" if feats else ""), (x, y, sleeve_z), (dx, dy, sleeve_h), "1x4",
                   tag=tag, grain="z", group="post", features=feats,
                   notes="Rip from 1x4. Glue the four walls in a pinwheel around the post, which acts as a form."))

    # ----------------------------------------------------------------- post
    a = math.radians(boom_angle)
    boom_h = W3
    half = boom_h / 2 / math.cos(a)                  # vertical half-height of the sloped boom
    # The boom pivots on its pin and rests on a wedge in the square slot bottom. Below the pin, its
    # underside is at -h(x) - (post/2) tan x at the post's back face: the steepest wedge sets the slot bottom.
    A = math.radians(max(wedges))
    drop = lambda x: boom_h / 2 / math.cos(x) + post / 2 * math.tan(x)   # pin to the underside at the back face
    above = half + post / 2 * math.tan(A) + 0.375    # pin to the post top: clears the boom at the steepest wedge
    below = drop(A) + MIN_WEDGE                      # pin to the slot bottom
    post_len = pivot_low + above - sleeve_z
    pz = sleeve_z + setting
    zp = pivot_low + setting                         # boom pin height as shown
    slot_depth = above + below
    wedge = {w: (below - drop(math.radians(w)), below - drop(math.radians(w)) + post * math.tan(math.radians(w)))
             for w in sorted(wedges)}                # angle: (thin end, thick end), the thick end toward the shade
    wedge_list = ", ".join(f"{w:g} deg: " + (f"{fmt_in(t0)} flat" if w == 0 else f"{fmt_in(t0)} to {fmt_in(t1)}")
                           for w, (t0, t1) in wedge.items())
    n_holes = int(round(height_adjust / height_step)) + 1
    d.add(Part("Post", (px - post / 2, py - post / 2, pz), (post, post, post_len), "post", grain="z", group="post",
               thick="y",   # square: the slot's width and the pin holes run across y, like the boom and pins
               features=[
                   {"type": "hole_row", "at": (pin_u - height_adjust, post / 2), "pitch": height_step,
                    "count": n_holes, "d": 25 / 64, "label": "25/64\" thru"},
                   {"type": "hole", "at": (pivot_low - sleeve_z, post / 2), "d": 25 / 64, "label": PIN_HOLE + " (boom)"},
                   {"type": "end_slot", "width": T, "depth": slot_depth,
                    "label": "3/4\" slot, open at top, centred; square bottom"},
               ],
               notes="Dimensions from the bottom end. Holes are square to the faces the slot opens toward."))

    # ----------------------------------------------------------------- boom
    along = reach / math.cos(a)
    boom = Part("Boom", (px - tail, py - T / 2, zp - boom_h / 2), (tail + along + 1.0, T, boom_h), "1x3",
                grain="x", group="boom", rotate=[("y", -boom_angle)], pivot=(px, py, zp),
                features=[{"type": "hole", "at": (tail, boom_h / 2), "d": 25 / 64, "label": PIN_HOLE}],
                notes=f"Also drill a vertical 3/8\" cord hole {fmt_in(along)} from the pin hole (1\" from the far end); fit a strain relief.")
    d.add(boom)

    d.add(Part("Boom pin", (px - PIN_D / 2, py - (post + 0.75) / 2, zp - PIN_D / 2), (PIN_D, post + 0.75, PIN_D),
               "dowel", shape="cylinder", grain="y", group="boom"))
    for w, (t0, t1) in wedge.items():           # the set: the one in use is built in, the rest are spares
        part = Part(f"Wedge, {w:g} deg", (px - post / 2, py - T / 2, zp - below), (post, T, t1), "1x3", shape="prism",
                    profile=[(0, 0), (post, 0), (post, t1), (0, t0)], grain="x", thick="y", group="boom",
                    notes=("In the slot under the boom. " if w == boom_angle else "Spare: swap in to change the boom angle. ")
                          + (f"{fmt_in(t0)} thick, flat." if w == 0 else f"{fmt_in(t0)} at the thin end, {fmt_in(t1)} at the thick end."))
        (d.add if w == boom_angle else d.spare)(part)
    in_use = f"Wedge, {boom_angle:g} deg"
    wedge_names = [f"Wedge, {w:g} deg" for w in wedge]
    hz = sleeve_z + pin_u
    d.add(Part("Height pin", (px - PIN_D / 2, py - 2.25, hz - PIN_D / 2), (PIN_D, 4.5, PIN_D),
               "dowel", shape="cylinder", grain="y", group="post", notes="Round over and wax the ends."))

    # ------------------------------------------------------- shade and cord
    hang = boom.to_world((px + along, py, zp - boom_h / 2))
    shade_top = hang[2] - shade_drop
    d.add(Part("Pendant cord", (hang[0] - 0.125, py - 0.125, shade_top), (0.25, 0.25, shade_drop), "cord",
               shape="cylinder", grain="z", group="shade"))
    d.add(Part("Shade", (hang[0] - shade_d / 2, py - shade_d / 2, shade_top - shade_h), (shade_d, shade_d, shade_h),
               "shade", shape="cylinder", grain="z", group="shade", features=[{"type": "open_ends"}]))

    tip_top = boom.to_world((px + tail + along + 1 - tail, py, zp + boom_h / 2))[2]
    d.height_marks = [(band_h, "base"), (sleeve_z + sleeve_h, "sleeve top"), (shade_top - shade_h, "shade bottom"),
                      (zp + half, "boom at post"), (tip_top, "boom tip")]
    d.load_points = [("shade", (hang[0], py, shade_top - shade_h))]
    d.params = dict(footprint=F, boom_pin=f"{fmt_in(pivot_low)} to {fmt_in(pivot_low + height_adjust)} (shown at {fmt_in(zp)})",
                    boom_angle=f"{boom_angle:g} deg (wedges: " + ", ".join(f"{w:g}" for w in sorted(wedges)) + ")",
                    reach=reach, tail=tail,
                    shade=f"{shade_d:g}\" x {shade_h:g}\" drum, {shade_drop:g}\" below boom",
                    post=f"{fmt_in(post)} square", sleeve_h=sleeve_h,
                    steel_plate=fmt_in(plate_t) if plate_t else "none", species=sp.name)

    # ------------------------------------------------------------- joinery
    d.tenons("Base band end", "Base band", n=1, thick=TENON_T, width=TENON_W, into_b=INTO_BAND, into_a=INTO_END)
    n_tenons = sum(1 for j in d.joints if j["kind"] == "tenon")
    d.glue("Sleeve wall", "Sleeve wall, drilled")
    for c in ("Collar", "Collar end"):
        for w in ("Sleeve wall", "Sleeve wall, drilled"):
            d.glue(c, w)
    d.glue("Collar end", "Collar")
    d.screws("Base deck", "Collar", n=2)

    # ------------------------------------------------------ exploded view
    walls = ["Sleeve wall", "Sleeve wall, drilled"]
    d.explode_hint("Base deck", "Base band end", "up", gaps=0)  # the deck stays in the band; front and back come off
    d.explode_hint("Post", walls, "up")                       # lifts out of the sleeve
    d.explode_hint(in_use, "Post", "up")                # the wedge lifts out of the slot...
    d.explode_hint("Boom", in_use, "up")                # ...and the boom off the wedge
    d.explode_hint("Boom", "Post", None)
    d.explode_hint("Boom pin", "Boom", "front")               # pins pull out sideways...
    d.explode_hint("Boom pin", "Post", None)                  # ...without holding the post to the boom
    d.explode_hint("Height pin", "Post", "front")
    d.explode_hint("Height pin", walls, None)
    d.explode_hint("Pendant cord", "Boom", "down", gaps=0)    # the cord and shade hang from the boom
    d.explode_hint("Shade", "Pendant cord", "down", gaps=0)
    d.screws("Base deck", "Collar end", n=2)

    # ------------------------------------------------------------- hardware
    d.add_hardware("#8 x 1-1/2\" wood screws", 8, "Up through the deck into the collar, two per piece")
    d.add_hardware("#8 x 1\" flat-head screws", 4, "Steel plate to the underside of the deck")
    d.add_hardware(f"Loose tenons, {fmt_in(TENON_T)} x {fmt_in(TENON_W)} x {fmt_in(INTO_BAND + INTO_END)}", n_tenons,
                   "Base band corners, one per corner")
    d.add_hardware("Wood glue (PVA) and 5-minute epoxy", 1, "Epoxy for the sleeve in the deck")
    d.add_hardware("Paste wax", 1, "Inside the sleeve and on the post, so it slides")
    d.add_hardware("LED A19 bulb, 9 W or less", 1)
    d.add_hardware("Nylon strain-relief bushing for 3/8\" hole", 1, "Holds the cord where it passes through the boom tip")
    d.add_hardware("Cord clips", 4, "Along the top of the boom to the tail, where the cord drops to the outlet")
    d.add_hardware("Felt pads", 4, "On the bottom of the band")

    # ---------------------------------------------------------------- tools
    d.add_tool("Tape measure, combination square, sliding bevel, pencil", "Layout; the bevel marks the wedge angles")
    d.add_tool("Digital calipers", "Checking stock sizes and the sleeve fit", optional=True)
    d.add_tool("Table saw", "Ripping the sleeve walls from 1x4 (and the post from 8/4, unless the yard does it)")
    d.add_tool("Miter saw with a stop block", "Crosscuts")
    d.add_tool("Handsaw or bandsaw, chisel or coping saw", "The open slot in the top of the post")
    d.add_tool("Drill press, 25/64\" brad-point bit", "Pin holes square through the post, sleeve and boom")
    d.add_tool("Drill and 3/8\" bit", "Cord hole through the boom")
    d.add_tool("Jigsaw and 1/2\" bit", "The sleeve cutout in the deck")
    d.add_tool("Circular saw and straightedge, or table saw", "Cutting the plywood deck")
    d.add_tool("Loose-tenon joiner (Kreg, Festool Domino or similar) with a 1/4\" cutter", "Base band corners")
    d.add_tool("Bar clamps (4, 18\"+) and spring clamps (8)", "Base band and sleeve glue-ups")
    d.add_tool("Drill/driver", "Screws")
    d.add_tool("Random orbit sander", "Sanding")
    d.add_tool("Metal drill bits and countersink (only if you drill the plate yourself)", "Steel plate holes", optional=True)

    walls = ["Sleeve wall", "Sleeve wall, drilled"]
    d.phase("Prepare and cut")
    d.step(f"**Check your stock.** The plan assumes 1x stock is 3/4\" thick, 1x3 is 2-1/2\" wide, 1x4 is 3-1/2\" wide, "
           f"and the post is {fmt_in(post)} square. Measure yours. The sleeve fit depends on the post size and the 1x "
           "thickness.", picture=False)
    d.step("**Make the post.** Rip it square from 8/4 stock if needed, then cut it to length.", focus=["Post"])
    d.phase("Joinery")
    d.step(f"**Cut the boom slot.** Mark a 3/4\" slot centred on the top of the post, {fmt_in(slot_depth)} deep, "
           "with a square bottom. Saw down both sides to the line, then remove the waste with a coping saw and pare "
           "the bottom flat with a chisel. Pare the sides until the boom slides in snugly.", focus=["Post"])
    d.step(f"**Make the wedges.** The boom pivots on its pin and rests on a small wedge in the slot bottom; the wedge "
           f"sets the angle. Each is {fmt_in(post)} long, 3/4\" thick (the 1x3's thickness) and slopes from its thin "
           f"end to its thick end: {wedge_list}. Lay each out on the face of a 1x3 offcut, near the end, saw it out with "
           "a handsaw or bandsaw (the offcut is your handle; don't cut parts this small on the miter saw), sand to the "
           "line, and write the angle on it. It should push into the slot snugly, thick end toward the shade.",
           focus=wedge_names)
    d.step(f"**Drill the post.** On a drill press, drill the {n_holes} height holes and the boom-pin hole, all through "
           "the slot cheeks' direction. Set the boom in the slot on a wedge, clamp it, and drill its pin hole through the "
           "post holes so they line up.", focus=["Post", "Boom"])
    d.phase("Assemble")
    d.step(f"**Build the sleeve.** Rip the walls from 1x4 and cut them to {fmt_in(sleeve_h)}. Wrap the post in one layer "
           "of masking tape for clearance and wax it, then glue the walls around it in a pinwheel. Slide the post out "
           "before the glue fully cures; it should slide without binding. Drill the pin hole through the two drilled "
           "walls.", focus=walls, as_built=True, hardware=[("Wood glue", 1), ("Paste wax", 1)])
    d.step("**Build the base.** Cut the deck from plywood and cut the sleeve opening. Wrap the deck in the hardwood "
           "band, flush at the top, gluing the band to the plywood edges. Cut a mortise in each end of the two end pieces and a matching "
           f"one in the inside face of the front and back pieces ({fmt_in(INTO_BAND)} deep, so it can't break through), "
           "and glue a tenon into each corner. The band hangs below the deck to hide the plate.",
           add=["Base band", "Base band end", "Base deck"], zoom="mortise",
           hardware=[("Loose tenons", n_tenons), ("Wood glue", 1)])
    d.step("**Set the sleeve.** Push the sleeve down through the deck until it is flush with the underside. Epoxy it "
           "in, square to the deck (check two directions). Glue the collar pieces around it on the deck, then drive two "
           "screws up through the deck into each collar piece.", add=walls + ["Collar", "Collar end"],
           explode=(0, 0, 10), hardware=[("5-minute epoxy", 1), ("#8 x 1-1/2\" wood screws", 8)])
    d.phase("Finish and install")
    d.step("**Stain and finish** everything except the inside of the sleeve and the post's sliding length: wax those "
           "instead (see Finish).", picture=False)
    if plate_t > 0:
        d.step("**Attach the steel plate** under the deck with 4 flat-head screws. The sleeve stands on it.",
               add=["Steel plate"], explode=(0, 0, -5), view="under", hardware=[("#8 x 1\" flat-head screws", 4)])
    d.step("**Hang the shade.** Feed the pendant cord through the strain relief in the boom tip, set the drop, and "
           "clip the cord along the boom to the tail, where it drops to the outlet. Slide the post into the sleeve, push "
           "the wedge into the slot, drop the boom in on it, pin it, set the height, add the shade and bulb.",
           add=["Post", in_use, "Boom", "Boom pin", "Height pin", "Pendant cord", "Shade"], explode=(0, 0, 14),
           hardware=[("Strain-relief bushing", 1), ("Cord clips", 4), ("LED bulb", 1), ("Felt pads", 4)])

    st = stability.analyze(d)
    shade_pull = st.loads[0][1]
    d.notes = [
        "To change the boom angle, take the shade's weight, pull the boom pin, swap the wedge and re-pin. A steeper "
        "wedge lifts the shade (and shortens the reach a little); the boom pivots on the pin, so its hole still lines up.",
        f"The post sits toward the back of the base, so more of the base is under the shade. At {shade_pull:.1f} lb of "
        "pull on the shade to tip it, this is a lamp for a corner, not a walkway.",
    ]
    if plate_t > 0:
        alt = stability.analyze(build(**{**args, "plate_t": 0.0}))
        d.notes.append(f"Without the steel plate it weighs {alt.weight:.0f} lb and about {alt.loads[0][1]:.1f} lb on the shade "
                       "tips it. Keep the plate.")
    d.notes += [
        "Pointing the boom across the diagonal of the base would give about 40% more tipping resistance. "
        "Not done here: the sleeve opening and collar would have to be laid out at 45 degrees, which is fussy to cut.",
        "The slot bottom carries the boom and the pin keeps it there. The shade's weight pushes the boom down onto the "
        "front of the slot, so it can't rotate.",
        "The sleeve and post are waxed, not finished. Film finishes get sticky and make the post bind.",
        "Electrical: use a UL-listed plug-in pendant cord set. The strain relief at the boom tip carries the shade's weight, "
        "so the wire connections never do.",
    ]
    return d


def details(design):
    post = next(p for p in design.parts if p.name == "Post")
    px = post.center[0]
    top = post.bounds(2)[1]
    F = design.params["footprint"]
    return [
        {"title": "POST HEAD", "view": "front", "box": (px - 5, px + 7, top - 7, top + 1.5), "scale": 4,
         "dims": [("h", px - post.size[0] / 2, px + post.size[0] / 2, top, top + 1.0)]},
        {"title": "BASE", "view": "front", "box": (-0.5, F + 0.5, -1.0, 6.5), "scale": 4,
         "dims": [("h", 0, F, 0, -0.6), ("v", 0, 2.5, F, F + 1.4)]},
    ]
