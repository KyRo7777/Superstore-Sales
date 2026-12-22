"""All charts of the project as functions: each takes the cleaned frame, returns a figure."""
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd

import superstore as ss

POS, NEG, GREY, ACC, INK = "#2f6fa3", "#c8553d", "#9aa5b1", "#e0a030", "#1f2933"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def style():
    plt.rcParams.update({
        "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#c5ccd3", "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK, "ytick.color": INK, "axes.grid": True, "grid.color": "#e8ecef",
        "grid.linewidth": 0.8, "axes.axisbelow": True, "figure.dpi": 110,
        "savefig.facecolor": "white", "figure.facecolor": "white",
    })


def money(x, _=None):
    a = abs(x)
    s = f"${a / 1e6:.1f}M" if a >= 1e6 else f"${a / 1e3:.0f}k" if a >= 1e3 else f"${a:.0f}"
    return "-" + s if x < 0 else s


def pct(x, _=None):
    return f"{x:.0%}"


def signed_colors(v):
    return [POS if x >= 0 else NEG for x in v]


def _barh(ax, s, fmt, title):
    s = s.sort_values()
    ax.barh(s.index.astype(str), s.values, color=signed_colors(s.values))
    ax.xaxis.set_major_formatter(mt.FuncFormatter(fmt))
    ax.axvline(0, color=INK, lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.set_title(title)


def fig_yearly(df, ax=None):
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    y = ss.summary(df, "Year")
    x = np.arange(len(y))
    ax.bar(x - 0.2, y.Sales, 0.4, color=POS, label="Sales")
    ax.bar(x + 0.2, y.Profit, 0.4, color=ACC, label="Profit")
    for i, (a, b) in enumerate(zip(y.Sales, y.Profit)):
        ax.text(i - 0.2, a, money(a), ha="center", va="bottom", fontsize=8)
        ax.text(i + 0.2, b, money(b), ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x, y.index)
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("Sales and profit by year")
    return ax.figure


def fig_subcategory(df, ax=None):
    ax = ax or plt.subplots(figsize=(7, 5.5))[1]
    _barh(ax, ss.summary(df, "Sub-Category").Profit, money, "Profit by sub-category")
    return ax.figure


def fig_region(df, ax=None):
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    r = ss.summary(df, "Region").sort_values("Margin", ascending=False)
    ax.bar(r.index, r.Margin, color=[NEG if m < 0.1 else POS for m in r.Margin])
    for i, m in enumerate(r.Margin):
        ax.text(i, m + 0.004, f"{m:.1%}", ha="center", fontsize=9)
    ax.yaxis.set_major_formatter(mt.FuncFormatter(pct))
    ax.set_ylim(0, r.Margin.max() * 1.25)
    ax.set_ylabel("Profit margin")
    ax2 = ax.twinx()
    ax2.plot(r.index, r.AvgDiscount, "o-", color=ACC, lw=2, label="Average discount")
    ax2.set_ylim(0, 0.4)
    ax2.yaxis.set_major_formatter(mt.FuncFormatter(pct))
    ax2.set_ylabel("Average discount")
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    ax2.legend(frameon=False, loc="upper right")
    ax.set_title("Margin and average discount by region")
    return ax.figure


def fig_discount_band(df, ax=None):
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    g = df.groupby("Discount Band", observed=True)["Profit"].mean()
    ax.bar(g.index.astype(str), g.values, color=signed_colors(g.values))
    for i, v in enumerate(g.values):
        ax.text(i, v + (4 if v >= 0 else -4), money(v), ha="center",
                va="bottom" if v >= 0 else "top", fontsize=9)
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_xlabel("Discount band")
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.set_title("Average profit per order line by discount band")
    return ax.figure


def fig_seasonality(df, ax=None):
    ax = ax or plt.subplots(figsize=(7, 4))[1]
    m = df.groupby("Month")["Sales"].sum()
    m = m / m.sum()
    ax.bar(MONTHS, m.values, color=[ACC if v > 0.12 else POS for v in m.values])
    for i, v in enumerate(m.values):
        ax.text(i, v + 0.002, f"{v:.1%}", ha="center", fontsize=8)
    ax.yaxis.set_major_formatter(mt.FuncFormatter(pct))
    ax.set_title("Share of total sales by month (2014-2017)")
    return ax.figure


def fig_discount_scatter(df):
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.5), gridspec_kw={"width_ratios": [1.5, 1]})
    s = df.sample(4000, random_state=1)
    a.scatter(s["Discount"], s["Profit"], s=7, alpha=0.35, color=POS, linewidths=0)
    k = np.polyfit(df["Discount"], df["Profit"], 1)
    xs = np.array([0, 0.8])
    a.plot(xs, np.polyval(k, xs), color=NEG, lw=2, label="Linear fit")
    a.set_ylim(-1500, 1500)
    a.set_xlabel("Discount")
    a.set_ylabel("Profit per line (clipped at +-$1,500)")
    a.xaxis.set_major_formatter(mt.FuncFormatter(pct))
    a.legend(frameon=False)
    a.set_title("Discount vs profit (4,000-line sample)")
    lv = df.groupby("Discount")["Profit"].mean()
    b.bar([f"{x:.0%}" for x in lv.index], lv.values, color=signed_colors(lv.values))
    b.tick_params(axis="x", rotation=60)
    b.axhline(0, color=INK, lw=0.8)
    b.set_title("Average profit per line, by discount")
    fig.tight_layout()
    return fig


