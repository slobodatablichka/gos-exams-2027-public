/* ZRP-05: reveal the book, section and exact verified addresses on demand. */
(function(){
"use strict";
const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;};
function mountTask(root,task,books,open){
 if(!task||typeof task.prompt!=="string"||typeof task.bookHint!=="string"||typeof task.sectionHint!=="string"||!Array.isArray(task.targets)||!task.targets.length)return false;
 const targets=task.targets.map(t=>{
   const book=books.find(b=>b.id===t.book);
   if(!book||typeof t.label!=="string"||typeof t.locator!=="string"||!window.BPDSBookReader.resolveAddress(book,t.section))return null;
   return {book,t};
 });
 if(targets.some(t=>!t))return false;
 const section=make("section","desk-hint-task"),prompt=make("p",null,task.prompt);
 const button=make("button","quiet-button quiet-material","Подсказка");button.type="button";button.dataset.hintReveal="";button.setAttribute("aria-expanded","false");
 const content=make("div","desk-hint-content");content.id="desk-hint-"+task.id;content.setAttribute("aria-live","polite");button.setAttribute("aria-controls",content.id);
 let level=0;
 button.addEventListener("click",()=>{
   if(level>=3)return;
   level++;button.setAttribute("aria-expanded","true");
   if(level===1||level===2){
      const p=make("p","desk-hint-level");p.dataset.hintLevel=String(level);p.append(make("strong",null,level===1?"Книга: ":"Раздел: "),document.createTextNode(level===1?task.bookHint:task.sectionHint));content.append(p);
   }else{
      const block=make("div","desk-hint-level");block.dataset.hintLevel="3";block.append(make("strong",null,"Точное место"));
      for(const {book,t} of targets){
        const row=make("div","desk-hint-target");row.append(make("p",null,t.label),make("p",null,t.locator));
        const actions=make("div","desk-hint-actions"),link=make("a","quiet-button quiet-material","Открыть в читателе");
        const url=new URL("index.html",location.href);url.searchParams.set("book",book.id);url.searchParams.set("section",t.section);
        link.href=url.href;link.target="_blank";link.rel="noopener noreferrer";
        const add=make("button","quiet-button quiet-material","Открыть на рабочем столе");add.type="button";add.addEventListener("click",()=>open(book,t.section));
        actions.append(add,link);row.append(actions);block.append(row);
      }
      content.append(block);
   }
   button.textContent=level===3?"Подсказки раскрыты":"Следующая подсказка ("+(level+1)+"/3)";button.disabled=level===3;
 });
 section.append(prompt,button,content);root.append(section);return true;
}
async function mount(host,{question,books,open}){
 const root=host.querySelector("[data-desk-hints]");if(!root||!host.dataset.hints)return;
 try{
   const url=new URL(host.dataset.hints,location.href);if(url.origin!==location.origin)return;
   const response=await fetch(url,{credentials:"same-origin"});if(!response.ok)return;
   const data=await response.json();if(data.schema!==1||!Array.isArray(data.questions?.[question]))return;
   const tasks=data.questions[question];root.replaceChildren(make("h2",null,"Поиск по книгам"));
   for(const task of tasks)mountTask(root,task,books,open);
   root.hidden=!root.querySelector("[data-hint-reveal]");
 }catch(e){root.hidden=true;}
}
window.BPDSBookHints=Object.freeze({mount});
})();
