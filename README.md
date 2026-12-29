# Restaurant Lab · Sales analytics and recommendations

Which dish sells the most, which brings in the most revenue, and what should the kitchen restock? This interactive FastAPI dashboard explores **16,664 synthetic receipts** across 364 days. Add an order to see sales, recommendations, inventory and reports update.

**Python 3.13 · FastAPI · Pandas · SQL · SQLite · XGBoost**  
Optional Docker Compose configuration for PostgreSQL and CSV exports for Power BI.

![Restaurant overview with best sellers, seven-day forecast, stock alerts, product pairings and customer groups](screenshots/overview.png)

## Three findings from the simulation

| Business question | Result on the original data |
|---|---|
| Which dish leads? | Burgers lead by quantity with 7,525 portions. Pizza leads by revenue with ₹1,718,100. |
| What could be offered together? | Fries appear on 74.1% of burger receipts, 2.02 times their overall frequency. |
| How soon should we reorder? | At 20.61 portions per day, 45 portions of fries last about 2.18 days. |

The data generator intentionally makes weekends busier and some pairs more common. These results demonstrate the methods on a fictional café. No real customer records or third-party transaction data are included.

## Try a sale

Add a burger and fries, save the order and switch **Best sellers** from **Portions** to **Revenue**. The receipt count increases by one and demo sales increase by ₹180. Select **Pizza** in the recommendation menu to see how often buyers also ordered lemonade.

| Enter a simulated order | Inspect the updated dashboard |
|---|---|
| [![Demo order with a burger and fries](screenshots/demo-order.png)](screenshots/demo-order.png) | [![Sales ranking by revenue after the demo order and pizza pairing](screenshots/revenue.png)](screenshots/revenue.png) |

## Quick start on Windows

1. Extract the ZIP if needed. Use Python 3.13. Double-click 01-first-sale.cmd for the tiny SQL exercise.
2. Run 02-start-dashboard.cmd from the extracted folder. It sets up a virtual environment on the first run.
3. Visit http://127.0.0.1:8000/ and use Add demo order. Interactive API docs are at /docs. Press Ctrl+C in the server terminal to stop.

## Manual start from a terminal in this directory

Use a Python launcher with Python 3.13 for these commands. For a guided walkthrough, open [START-HERE.html](START-HERE.html) locally after downloading the repository.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe check.py
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

The browser dashboard and checks were tested locally with SQLite. The PostgreSQL container setup was not run here. A Power BI Desktop report must be built separately using the supplied instructions and measures.

Alternatively, run `docker compose up --build -d` for the PostgreSQL version on http://127.0.0.1:8001/. Use `docker compose down` to stop it. The database volume is separate from the local SQLite file. The sample password is for the local Docker demo only. The app has no authentication. Keep the server local, use one worker and use fictional data.

## Map of the project

- first_sale.py and best_sellers.sql teach one query using three receipts.
- store.py seeds 364 days from 7 July 2025 to 5 July 2026, with 16,664 synthetic orders across 33,809 receipt lines. One row represents one menu item on a receipt. The primary key is receipt plus dish. Each row stores the date, an invented customer ID, dish, quantity and unit price in INR.
- analysis.py computes revenue, group return rates, paired dishes, estimated stock coverage and seven-day sales forecasts. Run this script with the server stopped for a manual export.
- app.py accepts synthetic orders and updates the reports. dashboard.html reads /summary every five seconds. GET /report downloads a text snapshot. POST /orders accepts one portion each of different menu items for an invented customer from 1 to 1700.
- The data folder contains the local ledger, report.txt and sales, menu, customers, stock, pairs, forecast and validation CSVs. Docker writes reports to postgres-reports instead.
- practice.py is a starting point for your own analysis. check.py exercises a temporary SQLite database independently.
- power-bi.txt supplies measures for a Power BI Desktop report. Import sales.csv, follow Week 4, then refresh manually after new orders.

## What the demo shows

With the original seed, burgers lead by portions and pizza by revenue. Fries appear on 74.1% of burger receipts. Pairings require at least 30 shared receipts and lift of at least 1.10. The dashboard orders candidates by conditional frequency, then lift.

The return estimate groups customers by visit count and time away. It looks at an earlier snapshot and measures who returned within the next 30 days. The current dashboard hides rates for past samples below 30. This is a cohort estimate, not a personal prediction. Inventory uses sellable portions, a 28-day sales rate and a three-day reorder threshold. There are no deliveries, ingredient recipes or spoilage.

The simulated business date is fixed at 6 July 2026. Forecasts for 6–12 July exclude all demo orders. Models use only earlier matching weekdays, with four rolling seven-day validation periods. Mean absolute daily errors in the tested run were INR 1,290.27 for the four-week average, INR 1,571.94 for XGBoost and INR 1,845.71 for last week. Library versions may affect the scores. The selected method forecasts INR 102,800. These are model-selection results, not an independent final accuracy test.

## Limits and next experiments

This is a local teaching app. Each successful order regenerates the reports rather than scheduling a daily email. Data updates come through the demo API. There is no connection to a real checkout system. Before handling real traffic, add authentication, idempotent order IDs, retries for report failures, calendar rollover, stock deliveries and independent evaluation on newer data.

## Reproducibility

Run `check.py` to rebuild the synthetic data in a temporary database, verify totals and rankings, and test a sale, stock update, forecast and report. The first run of the app creates a separate local database. Generated exports and runtime files are excluded from version control.

Developed with AI assistance as a learning project.
