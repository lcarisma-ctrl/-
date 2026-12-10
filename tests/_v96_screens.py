import os,json,sys
os.environ.setdefault("LD_LIBRARY_PATH","/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL="file://"+os.path.join(ROOT,"index.html")+"?auth=demo&intro=0&skipTutorial=1"
SEED="""
try{ localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'admin.token',phone:'010-****-8577',trust_until:Math.floor(Date.now()/1000)+86400})); }catch(e){}
var _f=window.fetch; window.fetch=function(u,o){try{if(String(u).indexOf('sslip.io')>=0)return Promise.resolve({ok:true,json:function(){return Promise.resolve({ok:true,admin:true,phone:'010-****-8577'})}});}catch(e){}return _f.apply(this,arguments);};
"""
res={}
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
    ctx=b.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,locale="ko-KR")
    ctx.add_init_script(SEED)
    pg=ctx.new_page(); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true",timeout=20000); pg.wait_for_timeout(500)
    pg.eval_on_selector('[data-login="customer"]',"e=>e.click()"); pg.wait_for_timeout(700)
    pg.evaluate("()=>document.querySelector('#rolePill').click()"); pg.wait_for_timeout(250)
    pg.evaluate("()=>document.querySelector('#roleSheet [data-role-switch=\"therapist\"]').click()"); pg.wait_for_timeout(800)
    pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]',"e=>e.click()"); pg.wait_for_timeout(600)
    res["journal"]=pg.evaluate("()=>Math.round(document.getElementById('screen-tp-journal').scrollHeight)")
    pg.evaluate("()=>document.querySelector('#rolePill').click()"); pg.wait_for_timeout(250)
    pg.evaluate("()=>document.querySelector('#roleSheet [data-role-switch=\"admin\"]').click()"); pg.wait_for_timeout(900)
    res["adminToday"]=pg.evaluate("()=>Math.round(document.getElementById('screen-admin').scrollHeight)")
    pg.eval_on_selector('#adminSeg88 [data-s88="admin:settle"]',"e=>e.click()"); pg.wait_for_timeout(700)
    res["settleBoxH"]=pg.evaluate("()=>Math.round(document.getElementById('adminSettle81').getBoundingClientRect().height)")
    res["adminSettleScreen"]=pg.evaluate("()=>Math.round(document.getElementById('screen-admin').scrollHeight)")
    b.close()
print(json.dumps(res,ensure_ascii=False))
