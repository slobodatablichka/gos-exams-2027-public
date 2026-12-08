#!/usr/bin/env python3
"""Actual published desk acceptance; fixture mode isolates external transport only."""
import argparse,json,re,shutil,time
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
BOOKS={b["id"]:b for b in json.loads((ROOT/"assets/library/liturgics-books.json").read_text(encoding="utf-8"))["books"]}
BASE="https://exams.logoscosmos.org/subjects/liturgics/2027/"
DESK=BASE+"library/desk.html"
def ready():
    for _ in range(25):
        try:
            with urlopen(Request(DESK,headers={"Cache-Control":"no-cache","User-Agent":"BPDS-desk-acceptance"}),timeout=15) as r:
                body=r.read().decode("utf-8")
            with urlopen(Request(BASE+"q01.html",headers={"Cache-Control":"no-cache"}),timeout=15) as r:
                hub=r.read().decode("utf-8")
            if 'data-desk-version="zrp04-v1"' in body and 'library/desk.html?question=q01' in hub:return
        except Exception as e: print("Awaiting deployment",type(e).__name__,flush=True)
        time.sleep(8)
    raise RuntimeError("Desk release not deployed")
def select_book(page,id):
    page.locator("[data-desk-book]").select_option(id)
    page.get_by_role("button",name="Добавить книгу",exact=True).click()
def panel(page,n):
    return page.locator(f'.desk-panel[data-window="{n}"]')
def chapter(page,n,label):
    p=panel(page,n)
    toc=p.locator(".library-book-toc")
    if toc.get_attribute("open") is None:toc.locator("summary").click()
    toc.get_by_role("searchbox").fill(label)
    toc.locator(".library-book-section:visible").first.click()
def loaded(page,n,source):
    frame=panel(page,n).locator("iframe");expect(frame).to_have_attribute("src",source)
    doc=panel(page,n).frame_locator("iframe").locator("body")
    deadline=time.monotonic()+55
    while time.monotonic()<deadline:
        try:
            if source in [f.url for f in page.frames]:
                body=doc.inner_text(timeout=1500)
                if len(body.strip())>20 and not re.search(r"404 Not Found|502 Bad Gateway|503 Service Unavailable",body,re.I):return
        except Exception:pass
        page.wait_for_timeout(250)
    raise AssertionError(("source text not loaded",n,source,[f.url for f in page.frames]))
