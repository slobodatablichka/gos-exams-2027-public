import json,re,time
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.parse import urljoin
from html.parser import HTMLParser
class Inspect(HTMLParser):
 def __init__(self):super().__init__();self.styles=[];self.lang=[];self.classes={};self.text=[];self.inbody=False
 def handle_starttag(self,t,a):
  a=dict(a)
  if t=="body":self.inbody=True
  if t=="link" and "stylesheet" in a.get("rel",""):self.styles.append(a.get("href"))
  if a.get("lang") or a.get("xml:lang"):self.lang.append([t,a.get("lang"),a.get("xml:lang")])
  if self.inbody and a.get("class"):self.classes[a["class"]]=self.classes.get(a["class"],0)+1
 def handle_data(self,d):
  if self.inbody and d.strip():self.text.append(d.strip())
def get(u):
 for n in range(2):
  try:
   with urlopen(Request(u,headers={"User-Agent":"BPDS-font-audit"}),timeout=15) as f:return f.read(4000000).decode(f.headers.get_content_charset() or "utf-8")
  except Exception as e:
   if n:raise
   time.sleep(2)
books=json.loads(Path("assets/library/liturgics-books.json").read_text())["books"]
from concurrent.futures import ThreadPoolExecutor
def check(b):
 out=[]
 for rel in dict.fromkeys(["index.html",b["sections"][min(2,len(b["sections"])-1)][0],b["sections"][min(10,len(b["sections"])-1)][0]]):
  u=urljoin(b["index"],rel)
  try:
   html=get(u);p=Inspect();p.feed(html)
   css=[]
   for href in p.styles:
    if href:
     try:css.append([href,get(urljoin(u,href))[:1800]])
     except Exception as e:css.append([href,str(e)])
   out.append({"rel":rel,"lang":p.lang[:6],"classes":p.classes,"styles":css,"sample":(" ".join(p.text))[:400],"head":html[:1000]})
  except Exception as e:out.append({"rel":rel,"error":str(e)})
 return {"book":b["id"],"result":out}
with ThreadPoolExecutor(max_workers=3) as pool:
 for row in pool.map(check,books):print("FONT_AUDIT="+json.dumps(row,ensure_ascii=False),flush=True)
