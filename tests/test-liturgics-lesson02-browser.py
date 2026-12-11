#!/usr/bin/env python3
"""Verify the second lesson, its parts and its day assemblies."""

import argparse
import json
import re
import shutil
import time
import os
from pathlib import Path
from urllib.request import Request, urlopen

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
ASSET = "assets/liturgics/lesson-02-assembly.json"
ENGINE = "assets/js/liturgics-pyramid.js"
LAYOUT = "assets/css/liturgics-lesson.css"
PATH = "subjects/liturgics/2027/practicum/lessons/"
DATA = json.loads((ROOT / '_data/liturgics_lesson_02.json').read_text(encoding="utf-8"))
DAY_ORDER = {
    "weekday": ["ferial-vespers", "small-compline", "midnight", "ferial-matins", "weekday-h1",
                "weekday-h3", "weekday-h6", "chrysostom", "weekday-h9"],
    "sunday": ["small-vespers", "vigil-vespers", "sunday-matins", "weekday-h1", "weekday-h3",
               "weekday-h6", "chrysostom", "weekday-h9"],
    "wednesday": ["wednesday-eve", "great-compline", "midnight", "lent-matins", "lent-h1",
                  "lent-h3", "lent-h6", "lent-h9", "typica", "presanctified"],
    "orthodoxy": ["small-vespers", "vigil-vespers", "sunday-matins", "weekday-h1", "weekday-h3",
                  "weekday-h6", "basil", "weekday-h9"],
    "tuesday": ["tuesday-eve", "great-compline", "midnight", "lent-matins", "lent-h1",
                "lent-h3", "lent-h6", "lent-h9", "typica", "tuesday-ending"],
}
PART_ORDER = {
    "parts-vespers": ["v-opening", "v-psalmody", "v-light", "v-prayers", "v-verses", "v-close"],
    "parts-vigil-vespers": ["v-opening", "v-psalmody", "v-entry", "v-prayers", "v-lity", "v-verses", "v-close"],
    "parts-compline": ["great-compline-trust", "great-compline-penitence", "great-compline-praise"],
    "parts-midnight": ["midnight-watch", "midnight-close"],
    "parts-matins": ["m-opening", "m-day-psalms", "m-canon", "m-ferial-close"],
    "parts-hours": ["hour-psalms", "hour-troparia", "hour-close"],
    "parts-lent-hour": ["lent-hour-psalms", "lent-hour-troparion", "lent-hour-readings", "lent-hour-close"],
    "parts-presanctified": ["lpd-vespers", "lpd-entrance", "lpd-communion"],
    "parts-lent-matins": ["m-opening", "m-lent-psalms", "m-lent-canon", "m-lent-close"],
    "parts-small-compline": ["compline-psalms", "compline-canon", "compline-close"],
    "parts-royal-hour": ["royal-psalms", "royal-readings", "hour-close"],
    "parts-typica": ["typica-praise", "typica-prayers", "typica-close"],
    "parts-liturgy": ["lit-prep", "lit-word", "lit-faithful"],
    "parts-lent-vespers": ["v-opening", "v-lent-psalmody", "v-lent-light", "v-prayers", "v-verses", "v-lent-close"],
}
ORDER = {**PART_ORDER, **DAY_ORDER}

def part_names(card):
    return [DATA["parts"][part]["name"] for part in DATA["cards"][card]["parts"]]


def get(url):
    with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=12) as response:
        return response.read()


