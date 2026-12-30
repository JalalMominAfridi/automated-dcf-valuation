from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def compute_wacc(assumptions: dict[str, Any]) -> dict[str, float]:
    cost_of_equity = (
        assumptions["risk_free_rate"]
        + assumptions["beta"] * assumptions["equity_risk_premium"]
    )
    after_tax_cost_of_debt = assumptions["pre_tax_cost_of_debt"] * (
        1.0 - assumptions["tax_rate"]
    )
    wacc = (
        assumptions["equity_weight"] * cost_of_equity
        + assumptions["debt_weight"] * after_tax_cost_of_debt
    )
    return {
        "cost_of_equity": cost_of_equity,
        "after_tax_cost_of_debt": after_tax_cost_of_debt,
        "wacc": wacc,
    }


def run_dcf(
    assumptions: dict[str, Any],
    *,
    wacc_override: float | None = None,
    terminal_growth_override: float | None = None,
) -> dict[str, Any]:
    weight_sum = assumptions["equity_weight"] + assumptions["debt_weight"]
    if abs(weight_sum - 1.0) > 1e-6:
        raise ValueError("Equity and debt weights must sum to 1.0.")
    if assumptions["diluted_shares_millions"] <= 0:
        raise ValueError("Diluted share count must be positive.")

    rates = compute_wacc(assumptions)
    wacc = rates["wacc"] if wacc_override is None else wacc_override
    g_terminal = (
        assumptions["terminal_growth_rate"]
        if terminal_growth_override is None
        else terminal_growth_override
    )
    if wacc <= g_terminal:
        raise ValueError("WACC must be strictly greater than terminal growth rate.")

    schedule: list[dict[str, float | int]] = []
    prev_revenue = float(assumptions["base_revenue"])
    for year, growth in enumerate(assumptions["revenue_growth_rates"], start=1):
        revenue = prev_revenue * (1.0 + growth)
        operating_cost = revenue * assumptions["operating_cost_pct"]
        ebit = revenue - operating_cost
        nopat = ebit * (1.0 - assumptions["tax_rate"])
        da = revenue * assumptions["da_pct"]
        capex = revenue * assumptions["capex_pct"]
        delta_nwc = (revenue - prev_revenue) * assumptions["nwc_pct_of_revenue"]
        fcff = nopat + da - capex - delta_nwc
        discount_factor = 1.0 / ((1.0 + wacc) ** year)
        pv_fcff = fcff * discount_factor
        schedule.append({
            "year": year,
            "revenue": round(revenue, 4),
            "operating_cost": round(operating_cost, 4),
            "ebit": round(ebit, 4),
            "nopat": round(nopat, 4),
            "da": round(da, 4),
            "capex": round(capex, 4),
            "delta_nwc": round(delta_nwc, 4),
            "fcff": round(fcff, 4),
            "discount_factor": round(discount_factor, 6),
            "pv_fcff": round(pv_fcff, 4),
        })
        prev_revenue = revenue

    horizon = len(schedule)
    pv_explicit_fcff = sum(float(row["pv_fcff"]) for row in schedule)
    final_fcff = float(schedule[-1]["fcff"])
    terminal_value = (final_fcff * (1.0 + g_terminal)) / (wacc - g_terminal)
    pv_terminal_value = terminal_value / ((1.0 + wacc) ** horizon)
    enterprise_value = pv_explicit_fcff + pv_terminal_value
    tv_share_of_ev = pv_terminal_value / enterprise_value

    total_debt = float(assumptions["total_debt"])
    cash = float(assumptions["cash_and_equivalents"])
    net_debt = total_debt - cash
    equity_value = enterprise_value - net_debt
    implied_share_price = equity_value / float(assumptions["diluted_shares_millions"])

    return {
        "cost_of_equity": round(rates["cost_of_equity"], 6),
        "after_tax_cost_of_debt": round(rates["after_tax_cost_of_debt"], 6),
        "wacc": round(wacc, 6),
        "terminal_growth_rate": round(g_terminal, 6),
        "pv_explicit_fcff": round(pv_explicit_fcff, 4),
        "terminal_value": round(terminal_value, 4),
        "pv_terminal_value": round(pv_terminal_value, 4),
        "tv_share_of_ev": round(tv_share_of_ev, 4),
        "enterprise_value": round(enterprise_value, 4),
        "total_debt": round(total_debt, 4),
        "cash_and_equivalents": round(cash, 4),
        "net_debt": round(net_debt, 4),
        "equity_value": round(equity_value, 4),
        "diluted_shares_millions": round(float(assumptions["diluted_shares_millions"]), 4),
        "implied_share_price": round(implied_share_price, 4),
        "schedule": schedule,
    }


