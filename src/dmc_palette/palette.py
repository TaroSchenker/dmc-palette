"""Bundled 454-entry community MIT DMC approximate RGB table and nearest-floss lookup."""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from typing import Dict, List, Optional, Sequence, Tuple, Union

from .color import Lab, RGB, delta_e_76, delta_e_2000, hex_to_lab, hex_to_rgb, rgb_to_lab

THIRD_PARTY_NOTICE = (
    "Bundled 454-color DMC table: community-sourced approximate RGB references derived from "
    "PaulMakesStuff/Python_Cross_Stitch under the MIT License (Copyright (c) 2018 Paul Makes Stuff). "
    "Independent software; not affiliated with, endorsed by, or calibrated by DMC. "
    "Always verify shades against physical embroidery floss."
)


@dataclass(frozen=True)
class DmcColor:
    code: str
    name: str
    hex: str
    rgb: RGB
    lab: Lab


@dataclass(frozen=True)
class ColorMatch:
    code: str
    name: str
    hex: str
    rgb: RGB
    lab: Lab
    delta_e: float
    metric: str


_CACHE: Optional[Tuple[DmcColor, ...]] = None
_BY_CODE: Optional[Dict[str, DmcColor]] = None


def _load() -> Tuple[Tuple[DmcColor, ...], Dict[str, DmcColor]]:
    global _CACHE, _BY_CODE
    if _CACHE is not None and _BY_CODE is not None:
        return _CACHE, _BY_CODE
    raw_text = resources.files("dmc_palette.data").joinpath("dmc.json").read_text(encoding="utf-8")
    raw_items = json.loads(raw_text)
    colors: List[DmcColor] = []
    by_code: Dict[str, DmcColor] = {}
    for item in raw_items:
        rgb_val = hex_to_rgb(item["hex"])
        lab_val = rgb_to_lab(rgb_val)
        entry = DmcColor(
            code=str(item["code"]),
            name=str(item["name"]),
            hex=str(item["hex"]).lower(),
            rgb=rgb_val,
            lab=lab_val,
        )
        colors.append(entry)
        by_code[entry.code.upper()] = entry
    _CACHE = tuple(colors)
    _BY_CODE = by_code
    return _CACHE, _BY_CODE


def all_colors() -> Tuple[DmcColor, ...]:
    """Return all 454 community-sourced approximate DMC color entries."""
    colors, _ = _load()
    return colors


def get_color(code: str) -> Optional[DmcColor]:
    """Look up a single community DMC color by code (case-insensitive, e.g. '310', 'B5200', 'Ecru')."""
    if not isinstance(code, str):
        return None
    _, by_code = _load()
    return by_code.get(code.strip().upper())


def search_colors(query: str) -> List[DmcColor]:
    """Case-insensitive substring search across DMC code and color name."""
    if not isinstance(query, str):
        return []
    q = query.strip().lower()
    if not q:
        return []
    colors, _ = _load()
    return [c for c in colors if q in c.code.lower() or q in c.name.lower()]


def nearest_colors(
    color: Union[str, Sequence[float]],
    limit: int = 5,
    metric: str = "ciede2000",
) -> List[ColorMatch]:
    """Find the nearest community approximate DMC colors to a hex string or (R, G, B) tuple."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1 or limit > 454:
        raise ValueError("limit must be an integer between 1 and 454.")
    metric_key = metric.strip().lower()
    if metric_key not in ("ciede2000", "cie76"):
        raise ValueError("metric must be 'ciede2000' or 'cie76'.")

    target_lab = hex_to_lab(color) if isinstance(color, str) else rgb_to_lab(color)
    dist_fn = delta_e_2000 if metric_key == "ciede2000" else delta_e_76

    colors, _ = _load()
    scored = [
        ColorMatch(
            code=c.code,
            name=c.name,
            hex=c.hex,
            rgb=c.rgb,
            lab=c.lab,
            delta_e=dist_fn(target_lab, c.lab),
            metric=metric_key,
        )
        for c in colors
    ]
    scored.sort(key=lambda m: (m.delta_e, m.code))
    return scored[:limit]
