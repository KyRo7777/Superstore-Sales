"""Second, independent calculation: csv module and plain Python only.

Recomputes the main numbers without pandas or scipy, then compares each one
with the pandas/scipy result used everywhere else in the project.
"""
import csv
import math
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import superstore as ss  # noqa: E402

pairs = []


def cmp(name, plain, lib, tol=1e-6):
    pairs.append((name, plain, float(lib), abs(plain - float(lib)) <= tol * max(1.0, abs(plain))))


def read():
    with open(ss.find_csv(), encoding="cp1252", newline="") as f:
        out = list(csv.DictReader(f))
    for r in out:
        for k in ("Sales", "Discount", "Profit"):
            r[k] = float(r[k])
        r["Quantity"] = int(r["Quantity"])
        d = datetime.strptime(r["Order Date"], "%m/%d/%Y")
        r["Year"], r["Month"] = d.year, d.month
        r["Margin"] = r["Profit"] / r["Sales"]
    return out


def group(rows, key, val):
    g = defaultdict(float)
    for r in rows:
        g[r[key]] += r[val]
    return g


def ranks(x):
    order = sorted(range(len(x)), key=lambda i: x[i])
    rk, i = [0.0] * len(x), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and x[order[j + 1]] == x[order[i]]:
            j += 1
        for t in range(i, j + 1):
            rk[order[t]] = (i + j) / 2 + 1
        i = j + 1
    return rk


def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy)


def mean_var(x):
    m = sum(x) / len(x)
    return m, sum((a - m) ** 2 for a in x) / (len(x) - 1)


def band(d):
    return "0%" if d == 0 else "1-20%" if d <= 0.2 else "21-40%" if d <= 0.4 else ">40%"


def main():
    from scipy import stats
    rows = read()
    df = ss.load()
    n = len(rows)
    cmp("rows", n, len(df))
    cmp("total sales", sum(r["Sales"] for r in rows), df.Sales.sum())
    cmp("total profit", sum(r["Profit"] for r in rows), df.Profit.sum())
    cmp("orders", len({r["Order ID"] for r in rows}), df["Order ID"].nunique())
    cmp("customers", len({r["Customer ID"] for r in rows}), df["Customer ID"].nunique())
    cmp("lines with a loss", sum(r["Profit"] < 0 for r in rows), df["Is Loss"].sum())
    for key in ("Year", "Category", "Sub-Category", "Region", "State", "Segment", "Ship Mode"):
        sales, profit = group(rows, key, "Sales"), group(rows, key, "Profit")
        t = ss.summary(df, key)
        for k in sales:
            cmp(f"{key} {k} sales", sales[k], t.Sales[type(t.index[0])(k) if key == "Year" else k])
            cmp(f"{key} {k} profit", profit[k], t.Profit[type(t.index[0])(k) if key == "Year" else k])
    disc = defaultdict(list)
    for r in rows:
        disc[r["Region"]].append(r["Discount"])
    t = ss.summary(df, "Region")
    for k, v in disc.items():
        cmp(f"Region {k} average discount", sum(v) / len(v), t.AvgDiscount[k])
    cnt, prof = defaultdict(int), defaultdict(float)
    for r in rows:
        cnt[band(r["Discount"])] += 1
        prof[band(r["Discount"])] += r["Profit"]
    t = ss.summary(df, "Discount Band")
    for k in cnt:
        cmp(f"band {k} lines", cnt[k], t.Lines[k])
        cmp(f"band {k} profit", prof[k], t.Profit[k])
    tot = sum(r["Sales"] for r in rows)
    mon = group(rows, "Month", "Sales")
    m2 = df.groupby("Month")["Sales"].sum()
    for k in mon:
        cmp(f"month {k} share of sales", mon[k] / tot, m2[int(k)] / df.Sales.sum())
    cust = group(rows, "Customer ID", "Profit")
    cs = group(rows, "Customer ID", "Sales")
    order = sorted(cust, key=cust.get, reverse=True)
    k = int(round(0.2 * len(order)))
    cmp("loss-making customers", sum(v < 0 for v in cust.values()), (ss.customer_table(df).Profit < 0).sum())
    cmp("top-20% customers share of profit", sum(cust[c] for c in order[:k]) / sum(cust.values()),
        ss.customer_table(df).head(k).Profit.sum() / df.Profit.sum())
    cmp("top-20% customers share of sales", sum(cs[c] for c in order[:k]) / tot,
        ss.customer_table(df).head(k).Sales.sum() / df.Sales.sum())
    ordsales = group(rows, "Order ID", "Sales")
    cmp("average order value", sum(ordsales.values()) / len(ordsales), df.groupby("Order ID").Sales.sum().mean())
    d = [r["Discount"] for r in rows]
    p = [r["Profit"] for r in rows]
    cmp("Pearson discount-profit", pearson(d, p), stats.pearsonr(df.Discount, df.Profit)[0])
    cmp("Pearson discount-margin", pearson(d, [r["Margin"] for r in rows]),
        stats.pearsonr(df.Discount, df["Profit Margin"])[0])
    cmp("Spearman discount-profit", pearson(ranks(d), ranks(p)), stats.spearmanr(df.Discount, df.Profit)[0])
    a = [r["Profit"] for r in rows if r["Discount"] > 0]
    b = [r["Profit"] for r in rows if r["Discount"] == 0]
    (ma, va), (mb, vb) = mean_var(a), mean_var(b)
    cmp("Welch t statistic", (ma - mb) / math.sqrt(va / len(a) + vb / len(b)),
        stats.ttest_ind(df.Profit[df.Discount > 0], df.Profit[df.Discount == 0], equal_var=False).statistic)
    tab = defaultdict(int)
    for r in rows:
        tab[(r["Ship Mode"], r["Segment"])] += 1
    sm = {k[0] for k in tab}
    sg = {k[1] for k in tab}
    rs = {x: sum(tab[(x, y)] for y in sg) for x in sm}
    cs2 = {y: sum(tab[(x, y)] for x in sm) for y in sg}
    chi = sum((tab[(x, y)] - rs[x] * cs2[y] / n) ** 2 / (rs[x] * cs2[y] / n) for x in sm for y in sg)
    cmp("chi-square ship mode x segment", chi,
        stats.chi2_contingency(__import__("pandas").crosstab(df["Ship Mode"], df["Segment"]))[0])
    ok = sum(x[3] for x in pairs)
    for x in pairs:
        if not x[3]:
            print("DIFFERENT:", x)
    print(f"INDEPENDENT CHECK: {ok} of {len(pairs)} equal")
    return ok, len(pairs)


if __name__ == "__main__":
    main()
