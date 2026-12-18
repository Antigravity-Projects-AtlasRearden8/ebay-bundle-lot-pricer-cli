# eBay Bundle & Lot Pricer CLI

An offline, zero-dependency Python CLI that helps eBay and thrift resellers compare **parting out**, **bundling all**, and **hybrid** strategies for mixed lots—factoring in eBay final value fees, per-order fixed fees, USPS shipping weight tiers, packaging, and listing time.

Built by **Asdale Dynamics, LLC**.

## Why Use This?

When you buy a $30 box of 9 video games, scrap-paper math makes parting out look better ($87 gross vs. $74 bundled). Once you factor in 9 separate $0.30 order fees, 9 shipping labels, 9 mailers, and 106 minutes of listing time, parting out can actually *lose* money while bundling nets $22.50 in 18 minutes.

## Usage

Run directly from the repository without installing anything:

```bash
PYTHONPATH=src python3 -m lot_pricer.cli examples/sample_lot.csv --lot-cost 30
```

Export a CSV breakdown to a file:

```bash
PYTHONPATH=src python3 -m lot_pricer.cli examples/sample_lot.csv --lot-cost 30 --format csv --output report.csv
```

Customize fee rates, bundle discount, or hybrid threshold:

```bash
PYTHONPATH=src python3 -m lot_pricer.cli examples/sample_lot.csv \
  --lot-cost 30 \
  --fee-rate 0.1325 \
  --promoted-rate 0.02 \
  --bundle-discount 0.15 \
  --min-part-out-net 8.0
```

Or install locally in editable mode:

```bash
pip install -e .
lot-pricer examples/sample_lot.csv --lot-cost 30
```

## Input Format

Accepts `.csv` or `.json` files with the following fields:

- `name`: Item name
- `est_price`: Expected individual sale price ($)
- `weight_oz`: Item weight in ounces
- `list_minutes`: Estimated minutes to photograph and list individually (default: `12`)
- `quantity`: Number of identical units (default: `1`)
- `notes`: Optional notes

## Running Tests

```bash
pytest -v
```

## License

MIT License — Copyright (c) 2026 Asdale Dynamics, LLC. See [LICENSE](LICENSE).
