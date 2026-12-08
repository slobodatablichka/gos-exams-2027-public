/* One independent read-only window for an existing library edition. */
(function(){
"use strict";
const ORIGIN="https://library.logoscosmos.org", BASE="/bpds/gos-exams-2027/";
const make=(tag,cls,text)=>{const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el;};
function sourceURL(book,section){
  const index=new URL(book.index);
  if(index.origin!==ORIGIN||!index.pathname.startsWith(BASE)||!index.pathname.endsWith("/index.html"))throw Error("Invalid edition");
  const directory=new URL(".",index), target=new URL(section,index);
  if(target.origin!==ORIGIN||!target.pathname.startsWith(directory.pathname)||target.search||!(/\.x?html?$/.test(target.pathname)))throw Error("Invalid section");
  return target.href;
}
// Exact links are catalogued section addresses or explicitly verified subaddresses.
function resolveAddress(book,address){
 if(typeof address!=="string")return null;
 const sections=[["index.html","Оглавление издания"],...book.sections.filter(s=>s[0]!=="index.html")];
 let i=sections.findIndex(s=>s[0]===address);
 if(i>=0){sourceURL(book,address);return {index:i,address};}
 if(!Array.isArray(book.anchors)||!book.anchors.includes(address))return null;
 const hash=address.lastIndexOf("#");if(hash<1||!/^#[A-Za-z0-9_.:-]+$/.test(address.slice(hash)))return null;
 i=sections.findIndex(s=>s[0]===address.slice(0,hash));
 if(i<0)return null;
 sourceURL(book,address);return {index:i,address};
}
function create(root,options){
  const book=options.book;
  if(!book||!Array.isArray(book.sections)||!book.sections.length)throw Error("No edition sections");
  const sections=[["index.html","Оглавление издания"],...book.sections.filter(s=>s[0]!=="index.html")];
  const shell=make("section","library-book-window");
  const header=make("header","library-book-heading");const heading=make("h2","library-book-title",book.title);header.append(heading);
  if(book.note)header.append(make("p","library-book-note",book.note));
  const tools=make("div","library-book-tools");
  const prev=make("button","quiet-button","← Предыдущий раздел"), next=make("button","quiet-button","Следующий раздел →");
  prev.type=next.type="button";
  const direct=make("a","quiet-button","Открыть в библиотеке");direct.target="_blank";direct.rel="noopener noreferrer";tools.append(prev,next,direct);header.append(tools);
  const body=make("div","library-book-body"), toc=make("details","library-book-toc");toc.open=!window.matchMedia("(max-width: 700px)").matches;
  const summary=make("summary",null,"Оглавление");toc.append(summary);
  const filter=make("input","library-book-filter");filter.type="search";filter.placeholder="Найти в оглавлении";filter.setAttribute("aria-label","Найти в оглавлении");toc.append(filter);
  const list=make("ol","library-book-sections"), empty=make("p","library-book-empty","Разделы не найдены");empty.hidden=true;
  const reading=make("div","library-book-reading"), sectionTitle=make("h3","library-book-section-title");
  const frame=make("iframe","library-book-frame");frame.title=book.title;frame.setAttribute("sandbox","allow-same-origin");frame.referrerPolicy="no-referrer";
  const help=make('p','library-book-note','Если текст не открылся, воспользуйтесь ссылкой «Открыть в библиотеке».');reading.append(sectionTitle,frame,help);toc.append(list,empty);body.append(toc,reading);shell.append(header,body);root.replaceChildren(shell);
  let current=0,currentAddress="index.html";const controls=sections.map((entry,i)=>{
    const row=make("li"), button=make("button","library-book-section",entry[1]);button.type="button";button.addEventListener("click",()=>choose(i,true));row.append(button);list.append(row);return {row,button,label:entry[1].toLocaleLowerCase("ru")};
  });
  function choose(i,notify,address=sections[i]?.[0]){
    if(i<0||i>=sections.length)return;
    const entry=sections[i],url=sourceURL(book,address);current=i;currentAddress=address;
    sectionTitle.textContent=entry[1];frame.src=url;direct.href=url;
    prev.disabled=i===0;next.disabled=i===sections.length-1;
    controls.forEach((v,n)=>{if(n===i)v.button.setAttribute("aria-current","true");else v.button.removeAttribute("aria-current");});
    if(notify){if(window.matchMedia("(max-width: 700px)").matches)toc.open=false;options.onNavigate?.(book.id,currentAddress);}
  }
  prev.addEventListener("click",()=>choose(current-1,true));next.addEventListener("click",()=>choose(current+1,true));
  filter.addEventListener("input",()=>{const needle=filter.value.trim().toLocaleLowerCase("ru");let found=0;for(const item of controls){const visible=item.label.includes(needle);item.row.hidden=!visible;if(visible)found++;}empty.hidden=found>0;});
  const exact=resolveAddress(book,options.section);
  let start=exact?.index??sections.findIndex((s,i)=>i>0&&!/^(contents|оглавление|содержание)$/i.test(s[1]));
  choose(Math.max(0,start),false,exact?.address??sections[Math.max(0,start)][0]);
  return Object.freeze({getSelection:()=>({book:book.id,section:currentAddress}),navigate(section){const target=resolveAddress(book,section);if(!target)return false;choose(target.index,true,target.address);return true;},destroy(){root.replaceChildren();}});
}
window.BPDSBookReader=Object.freeze({create,sourceURL,resolveAddress});
async function boot(){
 const host=document.querySelector("[data-bpds-library]");
 if(!host)return;
 const shelf=host.querySelector("[data-book-shelf]"),view=host.querySelector("[data-book-view]"),status=host.querySelector("[data-book-status]"),returnLink=host.querySelector("[data-book-return]");
 const url=new URL(location.href), params=url.searchParams;
 try{
  const response=await fetch(host.dataset.manifest,{credentials:"same-origin"});if(!response.ok)throw Error("manifest unavailable");
  const manifest=await response.json();if(manifest.schema!==1||!Array.isArray(manifest.books))throw Error("invalid manifest");
  const books=manifest.books;window.BPDSBookCatalog=books;
  const makeAddress=(id,section)=>{const address=new URL(location.href);address.search="";address.hash="";if(id){address.searchParams.set("book",id);if(section)address.searchParams.set("section",section);}return address;};
  for(const [group,title] of [["service","Богослужебные книги"],["study","Учебные пособия и исследования"]]){
    const block=make("section","library-shelf-group");block.append(make("h2",null,title));
    const list=make("ul","library-shelf-list");
    for(const book of books.filter(b=>b.group===group)){
      const row=make("li"),link=make("a","quiet-button quiet-material",book.title);
      link.href=makeAddress(book.id).href;row.append(link);if(book.note)row.append(make("p","library-book-note",book.note));list.append(row);
    }
    block.append(list);shelf.append(block);
  }
  status.hidden=true;
  const chosen=books.find(b=>b.id===params.get("book"));
  if(chosen){
    shelf.hidden=true;returnLink.hidden=false;host.closest('main')?.classList.add('wide');
    const reader=create(view,{book:chosen,section:params.get("section"),onNavigate:(id,section)=>history.replaceState(null,"",makeAddress(id,section))});
    const selected=reader.getSelection();history.replaceState(null,"",makeAddress(selected.book,selected.section));
  }else if(params.has("book")){status.hidden=false;status.textContent="Выберите книгу из каталога.";}
 }catch(e){status.hidden=false;status.textContent="Каталог временно недоступен. Откройте книгу непосредственно в библиотеке.";}
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",boot,{once:true});else boot();
})();
