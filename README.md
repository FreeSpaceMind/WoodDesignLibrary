# woodplan

Parametric woodworking plans. Each design is a short Python file that places boards in 3D;
woodplan turns it into everything you need before cutting wood.

| Output | What it is |
|---|---|
| `build/library.html` | **Open this one.** Every design in one self-contained page: a searchable grid of cards, each opening to tabs for the 3D model, BOM & tools, drawings and instructions. Written by `build --all`. |
| `project.html` | The same page for a single design. Prints as a plan. |
| `plan.md` | The same plan as Markdown: parameters, cut list, shopping list with board-by-board layout, hardware and supplies, tools, build steps, finish, weight and stability, notes |
| `sheet1-assembly.svg` | Front, side and top views with dimensions, plus enlarged details |
| `sheet2-parts.svg` … | Every unique part, dimensioned, with notches, holes, slots and cutouts |
| `cutlist.csv` | Cut list for a spreadsheet or cut-optimizer app |

## Online library

Every push to `main` rebuilds all designs and publishes the library with GitHub Pages
(`.github/workflows/pages.yml`). The home page is the library; each design's folder also has
its `project.html`, `plan.md`, SVG sheets and `cutlist.csv`.

One-time setup: repo **Settings → Pages → Build and deployment → Source: GitHub Actions**.
Pages is free for public repositories.

## Usage

```bash
python3 -m woodplan list                                   # designs in the library
python3 -m woodplan params boom_floor_lamp                 # a design's parameters
python3 -m woodplan build boom_floor_lamp                  # -> build/boom_floor_lamp/
python3 -m woodplan build shelf_floor_lamp --set width=12 --set species=Walnut --stain "Dark walnut"
python3 -m woodplan build --all                            # rebuild the whole library
python3 -m woodplan stains                                 # stain options
python3 -m woodplan woods                                  # wood species (density, stain behaviour)
```

Only the Python standard library is needed. The 3D viewer is pre-bundled in
`woodplan/assets/viewer.bundle.js`; rebuild it only if you change `viewer/viewer.js`:

```bash
cd viewer && npm install && npm run build
```

## The library

Designs live in `woodplan/library/`. To add one, drop a new module there; it is picked up
automatically. A design module defines:

- `PARAMS`: default parameter values (overridable with `--set`)
- `build(**params) -> Design`
- `details(design)` (optional): enlarged detail views for the assembly sheet
- `CATEGORY` (optional): `"Home"`, `"Shop"` or `"Jigs"`; the library page groups designs under these, with filter chips. Any other name gets its own group after them.
- `VARIANTS` (optional): ready-made versions for the web page, `{key: (label, {param: value})}`.
  `build --all` builds each one; the page shows a version picker and loads a version's data
  (`build/variants/<design>--<key>.js`) only when it is picked. `project.html` carries its
  versions inline.
- `OPTIONS` (optional, instead of `VARIANTS`): independent choices, one picker each, as
  `{name: (label, [(key, label, {param: value}, note), ...])}`. The picture frame has size, frame
  width and joint. `build --all` builds every combination; the one that leaves `PARAMS` unchanged is
  the default, and combinations that `build` refuses with a `ValueError` are left out. The first
  picker always works and moves the others to the nearest combination that exists. Values of the
  later pickers that don't exist with the current picks are greyed out, with the optional `note`
  (e.g. "glass up to 10\"") saying why. Variant keys are the value keys joined with dots
  (`5x7.slim.half_lap`).
- a docstring whose first line is the description shown by `list`

A design file outside the library also works: `python3 -m woodplan build path/to/design.py`.

### The shop cart standard

`woodplan/shop_standard.py` holds the sizes every shop cart shares, so carts couple, anything made for
the tool wall hangs on any cart, and a benchtop tool bought later bolts to a plate that drops onto any
cart. Every size is from the floor or from a cart's face, never from its frame:

- **Casters** 3" locking, plates 4" off the floor (`CASTER_H`).
- **Tops**: every cart that couples has its top surface at 36" (`WORK_H`), overhanging the body
  1-1/2" (`TOP_OVERHANG`) on each face that couples or carries rails, flush with the hitch blocks and
  rails, so coupled carts make one continuous surface with no gap or step. 39" (`ROUTER_H`) is only
  for outfeed supports beside the router table.
- **Rails**: the tool wall's 1x4 over a 1x2 spacer, 1-1/2" proud, bottom edges at 16", 24", 32" and
  40" (`RAIL_Z`); a face has those that leave a hung holder room to lift clear under the top
  (`rail_heights(underside)`).
- **Hitch**: two 6" 2x4 blocks flat on a face, 1-1/2" proud, bottoms at 10-1/4"; on a side 1" and 13"
  from the front edge, on a front or back 3" to 9" either side of the middle. A toggle draw latch
  across the blocks' tops; right sides and backs carry latches, left sides and fronts keepers.
