const fs=require('fs'),path=require('path');
const {JSDOM}=require('jsdom');
const ROOT=path.dirname(__dirname);
const HTML=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
const errors=[];
const vc=new (require('jsdom').VirtualConsole)();
vc.on('jsdomError',e=>{if(!/Not implemented/.test(e.message))errors.push('jsdomError: '+e.message)});
vc.on('error',(...a)=>errors.push('console.error: '+a.join(' ')));
const dom=new JSDOM(HTML,{runScripts:'dangerously',pretendToBeVisual:true,url:'https://ttokttok.test/',virtualConsole:vc});
const w=dom.window,d=w.document;
setTimeout(()=>{
  console.log('booted', !!w.__ttokttokBooted);
  console.log('errors', errors.slice(0,8));
  console.log('version', d.querySelector('meta[name=app-version]').content);
  console.log('V97 hook', !!w.__ttokttokV97);
  console.log('rail cards', d.querySelectorAll('#hs97Track .hs97-card').length);
  console.log('rail dots', d.querySelectorAll('#hs97Dots .hs97-dot').length);
  console.log('mypoint', d.querySelector('#mpPoint97v') && d.querySelector('#mpPoint97v').textContent);
  console.log('mp links', d.querySelectorAll('.mp97-links button').length);
  console.log('chat people', d.querySelectorAll('#chat97People .ch97-row').length);
  console.log('cond', d.querySelector('#cond97') && d.querySelector('#cond97').textContent.slice(0,60));
  console.log('book buttons', d.querySelectorAll('[data-tbook97]').length);
  if (w.__ttokttokV97) {
    w.__ttokttokV97.openPass();
    console.log('pass sheet open', d.querySelector('#pass97Sheet').classList.contains('is-open'));
    console.log('pass body', (d.querySelector('#pass97Body').textContent||'').replace(/\s+/g,' ').slice(0,120));
  }
  process.exit(0);
},1400);
