"""Check every number that the guide (PROJECT_GUIDE.md) states against the data.

Each check compares the guide's claim with the value computed here.
MATCH  = equal within the rounding the guide uses; DIFFER = it is not.
Writes reports/guide_checks.csv and prints the counts.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import superstore as ss  # noqa: E402

raw = ss.load_raw()
df = ss.clean(raw)
rows = []


def chk(section, name, claim, actual, tol=0.0, note=""):
    """Record one check. tol is the rounding the guide used (absolute)."""
    ok = abs(float(claim) - float(actual)) <= tol
    rows.append(dict(section=section, check=name, guide=claim,
                     computed=round(float(actual), 6),
                     result="MATCH" if ok else "DIFFER", note=note))


def flag(section, name, claim_text, cond, note=""):
    """Record a yes/no claim."""
    rows.append(dict(section=section, check=name, guide=claim_text,
                     computed=bool(cond), result="MATCH" if cond else "DIFFER", note=note))


def run():
    s, p = df["Sales"], df["Profit"]
    A = "2 Dataset"
    chk(A, "rows", 9994, len(raw))
    chk(A, "columns", 21, raw.shape[1])
    chk(A, "orders", 5009, df["Order ID"].nunique())
    chk(A, "customers", 793, df["Customer ID"].nunique())
    chk(A, "cities", 531, df["City"].nunique())
    chk(A, "states", 49, df["State"].nunique())
    chk(A, "product ids", 1862, df["Product ID"].nunique())
    chk(A, "product names (section 3 says 1,848)", 1848, df["Product Name"].nunique(),
        note="DATA_PROFILE.md says 1,850; the guide text is off by 2")
    chk(A, "categories", 3, df["Category"].nunique())
    chk(A, "sub-categories", 17, df["Sub-Category"].nunique())
    chk(A, "ship modes", 4, df["Ship Mode"].nunique())
    chk(A, "missing cells", 0, int(raw.isna().sum().sum()))
    chk(A, "discount minimum", 0, df["Discount"].min())
    chk(A, "discount maximum", 0.8, df["Discount"].max())
    chk(A, "profit minimum (about -6,600)", -6600, p.min(), tol=50)
    chk(A, "profit maximum (about 8,400)", 8400, p.max(), tol=50)
    B = "3 Cleaning"
    chk(B, "first order date 2014-01-03", 0, (df["Order Date"].min() - pd.Timestamp("2014-01-03")).days)
    chk(B, "last order date 2017-12-30", 0, (df["Order Date"].max() - pd.Timestamp("2017-12-30")).days)
    chk(B, "duplicate rows", 0, int(raw.duplicated().sum()))
    chk(B, "ship date before order date", 0, int((df["Ship Days"] < 0).sum()))
    chk(B, "discount outside [0, 0.8]", 0, int(((df["Discount"] < 0) | (df["Discount"] > 0.8)).sum()))
    chk(B, "quantity not positive", 0, int((df["Quantity"] <= 0).sum()))
    chk(B, "constant column Country has 1 value", 1, raw["Country"].nunique())
    chk(B, "IQR outliers on Sales (11.7%)", 0.117, ss.iqr_flag_share(s), tol=0.0005)
    chk(B, "IQR outliers on Profit (18.8%)", 0.188, ss.iqr_flag_share(p), tol=0.0005)
    chk(B, "postal codes with a leading zero kept (4-digit text)", 1,
        int(raw["Postal Code"].str.len().eq(4).any()))
    chk(B, "UTF-8 read fails (cp1252 needed)", 1, utf8_fails())
    chk(B, "product names containing #", 1, int(df["Product Name"].str.contains("#", regex=False).any()))


def utf8_fails():
    try:
        pd.read_csv(ss.find_csv(), encoding="utf-8")
        return 0
    except UnicodeDecodeError:
        return 1


def run_tests():
    s, p = df["Sales"], df["Profit"]
    T = "5 Testing"
    chk(T, "totals: Sales 2,297,201", 2297201, s.sum(), tol=0.5)
    chk(T, "totals: Profit 286,397", 286397, p.sum(), tol=0.5)
    chk(T, "negative sales", 0, int((s < 0).sum()))
    pr = stats.pearsonr(df["Discount"], p)[0]
    sp = stats.spearmanr(df["Discount"], p)[0]
    pm = stats.pearsonr(df["Discount"], df["Profit Margin"])[0]
    chk(T, "H1 Pearson r discount-profit -0.22", -0.22, pr, tol=0.005)
    chk(T, "H1 Spearman rho discount-profit -0.54", -0.54, sp, tol=0.005)
    chk(T, "H1 Pearson r discount-margin -0.86", -0.86, pm, tol=0.005)
    d0 = p[df["Discount"] == 0]
    d1 = p[df["Discount"] > 0]
    pw = stats.ttest_ind(d1, d0, equal_var=False).pvalue
    chk(T, "H2 Welch p about 4e-55 (log10 p)", np.log10(4e-55), np.log10(pw), tol=0.5,
        note=f"p = {pw:.2e}")
    groups = [g["Profit Margin"].values for _, g in df.groupby("Region")]
    kw = stats.kruskal(*groups).pvalue
    chk(T, "H3 Kruskal-Wallis p about 4e-51 (log10 p)", np.log10(4e-51), np.log10(kw), tol=0.5,
        note=f"p = {kw:.2e}")
    worst = df.groupby("Region")["Profit Margin"].mean().idxmin()
    flag(T, "H3 Central has the lowest margin", "Central", worst == "Central")
    ct = pd.crosstab(df["Ship Mode"], df["Segment"])
    cp = stats.chi2_contingency(ct)[1]
    chk(T, "H4 chi-square p about 9e-5 (log10 p)", np.log10(9e-5), np.log10(cp), tol=0.5,
        note=f"p = {cp:.2e}")
    aov = df.groupby("Order ID")["Sales"].sum()
    m = aov.mean()
    lo, hi = stats.t.interval(0.95, len(aov) - 1, loc=m, scale=stats.sem(aov))
    chk(T, "H5 average order value 458.6", 458.6, m, tol=0.05)
    chk(T, "H5 CI lower 432", 432, lo, tol=0.5, note=f"CI {lo:.1f} to {hi:.1f}")
    chk(T, "H5 CI upper 485", 485, hi, tol=0.5)
    sh = stats.shapiro(s.sample(5000, random_state=0)).pvalue
    flag(T, "H6 Sales not normal (Shapiro p < 0.05)", "non-normal", sh < 0.05, note=f"p = {sh:.1e} (5,000-row sample)")
    flag(T, "H6 skewness of Sales is large", "right-skewed", s.skew() > 5, note=f"skew = {s.skew():.1f}")


def run_observations():
    s, p = df["Sales"], df["Profit"]
    O = "6 Observations"
    yr = ss.summary(df, "Year")
    chk(O, "1 sales 2014 $484k", 484000, yr.Sales[2014], tol=500)
    chk(O, "1 sales 2017 $733k", 733000, yr.Sales[2017], tol=500)
    chk(O, "1 profit 2014 $50k", 50000, yr.Profit[2014], tol=500)
    chk(O, "1 profit 2017 $93k", 93000, yr.Profit[2017], tol=500)
    flag(O, "1 2015 sales dipped vs 2014", "dip", yr.Sales[2015] < yr.Sales[2014])
    chk(O, "1 overall margin 12.5%", 0.125, p.sum() / s.sum(), tol=0.0005)
    cat = ss.summary(df, "Category")
    chk(O, "2 Furniture margin 2.5%", 0.025, cat.Margin["Furniture"], tol=0.0005)
    chk(O, "2 Furniture profit $18k", 18000, cat.Profit["Furniture"], tol=500)
    chk(O, "2 Furniture sales $742k", 742000, cat.Sales["Furniture"], tol=500)
    chk(O, "2 Technology margin 17.4%", 0.174, cat.Margin["Technology"], tol=0.0005)
    chk(O, "2 Office Supplies margin 17.0%", 0.170, cat.Margin["Office Supplies"], tol=0.0005)
    sub = ss.summary(df, "Sub-Category")
    chk(O, "3 Tables profit -$17.7k", -17700, sub.Profit["Tables"], tol=50)
    chk(O, "3 Tables margin -8.6%", -0.086, sub.Margin["Tables"], tol=0.0005)
    chk(O, "3 Bookcases profit -$3.5k", -3500, sub.Profit["Bookcases"], tol=50)
    chk(O, "3 Supplies profit -$1.2k", -1200, sub.Profit["Supplies"], tol=50)
    chk(O, "3 Machines margin 1.8%", 0.018, sub.Margin["Machines"], tol=0.0005)
    chk(O, "3 Copiers profit $55.6k", 55600, sub.Profit["Copiers"], tol=50)
    chk(O, "3 Copiers margin 37%", 0.37, sub.Margin["Copiers"], tol=0.005)
    chk(O, "3 Phones profit $44.5k", 44500, sub.Profit["Phones"], tol=50)
    chk(O, "3 Accessories profit $41.9k", 41900, sub.Profit["Accessories"], tol=50)
    flag(O, "3 only Tables, Bookcases, Supplies lose money", "3 losers",
         sorted(sub.index[sub.Profit < 0]) == ["Bookcases", "Supplies", "Tables"])
    hi = df[df["Discount"] >= 0.3]
    chk(O, "4 share of lines discounted >= 30% is 13.9%", 0.139, len(hi) / len(df), tol=0.0005)
    chk(O, "4 those lines lose $135k", -135000, hi["Profit"].sum(), tol=500)
    chk(O, "4 avg profit per line at 0% discount +$67", 67, p[df["Discount"] == 0].mean(), tol=0.5)
    chk(O, "4 avg profit per line at 50% discount -$311", -311, p[df["Discount"] == 0.5].mean(), tol=0.5)
    reg = ss.summary(df, "Region")
    for r, v in [("West", 0.149), ("East", 0.135), ("South", 0.119), ("Central", 0.079)]:
        chk(O, f"5 {r} margin {v:.1%}", v, reg.Margin[r], tol=0.0005)
    chk(O, "5 Central average discount 24%", 0.24, reg.AvgDiscount["Central"], tol=0.005)
    chk(O, "5 West average discount 11%", 0.11, reg.AvgDiscount["West"], tol=0.005)
    flag(O, "5 Central has the highest average discount", "Central", reg.AvgDiscount.idxmax() == "Central")
    st = ss.summary(df, "State")
    for n, v in [("Texas", -25700), ("Ohio", -17000), ("Pennsylvania", -15600),
                 ("Illinois", -12600), ("California", 76000), ("New York", 74000)]:
        chk(O, f"6 {n} profit {v:+,}", v, st.Profit[n], tol=500 if abs(v) > 50000 else 50)
    chk(O, "6 Texas average discount 37%", 0.37, st.AvgDiscount["Texas"], tol=0.005)
    ct = ss.customer_table(df)
    k = int(round(0.2 * len(ct)))
    top = ct.head(k)
    chk(O, "7 top 20% of customers: share of profit 81%", 0.81, top.Profit.sum() / p.sum(), tol=0.005)
    chk(O, "7 top 20% of customers: share of sales 48%", 0.48, top.Sales.sum() / s.sum(), tol=0.005)
    chk(O, "7 net loss-making customers 155", 155, int((ct.Profit < 0).sum()))
    mon = df.groupby("Month")["Sales"].sum() / s.sum()
    chk(O, "8 November share of sales 15.3%", 0.153, mon[11], tol=0.0005)
    chk(O, "8 December share 14.2%", 0.142, mon[12], tol=0.0005)
    chk(O, "8 September share 13.4%", 0.134, mon[9], tol=0.0005)
    chk(O, "8 Sep+Nov+Dec about 43%", 0.43, mon[[9, 11, 12]].sum(), tol=0.005)
    chk(O, "8 February share 2.6%", 0.026, mon[2], tol=0.0005)
    flag(O, "8 February is the weakest month", "Feb", mon.idxmin() == 2)
    seg = ss.summary(df, "Segment").Margin
    mode = ss.summary(df, "Ship Mode").Margin
    both = pd.concat([seg, mode])
    chk(O, "9 lowest segment/ship-mode margin 11.5%", 0.115, both.min(), tol=0.0005)
    chk(O, "9 highest segment/ship-mode margin 14%", 0.14, both.max(), tol=0.005)
    R = "7 Recommendations"
    lv = p.groupby(df["Discount"]).mean()
    flag(R, "1 average profit is negative at every discount level above 20%", "negative",
         bool((lv[lv.index > 0.2] < 0).all()))
    flag(R, "1 average profit is positive at every level up to 20%", "positive",
         bool((lv[lv.index <= 0.2] > 0).all()))
    pap = sub.Margin["Paper"]
    flag(R, "4 Paper is a high-margin sub-category (above 40%)", "high", pap > 0.4, note=f"{pap:.1%}")
    top_sub = sub.Margin.sort_values(ascending=False).head(5).index.tolist()
    flag(R, "4 Copiers, Phones, Accessories, Paper among the top margin or profit sub-categories",
         "winners", {"Copiers", "Paper"} <= set(top_sub) and
         {"Phones", "Accessories"} <= set(sub.Profit.sort_values(ascending=False).head(4).index))


def main():
    run()
    run_tests()
    run_observations()
    out = pd.DataFrame(rows)
    Path(__file__).resolve().parents[1].joinpath("reports").mkdir(exist_ok=True)
    out.to_csv(Path(__file__).resolve().parents[1] / "reports" / "guide_checks.csv", index=False)
    pd.set_option("display.width", 200, "display.max_colwidth", 70, "display.max_rows", 500)
    print(out[out.result == "DIFFER"][["section", "check", "guide", "computed", "note"]].to_string(index=False))
    n = out.result.value_counts()
    print(f"\nGUIDE CHECKS: {len(out)} total, {n.get('MATCH', 0)} match, {n.get('DIFFER', 0)} differ")
    return out


if __name__ == "__main__":
    main()
