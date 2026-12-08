#!/usr/bin/env python3
"""Read-only HEAD checks of every advertised Kern section, including known missing files."""
import concurrent.futures as cf
import json,time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urljoin,urldefrag
from urllib.error import HTTPError,URLError
book=next(b for b in json.loads(Path("assets/library/liturgics-books.json").read_text(encoding="utf-8"))["books"] if b["id"]=="book-18")
paths=list(dict.fromkeys(urldefrag(urljoin(book["index"],s[0]))[0] for s in book["sections"]))
def check(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url,method="HEAD",headers={"User-Agent":"BPDS-Kern-link-audit"}),timeout=15) as resp:
                return [url,resp.status]
        except HTTPError as exc:
            if exc.code in (404,410):return [url,exc.code]
            if exc.code==405:
                try:
                    with urlopen(Request(url,headers={"Range":"bytes=0-2047","User-Agent":"BPDS-Kern-link-audit"}),timeout=15) as resp:return [url,resp.status]
                except HTTPError as error:
                    if error.code in (404,410):return [url,error.code]
                except (URLError,TimeoutError,OSError):pass
            elif exc.code not in (429,500,502,503,504):return [url,exc.code]
        except (URLError,TimeoutError,OSError):pass
        time.sleep(1+attempt)
    return [url,None]
with cf.ThreadPoolExecutor(max_workers=8) as pool:
    rows=list(pool.map(check,paths))
print("KERN_LINK_RESULTS="+json.dumps([[u.rsplit("/",1)[1],s] for u,s in rows],separators=(",",":")),flush=True)
print("KERN_SUMMARY="+json.dumps({str(s):sum(x[1]==s for x in rows) for s in set(x[1] for x in rows)}),flush=True)
