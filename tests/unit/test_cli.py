from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from delta import cli
from delta.cli import app, run_screen
from delta.config import V1ScreenConfig, load_screen_config

ROOT = Path(__file__).resolve().parents[2]


def test_repo_config_is_valid():
    cfg = load_screen_config(ROOT / "configs" / "screen_v1.yaml")
    assert cfg.strategy == "single" and len(cfg.universe) == 19


def test_bad_key_rejected():
    with pytest.raises(ValidationError):
        V1ScreenConfig.model_validate({"name": "x", "universe": ["SPY"], "typo": 1})


def test_run_screen_lines(source):
    cfg = V1ScreenConfig(name="t", universe=["XYZ"], strategy="spread", right="P")
    [line] = run_screen(cfg, source)
    assert line.startswith("XYZ 2026-12-18 put spread: buy 99, sell 97")


def test_run_screen_survives_bad_ticker(source):
    def boom(_):
        raise ValueError("no data")

    source.spot = boom
    [line] = run_screen(V1ScreenConfig(name="t", universe=["BAD"]), source)
    assert line == "BAD: error (no data)"


def test_cli_screen(tmp_path, source, monkeypatch):
    monkeypatch.setattr(cli, "_make_source", lambda vendor: source)
    cfg = tmp_path / "c.yaml"
    cfg.write_text("name: t\nuniverse: [XYZ]\n")
    result = CliRunner().invoke(app, ["screen", str(cfg)])
    assert result.exit_code == 0, result.output
    assert "XYZ 2027-01-15 102 call" in result.output
    assert "Not investment advice" in result.output


def test_cli_bad_config_exit_2(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("name: t\nuniverse: [XYZ]\nbogus: 1\n")
    result = CliRunner().invoke(app, ["screen", str(cfg)])
    assert result.exit_code == 2


def test_quote_filter_passed_through(source):
    chain = source.chain("XYZ", source.expiries("XYZ")[1])
    chain.loc[:, ["bid", "ask"]] = 0.0  # kill the lowest-IV EXP2 call
    on = run_screen(V1ScreenConfig(name="t", universe=["XYZ"]), source)
    off = run_screen(V1ScreenConfig(name="t", universe=["XYZ"], quote_filter=False), source)
    assert on[0].startswith("XYZ 2026-12-18 103 call")
    assert off[0].startswith("XYZ 2027-01-15 102 call")
