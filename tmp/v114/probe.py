import json, os
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright
ROOT="/workspace/work/ttokttok-v80"
URL="file://"+ROOT+"/index.html?intro=0&skipTutorial=1"
JS = """() => {
 const cs=(s,props)=>{const e=document.querySelector(s); if(!e) return 'NONE'; const c=getComputedStyle(e); const o={}; props.forEach(p=>o[p]=c[p]); return o;};
 const r=(s)=>{const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect(); return [Math.round(b.top),Math.round(b.bottom),Math.round(b.width),Math.round(b.height)];};
 const kids=[...document.querySelectorAll('.auth64-body > *')].map(e=>[(e.id||e.className),Math.round(e.getBoundingClientRect().height),getComputedStyle(e).display]);
 const ph=[...document.querySelectorAll('.ph107 > *')].map(e=>[e.id||e.className,Math.round(e.getBoundingClientRect().height),getComputedStyle(e).display]);
 return {input:cs('#suPhone',['backgroundColor','borderTopWidth','borderTopColor','borderRadius','fontSize']),
   mark:cs('.auth64-mark',['width','height']), img:cs('.auth64-mark img',['width','height']),
   title:cs('.auth64-title',['fontSize','fontWeight']), sub:cs('.auth64-desc',['fontSize']),
   cta:cs('#suSend',['backgroundColor','color','minHeight','height','marginTop','borderRadius']),
   flow:cs('#signupFlow',['display','flexDirection','height']), sec:cs('#signupFlow [data-su-step="1"]',['display','height','flexGrow']),
   body:cs('.auth64-body',['display','flexDirection','height','paddingBottom']),
   kids:kids, ph:ph, boxes:{body:r('.auth64-body'),ph:r('.ph107'),flow:r('#signupFlow'),cta:r('#suSend')},
   prog:cs('#signupFlow .su-prog',['display','height','marginLeft']), progbox:r('#signupFlow .su-prog')};}"""
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files"])
    for W,H,mob,name,click in [(390,844,True,'signup','#gateCta'),(390,844,True,'login','#gateSignupLink'),(667,375,True,'land','#gateCta')]:
        ctx=b.new_context(viewport={"width":W,"height":H},is_mobile=mob,has_touch=mob,locale="ko-KR")
        page=ctx.new_page()
        def h(route):
            u=route.request.url
            if "/api/otp/send" in u: return route.fulfill(status=200,body=json.dumps({"ok":True,"expires_in":180,"resend_in":60}),headers={"content-type":"application/json"})
            return route.fulfill(status=200,body="[]",headers={"content-type":"application/json"})
        page.route("**/api/otp/**",h)
        page.goto(URL); page.wait_for_function("window.__ttokttokBooted === true",timeout=25000)
        page.wait_for_timeout(300)
        page.eval_on_selector(click,"el=>el.click()"); page.wait_for_timeout(700)
        print(name,'STEP1',json.dumps(page.evaluate(JS),ensure_ascii=False))
        if name!='login':
            page.fill("#suPhone","010-3348-8577"); page.eval_on_selector("#suSend","el=>el.click()"); page.wait_for_timeout(900)
            print(name,'STEP2',json.dumps(page.evaluate(JS),ensure_ascii=False))
        ctx.close()
    b.close()