def run_scenarios(assumptions: dict[str, Any]) -> list[dict[str, Any]]:
    base_wacc = compute_wacc(assumptions)["wacc"]
    rows: list[dict[str, Any]] = []
    for name, adj in assumptions["scenarios"].items():
        case = dict(assumptions)
        case["revenue_growth_rates"] = [
            g + adj["growth_delta"] for g in assumptions["revenue_growth_rates"]
        ]
        case["operating_cost_pct"] = (
            assumptions["operating_cost_pct"] + adj["operating_cost_pct_delta"]
        )
        res = run_dcf(
            case,
            wacc_override=base_wacc + adj["wacc_delta"],
            terminal_growth_override=(
                assumptions["terminal_growth_rate"] + adj["terminal_growth_delta"]
            ),
        )
        rows.append({
            "scenario": name,
            "wacc": res["wacc"],
            "terminal_growth_rate": res["terminal_growth_rate"],
            "pv_explicit_fcff": res["pv_explicit_fcff"],
            "pv_terminal_value": res["pv_terminal_value"],
            "tv_share_of_ev": res["tv_share_of_ev"],
            "enterprise_value": res["enterprise_value"],
            "net_debt": res["net_debt"],
            "equity_value": res["equity_value"],
            "implied_share_price": res["implied_share_price"],
        })
    return rows


def run_sensitivity_matrix(assumptions: dict[str, Any]) -> list[dict[str, float]]:
    base_wacc = compute_wacc(assumptions)["wacc"]
    base_g = assumptions["terminal_growth_rate"]
    rows: list[dict[str, float]] = []
    for w_step in assumptions["sensitivity"]["wacc_steps"]:
        wacc = base_wacc + w_step
        for g_step in assumptions["sensitivity"]["terminal_growth_steps"]:
            g_term = base_g + g_step
            res = run_dcf(
                assumptions,
                wacc_override=wacc,
                terminal_growth_override=g_term,
            )
            rows.append({
                "wacc": round(wacc, 6),
                "terminal_growth_rate": round(g_term, 6),
                "enterprise_value": res["enterprise_value"],
                "equity_value": res["equity_value"],
                "implied_share_price": res["implied_share_price"],
            })
    return rows


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def export_all(
    base_result: dict[str, Any],
    scenarios: list[dict[str, Any]],
    sensitivity: list[dict[str, float]],
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(output_dir / "dcf_projection.csv", base_result["schedule"])
    _write_csv(output_dir / "dcf_scenarios.csv", scenarios)
    _write_csv(output_dir / "dcf_sensitivity_matrix.csv", sensitivity)
    bridge_rows = [
        {"line_item": "PV of 5Y Explicit FCFF", "value_eur_m": base_result["pv_explicit_fcff"]},
        {"line_item": "PV of Terminal Value", "value_eur_m": base_result["pv_terminal_value"]},
        {"line_item": "Enterprise Value", "value_eur_m": base_result["enterprise_value"]},
        {"line_item": "Less: Total Debt", "value_eur_m": -base_result["total_debt"]},
        {"line_item": "Plus: Cash & Equivalents", "value_eur_m": base_result["cash_and_equivalents"]},
        {"line_item": "Equity Value", "value_eur_m": base_result["equity_value"]},
        {"line_item": "Diluted Shares (M)", "value_eur_m": base_result["diluted_shares_millions"]},
        {"line_item": "Implied Share Price (EUR)", "value_eur_m": base_result["implied_share_price"]},
    ]
    _write_csv(output_dir / "dcf_equity_bridge.csv", bridge_rows)


def main() -> None:
    proj_root = (
        Path(__file__).resolve().parent.parent
        if "__file__" in globals()
        else Path("automated-dcf-valuation")
    )
    data = json.loads((proj_root / "config" / "assumptions.json").read_text(encoding="utf-8"))
    base_result = run_dcf(data)
    scenarios = run_scenarios(data)
    sensitivity = run_sensitivity_matrix(data)
    export_all(base_result, scenarios, sensitivity, proj_root / "outputs")
    print(f"WACC: {base_result['wacc']:.4%} | Terminal g: {base_result['terminal_growth_rate']:.2%}")
    print(f"Enterprise Value: EUR {base_result['enterprise_value']:.2f}M (TV = {base_result['tv_share_of_ev']:.1%} of EV)")
    print(f"Equity Value: EUR {base_result['equity_value']:.2f}M | Implied Share Price: EUR {base_result['implied_share_price']:.2f}")
    for row in scenarios:
        print(f"  {row['scenario'].upper():4s} -> EV: EUR {row['enterprise_value']:.2f}M | Equity: EUR {row['equity_value']:.2f}M | Share: EUR {row['implied_share_price']:.2f}")


if __name__ == "__main__":
    main()
