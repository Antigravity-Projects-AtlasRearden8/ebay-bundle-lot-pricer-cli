"""Core pricing, shipping tier, and strategy comparison engine."""

from .models import DEFAULT_SHIPPING_TIERS, FeeConfig, LotItem, ShippingTier, StrategyResult


def estimate_shipping(
    weight_oz: float,
    tiers: tuple[ShippingTier, ...] = DEFAULT_SHIPPING_TIERS,
) -> tuple[float, str]:
    """Return (shipping_cost, tier_label) for a given total package weight in ounces."""
    if weight_oz < 0:
        raise ValueError("weight_oz cannot be negative")
    for tier in tiers:
        if weight_oz <= tier.max_oz:
            return tier.cost, tier.label
    last = tiers[-1]
    return last.cost, last.label


def _expand_items(items: list[LotItem]) -> list[LotItem]:
    """Expand items with quantity > 1 into individual unit entries."""
    expanded: list[LotItem] = []
    for item in items:
        if item.quantity < 1:
            raise ValueError(f"Item '{item.name}' quantity must be >= 1")
        for _ in range(item.quantity):
            expanded.append(
                LotItem(
                    name=item.name,
                    est_price=item.est_price,
                    weight_oz=item.weight_oz,
                    list_minutes=item.list_minutes,
                    quantity=1,
                    notes=item.notes,
                )
            )
    return expanded


def _calc_order_fees(gross_price: float, config: FeeConfig) -> float:
    """Calculate eBay final value + promoted + per-order fixed fee."""
    rate = config.final_value_rate + config.promoted_rate
    return round(gross_price * rate + config.per_order_fee, 2)


def _hourly_rate(net_profit: float, total_minutes: float) -> float:
    if total_minutes <= 0:
        return 0.0
    return round(net_profit / (total_minutes / 60.0), 2)


def _roi_pct(net_profit: float, lot_cost: float) -> float:
    if lot_cost <= 0:
        return 0.0
    return round((net_profit / lot_cost) * 100.0, 1)


def evaluate_part_out(
    items: list[LotItem],
    lot_cost: float,
    config: FeeConfig | None = None,
) -> StrategyResult:
    """Evaluate selling every item in the lot as its own separate listing."""
    cfg = config or FeeConfig()
    units = _expand_items(items)
    if not units:
        raise ValueError("Cannot evaluate an empty lot")

    gross_sales = sum(u.est_price for u in units)
    ebay_fees = sum(_calc_order_fees(u.est_price, cfg) for u in units)
    shipping_cost = sum(estimate_shipping(u.weight_oz + cfg.packaging_oz)[0] for u in units)
    packaging_cost = len(units) * cfg.packaging_cost_per_order
    total_minutes = sum(u.list_minutes for u in units)
    net_profit = round(gross_sales - ebay_fees - shipping_cost - packaging_cost - lot_cost, 2)

    return StrategyResult(
        name="Part Out (All Individual)",
        orders=len(units),
        gross_sales=round(gross_sales, 2),
        ebay_fees=round(ebay_fees, 2),
        shipping_cost=round(shipping_cost, 2),
        packaging_cost=round(packaging_cost, 2),
        lot_cost=round(lot_cost, 2),
        net_profit=net_profit,
        total_minutes=round(total_minutes, 1),
        hourly_rate=_hourly_rate(net_profit, total_minutes),
        roi_pct=_roi_pct(net_profit, lot_cost),
        notes=f"{len(units)} separate listings",
    )


def evaluate_bundle_all(
    items: list[LotItem],
    lot_cost: float,
    config: FeeConfig | None = None,
) -> StrategyResult:
    """Evaluate bundling all items into a single lot listing."""
    cfg = config or FeeConfig()
    units = _expand_items(items)
    if not units:
        raise ValueError("Cannot evaluate an empty lot")

    raw_total = sum(u.est_price for u in units)
    gross_sales = round(raw_total * (1.0 - cfg.bundle_discount_rate), 2)
    ebay_fees = _calc_order_fees(gross_sales, cfg)
    total_weight = sum(u.weight_oz for u in units) + cfg.packaging_oz
    shipping_cost, tier_label = estimate_shipping(total_weight)
    packaging_cost = cfg.packaging_cost_per_order
    total_minutes = cfg.bundle_list_minutes
    net_profit = round(gross_sales - ebay_fees - shipping_cost - packaging_cost - lot_cost, 2)

    return StrategyResult(
        name="Bundle All (Single Lot)",
        orders=1,
        gross_sales=gross_sales,
        ebay_fees=round(ebay_fees, 2),
        shipping_cost=round(shipping_cost, 2),
        packaging_cost=round(packaging_cost, 2),
        lot_cost=round(lot_cost, 2),
        net_profit=net_profit,
        total_minutes=round(total_minutes, 1),
        hourly_rate=_hourly_rate(net_profit, total_minutes),
        roi_pct=_roi_pct(net_profit, lot_cost),
        notes=f"1 bundle ({int(cfg.bundle_discount_rate * 100)}% lot discount), {tier_label}",
    )


