# %% [markdown]
# # Superstore Sales: statistical EDA
#
# **Question.** A US office-supplies retailer grows sales but keeps only a thin margin. Where is profit made, where is it lost, and is discounting the cause?
#
# **Data.** Tableau "Sample - Superstore": 9,994 order lines, 2014-2017 (21 columns). **Flow.** clean, explore, test, conclude. Every number below is computed in this notebook.

# %%
import warnings
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import display
from scipy import stats

import charts
import superstore as ss

warnings.filterwarnings("ignore")
charts.style()
pd.set_option("display.float_format", "{:,.2f}".format, "display.width", 140)

# %% [markdown]
# ## 1. Load and clean
#
# The file is Windows-1252 text (UTF-8 fails), so it is read with `encoding="cp1252"`, postal codes are kept as text, dates are parsed, and the constant columns `Country` and `Row ID` are dropped.

# %%
raw = ss.load_raw()
df = ss.clean(raw)
print("rows x columns, raw :", raw.shape)
print("rows x columns, clean:", df.shape)
print("missing cells:", int(raw.isna().sum().sum()), "| duplicate rows:", int(raw.duplicated().sum()))
print("order dates:", df["Order Date"].min().date(), "to", df["Order Date"].max().date())
df.head(3)

# %% [markdown]
# ### Validation tests (all must hold)

# %%
checks = {
    "rows = 9,994": len(df) == 9994,
    "orders = 5,009": df["Order ID"].nunique() == 5009,
    "customers = 793": df["Customer ID"].nunique() == 793,
    "sales total = 2,297,201": round(df.Sales.sum()) == 2297201,
    "profit total = 286,397": round(df.Profit.sum()) == 286397,
    "no negative sales or quantity": bool((df.Sales >= 0).all() and (df.Quantity > 0).all()),
    "discount within [0, 0.8]": bool(df.Discount.between(0, 0.8).all()),
    "ship date on or after order date": bool((df["Ship Days"] >= 0).all()),
}
for name, ok in checks.items():
    print("PASS" if ok else "FAIL", name)
assert all(checks.values())

# %% [markdown]
# ### Two things the guide gets slightly wrong, found while cleaning
# * `Product ID` has 1,862 values but there are **1,850** distinct product names (the guide says 1,848). Group by ID, not by name.
# * Outliers: the 1.5 x IQR rule flags 11.7% of lines on Sales and 18.8% on Profit. They are kept: large orders and large losses are real events.

# %%
print("distinct product ids:", df["Product ID"].nunique(), "| distinct names:", df["Product Name"].nunique())
print(f"IQR outliers: Sales {ss.iqr_flag_share(df.Sales):.1%}, Profit {ss.iqr_flag_share(df.Profit):.1%}")

# %% [markdown]
# ## 2. Exploratory analysis
# ### 2.1 Headline numbers and distributions

# %%
for name, val in charts.kpis(df):
    print(f"{name:<20}{val}")
charts.fig_distributions(df)
plt.show()

# %% [markdown]
# Sales and profit are heavily right-skewed with fat tails on both sides, so means are pulled by a few big lines. This is why the tests in section 3 use rank-based methods next to the t-test.

# %% [markdown]
# ### 2.2 Time: yearly trend, rolling average, seasonality

# %%
yr = ss.summary(df, "Year")[["Sales", "Profit", "Margin"]]
display(yr)
charts.fig_rolling(df)
plt.show()
charts.fig_seasonality(df)
plt.show()

# %% [markdown]
# ### 2.3 Products: category and sub-category

# %%
display(ss.summary(df, "Category")[["Sales", "Profit", "Margin"]])
sub = ss.summary(df, "Sub-Category").sort_values("Profit")
display(sub[["Sales", "Profit", "Margin", "AvgDiscount"]])
charts.fig_subcategory(df)
plt.show()

# %% [markdown]
# ### 2.4 Geography: region and state

# %%
display(ss.summary(df, "Region")[["Sales", "Profit", "Margin", "AvgDiscount"]])
charts.fig_region(df)
plt.show()
charts.fig_region_category(df)
plt.show()
charts.fig_states(df)
plt.show()

# %% [markdown]
# ### 2.5 Discount: the central question

# %%
display(df.groupby("Discount Band", observed=True).agg(
    lines=("Profit", "size"), avg_profit=("Profit", "mean"), total_profit=("Profit", "sum"),
    loss_share=("Is Loss", "mean")))
