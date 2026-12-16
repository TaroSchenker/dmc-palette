"""dmc_palette: CIELAB D65 / CIEDE2000 community DMC color matcher and cross-stitch fabric geometry."""

from .color import (
    delta_e_76,
    delta_e_2000,
    hex_to_lab,
    hex_to_rgb,
    lab_to_hex,
    rgb_to_hex,
    rgb_to_lab,
    rgb_to_xyz,
    xyz_to_lab,
)
from .fabric import (
    CM_PER_INCH,
    DEFAULT_SKEIN_METERS,
    FABRIC_COUNTS,
    FabricSize,
    FlossEstimate,
    calculate_fabric_size,
    estimate_floss,
    floss_meters,
)
from .palette import (
    ColorMatch,
    DmcColor,
    THIRD_PARTY_NOTICE,
    all_colors,
    get_color,
    nearest_colors,
    search_colors,
)

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "CM_PER_INCH",
    "DEFAULT_SKEIN_METERS",
    "FABRIC_COUNTS",
    "THIRD_PARTY_NOTICE",
    "ColorMatch",
    "DmcColor",
    "FabricSize",
    "FlossEstimate",
    "all_colors",
    "calculate_fabric_size",
    "delta_e_76",
    "delta_e_2000",
    "estimate_floss",
    "floss_meters",
    "get_color",
    "hex_to_lab",
    "hex_to_rgb",
    "lab_to_hex",
    "nearest_colors",
    "rgb_to_hex",
    "rgb_to_lab",
    "rgb_to_xyz",
    "search_colors",
    "xyz_to_lab",
]
