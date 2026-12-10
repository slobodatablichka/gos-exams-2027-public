#!/usr/bin/env python3
"""Browser acceptance: original table and four digital views, including multiselect and persistence."""
import functools
import http.server
import json
import pathlib
import re
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "assets/liturgics/vespers-matins-data.json").read_text(encoding="utf-8"))
SOURCE = (ROOT / "_includes/liturgics-composition-table.html").read_text(encoding="utf-8")
fragment = re.sub(r"\{\{ '([^']+)' \| relative_url \}\}", r"\1", SOURCE)
page_html = ('<!doctype html><html lang="ru"><head><meta charset="UTF-8">'
             '<meta name="viewport" content="width=device-width, initial-scale=1">'
             '</head><body>' + fragment + '</body></html>')

EXPAND_GRID = r"""table => {
    const grid = [];
    for (const [row, line] of Array.from(table.tBodies[0].rows).entries()) {
        grid[row] ||= [];
        let column = 0;
        for (const cell of line.cells) {
            while (grid[row][column] !== undefined) column++;
            const value = cell.textContent.replace(/\s+/g, " ").trim();
            for (let r = row; r < row + cell.rowSpan; r++) {
                grid[r] ||= [];
                for (let c = column; c < column + cell.colSpan; c++) grid[r][c] = value;
            }
            column += cell.colSpan;
        }
    }
    return grid;
}"""


def verify_layout(page, width):
    root = page.locator("#vm-digital")
    page.wait_for_function(
        "width => document.querySelector('#vm-digital').dataset.fullDisplay === (width < 580 ? 'series' : 'fit')",
        arg=width,
    )
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
    if width >= 580:
        assert page.locator("#vm-table").is_visible()
        assert page.locator("#vm-series").is_hidden()
        font = page.locator("#vm-table").evaluate("t => parseFloat(getComputedStyle(t).fontSize)")
        if width == 600:
            assert 7 <= font < 8, font
        if width == 720:
            assert 8 <= font < 9, font
    else:
        assert page.locator("#vm-table").is_hidden()
        full = page.locator("#vm-table").evaluate(EXPAND_GRID)
        position = 1
        for table in page.locator(".vm-series-table").all():
            columns = int(table.get_attribute("data-service-count"))
            assert columns <= (1 if width == 320 else 2)
            assert table.evaluate(EXPAND_GRID) == [[row[0], *row[position:position + columns]] for row in full]
            assert table.locator("thead th[data-column]").count() == columns
            position += columns
        assert position == 18
        arrows = page.locator("#vm-series a.vm-arrow")
        assert arrows.count() == 5
        for link in arrows.all():
            target = page.locator(link.get_attribute("href"))
            assert target.count() == 1
        cross = page.locator('#vm-series [data-source-cell="c09"] a.vm-arrow')
        assert cross.count() == 1
        assert page.locator(cross.get_attribute("href")).get_attribute("data-source-cell") == "c08"

    page.locator("#vm-zoom").click()
    assert root.get_attribute("data-full-display") == "zoom"
    assert page.locator("#vm-table").is_visible()
    scroll = page.locator("#vm-full-scroller").evaluate("""async s => {
        s.scrollTo(225, 180);
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        const bounds = s.getBoundingClientRect();
        return {
            x: s.scrollLeft,
            y: s.scrollTop,
            head: s.querySelector("thead").getBoundingClientRect().top - bounds.top - s.clientTop,
            left: s.querySelector("tbody th").getBoundingClientRect().left - bounds.left - s.clientLeft
        };
    }""")
    assert scroll["x"] > 0 and scroll["y"] > 0, scroll
    assert abs(scroll["head"]) < 2 and abs(scroll["left"]) < 2, scroll
    page.locator("#vm-scale").select_option("20")
    assert page.locator("#vm-table").evaluate("t => getComputedStyle(t).fontSize") == "20px"
    page.locator("#vm-fit").click()
    assert root.get_attribute("data-full-display") == ("fit" if width >= 580 else "series")

