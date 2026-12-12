#!/usr/bin/env python3
"""Build the introduction PDF from the same lecture and figures as the website."""

import argparse
import hashlib
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

import fitz
from bs4 import BeautifulSoup
from PIL import Image
from weasyprint import CSS, HTML


PAGE_URL = "https://exams.logoscosmos.org/subjects/liturgics/2027/practicum/lessons/01.html"
ASSETS = "assets/images/liturgics/introduction"
FIGURES = [
    ("godovoy-bogosluzhebny-krug-kinovar.svg", 1650, 1128, "205bdf02c745ffb31de0bcd68eda61641ef44eeadf1bd404a5a5964c278ca9fd"),
    ("nedelny-krug-kinovar.svg", 1350, 1170, "acd87b5878683c9b652e3d4a206aa267b1c6d0035873bfb2b5d71add530e7a4f"),
    ("sutochny-krug-kinovar.svg", 1384, 1252, "c69e5181ad5b1e4fb33a08fcd022727220cf34d57f249a64a78c329805bb4384"),
    ("soedinenie-krugov-kinovar.svg", 1600, 1300, "97b15a48c828858ad416a987956f6d9c36e03c198893419ead926fe7d25b41fe"),
    ("service-composition.png", 1419, 2048, "f60e36751fea7f29ab3a983f32ea2cd67ea7db1380896d126be702bfd1c52cc4"),
]

STYLE = """
@page {
  size: A4;
  margin: 16mm 18mm 17mm;
  @bottom-center {
    content: counter(page);
    color: #5b5148;
    font: 9pt "DejaVu Sans", sans-serif;
  }
}
* {box-sizing: border-box;}
body {font: 11pt/1.44 "DejaVu Serif", serif; color: #24221f; margin: 0;}
h1, h2, h3, h4 {line-height: 1.28; break-after: avoid; color: #762820;}
h1 {font-size: 24pt; margin: 0 0 0.6em;}
h2 {font-size: 16pt; margin: 1.2em 0 0.35em;}
h3 {font-size: 13pt; margin: 0.9em 0 0.35em;}
h4 {font-size: 11pt; margin: 0.75em 0 0.3em;}
p {margin: 0.28em 0 0.58em; widows: 3; orphans: 3;}
ul {margin: 0.2em 0 0.8em; padding-inline-start: 1.5em;}
#источники + ul {break-inside: avoid;}
a {color: #6d2119; text-decoration: underline; text-underline-offset: 0.13em;}
.intro-route {font: 9.5pt/1.5 "DejaVu Sans", sans-serif; margin: 1em 0 1.2em;}
.intro-note-links {font: 9pt/1.5 "DejaVu Sans", sans-serif; color: #5b5148;}
.intro-appendix {break-before: page;}
.intro-reference {
  color: #3b352f;
  font-size: 10pt;
  margin: 0.65em 0 1em;
  padding-inline-start: 4mm;
  border-inline-start: 1pt solid #d5c3b4;
}
.intro-reference h3 {font: 600 10pt/1.35 "DejaVu Sans", sans-serif; margin: 0 0 0.35em;}
figure {text-align: center; margin: 0.8em 0; break-inside: avoid;}
figure img {
  display: block;
  margin: 0 auto;
  max-width: 100%;
  max-height: 196mm;
  width: auto;
  height: auto;
  object-fit: contain;
}
.intro-composition img {max-height: 185mm;}
figcaption {font: 9pt/1.4 "DejaVu Sans", sans-serif; color: #5b5148; margin: 0.6em 0;}
table {border-collapse: collapse; width: 100%; font-size: 9.5pt; margin: 0.5em 0 0.9em;}
th, td {padding: 0.42em 0.55em; border-bottom: 0.6pt solid #ddd2c9; vertical-align: top; text-align: left;}
thead {background: #f0e7dc; display: table-header-group;}
tr {break-inside: avoid;}
.intro-table-example {break-inside: avoid;}
p:has(+ .intro-table-example) {break-after: avoid;}
.intro-table-example thead th:first-child {width: 34%;}
td img {width: 6mm; height: 6mm; vertical-align: middle; margin-right: 1mm;}
"""


def arrange_print_sections(soup):
    article = soup.select_one("article.liturgics-intro")
    table_figure = article.select_one('img[src$="/service-composition.png"]').find_parent("figure")
    interactive = article.select_one(".intro-composition-table")
    if interactive:
        interactive.decompose()
    scan = table_figure.find_parent("details", class_="intro-composition-source")
    if scan:
        scan.replace_with(table_figure.extract())

    table_page = soup.new_tag("section", attrs={"class": "intro-appendix intro-composition"})
    table_heading = soup.new_tag("h2", id="pdf-composition")
    table_heading.string = "Таблица «Состав службы»"
    table_page.append(table_heading)
    link_line = soup.new_tag("p", attrs={"class": "intro-note-links"})
    link = soup.new_tag("a", href="#pdf-composition")
    link.string = "Полная таблица «Состав службы»"
    link_line.append(link)
    table_figure.insert_before(link_line)
    table_page.append(table_figure.extract())
    article.append(table_page)

    references = article.find_all("details", class_="intro-reference", recursive=False)
    if not references:
        return
    appendix = soup.new_tag("section", attrs={"class": "intro-appendix"})
    heading = soup.new_tag("h2")
    heading.string = "Справочные материалы"
    appendix.append(heading)
    for index, note in enumerate(references, start=1):
        note_id = note.get("id", f"reference-{index}")
        title = note.summary.get_text()
        previous = note.find_previous_sibling()
        if previous is not None and "intro-note-links" in previous.get("class", []):
            links = previous
            links.append(" · ")
        else:
            links = soup.new_tag("p", attrs={"class": "intro-note-links"})
            links.append("Справка. ")
            note.insert_before(links)
        link = soup.new_tag("a", href=f"#{note_id}")
        link.string = title
        links.append(link)

        note["id"] = note_id
        note.summary.name = "h3"
        note.name = "aside"
        appendix.append(note.extract())
    article.append(appendix)


