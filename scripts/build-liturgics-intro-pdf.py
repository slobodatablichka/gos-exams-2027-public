#!/usr/bin/env python3
"""Build the introduction PDF from the same source and original figures as the website."""
import argparse, hashlib
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
from weasyprint import HTML, CSS
import fitz

BASE='https://exams.logoscosmos.org/'
ASSETS='assets/images/liturgics/introduction/'
FIGURES=[
 ('annual.jpg',1280,827,'1090de07eabcae999d7ef409858dc0ed8b9bbb49bdd591d669557e4d6d5da571'),
 ('weekly.webp',960,720,'e9d8d32785fdd3b18695e08379ddc6b9ee98adb8be5064c0cc2dc16b915b50f0'),
 ('daily.webp',768,771,'6116d8cf53ecc75fae812ed8f446904bc7463082d51aac543c85eac55cf47244'),
 ('intersection.webp',640,496,'eb8a8e5ad521463c3117d868327100508822bb2ff96e36659c2218d3fa4912b5'),
 ('service-composition.png',1419,2048,'f60e36751fea7f29ab3a983f32ea2cd67ea7db1380896d126be702bfd1c52cc4')]
STYLE='''@page {size:A4; margin:16mm 18mm 17mm; @bottom-center {content:counter(page);font:10pt "DejaVu Sans";color:#62554a}} body {font:10.8pt/1.45 "DejaVu Serif",serif;color:#2b2926;} h1,h2 {color:#8e3025;line-height:1.24;break-after:avoid;} h1 {font-size:23pt;margin:0 0 7mm;border-bottom:1pt solid #8e3025;padding-bottom:4mm;} h2 {font-size:15.5pt;margin:6mm 0 2.5mm;} p {margin:0 0 3mm;orphans:3;widows:3;} .eyebrow {font:9pt "DejaVu Sans";letter-spacing:1pt;color:#776758;} figure {margin:4mm auto 5mm;break-inside:avoid;text-align:center;} figure a {display:block;} figure img {display:block;max-width:100%;width:auto;height:auto;max-height:155mm;margin:0 auto;} figcaption {font:9.4pt/1.35 "DejaVu Sans",sans-serif;color:#51483e;margin-top:2mm;text-align:left;} table {width:100%;border-collapse:collapse;font-size:9pt;margin-bottom:4mm;} th,td {border:.35pt solid #aca198;padding:1.2mm;text-align:left;overflow-wrap:anywhere;} tr {break-inside:avoid;} a {color:#7d2c22;text-decoration:none;}'''

def build(root,output,proof):
    body=(root/'_includes/liturgics-introduction.html').read_text(encoding='utf-8')
    soup=BeautifulSoup(body,'html.parser')
    images=soup.select('figure img'); assert len(images)==len(FIGURES)
    for im,(name,w,h,digest) in zip(images,FIGURES):
        path=root/ASSETS/name
        assert Path(im['src']).name==name
        assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
        with Image.open(path) as original: assert original.size==(w,h)
        im['src']=path.resolve().as_uri(); im.attrs.pop('loading',None)
    for a in soup.find_all('a'):
        href=a['href']; a['href']=BASE+href.removeprefix('../../../') if href.startswith('../../../') else href if href.startswith(('https://','http://','#')) else BASE+'subjects/liturgics/2027/'+href
    html='<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Введение в Литургику</title></head><body><header><p class="eyebrow">БОГОСЛУЖЕБНЫЙ ПРАКТИКУМ · БПДС</p><h1>Введение в Литургику</h1></header>'+str(soup)+'</body></html>'
    output.parent.mkdir(parents=True,exist_ok=True)
    HTML(string=html,base_url=str(root)).write_pdf(str(output),stylesheets=[CSS(string=STYLE)],optimize_images=True)
    with fitz.open(output) as pdf:
        dims=[]; text=[]
        if proof: proof.mkdir(parents=True,exist_ok=True)
        for i,page in enumerate(pdf):
            assert len(page.get_text().strip())>20,(i+1,'empty text page')
            text.append(page.get_text())
            for info in page.get_image_info():
                dims.append((info['width'],info['height']))
                assert page.rect.contains(fitz.Rect(info['bbox'])),(i+1,info['bbox'])
            if proof:page.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False).save(proof/f'page-{i+1:02d}.png')
        assert dims==[(w,h) for _,w,h,_ in FIGURES],dims
        assert 'Введение в Литургику' in text[0]
        print('PDF PASS:',len(pdf),'pages; five original pixel sizes and order; no image clipping;',output.stat().st_size,'bytes; SHA256',hashlib.sha256(output.read_bytes()).hexdigest())

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);parser.add_argument('--output',type=Path);parser.add_argument('--proof',type=Path);args=parser.parse_args()
    build(args.root,args.output or args.root/'subjects/liturgics/2027/pdf/introduction.pdf',args.proof)
