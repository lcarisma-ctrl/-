const fs=require('fs'),path=require('path');
const {JSDOM,VirtualConsole}=require('jsdom');
const HTML=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const dom=new JSDOM(HTML,{runScripts:'dangerously',url:'https://ttokttok.test/',virtualConsole:new VirtualConsole(),pretendToBeVisual:true,
 beforeParse(w){ w.fetch=(u,o)=>Promise.resolve({ok:true,status:200,text:()=>Promise.resolve('{}')}); }});
setTimeout(async()=>{
 const d=dom.window.document,w=dom.window;
 d.getElementById('gateCta').click();
 await new Promise(r=>setTimeout(r,80));
 const p=d.getElementById('suPhone');
 p.value='01092188577'; p.dispatchEvent(new w.Event('input',{bubbles:true}));
 console.log('value after input', JSON.stringify(p.value));
 console.log('regex ok?', /^01[016789][0-9]{7,8}$/.test('01092188577'));
 const res = w.__ttokttokSignup61;
 console.log('hook', JSON.stringify(res));
},600);