def wait_for_edition(base):
    source = (ROOT / PATH / "02-assembly.html").read_bytes()
    pattern = rb'src="[^"]*?(' + re.escape(ENGINE.encode()) + rb'(?:\?[^"]*)?)"'
    engine_url = re.search(pattern, source)[1].decode()
    engine = (ROOT / ENGINE).read_bytes()
    layout = (ROOT / LAYOUT).read_bytes()
    pending = None
    for attempt in range(35):
        try:
            asset = json.loads(get(base + ASSET + "?checked=" + str(attempt)))
            introduction = get(base + PATH + "01.html")
            lesson = get(base + PATH + "02.html")
            assembly = get(base + PATH + "02-assembly.html")
            assert asset == DATA and b'id="lesson-02-practice"' in lesson, "Lesson or card data is still deploying"
            assert engine_url.encode() in assembly, "The assembly page still links the previous browser engine"
            assert get(base + engine_url) == engine, "The new browser engine is still deploying"
            assert all(LAYOUT.encode() in page for page in (introduction, lesson)), "Waiting for the shared layout"
            assert get(base + LAYOUT + "?checked=" + str(attempt)) == layout, "Waiting for the shared stylesheet"
            return
        except Exception as error:
            pending = error
            time.sleep(8)
    raise RuntimeError("The lesson, its card data and the browser engine have not deployed together") from pending


def handle(page, location, card):
    return page.locator(f'#{location} .service-brick[data-id="{card}"] .service-handle')


def keyboard_move(page, source, card, direction=None):
    handle(page, source, card).press("Space")
    if direction:
        page.keyboard.press(direction)
    page.keyboard.press("Enter")


def coordinates(node):
    box = node.bounding_box()
    return round(box["x"] + box["width"] / 2), round(box["y"] + min(28, box["height"] / 2))


def check_whole_card(browser, url, method):
    width = 390 if method == "touch" else 1440
    context = browser.new_context(
        viewport={"width": width, "height": 920},
        is_mobile=method == "touch",
        has_touch=method == "touch",
        reduced_motion="reduce",
    )
    page = context.new_page()
    page.goto(url + "?case=weekday", wait_until="domcontentloaded")
    brick = page.locator('#sand .service-brick[data-id="ferial-vespers"]')
    drag_handle = brick.locator(".service-handle")
    drag_handle.scroll_into_view_if_needed()
    labels = brick.locator(".service-part-title").all_text_contents()
    assert labels == part_names("ferial-vespers")
    trigger = brick.locator(".service-part-button").first
    if method == "touch":
        trigger.tap()
    elif method == "keyboard":
        trigger.focus()
        expect(trigger).to_have_attribute("aria-expanded", "false")
        trigger.press("Enter")
    else:
        trigger.hover()
        expect(trigger).to_have_attribute("aria-expanded", "false")
        trigger.click()
    expect(trigger).to_have_attribute("aria-expanded", "true")
    expect(brick.locator(".service-part-info").first).to_contain_text("сотворение мира")
    if method != "touch":
        trigger.press("Escape")
        expect(trigger).to_have_attribute("aria-expanded", "false")

    drag_handle.scroll_into_view_if_needed()
    x, y = coordinates(drag_handle)
    tx, ty = coordinates(page.locator("#pyramid"))
    if method == "keyboard":
        keyboard_move(page, "sand", "ferial-vespers")
    elif method == "mouse":
        page.mouse.move(x, y)
        page.mouse.down()
        expect(page.locator(".service-ghost li")).to_have_count(len(labels))
        page.mouse.move(tx, ty, steps=8)
        page.mouse.up()
    else:
        cdp = context.new_cdp_session(page)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        expect(page.locator(".service-ghost li")).to_have_count(len(labels))
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": tx, "y": ty}]})
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    moved = page.locator('#pyramid .service-brick[data-id="ferial-vespers"]')
    expect(moved).to_have_count(1)
    assert moved.locator(".service-part-title").all_text_contents() == labels
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
    print(f"CARD PASS {method}: opt-in explanations and {len(labels)} parts retained during transfer", flush=True)
    context.close()


