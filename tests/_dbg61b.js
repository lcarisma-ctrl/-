const fs=require('fs'),path=require('path');
const {JSDOM,VirtualConsole}=require('jsdom');
const HTML=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const calls=[];
const dom=new JSDOM(HTML,{runScripts:'dangerously',url:'https://ttokttok.test/',virtualConsole:new VirtualConsole(),pretendToBeVisual:true,
 beforeParse(w){ w.fetch=(u,o)=>{calls.push({url:String(u),method:(o&&o.method)||'GET',body:o&&o.body?JSON.parse(o.body):null,headers:(o&&o.headers)||{}}); return Promise.resolve({ok:true,status:200,text:()=>Promise.resolve('{}')});}; }});
setTimeout(async()=>{
 const d=dom.window.document,w=dom.window;
 d.getElementById('gateCta').click();
 await new Promise(r=>setTimeout(r,80));
 const p=d.getElementById('suPhone');
 p.value='01092188577'; p.dispatchEvent(new w.Event('input',{bubbles:true}));
 d.getElementById('suSend').click();
 await new Promise(r=>setTimeout(r,120));
 console.log('calls', JSON.stringify(calls.map(c=>({u:c.url.replace(/^https:\/\/[^/]+/,''),b:c.body}))));
 console.log('step2 hidden', d.querySelector('#signupFlow [data-su-step="2"]').hidden);
 console.log('lead', d.getElementById('suCodeLead').textContent);
 console.log('timer', d.getElementById('suTimer').textContent, 'resend disabled', d.getElementById('suResend').disabled);
 console.log('err', d.getElementById('suPhoneErr').textContent);
},600);
