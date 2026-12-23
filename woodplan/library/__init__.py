"""The design library. Every module in this package is a design.

A design module defines:
  PARAMS              dict of default parameter values (the CLI can override them with --set)
  CATEGORY            optional: "Home", "Shop" or "Jigs", for grouping on the library page
  build(**params)     returns a woodplan.Design
  details(design)     optional: enlarged detail views for the assembly sheet
Its docstring's first line is the one-line description shown by `woodplan list`.

To add a design, drop a new module in this folder. Nothing else needs registering.
"""
from __future__ import annotations

import importlib
import importlib.util
import pkgutil
from pathlib import Path
from types import ModuleType


def names() -> list[str]:
    return sorted(m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_"))


def load(name_or_path: str) -> ModuleType:
    """A library design by name, or a design file anywhere on disk."""
    path = Path(name_or_path)
    if path.suffix == ".py" and path.exists():
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    if name_or_path not in names():
        raise SystemExit(f"no design named {name_or_path!r}. Library: {', '.join(names())}")
    return importlib.import_module(f"{__name__}.{name_or_path}")


def summary(mod: ModuleType) -> str:
    return (mod.__doc__ or "").strip().splitlines()[0] if mod.__doc__ else ""
