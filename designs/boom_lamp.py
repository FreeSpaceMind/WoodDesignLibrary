"""Boom floor lamp: a height-adjustable post in a sleeve, with a horizontal boom
holding a pendant drum shade out to one side.

The base has the same 11" x 11" footprint as the shelf lamp. Because the shade hangs
out past the base, the post sits toward the back of the base and a steel plate is
hidden underneath. build() runs a tip-over check and puts the numbers in the notes.

Joinery is chosen to avoid chisel work:
* The post is three 1x3 laminations. The middle one stops short to leave a through-slot
  for the boom, and a short cap piece closes the top.
* The sleeve is four ripped 1x4s glued in a pinwheel around a hollow center.
* The sleeve sits in a socket cut in the top layer of a plywood base wrapped in a hardwood band.
"""
from woodplan import Design, Material, Part, fmt_in

PARAMS = {
    "footprint": 11.0,        # base is footprint x footprint
    "boom_top_low": 54.0,     # height of the top of the boom at the lowest setting
    "height_adjust": 12.0,    # total height adjustment
    "height_step": 2.0,       # spacing of the adjustment holes
    "setting": 6.0,           # how far the post is raised in the model and drawings
    "reach": 28.0,            # post center to where the shade hangs
    "tail": 8.0,              # boom behind the post center
    "shade_d": 14.0,
    "shade_h": 8.0,
    "shade_drop": 10.0,       # boom bottom to top of shade
    "sleeve_h": 24.0,
    "plate_t": 0.375,         # steel plate under the base; 0 to leave it out
    "species": "Red oak",
    "density": 0.0255,        # lb/in^3; red oak ~0.0255, white oak ~0.027, poplar ~0.017
}

T = 0.75          # actual thickness of 1x stock
W3, W4 = 2.5, 3.5  # actual widths of 1x3 and 1x4
PLY_DENSITY = 0.024
STEEL_DENSITY = 0.284
SHADE_LB = 1.5    # shade, socket, bulb and cord, hanging at the tip
CLEAR = 1 / 16    # total sliding clearance of the post in the sleeve
PIN = "25/64\" thru for 3/8\" pin"


