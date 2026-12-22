"""Render page 1 of the executive summary PDF to images/13_executive_summary.png."""
from pathlib import Path

import pypdfium2 as pdfium

ROOT = Path(__file__).resolve().parents[1]
pdf = pdfium.PdfDocument(str(ROOT / "reports" / "executive_summary.pdf"))
pdf[0].render(scale=1.6).to_pil().save(ROOT / "images" / "13_executive_summary.png")
print("pages:", len(pdf))
