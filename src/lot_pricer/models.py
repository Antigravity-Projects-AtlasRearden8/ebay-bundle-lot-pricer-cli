"""Data models and default eBay/shipping configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ShippingTier:
    """Represents a weight-based shipping rate tier."""

    max_oz: float
    cost: float
    label: str


DEFAULT_SHIPPING_TIERS: tuple[ShippingTier, ...] = (
    ShippingTier(4.0, 4.15, "USPS Ground Advantage (<=4 oz)"),
    ShippingTier(8.0, 4.85, "USPS Ground Advantage (<=8 oz)"),
    ShippingTier(12.0, 5.65, "USPS Ground Advantage (<=12 oz)"),
    ShippingTier(16.0, 6.45, "USPS Ground Advantage (<=16 oz)"),
    ShippingTier(32.0, 8.95, "USPS Ground Advantage (<=2 lb)"),
    ShippingTier(48.0, 10.85, "USPS Ground Advantage (<=3 lb)"),
    ShippingTier(80.0, 13.50, "USPS Ground Advantage (<=5 lb)"),
    ShippingTier(float("inf"), 17.50, "USPS Priority / Heavy (>5 lb)"),
)


@dataclass(frozen=True)
class LotItem:
    """A single item (or identical quantity) in a mixed reseller lot."""

    name: str
    est_price: float
    weight_oz: float
    list_minutes: float = 12.0
    quantity: int = 1
    notes: str = ""


@dataclass(frozen=True)
class FeeConfig:
    """Fee, packaging, and bundling assumptions for eBay reselling."""

    final_value_rate: float = 0.1325
    per_order_fee: float = 0.30
    promoted_rate: float = 0.0
    bundle_discount_rate: float = 0.15
    bundle_list_minutes: float = 18.0
    packaging_cost_per_order: float = 0.50
    packaging_oz: float = 2.0


@dataclass(frozen=True)
class StrategyResult:
    """Financial and time breakdown for a listing strategy."""

    name: str
    orders: int
    gross_sales: float
    ebay_fees: float
    shipping_cost: float
    packaging_cost: float
    lot_cost: float
    net_profit: float
    total_minutes: float
    hourly_rate: float
    roi_pct: float
    notes: str = ""