- **Tool plate**: 24" x 16" of 3/4" plywood, flush in a two-layer top: a sub-top 3/4" down, and on
  it whole-width 1x boards along the sides and across the back that frame the plate, held by two
  1/4-20 knobs into T-nuts. `top_size(side, back)` gives the top sizes that makes (1x3 sides and a
  1x8 back: 29-1/8" x 23-5/16").

A cart design calls `add_rails(d, Face(...), heights)`, `add_hitch(d, Face(...))` and
`add_plate_pocket(d, x0, y0, sub_z, side=, back=)`; each adds its parts (and hardware) in place, or, with
`put=d.prop, prefix="show "`, as props. `Face(side, plane, start, length)` names a cart face: its
side, its world x or y, and its extent. The tool wall's holders use `hanger()`. The **Cart Standard**
design shows all of it on two stand-in carts (with a motion that rolls them apart) and builds the
story stick that marks the heights on any cart, and a tool plate.
The **Utility Cart** is the first cart built to it: a 2x4 frame with a two-layer 1x top framing a
flush tool plate, hitch blocks on both sides (lapping the posts, so they screw into them), rails on
the sides and back, and two slatted shelves. A latch side buys the draw latches; each latch's keeper
goes on the cart that couples to it, so a keeper side buys nothing.

## The page

