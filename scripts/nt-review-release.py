#!/usr/bin/env python3
"""Stage an address-only NT review release using the established document generators."""
import argparse, hashlib, importlib.util, json, re, subprocess, tempfile
from pathlib import Path
from reportlab import rl_config
from PIL import Image, ImageChops
from pypdf import PdfReader
import subject_pdf

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"subjects/nt/2027"
LEVELS=("l3","l2","l1")
FORM=re.compile(r"^\*\*Официальная формулировка:\*\*\s+(.+)$",re.M)
def module(filename):
    spec=importlib.util.spec_from_file_location(filename.replace("-","_").replace(".py",""),ROOT/"scripts"/filename)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--question",type=int,nargs="+",required=True)
    parser.add_argument("--source-revision",required=True)
    parser.add_argument("--base",required=True)
    args=parser.parse_args()
    questions=sorted(set(args.question))
    assert questions and all(1<=q<=25 for q in questions)
    assert re.fullmatch(r"[a-f0-9]{40}",args.source_revision)
    assert re.fullmatch(r"[a-f0-9]{40}",args.base)
    manifest_path=BASE/"pdf-manifest.json"
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    byfile={e["file"]:e for e in manifest["pdfs"]}
    assert len(byfile)==79
    for name,e in byfile.items():
        data=(BASE/name).read_bytes()
        assert len(data)==e["bytes"] and hashlib.sha256(data).hexdigest()==e["sha256"],name
    nt=module("build-nt-2027.py")
    combined=module("build-combined-subject-pdfs-2027.py")
    docx=module("build-subject-docx-2027.py")
    rl_config.invariant=1
    sections=[dict(id=id,title=title,official_numbers=list(nums)) for id,title,nums in nt.GROUPS]
    rows=[]
    changed=set()
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        for n in range(1,26):
            forms=set()
            for level in LEVELS:
                name=f"q{n:02d}-{level}.md"
                f=BASE/name
                raw=f.read_text(encoding="utf-8")
                prior=subprocess.check_output(["git","show",args.base+":subjects/nt/2027/"+name],cwd=ROOT).decode()
                assert n in questions or raw==prior,name
                match=FORM.search(raw);old=FORM.search(prior)
                assert match and old and match.group(1).strip()==old.group(1).strip(),name
                forms.add(match.group(1).strip())
                start=re.search(r"(?m)^# ",raw)
                assert start,name
                target=tmp/"materials/nt"/level/f"q{n:02d}.md"
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_text(raw[start.start():],encoding="utf-8")
            assert len(forms)==1,n
            rows.append(dict(official_number=n,canonical_question=n,topic_id=f"nt-2027-q{n:02d}",section_id=next(id for id,_,nums in nt.GROUPS if n in nums),official_question=next(iter(forms)),quality="approved",source_folder="nt",source_file=f"q{n:02d}.md"))
        model=dict(title="Священное Писание Нового Завета — экзамен 2027",sections=sections,topics=rows)
        staging_sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        for level in LEVELS:
            for q in questions:
                name=f"pdf/q{q:02d}-{level}.pdf"
                path=BASE/name
                subject_pdf.build_pdf(path,model,[rows[q-1]],tmp,"nt",level,source_ref=args.source_revision)
                byfile[name]=dict(file=name,**subject_pdf.check_pdf(path),source_revision=args.source_revision)
                changed.add(name)
            name=f"pdf/{level}.pdf"
            path=BASE/name
            subject_pdf.build_pdf(path,model,rows,tmp,"nt",level,source_ref=staging_sha,include_index=True)
            byfile[name]=dict(file=name,**subject_pdf.check_pdf(path,full=True,expected_numbers=range(1,26)),source_revision=staging_sha)
            changed.add(name)
        entry=combined.complete_pdf(BASE,False)
        byfile[entry["file"]]=dict(entry,source_revision=staging_sha)
        changed.add(entry["file"])
    # Preserve the fixed official FOS baseline key; distinguish current manuscript revisions.
    manifest["pdfs"]=[byfile[e["file"]] for e in manifest["pdfs"]]
    for q in questions:
        manifest.setdefault("question_revisions",{})[str(q)]=args.source_revision
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    docx.build_one(ROOT,"nt")
    docx.build_one(ROOT,"nt",check=True)
    # Verify all 72 other per-question PDF byte hashes and all newly generated files.
    for name,e in byfile.items():
        data=(BASE/name).read_bytes()
        assert len(data)==e["bytes"] and hashlib.sha256(data).hexdigest()==e["sha256"],name
    # Compare answer body text in each individual PDF against unique terms and
    # ensure the same revised paragraphs occur in the corresponding collection.
    anchors={
        15:{"l3":["Тивериадское море","Само явление Петру подробно не описано","длинное окончание","Тело духовное"],
            "l2":["Сам момент Воскресения не описан","153 рыбы","Точный порядок галилейских встреч неизвестен","Духовное тело"],
            "l1":["момент Воскресения не описан","153 рыбы","список неполон","духовное тело не бесплотно"]},
        16:{"l3":["Облако как библейский образ присутствия Бога","Мужи Израильские","Православный ответ на учение об обязательном знамении","κοινωνία"],
            "l2":["облако на Синае","Мужи братия","не все говорят языками","Крещении и Миропомазании"],
            "l1":["скиния","Пс. 131:11","без истолкователя молчать","Крещение и Миропомазание"]}
    }
    def normalized(t):return re.sub(r"\s+"," ",t).strip()
    proof=ROOT/"nt-review-proofs"
    proof.mkdir(exist_ok=True)
    for q in questions:
        for level in LEVELS:
            indiv=BASE/f"pdf/q{q:02d}-{level}.pdf"
            texts=[normalized("\n".join(p.extract_text() or "" for p in PdfReader(file).pages)) for file in (indiv,BASE/f"pdf/{level}.pdf")]
            for token in anchors[q][level]:
                assert all(token in t for t in texts),(q,level,token)
            assert not any("\ufffd" in t for t in texts),(q,level,"encoding")
            stem=f"q{q:02d}-{level}"
            subprocess.run(["pdftoppm","-r","110","-png",str(indiv),str(proof/stem)],check=True)
            for f in sorted(proof.glob(stem+"-*.png")):
                with Image.open(f) as im:
                    rgb=im.convert("RGB")
                    bbox=ImageChops.difference(rgb,Image.new("RGB",rgb.size,"white")).getbbox()
                    assert bbox and bbox[2]-bbox[0]>100 and bbox[3]-bbox[1]>75,f
                    assert min(bbox[0]/im.width,bbox[1]/im.height,1-bbox[2]/im.width,1-bbox[3]/im.height)>0.01,(f,bbox)
                    print("PASS RENDER",f.name,im.size,bbox)
    from zipfile import ZipFile
    from lxml import etree
    with ZipFile(BASE/"docx"/docx.FILENAMES["nt"]) as z:
        assert z.testzip() is None
        doc=etree.fromstring(z.read("word/document.xml"))
        ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        txt=" ".join(doc.xpath("//w:t/text()",namespaces=ns))
        for q in questions:
            for level in LEVELS:
                for token in anchors[q][level]:
                    assert token in normalized(txt),(q,level,token,"docx")
    allowed={"subjects/nt/2027/"+s for s in changed}|{"subjects/nt/2027/pdf-manifest.json","subjects/nt/2027/docx/"+docx.FILENAMES["nt"]}
    actual=set(subprocess.check_output(["git","-c","core.quotepath=false","diff","--name-only"],cwd=ROOT,text=True).splitlines())
    assert actual==allowed,(actual,allowed)
    print(f"PASS: {3*len(questions)} individual PDFs, 3 level collections, combined PDF, DOCX; {75-3*len(questions)} other individual PDF hashes unchanged")
if __name__=="__main__":main()
