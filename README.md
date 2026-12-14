# woodplan

Parametric woodworking plans. You describe a piece of furniture in a short Python
file, as boards placed in 3D, and woodplan generates:

| Output | What it is |
|---|---|
| `plan.md` | Overview, parameters, cut list, lumber shopping list with board-by-board cut layout, hardware, build steps, notes |
| `sheet1-assembly.svg` | Front, side and top views with dimensions, plus enlarged details |
| `sheet2-parts.svg` … | Every unique part, dimensioned, with notches and holes |
| `cutlist.csv` | Cut list for a spreadsheet or cut-optimizer app |
| `preview.html` | Single-file 3D model: orbit, zoom, click a part to identify it, hide groups |

## Usage

```bash
python3 -m woodplan designs/floor_lamp.py                 # -> build/floor_lamp/
python3 -m woodplan designs/floor_lamp.py --set width=12 --set shelf_tops=4,20,34
```

Only the Python standard library is needed. The 3D viewer is pre-bundled in
`woodplan/assets/viewer.bundle.js`; rebuild it only if you change `viewer/viewer.js`:

```bash
cd viewer && npm install && npm run build
```

## Writing a design

A design file defines `PARAMS` (default values) and `build(**params) -> Design`.
Optionally it defines `details(design)` for enlarged views on sheet 1. See
`designs/floor_lamp.py`.

- Units are inches. X = width, Y = depth (front to back), Z = height.
- A `Part` is an axis-aligned board: `origin` is its min corner and `size` its X/Y/Z extent.
  Parts with the same name, size and material are grouped in the cut list.
- `features` (corner notches, holes) appear on part drawings but are not cut out of the 3D model.
- Materials are `board` (bought by length, packed onto boards), `sheet` (plywood) or
  `purchased` (left out of the cut list, e.g. a lamp shade).

## Current limitations

- Rectangular, axis-aligned parts only: no angles, curves, tapers or turned parts.
- Joinery (dowels, pocket holes, dados) is described in notes and hardware, not modeled or drawn.
- Sheet-goods layout is an estimate of how many sheets you need, not a cutting diagram.
