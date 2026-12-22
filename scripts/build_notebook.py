"""Build superstore_eda.ipynb from scripts/notebook_source.py and run it.

The notebook is self-contained: its first cells write the helper modules
(superstore.py, charts.py, the two check scripts) next to it, so it also
runs on Kaggle where only the data file exists.
"""
import re
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat import v4

ROOT = Path(__file__).resolve().parents[1]
FILES = ["superstore.py", "charts.py", "scripts/guide_checks.py", "scripts/independent_check.py"]


def cells_from_percent(text):
    parts = re.split(r"^# %%(.*)$", text, flags=re.M)
    out = []
    for head, body in zip(parts[1::2], parts[2::2]):
        body = body.strip("\n")
        if "[markdown]" in head:
            md = "\n".join(re.sub(r"^# ?", "", ln) for ln in body.splitlines())
            out.append(v4.new_markdown_cell(md))
        else:
            out.append(v4.new_code_cell(body))
    return out


def build(run=True):
    nb = v4.new_notebook()
    cells = [v4.new_markdown_cell(
        "## 0. Setup\nThe next cells write the small helper modules this notebook uses "
        "(loading and cleaning, charts, and two check scripts) so the notebook is self-contained."),
        v4.new_code_cell("!mkdir -p scripts reports images")]
    for f in FILES:
        cells.append(v4.new_code_cell(f"%%writefile {f}\n" + (ROOT / f).read_text().rstrip("\n")))
    cells += cells_from_percent((ROOT / "scripts" / "notebook_source.py").read_text())
    nb.cells = cells
    nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}}
    if run:
        NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}},
                       record_timing=False).execute()
    for c in nb.cells:
        c.metadata.pop("execution", None)
    nbformat.write(nb, ROOT / "superstore_eda.ipynb")
    print("wrote superstore_eda.ipynb with", len(nb.cells), "cells")


if __name__ == "__main__":
    build(run="--no-run" not in sys.argv)
