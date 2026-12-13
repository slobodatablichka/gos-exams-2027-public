"use strict";
/* Единый браузерный движок двух режимов Литургики. Данные случаев загружаются из JSON. */
function chooseServiceCase(root, bundle) {
 const links=[...root.querySelectorAll("[data-training-case]")];
 const requested=new URLSearchParams(location.search).get("case");
 const link=links.find(item=>item.dataset.trainingCase===requested)||links[0];
 const slug=link?.dataset.trainingCase;
 const entry=bundle.cases?.[slug];
 if(bundle.schema!==1||!entry)throw new Error("Случай не найден");
 const partsMode=entry.level==="parts";
 const descriptions=entry.level==="composition"?bundle.compositions:partsMode?bundle.parts:null;
 const order=partsMode?bundle.cards?.[entry.card]?.parts:entry.order;
 if(!Array.isArray(order)||!Array.isArray(entry.extra))throw new Error("Не найден порядок");
 const required=new Set(order);
 const items=[...order,...entry.extra].map(id=>{
  if(descriptions){
   const item=descriptions[id];
   if(!item?.name||!item.explanation)throw new Error("Не найдено описание карточки");
   return {id,name:item.name,detail:item.explanation,extra:!required.has(id)};
  }
  const service=bundle.cards?.[id];
  if(!service?.name||!service.parts?.length)throw new Error("Не найдены части службы");
  const parts=service.parts.map(partId=>bundle.parts[partId]);
  return {...service,id,parts,extra:!required.has(id)};
 });
 link.setAttribute("aria-current","page");
 root.querySelector("[data-training-title]").textContent=entry.title;
 root.querySelector("[data-training-condition]").textContent=entry.condition;
 for(const levelLink of root.querySelectorAll("[data-training-level]")){
  if(levelLink.dataset.trainingLevel===entry.level)levelLink.setAttribute("aria-current","true");
 }
 for(const options of root.querySelectorAll("[data-training-options]")){
  options.hidden=options.dataset.trainingOptions!==entry.level;
 }
 for(const instructions of root.querySelectorAll("[data-training-instructions]")){
  instructions.hidden=instructions.dataset.trainingInstructions!==entry.level;
 }
 const caseId=(root.dataset.trainingLesson||"lesson02")+"-"+slug;
 return {...entry,items,schema:1,mode:"assembly",case_id:caseId,version:caseId+"-v1"};
}

