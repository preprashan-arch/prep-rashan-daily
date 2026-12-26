(async()=>{const ID='__ID__',OVR='__FULL__',DRY='__DRY__'==='1',ALLPPT='__ALLPPT__'==='1',ED0='__ED__',S=ms=>new Promise(r=>setTimeout(r,ms));
for(let i=0;i<30&&!location.href.includes(ID);i++)await S(300);if(!location.href.includes(ID))return JSON.stringify({id:ID,result:'WRONG-PAGE'});
let d;for(let i=0;i<40;i++){d=document.querySelector('[aria-label^="Tell viewers"]');if(d&&d.innerText.trim())break;await S(400);}await S(800);
const desc=d?.innerText||'',title=document.querySelector('[aria-label^="Add a title"]')?.innerText||'';
const descFull=(desc.match(/Full (?:video|lecture): https:\/\/youtu\.be\/([\w-]{11})/)||[])[1],vid=(desc.match(/Video: https:\/\/youtu\.be\/([\w-]{11})/)||[])[1];
const full=/^[\w-]{11}$/.test(OVR)?OVR:(descFull||vid),src=/^[\w-]{11}$/.test(OVR)?'given':descFull?'Full video line':vid?'Video line':'';
const kind=/Concept:/i.test(title)?'concept':/Answer Explained/i.test(title)?'answer':/\bMCQ:/.test(title)?'question':'';
const KOK={concept:t=>!/MCQ/i.test(t),answer:t=>/Explain/i.test(t),question:t=>/MCQ/i.test(t)&&!/Explain/i.test(t)};
const T=()=>[...document.querySelectorAll('ytcp-dropdown-trigger,ytcp-text-dropdown-trigger')].filter(e=>e.offsetParent&&/^Related video/.test(e.innerText||'')),R=()=>T().map(e=>e.innerText.replace(/\n/g,' | ')).sort((a,b)=>b.length-a.length)[0]||'';
const DT=s=>((s||'').match(/\b(\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4})\b/)||[])[1]||'';
const o={id:ID,title,full,src,kind,vid,cur:R()},U=()=>{const b=[...document.querySelectorAll('ytcp-button,button')].find(e=>e.offsetParent&&(e.innerText||'').trim()==='Undo changes');if(b)b.click()};
const close=async()=>{const x=[...document.querySelectorAll('[aria-label="Close"],#close-button')].find(e=>e.offsetParent);if(x)x.click();await S(800);U()};
try{if(!full){o.result='NO-FULL-LINK';return JSON.stringify(o)}
 T()[0].click();await S(2000);const G=()=>[...document.querySelectorAll('input')].find(e=>e.offsetParent&&(e.getAttribute('aria-label')==='Search your videos'||e.placeholder==='Search your videos'));for(let i=0;i<15&&!G();i++)await S(400);
 const C=()=>[...document.querySelectorAll('ytcp-entity-card')].filter(e=>e.offsetParent),Q=async q=>{const n=G();n.focus();n.value=q;n.dispatchEvent(new Event('input',{bubbles:true}));n.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',keyCode:13,bubbles:true}));await S(2800);if(C().length!==1)await S(3000);return C()},X=c=>c.length===1?c[0].innerText.replace(/\n/g,' ').slice(0,110):'n='+c.length;
 if(vid&&vid!==full)o.vidTitle=X(await Q(vid));const c=await Q(full);o.fullTitle=X(c);
 const sd=DT(title)||DT(ED0),bad=[o.vidTitle,o.fullTitle].filter(t=>t&&!/^n=/.test(t)&&DT(t)&&DT(t)!==sd);o.dateCheck=bad.length?'LINK-DATE-MISMATCH':'ok';o.videoCheck=(vid&&descFull&&vid!==descFull)?'VIDEO-LINK-NOT-OWN':'ok';
 o.kindCheck=c.length!==1?'n/a':ALLPPT?(KOK.concept(o.fullTitle)?'ok':'KIND-MISMATCH'):(!kind?'n/a':(KOK[kind](o.fullTitle)?'ok':'KIND-MISMATCH'));
 if(!/\| None$/.test(o.cur)){await close();o.result='SKIP-already-set';return JSON.stringify(o)}
 if(c.length!==1){await close();o.result='FULL-NOT-FOUND';return JSON.stringify(o)}
 if(o.kindCheck==='KIND-MISMATCH'){await close();o.result='HELD-KIND-MISMATCH';return JSON.stringify(o)}
 o.dateFrom=DT(title)?'title':DT(ED0)?'edition':'none';
 if(sd&&DT(o.fullTitle)&&DT(o.fullTitle)!==sd){await close();o.result='HELD-DATE-MISMATCH';return JSON.stringify(o)}
 if(DRY){await close();o.result='DRY-WOULD-SET';return JSON.stringify(o)}
 const ft=c[0].innerText.split('\n')[0].trim().slice(0,40);for(let k=0;k<3&&!R().includes(ft);k++){(C()[0]||c[0]).click();await S(1800)}o.after=R();
 if(!o.after.includes(ft)){await close();o.result='SELECT-FAILED';return JSON.stringify(o)}
 const s=document.querySelector('#save');s.click();let ok=0;for(let i=0;i<24;i++){await S(500);if(s.hasAttribute('disabled')||s.getAttribute('aria-disabled')==='true'){ok=1;break}}
 o.result=ok?'SAVED':'SAVE-FAILED';if(!ok)U()}catch(e){o.result='ERR '+e;U()}
return JSON.stringify(o)})()
