"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const root=path.resolve(__dirname,".."),read=p=>fs.readFileSync(path.join(root,p),"utf8");
const base="subjects/liturgics/2027/";
const manifest=JSON.parse(read("_data/liturgics_trainers_2027.json"));
const engine=read("assets/js/liturgics-pyramid.js");
const runner=read("assets/js/liturgics-sequence.js");
assert.equal(manifest.questions.length,15,"Official exam must contain fifteen practical tickets");
assert.deepEqual(manifest.questions.map(q=>q.number),Array.from({length:15},(_,i)=>i+1));
new Function(engine);new Function(runner);
function section(s,from,to){const i=s.indexOf(from),j=s.indexOf(to,i+from.length);assert.ok(i>=0&&j>i,"Missing real engine section: "+from);return s.slice(i,j)}
const diagCode=section(engine,"function diagnose(){",'\ndocument.getElementById("checkBtn")');
const hintCode=section(engine,"function hintProblem(){",'\nif(canHint)hintButton');
const validCode=section(engine,"function validSaved(s){",'\nfunction persist()');
const diagnoseFactory=new Function("pyramid","required","dataById","isDiagnostic","game","serviceMode","bookSelect","const canHint=game.hints!==false, bookQuestion=game.bookQuestion;\n"+diagCode+"\n"+hintCode+"\nreturn {diagnose:diagnose(),hint:hintProblem()};");
const savedFactory=new Function("dataById","DATA",validCode+"\nreturn validSaved;");
const lessonThree=JSON.parse(read("_data/liturgics_lesson_03.json"));
const lessonFive=JSON.parse(read("_data/liturgics_lesson_05.json"));
assert.deepEqual(Object.keys(lessonFive.cases),["proskomedia","catechumens","anaphora","whole","basil","thursday"]);
for(const lesson of [lessonThree,lessonFive])for(const exercise of Object.values(lesson.cases)){
 const cards=new Map([...exercise.order,...exercise.extra].map(id=>[id,{
  ...lesson.compositions[id],
  extra:exercise.extra.includes(id)
 }]));
 assert.ok([...cards.values()].every(card=>card.name&&card.explanation));
 assert.equal(cards.size, exercise.order.length+exercise.extra.length);
 assert.ok(Object.hasOwn(exercise.bookQuestion.choices,exercise.bookQuestion.answer));
 const tryAnswer=book=>diagnoseFactory(exercise.order,exercise.order,cards,false,exercise,true,{value:book});
 assert.equal(tryAnswer("").diagnose.correct,false,"The exercise must check the book choice too");
 assert.deepEqual(tryAnswer("").diagnose.errors.map(error=>error.kind),["book"]);
 const wrongBook=Object.keys(exercise.bookQuestion.choices).find(book=>book!==exercise.bookQuestion.answer);
 if(lesson===lessonFive)assert.match(tryAnswer(wrongBook).diagnose.errors[0].message,/молитвы/);
 assert.equal(tryAnswer(wrongBook).diagnose.correct,false,"A wrong book must fail an otherwise correct answer");
 assert.equal(tryAnswer(exercise.bookQuestion.answer).diagnose.correct,true);
}
const allCases=[];
for(const q of manifest.questions){
 assert.ok(q.title&&q.cases.length>0,"Missing game "+q.number);
 assert.equal(q.cases.filter(c=>c.mode==="assembly").length,[1,2,3,4,5,6,7,8,9,10].includes(q.number)?4:1,"Stages 8–12 provide three additional assembly variants to tickets 1–10");
 for(const c of q.cases){
  const page=read(base+c.path);
  const sourceMatch=page.match(/data-case="data\/([^"]+\.json)"/);
  assert.ok(sourceMatch,"Missing case JSON in "+c.path);
  assert.equal(c.data_path,"sandbox-pyramid/data/"+sourceMatch[1],"Source path and manifest mismatch");
  const data=JSON.parse(read(base+c.data_path)),id=String(q.number).padStart(2,"0");
  assert.equal(data.case_id,c.case_id);
  assert.equal(data.version,c.version);
  assert.equal(data.question,q.number);
  assert.equal(data.mode,c.mode);
  assert.equal(data.assessment,"training_check","Never label non-certified keys as exam scoring");
  assert.equal(data.l3,"../q"+id+"-l3.html","L3 must belong to the same official ticket");
  assert.ok(fs.existsSync(path.join(root,base,"q"+id+"-l3.md")),"Missing L3 answer");
  assert.ok(page.includes('id="swapBtn"')&&page.includes('id="hintBtn"')&&page.includes('id="checkBtn"')&&page.includes('id="resetBtn"'));
  assert.ok(page.includes("assets/js/liturgics-pyramid.js")&&page.includes("assets/css/liturgics-pyramid.css"));
  const ids=data.items.map(x=>x.id),required=data.items.filter(x=>!x.extra).map(x=>x.id),extra=data.items.filter(x=>x.extra).map(x=>x.id);
  assert.equal(new Set(ids).size,ids.length,"Duplicate brick IDs");
  assert.ok(required.length>=1&&extra.length>=1);
  assert.ok(data.items.every(x=>x.name&&x.detail&&x.id),"Unexplained bricks");
  const lookup=new Map(data.items.map(x=>[x.id,x]));
  const test=pyramid=>diagnoseFactory(pyramid,required,lookup,data.mode==="diagnostic",data,false);
  const good=test(required);
  assert.equal(good.diagnose.correct,true,"Correct sequence rejected: "+c.case_id);
  assert.equal(good.hint,null,"Correct sequence asks for hint: "+c.case_id);
  const missing=test(required.slice(1));
  assert.equal(missing.diagnose.correct,false);
  assert.ok(missing.diagnose.missing.length===1&&missing.hint.kind==="missing"&&missing.hint.lines.length===3);
  const extraCase=test([...required,extra[0]]);
  assert.equal(extraCase.diagnose.correct,false);
  assert.ok(extraCase.diagnose.extra.includes(extra[0])&&extraCase.hint.kind==="extra"&&extraCase.hint.lines.length===3);
  if(required.length>1){
   const swapped=[...required];[swapped[0],swapped[1]]=[swapped[1],swapped[0]];
   const wrong=test(swapped);
   assert.equal(wrong.diagnose.correct,false,"Permutation accepted: "+c.case_id);
   assert.ok(wrong.diagnose.misplaced.length&&wrong.hint.kind==="order"&&wrong.hint.lines.length===3);
  }
  const isValidSaved=savedFactory(lookup,data.items);
  assert.equal(isValidSaved({sand:extra,pyramid:required,layoutSwapped:true}),true,"Cannot restore correct saved attempt");
  assert.equal(isValidSaved({sand:extra,pyramid:required.slice(1)}),false,"Invalid saved progress accepted");
  assert.equal(isValidSaved({sand:[...extra,required[0]],pyramid:required}),false,"Duplicate saved brick accepted");
  assert.equal(isValidSaved({sand:["unrecognized"],pyramid:required}),false);
  if(data.mode==="diagnostic"){
    assert.ok(data.initialPyramid.length>0,"Error-correction task must start with a populated Pyramid");
    assert.equal(test(data.initialPyramid).diagnose.correct,false,"Error-correction case starts already solved");
  }else assert.deepEqual(data.initialPyramid,[],"Assembly must start with empty Pyramid");
  if(q.number===1&&c.mode==="assembly")assert.equal(data.sourceStatus,"task_scope_reviewed");
  if(q.number===9&&c.mode==="assembly")assert.equal(data.sourceStatus,"task_scope_reviewed");
  allCases.push({q:q.number,id:c.case_id,mode:c.mode,version:c.version,path:c.path});
 }
}
assert.equal(allCases.filter(x=>x.mode==="assembly").length,45);
assert.equal(allCases.filter(x=>x.mode==="diagnostic").length,16);
assert.equal(new Set(allCases.map(x=>x.version)).size,61,"Local progress keys must be unique");
assert.equal(manifest.variant_slots.length,45);
assert.equal(manifest.variant_slots.filter(x=>x.status==="published_training").length,45);
assert.equal(manifest.variant_slots.filter(x=>x.status!=="published_training").length,0);
assert.equal(manifest.variant_slots.filter(x=>x.status==="task_defined_key_pending").length,0);
assert.equal(manifest.variant_slots.find(x=>x.id==="lit-15-C").status,"published_training");
assert.equal(manifest.questions.flatMap(q=>q.cases).filter(c=>c.year).length,11);
for(const q of [1,4])for(const v of ["А","Б","В"]){const slot=manifest.variant_slots.find(x=>x.question===q&&x.variant===v),game=manifest.questions.find(x=>x.number===q).cases.find(c=>c.case_id===slot.case_id);assert.equal(slot.status,"published_training");assert.equal(game.mode,"assembly");assert.ok(!game.year,"Do not infer calendars");const data=JSON.parse(read(base+game.data_path));assert.equal(data.passport.task_scope_sufficient,true);assert.equal(data.initialPyramid.length,0);assert.ok(data.items.filter(x=>!x.extra).length>=6);}

