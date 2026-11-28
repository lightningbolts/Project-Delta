# Changelog

## v2.0.0-alpha (unreleased)

- New `delta` package (src layout, uv, Python 3.12) with one module per spec section.
- `delta screen <config.yaml>` runs the v1 screener from a validated YAML config.
- v1 screener now prices with the mid instead of `lastPrice`.
- Fixed v1 put spread: it bought the lower strike (a credit spread) while calling it a bear put spread.
- Quote-quality filters (`delta.data.quality`), applied in the screener by default (`quote_filter: false` turns them off).
- Debit spreads with a debit outside (0, width) are rejected as bad quotes.
- Unit and property tests, Ruff, mypy, pre-commit, GitHub Actions CI.
