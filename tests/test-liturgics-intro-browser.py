#!/usr/bin/env python3
"""Check the introduction and first lesson on the deployed site."""
import hashlib,json,shutil,time
from urllib.request import urlopen,Request
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright,expect
BASE="https://exams.logoscosmos.org/"
SUBJECT=BASE+"subjects/liturgics/2027/"
LESSON=SUBJECT+"practicum/lessons/01.html"
PRACTICE_LINK = "01-practice.html"
FIGURES = [
    ("godovoy-bogosluzhebny-krug-kinovar.svg", 1650, 1128, "205bdf02c745ffb31de0bcd68eda61641ef44eeadf1bd404a5a5964c278ca9fd"),
    ("nedelny-krug-kinovar.svg", 1350, 1170, "acd87b5878683c9b652e3d4a206aa267b1c6d0035873bfb2b5d71add530e7a4f"),
    ("sutochny-krug-kinovar.svg", 1384, 1252, "c69e5181ad5b1e4fb33a08fcd022727220cf34d57f249a64a78c329805bb4384"),
    ("soedinenie-krugov-kinovar.svg", 1600, 1300, "97b15a48c828858ad416a987956f6d9c36e03c198893419ead926fe7d25b41fe"),
    ("service-composition.png", 1419, 2048, "f60e36751fea7f29ab3a983f32ea2cd67ea7db1380896d126be702bfd1c52cc4"),
]
def get(url):return urlopen(Request(url,headers={"Cache-Control":"no-cache","User-Agent":"BPDS-ZRP06"}),timeout=15).read()
def ready():
    for _ in range(35):
        try:
            source = get(LESSON)
            if (b'data-introduction-version="lesson01-v6"' in source
                    and all(name.encode() in source for name, _, _, _ in FIGURES)
                    and b'id="vm-digital"' in source
                    and b'href="01-practice.html"' in source):
                return
        except Exception:pass
        time.sleep(8)
    raise RuntimeError("The updated first lesson has not deployed")


def check_practice(page, width):
    expect(page).to_have_url(urljoin(LESSON,PRACTICE_LINK))
    practice = page.locator("#lesson-01-practice")
    expect(page.get_by_role("heading", name="Рабочий лист", exact=True)).to_be_visible()
    expect(practice.get_by_role("textbox")).to_have_count(11)
    expect(practice).not_to_contain_text("в среду вечером")
    expect(practice).not_to_contain_text("Иоаким и Анна")

    links = set(practice.locator("a[target='_blank']").evaluate_all("(links) => links.map(link => link.href)"))
    expected_links = {
        LESSON + "#intersection",
        BASE + "subjects/liturgics/2027/vespers-matins.html",
        BASE + "subjects/liturgics/2027/library/index.html",
        BASE + "subjects/liturgics/2027/library/index.html?book=typikon&section=index_split_050.xhtml",
        BASE + "subjects/liturgics/2027/library/index.html?book=horologion&section=index_split_006.xhtml",
        "https://azbyka.ru/otechnik/Pravoslavnoe_Bogosluzhenie/mineja-sentjabr/8",
    }
    assert links == expected_links, links
    expect(practice.locator('a[href="01.html#intersection"]')).to_be_visible()
    expect(practice.get_by_role("link", name="Сентябрьская Минея на 8 сентября")).to_be_visible()

    annual = practice.get_by_role("textbox", name="Годовой круг", exact=True)
    solo = practice.locator("#lesson-01-kontakion")
    annual.fill("Празднование Рождества Богородицы")
    solo.fill("Первые слова и место на первом часе")
    for hint_id in ("lesson-01-books-hint", "lesson-01-hour-hint"):
        hint = practice.locator("#" + hint_id)
        expect(hint).not_to_have_attribute("open", "")
        summary = hint.locator("summary")
        summary.press("Enter")
        expect(hint.get_by_role("link")).to_be_visible()
        summary.press("Enter")
        expect(hint).not_to_have_attribute("open", "")

    with page.context.expect_page() as book_window:
        practice.get_by_role("link", name="Каталог богослужебных книг").click()
    reader = book_window.value
    expect(reader.get_by_role("heading", name="Библиотека Литургики", exact=True)).to_be_visible(timeout=30000)
    reader.close()
    expect(annual).to_have_value("Празднование Рождества Богородицы")
    expect(solo).to_have_value("Первые слова и место на первом часе")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
    print("LIVE LESSON PRACTICE PASS", width, "11 labelled answers, 2 keyboard hints, books in new tab, answers retained", flush=True)


