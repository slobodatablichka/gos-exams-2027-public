#!/usr/bin/env python3
"""Check all original illustrations on the actually deployed introduction page."""
import hashlib,shutil,time
from urllib.request import urlopen,Request
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright,expect
BASE="https://exams.logoscosmos.org/"
PAGE=BASE+"subjects/liturgics/2027/introduction.html"
FIGURES=[("annual.jpg",1280,827,"1090de07eabcae999d7ef409858dc0ed8b9bbb49bdd591d669557e4d6d5da571"),("weekly.webp",960,720,"e9d8d32785fdd3b18695e08379ddc6b9ee98adb8be5064c0cc2dc16b915b50f0"),("daily.webp",768,771,"6116d8cf53ecc75fae812ed8f446904bc7463082d51aac543c85eac55cf47244"),("intersection.webp",640,496,"eb8a8e5ad521463c3117d868327100508822bb2ff96e36659c2218d3fa4912b5"),("service-composition.png",1419,2048,"f60e36751fea7f29ab3a983f32ea2cd67ea7db1380896d126be702bfd1c52cc4")]
def get(url):return urlopen(Request(url,headers={"Cache-Control":"no-cache","User-Agent":"BPDS-ZRP06"}),timeout=15).read()
def ready():
    for _ in range(35):
        try:
            if b'data-introduction-version="lesson01-v2"' in get(PAGE):return
        except Exception:pass
        time.sleep(8)
    raise RuntimeError("Introduction not deployed")
def main():
    ready()
    for name,w,h,digest in FIGURES:
        assert hashlib.sha256(get(BASE+"assets/images/liturgics/introduction/"+name)).hexdigest()==digest,name
    with sync_playwright() as p:
        exe=shutil.which("google-chrome") or shutil.which("chromium")
        browser=p.chromium.launch(headless=True,**({"executable_path":exe} if exe else {}),args=["--no-sandbox"])
        for width,height in [(1440,1000),(390,844)]:
            page=browser.new_page(viewport={"width":width,"height":height})
            page.goto(PAGE,wait_until="domcontentloaded")
            imgs=page.locator(".liturgics-intro figure img");expect(imgs).to_have_count(len(FIGURES))
            for i,(name,w,h,digest) in enumerate(FIGURES):
                im=imgs.nth(i);im.scroll_into_view_if_needed();page.wait_for_function("(e)=>e.complete&&e.naturalWidth>0",arg=im.element_handle(),timeout=30000)
                data=im.evaluate("(e)=>({w:e.naturalWidth,h:e.naturalHeight,b:e.getBoundingClientRect().toJSON()})")
                assert (data["w"],data["h"])==(w,h),data
                b=data["b"];assert b["width"]<=w+1 and b["width"]<=width and abs(b["height"]/b["width"]-h/w)<.01,(name,width,data)
                assert im.locator("..").get_attribute("href").endswith(name)
                print("IMAGE PASS",width,name,round(b["width"]),round(b["height"]),flush=True)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
            lesson=page.locator('a[href="practicum/lessons/01.html"]').first
            lesson.click();expect(page.get_by_role("heading",name="Занятие №1. Введение в Литургику")).to_be_visible(timeout=30000)
            expect(page.locator('a[href="../../introduction.html"]').first).to_be_visible()
            page.close()
        browser.close()
    print("LIVE PASS: five original images, no upscale/crop/overflow, desktop/mobile, lesson navigation",flush=True)
if __name__=="__main__":main()