// Stage 9: six independently keyed assembly cases; no invented fixed year or weekday.
for(const q of [9,10])for(const letter of ["А","Б","В"]){
 const slot=manifest.variant_slots.find(x=>x.question===q&&x.variant===letter);
 const game=manifest.questions.find(x=>x.number===q).cases.find(x=>x.case_id===slot.case_id);
 assert.equal(slot.status,"published_training");
 assert.equal(game.mode,"assembly");
 assert.ok(!game.year,"Stage 9 is not an automatic calendar");
 const d=JSON.parse(read(base+game.data_path));
 assert.equal(d.passport.task_scope_sufficient,true);
 assert.deepEqual(d.initialPyramid,[]);
 assert.ok(d.items.filter(i=>!i.extra).length>=7);
}
const v9a=JSON.parse(read(base+"sandbox-pyramid/data/lit09-assembly-a.json"));
assert.ok(v9a.items.some(i=>!i.extra&&i.detail.includes("3+3")));
const v9b=JSON.parse(read(base+"sandbox-pyramid/data/lit09-assembly-b.json"));
assert.ok(v9b.items.some(i=>!i.extra&&i.name.includes("паремии")));
const v9c=JSON.parse(read(base+"sandbox-pyramid/data/lit09-assembly-c.json"));
assert.ok(v9c.sources[0].includes("09_08"));
const v10c=JSON.parse(read(base+"sandbox-pyramid/data/lit10-assembly-c.json"));
assert.ok(v10c.items.some(i=>!i.extra&&i.name.includes("четверг")));

