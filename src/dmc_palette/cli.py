"""Command-line interface for dmc-palette."""

from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from importlib import resources
from typing import List, Optional

from .fabric import calculate_fabric_size, estimate_floss
from .palette import THIRD_PARTY_NOTICE, get_color, nearest_colors, search_colors


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dmc-palette",
        description="CIELAB D65 / CIEDE2000 community DMC color matcher and cross-stitch fabric calculator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_match = sub.add_parser("match", help="Find nearest community DMC shades to a hex color.")
    p_match.add_argument("hex_color", help="Hex color such as '#22407a' or 'e31d42'.")
    p_match.add_argument("--limit", type=int, default=5, help="Number of nearest shades (default: 5).")
    p_match.add_argument("--metric", choices=["ciede2000", "cie76"], default="ciede2000")
    p_match.add_argument("--json", action="store_true", dest="as_json")

    p_lookup = sub.add_parser("lookup", help="Look up a DMC code (e.g. 310, B5200, Ecru).")
    p_lookup.add_argument("code")
    p_lookup.add_argument("--json", action="store_true", dest="as_json")

    p_search = sub.add_parser("search", help="Search community DMC colors by code or name.")
    p_search.add_argument("query")
    p_search.add_argument("--json", action="store_true", dest="as_json")

    p_fab = sub.add_parser("fabric", help="Calculate finished design size, cut fabric size, and skeins.")
    p_fab.add_argument("--width", type=int, required=True, help="Pattern width in stitches.")
    p_fab.add_argument("--height", type=int, required=True, help="Pattern height in stitches.")
    p_fab.add_argument("--count", type=float, default=14, help="Fabric count (threads/squares per inch).")
    p_fab.add_argument("--over", type=int, choices=[1, 2], default=1, help="1 for Aida/over-1, 2 for linen over-2.")
    p_fab.add_argument("--margin", type=float, default=3.0, help="Margin on each side.")
    p_fab.add_argument("--unit", choices=["in", "cm"], default="in", help="Margin unit.")
    p_fab.add_argument("--strands", type=int, default=2, help="Strands used out of 6.")
    p_fab.add_argument("--price-per-skein", type=float, default=None, help="Optional caller-supplied unit price.")
    p_fab.add_argument("--json", action="store_true", dest="as_json")

    p_floss = sub.add_parser("floss", help="Estimate six-strand floss meters and skeins for a stitch count.")
    p_floss.add_argument("--stitches", type=int, required=True)
    p_floss.add_argument("--count", type=float, default=14)
    p_floss.add_argument("--over", type=int, choices=[1, 2], default=1)
    p_floss.add_argument("--strands", type=int, default=2)
    p_floss.add_argument("--price-per-skein", type=float, default=None)
    p_floss.add_argument("--json", action="store_true", dest="as_json")

    sub.add_parser("notice", help="Print verbatim MIT third-party attribution and DMC independence notice.")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "match":
        matches = nearest_colors(args.hex_color, limit=args.limit, metric=args.metric)
        if args.as_json:
            print(json.dumps({"notice": THIRD_PARTY_NOTICE, "matches": [dataclasses.asdict(m) for m in matches]}, indent=2))
        else:
            for m in matches:
                print(f"DMC {m.code:<6} {m.hex}  dE({m.metric})={m.delta_e:5.2f}  {m.name}")
        return 0

    if args.command == "lookup":
        c = get_color(args.code)
        if c is None:
            print(f"DMC code not found in 454-entry community table: {args.code}", file=sys.stderr)
            return 1
        if args.as_json:
            print(json.dumps({"notice": THIRD_PARTY_NOTICE, "color": dataclasses.asdict(c)}, indent=2))
        else:
            print(f"DMC {c.code}: {c.name} ({c.hex}, RGB={c.rgb}, Lab={[round(v, 2) for v in c.lab]})")
        return 0

    if args.command == "search":
        hits = search_colors(args.query)
        if args.as_json:
            print(json.dumps({"notice": THIRD_PARTY_NOTICE, "results": [dataclasses.asdict(c) for c in hits]}, indent=2))
        else:
            for c in hits:
                print(f"DMC {c.code:<6} {c.hex}  {c.name}")
        return 0

    if args.command == "fabric":
        res = calculate_fabric_size(
            width_stitches=args.width,
            height_stitches=args.height,
            fabric_count=args.count,
            over_threads=args.over,
            margin=args.margin,
            margin_unit=args.unit,
            strands=args.strands,
            price_per_skein=args.price_per_skein,
        )
        if args.as_json:
            print(json.dumps(dataclasses.asdict(res), indent=2))
        else:
            print(f"Design : {res.design_width_in:.2f} x {res.design_height_in:.2f} in ({res.design_width_cm:.1f} x {res.design_height_cm:.1f} cm)")
            print(f"Cut    : {res.cut_width_in:.2f} x {res.cut_height_in:.2f} in ({res.cut_width_cm:.1f} x {res.cut_height_cm:.1f} cm)")
            print(f"Density: {res.stitches_per_inch:g} stitches/in ({res.total_stitches:,} stitches total)")
            print(f"Floss  : {res.floss_meters:.2f} m ({res.skeins} x 8m skeins)")
            if res.estimated_cost is not None:
                print(f"Cost   : {res.estimated_cost:.2f} (at caller-supplied {res.price_per_skein:.2f}/skein)")
        return 0

    if args.command == "floss":
        res = estimate_floss(
            stitches=args.stitches,
            fabric_count=args.count,
            over_threads=args.over,
            strands=args.strands,
            price_per_skein=args.price_per_skein,
        )
        if args.as_json:
            print(json.dumps(dataclasses.asdict(res), indent=2))
        else:
            print(f"Floss  : {res.floss_meters:.2f} m / {res.floss_yards:.2f} yd ({res.skeins} skeins)")
            if res.estimated_cost is not None:
                print(f"Cost   : {res.estimated_cost:.2f} (at caller-supplied {res.price_per_skein:.2f}/skein)")
        return 0

    if args.command == "notice":
        mit_text = resources.files("dmc_palette.data").joinpath("dmc-MIT.txt").read_text(encoding="utf-8")
        print(THIRD_PARTY_NOTICE)
        print()
        print(mit_text)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