def check_quiz_and_assembly(page, width, quiz_data):
    panel = page.locator("[data-lesson-quiz]")
    panel.locator("summary").first.click()
    questions = [question for block in quiz_data["blocks"] for question in block["questions"]]
    assert 22 <= len(questions) <= 33
    for i, question in enumerate(questions, 1):
        expect(panel.locator("legend")).to_have_text(question["prompt"])
        expect(panel.locator(".lesson-quiz__progress")).to_have_text(f"Вопрос {i} из {len(questions)}")
        choices = panel.locator("button.lesson-quiz__option")
        wrong_index = (question["correct"] + 1) % len(question["options"])
        choices.nth(wrong_index).press("Enter")
        expect(panel.get_by_text("Пока неверно.", exact=True)).to_be_visible()
        choices.nth(question["correct"]).click()
        expect(panel.get_by_text("Верно.", exact=True)).to_be_visible()
        panel.locator(".lesson-quiz__actions button").click()
    expect(panel.get_by_role("heading", name="Самопроверка завершена")).to_be_visible()
    panel.get_by_role("link", name="Собрать бдение в тренажёре").click()
    expect(page).to_have_url(urljoin(LESSON,"01-assembly.html"))
    expect(page.locator("#sand .brick")).to_have_count(15)
    expect(page.locator("#pyramidCount")).to_contain_text("из 12")
    initial = page.locator('#sand [data-id="v01"]')
    initial.press("Enter")
    expect(page.get_by_role("dialog")).to_contain_text("103-й псалом")
    page.keyboard.press("Escape")
    for n in range(1, 13):
        brick = page.locator(f'#sand [data-id="v{n:02d}"]')
        brick.press("Space")
        page.keyboard.press("Enter")
    page.get_by_role("button", name="Проверить", exact=True).click()
    expect(page.locator("#report")).to_contain_text("Вы восстановили ход")
    expect(page.locator("#sand .brick")).to_have_count(3)
    print("QUIZ AND ASSEMBLY PASS", width, len(questions), "questions and 12 cards in order", flush=True)


def main():
    ready()
    for name,w,h,digest in FIGURES:
        assert hashlib.sha256(get(BASE+"assets/images/liturgics/introduction/"+name)).hexdigest()==digest,name
    quiz_data=json.loads(get(BASE+"assets/liturgics/lesson-01-quiz.json?v=lesson01-v6"))
    with sync_playwright() as p:
        exe=shutil.which("google-chrome") or shutil.which("chromium")
        browser=p.chromium.launch(headless=True,**({"executable_path":exe} if exe else {}),args=["--no-sandbox"])
        for width,height in [(1440,1000),(390,844)]:
            page=browser.new_page(viewport={"width":width,"height":height}, has_touch=width==390, is_mobile=width==390)
            page.goto(SUBJECT+"index.html#liturgics-course",wait_until="domcontentloaded")
            course = page.locator("#liturgics-course")
            expect(course.locator("ol li")).to_have_count(10)
            expect(page.locator('#liturgics-fos a[href$="-l3.html"]')).to_have_count(25)
            course.get_by_role("link", name="Введение в Литургику", exact=True).click()
            expect(page).to_have_url(LESSON)
            expect(page.get_by_role("heading",name="Занятие №1. Введение в Литургику")).to_be_visible(timeout=30000)
            composition=page.locator("#vm-digital")
            expect(composition).to_have_attribute("data-full-display", "fit" if width>600 else "series")
            expect(composition.locator("#vm-table thead th[data-column]")).to_have_count(17)
            shown=composition.locator(".vm-series-table") if width<600 else composition.locator("#vm-table")
            expect(shown.first).to_be_visible()
            scan=page.locator(".intro-composition-source")
            expect(scan).not_to_have_attribute("open", "")
            scan.locator("summary").click()
            imgs=page.locator(".liturgics-intro figure img");expect(imgs).to_have_count(len(FIGURES))
            for i,(name,w,h,digest) in enumerate(FIGURES):
                im=imgs.nth(i);im.scroll_into_view_if_needed();page.wait_for_function("(e)=>e.complete&&e.naturalWidth>0",arg=im.element_handle(),timeout=30000)
                data=im.evaluate("(e)=>({w:e.naturalWidth,h:e.naturalHeight,b:e.getBoundingClientRect().toJSON()})")
                assert (data["w"],data["h"])==(w,h),data
                b=data["b"];assert b["width"]<=w+1 and b["width"]<=width and abs(b["height"]/b["width"]-h/w)<.01,(name,width,data)
                assert im.locator("..").get_attribute("href").endswith(name)
                if name.endswith(".svg"):
                    with page.context.expect_page() as opened:
                        im.locator("..").click()
                    enlarged = opened.value
                    expect(enlarged).to_have_url(BASE+"assets/images/liturgics/introduction/"+name)
                    expect(enlarged.locator("svg")).to_have_attribute("viewBox", f"0 0 {w} {h}")
                    enlarged.close()
                print("IMAGE PASS",width,name,round(b["width"]),round(b["height"]),flush=True)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
            expect(page.locator('textarea')).to_have_count(0)
            expect(page.locator('#lesson-01-quiz summary')).to_be_visible()
            expect(page.get_by_role("link", name="Занятие №2 →")).to_be_visible()
            page.locator(f'a[href="{PRACTICE_LINK}"]').first.click()
            check_practice(page, width)
            page.get_by_role("link",name="К самопроверке").click()
            check_quiz_and_assembly(page, width, quiz_data)
            page.goto(SUBJECT+"introduction.html#books",wait_until="domcontentloaded")
            expect(page).to_have_url(LESSON+"#books")
            page.close()
        browser.close()
    print("LIVE PASS: five approved figures, no upscale/crop/overflow, desktop/mobile, lesson navigation",flush=True)
if __name__=="__main__":main()
