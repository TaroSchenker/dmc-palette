"""Pure deterministic sRGB -> CIE XYZ (D65) -> CIELAB and CIE76 / CIEDE2000 color math."""

from __future__ import annotations

import math
import re
from typing import Sequence, Tuple

RGB = Tuple[int, int, int]
XYZ = Tuple[float, float, float]
Lab = Tuple[float, float, float]

# CIE 1931 2-degree standard observer D65 reference white
D65_X = 0.95047
D65_Y = 1.00000
D65_Z = 1.08883

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})$")


def normalize_hex(hex_str: str) -> str:
    """Validate and normalize a hex color string to lowercase #rrggbb."""
    if not isinstance(hex_str, str):
        raise ValueError("Hex color must be a string.")
    raw = hex_str.strip()
    m = _HEX_RE.match(raw)
    if not m:
        raise ValueError(f"Invalid hex color: {hex_str!r}. Expected #RRGGBB or #RGB.")
    body = m.group(1)
    if len(body) == 3:
        body = "".join(ch * 2 for ch in body)
    return f"#{body.lower()}"


def hex_to_rgb(hex_str: str) -> RGB:
    """Convert a #RRGGBB or #RGB hex string into an (R, G, B) integer tuple in 0..255."""
    h = normalize_hex(hex_str)
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def rgb_to_hex(rgb: Sequence[int]) -> str:
    """Convert an (R, G, B) sequence (0..255) to a lowercase #rrggbb string."""
    if len(rgb) != 3:
        raise ValueError("RGB must contain exactly 3 channels.")
    vals = []
    for ch in rgb:
        if isinstance(ch, bool) or not isinstance(ch, (int, float)) or not math.isfinite(ch):
            raise ValueError(f"Invalid RGB channel value: {ch!r}")
        iv = int(round(ch))
        if iv < 0 or iv > 255:
            raise ValueError(f"RGB channel out of 0..255 range: {ch!r}")
        vals.append(iv)
    return f"#{vals[0]:02x}{vals[1]:02x}{vals[2]:02x}"


def _srgb_to_linear(channel_255: float) -> float:
    v = channel_255 / 255.0
    return ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92


def rgb_to_xyz(rgb: Sequence[float]) -> XYZ:
    """Convert sRGB (0..255) to CIE XYZ using the sRGB / D65 matrix."""
    if len(rgb) != 3:
        raise ValueError("RGB must contain exactly 3 channels.")
    r, g, b = (_srgb_to_linear(float(c)) for c in rgb)
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    return (x, y, z)


def _lab_f(t: float) -> float:
    return math.cbrt(t) if t > 0.008856 else 7.787 * t + 16.0 / 116.0


def xyz_to_lab(xyz: Sequence[float]) -> Lab:
    """Convert CIE XYZ to CIELAB relative to D65 reference white."""
    if len(xyz) != 3:
        raise ValueError("XYZ must contain exactly 3 values.")
    fx = _lab_f(xyz[0] / D65_X)
    fy = _lab_f(xyz[1] / D65_Y)
    fz = _lab_f(xyz[2] / D65_Z)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def rgb_to_lab(rgb: Sequence[float]) -> Lab:
    """Convert sRGB (0..255) directly to CIELAB (D65)."""
    return xyz_to_lab(rgb_to_xyz(rgb))


def hex_to_lab(hex_str: str) -> Lab:
    """Convert a hex color string to CIELAB (D65)."""
    return rgb_to_lab(hex_to_rgb(hex_str))


def lab_to_hex(lab: Sequence[float]) -> str:
    """Convert CIELAB (D65) back to a clamped sRGB #rrggbb hex string."""
    if len(lab) != 3:
        raise ValueError("Lab must contain exactly 3 values.")
    l_star, a_star, b_star = float(lab[0]), float(lab[1]), float(lab[2])
    fy = (l_star + 16.0) / 116.0
    fx = fy + a_star / 500.0
    fz = fy - b_star / 200.0

    def _inv(t: float) -> float:
        t3 = t ** 3
        return t3 if t3 > 0.008856 else (t - 16.0 / 116.0) / 7.787

    x = _inv(fx) * D65_X
    y = _inv(fy) * D65_Y
    z = _inv(fz) * D65_Z

    lin = (
        x * 3.2404542 - y * 1.5371385 - z * 0.4985314,
        -x * 0.9692660 + y * 1.8760108 + z * 0.0415560,
        x * 0.0556434 - y * 0.2040259 + z * 1.0572252,
    )
    channels = []
    for v in lin:
        comp = 1.055 * (v ** (1.0 / 2.4)) - 0.055 if v > 0.0031308 else 12.92 * v
        clamped = max(0.0, min(1.0, comp))
        channels.append(int(round(clamped * 255.0)))
    return f"#{channels[0]:02x}{channels[1]:02x}{channels[2]:02x}"


