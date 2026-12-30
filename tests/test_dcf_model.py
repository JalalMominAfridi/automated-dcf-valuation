import json
from pathlib import Path

import pytest

from src.dcf_model import run_dcf, run_scenarios, run_sensitivity_matrix


def load_baseline() -> dict:
    path = Path(__file__).resolve().parent.parent / "config" / "assumptions.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_ev_and_equity_bridge_reconcile() -> None:
    res = run_dcf(load_baseline())
    assert res["cost_of_equity"] == pytest.approx(0.09325, abs=1e-5)
    assert res["after_tax_cost_of_debt"] == pytest.approx(0.0375, abs=1e-5)
    assert res["wacc"] == pytest.approx(0.076525, abs=1e-6)
    assert res["enterprise_value"] == pytest.approx(
        res["pv_explicit_fcff"] + res["pv_terminal_value"], abs=1e-3
    )
    expected_equity = res["enterprise_value"] - res["total_debt"] + res["cash_and_equivalents"]
    assert res["equity_value"] == pytest.approx(expected_equity, abs=1e-3)
    assert res["implied_share_price"] == pytest.approx(
        res["equity_value"] / res["diluted_shares_millions"], abs=1e-3
    )
    assert 0.50 < res["tv_share_of_ev"] < 0.90


def test_scenarios_are_strictly_ordered() -> None:
    by_name = {row["scenario"]: row for row in run_scenarios(load_baseline())}
    assert by_name["bear"]["enterprise_value"] < by_name["base"]["enterprise_value"]
    assert by_name["base"]["enterprise_value"] < by_name["bull"]["enterprise_value"]
    assert by_name["bear"]["implied_share_price"] < by_name["bull"]["implied_share_price"]


def test_sensitivity_grid_size_and_monotonicity() -> None:
    data = load_baseline()
    base_ev = run_dcf(data)["enterprise_value"]
    grid = run_sensitivity_matrix(data)
    assert len(grid) == 25
    assert grid[12]["enterprise_value"] == pytest.approx(base_ev, abs=1e-3)
    assert grid[2]["enterprise_value"] > grid[22]["enterprise_value"]
    assert grid[10]["enterprise_value"] < grid[14]["enterprise_value"]


def test_invalid_inputs_raise() -> None:
    bad_g = load_baseline()
    bad_g["terminal_growth_rate"] = 0.10
    with pytest.raises(ValueError, match="WACC"):
        run_dcf(bad_g)
    bad_w = load_baseline()
    bad_w["equity_weight"] = 0.80
    with pytest.raises(ValueError, match="weights"):
        run_dcf(bad_w)
