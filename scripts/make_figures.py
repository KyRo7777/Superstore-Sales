"""Draw every chart of the project into images/ (PNG)."""
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import matplotlib.pyplot as plt  # noqa: E402

import charts  # noqa: E402
import superstore as ss  # noqa: E402

FIGS = {
    "01_dashboard": charts.fig_dashboard,
    "02_subcategory_profit": charts.fig_subcategory,
    "03_discount_vs_profit": charts.fig_discount_scatter,
    "04_region_category_heatmap": charts.fig_region_category,
    "05_subcategory_discount_heatmap": charts.fig_subcat_band,
    "06_state_profit": charts.fig_states,
    "07_seasonality": charts.fig_seasonality,
    "08_customer_pareto": charts.fig_pareto,
    "09_distributions": charts.fig_distributions,
    "10_monthly_trend": charts.fig_rolling,
    "11_region_discount": charts.fig_region,
    "12_ship_mode_segment": charts.fig_shipmode,
}


def main():
    charts.style()
    df = ss.load()
    out = ROOT / "images"
    out.mkdir(exist_ok=True)
    for name, fn in FIGS.items():
        fig = fn(df)
        fig.savefig(out / f"{name}.png", dpi=110, metadata={"Software": None})
        plt.close(fig)
        print("saved", name)


if __name__ == "__main__":
    main()
