"""woodplan command line.

  python -m woodplan list                         designs in the library
  python -m woodplan build boom_floor_lamp        build one (or a path to a design .py file)
  python -m woodplan build --all                  rebuild the whole library + build/library.html
  python -m woodplan params boom_floor_lamp       a design's parameters and defaults
  python -m woodplan stains | woods               finish and species options

build options:
  -o DIR                  output folder (default build/<name>)
  --set NAME=VALUE        override a parameter, e.g. --set width=12 --set shelf_tops=4,20,34
  --stain NAME            stain shown in the preview and written into the plan
"""
import argparse
import itertools
from pathlib import Path

from . import finishes, library
from .output import Plan, build_all, build_library, design_payload


def _coerce(default, value: str):
    if default is None:                     # optional: a number if it reads as one
        try:
            return float(value)
        except ValueError:
            return None if value.lower() == "none" else value
    if isinstance(default, (list, tuple)):
        return [float(x) for x in value.split(",")]
    if isinstance(default, bool):
        return value.lower() in ("1", "true", "yes", "y")
    return type(default)(value)


def build_one(name: str, out: Path | None, sets: list[str], stain: str | None):
    """Build a design (and its ready-made variants, unless parameters were overridden).

    Returns (written files, page payload, variant payloads).
    """
    mod = library.load(name)
    base = dict(getattr(mod, "PARAMS", {}))
    params = dict(base)
    for kv in sets:
        k, v = kv.split("=", 1)
        if k not in params:
            raise SystemExit(f"unknown parameter {k!r}; {Path(name).stem} has: {', '.join(params)}")
        params[k] = _coerce(params[k], v)
    design_id = Path(name).stem

    def make(p):
        design = mod.build(**p)
        design.stain = finishes.stain(stain).name if stain else design.stain
        return design, (mod.details(design) if hasattr(mod, "details") else None)

    variants = dict(getattr(mod, "VARIANTS", {})) if not sets else {}
    options = getattr(mod, "OPTIONS", None) if not sets else None
    choices = {}
    if options:
        # Every combination of one value per option; the one that leaves PARAMS as they are is "default".
        # Combinations the design refuses (ValueError) are left out, and the page greys them out.
        variants = {}
        for combo in itertools.product(*(vals for _, vals in options.values())):
            changes = {k: v for val in combo for k, v in val[2].items()}
            key = "default" if {**base, **changes} == base else ".".join(val[0] for val in combo)
            variants[key] = (" · ".join(val[1] for val in combo), changes)
            choices[key] = {name: val[0] for name, val in zip(options, combo)}
        if "default" not in variants:
            raise SystemExit(f"{design_id}: no OPTIONS combination matches PARAMS")
        variants = {"default": variants.pop("default"), **variants}
    if variants and "default" not in variants:
        variants = {"default": ("Default", {}), **variants}
    extra = []
    for key, (label, changes) in variants.items():
        if key == "default":
            continue
        try:
            design, details = make({**base, **changes})
        except ValueError as e:
            if not options:
                print(f"warning: {design_id} variant {key!r} skipped: {e}")
            continue
        payload = design_payload(f"{design_id}--{key}", Plan(design, details))
        payload.update(id=design_id, variant=key)
        extra.append(payload)
    built = {"default"} | {v["variant"] for v in extra}
    design, details = make(params)
    out = out or Path("build") / design_id
    files, payload = build_all(design, out, details, design_id,
                               variants=[{"key": k, "label": lab, **({"choice": choices[k]} if options else {})}
                                         for k, (lab, _) in variants.items() if k in built],
                               options=[{"name": n, "label": lab,
                                         "values": [{"key": v[0], "label": v[1], "note": v[3] if len(v) > 3 else ""}
                                                    for v in vals]}
                                        for n, (lab, vals) in options.items()] if options else None,
                               variant_payloads=extra)
    payload["category"] = getattr(mod, "CATEGORY", "Other")
    return files, payload, extra


def main():
    ap = argparse.ArgumentParser(prog="woodplan", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("stains")
    sub.add_parser("woods")
    pp = sub.add_parser("params")
    pp.add_argument("design")
    b = sub.add_parser("build")
    b.add_argument("design", nargs="?")
    b.add_argument("--all", action="store_true")
    b.add_argument("-o", "--out", type=Path)
    b.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    b.add_argument("--stain")
    a = ap.parse_args()

    if a.cmd == "list":
        for n in library.names():
            print(f"{n:24} {library.summary(library.load(n))}")
    elif a.cmd == "stains":
        for s in finishes.STAINS.values():
            print(f"{s.name:16} {s.color or '':8} {s.notes}")
    elif a.cmd == "woods":
        for s in finishes.SPECIES.values():
            print(f"{s.name:12} {s.density * 1728:3.0f} lb/ft3  {'blotchy  ' if s.blotchy else '         '}{s.notes}")
    elif a.cmd == "params":
        for k, v in getattr(library.load(a.design), "PARAMS", {}).items():
            print(f"{k:16} {v}")
    elif a.cmd == "build":
        if a.all:
            payloads, extra = [], []
            for n in library.names():
                files, payload, variants = build_one(n, None, [], a.stain)
                payloads.append(payload)
                extra += variants
                for f in files:
                    print(f)
            print(build_library(Path("build"), payloads, extra))
        elif a.design:
            files, _, _ = build_one(a.design, a.out, a.set, a.stain)
            for f in files:
                print(f)
        else:
            ap.error("build needs a design name or --all")


if __name__ == "__main__":
    main()
