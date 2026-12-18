"""Command-line interface for eBay Bundle & Lot Pricer."""

import argparse
from pathlib import Path

from .engine import analyze_lot
from .io import format_csv, format_markdown, load_items
from .models import FeeConfig


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lot-pricer",
        description="Compare parting out vs. bundling mixed eBay/thrift lots.",
    )
    parser.add_argument("input_file", type=Path, help="Path to lot manifest (.csv or .json)")
    parser.add_argument("--lot-cost", type=float, default=0.0, help="Total cost paid for the lot ($)")
    parser.add_argument(
        "--format",
        choices=["markdown", "csv"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument("--output", type=Path, default=None, help="Optional output file path")
    parser.add_argument(
        "--bundle-discount",
        type=float,
        default=0.15,
        help="Expected buyer discount for bundles as decimal (default: 0.15)",
    )
    parser.add_argument(
        "--fee-rate",
        type=float,
        default=0.1325,
        help="eBay final value fee rate as decimal (default: 0.1325)",
    )
    parser.add_argument(
        "--promoted-rate",
        type=float,
        default=0.0,
        help="Optional promoted listing ad rate as decimal (default: 0.0)",
    )
    parser.add_argument(
        "--min-part-out-net",
        type=float,
        default=8.0,
        help="Minimum individual net profit ($) to part out in hybrid mode (default: 8.0)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    items = load_items(args.input_file)
    config = FeeConfig(
        final_value_rate=args.fee_rate,
        promoted_rate=args.promoted_rate,
        bundle_discount_rate=args.bundle_discount,
    )
    analysis = analyze_lot(
        items=items,
        lot_cost=args.lot_cost,
        config=config,
        min_part_out_net=args.min_part_out_net,
    )

    rendered = format_csv(analysis) if args.format == "csv" else format_markdown(analysis)
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
