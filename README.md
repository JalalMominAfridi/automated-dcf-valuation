# Automated DCF Valuation Pipeline

End-to-end discounted cash flow (DCF) valuation pipeline in Python projecting 5-year revenue, operating costs, and Free Cash Flow to the Firm (FCFF), computing WACC via CAPM and after-tax cost of debt, bridging Enterprise Value to Equity Value and implied share price, and exporting Power BI-ready CSVs validated automatically with Pytest and GitHub Actions.

## Baseline Valuation Summary (EUR millions, simulated inputs)

| Metric | Value | Notes |
| --- | --- | --- |
| Cost of Equity (`Ke`) | `9.325%` | `3.0%` risk-free + `1.15` beta x `5.5%` ERP (`70%` weight) |
| After-tax Cost of Debt (`Kd`) | `3.750%` | `5.0%` pre-tax x `(1 - 25%)` tax rate (`30%` weight) |
| WACC | `7.6525%` | Weighted average discount rate |
| PV of 5Y Explicit FCFF | `EUR 77.33M` | Discounted Years 1-5 FCFF |
| PV of Terminal Value | `EUR 277.68M` | Gordon Growth at `2.0%` perpetual `g` (`78.2%` of EV) |
| Enterprise Value (EV) | `EUR 355.02M` | PV of explicit FCFF + PV of Terminal Value |
| Less: Net Debt | `EUR 60.00M` | `EUR 85.00M` total debt - `EUR 25.00M` cash |
| Equity Value | `EUR 295.02M` | EV - Net Debt |
| Implied Share Price | `EUR 14.75` | Equity Value / `20.0M` diluted shares |

## Key Features

- **Scenario modeling (`bear`, `base`, `bull`):** Adjusts revenue growth, operating cost ratio, WACC, and terminal growth rate together from `config/assumptions.json`.
- **5x5 sensitivity matrix:** Evaluates `25` WACC x terminal growth combinations (`+/-1.0%` in `0.5%` steps around the base case) to measure valuation sensitivity.
- **Automated validation (`tests/test_dcf_model.py`):** Four Pytest checks verify WACC and EV-to-Equity reconciliation, strict `bear < base < bull` ordering, sensitivity grid size and monotonicity, and guardrails for invalid inputs (`WACC <= g` and weights not summing to `1.0`).
- **Scheduled CI & artifact exports (`.github/workflows/ci.yml`):** Runs on every `push`, `pull_request`, manual `workflow_dispatch`, and weekly Monday `06:00 UTC` schedule, uploading generated CSVs as the `dcf-powerbi-outputs` artifact.

## Repository Structure

```text
automated-dcf-valuation/
├── .github/workflows/ci.yml
├── config/assumptions.json
├── outputs/
│   ├── dcf_projection.csv
│   ├── dcf_equity_bridge.csv
│   ├── dcf_scenarios.csv
│   └── dcf_sensitivity_matrix.csv
├── src/dcf_model.py
├── tests/test_dcf_model.py
├── requirements.txt
└── README.md
```

## Run Locally

```bash
pip install -r requirements.txt
pytest -v
python -m src.dcf_model
```