// Stage 10: independently published Q2/Q3 variants use only source-bounded rules.
for(const q of [2,3])for(const v of ["А","Б","В"]){
 const slot=manifest.variant_slots.find(s=>s.question===q&&s.variant===v);
 const c=manifest.questions.find(s=>s.number===q).cases.find(s=>s.case_id===slot.case_id);
 assert.equal(slot.status,"published_training");
 assert.equal(c.mode,"assembly");
 assert.ok(!c.year,"Do not infer a feast date/year");
 const d=JSON.parse(read(base+c.data_path));
 assert.equal(d.assessment,"training_check");
 assert.equal(d.passport.task_scope_sufficient,true);
 assert.deepEqual(d.initialPyramid,[]);
 assert.ok(d.items.filter(x=>!x.extra).length>=9);
}
const sundayExaltation=JSON.parse(read(base+"sandbox-pyramid/data/lit03-assembly-a.json"));
assert.ok(sundayExaltation.items.some(x=>!x.extra&&x.name.includes("не воскресное")&&x.detail.includes("не добавляется")));
assert.ok(sundayExaltation.items.some(x=>x.extra&&x.name.includes("воскресные стихиры")));
const feastTheotokos=JSON.parse(read(base+"sandbox-pyramid/data/lit03-assembly-c.json"));
assert.ok(feastTheotokos.items.some(x=>!x.extra&&x.detail.includes("соединяют")));