charts.fig_discount_scatter(df)
plt.show()
charts.fig_subcat_band(df)
plt.show()

# %% [markdown]
# ### 2.6 Segment and ship mode

# %%
display(ss.summary(df, "Segment")[["Sales", "Profit", "Margin"]])
display(ss.summary(df, "Ship Mode")[["Sales", "Profit", "Margin"]])
charts.fig_shipmode(df)
plt.show()

# %% [markdown]
# ### 2.7 Customers: Pareto curve and RFM segments
# RFM: recency (days since the last order), frequency (orders) and monetary value (sales), each scored 1-4 by quartile; the total (3-12) gives the segment.

# %%
charts.fig_pareto(df)
plt.show()
snap = df["Order Date"].max() + pd.Timedelta(days=1)
rfm = df.groupby("Customer ID").agg(recency=("Order Date", lambda s: (snap - s.max()).days),
                                    frequency=("Order ID", "nunique"), monetary=("Sales", "sum"),
                                    profit=("Profit", "sum"))
rfm["R"] = pd.qcut(rfm.recency, 4, labels=[4, 3, 2, 1]).astype(int)
rfm["F"] = pd.qcut(rfm.frequency.rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
rfm["M"] = pd.qcut(rfm.monetary, 4, labels=[1, 2, 3, 4]).astype(int)
rfm["score"] = rfm.R + rfm.F + rfm.M
rfm["segment"] = pd.cut(rfm.score, [2, 4, 6, 9, 12], labels=["Lost", "At risk", "Loyal", "Champions"])
display(rfm.groupby("segment", observed=True).agg(customers=("score", "size"), sales=("monetary", "sum"),
                                                   profit=("profit", "sum")))

# %% [markdown]
# ## 3. Hypothesis tests
# Significance level 5%. Because sales and profit are far from normal (test 6), each parametric test is paired with a rank-based one.

# %%
from statsmodels.stats.multicomp import pairwise_tukeyhsd

p, d = df.Profit, df.Discount
res = []
res.append(("1 Discount vs profit: Pearson r", stats.pearsonr(d, p)[0], stats.pearsonr(d, p)[1]))
res.append(("1 Discount vs profit: Spearman rho", stats.spearmanr(d, p)[0], stats.spearmanr(d, p)[1]))
res.append(("1 Discount vs margin: Pearson r", stats.pearsonr(d, df["Profit Margin"])[0],
            stats.pearsonr(d, df["Profit Margin"])[1]))
w = stats.ttest_ind(p[d > 0], p[d == 0], equal_var=False)
res.append(("2 Welch t: discounted vs full-price profit", w.statistic, w.pvalue))
mw = stats.mannwhitneyu(p[d > 0], p[d == 0])
res.append(("2 Mann-Whitney U (rank-based twin)", mw.statistic, mw.pvalue))
kw = stats.kruskal(*[g["Profit Margin"].values for _, g in df.groupby("Region")])
res.append(("3 Kruskal-Wallis: margin across regions", kw.statistic, kw.pvalue))
chi = stats.chi2_contingency(pd.crosstab(df["Ship Mode"], df["Segment"]))
res.append(("4 Chi-square: ship mode x segment", chi[0], chi[1]))
sh = stats.shapiro(df.Sales.sample(5000, random_state=0))
res.append(("6 Shapiro-Wilk on Sales (5,000-line sample)", sh.statistic, sh.pvalue))
table = pd.DataFrame(res, columns=["test", "statistic", "p-value"])
table["decision at 5%"] = np.where(table["p-value"] < 0.05, "reject H0", "keep H0")
pd.set_option("display.float_format", lambda v: f"{v:.4g}")
display(table)

# %%
aov = df.groupby("Order ID")["Sales"].sum()
lo, hi = stats.t.interval(0.95, len(aov) - 1, loc=aov.mean(), scale=stats.sem(aov))
print(f"5 Average order value: ${aov.mean():.1f}, 95% CI ${lo:.0f} to ${hi:.0f}")
print("\nTukey HSD on profit margin by region (post-hoc for test 3):")
print(pairwise_tukeyhsd(df["Profit Margin"], df["Region"]).summary())

# %% [markdown]
# **Reading the tests.**
# 1. Discount and profit are clearly related: the rank correlation (-0.54) is far stronger than the linear one (-0.22) because the damage is concentrated above 20% discount; against margin the linear link is -0.86.
# 2. Discounted lines earn far less than full-price lines (both tests reject H0).
# 3. Margins differ by region; Central is the worst. Post-hoc: Central differs from the other regions.
# 4. Ship mode and segment are associated, but the effect is weak (see Cramer's V below).
# 5. The average order is about $459; the interval is wide because order values are skewed.
# 6. Sales are strongly non-normal, which is why rank-based tests are used alongside.

# %%
n = pd.crosstab(df["Ship Mode"], df["Segment"]).values
v = np.sqrt(stats.chi2_contingency(n)[0] / (n.sum() * (min(n.shape) - 1)))
print(f"Cramer's V (ship mode x segment) = {v:.3f}  (0.1 = small, 0.3 = medium)")

# %% [markdown]
# ## 4. Findings

# %%
sub = ss.summary(df, "Sub-Category")
reg = ss.summary(df, "Region")
st = ss.summary(df, "State")
ct = ss.customer_table(df)
k = int(round(0.2 * len(ct)))
hi30 = df[df.Discount >= 0.3]
mon = df.groupby("Month")["Sales"].sum() / df.Sales.sum()
facts = [
    f"Sales ${df.Sales.sum()/1e6:.2f}M, profit ${df.Profit.sum()/1e3:.0f}k, margin {df.Profit.sum()/df.Sales.sum():.1%}.",
    f"Sales grew from ${yr.Sales[2014]/1e3:.0f}k (2014) to ${yr.Sales[2017]/1e3:.0f}k (2017); profit from ${yr.Profit[2014]/1e3:.0f}k to ${yr.Profit[2017]/1e3:.0f}k.",
    f"Furniture margin is {ss.summary(df, 'Category').Margin['Furniture']:.1%}, against {ss.summary(df, 'Category').Margin['Technology']:.1%} for Technology.",
    f"Loss-making sub-categories: {', '.join(sub.index[sub.Profit < 0])}. Tables lose ${-sub.Profit['Tables']/1e3:.1f}k.",
    f"Lines discounted 30% or more are {len(hi30)/len(df):.1%} of lines and lose ${-hi30.Profit.sum()/1e3:.0f}k.",
    f"Central margin {reg.Margin['Central']:.1%} with the highest average discount ({reg.AvgDiscount['Central']:.0%}); West {reg.Margin['West']:.1%} at {reg.AvgDiscount['West']:.0%}.",
    f"Texas loses ${-st.Profit['Texas']/1e3:.1f}k at an average discount of {st.AvgDiscount['Texas']:.0%}; California earns ${st.Profit['California']/1e3:.0f}k.",
    f"The top 20% of customers earn {ct.head(k).Profit.sum()/df.Profit.sum():.0%} of profit and bring {ct.head(k).Sales.sum()/df.Sales.sum():.0%} of sales; {int((ct.Profit < 0).sum())} customers lose money.",
    f"September, November and December are {mon[[9, 11, 12]].sum():.0%} of sales; February is the weakest month ({mon[2]:.1%}).",
]
for f in facts:
    print("-", f)

# %% [markdown]
# ## 5. Recommendations
# 1. **Cap discounts at 20%.** Average profit per line is positive up to 20% and negative at every level above it. Require manager approval above 20%, first in Texas, Ohio, Pennsylvania and Illinois.
# 2. **Fix or drop Tables and Bookcases:** renegotiate supplier cost, raise prices or bundle with profitable chairs and furnishings.
# 3. **Review Central-region pricing:** bring its average discount (24%) towards the West's (11%).
# 4. **Grow the winners:** Copiers, Phones, Accessories and Paper in campaigns and cross-sells.
# 5. **Customer strategy:** protect the top 20% of customers with account management; review pricing for the customers that lose money.
# 6. **Plan stock and staff for September to December**, about 43% of annual sales.

# %% [markdown]
# ## 6. Checks against the guide and an independent recalculation
# The two scripts below are written next to this notebook. The first compares every number the guide states with the data; the second recomputes the main figures with plain Python only.

# %%
import subprocess, sys
for cmd in (["scripts/guide_checks.py"], ["scripts/independent_check.py"]):
    out = subprocess.run([sys.executable] + cmd, capture_output=True, text=True).stdout.strip().splitlines()
    print("\n".join(out[-6:]))
    print()
