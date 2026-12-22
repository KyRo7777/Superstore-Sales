"""One-page executive summary (reports/executive_summary.pdf), numbers computed from the data."""
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import superstore as ss  # noqa: E402

INK, BLUE, RED = colors.HexColor("#1f2933"), colors.HexColor("#2f6fa3"), colors.HexColor("#c8553d")


def facts():
    df = ss.load()
    sub, reg, st = ss.summary(df, "Sub-Category"), ss.summary(df, "Region"), ss.summary(df, "State")
    ct = ss.customer_table(df)
    k = int(round(0.2 * len(ct)))
    hi = df[df.Discount >= 0.3]
    mon = df.groupby("Month").Sales.sum() / df.Sales.sum()
    lv = df.groupby("Discount").Profit.mean()
    return dict(df=df, sub=sub, reg=reg, st=st, top=ct.head(k).Profit.sum() / df.Profit.sum(),
                loss_c=int((ct.Profit < 0).sum()), hi_share=len(hi) / len(df), hi_loss=-hi.Profit.sum(),
                peak=mon[[9, 11, 12]].sum(), lv=lv, fur=ss.summary(df, "Category").Margin["Furniture"])


def build(path):
    f = facts()
    df, sub, reg, st = f["df"], f["sub"], f["reg"], f["st"]
    h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=20, textColor=INK, spaceAfter=2)
    sm = ParagraphStyle("sm", fontName="Helvetica", fontSize=9.5, textColor=colors.HexColor("#52606d"))
    h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12, textColor=BLUE, spaceBefore=8, spaceAfter=3)
    body = ParagraphStyle("b", fontName="Helvetica", fontSize=9.6, leading=12.6, textColor=INK, leftIndent=10,
                          bulletIndent=0, spaceAfter=2)
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=13 * mm,
                            bottomMargin=11 * mm, title="Superstore Sales: executive summary",
                            author="KyRo7777", creator="KyRo7777", subject="Executive summary")
    kp = [("Sales", f"${df.Sales.sum() / 1e6:.2f}M"), ("Profit", f"${df.Profit.sum() / 1e3:.0f}k"),
          ("Margin", f"{df.Profit.sum() / df.Sales.sum():.1%}"), ("Orders", f"{df['Order ID'].nunique():,}")]
    tbl = Table([[v for _, v in kp], [n for n, _ in kp]], colWidths=[44 * mm] * 4)
    tbl.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, 0), 19),
                             ("TEXTCOLOR", (0, 0), (-1, 0), BLUE), ("FONTSIZE", (0, 1), (-1, 1), 9),
                             ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#52606d")),
                             ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0f4f8")),
                             ("BOX", (0, 0), (-1, -1), 0, colors.white), ("INNERGRID", (0, 0), (-1, -1), 3, colors.white),
                             ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, 0), 7)]))
    found = [
        f"<b>Discounting is the profit leak.</b> Lines discounted 30% or more are {f['hi_share']:.1%} of lines and lose "
        f"${f['hi_loss'] / 1e3:.0f}k. Average profit per line is +${f['lv'][0]:.0f} at no discount and ${f['lv'][0.5]:.0f} at 50%.",
        f"<b>Furniture barely earns</b> ({f['fur']:.1%} margin). Tables lose ${-sub.Profit['Tables'] / 1e3:.1f}k, Bookcases "
        f"${-sub.Profit['Bookcases'] / 1e3:.1f}k, Supplies ${-sub.Profit['Supplies'] / 1e3:.1f}k.",
        f"<b>Central is the weak region:</b> {reg.Margin['Central']:.1%} margin and the highest average discount "
        f"({reg.AvgDiscount['Central']:.0%}); West makes {reg.Margin['West']:.1%} at {reg.AvgDiscount['West']:.0%}.",
        f"<b>Texas loses ${-st.Profit['Texas'] / 1e3:.1f}k</b> (average discount {st.AvgDiscount['Texas']:.0%}); California "
        f"and New York earn ${st.Profit['California'] / 1e3:.0f}k and ${st.Profit['New York'] / 1e3:.0f}k.",
        f"<b>Profit is concentrated:</b> the top 20% of customers earn {f['top']:.0%} of profit; {f['loss_c']} customers lose money.",
        f"<b>Sales peak in autumn:</b> September, November and December are {f['peak']:.0%} of annual sales.",
    ]
    recs = [
        "<b>Cap discounts at 20%.</b> Average profit turns negative above it; require manager approval for more, "
        "first in Texas, Ohio, Pennsylvania and Illinois.",
        "<b>Fix or drop Tables and Bookcases:</b> renegotiate supplier cost, raise prices, or bundle with profitable items.",
        f"<b>Review Central pricing:</b> bring its {reg.AvgDiscount['Central']:.0%} average discount towards the West's "
        f"{reg.AvgDiscount['West']:.0%}.",
        "<b>Grow the winners:</b> Copiers, Phones, Accessories and Paper in campaigns and cross-sells.",
        f"<b>Protect the top customers</b> with account management; review pricing for the {f['loss_c']} that lose money.",
        "<b>Plan stock and staff for September to December.</b>",
    ]
    story = [Paragraph("Superstore Sales: executive summary", h1),
             Paragraph("US orders 2014-2017, 9,994 order lines. Findings from the full analysis in superstore_eda.ipynb.", sm),
             Spacer(1, 6), tbl, Paragraph("What we found", h2)]
    story += [Paragraph(t, body, bulletText="\u2022") for t in found]
    story += [Paragraph("What to do", h2)]
    story += [Paragraph(t, body, bulletText=f"{i}.") for i, t in enumerate(recs, 1)]
    story += [Spacer(1, 6), Image(str(ROOT / "images" / "03_discount_vs_profit.png"), width=178 * mm, height=178 * mm * 4.5 / 12)]
    doc.build(story)
    scrub(Path(path))


def scrub(path):
    """Replace library names in the PDF header and info with equal-length neutral text."""
    b = path.read_bytes()
    b = re.sub(rb"[^\n()/<>\r]*[Rr]eport[Ll]ab[^\n()/<>\r]*", lambda m: b"KyRo7777".ljust(len(m.group())), b)
    path.write_bytes(b)


if __name__ == "__main__":
    out = ROOT / "reports" / "executive_summary.pdf"
    out.parent.mkdir(exist_ok=True)
    build(out)
    print("wrote", out)
