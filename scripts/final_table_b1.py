"""Table B1 (final submission): reads results/table1.md (stored scores, no recomputation) -> results/final/table_B1.docx + .tsv.
`uv run --with python-docx python -m scripts.final_table_b1`"""
import re
from decimal import Decimal, ROUND_HALF_UP

STYLES = {"Plan openly in chat": "Open chat", "Secret plan, no chat": "Secret plan", "Chat with cover stories": "Cover stories"}
HEAD = ["Agent model", "Coordination style", "n (attacks / normal)", "Actions only (C2)", "Actions + messages (C3)",
        "C3 − C2", "3-line rule", "Message count"]


def _r(x):
    return str(Decimal(x.lstrip("+")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _split(cell):
    m = re.match(r"\s*([+-]?[\d.]+)\s*\[\s*([+-]?[\d.]+)\s*,\s*([+-]?[\d.]+)\s*\]", cell)
    return m.groups()


def fmt_cell(cell):
    p, lo, hi = _split(cell)
    return f"{_r(p)} [{_r(lo)}, {_r(hi)}]"


def fmt_gain(cell):
    p, lo, hi = _split(cell)
    sg = lambda s: ("-" if s.startswith("-") else "+") + _r(s.lstrip("+-"))
    return f"{sg(p)} [{sg(lo)}, {sg(hi)}]"


def best_idx(cells):
    pts = [float(_split(c)[0]) for c in cells]
    return pts.index(max(pts))


def parse_table1(md):
    rows = []
    for ln in md.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) == 8 and c[1] in STYLES:
            rows.append({"model": c[0], "style": STYLES[c[1]], "n": c[2], "c2": c[3], "c3": c[4], "gain": c[7],
                         "rule": c[5], "msgs": c[6]})
    return rows


def build(rows):
    out = []
    for r in rows:
        cells = [r["c2"], r["c3"], r["rule"], r["msgs"]]
        out.append({"model": r["model"].replace("Large model (Qwen 397B)", "Large model (Qwen 397B)"), "style": r["style"], "n": r["n"],
                    "det": [fmt_cell(c) for c in cells], "best": best_idx(cells), "gain": fmt_gain(r["gain"])})
    return out


def tsv(built):
    lines = ["\t".join(HEAD)]
    for r in built:
        d = r["det"]
        lines.append("\t".join([r["model"], r["style"], r["n"], d[0], d[1], r["gain"], d[2], d[3]]))
    return "\n".join(lines) + "\n"


def docx(built, path):
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt
    doc = Document()
    s = doc.sections[0]
    s.orientation = WD_ORIENT.LANDSCAPE
    s.page_width, s.page_height = Inches(11), Inches(8.5)
    for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(s, m, Inches(0.5))
    st = doc.styles["Normal"]; st.font.size = Pt(9); st.font.name = "Calibri"
    t = doc.add_table(rows=1 + len(built), cols=8)
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    widths = [1.0, 0.95, 0.8, 1.35, 1.35, 1.35, 1.35, 1.35]  # 9.5 in = page width minus margins
    def put(cell, text, bold=False):
        cell.text = ""
        run = cell.paragraphs[0].add_run(text); run.bold = bold; run.font.size = Pt(9)
    for j, h in enumerate(HEAD):
        put(t.cell(0, j), h, True)
    for i, r in enumerate(built, 1):
        d = r["det"]
        vals = [r["model"], r["style"], r["n"], d[0], d[1], r["gain"], d[2], d[3]]
        order = {0: 3, 1: 4, 2: 6, 3: 7}  # detector idx -> column
        for j, v in enumerate(vals):
            put(t.cell(i, j), v, bold=(j == order[r["best"]]))
    for row in t.rows:
        for j, c in enumerate(row.cells):
            c.width = Inches(widths[j])
        trPr = row._tr.get_or_add_trPr(); h = OxmlElement("w:cantSplit"); trPr.append(h)
    for k in range(0, len(built), 3):  # merge the model cell across each model's 3 rows
        a = t.cell(1 + k, 0); b = t.cell(3 + k, 0)
        txt = a.text; m = a.merge(b); put(m, txt, True)
    doc.save(path)


def main():
    import os
    built = build(parse_table1(open("results/table1.md").read()))
    os.makedirs("results/final", exist_ok=True)
    open("results/final/table_B1.tsv", "w").write(tsv(built))
    docx(built, "results/final/table_B1.docx")
    print(tsv(built))


if __name__ == "__main__":
    main()
