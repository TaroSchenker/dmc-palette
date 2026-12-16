# dmc-palette

Zero-dependency Python library and CLI for **sRGB -> CIE XYZ (D65) -> CIELAB** conversion, **CIE76 / CIEDE2000** perceptual color-distance matching against the 454-entry community MIT DMC approximate RGB table, **cross-stitch fabric size & cut-margin geometry**, and **six-strand floss skein estimation**.

Companion open-source math library to [Stitchpaper](https://stitchpaper.com/) ([DMC Color Chart](https://stitchpaper.com/dmc-color-chart/) · [Cross Stitch Fabric Calculator](https://stitchpaper.com/cross-stitch-fabric-calculator/)).

> **Important Attribution & Independence Notice:** The bundled 454-color DMC table consists of **community-sourced approximate RGB references** derived from [PaulMakesStuff/Python_Cross_Stitch](https://github.com/PaulMakesStuff/Python_Cross_Stitch) under the MIT License (`Copyright (c) 2018 Paul Makes Stuff`, preserved verbatim in `THIRD-PARTY-NOTICES.txt` and `NOTICE`). This project is independent and is **not** affiliated with, endorsed by, or calibrated by DMC. Always confirm shades against physical thread before stitching.

## Features

- **Pure Python, zero external runtime dependencies** (stdlib `math`, `json`, `dataclasses`, `argparse`).
- **454 community approximate DMC color references** with exact code lookup (`310`, `B5200`, `Ecru`, `666`, etc.) and substring search.
- **Perceptual color science:** exact sRGB companding, CIE XYZ (D65), CIELAB (D65), **CIE76** ($\Delta E^*_{76}$), and **CIEDE2000** ($\Delta E_{00}$, Sharma/Wu/Dalal 2005).
- **Cross-stitch fabric geometry:** finished design size and cut-fabric dimensions in inches and centimetres for any Aida, evenweave, or linen count (`over=1` or `over=2`), plus configurable framing margins.
- **Floss length & skein estimator:** deterministic stitch-geometry formula (two diagonal legs + two reverse-side legs per full cross, 20% allowance, 8 m six-strand skein), with optional **caller-supplied** price per skein (zero hardcoded or scraped store prices).

## Quickstart

```python
from dmc_palette import (
    get_color,
    search_colors,
    nearest_colors,
    calculate_fabric_size,
    estimate_floss,
)

# 1. Nearest community DMC shades by perceptual CIEDE2000 distance
matches = nearest_colors("#22407a", limit=3, metric="ciede2000")
for m in matches:
    print(f"DMC {m.code} ({m.name}) {m.hex} — dE00={m.delta_e:.2f}")

# 2. Code lookup & search
black = get_color("310")
reds = search_colors("crimson")

# 3. Fabric size & cut dimensions (100x120 stitches on 14-ct Aida, 3 in margin)
fab = calculate_fabric_size(100, 120, fabric_count=14, over_threads=1, margin=3.0, margin_unit="in")
print(f"Design: {fab.design_width_in:.2f} x {fab.design_height_in:.2f} in")
print(f"Cut   : {fab.cut_width_in:.2f} x {fab.cut_height_in:.2f} in")
print(f"Floss : {fab.floss_meters:.2f} m ({fab.skeins} skeins)")

# 4. Floss skein estimate with optional caller-supplied unit price
floss = estimate_floss(12000, fabric_count=14, over_threads=1, strands=2, price_per_skein=0.65)
print(floss.skeins, floss.estimated_cost)
```

## CLI Usage

```bash
dmc-palette match "#22407a" --limit 5 --metric ciede2000
dmc-palette lookup 310
dmc-palette search "navy"
dmc-palette fabric --width 100 --height 120 --count 14 --over 1 --margin 3 --unit in
dmc-palette floss --stitches 12000 --count 14 --over 1 --strands 2 --price-per-skein 0.65
dmc-palette notice
```

## Licensing & Third-Party Notices

- Original library code: **MIT License**, `Copyright (c) 2026 Known by One, LLC` (`LICENSE`).
- Bundled 454-color community DMC approximate RGB table: **MIT License**, `Copyright (c) 2018 Paul Makes Stuff` (`THIRD-PARTY-NOTICES.txt` & `NOTICE`).
