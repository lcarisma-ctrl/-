const fs=require('fs'),path=require('path');const {JSDOM,VirtualConsole}=require('jsdom');
const HTML=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const vc=new VirtualConsole();
const d=new JSDOM(HTML,{runScripts:'dangerously',url:'https://x.test/?auth=demo&intro=0&skipTutorial=1',virtualConsole:vc,pretendToBeVisual:true,beforeParse(w){w.fetch=()=>Promise.resolve({ok:true,status:200,json:()=>Promise.resolve({ok:true,admin:false}),text:()=>Promise.resolve('{}')});w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){}})}});
setTimeout(()=>{const w=d.window,doc=w.document;
 w.document.querySelector('.tabbtn[data-tab="tp-mypage"]').dispatchEvent(new w.MouseEvent('click',{bubbles:true}));
 setTimeout(()=>{
  const f=doc.querySelector('#tpAvailForm');
  console.log(JSON.stringify({day:f.querySelectorAll('[data-tp-day]').length,time:f.querySelectorAll('[data-tp-time]').length,field:f.querySelectorAll('[data-tp-field]').length,on:f.querySelectorAll('[data-tp-field].is-on').length,prov:!!doc.querySelector('#tpProvince'),dist:f.querySelectorAll('[data-tp-district]').length,dong:f.querySelectorAll('[data-tp-dong]').length,max:!!doc.querySelector('#tpMaxWeekly'),save:!!doc.querySelector('#tpAvailSave')}));
 },200);
},1500);
