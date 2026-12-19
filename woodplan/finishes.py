"""Wood species and stain colours.

Densities are typical air-dried values (about 12% moisture) from published wood
tables, converted to lb per cubic inch. Real boards vary by +/-10% or more.
Colours are rough on-screen approximations; always test a stain on an offcut of
the same wood.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Species:
    name: str
    density: float      # lb / in^3
    color: str          # unfinished, for the preview
    blotchy: bool       # takes stain unevenly without a conditioner
    notes: str = ""
    modulus: float = 1.0e6   # stiffness along the grain, psi (Wood Handbook, 12% moisture); for sag checks


_LB_FT3 = 1 / 1728
SPECIES = {s.name.lower(): s for s in [
    Species("Red oak", 44 * _LB_FT3, "#cf9f72", False, "Open grain; takes stain evenly and deeply.", modulus=1.82e+06),
    Species("White oak", 47 * _LB_FT3, "#c9a46d", False, "Takes stain well; more water-resistant than red oak.", modulus=1.78e+06),
    Species("Ash", 42 * _LB_FT3, "#e0c99c", False, "Oak-like grain, lighter colour.", modulus=1.74e+06),
    Species("Hard maple", 44 * _LB_FT3, "#ecd9b0", True, "Very blotch-prone; use a conditioner or gel stain.", modulus=1.83e+06),
    Species("Cherry", 35 * _LB_FT3, "#c98a5e", True, "Darkens with age; usually left natural.", modulus=1.49e+06),
    Species("Walnut", 38 * _LB_FT3, "#7a5236", False, "Usually left natural.", modulus=1.68e+06),
    Species("Poplar", 29 * _LB_FT3, "#e3d3a4", True, "Blotchy, often greenish streaks; best painted or under a gel stain.", modulus=1.58e+06),
    Species("Pine", 25 * _LB_FT3, "#ead6a8", True, "Soft and blotchy; use a conditioner.", modulus=1.24e+06),
    Species("Douglas fir", 33 * _LB_FT3, "#d9a874", True, "Strong grain contrast; stains unevenly.", modulus=1.95e+06),
]}

PLYWOOD = {
    "birch": Species("Birch plywood", 42 * _LB_FT3, "#ead2a6", True, "Blotchy under stain; use a conditioner."),
    "red oak": Species("Red oak plywood", 40 * _LB_FT3, "#d2a578", False, "Matches solid red oak under stain."),
    "white oak": Species("White oak plywood", 42 * _LB_FT3, "#cba56f", False, "Matches solid white oak."),
    "walnut": Species("Walnut plywood", 38 * _LB_FT3, "#7d5539", False, "Walnut face veneer; usually left natural."),
    "maple": Species("Maple plywood", 42 * _LB_FT3, "#ecd9b0", True, "Blotchy; use a conditioner."),
}

STEEL_DENSITY = 0.284  # lb / in^3


def species(name: str) -> Species:
    try:
        return SPECIES[name.lower()]
    except KeyError:
        raise ValueError(f"unknown species {name!r}; known: {', '.join(s.name for s in SPECIES.values())}") from None


def plywood_for(name: str) -> Species:
    """Best-matching plywood face veneer for a solid species."""
    key = name.lower()
    for k in PLYWOOD:
        if k in key:
            return PLYWOOD[k]
    return PLYWOOD["birch"]


@dataclass(frozen=True)
class Stain:
    name: str
    color: str | None   # None = clear finish only
    strength: float     # 0..1 blend of stain colour over the bare wood
    notes: str = ""


STAINS = {s.name.lower(): s for s in [
    Stain("Clear", None, 0.0, "No stain: clear finish only, slight ambering."),
    Stain("Natural", "#c49a5c", 0.2, "Very light amber; evens out tone without changing colour much."),
    Stain("Honey", "#c08a3e", 0.45),
    Stain("Golden oak", "#b0702a", 0.55),
    Stain("Early American", "#7a4c28", 0.62),
    Stain("Provincial", "#694325", 0.68),
    Stain("Special walnut", "#573820", 0.72),
    Stain("Dark walnut", "#3d2716", 0.78),
    Stain("Red mahogany", "#6c2a1b", 0.68),
    Stain("Ebony", "#221a15", 0.86),
    Stain("Weathered gray", "#8c867d", 0.6),
    Stain("Classic gray", "#6c6965", 0.62),
    Stain("Whitewash", "#efe9de", 0.55, "Pickling stain; best on open-grain oak or ash."),
]}


def stain(name: str | None) -> Stain:
    if not name:
        return STAINS["clear"]
    try:
        return STAINS[name.lower()]
    except KeyError:
        raise ValueError(f"unknown stain {name!r}; known: {', '.join(s.name for s in STAINS.values())}") from None


def blend(base: str, s: Stain) -> str:
    if not s.color:
        return base
    a = [int(base.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(s.color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * s.strength):02x}" for x, y in zip(a, b))


def finish_advice(design) -> tuple[list[str], list[tuple[str, int, str]]]:
    """Finishing notes and supplies for the chosen stain and the design's woods."""
    st = stain(design.stain)
    woods = {m.description for m in design.materials.values() if m.takes_stain}
    blotchy = [n for n in woods if any(sp.blotchy and sp.name.lower() in n.lower()
                                       for sp in list(SPECIES.values()) + list(PLYWOOD.values()))]
    notes = [f"**Finish:** {st.name} stain" + (f". {st.notes}" if st.notes else "") if st.color
             else f"**Finish:** clear. {st.notes}"]
    supplies = [("Sandpaper, 120 / 150 / 180 grit", 1, ""),
                ("Clear topcoat: water-based polyurethane or hardwax oil", 1, "1 quart covers this piece several times")]
    if st.color:
        notes.append("Colours on screen are approximate. Test the stain on offcuts of every wood in the piece, "
                     "sanded to the same grit, before committing.")
        supplies.insert(1, (f"{st.name} wood stain", 1, "1/2 pint is plenty"))
        supplies.append(("Lint-free rags and nitrile gloves", 1, "Lay out oily rags flat to dry; they can self-ignite"))
        if blotchy:
            notes.append(f"{', '.join(sorted(blotchy))} can blotch under stain: use a pre-stain conditioner or a gel stain.")
            supplies.insert(2, ("Pre-stain wood conditioner", 1, "For " + ", ".join(sorted(blotchy))))
    return notes, supplies