def test(fixture):
    ready()
    typ=BOOKS["typikon"]
    first=next(s[0] for s in typ["sections"] if s[1].startswith("Глава 11."))
    second=next(s[0] for s in typ["sections"] if s[1].startswith("Глава 12."))
    u1=urljoin(typ["index"],first);u2=urljoin(typ["index"],second)
    with sync_playwright() as p:
        exe=shutil.which("google-chrome") or shutil.which("chromium")
        browser=p.chromium.launch(headless=True,**({"executable_path":exe} if exe else {}),args=["--no-sandbox"])
        def context(**kwargs):
            c=browser.new_context(**kwargs)
            if fixture:c.route("https://library.logoscosmos.org/**",lambda route:route.fulfill(status=200,content_type="text/html; charset=utf-8",body="<!doctype html><html><body><h1>Test fixture only</h1><p>"+"test scroll content "*2000+"</p></body></html>"))
            return c
        c=context(viewport={"width":1600,"height":1000})
        origin=c.new_page();origin.goto(BASE+"q01.html",wait_until="domcontentloaded")
        with c.expect_page() as new:
            origin.get_by_role("link",name="Рабочий стол литургиста").click()
        page=new.value
        expect(page.locator("[data-desk-controls]")).to_be_visible(timeout=30000)
        expect(page.locator("[data-desk-return]")).to_have_attribute("href","../q01.html")
        expect(page.locator(".desk-panel")).to_have_count(0)
        expect(page.locator("[data-desk-book] option")).to_have_count(len(BOOKS)+1)
        select_book(page,"typikon");select_book(page,"typikon")
        expect(page.locator(".desk-panel")).to_have_count(2)
        expect(panel(page,1).locator("iframe")).to_have_attribute("src",typ["index"])
        chapter(page,1,"Глава 11.");chapter(page,2,"Глава 12.")
        loaded(page,1,u1);loaded(page,2,u2)
        # Verify independent scrolling in distinct documents, not the outer window.
        if fixture:
            f1=panel(page,1).frame_locator("iframe").locator("body")
            f2=panel(page,2).frame_locator("iframe").locator("body")
            f1.evaluate("(b)=>window.scrollTo(0,400)")
            assert f1.evaluate("(b)=>window.scrollY")>0
            assert f2.evaluate("(b)=>window.scrollY")==0
        panel(page,1).locator(".library-book-toc summary").click()
        assert panel(page,2).locator(".library-book-toc").get_attribute("open") is not None
        if fixture:
            for book in ("oktoechos","horologion","general-menaion","book-13"):select_book(page,book)
            expect(page.locator(".desk-panel")).to_have_count(6)
            for cols in (1,2,3):
                page.locator(f'[data-cols="{cols}"]').click()
                expect(page.locator(f'[data-cols="{cols}"]')).to_have_attribute("aria-pressed","true")
                boxes=[panel(page,n).bounding_box() for n in range(1,7)]
                assert len({round(b["x"]) for b in boxes[:cols]})==cols,(cols,boxes)
                assert boxes[cols]["y"]>boxes[0]["y"],(cols,boxes)
            panel(page,2).get_by_role("button",name=re.compile("Закрыть")).click()
            expect(page.locator(".desk-panel")).to_have_count(5)
            expect(panel(page,1).locator("iframe")).to_have_attribute("src",u1)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
            page.set_viewport_size({"width":1000,"height":900})
            assert len(page.locator(".desk-windows").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns").split())==2
        else:
            panel(page,2).get_by_role("button",name=re.compile("Закрыть")).click()
            expect(page.locator(".desk-panel")).to_have_count(1)
            expect(panel(page,1).locator("iframe")).to_have_attribute("src",u1)
        # Mobile uses one persistent in-page tab per book. Switching does not recreate iframes.
        m=context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True).new_page()
        m.goto(DESK+"?question=q25",wait_until="domcontentloaded")
        expect(m.locator("[data-desk-controls]")).to_be_visible(timeout=30000)
        expect(m.locator("[data-desk-return]")).to_have_attribute("href","../q25.html")
        select_book(m,"typikon");chapter(m,1,"Глава 11.");loaded(m,1,u1)
        select_book(m,"typikon");chapter(m,2,"Глава 12.");loaded(m,2,u2)
        expect(m.get_by_role("tab")).to_have_count(2)
        expect(panel(m,1)).not_to_be_visible();expect(panel(m,2)).to_be_visible()
        m.get_by_role("tab",name="Типикон · 1").click()
        expect(panel(m,1)).to_be_visible();expect(panel(m,2)).not_to_be_visible()
        loaded(m,1,u1)
        assert panel(m,2).locator("iframe").get_attribute("src")==u2
        assert m.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
        panel(m,1).get_by_role("button",name=re.compile("Закрыть")).click()
        expect(m.get_by_role("tab")).to_have_count(1);expect(panel(m,2)).to_be_visible()
        panel(m,2).get_by_role("button",name=re.compile("Закрыть")).click()
        expect(m.locator("[data-desk-empty]")).to_be_visible()
        m.goto(DESK+"?question=q99",wait_until="domcontentloaded")
        expect(m.locator("[data-desk-status]")).to_contain_text("со страницы экзаменационного вопроса")
        expect(m.locator("[data-desk-controls]")).not_to_be_visible()
        browser.close()
    print(("FIXTURE PASS" if fixture else "LIVE PASS")+": desk launch from question, independent duplicate books, section navigation, close, mobile tabs; "+("1–3 columns, six windows, responsive rows and independent scroll" if fixture else "actual source text"),flush=True)
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--fixture",action="store_true");test(parser.parse_args().fixture)
