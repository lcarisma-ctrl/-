import os, json
from playwright.sync_api import sync_playwright
ROOT="/workspace/work/ttokttok-v80"
URL="file://"+ROOT+"/index.html?auth=demo&intro=0&skipTutorial=1"
BUCKETS=[320,340,360,375,390,414,430,768,1024,1100,1200,1280]
SCALES=["md","lg","xl"]
out={}
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
    for w in BUCKETS:
        row=[]
        for sc in SCALES:
            ctx=b.new_context(viewport={"width":w,"height":900}, is_mobile=w<500, has_touch=w<500, locale="ko-KR")
            if sc!="md":
                ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s')}catch(e){}" % sc)
            pg=ctx.new_page(); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted===true"); pg.wait_for_timeout(300)
            if pg.evaluate("() => { const g=document.getElementById('entryGate'); return !!g && g.classList.contains('is-open'); }"):
                pg.evaluate("""() => { const b=document.querySelector('#gateRoles [data-login="customer"]'); if(b) b.click(); }""")
                pg.wait_for_timeout(1300)
            pg.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
            pg.wait_for_timeout(800)
            row.append(pg.evaluate("""() => {
              const cs=[...document.querySelectorAll('#teacherList .teacher')].filter(c=>c.getBoundingClientRect().height>0);
              const hs=cs.map(c=>c.getBoundingClientRect().height);
              return hs.length? Math.round(hs.reduce((a,b)=>a+b,0)/hs.length):0; }"""))
            ctx.close()
        out[w]=row
        print(w,row,flush=True)
    b.close()
print("JSON", json.dumps(out))