def build(footprint, boom_top_low, height_adjust, height_step, setting, reach, tail,
          shade_d, shade_h, shade_drop, sleeve_h, plate_t, species, density):
    F = footprint
    if not 0 <= setting <= height_adjust or abs(setting / height_step - round(setting / height_step)) > 1e-6:
        raise ValueError(f"setting must be a multiple of {height_step:g} between 0 and {height_adjust:g}")
    if sleeve_h - 2 - height_adjust < 8:
        raise ValueError("sleeve too short: keep at least 8\" of post inside it at the highest setting")

    d = Design(
        title="Boom Floor Lamp",
        description=(f"Height-adjustable post-and-boom lamp with a {shade_d:g}\" pendant drum shade "
                     f"reaching {reach:g}\" from the post, on an {F:g}\" square weighted base."),
    )
    d.add_material(Material("1x3", f"1x3 {species} S4S", "board", T, W3, lengths=(72, 96), color="#d7b07a"))
    d.add_material(Material("1x4", f"1x4 {species} S4S", "board", T, W4, lengths=(72, 96), color="#d7b07a"))
    d.add_material(Material("ply", "3/4\" birch plywood", "sheet", T, sheet=(24, 24), color="#ead2a6"))
    d.add_material(Material("steel", f"Steel plate {fmt_in(F - 2.5)} x {fmt_in(F - 2.5)} x {fmt_in(plate_t)}",
                            "purchased", color="#6f7479",
                            notes="Online metal suppliers cut to size. Have them drill four countersunk holes, or drill them yourself."))
    d.add_material(Material("shade", f"Drum shade {shade_d:g}\" dia x {shade_h:g}\" tall, pendant (uno) fitter",
                            "purchased", color="#2e2e2e", opacity=0.95,
                            notes="Drawn as a box: the tool has no round parts yet."))
    d.add_material(Material("cord", "Plug-in pendant cord set with inline switch, UL listed, 15 ft", "purchased",
                            color="#222", notes="E26 socket and strain relief included"))

    # ---------------------------------------------------------------- base
    band_h = W3                       # hardwood band, full height of the base
    core = F - 2 * T                  # plywood core inside the band
    deck_z = band_h - 2 * T           # bottom of the plywood (the space below hides the plate)
    base_top = band_h
    socket_floor = deck_z + T         # sleeve stands on the solid deck, inside the top layer's cutout

    # Sleeve (pinwheel) opening and outside size.
    post_x, post_y = W3, 3 * T        # post: 3 laminations stacked along Y, each 2-1/2" wide in X
    ix, iy = post_x + CLEAR, post_y + CLEAR
    ox, oy = ix + 2 * T, iy + 2 * T
    sx0 = T + 1.0                     # 1" of plywood behind the sleeve socket
    sy0 = F / 2 - oy / 2
    px, py = sx0 + T + ix / 2, F / 2  # post center

    d.add(
        Part("Base band", (0, 0, 0), (F, T, band_h), "1x3", tag="front", group="base"),
        Part("Base band", (0, F - T, 0), (F, T, band_h), "1x3", tag="back", group="base"),
        Part("Base band end", (0, T, 0), (T, core, band_h), "1x3", tag="left", group="base"),
        Part("Base band end", (F - T, T, 0), (T, core, band_h), "1x3", tag="right", group="base"),
        Part("Base deck", (T, T, deck_z), (core, core, T), "ply", group="base",
             notes="Screw up through this into the bottom of the sleeve walls."),
        Part("Base top", (T, T, deck_z + T), (core, core, T), "ply", group="base",
             features=[{"type": "rect_cutout", "at": (sx0 - T, sy0 - T), "size": (ox + 1 / 32, oy + 1 / 32),
                        "label": "socket for sleeve"}],
             notes="Drill the cutout corners and cut between them with a jigsaw. Test-fit the sleeve: snug, no slop."),
    )
    if plate_t > 0:
        ps = F - 2.5
        d.add(Part("Steel plate", ((F - ps) / 2, (F - ps) / 2, deck_z - plate_t), (ps, ps, plate_t), "steel", group="base"))

    # --------------------------------------------------------------- sleeve
    walls = [
        ("Sleeve wall", (sx0, sy0), (ix + T, T), "front"),
        ("Sleeve wall, narrow", (sx0 + ix + T, sy0), (T, iy + T), "right"),
        ("Sleeve wall", (sx0 + T, sy0 + iy + T), (ix + T, T), "back"),
        ("Sleeve wall, narrow", (sx0, sy0 + T), (T, iy + T), "left"),
    ]
    pin_u = sleeve_h - 2.0
    for name, (x, y), (dx, dy), tag in walls:
        feats = []
        if "narrow" not in name:   # the pin passes through the front and back walls
            feats = [{"type": "hole", "at": (pin_u, T + ix / 2), "d": 25 / 64, "label": PIN}]
        d.add(Part(name, (x, y, socket_floor), (dx, dy, sleeve_h), "1x4", tag=tag, grain="z", group="post",
                   features=feats, notes="Rip from 1x4. Glue the four walls in a pinwheel around the post, which acts as a form (wax it)."))

    # ----------------------------------------------------------------- post
    cap = 1.5
    boom_h = W3
    post_len = boom_top_low - socket_floor + cap
    pz = socket_floor + setting
    boom_top = boom_top_low + setting
    n_holes = int(round(height_adjust / height_step)) + 1
    first_hole = pin_u - height_adjust          # measured from the post bottom
    holes = {"type": "hole_row", "at": (first_hole, W3 / 2), "pitch": height_step, "count": n_holes,
             "d": 25 / 64, "label": "25/64\" thru"}
    boom_pin = {"type": "hole", "at": (post_len - cap - boom_h / 2, W3 / 2), "d": 25 / 64, "label": PIN + " (boom)"}
    x0, y0 = px - post_x / 2, py - post_y / 2
    note = "Dimensions from the bottom end. Drill all holes through the glued-up post on a drill press."
    d.add(
        Part("Post cheek", (x0, y0, pz), (post_x, T, post_len), "1x3", tag="front", grain="z", cut_extra=1.0,
             group="post", features=[holes, boom_pin], notes=note),
        Part("Post cheek", (x0, y0 + 2 * T, pz), (post_x, T, post_len), "1x3", tag="back", grain="z", cut_extra=1.0,
             group="post", features=[holes, boom_pin], notes=note),
        Part("Post core", (x0, y0 + T, pz), (post_x, T, post_len - cap - boom_h), "1x3", grain="z", cut_extra=1.0,
             group="post", notes="Glue between the cheeks, flush at the bottom."),
        Part("Post cap", (x0, y0 + T, pz + post_len - cap), (post_x, T, cap), "1x3", grain="z", group="post",
             notes="Glue in with the boom (wrapped in tape) clamped in the slot, so the slot fits it exactly."),
    )

    # ----------------------------------------------------------------- boom
    boom_len = tail + reach + 1.0
    bx0 = px - tail
    d.add(Part("Boom", (bx0, py - T / 2, boom_top - boom_h), (boom_len, T, boom_h), "1x3", grain="x", group="boom",
               features=[{"type": "hole", "at": (tail, boom_h / 2), "d": 25 / 64, "label": PIN}],
               notes=f"Also drill a vertical 3/8\" cord hole 1\" from the far end (fit a strain relief)."))

    # ------------------------------------------------------- shade and cord
    hang_x = px + reach
    shade_top = boom_top - boom_h - shade_drop
    d.add(Part("Pendant cord", (hang_x - 0.125, py - 0.125, shade_top), (0.25, 0.25, shade_drop), "cord", group="shade"))
    d.add(Part("Shade", (hang_x - shade_d / 2, py - shade_d / 2, shade_top - shade_h), (shade_d, shade_d, shade_h),
               "shade", group="shade"))

    d.height_marks = [(base_top, "base"), (socket_floor + sleeve_h, "sleeve top"),
                      (shade_top - shade_h, "shade bottom"), (boom_top, "boom top")]
    d.params = dict(footprint=F, boom_top=f"{fmt_in(boom_top_low)} to {fmt_in(boom_top_low + height_adjust)} "
                                         f"(shown at {fmt_in(boom_top)})",
                    reach=reach, tail=tail, shade=f"{shade_d:g}\" x {shade_h:g}\" drum, {shade_drop:g}\" below boom",
                    sleeve_h=sleeve_h, steel_plate=fmt_in(plate_t) if plate_t else "none", species=species)

    # ----------------------------------------------------------- stability
    stab = stability(d, density, F, hang_x, boom_top, py)
    no_plate = stability(d, density, F, hang_x, boom_top, py, skip_plate=True)

    # ------------------------------------------------------------- hardware
    d.add_hardware("3/8\" hardwood dowel, 36\" long", 1, "Cut a 5\" height pin and a 3\" boom pin. Round and wax the ends.")
    d.add_hardware("#8 x 2\" wood screws", 4, "Up through the deck into the bottom of the sleeve walls")
    d.add_hardware("#8 x 1-1/4\" flat-head screws", 4, "Steel plate to the underside of the deck")
    d.add_hardware("1/4\" x 1-1/4\" fluted dowels", 8, "Base band corners, two per corner")
    d.add_hardware("Wood glue (PVA) and 5-minute epoxy", 1, "Epoxy for the sleeve in its socket")
    d.add_hardware("LED A19 bulb, 9 W or less", 1)
    d.add_hardware("Nylon strain-relief bushing for 3/8\" hole", 1, "Holds the cord where it passes through the boom tip")
    d.add_hardware("Cord clips", 4, "Along the top of the boom to the tail, where the cord drops to the outlet")
    d.add_hardware("Felt pads", 4, "On the bottom of the band")
    d.add_hardware("Sandpaper 120/150/180 and finish", 1)

    d.steps = [
        f"**Check your stock.** The plan assumes {species} 1x3 is 3/4\" x 2-1/2\" and 1x4 is 3/4\" x 3-1/2\". "
        "Measure yours. Thickness matters most, because the sleeve and slot fits depend on it.",
        "**Make the post.** Cut the two cheeks and the core long, then glue the core between the cheeks, flush at the bottom. "
        "After it dries, trim the bottom square and cut the top to length.",
        "**Fit the boom and cap.** Wrap the boom in packing tape and clamp it in the slot. Glue the cap above it, so the slot "
        "fits the boom exactly. Remove the boom once the glue has set.",
        f"**Drill the post.** On a drill press, drill the {n_holes} height holes and the boom-pin hole through all three layers. "
        "Drill the boom-pin hole in the boom with it clamped in the slot, so the holes line up.",
        f"**Build the sleeve.** Rip the walls from 1x4 and cut them to {fmt_in(sleeve_h)}. Wrap the post in one layer of "
        "masking tape for clearance and wax it, then glue the walls around it in a pinwheel. Slide the post out "
        "before the glue fully cures. It should slide without binding. Drill the pin hole through the front and back walls.",
        "**Build the base.** Cut the deck and the top layer from plywood, then cut the socket in the top layer. Glue the "
        "layers together. Wrap them in the hardwood band, flush at the top, gluing the band to the plywood edges and "
        "doweling the corners. The band hangs 1\" below the plywood, which leaves room for the plate.",
        "**Set the sleeve.** Test-fit the sleeve in the socket. Epoxy it in, square to the base (check two directions), "
        "then drive 4 screws up through the deck into the sleeve walls.",
        "**Sand and finish** everything. Wax the inside of the sleeve and the post rather than finishing them, so they keep sliding.",
        "**Attach the steel plate** under the deck with 4 flat-head screws.",
        "**Hang the shade.** Feed the pendant cord through the strain relief in the boom tip, set the drop, and clip the "
        "cord along the boom to the tail, where it drops to the outlet. Pin the boom in the post, set the height, add the shade and bulb.",
    ]

    d.notes = [
        f"**Tip-over check, forward.** The lamp weighs about {stab['weight']:.0f} lb, including about {stab['plate']:.0f} lb of steel. "
        f"With the shade hanging, the base resists tipping {stab['ratio']:.1f}x more than the shade pulls it over. "
        f"About {stab['tip_force']:.1f} lb of extra downward pull on the shade would tip the lamp. "
        f"Without the plate that drops to {no_plate['tip_force']:.1f} lb. Keep the plate.",
        f"**Tip-over check, sideways.** About {stab['side_force']:.1f} lb pushing sideways at the boom would tip it. "
        "That is normal for a narrow floor lamp, but put it where it won't be bumped, and consider an anti-tip strap.",
        "The post sits toward the back of the base, which puts more of the base under the shade. "
        "Pointing the boom across the diagonal of the base would help even more, but the tool can't draw angled parts yet.",
        "The boom in the photo slopes upward. Here it's horizontal for the same reason: angled parts aren't supported yet.",
        "The sleeve and post are left unfinished inside and waxed. Film finishes get sticky and make the post bind.",
        "Electrical: use a UL-listed plug-in pendant cord set. The strain relief at the boom tip carries the shade's weight, "
        "so the wire connections never do.",
    ]
    return d


