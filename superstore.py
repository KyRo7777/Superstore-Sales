"""Loading, cleaning and helper functions for the Superstore Sales project."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
CANDIDATES = [
    ROOT / "data" / "Sample_Superstore.csv",
    Path("data/Sample_Superstore.csv"),
    Path("../data/Sample_Superstore.csv"),
]
BAND_LABELS = ["0%", "1-20%", "21-40%", ">40%"]


def find_csv():
    """Return the path of Sample_Superstore.csv (repo copy, or a Kaggle input)."""
    for p in CANDIDATES:
        if p.exists():
            return p
    kaggle = Path("/kaggle/input")
    if kaggle.exists():
        hits = sorted(kaggle.rglob("*uperstore*.csv"))
        if hits:
            return hits[0]
    raise FileNotFoundError("Sample_Superstore.csv not found")


def load_raw(path=None):
    """Read the file exactly as the guide says: cp1252, postal codes as text."""
    return pd.read_csv(path or find_csv(), encoding="cp1252", dtype={"Postal Code": str})


def clean(raw):
    """Parse dates, drop constant columns, add the derived columns of the guide."""
    df = raw.copy()
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y")
    df = df.drop(columns=["Country", "Row ID"])
    df["Year"] = df["Order Date"].dt.year
    df["Month"] = df["Order Date"].dt.month
    df["Quarter"] = df["Order Date"].dt.quarter
    df["Weekday"] = df["Order Date"].dt.day_name()
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["Profit Margin"] = df["Profit"] / df["Sales"]
    df["Discount Band"] = pd.cut(
        df["Discount"], [-0.001, 0, 0.2, 0.4, 1.0], labels=BAND_LABELS
    )
    df["Is Loss"] = df["Profit"] < 0
    return df


def load():
    return clean(load_raw())


def margin(g):
    """Profit / Sales of a group of rows."""
    return g["Profit"].sum() / g["Sales"].sum()


def summary(df, by):
    """Sales, profit, margin, lines and average discount per group."""
    g = df.groupby(by, observed=True)
    out = g.agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                Lines=("Sales", "size"), AvgDiscount=("Discount", "mean"))
    out["Margin"] = out["Profit"] / out["Sales"]
    return out


def iqr_flag_share(s):
    """Share of values outside the 1.5 x IQR fences."""
    q1, q3 = s.quantile([0.25, 0.75])
    k = 1.5 * (q3 - q1)
    return float(((s < q1 - k) | (s > q3 + k)).mean())


def customer_table(df):
    """Sales and profit per customer, most profitable first."""
    t = df.groupby("Customer ID").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    return t.sort_values("Profit", ascending=False)
