const fs=require('fs'),path=require('path');
const {JSDOM,VirtualConsole}=require('jsdom');
const ROOT=path.dirname(__dirname);
const HTML=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
const errs=[];
const vc=new VirtualConsole();
vc.on('jsdomError',e=>{if(!/Not implemented/.test(e.message))errs.push(e.message)});
vc.on('error',(...a)=>errs.push(a.join(' ')));
const dom=new JSDOM(HTML,{runScripts:'dangerously',pretendToBeVisual:true,url:'https://ttokttok.test/',virtualConsole:vc});
const w=dom.window,d=w.document;
setTimeout(()=>{
  console.log('errors', errs.slice(0,5));
  console.log('rail', d.querySelectorAll('#hs97Track .hs97-card').length, 'dots', d.querySelectorAll('#hs97Dots .hs97-dot').length);
  console.log('rail3 text', (d.querySelectorAll('#hs97Track .hs97-card')[2]||{}).textContent);
  console.log('point', d.querySelector('#mpPoint97v').textContent);
  console.log('book', d.querySelector('#mpBookCount').textContent, 'pass', d.querySelector('#mpPassLeft').textContent);
  // open pass sheet
  d.querySelector('#hs97Buy').dispatchEvent(new w.MouseEvent('click',{bubbles:true}));
  console.log('sheet open', d.querySelector('#pass97Sheet').classList.contains('is-open'));
  // choose consult
  d.querySelector('[data-ps97-method="consult"]').dispatchEvent(new w.MouseEvent('click',{bubbles:true}));
  console.log('method consult on', d.querySelector('[data-ps97-method="consult"]').classList.contains('is-on'));
  d.querySelector('#ps97Buy').dispatchEvent(new w.MouseEvent('click',{bubbles:true}));
  console.log('done?', !!d.querySelector('.ps97-done'), 'point after', d.querySelector('#mpPoint97v').textContent, 'pass after', d.querySelector('#mpPassLeft').textContent);
  console.log('receipt', (JSON.parse(w.localStorage.getItem('ttokttok_account_v3')||'{}').receipts||[])[0]);
  console.log('passes', (JSON.parse(w.localStorage.getItem('ttokttok_account_v3')||'{}').passes||[]).map(p=>p.passId+':'+p.remaining).join(','));
  process.exit(0);
},1500);
