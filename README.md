# Automated DCF Valuation Model

Projects 5-year revenue, operating costs, and Free Cash Flow to the Firm (FCFF), computes WACC (CAPM + after-tax cost of debt), and discounts cash flows plus Terminal Value to estimate Enterprise Value.

## Baseline Results (EUR millions, simulated inputs)
- **Cost of Equity:** 9.325%
- **After-tax Cost of Debt:** 3.750%
- **WACC:** 7.6525%
- **PV of 5-year FCFF:** EUR 77.33M
- **PV of Terminal Value:** EUR 277.68M
- **Implied Enterprise Value:** EUR 355.02M

## Run Locally
```bash
pip install -r requirements.txt
pytest -v
python -m src.dcf_model
```
