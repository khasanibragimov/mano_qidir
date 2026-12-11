"""Namuna PDF'larni lex.uz dagi ochiq qonun matnlaridan tayyorlaydi (natija: samples/*.pdf).

python scripts/make_samples.py
"""

import html
import re
from pathlib import Path

import pymupdf
import requests

OUT = Path(__file__).resolve().parent.parent / "samples"
# Manfiy raqam lotin, musbat raqam kirill yozuvidagi matn
SOURCES = {
    "Mehnat_kodeksi.pdf": "-6257288",
    "Konstitutsiya.pdf": "-6445145",
    "Talim_togrisida_qonun.pdf": "-5013007",
    "Oila_kodeksi_kirill.pdf": "104720",
}
ELEMENT = re.compile(
    r'<div class="(ACT_FORM|ACT_TITLE|TEXT_HEADER_DEFAULT|CLAUSE_DEFAULT|ACT_TEXT) lx_elem"'
    r'(?:(?!lx_elem").)*?<div name="-?\d+" id="-?\d+">(.*?)</div>',
    re.S,
)
CSS = """
body { font-family: sans-serif; font-size: 11px; line-height: 1.35; }
h1 { font-size: 20px; text-align: center; } h2 { font-size: 14px; text-align: center; } h3 { font-size: 12px; }
"""
TAGS = {"ACT_FORM": "h2", "ACT_TITLE": "h1", "TEXT_HEADER_DEFAULT": "h2", "CLAUSE_DEFAULT": "h3", "ACT_TEXT": "p"}


def build(name: str, act_id: str) -> None:
    response = requests.get(f"https://lex.uz/uz/docs/{act_id}", headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
    response.raise_for_status()
    page = response.text
    body = []
    for kind, raw in ELEMENT.findall(page):
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            body.append(f"<{TAGS[kind]}>{html.escape(text)}</{TAGS[kind]}>")

    story = pymupdf.Story(html=f"<body>{''.join(body)}</body>", user_css=CSS)
    path = OUT / name
    writer = pymupdf.DocumentWriter(str(path))
    more = True
    while more:
        device = writer.begin_page(pymupdf.paper_rect("a4"))
        more, _ = story.place(pymupdf.Rect(50, 45, 545, 800))
        story.draw(device)
        writer.end_page()
    writer.close()

    with pymupdf.open(path) as document:
        document.subset_fonts()
        data, pages = document.tobytes(garbage=4, deflate=True), document.page_count
    path.write_bytes(data)
    print(f"{name}: {len(body)} band, {pages} sahifa, {len(data) // 1024} KB")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for file_name, source_id in SOURCES.items():
        build(file_name, source_id)
