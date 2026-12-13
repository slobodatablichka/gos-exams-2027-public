/* ZRP-04: independent instances of the existing BPDSBookReader. */
(function(){
"use strict";
const make=(tag,cls,text)=>{const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el;};
const lessonBooks={
 "lesson-02":[["lenten-triodion-part-1","index_split_052.xhtml"],["sluzhebnik-1901","index_split_010.xhtml"]],
 "lesson-06":[["sluzhebnik-1901","index_split_004.xhtml"],["sluzhebnik-1901","index_split_009.xhtml"]],
 "lesson-05":[["sluzhebnik-1901","index_split_003.xhtml"],["sluzhebnik-1901","index_split_004.xhtml"]],
 "lesson-04":[["horologion","index_split_010.xhtml"],["lenten-triodion-part-1","index_split_051.xhtml"]],
 "lesson-03":[["oktoechos","index_split_026.xhtml"],["june-menaion","index_split_035.xhtml"]]
};
async function boot(host){
 const status=host.querySelector("[data-desk-status]"),back=host.querySelector("[data-desk-return]");
 const params=new URL(location.href).searchParams;
 const question=params.get("question");
 const deskIndex=Array.from(document.querySelectorAll("[data-liturgics-desk]")).indexOf(host);
 const scope=deskIndex>0?"d"+deskIndex+"-":"";
 const preset=lessonBooks[host.dataset.deskPreset];
 const fromIntroduction=question===null&&params.get("from")==="introduction";
 if(!preset&&!fromIntroduction&&!/^q(?:0[1-9]|1[0-9]|2[0-5])$/.test(question||"")){
  status.textContent="Откройте рабочий стол со страницы экзаменационного вопроса.";
  return;
 }
 if(fromIntroduction&&back){
  back.href="../practicum/lessons/01.html#books";
  back.textContent="К книгам занятия 1";
 }else if(back){
  back.href="../"+question+".html";
  back.textContent="К вопросу №"+Number(question.slice(1));
 }
 if(!preset)host.closest("main")?.classList.add("wide");
 const controls=host.querySelector("[data-desk-controls]"),select=host.querySelector("[data-desk-book]"),add=host.querySelector("[data-desk-add]");
 const grid=host.querySelector("[data-desk-windows]"),tabs=host.querySelector("[data-desk-tabs]"),empty=host.querySelector("[data-desk-empty]");
 const mobile=matchMedia("(max-width: 700px)");
 let books=[],windows=[],serial=0,active=null;
 const colButtons=[...host.querySelectorAll("[data-cols]")];
 function setColumns(value){grid.dataset.columns=String(value);for(const button of colButtons)button.setAttribute("aria-pressed",String(button.dataset.cols===String(value)));}
 for(const button of colButtons)button.addEventListener("click",()=>setColumns(button.dataset.cols));
 function refresh(){
  empty.hidden=windows.length>0;
  for(const w of windows){
   const selected=w.id===active;
   w.tab.setAttribute("aria-selected",String(selected));w.tab.tabIndex=selected?0:-1;
   // Hide only the other mobile panels. Never recreate the reader/iframe.
   w.panel.hidden=mobile.matches&&!selected;
   w.panel.setAttribute("role",mobile.matches?"tabpanel":"region");
   w.panel.setAttribute("aria-labelledby",mobile.matches?w.tab.id:w.titleId);
  }
  tabs.hidden=!mobile.matches||windows.length===0;
 }
 function activate(id,focus=false){if(!windows.some(w=>w.id===id))return;active=id;refresh();if(focus)windows.find(w=>w.id===id).tab.focus();}
 function close(id){
  const i=windows.findIndex(w=>w.id===id);if(i<0)return;
  const w=windows[i];w.reader.destroy();w.panel.remove();w.tab.remove();windows.splice(i,1);
  if(active===id)active=windows[Math.min(i,windows.length-1)]?.id??null;
  refresh();
  if(mobile.matches&&active!==null)windows.find(v=>v.id===active).tab.focus();else add.focus();
 }
 function open(book,section="index.html"){
  if(!window.BPDSBookReader.resolveAddress(book,section))return;
  const id=++serial;
  const panel=make("section","desk-panel");panel.id="desk-panel-"+scope+id;panel.dataset.window=String(id);panel.dataset.book=book.id;
  const titleId="desk-title-"+scope+id;
  const top=make("div","desk-panel-top"),label=make("span","desk-panel-label",book.title+" · "+id);label.id=titleId;
  const remove=make("button","quiet-button desk-close","Закрыть");remove.type="button";remove.setAttribute("aria-label","Закрыть "+book.title+" · "+id);remove.addEventListener("click",()=>close(id));top.append(label,remove);
  const target=make("div","desk-reader");panel.append(top,target);
  const tab=make("button","desk-tab",book.title+" · "+id);tab.id="desk-tab-"+scope+id;tab.type="button";tab.setAttribute("role","tab");tab.setAttribute("aria-controls",panel.id);tab.addEventListener("click",()=>activate(id));
  tab.addEventListener("keydown",event=>{
   const i=windows.findIndex(w=>w.id===id);if(i<0)return;
   let next=i;
   if(event.key==="ArrowRight")next=(i+1)%windows.length;
   else if(event.key==="ArrowLeft")next=(i+windows.length-1)%windows.length;
   else if(event.key==="Home")next=0;
   else if(event.key==="End")next=windows.length-1;
   else return;
   event.preventDefault();activate(windows[next].id,true);
  });
  grid.append(panel);tabs.append(tab);
  try{
   // Begin at the edition's own contents, never at an inferred answer.
   const reader=window.BPDSBookReader.create(target,{book,section});
   const toc=target.querySelector(".library-book-toc");if(toc)toc.open=false;
   windows.push({id,panel,tab,reader,titleId});active=id;refresh();
  }catch(error){panel.remove();tab.remove();status.hidden=false;status.textContent="Не удалось открыть выбранное издание. Выберите другую книгу.";}
 }
 mobile.addEventListener("change",refresh);
 select.addEventListener("change",()=>{add.disabled=!books.some(b=>b.id===select.value);});
 add.addEventListener("click",()=>{const book=books.find(b=>b.id===select.value);if(book)open(book);});
 try{
  const response=await fetch(host.dataset.manifest,{credentials:"same-origin"});if(!response.ok)throw Error("catalog unavailable");
  const manifest=await response.json();if(manifest.schema!==1||!Array.isArray(manifest.books)||!window.BPDSBookReader)throw Error("reader unavailable");
  books=manifest.books;
  for(const [group,title] of [["service","Богослужебные книги"],["study","Учебные пособия и исследования"]]){
   const choices=make("optgroup");choices.label=title;
   for(const book of books.filter(b=>b.group===group)){const option=make("option",null,book.title);option.value=book.id;choices.append(option);}
   select.append(choices);
  }
  status.hidden=true;controls.hidden=false;setColumns(2);refresh();
  if(fromIntroduction||preset){
   const initialBooks=preset||[["typikon","index_split_050.xhtml"],["horologion","index_split_006.xhtml"]];
   for(const [id,section] of initialBooks){
    const book=books.find(item=>item.id===id);
    if(book)open(book,section);
   }
   if(windows.length)activate(windows[0].id);
  }else if(window.BPDSBookHints){
   window.BPDSBookHints.mount(host,{question,books,open});
  }
 }catch(error){
  status.textContent=preset
   ?"Каталог временно недоступен. Ссылки на книги есть в примере над рабочим столом."
   :fromIntroduction?"Каталог временно недоступен. Вернитесь к занятию и откройте библиотеку."
   :"Каталог временно недоступен. Вернитесь к вопросу и откройте библиотеку.";
 }
}
function bootDesks(){
 for(const host of document.querySelectorAll("[data-liturgics-desk]")){
  const disclosure=host.dataset.deskPreset?host.closest("details"):null;
  if(!disclosure||disclosure.open){
   boot(host);
   continue;
  }
  function onOpen(){
   if(!disclosure.open)return;
   disclosure.removeEventListener("toggle",onOpen);
   boot(host);
  }
  disclosure.addEventListener("toggle",onOpen);
 }
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",bootDesks,{once:true});else bootDesks();
})();
