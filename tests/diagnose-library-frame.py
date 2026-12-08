import shutil
from playwright.sync_api import sync_playwright
from urllib.request import urlopen,Request
from urllib.parse import urlencode
SOURCE="https://library.logoscosmos.org/bpds/gos-exams-2027/liturgics/typikon/index_split_012.xhtml"
READER="https://exams.logoscosmos.org/subjects/liturgics/2027/library/index.html?"+urlencode({"book":"typikon","section":"index_split_012.xhtml"})
try:
 with urlopen(Request(SOURCE,headers={"User-Agent":"BPDS-reader-diagnostic"}),timeout=15) as f:
  print("URLLIB",f.status,dict(f.headers),len(f.read(2048)),flush=True)
except Exception as e:print("URLLIB ERROR",repr(e),flush=True)
with sync_playwright() as p:
 exe=shutil.which("google-chrome") or shutil.which("chromium")
 browser=p.chromium.launch(headless=True,**({"executable_path":exe} if exe else {}),args=["--no-sandbox"])
 def watch(page):
  page.on("console",lambda m:print("CONSOLE",m.type,m.text[:400],flush=True) if m.type in ("error","warning") else None)
  page.on("requestfailed",lambda req:print("FAILED",req.url,req.failure,flush=True))
  page.on("response",lambda resp:print("RESPONSE",resp.status,resp.url,flush=True) if resp.request.resource_type=="document" else None)
  page.on("framenavigated",lambda frame:print("NAV",frame.url,flush=True))
 direct=browser.new_page();watch(direct)
 try:
  resp=direct.goto(SOURCE,wait_until="domcontentloaded",timeout=30000)
  print("DIRECT",resp.status,dict(resp.headers),len(direct.locator("body").inner_text()),flush=True)
 except Exception as e:print("DIRECT ERROR",str(e),flush=True)
 page=browser.new_page(viewport={"width":1440,"height":920});watch(page)
 try:
  page.goto(READER,wait_until="domcontentloaded",timeout=30000)
  page.locator(".library-book-frame").wait_for(timeout=20000)
  print("IFRAME DOM",page.locator(".library-book-frame").evaluate("(f)=>f.outerHTML"),flush=True)
  page.wait_for_timeout(12000)
  print("IFRAME URLS",[f.url for f in page.frames],flush=True)
  for f in page.frames[1:]:
   try:print("FRAME TEXT LENGTH",len(f.locator("body").inner_text(timeout=3000)),flush=True)
   except Exception as e:print("FRAME BODY ERROR",str(e),flush=True)
  # Diagnostic comparison only: blank new frame without sandbox and referrer restriction.
  page.evaluate("(url)=>{const f=document.createElement('iframe');f.src=url;f.id='diagnostic-frame';document.body.append(f)}",SOURCE)
  page.wait_for_timeout(12000)
  print("PLAIN IFRAME URLS",[f.url for f in page.frames],flush=True)
 except Exception as e:print("READER ERROR",str(e),flush=True)
 browser.close()
