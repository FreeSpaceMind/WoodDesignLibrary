"""Usage: python -m woodplan designs/floor_lamp.py [-o build/floor_lamp] [--set name=value ...]

A design file defines PARAMS (a dict of defaults) and build(**params) -> Design.
It may also define details(design) -> list of enlarged detail views for sheet 1.
"""
import argparse
import importlib.util
from pathlib import Path

from .output import build_all


def load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser(prog="woodplan")
    ap.add_argument("design", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                    help="override a design parameter, e.g. --set width=12")
    args = ap.parse_args()

    mod = load(args.design)
    params = dict(getattr(mod, "PARAMS", {}))
    for kv in args.set:
        k, v = kv.split("=", 1)
        if k not in params:
            ap.error(f"unknown parameter {k!r}; known: {', '.join(params)}")
        default = params[k]
        params[k] = [float(x) for x in v.split(",")] if isinstance(default, (list, tuple)) else type(default)(v)

    design = mod.build(**params)
    details = mod.details(design) if hasattr(mod, "details") else None
    out = args.out or Path("build") / args.design.stem
    for f in build_all(design, out, details):
        print(f)


if __name__ == "__main__":
    main()
