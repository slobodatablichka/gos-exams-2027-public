/* Shared, conservative rich-content presentation. No changes to learning data or routing. */
(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else{root.KinovarContentTools=api;const catalog=document.querySelector("[data-kinovar-catalog-tables]");if(catalog)api.wrapTables(catalog);}})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const marker=/^Официальн(?:ая формулировка|ый вопрос)[.:]?$/i;
const titlePattern=/^(?:Догматическое богословие|Догматика|Общецерковная история|ИРПЦ|История Русской Православной Церкви|Новый Завет|Ветхий Завет|Литургика)\s*[—–-]\s*(?:экзамен\s+)?2027[.\s—–-]+(?:L[123][.\s—–-]+)?(?:(?:теоретический|практический)\s+)?вопрос\s*№\s*(\d{1,2})(?=$|[\s.:—–-])([\s\S]*)$/i;
const onlyId=e=>[...e.attributes].every(a=>a.name==="id");
function officialWrapper(e){
 const p=e.tagName==="P"?e:e.tagName==="BLOCKQUOTE"&&e.children.length===1&&e.firstElementChild.tagName==="P"&&[...e.childNodes].every(n=>n===e.firstElementChild||n.nodeType===3&&!n.textContent.trim())?e.firstElementChild:null;
 if(!p||!onlyId(e)||!onlyId(p))return null;
 const lead=[...p.childNodes].find(n=>n.nodeType!==3||n.textContent.trim());
 if(!lead||lead.nodeName!=="STRONG"||lead.attributes.length||!marker.test(lead.textContent.trim()))return null;
 const ids=[...new Set([e.id,p.id].filter(Boolean))];if(ids.length>1)return null;
 const nodes=[...p.childNodes].slice([...p.childNodes].indexOf(lead)+1);
 const separate=!/[.:]$/.test(lead.textContent.trim());
 const strip=separate&&nodes[0]?.nodeType===3&&/^\s*:/.test(nodes[0].textContent);
 const question=nodes.map((n,i)=>i===0&&strip?n.textContent.replace(/^\s*:/,""):n.textContent).join("").trim();
 if(!question)return null;
 return {e,p,lead,nodes,strip,id:ids[0]||"",question};
}
function promoteQuestion(root){
 const children=[...root.children],headers=children.filter(e=>e.tagName==="H1");
 if(headers.length!==1)return null;
 const original=headers[0],match=original.textContent.trim().match(titlePattern);
 if(!match||+match[1]<1||+match[1]>25||!onlyId(original)||[...original.childNodes].some(n=>n.nodeType!==3))return null;
 const candidates=[];
 for(const e of children.slice(children.indexOf(original)+1)){if(/^H[1-6]$/.test(e.tagName))break;const o=officialWrapper(e);if(o)candidates.push(o);}
 if(candidates.length!==1)return null;
 const o=candidates[0];
 // Strip only the proven administrative prefix; preserve any substantive title as a subheading.
 const tail=match[2].replace(/^[\s.:—–-]+/,"").replace(/^L[123](?:$|[.\s—–-]+)/i,"").replace(/^[\s.:—–-]+/,"").trim();
 const keep=tail&&tail!==o.question;
 if(!keep&&o.id&&original.id&&o.id!==original.id)return null;
 const doc=root.ownerDocument,h=doc.createElement("h1");h.className="fos-title";if(o.id||!keep&&original.id)h.id=o.id||original.id;
 if(o.strip)o.nodes[0].textContent=o.nodes[0].textContent.replace(/^\s*:/,"");
 for(const node of o.nodes)h.append(node);
 if(keep){const sub=doc.createElement("h2");sub.textContent=tail;if(original.id)sub.id=original.id;original.replaceWith(sub);}else original.remove();
 o.e.replaceWith(h);root.prepend(h);return h;
}
function wrapTables(root){
 let count=0;for(const table of root.querySelectorAll("table")){
 if(table.closest(".content-scroll,.table-scroll,.vm-scroller")||table.parentElement?.closest("table"))continue;
 const wrap=root.ownerDocument.createElement("div");wrap.className="content-scroll";wrap.tabIndex=0;wrap.setAttribute("aria-label","Таблица");table.before(wrap);wrap.append(table);count++;
 }return count;
}
return Object.freeze({promoteQuestion,wrapTables,officialWrapper});
});
