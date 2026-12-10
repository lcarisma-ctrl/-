import os,json
os.environ.setdefault("LD_LIBRARY_PATH","/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright
URL="https://lcarisma-ctrl.github.io/-/?v=96&auth=demo&intro=0&skipTutorial=1"
OUT="/workspace/downloads/ttokttok-v96/"
SEED="""
try{ localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'admin.token',phone:'010-****-8577',trust_until:Math.floor(Date.now()/1000)+86400})); }catch(e){}
var _f=window.fetch; window.fetch=function(u,o){try{if(String(u).indexOf('sslip.io')>=0)return Promise.resolve({ok:true,json:function(){return Promise.resolve({ok:true,admin:true,phone:'010-****-8577'})}});}catch(e){}return _f.apply(this,arguments);};
"""
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox"])
    ctx=b.new_context(viewport={"width":390,"height":844},device_scale_factor=2,is_mobile=True,has_touch=True,locale="ko-KR")
    ctx.add_init_script(SEED)
    pg=ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL,wait_until="load"); pg.wait_for_function("window.__ttokttokBooted === true",timeout=30000); pg.wait_for_timeout(900)
    print("meta:", pg.evaluate("()=>document.querySelector('meta[name=app-version]').content"))
    pg.eval_on_selector('[data-login="customer"]',"e=>e.click()"); pg.wait_for_timeout(800)
    pg.evaluate("()=>document.querySelector('#rolePill').click()"); pg.wait_for_timeout(300)
    pg.evaluate("()=>document.querySelector('#roleSheet [data-role-switch=\"therapist\"]').click()"); pg.wait_for_timeout(900)
    pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]',"e=>e.click()"); pg.wait_for_timeout(700)
    print("patientChips:", pg.eval_on_selector_all("#qlPatient96 [data-qlpt96]","els=>els.length"), "focusChips:", pg.eval_on_selector_all("#qlFocus96 [data-qlfc96]","els=>els.length"))
    pg.tap('#qlFocus96 [data-qlfc96="균형·낙상 예방"]'); pg.wait_for_timeout(300)
    print("focusValue:", pg.eval_on_selector("#qlFocus","el=>el.value"))
    pg.evaluate("()=>document.querySelector('#qlFocus96').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT+"96-live-390-01-journal-chips.png")
    pg.eval_on_selector("#as81FollowBtn","e=>e.click()"); pg.wait_for_timeout(800)
    print("assess:", json.dumps(pg.evaluate("""()=>{const g=document.getElementById('as81Scales95');const c=g.querySelector('.as95-cell');const t=c.querySelector('.s95-track');
      return {cardW:Math.round(c.getBoundingClientRect().width), sliderW:Math.round(t.getBoundingClientRect().width), nav:document.getElementById('as81Nav95Txt').textContent, scroll:g.scrollWidth>g.clientWidth+2};}"""),ensure_ascii=False))
    pg.evaluate("()=>document.querySelector('#as81Scales95').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT+"96-live-390-02-assess-card.png")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
    pg.evaluate("()=>document.querySelector('#rolePill').click()"); pg.wait_for_timeout(300)
    pg.evaluate("()=>document.querySelector('#roleSheet [data-role-switch=\"admin\"]').click()"); pg.wait_for_timeout(1000)
    print("adminCards:", pg.eval_on_selector_all("#adminSum95Rail .sum95-c","els=>els.length"), json.dumps(pg.evaluate("()=>window.__ttokttokAdmin95||null"),ensure_ascii=False))
    pg.eval_on_selector('#adminSeg88 [data-s88="admin:settle"]',"e=>e.click()"); pg.wait_for_timeout(900)
    print("settle:", json.dumps(pg.evaluate("""()=>{const m=document.querySelectorAll('#as81SettleMonths96 [data-stl96-m]');
      return {months:m.length, labels:[...m].map(x=>x.textContent.trim()), rows:document.querySelectorAll('#adminSettle81 .as81-ledger-row').length,
              pager:(document.getElementById('as81SettlePager96')||{}).textContent};}"""),ensure_ascii=False))
    pg.evaluate("()=>document.querySelector('#as81SettleMonths96').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT+"96-live-390-03-settle-months.png")
    print("errors:", errs[:3])
    b.close()