def delta_e_76(lab1: Sequence[float], lab2: Sequence[float]) -> float:
    """Compute CIE76 Euclidean color distance in CIELAB space."""
    dl = lab1[0] - lab2[0]
    da = lab1[1] - lab2[1]
    db = lab1[2] - lab2[2]
    return math.sqrt(dl * dl + da * da + db * db)


def delta_e_2000(
    lab1: Sequence[float],
    lab2: Sequence[float],
    k_l: float = 1.0,
    k_c: float = 1.0,
    k_h: float = 1.0,
) -> float:
    """Compute CIEDE2000 perceptual color difference (Sharma, Wu, Dalal 2005)."""
    l1, a1, b1 = float(lab1[0]), float(lab1[1]), float(lab1[2])
    l2, a2, b2 = float(lab2[0]), float(lab2[1]), float(lab2[2])

    c1 = math.hypot(a1, b1)
    c2 = math.hypot(a2, b2)
    c_bar = 0.5 * (c1 + c2)
    c_bar7 = c_bar ** 7
    pow25_7 = 25.0 ** 7
    g = 0.5 * (1.0 - math.sqrt(c_bar7 / (c_bar7 + pow25_7)))

    a1_p = (1.0 + g) * a1
    a2_p = (1.0 + g) * a2
    c1_p = math.hypot(a1_p, b1)
    c2_p = math.hypot(a2_p, b2)

    def _hue_deg(ap: float, b: float) -> float:
        if ap == 0.0 and b == 0.0:
            return 0.0
        deg = math.degrees(math.atan2(b, ap))
        return deg + 360.0 if deg < 0.0 else deg

    h1_p = _hue_deg(a1_p, b1)
    h2_p = _hue_deg(a2_p, b2)

    delta_l_p = l2 - l1
    delta_c_p = c2_p - c1_p

    c_prod = c1_p * c2_p
    if c_prod == 0.0:
        delta_h_p = 0.0
    else:
        dh = h2_p - h1_p
        if abs(dh) <= 180.0:
            delta_h_p = dh
        elif dh > 180.0:
            delta_h_p = dh - 360.0
        else:
            delta_h_p = dh + 360.0

    delta_big_h_p = 2.0 * math.sqrt(c_prod) * math.sin(math.radians(delta_h_p / 2.0))

    l_bar_p = 0.5 * (l1 + l2)
    c_bar_p = 0.5 * (c1_p + c2_p)

    if c_prod == 0.0:
        h_bar_p = h1_p + h2_p
    else:
        h_sum = h1_p + h2_p
        if abs(h1_p - h2_p) <= 180.0:
            h_bar_p = 0.5 * h_sum
        elif h_sum < 360.0:
            h_bar_p = 0.5 * (h_sum + 360.0)
        else:
            h_bar_p = 0.5 * (h_sum - 360.0)

    t = (
        1.0
        - 0.17 * math.cos(math.radians(h_bar_p - 30.0))
        + 0.24 * math.cos(math.radians(2.0 * h_bar_p))
        + 0.32 * math.cos(math.radians(3.0 * h_bar_p + 6.0))
        - 0.20 * math.cos(math.radians(4.0 * h_bar_p - 63.0))
    )

    delta_theta = 30.0 * math.exp(-(((h_bar_p - 275.0) / 25.0) ** 2))
    c_bar_p7 = c_bar_p ** 7
    r_c = 2.0 * math.sqrt(c_bar_p7 / (c_bar_p7 + pow25_7))
    l_minus_50_sq = (l_bar_p - 50.0) ** 2
    s_l = 1.0 + (0.015 * l_minus_50_sq) / math.sqrt(20.0 + l_minus_50_sq)
    s_c = 1.0 + 0.045 * c_bar_p
    s_h = 1.0 + 0.015 * c_bar_p * t
    r_t = -math.sin(math.radians(2.0 * delta_theta)) * r_c

    term_l = delta_l_p / (k_l * s_l)
    term_c = delta_c_p / (k_c * s_c)
    term_h = delta_big_h_p / (k_h * s_h)
    return math.sqrt(term_l * term_l + term_c * term_c + term_h * term_h + r_t * term_c * term_h)