def _heat(ax, t, title, fmt="{:,.0f}"):
    v = np.nanmax(np.abs(t.values))
    im = ax.imshow(t.values, cmap="RdBu", vmin=-v, vmax=v, aspect="auto")
    ax.set_xticks(range(t.shape[1]), [str(c) for c in t.columns], rotation=0)
    ax.set_yticks(range(t.shape[0]), [str(i) for i in t.index])
    for i in range(t.shape[0]):
        for j in range(t.shape[1]):
            x = t.values[i, j]
            if not np.isnan(x):
                ax.text(j, i, fmt.format(x), ha="center", va="center", fontsize=8,
                        color="white" if abs(x) > 0.6 * v else INK)
    ax.grid(False)
    ax.set_title(title)
    return im


def fig_region_category(df):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    t = df.pivot_table(index="Region", columns="Category", values="Profit", aggfunc="sum")
    _heat(ax, t, "Profit by region and category ($)")
    fig.tight_layout()
    return fig


def fig_subcat_band(df):
    fig, ax = plt.subplots(figsize=(8, 6.5))
    t = df.pivot_table(index="Sub-Category", columns="Discount Band", values="Profit",
                       aggfunc="mean", observed=True)
    _heat(ax, t, "Average profit per line: sub-category by discount band ($)")
    fig.tight_layout()
    return fig


def fig_states(df):
    fig, ax = plt.subplots(figsize=(8, 6.5))
    s = ss.summary(df, "State").Profit.sort_values()
    s = pd.concat([s.head(10), s.tail(10)])
    _barh(ax, s, money, "Ten worst and ten best states by profit")
    fig.tight_layout()
    return fig


def fig_pareto(df):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ct = ss.customer_table(df)
    cum = ct.Profit.cumsum() / ct.Profit.sum()
    x = np.arange(1, len(ct) + 1) / len(ct)
    ax.plot(x, cum.values, color=POS, lw=2.5)
    ax.fill_between(x, cum.values, color=POS, alpha=0.12)
    k = int(round(0.2 * len(ct)))
    ax.scatter([0.2], [cum.iloc[k - 1]], color=NEG, zorder=3)
    ax.annotate(f"Top 20% of customers\n= {cum.iloc[k - 1]:.0%} of profit", (0.2, cum.iloc[k - 1]),
                (0.33, cum.iloc[k - 1] - 0.18), arrowprops=dict(arrowstyle="-", color=GREY))
    ax.axhline(1, color=GREY, lw=0.8, ls="--")
    ax.set_xlabel("Share of customers (most profitable first)")
    ax.set_ylabel("Cumulative share of profit")
    ax.xaxis.set_major_formatter(mt.FuncFormatter(pct))
    ax.yaxis.set_major_formatter(mt.FuncFormatter(pct))
    ax.set_title(f"Pareto curve of profit by customer ({int((ct.Profit < 0).sum())} lose money)")
    fig.tight_layout()
    return fig


