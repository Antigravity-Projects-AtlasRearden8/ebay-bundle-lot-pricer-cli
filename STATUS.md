# Status

## What Was Built
- `src/lot_pricer/models.py`: Data models (`LotItem`, `FeeConfig`, `ShippingTier`, `StrategyResult`) and default USPS Ground Advantage / Priority weight tiers.
- `src/lot_pricer/engine.py`: Strategy evaluation engine comparing Part Out, Bundle All, and Hybrid (part out winners >= threshold, bundle the rest), including eBay fees, per-order fees, shipping tier jumps, packaging, and effective hourly rate.
- `src/lot_pricer/io.py`: CSV/JSON lot manifest loader and Markdown/CSV report formatters.
- `src/lot_pricer/cli.py`: `argparse` CLI (`lot-pricer` / `python3 -m lot_pricer.cli`).
- `examples/sample_lot.csv`: Sample 9-item mixed video game lot.
- `tests/test_lot_pricer.py`: Offline `pytest` suite covering shipping tiers, all three strategies, file loading, formatters, and CLI execution.
- `LICENSE`, `README.md`, `pyproject.toml`, `idea.md`.

## How to Run It
```bash
PYTHONPATH=src python3 -m lot_pricer.cli examples/sample_lot.csv --lot-cost 30
```

## Verification Results
- `pytest -v`: 8 passed in 0.04s.
- `PYTHONPATH=src python3 -m lot_pricer.cli examples/sample_lot.csv --lot-cost 30`: Exited 0 and produced Markdown comparison table.

## Known Gaps
- Shipping tiers use built-in USPS Ground Advantage / Priority estimates; custom carrier rate tables via CLI flags are not yet supported.
- Assumes buyer-paid or seller-paid shipping is modeled uniformly as a cost against gross sale price.
