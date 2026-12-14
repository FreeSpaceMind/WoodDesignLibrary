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
from pathlib import Path

from . import finishes, library
from .output import build_all, build_library


def _coerce(default, value: str):
    if isinstance(default, (list, tuple)):
        return [float(x) for x in value.split(",")]
    if isinstance(default, bool):
        return value.lower() in ("1", "true", "yes", "y")
    return type(default)(value)


def build_one(name: str, out: Path | None, sets: list[str], stain: str | None):
    mod = library.load(name)
    params = dict(getattr(mod, "PARAMS", {}))
    for kv in sets:
        k, v = kv.split("=", 1)
        if k not in params:
            raise SystemExit(f"unknown parameter {k!r}; {Path(name).stem} has: {', '.join(params)}")
        params[k] = _coerce(params[k], v)
    design = mod.build(**params)
    design.stain = finishes.stain(stain).name if stain else design.stain
    details = mod.details(design) if hasattr(mod, "details") else None
    out = out or Path("build") / Path(name).stem
    return build_all(design, out, details, Path(name).stem)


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
            payloads = []
            for n in library.names():
                files, payload = build_one(n, None, [], a.stain)
                payloads.append(payload)
                for f in files:
                    print(f)
            print(build_library(Path("build"), payloads))
        elif a.design:
            files, _ = build_one(a.design, a.out, a.set, a.stain)
            for f in files:
                print(f)
        else:
            ap.error("build needs a design name or --all")


if __name__ == "__main__":
    main()