async function initLiturgicsTrainer(){
 const root=document.querySelector("main.wrap[data-case]");
 if(!root)return;
 const serviceMode=root.hasAttribute("data-service-assembly");
 const reportEl=document.getElementById("report");
 let game;
 try{
  const response=await fetch(root.getAttribute("data-case"),{cache:"no-cache"});
  if(!response.ok)throw new Error("HTTP "+response.status);
  const payload=await response.json();
  game=serviceMode?chooseServiceCase(root,payload):payload;
  if(!game||game.schema!==1||!Array.isArray(game.items)||!game.items.length)throw new Error("Неверный паспорт задания");
  if(!["assembly","diagnostic"].includes(game.mode))throw new Error("Неизвестный режим");
  const ids=game.items.map(x=>x.id);
  if(new Set(ids).size!==ids.length)throw new Error("Повторяются идентификаторы кирпичиков");
  if((game.initialPyramid||[]).some(id=>!ids.includes(id)))throw new Error("Неизвестный кирпичик в исходной Пирамиде");
 }catch(error){
  reportEl.replaceChildren();
  const strong=document.createElement("strong");strong.textContent="Не удалось открыть задание";
  const p=document.createElement("p");p.textContent=(serviceMode?"Страница доступна для повторной загрузки. ":"Проверьте соединение и обновите страницу. ")+error.message;
  reportEl.append(strong,p);
  return;
 }
 const CASE_VERSION=game.version;
 const SOURCE=game.source;
 const L3=game.l3;
 const DATA=game.items;
 const compositionMode=serviceMode&&game.level==="composition";
 const flatCards=serviceMode&&(compositionMode||game.level==="parts");
 const orderSubject=compositionMode?"карточек внутри части":flatCards?"частей службы":"служб";
 const canHint=game.hints!==false;
 const hintButton=document.getElementById("hintBtn");
 hintButton.hidden=!canHint;
 const bookQuestion=game.bookQuestion;
 const bookSelect=root.querySelector("#trainingBook");
 if(bookQuestion&&bookSelect){
  const bookChoice=bookSelect.closest("[data-training-book]");
  bookChoice.querySelector("[data-training-book-label]").textContent=bookQuestion.prompt;
  for(const [id,title] of Object.entries(bookQuestion.choices))bookSelect.add(new Option(title,id));
  bookChoice.hidden=false;
  bookSelect.addEventListener("change",()=>{
   clearButtonFeedback();
   markChecked(false);
   hintState={signature:"",level:0};
   persist();
   showReport(bookQuestion.type==="prayer"?"Выбранное объяснение":"Книга для проверки",[bookSelect.selectedOptions[0].textContent]);
  });
 }
 const START_PYRAMID=game.initialPyramid||[];
 const isDiagnostic=game.mode==="diagnostic";
const dataById=new Map(DATA.map(x=>[x.id,x]));
const required=DATA.filter(x=>!x.extra).map(x=>x.id);
const storageKey="bpds-sandbox-pyramid-"+CASE_VERSION;
const checkedKey="bpds-liturgics-checked-"+game.case_id;
function markChecked(correct){try{if(correct)localStorage.setItem(checkedKey,JSON.stringify({version:CASE_VERSION,correct:true}));else localStorage.removeItem(checkedKey)}catch(e){/* Attempt remains usable without storage. */}}
const sandNode=document.getElementById("sand"), pyramidNode=document.getElementById("pyramid");
const report=document.getElementById("report"), modalHost=document.getElementById("modalHost");
let sand=[],pyramid=[],modalOpen=false,dragging=false,hintState={signature:"",level:0},keyboardPick=null,animationInProgress=false,activeTouch=false,layoutSwapped=false;
function serviceParts(parts, preview=false){
 const list=document.createElement("ol");list.className="service-parts";
 parts.forEach(part=>{
  const row=document.createElement("li");
  const title=document.createElement("span");title.className="service-part-title";title.textContent=part.name;
  if(preview){row.append(title);list.append(row);return}
  const line=document.createElement("div");line.className="service-part-line";
  const trigger=document.createElement("button");trigger.type="button";trigger.className="service-part-button";
  trigger.setAttribute("aria-label","Пояснение к части «"+part.name+"»");
  trigger.setAttribute("aria-expanded","false");
  const arrow=document.createElement("span");arrow.setAttribute("aria-hidden","true");arrow.textContent="▾";
  trigger.append(arrow);
  const info=document.createElement("div");info.className="service-part-info";info.hidden=true;
  info.textContent=part.explanation;
  function show(value){info.hidden=!value;trigger.setAttribute("aria-expanded",String(value))}
  trigger.addEventListener("click",()=>show(info.hidden));
  line.append(title,trigger);
  row.addEventListener("keydown",event=>{
   if(event.key!=="Escape"||info.hidden)return;
   event.preventDefault();
   event.stopPropagation();
   show(false);
   trigger.focus();
  });
  row.append(line,info);list.append(row);
 });
 return list;
}

function attachMove(handle){
 handle.addEventListener("pointerdown",pointerStart);
 handle.addEventListener("touchstart",touchStart,{passive:true});
 handle.addEventListener("keydown",keyboardStart);
}

function renderServiceCard(brick,item,zone){
 brick.classList.add("service-brick");
 const bar=document.createElement("div");bar.className="service-card-bar";
 const handle=document.createElement("button");handle.type="button";handle.className="service-handle";
 handle.textContent=item.name;handle.setAttribute("aria-label",item.name+". Открыть или выбрать для переноса");
 attachMove(handle);
 const transfer=document.createElement("button");transfer.type="button";transfer.className="service-transfer";
 transfer.textContent=zone==="sand"?"В Пирамиду":"Вернуть";
 transfer.setAttribute("aria-label",transfer.textContent+": "+item.name);
 transfer.addEventListener("click",()=>{
  const target=zone==="sand"?"pyramid":"sand";
  moveItem(item.id,target,target==="pyramid"?pyramid.length:sand.length);
  focusService(item.id);
 });
 bar.append(handle,transfer);
 brick.append(bar);
 if(flatCards){
  const description=document.createElement("p");description.className="service-part-description";
  description.textContent=item.detail;brick.append(description);
 }else{
  brick.append(serviceParts(item.parts));
 }
}

function focusService(id){
 const card=[...root.querySelectorAll(".service-brick")].find(node=>node.dataset.id===id);
 card?.querySelector(".service-handle")?.focus({preventScroll:true});
}

function makeGhost(id,brick){
 const item=dataById.get(id);
 const ghost=document.createElement("div");ghost.className="ghost";ghost.setAttribute("aria-hidden","true");ghost.inert=true;
 if(serviceMode){
  ghost.classList.add("service-ghost");
  const title=document.createElement("strong");title.textContent=item.name;
  ghost.append(title);
  if(!flatCards)ghost.append(serviceParts(item.parts,true));
  ghost.style.width=Math.min(window.innerWidth-14,Math.max(216,brick.getBoundingClientRect().width))+"px";
 }else{
  ghost.textContent=item.name;ghost.style.width=brick.getBoundingClientRect().width+"px";
 }
 document.body.append(ghost);
 return ghost;
}

function positionGhost(ghost,x,y){
 const left=x-ghost.offsetWidth/2, top=y-15;
 ghost.style.left=(serviceMode?Math.max(7,Math.min(left,innerWidth-ghost.offsetWidth-7)):left)+"px";
 ghost.style.top=(serviceMode?Math.max(7,Math.min(top,innerHeight-ghost.offsetHeight-7)):top)+"px";
}

function shuffled(values){let a=[...values];for(let i=a.length-1;i>0;i--){let j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function validSaved(s){return !!s&&Array.isArray(s.sand)&&Array.isArray(s.pyramid)&&[...s.sand,...s.pyramid].length===DATA.length&&new Set([...s.sand,...s.pyramid]).size===DATA.length&&[...s.sand,...s.pyramid].every(x=>dataById.has(x))}
function persist(){try{localStorage.setItem(storageKey,JSON.stringify({sand,pyramid,layoutSwapped,book:bookSelect?.value}));document.getElementById("saveStatus").textContent="Сохранено на этом устройстве"}catch(e){document.getElementById("saveStatus").textContent="Сохранение недоступно"}}
function init(){let restored;try{restored=JSON.parse(localStorage.getItem(storageKey))}catch(e){}if(validSaved(restored)){sand=restored.sand;pyramid=restored.pyramid;layoutSwapped=restored.layoutSwapped===true;if(bookSelect)bookSelect.value=restored.book||""}else{pyramid=isDiagnostic?[...START_PYRAMID]:[];sand=shuffled(DATA.map(x=>x.id).filter(id=>!pyramid.includes(id)));markChecked(false);persist()}applyLayout();render()}
function render(keepScroll=true){const leftScroll=sandNode.scrollTop,rightScroll=pyramidNode.scrollTop;sandNode.replaceChildren();pyramidNode.replaceChildren();
 for(const [node,arr,zone] of [[sandNode,sand,"sand"],[pyramidNode,pyramid,"pyramid"]]){
  if(!arr.length){let e=document.createElement("div");e.className="placeholder";e.textContent=serviceMode?(zone==="sand"?"Все карточки перенесены":"Здесь появится порядок карточек"):zone==="sand"?(isDiagnostic?"Запасные кирпичики использованы":"Все кирпичики перенесены"):(isDiagnostic?"Пирамида пуста":"Перенесите кирпичик сюда");node.append(e)}
  arr.forEach(id=>{const item=dataById.get(id),brick=document.createElement("div");brick.className="brick";brick.dataset.id=id;brick.dataset.zone=zone;
   if(serviceMode)renderServiceCard(brick,item,zone);
   else{
    brick.tabIndex=0;brick.setAttribute("role","button");brick.setAttribute("aria-label",item.name+", открыть или удержать для переноса");brick.title=item.name;
    const label=document.createElement("span");label.textContent=item.name;brick.append(label);attachMove(brick);
   }
   node.append(brick)
  })
 }
 document.getElementById("sandCount").textContent=serviceMode?"Карточек: "+sand.length:sand.length+" кирпичиков";
 document.getElementById("pyramidCount").textContent=isDiagnostic?pyramid.length+" кирпичиков":pyramid.length+" из "+required.length+" основных";
 if(keepScroll){sandNode.scrollTop=leftScroll;pyramidNode.scrollTop=rightScroll}
}
function showButtonFeedback(kind,title,lines){
 const target=document.getElementById(kind==="hint"?"hintFeedback":"checkFeedback");
 const other=document.getElementById(kind==="hint"?"checkFeedback":"hintFeedback");
 other.hidden=true;other.textContent="";
 target.hidden=false;
 target.textContent=(title?title+". ":"")+(lines&&lines.length?lines[0]:"");
 if(window.matchMedia("(max-width: 540px)").matches){
  requestAnimationFrame(()=>target.scrollIntoView({block:"nearest",behavior:"smooth"}));
 }
}
function showSuccessL3Link(){const link=document.createElement("a");link.href=L3;link.textContent=serviceMode?"К экзаменационному ответу":"Перейти к разбору L3";link.className="result-l3-link";document.getElementById("checkFeedback").append(document.createTextNode(" "),link)}
function clearButtonFeedback(){
 for(const id of ["hintFeedback","checkFeedback"]){const node=document.getElementById(id);node.hidden=true;node.textContent="";}
}
function showReport(title,lines,type=""){report.className="report "+type;report.replaceChildren();let strong=document.createElement("strong");strong.textContent=title;report.append(strong);const ol=document.createElement("ol");for(let line of lines){const li=document.createElement("li");li.textContent=line;ol.append(li)}report.append(ol)}
function modalFor(id){const item=dataById.get(id);if(!item)return;modalOpen=true;const previous=document.activeElement;const shade=document.createElement("div");shade.className="shade";shade.setAttribute("role","presentation");const card=document.createElement("section");card.className="detail";card.tabIndex=-1;card.setAttribute("role","dialog");card.setAttribute("aria-modal","true");card.setAttribute("aria-label",item.name);
 const h=document.createElement("h2");h.textContent=item.name;card.append(h);
 const p=document.createElement("p");p.textContent=item.detail;card.append(p);
 if(serviceMode){
  const closeButton=document.createElement("button");closeButton.type="button";closeButton.className="smallbtn";closeButton.textContent="Закрыть";
  closeButton.addEventListener("click",close);card.append(closeButton);
  if(!flatCards)card.append(serviceParts(item.parts));
 }
 if(item.why){const h3=document.createElement("h3");h3.textContent="Место в последовательности";card.append(h3);const q=document.createElement("p");q.textContent=item.why;card.append(q)}
 const h3=document.createElement("h3");h3.textContent="Учебные материалы";card.append(h3);
 const links=document.createElement("p");const a=document.createElement("a");a.href=SOURCE;a.textContent=serviceMode?"Объяснение на занятии":"Образец преподавателя";a.target="_blank";a.rel="noopener";links.append(a,document.createTextNode(" · "));const l=document.createElement("a");l.href=L3;l.textContent=serviceMode?"Экзаменационный ответ":"Подробный ответ L3";l.target="_blank";l.rel="noopener";links.append(l);card.append(links);
 const fine=document.createElement("p");fine.className="muted";fine.textContent=compositionMode?"Для закрытия подходят кнопка «Закрыть» и клавиша Esc.":"Прокрутите содержимое, если оно длинное. Для закрытия нажмите вне карточки.";card.append(fine);
 shade.append(card);modalHost.append(shade);card.focus();
 function close(){shade.remove();modalOpen=false;document.removeEventListener("keydown",onKey);if(previous&&previous.isConnected)previous.focus({preventScroll:true})}
 function onKey(e){
  if(e.key==="Escape"){e.preventDefault();close()}
  else if(e.key==="Tab"){
   if(!serviceMode){e.preventDefault();card.focus();return}
   const items=[...card.querySelectorAll("button,a[href]")].filter(node=>!node.closest("[hidden]"));
   const first=items[0],last=items[items.length-1],active=document.activeElement;
   if(e.shiftKey&&(active===first||active===card)){e.preventDefault();last?.focus()}
   if(!e.shiftKey&&active===last){e.preventDefault();first?.focus()}
  }
 }
 shade.addEventListener("pointerdown",e=>{if(e.target===shade)close()});document.addEventListener("keydown",onKey)
}
function moveItem(id,targetZone,index,fromDrag=false){clearButtonFeedback();const from=sand.includes(id)?sand:pyramid;const to=targetZone==="sand"?sand:pyramid;let at=from.indexOf(id);if(at<0)return;from.splice(at,1);if(to===from&&!fromDrag&&index>at)index--;index=Math.max(0,Math.min(index,to.length));to.splice(index,0,id);markChecked(false);hintState={signature:"",level:0};persist();render();document.getElementById("saveStatus").textContent="Сборка сохранена"}
function closestInsertion(node,y,ignoreId){const bricks=[...node.querySelectorAll(".brick")].filter(n=>n.dataset.id!==ignoreId);for(let i=0;i<bricks.length;i++){const r=bricks[i].getBoundingClientRect();if(y<r.top+r.height/2)return i}return bricks.length}
function touchStart(e){
 if(modalOpen||dragging||activeTouch||e.touches.length!==1)return;
 activeTouch=true;
 const brick=e.currentTarget.closest(".brick"),id=brick.dataset.id,first=e.touches[0],finger=first.identifier;
 const downX=first.clientX,downY=first.clientY;
 let held=false,aborted=false,ghost=null,lastX=downX,lastY=downY,scrollFrame=0;
 let timer=window.setTimeout(()=>{if(aborted||!brick.isConnected)return;held=true;dragging=true;brick.classList.add("drag-source");ghost=makeGhost(id,brick);positionGhost(ghost,lastX,lastY);scrollFrame=requestAnimationFrame(scrollNearEdge)},245);
 function fingerIn(list){for(let i=0;i<list.length;i++)if(list[i].identifier===finger)return list[i];return null}
 function targetAt(x){const l=sandNode.getBoundingClientRect(),r=pyramidNode.getBoundingClientRect();if(x>=l.left&&x<=l.right)return sandNode;if(x>=r.left&&x<=r.right)return pyramidNode;return null}
 function scrollNearEdge(){scrollFrame=0;if(!held)return;const node=targetAt(lastX);if(node){const r=node.getBoundingClientRect();if(lastY<r.top+40&&lastY>=r.top-20)node.scrollTop-=9;else if(lastY>r.bottom-40&&lastY<=r.bottom+20)node.scrollTop+=9}scrollFrame=requestAnimationFrame(scrollNearEdge)}
 function cleanup(){window.clearTimeout(timer);if(scrollFrame)cancelAnimationFrame(scrollFrame);document.removeEventListener("touchmove",move);document.removeEventListener("touchend",end);document.removeEventListener("touchcancel",cancel);if(ghost)ghost.remove();brick.classList.remove("drag-source");dragging=false;activeTouch=false}
 function move(ev){if(ev.touches.length!==1){cleanup();return}const t=fingerIn(ev.touches);if(!t)return;lastX=t.clientX;lastY=t.clientY;if(!held){if(Math.hypot(lastX-downX,lastY-downY)>9){aborted=true;window.clearTimeout(timer)}return}if(ev.cancelable)ev.preventDefault();positionGhost(ghost,lastX,lastY)}
 function end(ev){const t=fingerIn(ev.changedTouches);if(!t)return;const active=held,x=t.clientX,y=t.clientY;cleanup();if(!active){if(!aborted){if(ev.cancelable)ev.preventDefault();modalFor(id)}return}if(ev.cancelable)ev.preventDefault();const node=targetAt(x);if(!node)return;moveItem(id,node===sandNode?"sand":"pyramid",closestInsertion(node,y,id),true)}
 function cancel(ev){if(fingerIn(ev.changedTouches))cleanup()}
 document.addEventListener("touchmove",move,{passive:false});document.addEventListener("touchend",end,{passive:false});document.addEventListener("touchcancel",cancel,{passive:true});
}
function zoneAtX(x){const a=sandNode.getBoundingClientRect(),b=pyramidNode.getBoundingClientRect();if(x>=a.left&&x<=a.right)return "sand";if(x>=b.left&&x<=b.right)return "pyramid";return null}
function applyLayout(){document.getElementById("gameBoard").classList.toggle("swapped",layoutSwapped);document.getElementById("swapBtn").setAttribute("aria-pressed",String(layoutSwapped))}
document.getElementById("swapBtn").addEventListener("click",()=>{layoutSwapped=!layoutSwapped;applyLayout();persist()});
function pointerStart(e){if(e.pointerType==="touch"&&"ontouchstart" in window)return;if(modalOpen||dragging||e.button!==0)return;const brick=e.currentTarget.closest(".brick");const id=brick.dataset.id;const downX=e.clientX,downY=e.clientY;let held=false,aborted=false,ghost=null,lastX=downX,lastY=downY;let timer=window.setTimeout(()=>{if(aborted||!brick.isConnected)return;held=true;dragging=true;brick.classList.add("drag-source");ghost=makeGhost(id,brick);positionGhost(ghost,lastX,lastY);},245);
 function cleanup(){window.clearTimeout(timer);document.removeEventListener("pointermove",move);document.removeEventListener("pointerup",end);document.removeEventListener("pointercancel",cancel);if(ghost)ghost.remove();brick.classList.remove("drag-source");dragging=false}
 function move(ev){lastX=ev.clientX;lastY=ev.clientY;if(!held&&Math.hypot(lastX-downX,lastY-downY)>9){aborted=true;clearTimeout(timer);return}if(!held)return;ev.preventDefault();positionGhost(ghost,lastX,lastY);const target=zoneAtX(lastX);if(!target)return;const node=target==="sand"?sandNode:pyramidNode;if(ev.clientY<node.getBoundingClientRect().top+35)node.scrollTop-=10;if(ev.clientY>node.getBoundingClientRect().bottom-35)node.scrollTop+=10}
 function end(ev){const active=held,x=ev.clientX,y=ev.clientY;cleanup();if(!active){if(!aborted)modalFor(id);return}const l=sandNode.getBoundingClientRect(),r=pyramidNode.getBoundingClientRect();let zone=(x>r.left&&x<r.right)?"pyramid":(x>l.left&&x<l.right)?"sand":null;if(!zone)return;const node=zone==="sand"?sandNode:pyramidNode;moveItem(id,zone,closestInsertion(node,y,id),true)}
 function cancel(){cleanup()}
 document.addEventListener("pointermove",move,{passive:false});document.addEventListener("pointerup",end);document.addEventListener("pointercancel",cancel);
}
function keyboardStart(e){
 const id=e.currentTarget.closest(".brick").dataset.id;
 if(e.key==="Enter"&&!keyboardPick){e.preventDefault();modalFor(id);return}
 if(e.key!==" ")return;
 e.preventDefault();
 const current=serviceMode?pyramid.indexOf(id):-1;
 keyboardPick={id,zone:"pyramid",index:current<0?pyramid.length:current};
 showReport("Клавиатурный перенос",["Нажмите стрелки вверх/вниз для выбора места, стрелки влево/вправо для столбца, Enter для вставки, Esc для отмены."]);
}
document.addEventListener("keydown",e=>{if(!keyboardPick||modalOpen)return;const k=keyboardPick;if(e.key==="Escape"){keyboardPick=null;showReport("Перенос отменён",["Карточки остались на своих местах."]);return}if(["ArrowUp","ArrowDown","ArrowLeft","ArrowRight","Enter"].includes(e.key)){e.preventDefault();if(e.key==="ArrowLeft")k.zone=serviceMode&&layoutSwapped?"pyramid":"sand";if(e.key==="ArrowRight")k.zone=serviceMode&&layoutSwapped?"sand":"pyramid";if(e.key==="ArrowUp")k.index=Math.max(0,k.index-1);if(e.key==="ArrowDown")k.index=Math.min((k.zone==="sand"?sand:pyramid).length,k.index+1);if(e.key==="Enter"){moveItem(k.id,k.zone,k.index);keyboardPick=null;if(serviceMode)focusService(k.id);showReport(serviceMode?"Карточка перемещена":"Кирпичик перемещён",[serviceMode?"Сборку можно продолжить или проверить.":"Проверьте порядок или продолжайте сборку."])}else showReport("Место вставки",["Столбец: "+(k.zone==="sand"?"Песочница":"Пирамида")+", позиция: "+(k.index+1)])}});
function diagnose(){const present=new Set(pyramid),missing=required.filter(id=>!present.has(id)),extra=pyramid.filter(id=>dataById.get(id).extra),actual=pyramid.filter(id=>!dataById.get(id).extra);
 // LIS: minimum number of displaced items in the present required sequence.
 const indices=actual.map(id=>required.indexOf(id)),n=indices.length,dp=Array(n).fill(1),parent=Array(n).fill(-1);let best=0;
 for(let i=0;i<n;i++){for(let j=0;j<i;j++){if(indices[j]<indices[i]&&dp[j]+1>dp[i]){dp[i]=dp[j]+1;parent[i]=j}}if(n&&dp[i]>dp[best])best=i}
 const stable=new Set();if(n){let q=best;while(q>=0){stable.add(actual[q]);q=parent[q]}}
 const misplaced=actual.filter(id=>!stable.has(id));
 const errors=[];if(extra.length)errors.push({kind:"extra",ids:extra,message:(serviceMode?"Лишние карточки":"Посторонние элементы")+" в Пирамиде: "+extra.map(id=>dataById.get(id).name).join(", ")+(serviceMode?". Эти карточки относятся к другому порядку службы.":". Их следует вернуть в Песочницу.")});
 if(missing.length)errors.push({kind:"missing",ids:missing,message:"Не хватает "+(serviceMode?orderSubject+": ":"обязательных элементов: ")+missing.length+". Они остаются в Песочнице."});
 if(misplaced.length)errors.push({kind:"order",ids:misplaced,message:serviceMode?"Нарушен порядок "+orderSubject+"."+(canHint?" Подсказка покажет связь соседних карточек.":""):"Нарушен порядок. Достаточно переставить "+misplaced.length+" "+(misplaced.length===1?"кирпичик.":"кирпичика(ов).")+" Проверьте взаимное расположение этапов."});
 if(bookQuestion&&bookSelect?.value!==bookQuestion.answer){
  errors.push({kind:"book",message:bookQuestion.type==="prayer"?(bookSelect?.value?"Смысл молитвы указан неверно.":"Выберите объяснение молитвы."):(bookSelect?.value?"Книга к этому составу выбрана неверно.":"Остался вопрос о книге.")});
 }
 return {missing,extra,misplaced,errors,correct:errors.length===0}}

document.getElementById("checkBtn").addEventListener("click",()=>{
 const d=diagnose();
 markChecked(d.correct);
 if(d.correct){
   if(serviceMode)showReport(compositionMode?"Состав собран верно":flatCards?"Порядок частей собран верно":"Порядок суток собран верно",[game.successText,...game.explain],"good");
   else showReport(isDiagnostic?"Учебная последовательность восстановлена":"Порядок учебного образца собран верно",
    [game.successText, isDiagnostic?
    "Это учебная самопроверка, а не аттестованный автоматический экзаменационный ключ. Содержание молитв и история требуют отдельного ответа.":
    "Это самопроверка последовательности, а не официальный допуск: объяснение молитв, уставные детали и история оцениваются отдельно."],"good");
 }else{
   const msgs=d.errors.map(x=>x.message);
   if(canHint&&!isDiagnostic&&d.misplaced.length)msgs.push("Подсказка под Песочницей поможет определить направление исправления.");
   showReport(isDiagnostic?"Остались нарушения: "+d.errors.length+" группы":"Обнаружены нарушения: "+d.errors.length+" групп(ы)",msgs,"warn");
 }
 showButtonFeedback("check",d.correct?(isDiagnostic?"Учебная последовательность восстановлена":"Порядок собран верно"):(isDiagnostic?"Проверьте нарушения":"Нарушения: "+d.errors.length+" групп(ы)"),d.correct?(serviceMode||isDiagnostic?[]:["Основные элементы в правильном порядке."]):d.errors.map(x=>x.message));
 if(d.correct)showSuccessL3Link();
});
function hintProblem(){
 const d=diagnose();
 if(d.extra.length){
  const id=d.extra[0];
  return{kind:"extra",id,signature:"extra:"+id,lines:[
   game.hintExtra,
   (serviceMode?"Карточка для сопоставления «":isDiagnostic?"Откройте описание «":"Обратите внимание на кирпичик «")+dataById.get(id).name+"».",
   serviceMode?"Эта карточка остаётся в Песочнице.":isDiagnostic?"Этот элемент в выбранном обычном случае не нужен. Верните его в Песочницу.":"Этот кирпичик относится к другому этапу Литургии. Верните его в Песочницу."
  ]};
 }
 if(d.missing.length){
  const id=d.missing[0],idx=required.indexOf(id),
   before=required.slice(0,idx).reverse().find(x=>pyramid.includes(x)),
   after=required.slice(idx+1).find(x=>pyramid.includes(x));
  return{kind:"missing",id,signature:"missing:"+id,lines:[
   serviceMode?game.hintMissing:isDiagnostic?"Не все молитвы и песнопения представлены в Пирамиде.":"Пирамида пока неполна. Проверьте недостающий этап в Песочнице.",
   (serviceMode?"В ряду нужна карточка «":isDiagnostic?"Отыщите в Песочнице «":"Найдите кирпичик «")+dataById.get(id).name+"».",
   "Его место: "+(before?"после «"+dataById.get(before).name+"»":after?"перед «"+dataById.get(after).name+"»":"в начале")+(after&&before?" и перед «"+dataById.get(after).name+"»":"")+(serviceMode?".":". Перенесите самостоятельно.")
  ]};
 }
 if(d.misplaced.length){
  const id=d.misplaced[0],idx=required.indexOf(id),
   before=required.slice(0,idx).reverse().find(x=>pyramid.includes(x)),
   after=required.slice(idx+1).find(x=>pyramid.includes(x));
  return{kind:"order",id,signature:"order:"+pyramid.join(","),lines:[
   isDiagnostic?"Проверьте последовательность чтений Священного Писания.":"Состав близок к верному, но есть нарушение последовательности. Сравните соседние этапы.",
   (serviceMode?"Карточка для проверки места «":isDiagnostic?"Обратите внимание на место «":"Проверьте место кирпичика «")+dataById.get(id).name+"».",
   "Правильная опора: "+(before?"после «"+dataById.get(before).name+"»":"в начале")+(after?" и перед «"+dataById.get(after).name+"»":"")+(serviceMode?".":". Переместите кирпичик сами.")
  ]};
 }
 if(bookQuestion&&bookSelect?.value!==bookQuestion.answer){
  return{signature:"book",lines:[bookQuestion.hint,bookQuestion.type==="prayer"?"Найдите просьбу в тексте молитвы и передайте её своими словами.":"Для ответа подходят названия книг из условия и пояснений к карточкам.","Ответ: "+bookQuestion.choices[bookQuestion.answer]+"."]};
 }
 return null;
}
if(canHint)hintButton.addEventListener("click",()=>{
 const h=hintProblem();
 if(!h){
  showReport("Подсказка не требуется",[isDiagnostic?"Учебный порядок уже восстановлен.":"Основная последовательность учебного образца собрана. Для экзамена дополнительно изучите содержание молитв и толкование."]);
  showButtonFeedback("hint","Подсказка не требуется",[isDiagnostic?"Нарушений состава и порядка нет.":"Основная последовательность собрана."]);
  return;
 }
 if(h.signature!==hintState.signature)hintState={signature:h.signature,level:0};
 hintState.level=Math.min(3,hintState.level+1);
 const message=h.lines[hintState.level-1];
 showReport("Подсказка "+hintState.level+" из 3",[message]);
 showButtonFeedback("hint","Уровень "+hintState.level+" из 3",[message]);
});
document.getElementById("resetBtn").addEventListener("click",()=>{
 const prompt=isDiagnostic?"Вернуть исходную Пирамиду с ошибками? Все ваши исправления будут сброшены.":"Начать сборку заново? Текущая Пирамида будет очищена.";
 if(!confirm(prompt))return;
 clearButtonFeedback();
 pyramid=isDiagnostic?[...START_PYRAMID]:[];
 sand=shuffled(DATA.map(x=>x.id).filter(id=>!pyramid.includes(id)));
 if(bookSelect)bookSelect.value="";
 hintState={signature:"",level:0};
 markChecked(false);persist();render(false);
 showReport(isDiagnostic?"Начальная Пирамида восстановлена":"Новая сборка",
  [serviceMode?"Карточки возвращены в Песочницу.":isDiagnostic?"Исправляйте ошибки заново. Расположение столбцов сохранено.":"Кирпичики перемешаны, Пирамида очищена."]);
});

function examSequenceNavigation(){
 if(new URLSearchParams(window.location.search).get("sequence")!=="1")return;
 const key="bpds-liturgics-sequence-v1";
 let session;
 try{session=JSON.parse(localStorage.getItem(key))}catch(e){return}
 if(!session||session.v!==1||!Array.isArray(session.entries)||session.entries.length<1||session.entries.length>15)return;
 const idx=session.entries.findIndex(e=>e.number===game.question&&e.case_id===game.case_id&&e.version===CASE_VERSION);
 if(idx<0)return;
 const safe=e=>e&&typeof e.path==="string"&&/^sandbox-pyramid\/(?:index|vozdvizhenie|velikiy-post|q\d\d-(?:assembly(?:-[abc])?|errors(?:-[abc])?))\.html$/.test(e.path);
 if(!session.entries.every(safe))return;
 if(session.index!==idx){session.index=idx;try{localStorage.setItem(key,JSON.stringify(session))}catch(e){}}
 const navigation=document.createElement("nav");navigation.className="exam-sequence-nav";navigation.setAttribute("aria-label","Последовательная экзаменационная тренировка");
 const title=document.createElement("strong");title.textContent="Билет "+(idx+1)+" из "+session.entries.length;navigation.append(title);
 function add(text,href){const link=document.createElement("a");link.href=href;link.textContent=text;navigation.append(link)}
 if(idx>0)add("← Предыдущий","../"+session.entries[idx-1].path+"?sequence=1");
 if(idx+1<session.entries.length)add("Следующий →","../"+session.entries[idx+1].path+"?sequence=1");
 add(idx+1===session.entries.length?"К итогам":"К вопросам","../trainers/sequence.html");
 report.after(navigation);
}

function shuffleVisual(){if(modalOpen||dragging||animationInProgress||sand.length<2||document.hidden)return;const i=Math.floor(Math.random()*sand.length),j=Math.floor(Math.random()*sand.length);if(i===j)return;animationInProgress=true;const before=new Map([...sandNode.querySelectorAll(".brick")].map(n=>[n.dataset.id,n.getBoundingClientRect().top]));[sand[i],sand[j]]=[sand[j],sand[i]];persist();render();if(matchMedia("(prefers-reduced-motion: reduce)").matches){animationInProgress=false;return}
 const els=[...sandNode.querySelectorAll(".brick")];els.forEach(el=>{let dy=before.get(el.dataset.id)-el.getBoundingClientRect().top;el.style.transition="none";el.style.transform="translateY("+dy+"px)"});requestAnimationFrame(()=>requestAnimationFrame(()=>{els.forEach(el=>{el.style.transition="transform 1s ease-in-out";el.style.transform="translateY(0)"})}));setTimeout(()=>animationInProgress=false,1050)}
if(!serviceMode)setInterval(shuffleVisual,4200);
init();
examSequenceNavigation();

}
initLiturgicsTrainer().catch(error=>{
 const report=document.getElementById("report");
 if(report)report.textContent="Ошибка запуска учебного задания: "+error.message;
});

// UI-02: these standalone trainer pages do not use the Jekyll default layout.
(function(){
 if(typeof document==='undefined'||!document.currentScript?.src||document.querySelector('script[src*="review-launch.js"]'))return;
 const src=document.currentScript.src;
 if(!document.querySelector('link[href*="/css/review.css"]')){
  const css=document.createElement('link');css.rel='stylesheet';css.href=new URL('../css/review.css?v=kinovar-release-20261204-1',src).href;document.head.append(css);
 }
 const script=document.createElement('script');script.src=new URL('./review-launch.js?v=kinovar-release-20261204-1',src).href;script.dataset.version='kinovar-release-20261204-1';document.head.append(script);
})();
