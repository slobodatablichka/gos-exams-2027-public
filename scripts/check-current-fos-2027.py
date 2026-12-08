#!/usr/bin/env python3
"""Read-only audit of current, canonical Kinovar question lists and approved PDF bytes."""
import argparse,hashlib,json,re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
SUBJECTS=("nt","ot","oi","rpc","dogmatics","liturgics")
class Questions(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.rows=[];self.current=None;self.links=[]
    def handle_starttag(self,tag,attrs):
        p=dict(attrs)
        if tag=="section" and "quiet-question" in p.get("class","").split():
            assert self.current is None,"nested question";self.current=[p.get("id"),[]];self.rows.append(self.current)
        if tag=="a" and "href" in p:
            self.links.append(p["href"])
            if self.current is not None:self.current[1].append(p["href"])
    def handle_endtag(self,tag):
        if tag=="section" and self.current is not None:self.current=None
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",default=Path("."),type=Path);a=p.parse_args();root=a.root
    config=(root/"_config.yml").read_text(encoding="utf-8")
    for x in ("sessions","schedule.md","assignments.md"):assert f"  - {x}\n" in config,x
    for slug in SUBJECTS:
        folder=root/"subjects"/slug/"2027";index=folder/"index.md";alias=folder/"numbers.md"
        text=index.read_text(encoding="utf-8");q=Questions();q.feed(text)
        assert [x[0] for x in q.rows]==[f"q{n:02}" for n in range(1,26)],str(index)
        for n,(ident,links) in enumerate(q.rows,1):
            required={f"q{n:02}-l{l}.html" for l in (1,2,3)}
            if slug == "liturgics":
                assert f"q{n:02}.html" in links, (slug,ident,"question hub")
                assert f'{{% include liturgics-materials.html stem="q{n:02}" mode="catalog" %}}' in text, (slug,ident,"shared levels")
                assert f'{{% include liturgics-materials.html stem="q{n:02}" mode="downloads" %}}' in text, (slug,ident,"shared PDF")
                assert (folder/f"q{n:02}.md").is_file()
            else:
                assert required<=set(links),f"{slug} {ident}: missing levels"
            for l in (1,2,3):assert (folder/f"q{n:02}-l{l}.md").is_file()
        aliastext=alias.read_text(encoding="utf-8")
        assert "quiet-question" not in aliastext and not re.search(r"\*\*\[№\d+\.",aliastext) and re.search(r"\]\(index\.html\)",aliastext),str(alias)
        # Keep the no-archive-link requirement for markdown and HTML, not a
        # formatting rewrite of the approved text.
        for f in folder.rglob("*.md"):
            body=f.read_text(encoding="utf-8");parser=Questions();parser.feed(body)
            links=parser.links+re.findall(r"\]\(([^)\n]+)\)",body)
            for link in links:
                path=urlsplit(link).path
                assert not re.search(r"(?:^|/)sessions/\d{2}/",path),(f,link)
                assert not re.search(r"(?:^|/)subjects/(?:nt|ot|oi|rpc|dogmatics|liturgics)/(?:index|numbers)\.html|(?:^|/)subjects/(?:nt|ot|oi|rpc|dogmatics|liturgics)/pdf/",path),(f,link)
                if f.parent==folder:assert path!="../index.html",(f,link)
        manifest=json.loads((folder/"pdf-manifest.json").read_text(encoding="utf-8"))
        assert manifest["source_sha"]=="77a84e19e0fa2c3eb500c99bd85f3cf4e598e29b",slug
        expected={f"pdf/q{n:02}-l{l}.pdf" for n in range(1,26) for l in (1,2,3)}|{"pdf/l1.pdf","pdf/l2.pdf","pdf/l3.pdf","pdf/full-l3-l2-l1.pdf"}
        assert len(manifest["pdfs"])==79 and {x["file"] for x in manifest["pdfs"]}==expected,slug
        for row in manifest["pdfs"]:
            b=(folder/row["file"]).read_bytes()
            assert b.startswith(b"%PDF-") and len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"],(slug,row["file"])
        assert text.count("pdf/full-l3-l2-l1.pdf")==1,slug
        for x in ("index.md","numbers.md","pdf-manifest.json","pdf"):assert f"  - subjects/{slug}/{x}\n" in config,(slug,x)
    print("PASS: 150 canonical questions, 450 level sources, 474 exact approved PDF bytes and 6 manifests; archive excluded")
if __name__=="__main__":main()