// Stage 11 — six source-scoped variants; source-grounded distinct keys.
for(const q of [5,6])for(const variant of ["А","Б","В"]){
 const slot=manifest.variant_slots.find(x=>x.question===q&&x.variant===variant);
 const c=manifest.questions.find(x=>x.number===q).cases.find(x=>x.case_id===slot.case_id);
 assert.equal(slot.status,"published_training");
 assert.equal(c.mode,"assembly");
 assert.ok(!c.year,"Stage 11 must not invent a date");
 const d=JSON.parse(read(base+c.data_path));
 assert.equal(d.assessment,"training_check");
 assert.equal(d.passport.task_scope_sufficient,true);
 assert.deepEqual(d.initialPyramid,[]);
 assert.ok(d.items.filter(x=>!x.extra).length>=8);
 assert.ok(d.items.filter(x=>x.extra).length>=3);
}
const lit5a=JSON.parse(read(base+"sandbox-pyramid/data/lit05-assembly-a.json"));
const lit5b=JSON.parse(read(base+"sandbox-pyramid/data/lit05-assembly-b.json"));
const lit5c=JSON.parse(read(base+"sandbox-pyramid/data/lit05-assembly-c.json"));
assert.ok(lit5a.items.some(x=>!x.extra&&x.detail.includes("ЛПД")));
assert.ok(lit5b.items.some(x=>!x.extra&&x.name.includes("храма 5")));
assert.ok(lit5c.sources[0].includes("05_15")&&lit5c.items.filter(x=>!x.extra&&x.name.includes("Акафиста")).length>=3);
const lit6a=JSON.parse(read(base+"sandbox-pyramid/data/lit06-assembly-a.json"));
const lit6b=JSON.parse(read(base+"sandbox-pyramid/data/lit06-assembly-b.json"));
const lit6c=JSON.parse(read(base+"sandbox-pyramid/data/lit06-assembly-c.json"));
assert.ok(lit6a.items.some(x=>!x.extra&&x.name.includes("Василия")));
assert.ok(lit6b.items.some(x=>!x.extra&&x.name.includes("Пятнадцать")));
assert.ok(lit6c.items.some(x=>!x.extra&&x.name.includes("второй день")));

// Stage 12: all 45 variant slots are published. Q7/Q8 keys do not invent calendars.
for(const q of [7,8])for(const v of ["А","Б","В"]){
 const slot=manifest.variant_slots.find(x=>x.question===q&&x.variant===v);
 const item=manifest.questions.find(x=>x.number===q).cases.find(x=>x.case_id===slot.case_id);
 assert.equal(slot.status,"published_training");
 assert.equal(item.mode,"assembly");
 assert.ok(!item.year,"No arbitrary calendar date");
 const d=JSON.parse(read(base+item.data_path));
 assert.equal(d.passport.task_scope_sufficient,true);
 assert.equal(d.passport.scope,"common_required_core_only");
 assert.equal(d.assessment,"training_check");
 assert.ok(d.items.filter(x=>!x.extra).length>=9);
 assert.ok(d.items.filter(x=>x.extra).length>=3);
 assert.deepEqual(d.initialPyramid,[]);
}
const q7a=JSON.parse(read(base+"sandbox-pyramid/data/lit07-assembly-a.json"));
const q7c=JSON.parse(read(base+"sandbox-pyramid/data/lit07-assembly-c.json"));
const q8a=JSON.parse(read(base+"sandbox-pyramid/data/lit08-assembly-a.json"));
const q8b=JSON.parse(read(base+"sandbox-pyramid/data/lit08-assembly-b.json"));
const q8c=JSON.parse(read(base+"sandbox-pyramid/data/lit08-assembly-c.json"));
assert.ok(q7a.items.some(x=>!x.extra&&x.detail.includes("глава 3")));
assert.ok(q7c.items.some(x=>!x.extra&&x.detail.includes("глава 34")));
assert.ok(q8a.items.some(x=>!x.extra&&x.name.includes("Пятница")));
assert.ok(q8b.items.some(x=>!x.extra&&x.name.includes("воды")));
assert.ok(q8c.items.some(x=>!x.extra&&x.name.includes("Триод")));
assert.ok(manifest.variant_slots.every(x=>x.status==="published_training"&&x.case_id));

