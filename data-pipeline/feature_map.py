"""
Maps GeoNames feature class + feature code to a friendly place-type label.
Reference: https://www.geonames.org/export/codes.html
"""
from __future__ import annotations
from typing import Optional

# Ordered list of (feature_class, set_of_codes, friendly_label)
# First matching rule wins. Catch-all at the end of each class.
_RULES: list[tuple[str, Optional[set[str]], str]] = [
    # P – populated places
    ("P", {"PPL", "PPLL", "PPLX", "PPLA", "PPLA2", "PPLA3", "PPLA4", "PPLA5", "PPLC", "PPLCH", "PPLF", "PPLG", "PPLS", "PPLW"}, "City/Town"),
    ("P", None, "City/Town"),

    # T – mountains, hills, peaks
    ("T", {"MT", "MTS", "PK", "PKS", "VLC", "PEAK"}, "Mountain"),
    ("T", {"HLL", "HLLS"}, "Hill"),
    ("T", {"CLF", "RDGE", "RDGE", "PASS", "GAP"}, "Landform"),
    ("T", None, "Landform"),

    # H – water features
    ("H", {"STM", "STMI", "STMB", "STMC", "STMD", "STMH", "STMM", "STMS", "STMSB", "STMX"}, "River"),
    ("H", {"LK", "LKS", "LKC", "LKI", "LKN", "LKNI", "LKO", "LKOI", "LKOT", "LKX", "LKH", "LKSC"}, "Lake"),
    ("H", {"RSV", "RSVI", "RSVT"}, "Reservoir"),
    ("H", {"BAY", "BAYS", "COVE", "GULF", "INLT", "INLTQ", "LAGN"}, "Bay/Inlet"),
    ("H", None, "Water Body"),

    # A – administrative areas
    ("A", {"PCLI", "PCLD", "PCLF", "PCLH", "PCLS", "PCLIX"}, "Country"),
    ("A", {"ADM1", "ADM1H"}, "Region"),
    ("A", {"ADM2", "ADM2H", "ADM3", "ADM3H", "ADM4", "ADM4H", "ADM5", "ADM5H"}, "District"),
    ("A", None, "Region"),

    # L – parks, areas, reserves
    ("L", {"PRK", "PRKX"}, "Park"),
    ("L", {"LCTY", "AREA", "CONT", "RGN", "RGNH", "RGNL"}, "Area"),
    ("L", None, "Area"),

    # V – vegetation
    ("V", None, "Forest"),

    # R – roads, railroads (less interesting for name gen, keep as Other)
    ("R", None, "Other"),

    # S – structures (hotels, schools, buildings — keep as Other)
    ("S", None, "Other"),

    # U – undersea
    ("U", None, "Other"),
]

# Build lookup: (feature_class, feature_code) -> label
_LOOKUP: dict[tuple[str, str], str] = {}
_CLASS_DEFAULT: dict[str, str] = {}

for _fc, _codes, _label in _RULES:
    if _codes is None:
        _CLASS_DEFAULT[_fc] = _label
    else:
        for _code in _codes:
            _LOOKUP[(_fc, _code)] = _label


def get_place_type(feature_class: str, feature_code: str) -> str:
    """Return a friendly place-type label for a GeoNames feature class + code."""
    key = (str(feature_class).strip(), str(feature_code).strip())
    if key in _LOOKUP:
        return _LOOKUP[key]
    if key[0] in _CLASS_DEFAULT:
        return _CLASS_DEFAULT[key[0]]
    return "Other"


# Ordered list for UI display (exclude "Other" and types we don't surface)
DISPLAYABLE_TYPES: list[str] = [
    "City/Town",
    "Mountain",
    "Hill",
    "Landform",
    "River",
    "Lake",
    "Reservoir",
    "Bay/Inlet",
    "Water Body",
    "Region",
    "District",
    "Park",
    "Area",
    "Forest",
    "Country",
]