def check_case(browser, url, slug):
    context = browser.new_context(viewport={"width": 1360, "height": 900}, reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    uri = url + "?case=" + slug
    page.goto(uri, wait_until="domcontentloaded")
    case = DATA["cases"][slug]
    expected_order = ORDER[slug]
    parts_mode = slug in PART_ORDER
    order = DATA["cards"][case["card"]]["parts"] if parts_mode else case["order"]
    assert order == expected_order and len(case["explain"]) == 2
    level = "parts" if parts_mode else "day"
    expect(page.locator(f'[data-training-level="{level}"]')).to_have_attribute("aria-current", "true")
    if parts_mode:
        expect(page.locator('#sand .service-part-description')).to_have_count(len(expected_order) + len(case["extra"]))
        expect(page.locator('#sand .service-parts')).to_have_count(0)
    expect(page.locator("#sand .service-brick")).to_have_count(len(expected_order) + len(case["extra"]))
    expect(page.locator('[aria-current="page"][data-training-case]')).to_have_attribute("data-training-case", slug)
    page.locator("#checkBtn").click()
    expect(page.locator("#report")).to_contain_text("Не хватает")
    page.locator("#hintBtn").click()
    expect(page.locator("#hintFeedback")).to_contain_text(case["hintMissing"])
    if slug in {"weekday", "parts-vespers"}:
        page.locator("#hintBtn").click()
        expect(page.locator("#hintFeedback")).to_contain_text("В ряду нужна карточка «")
        page.locator("#hintBtn").click()
        expect(page.locator("#hintFeedback")).to_contain_text("Его место: в начале")
        extra = case["extra"][0]
        keyboard_move(page, "sand", extra)
        page.locator("#checkBtn").click()
        expect(page.locator("#report")).to_contain_text("Лишние карточки")
        keyboard_move(page, "pyramid", extra, "ArrowLeft")
    placement = expected_order if slug not in {"weekday", "parts-vespers"} else expected_order[1:2] + expected_order[:1] + expected_order[2:]
    for card in placement:
        keyboard_move(page, "sand", card)
    if slug in {"weekday", "parts-vespers"}:
        page.locator("#checkBtn").click()
        expect(page.locator("#report")).to_contain_text("Нарушен порядок частей службы" if parts_mode else "Нарушен порядок служб")
        handle(page, "pyramid", expected_order[0]).press("Space")
        page.keyboard.press("ArrowUp")
        page.keyboard.press("Enter")
    page.locator("#checkBtn").click()
    expect(page.locator("#report")).to_contain_text("Порядок частей собран верно" if parts_mode else "Порядок суток собран верно")
    for prompt in case["explain"]:
        expect(page.locator("#report")).to_contain_text(prompt)
    page.reload(wait_until="domcontentloaded")
    expect(page.locator("#pyramid .service-brick")).to_have_count(len(expected_order))
    assert page.locator("#pyramid .service-brick").evaluate_all("els => els.map(el => el.dataset.id)") == expected_order
    assert not errors, errors
    print(f"CASE PASS {slug}: {len(expected_order)} {level} cards, two oral explanations, order retained", flush=True)
    context.close()


def lesson_widths(page, prose, wide):
    expect(page.locator("main.liturgics-lesson h1")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
    return tuple(round(page.locator(selector).first.bounding_box()["width"]) for selector in (
        prose, f'figure:has(img[src*="sutochny-krug"])', wide,
    ))


def grid_columns(locator):
    return locator.evaluate("""element => getComputedStyle(element).gridTemplateColumns.split(' ')
        .filter(track => parseFloat(track) > 0).length""")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="https://exams.logoscosmos.org/")
    parser.add_argument("--wait", action="store_true")
    parser.add_argument("--ignore-tls", action="store_true")
    options = parser.parse_args()
    base = options.base.rstrip("/") + "/"
    if options.wait:
        wait_for_edition(base)
    url = base + PATH + "02-assembly.html"
    with sync_playwright() as playwright:
        chrome = os.environ.get("LESSON02_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
        browser = playwright.chromium.launch(
            args=["--no-sandbox", "--disable-dev-shm-usage"] + (["--ignore-certificate-errors"] if options.ignore_tls else []),
            **({"executable_path": chrome} if chrome else {}),
        )
        for width, calendar_columns in ((1440, 7), (768, 2), (390, 1), (320, 1)):
            page = browser.new_page(viewport={"width": width, "height": 920})
            page.goto(base + PATH + "01.html#service-table", wait_until="domcontentloaded")
            expect(page.locator("#vm-table thead th[data-column]")).to_have_count(17)
            table = page.locator("#vm-digital")
            expect(table).to_have_attribute("data-full-display", "fit" if width >= 768 else "series")
            if width <= 390:
                for series in page.locator(".vm-series-table").all():
                    expect(series.locator('tbody th[scope="row"]').first).to_be_visible()
            first_widths = lesson_widths(page, ".liturgics-intro > p", "#vm-digital")
            page.goto(base + PATH + "02.html#lesson-02-practice", wait_until="domcontentloaded")
            assert lesson_widths(page, ".lesson-flow > p", ".lent-calendar") == first_widths
            if width == 1440:
                assert first_widths == (720, 864, 1200), first_widths
            assert grid_columns(page.locator(".lent-week__days").first) == calendar_columns
            assert grid_columns(page.locator(".lesson02-comparison")) == (2 if width >= 768 else 1)
            expect(page.locator("table.lesson-table")).to_have_count(4)
            for table in page.locator("table.lesson-table").all():
                assert table.evaluate("element => element.scrollWidth <= element.clientWidth+1")
            expect(page.locator("#lesson-02-practice")).to_have_text("7. Практика")
            expect(page.locator('a[href="02-assembly.html?case=parts-vespers"]')).to_be_visible()
            expect(page.locator('a[href="02-assembly.html?case=wednesday"]').filter(has_text="среду 24 марта")).to_be_visible()
            expect(page.locator("#lesson-02-thomas")).to_be_visible()
            expect(page.locator('.lesson02-circle img')).to_have_js_property("naturalWidth", 1384)
            assert page.locator('[data-lesson-service="ferial-vespers"] summary').all_text_contents() == part_names("ferial-vespers")
            first_part = page.locator('[data-lesson-service="ferial-vespers"] summary').first
            first_part.press("Enter")
            expect(first_part.locator("xpath=../p")).to_contain_text("сотворение мира")
            expect(page.locator(".lent-day")).to_have_count(49)
            expect(page.locator('.lent-day .lent-note--optional')).to_have_count(4)
            expect(page.locator('#lent-day-2027-03-24 .lent-rite')).to_have_text("Л.П.Д.")
            expect(page.locator('a[href="02-assembly.html?case=tuesday"]').first).to_be_visible()
            cycle = page.locator("#paschal-cycle-details")
            calculation = page.locator("#paschal-calculation-details")
            assert not cycle.evaluate("element => element.open")
            assert not calculation.evaluate("element => element.open")
            calculation.locator("summary").click()
            expect(calculation.locator(".paschalia-steps > li")).to_have_count(4)
            expect(calculation).to_contain_text("2027 − 2017 + 1 = 11")
            expect(calculation.locator(".paschalia-step a[target='_blank']")).to_have_count(4)
            display = calculation.locator(".paschalia-step").first.evaluate("element => getComputedStyle(element).display")
            assert display == ("grid" if width == 1440 else "block")
            desk = page.locator(".lesson02-desk")
            expect(desk.locator("[data-window]")).to_have_count(0)
            desk.locator("summary").click()
            expect(desk.locator("[data-desk-controls]")).to_be_visible()
            expect(desk.locator("[data-window][data-book=lenten-triodion-part-1]")).to_have_count(1)
            expect(desk.locator("[data-window][data-book=sluzhebnik-1901]")).to_have_count(1)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
            print(f"LAYOUT PASS {width}: text, daily circle, wide content, {calendar_columns} calendar columns", flush=True)
            page.close()
        for method in ("mouse", "keyboard", "touch"):
            check_whole_card(browser, url, method)
        for slug in ORDER:
            check_case(browser, url, slug)
        browser.close()


if __name__ == "__main__":
    main()
