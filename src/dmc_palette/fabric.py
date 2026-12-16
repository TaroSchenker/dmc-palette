"""Deterministic cross-stitch fabric geometry and six-strand floss skein estimation."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

CM_PER_INCH = 2.54
METERS_PER_INCH = 0.0254
DEFAULT_SKEIN_METERS = 8.0
DEFAULT_ALLOWANCE = 1.2
FABRIC_COUNTS = (6, 8, 10, 11, 13, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40)


@dataclass(frozen=True)
class FlossEstimate:
    stitches: int
    fabric_count: float
    over_threads: int
    stitches_per_inch: float
    strands: int
    total_strands: int
    allowance: float
    skein_meters: float
    floss_meters: float
    floss_yards: float
    skeins: int
    price_per_skein: Optional[float] = None
    estimated_cost: Optional[float] = None


@dataclass(frozen=True)
class FabricSize:
    width_stitches: int
    height_stitches: int
    total_stitches: int
    fabric_count: float
    over_threads: int
    stitches_per_inch: float
    margin_in: float
    margin_cm: float
    design_width_in: float
    design_height_in: float
    design_width_cm: float
    design_height_cm: float
    cut_width_in: float
    cut_height_in: float
    cut_width_cm: float
    cut_height_cm: float
    floss_meters: float
    skeins: int
    price_per_skein: Optional[float] = None
    estimated_cost: Optional[float] = None


def _validate_positive(name: str, value: float, maximum: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")
    if value <= 0 or value > maximum:
        raise ValueError(f"{name} must be in (0, {maximum}].")
    return float(value)


def floss_meters(
    stitches: int,
    fabric_count: float = 14,
    over_threads: int = 1,
    strands: int = 2,
    total_strands: int = 6,
    allowance: float = DEFAULT_ALLOWANCE,
) -> float:
    """Planning estimate of six-strand floss meters for full cross stitches.

    Formula matches stitchpaper.com: two diagonal legs + two reverse-side legs per full cross
    times stitch pitch in meters, multiplied by allowance and (strands / total_strands).
    """
    if isinstance(stitches, bool) or not isinstance(stitches, int) or stitches < 0 or stitches > 100_000_000:
        raise ValueError("stitches must be an integer between 0 and 100,000,000.")
    count = _validate_positive("fabric_count", fabric_count, 100.0)
    if over_threads not in (1, 2):
        raise ValueError("over_threads must be 1 (Aida/over-1) or 2 (evenweave/linen over-2).")
    if isinstance(strands, bool) or not isinstance(strands, int) or strands < 1 or strands > total_strands:
        raise ValueError(f"strands must be an integer between 1 and {total_strands}.")
    allow = _validate_positive("allowance", allowance, 5.0)

    spi = count / float(over_threads)
    legs_per_cross = 2.0 * math.sqrt(2.0) + 2.0
    return (stitches * legs_per_cross * METERS_PER_INCH / spi) * allow * (strands / float(total_strands))


def estimate_floss(
    stitches: int,
    fabric_count: float = 14,
    over_threads: int = 1,
    strands: int = 2,
    total_strands: int = 6,
    allowance: float = DEFAULT_ALLOWANCE,
    skein_meters: float = DEFAULT_SKEIN_METERS,
    price_per_skein: Optional[float] = None,
) -> FlossEstimate:
    """Estimate floss meters, yards, 8 m skeins, and optional caller-supplied cost."""
    sk_m = _validate_positive("skein_meters", skein_meters, 1000.0)
    meters = floss_meters(
        stitches=stitches,
        fabric_count=fabric_count,
        over_threads=over_threads,
        strands=strands,
        total_strands=total_strands,
        allowance=allowance,
    )
    skeins = 0 if stitches == 0 else math.ceil(meters / sk_m)
    cost: Optional[float] = None
    if price_per_skein is not None:
        if isinstance(price_per_skein, bool) or not isinstance(price_per_skein, (int, float)) or not math.isfinite(price_per_skein) or price_per_skein < 0:
            raise ValueError("price_per_skein must be a non-negative finite number.")
        cost = round(skeins * float(price_per_skein), 2)

    return FlossEstimate(
        stitches=stitches,
        fabric_count=float(fabric_count),
        over_threads=over_threads,
        stitches_per_inch=float(fabric_count) / float(over_threads),
        strands=strands,
        total_strands=total_strands,
        allowance=float(allowance),
        skein_meters=sk_m,
        floss_meters=meters,
        floss_yards=meters / 0.9144,
        skeins=skeins,
        price_per_skein=None if price_per_skein is None else float(price_per_skein),
        estimated_cost=cost,
    )


def calculate_fabric_size(
    width_stitches: int,
    height_stitches: int,
    fabric_count: float = 14,
    over_threads: int = 1,
    margin: float = 3.0,
    margin_unit: str = "in",
    strands: int = 2,
    allowance: float = DEFAULT_ALLOWANCE,
    skein_meters: float = DEFAULT_SKEIN_METERS,
    price_per_skein: Optional[float] = None,
) -> FabricSize:
    """Calculate finished design size, cut fabric size, and full-coverage floss estimate."""
    if isinstance(width_stitches, bool) or not isinstance(width_stitches, int) or width_stitches < 1 or width_stitches > 10_000:
        raise ValueError("width_stitches must be an integer between 1 and 10,000.")
    if isinstance(height_stitches, bool) or not isinstance(height_stitches, int) or height_stitches < 1 or height_stitches > 10_000:
        raise ValueError("height_stitches must be an integer between 1 and 10,000.")
    count = _validate_positive("fabric_count", fabric_count, 100.0)
    if over_threads not in (1, 2):
        raise ValueError("over_threads must be 1 or 2.")
    unit = margin_unit.strip().lower()
    if unit not in ("in", "cm"):
        raise ValueError("margin_unit must be 'in' or 'cm'.")
    if isinstance(margin, bool) or not isinstance(margin, (int, float)) or not math.isfinite(margin) or margin < 0:
        raise ValueError("margin must be a non-negative finite number.")
    max_margin = 61.0 if unit == "cm" else 24.0
    if margin > max_margin:
        raise ValueError(f"margin must be <= {max_margin} {unit}.")

    margin_in = float(margin) / CM_PER_INCH if unit == "cm" else float(margin)
    margin_cm = margin_in * CM_PER_INCH
    spi = count / float(over_threads)

    dw_in = width_stitches / spi
    dh_in = height_stitches / spi
    cw_in = dw_in + 2.0 * margin_in
    ch_in = dh_in + 2.0 * margin_in

    total_stitches = width_stitches * height_stitches
    floss = estimate_floss(
        stitches=total_stitches,
        fabric_count=count,
        over_threads=over_threads,
        strands=strands,
        allowance=allowance,
        skein_meters=skein_meters,
        price_per_skein=price_per_skein,
    )

    return FabricSize(
        width_stitches=width_stitches,
        height_stitches=height_stitches,
        total_stitches=total_stitches,
        fabric_count=count,
        over_threads=over_threads,
        stitches_per_inch=spi,
        margin_in=margin_in,
        margin_cm=margin_cm,
        design_width_in=dw_in,
        design_height_in=dh_in,
        design_width_cm=dw_in * CM_PER_INCH,
        design_height_cm=dh_in * CM_PER_INCH,
        cut_width_in=cw_in,
        cut_height_in=ch_in,
        cut_width_cm=cw_in * CM_PER_INCH,
        cut_height_cm=ch_in * CM_PER_INCH,
        floss_meters=floss.floss_meters,
        skeins=floss.skeins,
        price_per_skein=floss.price_per_skein,
        estimated_cost=floss.estimated_cost,
    )
