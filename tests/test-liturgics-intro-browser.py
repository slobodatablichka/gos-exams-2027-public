#!/usr/bin/env python3
"""Check the introduction and first lesson on the deployed site."""
import hashlib,re,shutil,time
from urllib.request import urlopen,Request
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright,expect
BASE="https://exams.logoscosmos.org/"
SUBJECT=BASE+"subjects/liturgics/2027/"
LESSON=SUBJECT+"practicum/lessons/01.html"
PRACTICE_LINK = "#lesson-01-practice"
FIGURES=[("annual.jpg",1280,827,"1090de07eabcae999d7ef409858dc0ed8b9bbb49bdd591d669557e4d6d5da571"),("weekly.webp",960,720,"e9d8d32785fdd3b18695e08379ddc6b9ee98adb8be5064c0cc2dc16b915b50f0"),("daily.webp",768,771,"6116d8cf53ecc75fae812ed8f446904bc7463082d51aac543c85eac55cf47244"),("intersection.webp",640,496,"eb8a8e5ad521463c3117d868327100508822bb2ff96e36659c2218d3fa4912b5"),("service-composition.png",1419,2048,"f60e36751fea7f29ab3a983f32ea2cd67ea7db1380896d126be702bfd1c52cc4")]
def get(url):return urlopen(Request(url,headers={"Cache-Control":"no-cache","User-Agent":"BPDS-ZRP06"}),timeout=15).read()
def ready():
    for _ in range(35):
        try:
            source = get(LESSON)
            if b'data-introduction-version="lesson01-v5"' in source and re.search(
                rb'</h2>\s*<section id="lesson-01-practice"', source
            ):
                return
        except Exception:pass
        time.sleep(8)
    raise RuntimeError("The updated first lesson has not deployed")


def check_practice(page, width):
    assert page.url == f"{LESSON}#lesson-01-practice", page.url
    practice = page.locator("#lesson-01-practice")
    expect(page.get_by_role("heading", name="Практическая работа", exact=True)).to_be_visible()
    expect(practice.get_by_role("textbox")).to_have_count(11)
    expect(practice).not_to_contain_text("в среду вечером")
    expect(practice).not_to_contain_text("Иоаким и Анна")

    links = set(practice.locator("a[target='_blank']").evaluate_all("(links) => links.map(link => link.href)"))
    expected_links = {
        BASE + "subjects/liturgics/2027/vespers-matins.html",
        BASE + "subjects/liturgics/2027/library/index.html",
        BASE + "subjects/liturgics/2027/library/index.html?book=typikon&section=index_split_050.xhtml",
        BASE + "subjects/liturgics/2027/library/index.html?book=horologion&section=index_split_006.xhtml",
        "https://azbyka.ru/otechnik/Pravoslavnoe_Bogosluzhenie/mineja-sentjabr/8",
    }
    assert links == expected_links, links
    expect(practice.locator('a[href="#intersection"]')).to_be_visible()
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


def main():
    ready()
    for name,w,h,digest in FIGURES:
        assert hashlib.sha256(get(BASE+"assets/images/liturgics/introduction/"+name)).hexdigest()==digest,name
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
            imgs=page.locator(".liturgics-intro figure img");expect(imgs).to_have_count(len(FIGURES))
            for i,(name,w,h,digest) in enumerate(FIGURES):
                im=imgs.nth(i);im.scroll_into_view_if_needed();page.wait_for_function("(e)=>e.complete&&e.naturalWidth>0",arg=im.element_handle(),timeout=30000)
                data=im.evaluate("(e)=>({w:e.naturalWidth,h:e.naturalHeight,b:e.getBoundingClientRect().toJSON()})")
                assert (data["w"],data["h"])==(w,h),data
                b=data["b"];assert b["width"]<=w+1 and b["width"]<=width and abs(b["height"]/b["width"]-h/w)<.01,(name,width,data)
                assert im.locator("..").get_attribute("href").endswith(name)
                print("IMAGE PASS",width,name,round(b["width"]),round(b["height"]),flush=True)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
            page.locator(f'a[href="{PRACTICE_LINK}"]').first.click()
            check_practice(page, width)
            expect(page.locator('#lesson-01-quiz summary')).to_be_visible()
            expect(page.get_by_role("link", name="Занятие №2 →")).to_be_visible()
            page.goto(SUBJECT+"introduction.html#books",wait_until="domcontentloaded")
            expect(page).to_have_url(LESSON+"#books")
            page.close()
        browser.close()
    print("LIVE PASS: five original images, no upscale/crop/overflow, desktop/mobile, lesson navigation",flush=True)
if __name__=="__main__":main()