- **3D model**: wood is textured by species (ring-porous oak and ash, smooth walnut and cherry,
  faint maple, strongly banded fir and pine), with end grain on board ends and the plies showing
  on plywood edges; steel is brushed metal. The textures are drawn in the browser, so the page
  stays one offline file. **See-through** makes the wood translucent to show loose tenons, dowels,
  screws and figure-8 fasteners. **Explode** pulls the parts apart: tenons and dowels float
  between the two parts they join, lined up with both mortises, and screws travel with the part
  they go through. Designs with moving parts get a **Show how it moves** panel (top right; above
  the part info on a phone) with a button per motion: tap to play it out (the box sliding out, the
  gate's pin coming out and the gate swinging down before the bucket slides back), tap again to
  play it back. Fasteners move with their parts.
- **BOM & tools**, in the order you use it: the shopping list (lumber, then hardware and
  supplies), to-scale **cutting diagrams** for every board and sheet (sheets are broken down in rip
  strips, grain along each part's length), the cut list, and the tools (must have, then helpful).
- **Drawings**: the sheets at full width. Tap one (or a cutting diagram) to open it full screen:
  drag to pan, pinch or scroll to zoom, double-tap to zoom in or back out; the back button closes it.
- **Instructions**: the parts inventory, then picture steps grouped in phases (prepare and cut,
  joinery, assemble, finish), with holes drawn where they are drilled and round close-ups when they
  would be too small to read. Text-only steps are a compact full-width row. The joint layout follows
  the steps as a reference, then the finish, weight, stability and **checks**.
- **Print**: the button (or the browser's Print) lays out the shopping list, cutting diagrams, cut
  list, drawings (landscape pages) and two-column steps for printing or saving as PDF.
- The page is laid out for phones first: on a narrow screen the tabs shorten to 3D / BOM / Drawings
  / Steps, the cut list and joint layout become one card per part instead of wide tables, and the
  library is a list with a 3/4 view of each piece, its joinery and any special tools it needs.

## Stains in the 3D view

Pick a preset from the list or the swatches, then adjust its colour and strength. Edits to a
preset are remembered (with a Reset button); "Save as my stain…" keeps a named copy, which
can be deleted. Saved stains live in the browser's local storage, so they persist between
visits on the same computer and browser. The stain in the shopping list is the one passed
to `--stain` at build time.

## Modelling

- Units are inches and pounds. X = width, Y = depth (front to back), Z = height.
- A `Part` is a board (`shape="box"`), round stock (`shape="cylinder"`, axis along its length), or a board cut
  to an outline (`shape="prism"` with `profile=[(u, v), ...]` on its face, u along the length, v across the width;
  keep it convex, or only simply concave), e.g. the tapered sides of the vinyl box. `rounded_profile(length, width, r, corners)`
  builds an outline with radiused corners, as on the panel bookcase.
  Place it axis-aligned with `origin` (min corner) and `size`, then optionally rotate it:
  `rotate=[("y", -8)]` about `pivot` (right-hand rule; that example tilts the +X end up 8°).
- Parts with the same name, size, shape and material are grouped in the cut list.
- `features` appear on part drawings and step pictures, and the 3D view cuts the notches, dados,
  cutouts and holes out of the part (with three-bvh-csg): `corner_notch`, `hole`,
  `hole_row`, `holes` (a set, each position labelled; `"each": False` for a regular grid whose label gives the spacing), `dado`, `notch` (edge notches, e.g. cross-laps), `radius` (labels a rounded corner),
  `rect_cutout`, `end_slot`, and `open_ends` (an open tube, for shades). A `slot` (round-ended)
  is also cut through a prism in the 3D model and drawn on the assembly views.
- Materials are `board` (bought by length, packed onto boards), `sheet` (plywood) or
  `purchased` (left out of the cut list), or `prop` (see props below). Give wood a `density` and purchased items a `weight`
  so the stability check can count them.
- `woodplan.finishes` has wood species (density, colour, whether stain blotches) and stains.
  Set `design.species`; the stain comes from `--stain` and can be changed live in the 3D tab.
- Build steps are written with `design.step(text, ...)`, which the Instructions tab turns into
  picture-led steps in the style of flat-pack instructions. Each step can show parts on their own
  (`focus=[...]`, laid flat as on a bench, or where they sit with `as_built=True`), add parts to the
  growing assembly (`add=[...]`, drawn bold over the parts already placed, pulled out by
  `explode=(dx, dy, dz)`), list the hardware it uses (`hardware=[("Wood glue", 1)]`), look from
  `view="front"`, `"back"` or `"under"`, or have no picture (`picture=False`). Parts are referred to
  as `"Name"`, `"Name/tag"`, or with wildcards (`"Apron/front, *"`). Dados, notches, holes and slots
  are cut into the pictures; each part gets a letter that matches the "What's in it" inventory.
  `design.phase("Joinery")` before a step starts a new phase heading over it and the steps after.
- Joinery is placed from where parts touch: `design.dowels("Apron", "Leg", n=2)`,
  `design.pocket_screws("Shelf", "Apron", n=2, face="down")` (face: `inside`, `outside`, `up`,
  `down`, `front`, `back`, `left`, `right`), `design.screws(a, b)`, `design.fig8(a, b)` and
  `design.tenons("Apron", "Leg", n=1, thick=0.25, width=1.0, into_b=0.5, into_a=1.0)` for loose
  tenons (Domino or Kreg style; `into_b` is the mortise depth in `b`, `into_a` in `a`). A tenon's
  width runs along the longer side of the contact, upright when the contact is square. Every pair of
  an `a` part and a `b` part that touch face to face gets the fasteners spaced along the contact.
  Holes and mortises show in the step pictures (hide them with `Step(marks=False)` before they are
  cut, which also lays the parts flat; `zoom="pocket"`, `"bore"`, `"mortise"` or `"recess"` picks
  which marks get the close-up and face up, and `zoom=False` turns the close-up off) and the
  fasteners in the 3D view. Parts must not be rotated.
- `{"type": "bevel", "corner": (v side, w side), "dv": ..., "dw": ...}` planes a long edge of a
  board at an angle (the record stand's back stop, bevelled to sit flat while it leans): the triangle
  with legs `dv` across the width and `dw` through the thickness comes off that corner the whole
  length. It shows in the pictures, the assembly views, the part drawing (dashed) and the 3D view.
- Notches take `"lean": degrees` for walls that lean toward the far end; the part drawing shows the lean.
- `{"type": "pocket", "pts": [(u, v), ...], "w": (from, to), "label": ...}` removes any outline over
  a range of the thickness (default: all of it): a rabbet along a mitered piece, a spline kerf across a
  corner, a mat's window. It is cut in the pictures and the 3D view; the part drawing shades it (dashed
  if it is inside the board, white if it goes through) and labels it once under the part. The picture
  frame builds its rabbets and kerfs this way, clipping each to the piece's mitered outline.
- Props show how a jig is used: `design.prop(Part(...), ...)` adds things that aren't built, such as
  the frame riding in the spline jig, the saw's rip fence, or the workpiece and hand plane on the
  shooting board. Give them a material with `kind="prop"`. They appear in the thumbnail, in the 3D
  view (labelled "not part of this build", in their own group so they can be hidden) and in steps
  marked `Step(props=True)`, which draw the jig pale and the props bold with name callouts. They
  never reach the cut list, BOM or drawings. A prop whose material has a `weight` does count in the
  stability check, pushed at its top: the router cart carries a 26 lb router table at 39".
- `Step(detail=((x, y, z), radius, "left"))` adds a round close-up of that spot to a step picture, for
  a cut too small or too angled to read at full size (the record stand's leaning stop notch). The
  point is in the piece's own coordinates, so use it with `as_built=True` or `add`; the optional
  view, `"left"`, looks at it nearly side-on.
- `Part(..., thick="y")` says which world axis is a square part's thickness, where the size alone
  can't tell: through-holes and the width of an `end_slot` run along it (the boom lamp's post).
- `design.glue(a, b)` records parts glued face to face with no fastener (an edging strip, a
  glued-up sleeve). Nothing is drawn; the exploded view keeps them together.
- The exploded view is worked out at build time (`woodplan/explode.py`) from how parts touch:
  touching parts move apart along the contact; parts joined by tenons, dowels, screws or glue stay
  lined up across it; overlapping parts (laps, dados) come apart along the axis that frees them
  soonest. It works from world-aligned bounds, so pieces that nest (a post in a sleeve) or are
  rotated (a boom) need help: `design.explode_hint("Post", ["Sleeve wall", ...], "up")` says how a
  part comes off others (`up`, `down`, `left`, `right`, `front`, `back`; `gaps=` for how far, 0 to
  move together) and keeps them lined up across that direction; `direction=None` unlinks two parts
  so neither drags the other (a pin that comes out of one part but passes through another). The
  boom lamp shows all three. The camera pans to keep the exploded piece in view.
- Motions say how a piece moves in use: `design.motion("Empty the bucket").stage("Gate pin",
  move=(0, 4, 0)).stage("Gate", "Gate pin", turn=("y", 90), pivot=(0.75, D, z)).stage("Bucket", "Cyclone",
  move=(0, 12, 0))` (the dust cart's gate swings down on its pivot bolt).
  Stages play in order; each moves the named parts and props (refs as in `find`, props included)
  by `move` inches, or turns them with `turn=("z", 90), pivot=(x, y, z)` (world point). A part can be
  in several stages; the moves add up. The 3D view animates them (`woodplan/motion.py` exports
  them), and `Step(pose="Empty the bucket")` draws the piece with that motion at its end: the
  moved parts bold, with red dashed arrows from where they started (callouts only when four or
  fewer parts are named). The dust cart, router cart and Moxon vise use them.
- Half-laps and housings are `notch` features: overlap the two parts in the model and notch one or
  both (see the shelf lamp's crossbar and the record stand).
- **Joint layout** (`woodplan/layout.py`) turns every mark the joinery placed into dimensions: for
  each part letter, which face, what (mortise, dowel or screw hole, pocket hole, recess), the centre
  line (the joiner or jig fence setting, e.g. "5/8\" from the outside face") and the centres along
  it from a named end or edge, and the depth. Faces are named from the middle of the footprint
  (inside/outside, top/bottom, left/right on the centre line); heights are from the bottom on
  uprights and on parts standing on the floor, otherwise from the top. It is a reference table after the
  steps and in plan.md, and each step that cuts joints lists its rows: a step with
  `zoom="mortise"` (or another kind) gets every mark of that kind, a marking-out step gets the
  marks on the parts it shows.
- `design.spare(part, ...)` adds parts you make but don't build in (the boom lamp's spare wedges):
  they are in the cut list, cutting diagrams and inventory, not the 3D view, drawings or weight.
- `design.load("Shelf", 20, "books")` declares what a shelf carries (lb per running foot) for the
  sag check.
- `design.add_tool(tool, use)` lists the tools needed (`optional=True` for one that helps but has a
  way round it, listed under Helpful); `design.load_points` names points
  (e.g. a hanging shade) for the tip-over check.
- `design.wall_mounted = True` for something screwed to the wall (the tool wall): the stability report gives the weight and skips the tip-over check.

## Weight and stability

Every build reports the weight, the centre of gravity, the sideways push at the top that
tips the piece over, and the downward pull at each load point that tips it. The footprint is
the outline of all parts touching the floor. These are static estimates.

## Checks

Each build checks:

- **Sag** of loaded shelves: deflection = 5wL⁴/384EI with stiffness per species, times 1.5 for
  creep, against 0.02" per foot of span. A rail or edge glued under the shelf is counted as one
  composite beam; one held with figure-8s is counted separately (fastened, not glued).
- **Dowels**: at least 1/8" of wood around each hole, and none deep enough to break through.
- **Tenons**: at least 1/8" of wood around each mortise, none breaking through, and no two mortises
  in the same part running into each other (e.g. two aprons meeting at a leg).
- **Stock**: parts wider than their board, or using most of the longest board.
- **Hardware**: the tenons, dowels, pocket screws and figure-8s placed in the model match the hardware list.

## Current limitations

- Angled parts and profiled boards are drawn correctly; miter and bevel angles go in part notes, not their own cut-list column.
- Profiles must be convex (no inside notches) to draw accurately.
- Joint positions are in the joint layout tables, not dimensioned on the part drawings yet.
- Sheet layouts use rip strips, which is how you'd cut them by hand; a panel optimizer can do better on mixed sizes.
- Wood textures are procedural approximations, not photographs.
- Stain colours are approximations; test on offcuts.
