# Superstore Sales: where the profit goes

Statistical EDA of 9,994 US order lines (2014-2017): clean, explore, test hypotheses, recommend. The question: **which products, regions and customers make money, and is discounting destroying profit?** It is.

<p align="center"><img src="images/01_dashboard.png" alt="Superstore Sales profit dashboard" width="100%"></p>

| Sales | Profit | Margin | Orders | Loss-making lines |
|---|---|---|---|---|
| $2.30M | $286k | 12.5% | 5,009 | 18.7% |

## Key findings

- **Discounting is the leak.** Lines discounted 30% or more are 13.9% of all lines and lose $135k. Average profit per line is +$67 at no discount and -$311 at 50%. It is positive up to 20% and negative at every level above.
- **Furniture barely earns** (2.5% margin vs 17.4% Technology). Tables lose $17.7k, Bookcases $3.5k, Supplies $1.2k; Copiers, Phones and Accessories carry the profit.
- **Central is the weak region:** 7.9% margin and the highest average discount (24%); West earns 14.9% at 11%.
- **Texas loses $25.7k** at a 37% average discount; California (+$76k) and New York (+$74k) carry the profit.
- **Profit is concentrated:** the top 20% of customers earn 82% of profit; 155 customers lose money.
- **Autumn peak:** September, November and December are 43% of annual sales; February is the weakest month (2.6%).
- Segments and ship modes have similar margins (11.5% to 14%): not the main lever.

All six hypothesis tests of the guide reproduce (discount vs profit, discounted vs full price, regions, ship mode vs segment, order value, normality). Recommendations: cap discounts at 20%, fix or drop Tables and Bookcases, review Central pricing, grow Copiers/Phones/Accessories/Paper, protect the top customers, plan for September to December.

## Gallery

| | |
|---|---|
| <img src="images/02_subcategory_profit.png" width="100%"><br>Profit by sub-category | <img src="images/03_discount_vs_profit.png" width="100%"><br>Discount vs profit |
| <img src="images/04_region_category_heatmap.png" width="100%"><br>Region x category profit | <img src="images/05_subcategory_discount_heatmap.png" width="100%"><br>Sub-category x discount band |
| <img src="images/06_state_profit.png" width="100%"><br>Best and worst states | <img src="images/07_seasonality.png" width="100%"><br>Seasonality |
| <img src="images/08_customer_pareto.png" width="100%"><br>Customer Pareto curve | <img src="images/09_distributions.png" width="100%"><br>Sales and profit distributions |
| <img src="images/10_monthly_trend.png" width="100%"><br>Monthly trend, rolling 3 months | <img src="images/11_region_discount.png" width="100%"><br>Region margin and discount |
| <img src="images/12_ship_mode_segment.png" width="100%"><br>Ship mode and segment | <img src="images/13_executive_summary.png" width="100%"><br>One-page executive summary |

## Deliverables

| Deliverable | What it is |
|---|---|
| [Kaggle notebook](https://www.kaggle.com/code/kyro77/superstore-sales-analysis) | The same notebook, run on Kaggle (public) |
| [superstore_eda.ipynb](superstore_eda.ipynb) | Executed notebook: cleaning, EDA, tests, findings, recommendations, checks |
| [reports/executive_summary.pdf](reports/executive_summary.pdf) | One-page executive summary with the recommendations |
| [images/01_dashboard.png](images/01_dashboard.png) | The dashboard above (matplotlib) and 12 more charts in [images/](images) |
| [reports/guide_checks.csv](reports/guide_checks.csv) | All 97 guide checks with the guide's value, the computed value and the verdict |
| [scripts/guide_checks.py](scripts/guide_checks.py) | Re-computes every number the guide states |
| [scripts/independent_check.py](scripts/independent_check.py) | Second calculation with the csv module and plain Python only |
| [tests/test_project.py](tests/test_project.py) | 19 pytest tests |
| [PROJECT_GUIDE.md](PROJECT_GUIDE.md), [DATA_PROFILE.md](DATA_PROFILE.md) | The project brief and the column profile, unchanged |
| [data/Sample_Superstore.csv](data/Sample_Superstore.csv) | The data, SHA-256 in [data/SHA256SUMS](data/SHA256SUMS) |

## Pipeline

```mermaid
flowchart LR
    A["data/Sample_Superstore.csv<br/>same file as the guide, SHA-256 checked"] --> B["superstore.py<br/>load, clean, derived columns"]
    B --> C["guide_checks.py<br/>97 checks"]
    B --> D["independent_check.py<br/>207 recalculations"]
    B --> E["charts.py + make_figures.py<br/>13 PNG images"]
    B --> F["build_notebook.py<br/>superstore_eda.ipynb"]
    B --> G["make_summary_pdf.py<br/>executive_summary.pdf"]
    C --> H["pytest<br/>19 tests"]
    D --> H
    E --> H
    F --> H
    G --> H
```

## Checks

| Check | Result |
|---|---|
| Data file vs the guide's file (SHA-256) | identical |
| Guide checks: every number the guide states, recomputed | **97 checks: 94 match, 3 differ** |
| Independent recalculation (csv + plain Python, no pandas) | **207 of 207 equal** |
| Guide's validation tests (rows, orders, customers, totals, negatives, dates) | all pass |
| pytest | **19 passed** |

The 3 differences, all in the guide's text, not in the data:

1. **Product names:** 1,850 distinct names, the guide says 1,848 (its own DATA_PROFILE.md says 1,850).
2. **Top 20% of customers, share of profit:** 81.7%, which rounds to 82% (the guide says 81%).
3. **Top 20% of customers, share of sales:** 41.2% (the guide says 48%).

Other details: the profit "stars" and losers, regional margins, state profits, monthly shares and all six hypothesis-test results match the guide. The Dunn post-hoc is replaced by Tukey HSD (Central differs from East, South and West; East and South do not differ). Effect sizes: Cramer's V for ship mode x segment is 0.037, so that association is real but tiny.

## How to open it

- **Read it:** open [superstore_eda.ipynb](superstore_eda.ipynb) on GitHub (all charts and outputs are saved in it) or the [PDF summary](reports/executive_summary.pdf).
- **Run it:**

```bash
pip install -r requirements.txt
bash run_all.sh          # checks, figures, notebook, PDF, tests (about 1 minute)
python -m pytest -q      # tests only
```

- The notebook is self-contained (it writes its helper modules itself), so it also runs on Kaggle with only the CSV as input.

## Run on Kaggle

The same notebook runs on Kaggle with the public Superstore dataset as its only input: [Superstore Sales Analysis on Kaggle](https://www.kaggle.com/code/kyro77/superstore-sales-analysis) (public). Saved run: 42 seconds, no errors; **97 guide checks: 94 match, 3 differ; independent check 207 of 207 equal**, the same numbers as here.

## Repository layout

```
superstore.py        load + clean + helpers          charts.py          all charts as functions
data/                CSV + SHA256SUMS                images/            13 PNG charts
scripts/             checks, figures, notebook, PDF  reports/           PDF summary, guide_checks.csv
tests/               pytest                          run_all.sh         one command for everything
```

## Data

Tableau "Sample - Superstore" (US orders 2014-2017, 9,994 lines, 21 columns), published by Tableau as sample data. The file is Windows-1252 text, so it is read with `encoding="cp1252"`. No missing values, no duplicates.
