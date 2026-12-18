"""Input/output helpers for loading lot manifests and formatting reports."""

import csv
import io
import json
from pathlib import Path

from .models import LotItem, StrategyResult


def load_items(path: Path) -> list[LotItem]:
    """Load lot items from a CSV or JSON file."""
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON input must be a list of item objects")
        return [_item_from_dict(row) for row in data]

    if suffix == ".csv":
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            return [_item_from_dict(row) for row in reader]

    raise ValueError(f"Unsupported file format '{suffix}'. Use .csv or .json")


def _item_from_dict(row: dict) -> LotItem:
    return LotItem(
        name=str(row["name"]).strip(),
        est_price=float(row["est_price"]),
        weight_oz=float(row["weight_oz"]),
        list_minutes=float(row.get("list_minutes") or 12.0),
        quantity=int(row.get("quantity") or 1),
        notes=str(row.get("notes") or "").strip(),
    )


def format_markdown(analysis: dict) -> str:
    """Format strategy comparison as a Markdown report."""
    strategies: list[StrategyResult] = analysis["strategies"]
    lines = [
        "# eBay Bundle vs. Part-Out Analysis",
        "",
        f"- **Items in lot:** {analysis['item_count']}",
        f"- **Lot purchase cost:** ${analysis['lot_cost']:.2f}",
        f"- **Best Net Profit:** {analysis['best_profit_strategy']}",
        f"- **Best Hourly Rate:** {analysis['best_hourly_strategy']}",
        "",
        "| Strategy | Orders | Gross | eBay Fees | Shipping | Packaging | Net Profit | Time (min) | $/hr | ROI % | Notes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for s in strategies:
        lines.append(
            f"| {s.name} | {s.orders} | ${s.gross_sales:.2f} | ${s.ebay_fees:.2f} | "
            f"${s.shipping_cost:.2f} | ${s.packaging_cost:.2f} | ${s.net_profit:.2f} | "
            f"{s.total_minutes:.0f} | ${s.hourly_rate:.2f} | {s.roi_pct:.1f}% | {s.notes} |"
        )
    lines.append("")
    return "\n".join(lines)


def format_csv(analysis: dict) -> str:
    """Format strategy comparison as CSV."""
    strategies: list[StrategyResult] = analysis["strategies"]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "strategy",
            "orders",
            "gross_sales",
            "ebay_fees",
            "shipping_cost",
            "packaging_cost",
            "lot_cost",
            "net_profit",
            "total_minutes",
            "hourly_rate",
            "roi_pct",
            "notes",
        ]
    )
    for s in strategies:
        writer.writerow(
            [
                s.name,
                s.orders,
                f"{s.gross_sales:.2f}",
                f"{s.ebay_fees:.2f}",
                f"{s.shipping_cost:.2f}",
                f"{s.packaging_cost:.2f}",
                f"{s.lot_cost:.2f}",
                f"{s.net_profit:.2f}",
                f"{s.total_minutes:.1f}",
                f"{s.hourly_rate:.2f}",
                f"{s.roi_pct:.1f}",
                s.notes,
            ]
        )
    return buf.getvalue()