def stability(d: Design, density, F, hang_x, boom_top, py, skip_plate=False):
    """Static tipping about the front edge of the base (x = F) and about a side edge."""
    dens = {"1x3": density, "1x4": density, "ply": PLY_DENSITY, "steel": STEEL_DENSITY}
    items = []
    for p in d.parts:
        if p.material not in dens or (skip_plate and p.material == "steel"):
            continue
        v = p.size[0] * p.size[1] * p.size[2]
        items.append((v * dens[p.material], p.center[0], p.material))
    items.append((SHADE_LB, hang_x, "shade"))
    weight = sum(w for w, _, _ in items)
    resist = sum(w * (F - x) for w, x, _ in items if x < F)
    overturn = sum(w * (x - F) for w, x, _ in items if x >= F)
    side_arm = min(py, F - py)
    return {
        "weight": weight,
        "plate": sum(w for w, _, m in items if m == "steel"),
        "ratio": resist / overturn,
        "tip_force": (resist - overturn) / (hang_x - F),
        "side_force": weight * side_arm / boom_top,
    }


def details(design):
    post = next(p for p in design.parts if p.name == "Post cheek")
    boom = next(p for p in design.parts if p.name == "Boom")
    px = post.center[0]
    bt = boom.origin[2] + boom.size[2]
    top = post.origin[2] + post.size[2]
    F = design.params["footprint"]
    return [
        {"title": "POST HEAD", "view": "front", "box": (px - 4, px + 6, bt - 5, top + 1.5), "scale": 4,
         "dims": [("v", bt - 2.5, bt, px + 6, px + 7.2), ("v", bt, top, px + 6, px + 7.2)]},
        {"title": "BASE", "view": "front", "box": (-0.5, F + 0.5, -1.0, 6), "scale": 4,
         "dims": [("h", 0, F, 0, -0.6), ("v", 0, 2.5, F, F + 1.4)]},
    ]
