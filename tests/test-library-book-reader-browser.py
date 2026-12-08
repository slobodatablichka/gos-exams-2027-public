#!/usr/bin/env python3
"""Exercise the published reader with the real library, not copied textbook text."""
import concurrent.futures as cf
import argparse,json,re,shutil,time
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urldefrag,unquote,urlencode
from urllib.request import urlopen,Request
from urllib.error import URLError,HTTPError
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
BOOKS=json.loads((ROOT/"assets/library/liturgics-books.json").read_text(encoding="utf-8"))["books"]
LIVE="https://exams.logoscosmos.org/subjects/liturgics/2027/library/index.html"
class Inspect(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.ids=set();self.text=[]
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ("id","name") and v:self.ids.add(v)
    def handle_data(self,d):self.text.append(d)
def check_target_once(item):
    book,section=item
    url=urljoin(book["index"],section);path,fragment=urldefrag(url)
    assert url.startswith(book["index"].rsplit("/",1)[0]+"/"),url
    with urlopen(Request(path,headers={"User-Agent":"BPDS-reader-acceptance"}),timeout=30) as resp:
        assert resp.status==200 and resp.geturl()==path,(path,resp.status,resp.geturl())
        assert not resp.headers.get("X-Frame-Options"),path
        csp=resp.headers.get("Content-Security-Policy","")
        assert "frame-ancestors" not in csp.lower(),(path,csp)
        p=Inspect();p.feed(resp.read(20_000_000).decode(resp.headers.get_content_charset() or "utf-8",errors="strict"))
        assert len(" ".join(p.text).strip())>20,path
        if fragment:assert unquote(fragment) in p.ids,(path,fragment)
    return url
def check_target(item):
    for attempt in range(3):
        try:return check_target_once(item)
        except (URLError,TimeoutError,OSError) as exc:
            if isinstance(exc,HTTPError) and exc.code not in (429,500,502,503,504):raise
            print("SOURCE RETRY",item[0]["id"],item[1],type(exc).__name__,attempt+1,flush=True)
            if attempt==2:raise
            time.sleep(3*(attempt+1))
def source_test():
    assert len(BOOKS)==18 and len({b["id"] for b in BOOKS})==18
    assert sum(len(b["sections"]) for b in BOOKS)==3386
    items=[]
    for b in BOOKS:
        s=b["sections"]
        assert len({a[0] for a in s})==len(s),b["id"]
        assert all(len(a)==2 and a[1] for a in s),b["id"]
        for href in dict.fromkeys(["index.html",s[min(2,len(s)-1)][0],s[-1][0]]):items.append((b,href))
    with cf.ThreadPoolExecutor(max_workers=2) as pool:
        for u in pool.map(check_target,items):print("SOURCE PASS",u,flush=True)
    print(f"PASS: 18 published indexes; {len(items)} sampled actual source URLs/anchors and frame headers",flush=True)
def ready():
    for _ in range(25):
        try:
            with urlopen(Request(LIVE,headers={"User-Agent":"BPDS-reader-acceptance","Cache-Control":"no-cache"}),timeout=20) as r:
                body=r.read().decode("utf-8")
                if 'data-reader-version="zrp03-v4"' in body:return
        except Exception as e: print("Awaiting deployment:",type(e).__name__,flush=True)
        time.sleep(8)
    raise RuntimeError("Reader page not deployed")
def query(book,section):
    return LIVE+"?"+urlencode({"book":book,"section":section})
def assert_frame(page,source):
    frame=page.locator(".library-book-frame").first
    expect(frame).to_have_attribute("src",source)
    doc=page.frame_locator(".library-book-frame").first.locator("body")
    expect(doc).to_be_visible(timeout=30000)
    # A visible about:blank body is not proof of navigation. Await the actual frame URL and text.
    deadline=time.monotonic()+45
    body=""
    frame_urls=[]
    while time.monotonic()<deadline:
        frame_urls=[f.url for f in page.frames]
        if source in frame_urls:
            try:body=doc.inner_text(timeout=2000)
            except Exception:body=""
            if len(body.strip())>20:break
        page.wait_for_timeout(200)
    assert source in frame_urls and len(body.strip())>20,("actual frame did not load",source,frame_urls,body[:150])
    assert not re.search(r"404 Not Found|502 Bad Gateway|503 Service Unavailable",body,re.I),source
def browser_test(fixture=False):
    ready()
    with sync_playwright() as p:
        exe=shutil.which("google-chrome") or shutil.which("chromium")
        browser=p.chromium.launch(headless=True,**({"executable_path":exe} if exe else {}),args=["--no-sandbox"])
        def bind_fixture(page):
            if fixture:
                # Only test transport is substituted; production still loads the real library URL.
                page.route("https://library.logoscosmos.org/**",lambda route:route.fulfill(status=200,content_type="text/html; charset=utf-8",body="<!doctype html><html><body><h1>Browser test fixture, not a book</h1><p>"+"test scroll content "*300+"</p></body></html>"))
        page=browser.new_page(viewport={"width":1440,"height":920})
        bind_fixture(page)
        page.goto(LIVE,wait_until="domcontentloaded")
        expect(page.locator(".library-shelf-list a")).to_have_count(18,timeout=30000)
        expect(page.get_by_text("Выборочное издание: воскресные службы и значительные праздники.")).to_be_visible()
        expect(page.get_by_text("Пособие, не полный Архиерейский чиновник.")).to_be_visible()
        page.get_by_role("link",name="Типикон",exact=True).click()
        expect(page.locator(".library-book-title")).to_have_text("Типикон")
        expect(page.locator(".library-book-toc")).to_have_attribute("open","")
        box=page.locator(".library-book-frame").bounding_box()
        assert box["width"]>=550,("desktop reading pane too narrow",box,page.locator("main").bounding_box())
        page.get_by_role("searchbox").fill("Глава 11.")
        matches=page.locator(".library-book-section:visible")
        assert matches.count()>=1
        matches.first.click()
        typ=next(b for b in BOOKS if b["id"]=="typikon")
        section=next(s[0] for s in typ["sections"] if s[1].startswith("Глава 11."))
        source=urljoin(typ["index"],section)
        assert_frame(page,source)
        assert urlsplit(page.url).query and "section=" in page.url
        expect(page.get_by_role("link",name="Открыть в библиотеке")).to_have_attribute("href",source)
        page.reload(wait_until="domcontentloaded")
        assert_frame(page,source)
        # One component can be instantiated repeatedly, including the same edition.
        selections=page.evaluate("""() => {
          const b=window.BPDSBookCatalog.find(x=>x.id==='typikon');
          const a=document.createElement('div'),c=document.createElement('div');document.body.append(a,c);
          const x=window.BPDSBookReader.create(a,{book:b,section:b.sections[2][0]});
          const y=window.BPDSBookReader.create(c,{book:b,section:b.sections[3][0]});
          const initial=y.getSelection().section;
          x.navigate(b.sections[4][0]);
          const res=[x.getSelection().section,y.getSelection().section,initial,a.querySelector('iframe').src,c.querySelector('iframe').src];
          x.destroy();y.destroy();a.remove();c.remove();return res;
        }""")
        assert selections[1]==selections[2] and selections[0]!=selections[1] and selections[3]!=selections[4],selections
        # Flat HTML books use their real chapter fragments.
        flat=next(b for b in BOOKS if b["id"]=="book-13")
        target=flat["sections"][3][0]
        page.goto(query(flat["id"],target),wait_until="domcontentloaded")
        assert_frame(page,urljoin(flat["index"],target))
        frame=page.locator(".library-book-frame").first
        assert "#" in frame.get_attribute("src")
        # No arbitrary remote URLs accepted as section input.
        page.goto(query("typikon","https://example.com/"),wait_until="domcontentloaded")
        expect(page.locator(".library-book-frame")).to_be_visible()
        assert page.locator(".library-book-frame").get_attribute("src").startswith(typ["index"].rsplit("/",1)[0]+"/")
        assert "example.com" not in page.url
        mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
        bind_fixture(mobile)
        mobile.goto(query("typikon",section),wait_until="domcontentloaded")
        assert_frame(mobile,source)
        expect(mobile.locator(".library-book-toc")).not_to_have_attribute("open","")
        mobile.locator(".library-book-toc summary").click()
        mobile.get_by_role("searchbox").fill("Глава 12.")
        mobile.locator(".library-book-section:visible").first.click()
        expect(mobile.locator(".library-book-toc")).not_to_have_attribute("open","")
        s12=next(s[0] for s in typ["sections"] if s[1].startswith("Глава 12."))
        assert_frame(mobile,urljoin(typ["index"],s12))
        assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth+2"),"mobile horizontal overflow"
        mobile.get_by_role("button",name="Следующий раздел →").click()
        assert mobile.locator(".library-book-frame").get_attribute("src")!=urljoin(typ["index"],s12)
        browser.close()
    print(("FIXTURE PASS: deployed reader UI with simulated source transport" if fixture else "LIVE PASS: actual source transport")+"; catalog, split XHTML, flat HTML fragment, direct URL reload, two independent instances, mobile TOC and navigation",flush=True)
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=("source","browser","fixture","both"),default="both")
    args=parser.parse_args()
    if args.mode in ("source","both"):source_test()
    if args.mode in ("browser","both"):browser_test()
    if args.mode=="fixture":browser_test(fixture=True)