with tempfile.TemporaryDirectory() as directory:
    tmp = pathlib.Path(directory)
    (tmp / "index.html").write_text(page_html, encoding="utf-8")
    (tmp / "assets").symlink_to(ROOT / "assets", target_is_directory=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=directory)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as playwright:
            chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
            launch_args = {"headless": True, "args": ["--no-sandbox"]}
            if chrome:
                launch_args["executable_path"] = chrome
            browser = playwright.chromium.launch(**launch_args)
            try:
                for width,height in [(1440,900),(720,900),(600,900),(390,844),(320,700)]:
                    pg = browser.new_page(viewport={"width":width,"height":height}, device_scale_factor=1)
                    errors = []
                    pg.on("pageerror", lambda e: errors.append(str(e)))
                    pg.goto(url, wait_until="networkidle")
                    pg.wait_for_function("document.querySelectorAll('#vm-service option').length === 17", timeout=15000)
                    assert not errors, errors
                    assert pg.locator("#vm-status").inner_text().strip() == ""
                    assert pg.locator("#vm-table thead tr").count() == 2
                    assert pg.locator("#vm-table tbody tr").count() == 29, "All 29 original physical bands must be visible"
                    assert pg.locator("#vm-table thead .vm-group").count() == 9
                    assert pg.locator("#vm-row option").count() == 23
                    merged = pg.locator("#vm-table tbody td[colspan], #vm-table tbody td[rowspan], #vm-table tbody th[colspan], #vm-table tbody th[rowspan]").count()
                    assert merged == len(DATA["source_layout"]["merged_regions"]), (width, merged, len(DATA["source_layout"]["merged_regions"]))
                    assert pg.locator("#vm-table tbody tr").first.inner_text().find("Господи") >= 0
                    imgs = pg.locator("#vm-table thead .vm-icon")
                    assert imgs.count() >= 7
                    assert all(imgs.nth(i).evaluate("(img) => img.complete && img.naturalWidth > 0") for i in range(imgs.count()))
                    verify_layout(pg, width)
                    if width in (720,600):
                        print(f"PASS: compact fit and anchored zoom at {width}px", flush=True)
                        pg.close()
                        continue
                    pg.locator('[data-vm-view="service"]').click()
                    pg.locator("#vm-service").select_option("c17")
                    assert pg.locator("#vm-one").is_visible()
                    assert pg.locator("#vm-one .vm-card").count() == 24
                    assert "воскр. и праздн." in pg.locator("#vm-one").inner_text()
                    pg.locator('[data-vm-view="compare"]').click()
                    pg.locator("#vm-row").select_option("r23")
                    assert pg.locator("#vm-compare .vm-card").count() == 17
                    assert "← →" in pg.locator("#vm-compare").inner_text()
                    # New selective comparison: any service subset, order, arrows and local persistence.
                    pg.locator('[data-vm-view="selected"]').click()
                    assert pg.locator("#vm-selected").is_visible()
                    assert pg.locator("#vm-selected-count").inner_text() == "3"
                    assert pg.locator("#vm-selected-table thead th").count() == 4
                    assert pg.locator("#vm-selected-table tbody tr").count() == 26
                    pg.locator('#vm-selected-options input[value="c17"]').check()
                    assert pg.locator("#vm-selected-count").inner_text() == "4"
                    assert pg.locator("#vm-selected-table thead th").count() == 5
                    assert "В седмичный день" in pg.locator('#vm-selected-options input[value="c16"]').locator("..").inner_text()
                    assert "В неделю" in pg.locator('#vm-selected-options input[value="c17"]').locator("..").inner_text()
                    pg.get_by_role("button", name="Переместить влево: Богородичный двунадесятый праздник — В неделю", exact=True).click()
                    assert "Богородичный" in pg.locator("#vm-selected-table thead th").nth(3).inner_text()
                    pg.locator("#vm-selected-part").select_option("Часы")
                    assert pg.locator("#vm-selected-table tbody tr").count() == 3
                    assert "воскр. и праздн." in pg.locator("#vm-selected-table tbody").inner_text()
                    pg.reload(wait_until="networkidle")
                    pg.wait_for_function("document.querySelectorAll('#vm-service option').length === 17")
                    pg.locator('[data-vm-view="selected"]').click()
                    assert pg.locator("#vm-selected-count").inner_text() == "4"
                    assert pg.locator("#vm-selected-part").input_value() == "Часы"
                    assert "Богородичный" in pg.locator("#vm-selected-table thead th").nth(3).inner_text()
                    pg.locator("#vm-selected-table").get_by_role(
                        "button", name="Убрать службу: Богородичный двунадесятый праздник — В неделю", exact=True
                    ).click()
                    assert pg.locator("#vm-selected-count").inner_text() == "3"
                    pg.locator("#vm-select-none").click()
                    assert pg.locator("#vm-selected-empty").is_visible()
                    pg.locator("#vm-select-all").click()
                    assert pg.locator("#vm-selected-count").inner_text() == "17"
                    assert pg.locator("#vm-selected-table thead th").count() == 18
                    # Original four views and exact data remain unchanged after selecting and clearing.
                    pg.locator('[data-vm-view="full"]').click()
                    assert pg.locator("#vm-full").is_visible()
                    assert pg.locator("#vm-table tbody tr").count() == 29
                    print(f"PASS: {width}px, 29 bands, {merged} merged regions, 17 variants, all four modes and persisted selection", flush=True)
                    pg.close()
            finally:
                browser.close()
    finally:
        server.shutdown()
