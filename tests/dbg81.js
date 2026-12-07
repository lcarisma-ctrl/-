const fs=require('fs'),path=require('path');const {JSDOM,VirtualConsole}=require('jsdom');
const HTML=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const vc=new VirtualConsole();
const d=new JSDOM(HTML,{runScripts:'dangerously',url:'https://x.test/?auth=demo&intro=0&skipTutorial=1',virtualConsole:vc,pretendToBeVisual:true,beforeParse(w){w.addEventListener('error',e=>{console.log('STACK', e.error && e.error.stack);});w.fetch=()=>Promise.resolve({ok:true,status:200,json:()=>Promise.resolve({ok:true,admin:false}),text:()=>Promise.resolve('{}')});w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){}})}});
setTimeout(()=>{console.log('done');},2000);
