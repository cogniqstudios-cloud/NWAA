'use strict';
const get=id=>document.getElementById(id);
const cfg=window.NWAA_LINKS||{};
function respondent(s){
 try {
 const u=new URL(s);
 if(u.protocol!=='https:'||u.username||u.password)return '';
 if((u.host==='forms.gle'&&/^\/[\w-]+\/?$/.test(u.pathname))||
    (u.host==='docs.google.com'&&/^\/forms\/d\/(e\/)?[\w-]+\/viewform\/?$/.test(u.pathname)))return u.origin+u.pathname;
 } catch{}
 return '';
}
document.querySelectorAll('img[data-art]').forEach(im=>{
 const show=()=>{if(im.naturalWidth)im.classList.add('ready')};im.onload=show;show();
});
const form=respondent(cfg.application);
if(form){
 get('closed').hidden=true;
 document.querySelectorAll('[data-apply]').forEach(a=>{a.href=form;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Apply now ↗';a.hidden=false});
}
const titles=['Airway management','Breathing and ventilation','Circulation and haemodynamics','Advanced cardiology'];
const starts=[1,26,46,74,110];
const allPages=window.NWAA_PAGES={};
const links=[...document.querySelectorAll('[data-course]')];
const storageKey='nwaa-read-v1-';
function read(i){try{return +(localStorage.getItem(storageKey+i)||0)}catch{return 0}}
function bookmark(i){const n=read(i);return Number.isInteger(n)&&n>=starts[i]&&n<starts[i+1]?n:starts[i]}
function refresh(){
 links.forEach((a,i)=>{
 const p=bookmark(i);a.href='#lesson-'+(i+1)+'-'+p;
 a.textContent=p===starts[i]?'Start lesson →':'Resume · '+(p-starts[i]+1)+'/'+(starts[i+1]-starts[i])+' →';
 });
}
const reader=get('reader'),img=get('pageImage'),catalogue=get('modules');
let moduleIndex=0,page=0;
function move(p){location.hash='lesson-'+(moduleIndex+1)+'-'+p}
function load(n){
 const group=Math.floor((n-1)/6);
 const show=()=>{
 if(n!==page)return;
 if(!allPages[n])return fail();
 img.src='data:image/png;base64,'+allPages[n];img.hidden=false;
 get('waiting').hidden=true;
 };
 function fail(){if(page===n){get('waiting').textContent='Page unavailable. Check the pages folder or try refreshing.';get('waiting').hidden=false}}
 if(allPages[n])return show();
 const s=document.createElement('script');s.src='pages/set'+group+'.js';s.onload=show;s.onerror=fail;document.head.append(s)
}
function route(){
 const match=/^#lesson-([1-4])-(\d{1,3})$/.exec(location.hash);
 if(!match){reader.hidden=true;page=0;return}
 moduleIndex=+match[1]-1;
 const start=starts[moduleIndex],end=starts[moduleIndex+1]-1;
 page=Math.min(end,Math.max(start,+match[2]));
 try{localStorage.setItem(storageKey+moduleIndex,page)}catch{get('storageWarning').hidden=false}
 refresh();
 reader.hidden=false;
 get('lessonTitle').textContent=titles[moduleIndex];
 get('where').textContent='Module '+(moduleIndex+1)+' · Page '+(page-start+1)+' of '+(end-start+1);
 get('prev').disabled=page===start;get('next').hidden=page===end;
 get('position').max=end-start+1;get('position').value=page-start+1;
 get('jump').replaceChildren();
 for(let j=start;j<=end;j++)get('jump').add(new Option('Page '+(j-start+1),j,false,j===page));
 img.alt='Ready to HEMS, original page '+page;
 img.hidden=true;get('waiting').textContent='Loading lesson…';get('waiting').hidden=false;
 get('frame').classList.remove('zoom');get('zoom').textContent='Zoom in';
 get('check').hidden=page!==end;
 const exam=respondent(cfg['module'+(moduleIndex+1)]);
 get('exam').hidden=!exam;get('notYet').hidden=!!exam;
 get('exam').removeAttribute('href');
 if(exam)get('exam').href=exam;
 get('exam').textContent='Open Module '+(moduleIndex+1)+' exam ↗';
 load(page);
 reader.scrollIntoView({block:'start',behavior:'instant'});
}
get('prev').onclick=()=>move(page-1);get('next').onclick=()=>move(page+1);
get('jump').onchange=e=>move(+e.target.value);
get('zoom').onclick=e=>{e.target.textContent=get('frame').classList.toggle('zoom')?'Fit to screen':'Zoom in'};
get('clear').onclick=()=>{
 if(!confirm('Clear lesson bookmarks on this browser? Your submitted exams will stay with staff.'))return;
 try{titles.forEach((_,i)=>localStorage.removeItem(storageKey+i));refresh();get('clear').textContent='Bookmarks cleared'}catch{get('storageWarning').hidden=false}
};
addEventListener('hashchange',()=>{route();if(location.hash==='#modules')catalogue.scrollIntoView()});
addEventListener('keydown',e=>{
 if(reader.hidden||e.target.closest('input,select,button,a')||e.altKey||e.ctrlKey||e.metaKey)return;
 if(e.key==='ArrowRight'&&page<starts[moduleIndex+1]-1)move(page+1);
 if(e.key==='ArrowLeft'&&page>starts[moduleIndex])move(page-1);
});
refresh();route();


const cases = [
  [
    "Your team wants to review airway equipment. Where should they start?",
    [
      "Advanced cardiology",
      "Airway management",
      "Circulation and haemodynamics",
    ],
    1,
    "Module 1 introduces airway equipment and terminology.",
  ],
  [
    "Which lesson would you open to review a capnography waveform?",
    ["Breathing and ventilation", "Advanced cardiology", "Airway management"],
    0,
    "Module 2 covers respiratory mechanics and capnography.",
  ],
  [
    "Which topic belongs in the circulation module?",
    ["ECG lead groups", "Airway equipment", "Tissue perfusion"],
    2,
    "Module 3 covers cardiac output, perfusion and shock.",
  ],
  [
    "Your instructor asks you to revisit cardiac conduction. Which module should you open?",
    ["Module 4", "Module 1", "Module 2"],
    0,
    "Advanced cardiology is the fourth module.",
  ],
];
let step = 0,
  points = 0;
const el = (id) => document.getElementById(id),
  forward = el("nextPractice");
function practice() {
  let [prompt, options, correct, explanation] = cases[step];
  el("step").textContent =
    "Course tour  /  " + (step + 1) + " of " + cases.length;
  el("question").textContent = prompt;
  el("response").textContent = "";
  el("answers").replaceChildren();
  forward.hidden = true;
  options.forEach((name, i) => {
    const b = document.createElement("button");
    b.className = "choice";
    b.textContent = name;
    b.onclick = () => {
      const ok = i === correct;
      if (ok) points++;
      const all = el("answers").children;
      for (const a of all) a.disabled = true;
      all[correct].classList.add("correct");
      if (!ok) b.classList.add("missed");
      const last = step === cases.length - 1;
      el("response").textContent =
        (ok ? "Correct. " : "Try reviewing this topic. ") +
        explanation +
        (last ? " You scored " + points + " out of " + cases.length + "." : "");
      forward.textContent = last ? "Try again" : "Next question →";
      forward.hidden = false;
      forward.focus({ preventScroll: true });
    };
    el("answers").append(b);
  });
}
forward.onclick = () => {
  step++;
  if (step === cases.length) {
    step = 0;
    points = 0;
  }
  practice();
  el("question").focus({ preventScroll: true });
};
practice();