const stage7=manifest.questions.find(q=>q.number===15).cases.find(c=>c.case_id==="lit15-diagnostic-c");
assert.ok(stage7&&stage7.mode==="diagnostic"&&stage7.variant==="В","Stage 7 C must be independently published");
const stage7Data=JSON.parse(read(base+stage7.data_path));
assert.equal(stage7Data.assessment,"training_check");
assert.deepEqual(stage7Data.items.filter(i=>!i.extra).map(i=>i.id),["fervent","catechumens","enlightened","faithful","entrance-gifts"]);
assert.deepEqual(stage7Data.initialPyramid,["fervent","catechumens","faithful","entrance-gifts"],"Precisely the prayers of the enlightened are omitted");
assert.ok(!stage7.year,"Stage 7 must not invent a calendar date");
assert.ok(stage7Data.items.find(i=>i.id==="enlightened").detail.includes("Крещению"));

// Verify actual engine hooks, not a second implementation of state updates.
assert.match(engine,/markChecked\(d\.correct\)/);
assert.ok(engine.match(/markChecked\(false\)/g).length>=3,"Changes, reset and invalid state must clear checked status");
assert.match(engine,/function showSuccessL3Link\(\)/);
assert.match(engine,/link\.href=L3/);
assert.match(engine,/hintState\.level=Math\.min\(3,hintState\.level\+1\)/);
assert.match(engine,/addEventListener\("touchstart",touchStart/);
assert.match(engine,/addEventListener\("pointerdown",pointerStart/);
assert.match(engine,/addEventListener\("keydown",keyboardStart/);
assert.match(engine,/examSequenceNavigation\(\)/);
// Check the native selections and stored sequences through a DOM-less runner harness.
class Elem {
 constructor(tag="div"){this.tagName=tag.toUpperCase();this.children=[];this.events={};this.textContent="";this.value="";this.checked=false;this.disabled=false;this.hidden=false;this.href="";this.className="";}
 append(...nodes){for(const n of nodes){this.children.push(n);if(this.tagName==="SELECT"&&n.tagName==="OPTION"&&!this.value)this.value=n.value}}
 replaceChildren(...nodes){this.children=[];this.append(...nodes)}
 addEventListener(name,fn){(this.events[name]??=[]).push(fn)}
 dispatch(name){for(const fn of this.events[name]||[])fn({target:this})}
 setAttribute(){}
 querySelectorAll(selector){
  const found=[];const walk=x=>{for(const child of x.children){if(child instanceof Elem){if(selector==="input"&&child.tagName==="INPUT"||selector==="input:checked"&&child.tagName==="INPUT"&&child.checked)found.push(child);walk(child)}}};walk(this);return found;
 }
 querySelector(selector){return this.querySelectorAll(selector)[0]||null}
 after(node){this.afterNode=node}
}
const fields={};
for(const id of ["liturgicsSequenceManifest","sequenceError","questionList","oneCase","mode12","startSelected","startOne","startAll","session","sessionSummary","sessionItems","continue","end"])fields[id]=new Elem(id==="oneCase"||id==="mode12"?"select":"div");
fields.liturgicsSequenceManifest.textContent=JSON.stringify(manifest);
const store=new Map();
const localStorage={getItem:k=>store.get(k)||null,setItem:(k,v)=>{store.set(k,String(v))},removeItem:k=>store.delete(k)};
const document={getElementById:id=>fields[id],createElement:tag=>new Elem(tag),createTextNode:text=>({textContent:text})};
const window={location:{href:"",search:""},events:{},addEventListener(name,fn){this.events[name]=fn}};
new Function("document","window","localStorage","confirm",runner)(document,window,localStorage,()=>true);
assert.equal(fields.oneCase.children.length,61,"Single-question list must offer all published variants");
assert.equal(fields.mode12.children.length,5,"Question 12 exposes assembly, diagnostic prototype and A/B/C cases");
assert.equal(fields.questionList.querySelectorAll("input").length,15);
fields.oneCase.value="lit12-diagnostic";fields.startOne.dispatch("click");
let current=JSON.parse(store.get("bpds-liturgics-sequence-v1"));
assert.equal(current.mode,"Один вопрос");
assert.equal(current.entries[0].case_id,"lit12-diagnostic","Diagnostic mode must be launchable on its own");
assert.ok(window.location.href.endsWith("q12-errors.html?sequence=1"));
for(const box of fields.questionList.querySelectorAll("input"))if(["1","9","12"].includes(box.value)){box.checked=true;box.dispatch("change")}
fields.mode12.value="lit12-diagnostic";assert.equal(fields.startSelected.disabled,false);
fields.startSelected.dispatch("click");
current=JSON.parse(store.get("bpds-liturgics-sequence-v1"));
assert.deepEqual(current.entries.map(x=>x.number),[1,9,12],"Selected sequence order");
assert.equal(current.entries[2].mode,"diagnostic");
fields.startAll.dispatch("click");
current=JSON.parse(store.get("bpds-liturgics-sequence-v1"));
assert.equal(current.entries.length,15);
assert.equal(current.entries.find(e=>e.number===12).mode,"diagnostic","Full sequence must respect q12 mode");
assert.equal(new Set(current.entries.map(x=>x.number)).size,15);
const q1=current.entries[0];
store.set("bpds-liturgics-checked-"+q1.case_id,JSON.stringify({version:q1.version,correct:true}));
window.events.pageshow();
assert.ok(fields.sessionSummary.textContent.includes("Проверено 1 из 15"));
assert.equal(fields.sessionItems.children.length,15);
assert.equal(fields.sessionItems.children[0].children[1].textContent,"Проверено");
fields.end.dispatch("click");
assert.equal(store.has("bpds-liturgics-sequence-v1"),false);
assert.equal(store.has("bpds-liturgics-checked-"+q1.case_id),true,"Ending program must preserve individual results");
// Verify game-page navigation with the exact navigation function from the shared engine.
const navCode=section(engine,"function examSequenceNavigation(){",'\nfunction shuffleVisual()');
const navFn=new Function("game","CASE_VERSION","window","localStorage","document","report","URLSearchParams",navCode+"\nreturn examSequenceNavigation;");
const selection={v:1,mode:"Выбранные вопросы",index:0,entries:allCases.filter(x=>[1,9,12].includes(x.q)&&x.mode==="assembly"&&(x.q!==1||x.id==="lit01-octoechos-weekday")&&(x.q!==9||x.id==="lit09-pentecostarion-weekday")).sort((a,b)=>a.q-b.q).map(x=>({number:x.q,case_id:x.id,version:x.version,path:x.path,mode:x.mode}))};
store.set("bpds-liturgics-sequence-v1",JSON.stringify(selection));
window.location.search="?sequence=1";
const report=new Elem();
navFn({question:9,case_id:selection.entries[1].case_id},selection.entries[1].version,window,localStorage,document,report,URLSearchParams)();
assert.ok(report.afterNode,"Game sequence navigation did not appear");
const nav=report.afterNode;
assert.equal(nav.children[0].textContent,"Билет 2 из 3");
assert.ok(nav.children.some(e=>e.href&&e.href.includes("q12-assembly.html?sequence=1")));
assert.ok(nav.children.some(e=>e.href&&e.href.includes("q01-assembly.html?sequence=1")));
assert.equal(JSON.parse(store.get("bpds-liturgics-sequence-v1")).index,1);
const plain=new Elem();window.location.search="";
navFn({question:9,case_id:selection.entries[1].case_id},selection.entries[1].version,window,localStorage,document,plain,URLSearchParams)();
assert.equal(plain.afterNode,undefined,"Single standalone game must not gain sequence controls");
// Ensure the rendered Jekyll page is generated from exactly the same case manifest.
const page=read(base+"trainers/sequence.html");
assert.match(page,/site\.data\.liturgics_trainers_2027 \| jsonify/);
assert.match(page,/global-navigation\.html/);
assert.match(read(base+"trainers/index.md"),/sequence\.html/);
console.log("PASS: 61 real keys and 45 audited slots; correct/missing/extra/order; three-stage hint; saved state; 15-select and q12 alternate; 1/selected/all; per-question checked progress; 3-ticket navigation; L3 links and task-scope review.");