def build(root, output, proof):
    body = (root / "_includes/liturgics-introduction.html").read_text(encoding="utf-8")
    soup = BeautifulSoup(body, "html.parser")
    images = soup.select("figure img")
    assert len(images) == len(FIGURES)
    for image, (name, width, height, digest) in zip(images, FIGURES):
        path = root / ASSETS / name
        assert Path(image["src"]).name == name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        if path.suffix == ".svg":
            svg = ElementTree.parse(path).getroot()
            assert svg.attrib["viewBox"] == f"0 0 {width} {height}"
        else:
            with Image.open(path) as original:
                assert original.size == (width, height)
    heading = soup.new_tag("h2", id="practice")
    heading.string = "Практическая работа"
    paragraph = soup.new_tag("p")
    worksheet = soup.new_tag("a", href=urljoin(PAGE_URL, "01-practice.html"))
    worksheet.string = "Открыть рабочий лист первого занятия"
    paragraph.append(worksheet)
    sources = soup.select_one("#источники")
    source_list = sources.find_next_sibling("ul")
    sources.insert_before(heading, paragraph)
    arrange_print_sections(soup)
    reference_heading = next((h.get_text(strip=True) for h in soup.select(".intro-appendix > h2") if h.get_text(strip=True) == "Справочные материалы"), None)
    soup.article.append(sources.extract())
    soup.article.append(source_list.extract())
    for image in soup.select("img[src]"):
        path = root / urlsplit(urljoin(PAGE_URL, image["src"])).path.lstrip("/")
        image["src"] = path.resolve().as_uri()
        image.attrs.pop("loading", None)
    for link in soup.select("a[href]"):
        if not link["href"].startswith("#"):
            link["href"] = urljoin(PAGE_URL, link["href"])

    html = (
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        '<title>Введение в Литургику</title></head>'
        f'<body><main><h1>Введение в Литургику</h1>{soup}</main></body></html>'
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html).write_pdf(output, stylesheets=[CSS(string=STYLE)], pdf_tags=True)

    with fitz.open(output) as pdf:
        dimensions = []
        text = []
        vector_figures = {
            urljoin(PAGE_URL, f"/{ASSETS}/{name}"): (width, height)
            for name, width, height, _ in FIGURES if name.endswith(".svg")
        }
        printed_vectors = []
        if proof:
            proof.mkdir(parents=True, exist_ok=True)
        for index, page in enumerate(pdf, start=1):
            page_text = page.get_text()
            assert len(page_text.strip()) > 20, (index, "empty text page")
            text.append(page_text)
            for info in page.get_image_info():
                dimensions.append((info["width"], info["height"]))
                assert page.rect.contains(fitz.Rect(info["bbox"])), (index, info["bbox"])
            for link in page.get_links():
                uri = link.get("uri")
                if uri not in vector_figures or link["from"].is_empty:
                    continue
                bounds = link["from"]
                vector_width, vector_height = vector_figures[uri]
                assert page.rect.contains(bounds)
                assert abs(bounds.height / bounds.width - vector_height / vector_width) < .01
                paths = [path for path in page.get_drawings() if bounds.contains(path["rect"])]
                assert len(paths) > 100, ("The circle must be drawn as a vector figure", uri)
                printed_vectors.append(uri)
            if proof:
                page.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False).save(proof / f"page-{index:02d}.png")
        assert printed_vectors == list(vector_figures), printed_vectors
        assert dimensions == [(width, height) for name, width, height, _ in FIGURES if not name.endswith(".svg")], dimensions
        assert "Введение в Литургику" in text[0]
        if soup.select_one(".intro-reference"):
            printed = " ".join(" ".join(text).split())
            assert reference_heading and reference_heading in printed
            # The appendix must follow the lecture. Its heading is generated, not editable.
            assert printed.index(reference_heading) > len(printed) // 10
        print(
            "PDF PASS:", len(pdf), "pages; four vector diagrams and one original raster figure; no image clipping;",
            output.stat().st_size, "bytes; SHA256", hashlib.sha256(output.read_bytes()).hexdigest(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--proof", type=Path)
    args = parser.parse_args()
    build(args.root, args.output or args.root / "subjects/liturgics/2027/pdf/introduction.pdf", args.proof)
