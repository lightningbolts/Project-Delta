# Delta

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](https://github.com/the-shop/mitnc/blob/main/LICENSE)

A research platform for American options: pricing, screening, backtesting with
honest costs, and paper trading. It measures whether a strategy beats SPY after
costs. It is not investment advice.

Status: **v2.0.0-alpha**, milestone 1 (repo setup, port v1).

## Setup

```bash
uv sync
```

## Use

```bash
uv run delta screen configs/screen_v1.yaml
```

## Develop

```bash
uv run pytest
uv run ruff check && uv run ruff format --check
uv run mypy
uv run pre-commit install
```

The v1 scripts (`options.py`, `stocks.py`) stay in the repo root until the port
is signed off.
