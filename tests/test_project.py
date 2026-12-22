"""Tests for the Superstore Sales project. Run with: python -m pytest -q"""
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import superstore as ss  # noqa: E402

DATA_SHA = "58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def df():
    return ss.load()


# ---- data and guide copies ----
def test_data_file_is_the_guide_file():
    assert sha(ROOT / "data" / "Sample_Superstore.csv") == DATA_SHA


def test_guide_copies_unchanged():
    assert sha(ROOT / "PROJECT_GUIDE.md").startswith("02bf15bda6f4607d")
    assert sha(ROOT / "DATA_PROFILE.md").startswith("fc7071638be721c4")


def test_cp1252_needed():
    with pytest.raises(UnicodeDecodeError):
        (ROOT / "data" / "Sample_Superstore.csv").read_bytes().decode("utf-8")


# ---- validation tests from the guide (section 5A) ----
def test_counts(df):
    assert len(df) == 9994
    assert df["Order ID"].nunique() == 5009
    assert df["Customer ID"].nunique() == 793


def test_totals_reconcile(df):
    assert round(df.Sales.sum()) == 2297201
    assert round(df.Profit.sum()) == 286397


def test_no_bad_values(df):
    assert (df.Sales >= 0).all() and (df.Quantity > 0).all()
    assert df.Discount.between(0, 0.8).all()
    assert (df["Ship Days"] >= 0).all()


def test_no_missing_or_duplicates():
    raw = ss.load_raw()
    assert raw.isna().sum().sum() == 0
    assert raw.duplicated().sum() == 0


def test_postal_codes_keep_leading_zero():
    raw = ss.load_raw()
    assert (raw["Postal Code"].str.len() == 4).any()


def test_derived_columns(df):
    assert list(df["Discount Band"].cat.categories) == ss.BAND_LABELS
    assert df["Discount Band"].isna().sum() == 0
    assert "Country" not in df and "Row ID" not in df
    assert (df["Is Loss"] == (df.Profit < 0)).all()


# ---- findings ----
def test_findings(df):
    sub = ss.summary(df, "Sub-Category")
    assert sorted(sub.index[sub.Profit < 0]) == ["Bookcases", "Supplies", "Tables"]
    reg = ss.summary(df, "Region")
    assert reg.Margin.idxmin() == "Central" and reg.AvgDiscount.idxmax() == "Central"
    hi = df[df.Discount >= 0.3]
    assert round(len(hi) / len(df), 3) == 0.139 and hi.Profit.sum() < -134000
    lv = df.groupby("Discount").Profit.mean()
    assert (lv[lv.index <= 0.2] > 0).all() and (lv[lv.index > 0.2] < 0).all()


def test_seasonality(df):
    m = df.groupby("Month").Sales.sum()
    assert m.idxmax() == 11 and m.idxmin() == 2


# ---- the two check scripts ----
def test_guide_checks_counts():
    import guide_checks
    out = guide_checks.main()
    n = out.result.value_counts()
    assert len(out) >= 90
    assert n.get("DIFFER", 0) == 3
    assert set(out[out.result == "DIFFER"].check) == {
        "product names (section 3 says 1,848)",
        "7 top 20% of customers: share of profit 81%",
        "7 top 20% of customers: share of sales 48%",
    }


def test_independent_check_all_equal():
    import independent_check
    ok, total = independent_check.main()
    assert ok == total and total > 150


# ---- deliverables ----
def test_notebook_executed_without_errors():
    nb = json.loads((ROOT / "superstore_eda.ipynb").read_text())
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code) >= 20
    assert all(c.get("execution_count") for c in code)
    assert not any(o.get("output_type") == "error" for c in code for o in c.get("outputs", []))
    assert sum(1 for c in code for o in c.get("outputs", []) if "image/png" in o.get("data", {})) >= 11


def test_summary_pdf():
    import pypdfium2 as pdfium
    path = ROOT / "reports" / "executive_summary.pdf"
    pdf = pdfium.PdfDocument(str(path))
    assert len(pdf) == 1
    text = pdf[0].get_textpage().get_text_range()
    assert "Cap discounts at 20%" in text and "executive summary" in text
    assert b"reportlab" not in path.read_bytes().lower()


def test_images_exist():
    names = sorted(p.name for p in (ROOT / "images").glob("*.png"))
    assert len(names) >= 13 and "01_dashboard.png" in names
    assert all((ROOT / "images" / n).stat().st_size > 5000 for n in names)


def test_readme_links_and_images_resolve():
    text = (ROOT / "README.md").read_text()
    targets = re.findall(r"\]\(([^)#\s]+)", text) + re.findall(r'src="([^"]+)"', text)
    local = [t for t in targets if not t.startswith(("http", "mailto"))]
    assert len(local) >= 15
    missing = [t for t in local if not (ROOT / t).exists()]
    assert not missing, missing


def test_every_image_is_in_the_readme():
    text = (ROOT / "README.md").read_text()
    for p in (ROOT / "images").glob("*.png"):
        assert f"images/{p.name}" in text, p.name


def test_no_tool_names_or_personal_data_in_text_files():
    banned = ["clau" + "de", "copi" + "lot", "anthro" + "pic", "gma" + "il", "co-authored", "generated with",
              "edusat" + "yaki", "copied from"]
    checked = 0
    for p in ROOT.rglob("*"):
        if p.is_dir() or ".git" in p.parts or p.suffix in {".png", ".pdf", ".csv"} or "__pycache__" in p.parts:
            continue
        if p.name in ("PROJECT_GUIDE.md", "test_project.py") or ".pytest_cache" in p.parts:
            continue
        low = p.read_text(errors="ignore").lower()
        for b in banned:
            assert b not in low, (p.name, b)
        checked += 1
    assert checked > 10
    for p in (ROOT / "images").glob("*.png"):
        assert b"Software" not in p.read_bytes()[:2000], p.name
