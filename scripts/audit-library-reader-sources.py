#!/usr/bin/env python3
"""Read-only inventory of published library books. No copies of book text."""
import concurrent.futures as cf
import json,re
from html.parser import HTMLParser
from urllib.request import urlopen,Request
from urllib.parse import urljoin,urlsplit,urldefrag,unquote
BASE="https://library.logoscosmos.org/bpds/gos-exams-2027/"
SLUGS=("typikon","horologion","oktoechos","general-menaion","june-menaion","sluzhebnik-1901","trebnik-1906","lenten-triodion-part-1","lenten-triodion-part-2","pentecostarion-choir-excerpts","hierarchical-service-instructions","nikolsky-liturgical-guide","russian-church-worship-10-20c","averky-taushev","book-13","book-14","book-17","book-18")
class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.links=[];self.ids=set();self.active=None;self.parts=[];self.nav=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        for k in ("id","name"):
            if a.get(k):self.ids.add(a[k])
        if tag=="nav":self.nav+=1
        if tag=="a" and a.get("href"):
            self.active=(a["href"],self.nav>0);self.parts=[]
    def handle_data(self,d):
        if self.active:self.parts.append(d)
    def handle_endtag(self,tag):
        if tag=="nav":self.nav=max(0,self.nav-1)
        if tag=="a" and self.active:
            href,nav=self.active; label=" ".join(" ".join(self.parts).split())
            self.links.append((href,label,nav));self.active=None
def get(url):
    with urlopen(Request(url,headers={"User-Agent":"BPDS-Book-Reader-Audit/1.0"}),timeout=30) as resp:
        assert resp.status==200 and resp.geturl().startswith(BASE),(url,resp.status,resp.geturl())
        content=resp.read(20_000_001)
        assert len(content)<=20_000_000,(url,"oversize")
        p=Links();p.feed(content.decode(resp.headers.get_content_charset() or "utf-8",errors="strict"))
        return p,{k:resp.headers.get(k,"") for k in ("Content-Type","X-Frame-Options","Content-Security-Policy","Access-Control-Allow-Origin")}
def candidate(slug):
    directory=BASE+"liturgics/"+slug+"/"; index=directory+"index.html"
    try:
        p,headers=get(index)
        choices=[]; seen=set()
        for href,label,nav in p.links:
            target=urljoin(index,href)
            if not target.startswith(directory) or not label or target in seen:continue
            u=urlsplit(target); path=u.path
            if u.query or not path.endswith((".html",".xhtml",".htm")):continue
            if target==index:continue
            if urldefrag(target)[0]==index and (not u.fragment or unquote(u.fragment) not in p.ids):continue
            if urldefrag(target)[0]!=index and not re.search(r"\.x?html?$",path):continue
            if re.match(r"^(назад|далее|впер[её]д|вернуться|скачать|предыдущ|следующ|к оглавлению|к содержанию)",label,re.I):continue
            seen.add(target);choices.append([target[len(directory):],label[:300],nav])
        # For single-file volumes, prefer the existing semantic table of contents.
        if any(c[2] and c[0].startswith("index.html#") for c in choices):
            choices=[c for c in choices if c[2]]
        sections=[[c[0],c[1]] for c in choices]
        return {"id":slug,"index":index,"headers":headers,"sections":sections}
    except Exception as e:
        return {"id":slug,"index":index,"error":str(e)}
def main():
    with cf.ThreadPoolExecutor(max_workers=5) as pool: rows=list(pool.map(candidate,SLUGS))
    for row in rows:
        print("BOOK_INVENTORY="+json.dumps(row,ensure_ascii=False,separators=(",",":")),flush=True)
    print("INVENTORY_SUMMARY="+json.dumps([{"id":r["id"],"sections":len(r.get("sections",[])),"headers":r.get("headers"),"error":r.get("error")} for r in rows],ensure_ascii=False),flush=True)
if __name__=="__main__":main()
