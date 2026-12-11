const fs=require('fs'),path=require('path');
const {JSDOM}=require('jsdom');
const ROOT=path.dirname(__dirname);
const HTML=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
console.log('index has TT97 def:', (HTML.match(/var TT97 = \(function/g)||[]).length);
const dom=new JSDOM(HTML,{runScripts:'dangerously',pretendToBeVisual:true,url:'https://ttokttok.test/'});
const w=dom.window,d=w.document;
setTimeout(()=>{
  console.log('rail after boot', d.querySelectorAll('#hs97Track .hs97-card').length);
  try { w.__ttokttokV97.homeRail(); } catch(e){ console.log('ERR', e.name, e.message); console.log(e.stack.split('\n').slice(0,3).join('\n')); }
  console.log('rail now', d.querySelectorAll('#hs97Track .hs97-card').length);
  process.exit(0);
},1600);
