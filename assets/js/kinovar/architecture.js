/* Pure presentation policy; no learning state, network, or routing mutation. */
(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.KinovarArchitecture=api;})(typeof globalThis!=="undefined"?globalThis:this,function(){
"use strict";
const subjects=Object.freeze({nt:{name:"Новый Завет",large:"БЗ-06",small:"МЗ-04"},ot:{name:"Ветхий Завет",large:"БЗ-08",small:"МЗ-03"},oi:{name:"Общецерковная история",large:"БЗ-04",small:"МЗ-02"},rpc:{name:"История РПЦ",large:"БЗ-03",small:"МЗ-06"},dogmatics:{name:"Догматическое богословие",large:"БЗ-07",small:"МЗ-01"},liturgics:{name:"Литургика",large:"БЗ-06",small:"МЗ-05"}});
const types=Object.freeze({P01:"home",P02:"catalog",P03:"subject",P04:"redirect",P05:"answer",P06:"answer",P07:"answer",P08:"document",P09:"document",P10:"document",P11:"catalog",P12:"lesson",P13:"document",P14:"catalog",P15:"trainer",P16:"trainer",P17:"trainer",P18:"catalog",P19:"guided",P20:"guided",P21:"reference",P22:"reference",P23:"catalog",P24:"catalog",P25:"review",P26:"admin"});
const compact=new Set(["P08","P15","P16","P17","P19","P20","P21","P22"]), minimal=new Set(["P04","P25","P26"]);
function policy(p){
 if(!p||!Object.hasOwn(types,p.type))throw Error("Unknown page type");
 const s=subjects[p.subject], type=p.type, family=types[type];
 if(["P03","P05","P06","P07","P08","P09","P10","P11","P12","P13","P15","P16","P17","P19","P20","P21","P22"].includes(type)&&!s)throw Error("Subject required: "+type);
 const title=p.section||s?.name;
 if(!title||typeof title!=="string")throw Error("Section name required");
 let hero=null;
 if(type==="P01")hero="БЗ-10";
 else if(type==="P02"){hero=({subjects:"БЗ-09",materials:"БЗ-01",practice:"БЗ-05"})[p.variant];if(!hero)throw Error("Catalog variant required");}
 else if(type==="P03")hero=s.large;
 else if(type==="P14"||type==="P18")hero="БЗ-05";
 else if(type==="P23")hero="БЗ-01";
 else if(type==="P24")hero="БЗ-02";
 else if(!minimal.has(type))hero=s?.small||null;
 const level=({P05:"L3",P06:"L2",P07:"L1"})[type]||null;
 if(level&&(!Number.isInteger(p.number)||p.number<1||p.number>25||typeof p.question!=="string"||!p.question.trim()))throw Error("Official question and number required");
 let ending=null;
 if(type==="P05")ending="К-01";else if(type==="P06"||type==="P07")ending="К-03";else if(type==="P09"||type==="P10")ending="К-04";else if(p.completedCourse===true&&type==="P11")ending="К-02";else if(type==="P13"&&p.completeText===true)ending="К-01";else if(["P08","P12"].includes(type)&&p.completeText===true)ending=p.textKind==="method"?"К-04":"К-01";
 if(!ending&&["P01","P02","P03","P11","P14","P18","P23","P24"].includes(type))ending="К-02";
 const narrative=p.narrative===true&&(!["P04","P15","P16","P17","P19","P20","P21","P22","P25","P26"].includes(type));
 const density=minimal.has(type)?"minimal":compact.has(type)&&!p.completeText?"compact":"full";
 return Object.freeze({family,title,hero,level,ending,narrative,density,review:p.reviewAvailable===true&&type!=="P26",wide:["P16","P21","P22","P26"].includes(type)});
}
const boundaryCodes={section:"ОЛ-01",practice:"ОЛ-02",solution:"ОЛ-03",additional:"ОЛ-04",catalog:"ОЛ-05",sources:"ОЛ-06"};
function boundary(kind,{first=false,ending=false,work=false}={}){if(ending||work||((kind==="section"||kind==="catalog")&&first))return null;return boundaryCodes[kind]||null;}
return Object.freeze({subjects,types,policy,boundary});
});
