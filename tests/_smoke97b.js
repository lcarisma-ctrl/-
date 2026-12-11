const fs=require('fs'),path=require('path');
const {JSDOM}=require('jsdom');
const ROOT=path.dirname(__dirname);
const HTML=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
const dom=new JSDOM(HTML,{runScripts:'dangerously',pretendToBeVisual:true,url:'https://ttokttok.test/'});
const w=dom.window,d=w.document;
setTimeout(()=>{
  try { w.__ttokttokV97.homeRail(); console.log('homeRail ok'); } catch(e){ console.log('homeRail err', e.message); }
  console.log('cards', d.querySelectorAll('#hs97Track .hs97-card').length);
  console.log('track html', (d.querySelector('#hs97Track')||{}).innerHTML ? d.querySelector('#hs97Track').innerHTML.slice(0,120) : 'EMPTY');
  try { w.__ttokttokV97.people(); console.log('people ok'); } catch(e){ console.log('people err', e.message); }
  console.log('people host', (d.querySelector('#chat97People')||{}).innerHTML);
  console.log('role', w.__ttGetAccount82 ? 'acc' : 'no');
  process.exit(0);
},1500);
