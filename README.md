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
- a docstring whose first line is the description shown by `list`

A design file outside the library also works: `python3 -m woodplan build path/to/design.py`.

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
  keep it convex), e.g. the tapered sides of the vinyl box. `rounded_profile(length, width, r, corners)`
  builds an outline with radiused corners, as on the panel bookcase.
  Place it axis-aligned with `origin` (min corner) and `size`, then optionally rotate it:
  `rotate=[("y", -8)]` about `pivot` (right-hand rule; that example tilts the +X end up 8°).
- Parts with the same name, size, shape and material are grouped in the cut list.
- `features` appear on part drawings (not cut out of the 3D model): `corner_notch`, `hole`,
  `hole_row`, `holes` (a set, each position labelled), `dado`, `notch` (edge notches, e.g. cross-laps), `radius` (labels a rounded corner),
  `rect_cutout`, `end_slot`, and `open_ends` (an open tube, for shades). A `slot` (round-ended)
  is also cut through a prism in the 3D model and drawn on the assembly views.
- Materials are `board` (bought by length, packed onto boards), `sheet` (plywood) or
  `purchased` (left out of the cut list). Give wood a `density` and purchased items a `weight`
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
- `design.add_tool(tool, use)` lists the tools needed; `design.load_points` names points
  (e.g. a hanging shade) for the tip-over check.

## Weight and stability

Every build reports the weight, the centre of gravity, the sideways push at the top that
tips the piece over, and the downward pull at each load point that tips it. The footprint is
the outline of all parts touching the floor. These are static estimates.

## Current limitations

- Angled parts and profiled boards are drawn correctly; miter and bevel angles go in part notes, not their own cut-list column.
- Profiles must be convex (no inside notches) to draw accurately.
- Joinery (dowels, pocket holes) is described in notes and hardware, not modelled.
- Sheet-goods layout estimates how many sheets you need; it isn't a cutting diagram.
- Stain colours are approximations; test on offcuts.
