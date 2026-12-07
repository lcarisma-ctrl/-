const fs=require('fs'),path=require('path');const {JSDOM,VirtualConsole}=require('jsdom');
const HTML=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const vc=new VirtualConsole();vc.on('jsdomError',e=>console.log('ERR',e.message));vc.on('error',(...a)=>console.log('CERR',a.join(' ')));
const d=new JSDOM(HTML,{runScripts:'dangerously',url:'https://x.test/?auth=demo&intro=0&skipTutorial=1',virtualConsole:vc,pretendToBeVisual:true,beforeParse(w){w.fetch=()=>Promise.resolve({ok:true,status:200,json:()=>Promise.resolve({ok:true,admin:false}),text:()=>Promise.resolve('{}')});w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){}})}});
setTimeout(()=>{const w=d.window;console.log('booted',w.__ttokttokBooted,'fees',!!w.__ttokttokFees80,'rules',!!w.__ttokttokRules80);},2500);
