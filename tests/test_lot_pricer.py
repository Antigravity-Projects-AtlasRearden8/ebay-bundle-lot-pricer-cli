import json
from pathlib import Path

import pytest

from lot_pricer.cli import main
from lot_pricer.engine import (
    analyze_lot,
    estimate_shipping,
    evaluate_bundle_all,
    evaluate_hybrid,
    evaluate_part_out,
)
from lot_pricer.io import format_csv, format_markdown, load_items
from lot_pricer.models import FeeConfig, LotItem


def test_estimate_shipping_tiers():
    cost4, _ = estimate_shipping(3.5)
    cost8, _ = estimate_shipping(8.0)
    cost_heavy, _ = estimate_shipping(120.0)
    assert cost4 == 4.15
    assert cost8 == 4.85
    assert cost_heavy == 17.50


def test_estimate_shipping_negative_raises():
    with pytest.raises(ValueError):
        estimate_shipping(-1.0)


def test_part_out_vs_bundle_vs_hybrid():
    items = [
        LotItem("Mario Kart Wii", est_price=28.0, weight_oz=4.5, list_minutes=12),
        LotItem("Filler Game", est_price=5.0, weight_oz=4.5, list_minutes=12, quantity=4),
    ]
    cfg = FeeConfig()
    part_out = evaluate_part_out(items, lot_cost=20.0, config=cfg)
    bundle_all = evaluate_bundle_all(items, lot_cost=20.0, config=cfg)
    hybrid = evaluate_hybrid(items, lot_cost=20.0, config=cfg, min_part_out_net=8.0)

    assert part_out.orders == 5
    assert bundle_all.orders == 1
    assert hybrid.orders == 2  # 1 winner + 1 bundle of 4 fillers
    assert hybrid.net_profit > part_out.net_profit
    assert hybrid.hourly_rate > part_out.hourly_rate


def test_hybrid_all_winners_matches_part_out():
    items = [LotItem("Rare Item", est_price=50.0, weight_oz=4.0, quantity=2)]
    part_out = evaluate_part_out(items, lot_cost=20.0)
    hybrid = evaluate_hybrid(items, lot_cost=20.0, min_part_out_net=8.0)
    assert hybrid.orders == part_out.orders
    assert hybrid.net_profit == part_out.net_profit


def test_hybrid_no_winners_matches_bundle_all():
    items = [LotItem("Cheap Item", est_price=5.0, weight_oz=4.0, quantity=3)]
    bundle_all = evaluate_bundle_all(items, lot_cost=5.0)
    hybrid = evaluate_hybrid(items, lot_cost=5.0, min_part_out_net=8.0)
    assert hybrid.orders == bundle_all.orders
    assert hybrid.net_profit == bundle_all.net_profit


def test_analyze_lot_and_formatters():
    items = [
        LotItem("Item A", est_price=30.0, weight_oz=5.0),
        LotItem("Item B", est_price=6.0, weight_oz=5.0, quantity=3),
    ]
    analysis = analyze_lot(items, lot_cost=15.0)
    assert analysis["item_count"] == 4
    assert len(analysis["strategies"]) == 3

    md = format_markdown(analysis)
    assert "# eBay Bundle vs. Part-Out Analysis" in md
    assert "Hybrid" in md

    csv_out = format_csv(analysis)
    lines = csv_out.strip().splitlines()
    assert len(lines) == 4  # header + 3 strategies
    assert lines[0].startswith("strategy,orders,gross_sales")


def test_load_items_csv_and_json(tmp_path: Path):
    csv_file = tmp_path / "lot.csv"
    csv_file.write_text(
        "name,est_price,weight_oz,list_minutes,quantity,notes\n"
        "Game A,20.0,4.0,10,2,Good\n",
        encoding="utf-8",
    )
    csv_items = load_items(csv_file)
    assert len(csv_items) == 1
    assert csv_items[0].quantity == 2

    json_file = tmp_path / "lot.json"
    json_file.write_text(
        json.dumps([{"name": "Game B", "est_price": 15.0, "weight_oz": 6.0}]),
        encoding="utf-8",
    )
    json_items = load_items(json_file)
    assert len(json_items) == 1
    assert json_items[0].name == "Game B"


def test_cli_end_to_end(tmp_path: Path, capsys):
    out_file = tmp_path / "report.md"
    exit_code = main(
        [
            "examples/sample_lot.csv",
            "--lot-cost",
            "30",
            "--format",
            "markdown",
            "--output",
            str(out_file),
        ]
    )
    assert exit_code == 0
    content = out_file.read_text(encoding="utf-8")
    assert "Best Net Profit" in content
    assert "Hybrid" in content
