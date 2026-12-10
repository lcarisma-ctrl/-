import os,json
os.environ.setdefault("LD_LIBRARY_PATH","/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL="file://"+os.path.join(ROOT,"index.html")+"?auth=demo&intro=0&skipTutorial=1"
SEED="""
try{ localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'admin.token',phone:'010-****-8577',trust_until:Math.floor(Date.now()/1000)+86400})); }catch(e){}
var _f=window.fetch; window.fetch=function(u,o){try{if(String(u).indexOf('sslip.io')>=0)return Promise.resolve({ok:true,json:function(){return Promise.resolve({ok:true,admin:true,phone:'010-****-8577'})}});}catch(e){}return _f.apply(this,arguments);};
"""
out={}
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
    for w,h,mob in [(390,844,True),(1024,900,False)]:
        ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=1,is_mobile=mob,has_touch=mob,locale="ko-KR")
        ctx.add_init_script(SEED)
        pg=ctx.new_page(); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true",timeout=20000); pg.wait_for_timeout(500)
        pg.eval_on_selector('[data-login="customer"]',"e=>e.click()"); pg.wait_for_timeout(700)
        # therapist journal
        pg.evaluate("()=>document.querySelector('#rolePill').click()"); pg.wait_for_timeout(250)
        pg.evaluate("()=>document.querySelector('#roleSheet [data-role-switch=\"therapist\"]').click()"); pg.wait_for_timeout(800)
        pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]',"e=>e.click()"); pg.wait_for_timeout(600)
        out[str(w)]={
          "journalCard": pg.eval_on_selector("#tpQuickCard","el=>Math.round(el.getBoundingClientRect().height)"),
          "patientRail": pg.eval_on_selector("#qlPatient96","el=>Math.round(el.getBoundingClientRect().height)"),
          "focusRail": pg.eval_on_selector("#qlFocus96","el=>Math.round(el.getBoundingClientRect().height)"),
        }
        pg.eval_on_selector("#as81FollowBtn","e=>e.click()"); pg.wait_for_timeout(600)
        out[str(w)].update(pg.evaluate("""()=>{const g=document.getElementById('as81Scales95');const c=g.querySelector('.as95-cell');const t=c.querySelector('.s95-track');
          return {assessCardW:Math.round(c.getBoundingClientRect().width), assessSliderW:Math.round(t.getBoundingClientRect().width), assessScrollable: g.scrollWidth>g.clientWidth+2, nav: document.getElementById('as81Nav95Txt').textContent};}"""))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
        # admin
        pg.evaluate("()=>document.querySelector('#rolePill').click()"); pg.wait_for_timeout(250)
        pg.evaluate("()=>document.querySelector('#roleSheet [data-role-switch=\"admin\"]').click()"); pg.wait_for_timeout(900)
        out[str(w)].update(pg.evaluate("""()=>({railCards: document.querySelectorAll('#adminSum95Rail .sum95-c').length,
          railH: Math.round(document.querySelector('#adminSum95Rail').getBoundingClientRect().height)})"""))
        pg.eval_on_selector('#adminSeg88 [data-s88="admin:settle"]',"e=>e.click()"); pg.wait_for_timeout(700)
        out[str(w)].update(pg.evaluate("""()=>{const b=document.getElementById('adminSettle81');
          const rows=document.querySelectorAll('#adminSettle81 .as81-ledger-row').length;
          const pager=document.getElementById('as81SettlePager96');
          return {settleRows: rows, settleH: Math.round(b.getBoundingClientRect().height), settlePager: pager? pager.textContent.replace(/\\s+/g,' ').trim():null};}"""))
        ctx.close()
    b.close()
print(json.dumps(out,ensure_ascii=False,indent=1))