def fig_distributions(df):
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4))
    a.hist(np.log10(df.Sales), bins=50, color=POS)
    a.set_xlabel("Sales per line (log scale)")
    a.set_xticks([0, 1, 2, 3, 4], ["$1", "$10", "$100", "$1k", "$10k"])
    a.set_title("Sales: right-skewed")
    b.hist(df.Profit.clip(-500, 500), bins=60, color=ACC)
    b.axvline(0, color=INK, lw=0.8)
    b.set_xlabel("Profit per line (clipped at +-$500)")
    b.set_title("Profit: fat tails on both sides")
    fig.tight_layout()
    return fig


def fig_rolling(df):
    fig, ax = plt.subplots(figsize=(9, 4))
    m = df.set_index("Order Date")[["Sales", "Profit"]].resample("MS").sum()
    ax.plot(m.index, m.Sales, color=GREY, lw=1, label="Sales (monthly)")
    ax.plot(m.index, m.Sales.rolling(3).mean(), color=POS, lw=2.5, label="Sales, 3-month average")
    ax.plot(m.index, m.Profit.rolling(3).mean(), color=ACC, lw=2.5, label="Profit, 3-month average")
    ax.yaxis.set_major_formatter(mt.FuncFormatter(money))
    ax.legend(frameon=False, ncol=3, loc="upper left")
    ax.set_title("Monthly trend with rolling 3-month average")
    fig.tight_layout()
    return fig


def fig_shipmode(df):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 3.8))
    d = df.groupby("Ship Mode")["Ship Days"].mean().sort_values()
    a.barh(d.index, d.values, color=POS)
    a.set_xlabel("Average days from order to ship")
    a.grid(axis="y", visible=False)
    a.set_title("Ship mode vs ship days")
    t = pd.concat([ss.summary(df, "Segment").Margin, ss.summary(df, "Ship Mode").Margin]).sort_values()
    b.barh(t.index, t.values, color=POS)
    b.xaxis.set_major_formatter(mt.FuncFormatter(pct))
    b.grid(axis="y", visible=False)
    b.set_title("Margin: segments and ship modes are alike")
    fig.tight_layout()
    return fig


def kpis(df):
    sales, profit = df.Sales.sum(), df.Profit.sum()
    orders = df["Order ID"].nunique()
    return [("Sales", money(sales)), ("Profit", money(profit)), ("Profit margin", f"{profit / sales:.1%}"),
            ("Orders", f"{orders:,}"), ("Avg order value", f"${sales / orders:,.0f}"),
            ("Loss-making lines", f"{df['Is Loss'].mean():.1%}")]


def fig_dashboard(df):
    fig = plt.figure(figsize=(17, 10.5))
    gs = fig.add_gridspec(3, 3, height_ratios=[0.32, 1, 1], hspace=0.42, wspace=0.42,
                          left=0.045, right=0.985, top=0.9, bottom=0.06)
    fig.text(0.045, 0.955, "Superstore Sales: profit dashboard, 2014-2017", fontsize=21,
             fontweight="bold", ha="left")
    fig.text(0.045, 0.925, "9,994 order lines, US. Discounting above 20% is where profit disappears.",
             fontsize=11.5, color="#52606d")
    ax = fig.add_subplot(gs[0, :])
    ax.axis("off")
    k = kpis(df)
    for i, (name, val) in enumerate(k):
        x = i / len(k)
        ax.add_patch(plt.Rectangle((x + 0.004, 0.05), 1 / len(k) - 0.012, 0.9, transform=ax.transAxes,
                                   color="#f0f4f8", ec="none"))
        ax.text(x + 0.015, 0.62, val, transform=ax.transAxes, fontsize=21, fontweight="bold",
                color=NEG if name == "Loss-making lines" else POS)
        ax.text(x + 0.015, 0.22, name, transform=ax.transAxes, fontsize=10.5, color="#52606d")
    fig_yearly(df, fig.add_subplot(gs[1, 0]))
    fig_subcategory(df, fig.add_subplot(gs[1:, 1]))
    fig_discount_band(df, fig.add_subplot(gs[1, 2]))
    fig_region(df, fig.add_subplot(gs[2, 0]))
    fig_seasonality(df, fig.add_subplot(gs[2, 2]))
    return fig
