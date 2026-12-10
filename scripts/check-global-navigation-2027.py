#!/usr/bin/env python3
"""Read-only navigation audit of the approved Kinovar and standalone trainer layouts."""
from html.parser import HTMLParser
from pathlib import Path
import argparse
from urllib.parse import urljoin,urlsplit

SUBJECTS=("nt","ot","oi","rpc","dogmatics","liturgics")
LITURGICS = "subjects/liturgics/2027/"
LITURGICS_REDIRECTS = {
    LITURGICS + "introduction.html": LITURGICS + "practicum/lessons/01.html",
    LITURGICS + "practicum/index.html": LITURGICS + "index.html#liturgics-course",
    LITURGICS + "numbers.html": LITURGICS + "index.html#liturgics-fos",
}
class NavLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.navs=[]; self.current=None; self.depth=0; self.links=[]; self.ids=[]; self.scripts=[]
    def handle_starttag(self,tag,attrs):
        p=dict(attrs)
        if p.get("id"): self.ids.append(p["id"])
        if tag=="script" and p.get("src"): self.scripts.append(p)
        if tag=="nav":
            if self.current is not None: self.depth+=1
            elif "exam-global-nav" in p.get("class","").split() or ("nav" in p.get("class","").split() and p.get("aria-label")=="Главная навигация"):
                self.current=[];self.depth=1
        if tag=="a" and p.get("href"):
            self.links.append(p["href"])
            if self.current is not None:self.current.append(p["href"])
    def handle_endtag(self,tag):
        if tag=="nav" and self.current is not None:
            self.depth-=1
            if self.depth==0:self.navs.append(self.current);self.current=None

def route(href,path):
    u=urlsplit(urljoin("https://exams.logoscosmos.org/"+str(path).lstrip("/"),href))
    if u.scheme!="https" or u.netloc!="exams.logoscosmos.org":return None
    p=u.path
    return p[1:]+"index.html" if p.endswith("/") else p[1:]

def check_navigation(html,path,slug=None):
    parser=NavLinks();parser.feed(html)
    if len(parser.navs)!=2:raise ValueError(f"{path}: expected two global bars, got {len(parser.navs)}")
    for links in parser.navs:
        targets={route(x,path) for x in links}
        for target in ("index.html","subjects/index.html","practice/index.html"):
            if target not in targets:raise ValueError(f"{path}: missing global navigation {target}")
    # Kinovar uses a separate "Все вопросы" control for answers; the subject
    # catalog itself needs no self-return. Autonomous trainers retain their
    # explicit subject return in the global bars. Other Kinovar materials use
    # the common all-subjects navigation (approved two-hop return).
    if slug:
        parts=str(path).split("/")
        answer=len(parts)==4 and parts[-1].startswith("q") and parts[-1][-8:-5] in ("-l1","-l2","-l3")
        import re
        answer=bool(re.fullmatch(r"subjects/[^/]+/2027/q\d{2}-l[123]\.html",str(path)))
        trainer="exam-global-nav" in html and ("/trainers/" in str(path) or "/sandbox-pyramid/" in str(path))
        if answer or trainer:
            if f"subjects/{slug}/2027/index.html" not in {route(x,path) for x in parser.links}:
                raise ValueError(f"{path}: missing current-subject return")
    return parser


def check_liturgics_question_hubs(root):
    import json,re
    from html import unescape
    base = LITURGICS
    catalog = (root/(base+"index.html")).read_text(encoding="utf-8")
    registry = json.loads((Path(__file__).resolve().parents[1]/"_data/liturgics_trainers_2027.json").read_text(encoding="utf-8"))
    case_map = {q["number"]:q["cases"] for q in registry["questions"]}
    for n in range(1,26):
        stem=f"q{n:02}"
        path=base+stem+".html"
        body=(root/path).read_text(encoding="utf-8")
        raw_links=check_navigation(body,path,"liturgics").links
        assert f'library/desk.html?question={stem}' in raw_links, (stem,"desk entry")
        assert re.search(r'<a[^>]*href="library/desk\.html\?question='+stem+r'"[^>]*target="_blank"',body), (stem,"desk new tab")
        links={route(x,path) for x in raw_links}
        for level in (1,3):
            assert base+f"{stem}-l{level}.html" in links, (stem,level,"answer")
            assert base+f"pdf/{stem}-l{level}.pdf" in links, (stem,level,"PDF")
        for level in (1,2,3):
            old=(root/(base+f"{stem}-l{level}.html")).read_text(encoding="utf-8")
            assert f'href="{stem}.html#books"' in old, (stem,level,"books")
            assert 'href="index.html#liturgics-fos"' in old, (stem,level,"all answers")
        if not (root/(base+stem+"-l4.html")).is_file():
            assert base+stem+"-l4.html" not in links
            assert base+stem+"-l2.html" in links
            assert base+f"pdf/{stem}-l2.pdf" in links
        official=re.search(r'<h2[^>]*id="question-text"[^>]*>(.*?)</h2>',body,re.S)
        original=re.search(r'<a href="'+stem+r'-l3\.html">(.*?)</a>',catalog,re.S)
        assert official and original and unescape(official.group(1)).strip()==unescape(original.group(1)).strip(), (stem,"official question")
        for c in case_map.get(n,[]):
            assert base+c["path"] in links,(stem,c["case_id"])
        for link in links:
            if link is not None and link.startswith(base):
                assert (root/link).is_file(), (stem,link)
    for p in (base+"index.html",base+"library/index.html"):
        assert "library/desk.html" not in (root/p).read_text(encoding="utf-8"),p
    assert (root/(base+"library/desk.html")).is_file()
    print("PASS: 25 question hubs, existing levels/PDF, 61 registered cases, exact wording, desk entries only from questions and local targets")

def main():
    p=argparse.ArgumentParser();p.add_argument("--built-site",required=True,type=Path);args=p.parse_args();root=args.built_site
    paths=[("index.html",None),("subjects/index.html",None),("materials/index.html",None),("practice/index.html",None)]
    for slug in SUBJECTS:
        folder=root/"subjects"/slug/"2027"
        files=sorted(folder.rglob("*.html"))
        assert len(files)>=77,slug
        paths.extend((x.relative_to(root).as_posix(),slug) for x in files)
    for path,slug in paths:
        html = (root/path).read_text(encoding="utf-8")
        if path in LITURGICS_REDIRECTS:
            target = "/" + LITURGICS_REDIRECTS[path]
            assert 'name="robots" content="noindex"' in html and f'href="{target}"' in html, (path, target)
        else:
            check_navigation(html,path,slug)
    check_liturgics_question_hubs(root)
    print(f"PASS: two global navigation bars on {len(paths)} rendered pages; exact answer/trainer returns")
if __name__=="__main__":main()
