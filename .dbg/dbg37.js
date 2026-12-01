const fs=require('fs'),path=require('path');
const {JSDOM,VirtualConsole}=require('jsdom');
const HTML=fs.readFileSync(path.join('/workspace/work/ttokttok-ci-push','index.html'),'utf8');
const vc=new VirtualConsole();
const dom=new JSDOM(HTML,{runScripts:'dangerously',url:'https://ttokttok.test/',virtualConsole:vc,pretendToBeVisual:true});
setTimeout(()=>{
  const d=dom.window.document,w=dom.window;
  d.getElementById('gateCta').click();
  setTimeout(()=>{
    const gp=d.getElementById('gatePhone');
    console.log('sheet open', d.getElementById('gateSheet').classList.contains('is-open'));
    console.log('activeElement', d.activeElement && (d.activeElement.id||d.activeElement.className));
    console.log('gatePhoneBlock hidden', d.getElementById('gatePhoneBlock').hidden);
    gp.value='010';
    gp.dispatchEvent(new w.Event('input',{bubbles:true}));
    console.log('after input aria-invalid', gp.getAttribute('aria-invalid'), 'value', gp.value);
    gp.blur();
    console.log('after blur aria-invalid', gp.getAttribute('aria-invalid'), 'err', d.getElementById('gatePhoneErr').textContent);
    console.log('js errors?', dom.window.__errs || '');
  },120);
},600);
