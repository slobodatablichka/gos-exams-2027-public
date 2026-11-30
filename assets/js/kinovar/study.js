/* Decorate existing rich HTML in place: no replacement of source text or links. */
(()=>{"use strict";
const main=document.getElementById("content"),root=document.getElementById("kinovar-study-body");
if(!main||!root)return;
const answer=main.dataset.kinovarKind==="answer", narrative=main.dataset.kinovarNarrative==="true";
const base=main.dataset.kinovarBase.replace(/\/?$/,"/");
const art=code=>{const x=window.KinovarOrnaments.find(a=>a.code===code);if(!x)return null;const el=document.createElement("img");el.className=x.kind==="lines"?"orn-line":x.kind==="endings"?"orn-end":"hero";el.dataset.ornament=x.kind+"-"+x.code.slice(-2);el.src=base+x.path;el.alt="";el.style.setProperty("--orn-width",x.width+"px");return el;};
const before=(el,code)=>{const a=art(code);if(a)el.before(a);};
if(answer){
// Do not remove any source paragraph containing substantive text.
// Promote only known exact official-question wrappers. Preserve inline markup.
const official=[...root.children].find(e=>e.tagName==="P"&&/^\s*Официальн(?:ая формулировка|ый вопрос)[.:]?\s*:/i.test(e.textContent));
if(official){const lead=official.querySelector(":scope > strong");if(lead&&/^Официальн(?:ая формулировка|ый вопрос)[.:]?\s*$/i.test(lead.textContent.trim())){
const h=document.createElement("h1");h.className="fos-title";for(const child of [...official.childNodes])if(child!==lead)h.append(child);official.replaceWith(h);
const original=[...root.children].find(e=>e.tagName==="H1"&&e!==h);
if(original&&/2027/.test(original.textContent)&&/Вопрос\s*№/i.test(original.textContent))original.remove();
root.prepend(h);
}}
const existing=[...root.children].find(e=>e.tagName==="H1");
if(existing&&!existing.classList.contains("fos-title"))existing.classList.add("fos-title");
}
let first=true,finished=false,drop=false;const outline=[];
root.classList.toggle("narrative",narrative);
for(const el of [...root.children]){
if(el.tagName==="H2"||el.tagName==="H3"){
const auxiliary=/^(Источники|Прямые ссылки на разделы библиотеки|Проверяемые источники|Основные разделы учебника)/i.test(el.textContent.trim());
if(answer&&auxiliary&&!finished){const ending=main.querySelector(":scope > .orn-end");if(ending)el.before(ending);finished=true;}
else if(el.tagName==="H2"&&!finished&&main.dataset.kinovarKind!=="reference"){if(!first)before(el,"ОЛ-01");first=false;}
if(el.tagName==="H2"){if(!el.id){let i=outline.length+1;while(document.getElementById("kinovar-section-"+i))i++;el.id="kinovar-section-"+i;}outline.push(el);}
}
if(answer&&narrative&&!drop&&!finished&&el.tagName==="P"&&el.textContent.trim().length>100&&!/^(Уровень|L[123]|Устный ответ|Основа|Источниковое замечание|Билет|Официальн)/i.test(el.textContent.trim())&&!el.querySelector("a")){el.classList.add("drop-start");if(/^[ЭЯ]/i.test(el.textContent.trim()))el.classList.add("reserve");drop=true;}
}
for(const table of root.querySelectorAll("table")){
if(table.closest(".content-scroll,.table-scroll"))continue;
const wrap=document.createElement("div");wrap.className="content-scroll";wrap.tabIndex=0;wrap.setAttribute("aria-label","Таблица");table.before(wrap);wrap.append(table);
}
if(answer&&outline.length>1){const d=document.createElement("details");d.className="answer-index";const s=document.createElement("summary");s.textContent="Оглавление";d.append(s);const ul=document.createElement("ul");for(const e of outline){const li=document.createElement("li"),a=document.createElement("a");a.href="#"+encodeURIComponent(e.id);a.textContent=e.textContent;li.append(a);ul.append(li);}d.append(ul);const h=root.querySelector(":scope > h1");if(h)h.after(d);else root.prepend(d);}
window.KinovarTypography?.apply(root);
})();