def evaluate_hybrid(
    items: list[LotItem],
    lot_cost: float,
    config: FeeConfig | None = None,
    min_part_out_net: float = 8.0,
) -> StrategyResult:
    """Part out high-net items (>= min_part_out_net) and bundle the rest."""
    cfg = config or FeeConfig()
    units = _expand_items(items)
    if not units:
        raise ValueError("Cannot evaluate an empty lot")

    part_out_units: list[LotItem] = []
    bundle_units: list[LotItem] = []

    for u in units:
        unit_fees = _calc_order_fees(u.est_price, cfg)
        unit_ship, _ = estimate_shipping(u.weight_oz + cfg.packaging_oz)
        unit_net = u.est_price - unit_fees - unit_ship - cfg.packaging_cost_per_order
        if unit_net >= min_part_out_net:
            part_out_units.append(u)
        else:
            bundle_units.append(u)

    if not bundle_units:
        res = evaluate_part_out(units, lot_cost, cfg)
        return StrategyResult(
            name="Hybrid (Part Out Winners + Bundle Rest)",
            orders=res.orders,
            gross_sales=res.gross_sales,
            ebay_fees=res.ebay_fees,
            shipping_cost=res.shipping_cost,
            packaging_cost=res.packaging_cost,
            lot_cost=res.lot_cost,
            net_profit=res.net_profit,
            total_minutes=res.total_minutes,
            hourly_rate=res.hourly_rate,
            roi_pct=res.roi_pct,
            notes="All items met part-out threshold; same as Part Out",
        )

    if not part_out_units:
        res = evaluate_bundle_all(units, lot_cost, cfg)
        return StrategyResult(
            name="Hybrid (Part Out Winners + Bundle Rest)",
            orders=res.orders,
            gross_sales=res.gross_sales,
            ebay_fees=res.ebay_fees,
            shipping_cost=res.shipping_cost,
            packaging_cost=res.packaging_cost,
            lot_cost=res.lot_cost,
            net_profit=res.net_profit,
            total_minutes=res.total_minutes,
            hourly_rate=res.hourly_rate,
            roi_pct=res.roi_pct,
            notes="No items met part-out threshold; same as Bundle All",
        )

    part_gross = sum(u.est_price for u in part_out_units)
    part_fees = sum(_calc_order_fees(u.est_price, cfg) for u in part_out_units)
    part_ship = sum(estimate_shipping(u.weight_oz + cfg.packaging_oz)[0] for u in part_out_units)
    part_pkg = len(part_out_units) * cfg.packaging_cost_per_order
    part_mins = sum(u.list_minutes for u in part_out_units)

    bundle_raw = sum(u.est_price for u in bundle_units)
    bundle_gross = round(bundle_raw * (1.0 - cfg.bundle_discount_rate), 2)
    bundle_fees = _calc_order_fees(bundle_gross, cfg)
    bundle_weight = sum(u.weight_oz for u in bundle_units) + cfg.packaging_oz
    bundle_ship, _ = estimate_shipping(bundle_weight)
    bundle_pkg = cfg.packaging_cost_per_order
    bundle_mins = cfg.bundle_list_minutes

    orders = len(part_out_units) + 1
    gross_sales = round(part_gross + bundle_gross, 2)
    ebay_fees = round(part_fees + bundle_fees, 2)
    shipping_cost = round(part_ship + bundle_ship, 2)
    packaging_cost = round(part_pkg + bundle_pkg, 2)
    total_minutes = round(part_mins + bundle_mins, 1)
    net_profit = round(gross_sales - ebay_fees - shipping_cost - packaging_cost - lot_cost, 2)

    return StrategyResult(
        name="Hybrid (Part Out Winners + Bundle Rest)",
        orders=orders,
        gross_sales=gross_sales,
        ebay_fees=ebay_fees,
        shipping_cost=shipping_cost,
        packaging_cost=packaging_cost,
        lot_cost=round(lot_cost, 2),
        net_profit=net_profit,
        total_minutes=total_minutes,
        hourly_rate=_hourly_rate(net_profit, total_minutes),
        roi_pct=_roi_pct(net_profit, lot_cost),
        notes=f"{len(part_out_units)} individual + 1 bundle of {len(bundle_units)} items",
    )


def analyze_lot(
    items: list[LotItem],
    lot_cost: float,
    config: FeeConfig | None = None,
    min_part_out_net: float = 8.0,
) -> dict:
    """Run all three strategies and return a structured comparison."""
    cfg = config or FeeConfig()
    strategies = [
        evaluate_part_out(items, lot_cost, cfg),
        evaluate_bundle_all(items, lot_cost, cfg),
        evaluate_hybrid(items, lot_cost, cfg, min_part_out_net=min_part_out_net),
    ]
    best_profit = max(strategies, key=lambda s: s.net_profit)
    best_hourly = max(strategies, key=lambda s: s.hourly_rate)
    return {
        "lot_cost": round(lot_cost, 2),
        "item_count": sum(i.quantity for i in items),
        "strategies": strategies,
        "best_profit_strategy": best_profit.name,
        "best_hourly_strategy": best_hourly.name,
    }
