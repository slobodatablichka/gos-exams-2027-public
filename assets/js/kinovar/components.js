(()=>{"use strict";
const A=window.KinovarArchitecture, art=window.KinovarOrnaments;
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function url(s){if(typeof s!=="string"||!s.trim()||/[\\\u0000-\u0020]/.test(s)||/^[\s\u0000-\u001f]*\/\//.test(s)||/^[\s\u0000-\u001f]*[a-z][a-z0-9+.-]*:/i.test(s)&&!/^https?:\/\//i.test(s))throw Error("Invalid link");return esc(s);}
function ornament(code,base="../../../"){if(!code)return "";const x=art.find(a=>a.code===code);if(!x)throw Error("Unknown ornament "+code);const cls={large:"hero",small:"hero",lines:"orn-line",endings:"orn-end",icons:"pen"}[x.kind];const id=x.kind+"-"+x.code.slice(-2);return '<img class="'+cls+'" data-ornament="'+id+'" src="'+url(base+x.path)+'" style="--orn-width:'+x.width+'px" alt="">';}
function link(item,cls=""){return '<a class="'+esc(cls)+'" href="'+url(item.href)+'"'+(item.active?' aria-current="page"':"")+'>'+esc(item.label)+'</a>';}
function navigation(items,label){return '<nav class="nav" aria-label="'+esc(label)+'">'+items.map(x=>link(x)).join("")+'</nav>';}
function levels(items,active){return '<nav class="levels" aria-label="Уровни ответа">'+items.map(x=>link({...x,active:x.label===active},"control")).join("")+'</nav>';}
function heading(p,k,base){return ornament(k.hero,base)+'<p class="section-name">'+esc(k.title)+'</p>'+(k.level?'<p class="fos-number">Вопрос '+p.number+'</p><h1 class="fos-title">'+esc(p.question)+'</h1>':p.heading?'<h1>'+esc(p.heading)+'</h1>':"");}
function paragraph(text,drop=false){const first=String(text).match(/\p{L}/u)?.[0]?.toUpperCase();return '<p'+(drop?' class="drop-start'+(["Э","Я"].includes(first)?" reserve":"")+'"':"")+'>'+esc(text)+'</p>';}
function content(blocks,k,base){
 let seenSection=false,seenCatalog=false,firstNarrative=true,closed=false;
 const out=[];let previousBoundary=false;
 for(const b of blocks){
  if(b.kind==="sources"||b.kind==="additional"){
   if(k.ending&&!closed){out.push(ornament(k.ending,base));closed=true;previousBoundary=true;}
   else if(!previousBoundary)out.push(ornament(A.boundary(b.kind),base));
   out.push('<h2>'+esc(b.title)+'</h2>'+b.items.map(x=>'<p>'+link(x)+'</p>').join(""));previousBoundary=false;continue;
  }
  if(closed)throw Error("Main content after ending");
  if(b.kind==="question"){if(!Number.isInteger(b.number)||b.number<1||b.number>25)throw Error("Invalid question number");out.push('<div class="question-row"><p class="fos-number">Вопрос '+b.number+'</p>'+paragraph(b.text)+'</div>');continue;}
  if(b.kind==="paragraph"){out.push(paragraph(b.text,k.narrative&&firstNarrative&&b.narrative!==false));if(b.narrative!==false)firstNarrative=false;continue;}
  if(b.kind==="section"||b.kind==="catalog"){const first=b.kind==="section"?!seenSection:!seenCatalog;out.push(ornament(A.boundary(b.kind,{first,work:["trainer","guided"].includes(k.family)}),base));if(b.kind==="section")seenSection=true;else seenCatalog=true;out.push('<h2>'+esc(b.title)+'</h2>');continue;}
  if(b.kind==="practice"||b.kind==="solution"){out.push(ornament(out.some(Boolean)?A.boundary(b.kind,{work:["trainer","guided"].includes(k.family)}):null,base),'<h2>'+esc(b.title)+'</h2>');continue;}
  if(b.kind==="subheading"){out.push('<h3>'+esc(b.title)+'</h3>');continue;}
  if(b.kind==="list"){const tag=b.ordered?"ol":"ul";out.push('<'+tag+'>'+b.items.map(x=>'<li>'+esc(x)+'</li>').join("")+'</'+tag+'>');continue;}
  if(b.kind==="links"){out.push('<div class="actions">'+b.items.map(x=>link(x,"control")).join("")+'</div>');continue;}
  if(b.kind==="quote"){out.push('<blockquote>'+esc(b.text)+(b.source?'<cite>'+esc(b.source)+'</cite>':"")+'</blockquote>');continue;}
  if(b.kind==="notice"){out.push('<aside class="notice"><strong>'+esc(b.title)+'</strong>'+paragraph(b.text)+'</aside>');continue;}
  if(b.kind==="table"){out.push('<div class="content-scroll" tabindex="0" aria-label="Таблица"><table'+(b.wide?' class="wide"':"")+'><thead><tr>'+b.headers.map(x=>'<th scope="col">'+esc(x)+'</th>').join("")+'</tr></thead><tbody>'+b.rows.map(row=>'<tr>'+row.map(x=>'<td>'+esc(x)+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>');continue;}
  if(b.kind==="slot"){out.push('<div data-kinovar-slot="'+esc(b.name)+'"></div>');continue;}
  throw Error("Unknown semantic block: "+b.kind);
 }
 if(k.ending&&!closed)out.push(ornament(k.ending,base));
 return '<div class="kinovar-content'+(k.narrative?" narrative":"")+'">'+out.join("")+'</div>';
}
function render(p,base="../../../"){
 const k=A.policy(p), blocks=p.blocks||[];
 const nav=p.navigation||[];
 return '<a class="skip" href="#kinovar-main">К содержанию</a><main id="kinovar-main" class="'+(k.wide?"wide":"")+'"><header><p class="site-name">Госэкзамены — 2027</p>'+navigation(nav,"Главная навигация")+heading(p,k,base)+'</header>'+(k.level&&p.levelLinks?levels(p.levelLinks,k.level):"")+(p.actions?'<div class="actions">'+p.actions.map(x=>link(x,"control")).join("")+'</div>':"")+(k.review?'<div class="actions"><button type="button" data-review-open>'+ornament("П-01",base)+'Рецензирование</button></div>':"")+content(blocks,k,base)+(p.footer?navigation(p.footer,"Связанные страницы"):"")+'</main>';
}
window.KinovarComponents=Object.freeze({render,ornament,paragraph,content,link,levels,navigation});
})();