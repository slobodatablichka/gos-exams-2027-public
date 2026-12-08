#!/usr/bin/env python3
"""Verify progressive hints and actual external chapter anchors."""
import argparse,json,shutil,time
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urljoin,urlsplit
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
BASE="https://exams.logoscosmos.org/subjects/liturgics/2027/library/"
data=json.loads((ROOT/"assets/library/liturgics-search-hints.json").read_text())
books={b["id"]:b for b in json.loads((ROOT/"assets/library/liturgics-books.json").read_text())["books"]}
targets=data["questions"]["q01"][0]["targets"]
urls=[urljoin(books[t["book"]]["index"],t["section"]) for t in targets]
def ready():
 for _ in range(30):
  try:
   with urlopen(Request(BASE+"desk.html",headers={"Cache-Control":"no-cache"}),timeout=12) as res:
    if 'data-hint-version="zrp05-v1"' in res.read().decode():return
  except Exception:pass
  time.sleep(8)
 raise AssertionError("ZRP-05 deployment unavailable")
def source(page,selector,url,index,fixture):
 f=page.locator(selector);expect(f).to_have_attribute("src",url)
 deadline=time.monotonic()+60
 while time.monotonic()<deadline:
  try:
   frame=next((x for x in page.frames if x.url==url),None)
   if frame:
    anchor=urlsplit(url).fragment
    if frame.locator('[id="'+anchor+'"]').count()==1:
     body=frame.locator("body").inner_text(timeout=2000)
     if fixture or (("В понедельник на утрени" if index==0 else "В пяток вечера") in " ".join(body.split())):return
  except Exception:pass
  page.wait_for_timeout(300)
 raise AssertionError(("source anchor or text unavailable",url,[x.url for x in page.frames]))
def test(fixture):
 ready()
 for t in targets:
  b=books[t["book"]];assert t["section"] in b["anchors"]
  assert t["section"].split("#")[0] in [s[0] for s in b["sections"]]
 with sync_playwright() as p:
  exe=shutil.which("google-chrome") or shutil.which("chromium")
  browser=p.chromium.launch(headless=True,**({"executable_path":exe} if exe else {}),args=["--no-sandbox"])
  def context(mobile=False):
   c=browser.new_context(viewport={"width":390 if mobile else 1440,"height":844 if mobile else 950},is_mobile=mobile,has_touch=mobile)
   if fixture:
    def route(r):
     number="12" if "012.xhtml" in r.request.url else "13"
     r.fulfill(status=200,content_type="text/html; charset=utf-8",body='<html><body><h1 id="calibre_toc_'+number+'">Fixture only</h1><p>Fixture source</p></body></html>')
    c.route("https://library.logoscosmos.org/**",route)
   return c
  for mobile in (False,True):
   c=context(mobile);page=c.new_page();page.goto(BASE+"desk.html?question=q01",wait_until="domcontentloaded")
   root=page.locator("[data-desk-hints]");expect(root).to_be_visible(timeout=30000)
   btn=root.locator("[data-hint-reveal]")
   expect(root.locator("[data-hint-level]")).to_have_count(0)
   expect(page.locator(".desk-panel")).to_have_count(0)
   for level in (1,2,3):
    btn.click();expect(root.locator("[data-hint-level]")).to_have_count(level)
    expect(page.locator(".desk-panel")).to_have_count(0)
    if level<3:expect(root.locator(".desk-hint-target")).to_have_count(0)
   expect(btn).to_be_disabled()
   expect(root.locator(".desk-hint-target")).to_have_count(2)
   for i in range(2):
    target=root.locator(".desk-hint-target").nth(i)
    target.get_by_role("button",name="Открыть на рабочем столе").click()
    source(page,f'.desk-panel[data-window="{i+1}"] iframe',urls[i],i,fixture)
   expect(page.locator(".desk-panel")).to_have_count(2)
   if mobile:
    expect(page.get_by_role("tab")).to_have_count(2)
    page.get_by_role("tab",name="Типикон · 1").click()
    expect(page.locator('.desk-panel[data-window="1"]')).to_be_visible()
   expect(page.locator('.desk-panel[data-window="1"] iframe')).to_have_attribute("src",urls[0])
   assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
   with c.expect_page() as opened:
    root.locator(".desk-hint-target").first.get_by_role("link",name="Открыть в читателе").click()
   reader=opened.value
   source(reader,".library-book-frame",urls[0],0,fixture)
   reader.reload(wait_until="domcontentloaded");source(reader,".library-book-frame",urls[0],0,fixture)
   assert reader.evaluate("BPDSBookReader.resolveAddress({index:'https://library.logoscosmos.org/bpds/gos-exams-2027/liturgics/typikon/index.html',sections:[['index_split_012.xhtml','Глава 11']],anchors:[]},'index_split_012.xhtml#not-registered')===null")
   page.goto(BASE+"desk.html?question=q02",wait_until="domcontentloaded")
   expect(page.locator("[data-desk-controls]")).to_be_visible(timeout=30000)
   expect(page.locator("[data-desk-hints]")).not_to_be_visible()
   c.close()
  browser.close()
 print(("FIXTURE PASS" if fixture else "LIVE PASS")+": 3-stage reveal, two verified addresses, independent desk windows, ordinary reader reload, mobile, no automatic opening")
if __name__=="__main__":
 parser=argparse.ArgumentParser();parser.add_argument("--fixture",action="store_true");test(parser.parse_args().fixture)
