import os, json
from playwright.sync_api import sync_playwright
ROOT="/workspace/work/ttokttok-v80"
URL="file://"+ROOT+"/index.html?auth=demo&intro=0&skipTutorial=1"
def login(pg, role):
    pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted===true"); pg.wait_for_timeout(500)
    if pg.evaluate("() => { const g=document.getElementById('entryGate'); return !!g && g.classList.contains('is-open'); }"):
        pg.evaluate("(r)=>{const b=document.querySelector('#gateRoles [data-login=\"'+r+'\"]'); if(b)b.click();}", role)
        pg.wait_for_timeout(1600)
def h(pg, sel):
    return pg.evaluate("(s)=>{const e=document.querySelector(s); return e?Math.round(e.getBoundingClientRect().height):null}", sel)
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files"])
    ctx=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,locale="ko-KR",device_scale_factor=2)
    out={}
    pg=ctx.new_page(); login(pg,"therapist")
    out["teacher.home"]=h(pg,"#screen-tp-home")
    print("teacher.home hero/today/settle", h(pg,"#tpToday"), h(pg,"#tpSettle"), "cards", pg.evaluate("()=>[...document.querySelectorAll('#tpScheduleList .tp-sched')].map(c=>Math.round(c.getBoundingClientRect().height))"))
    pg.evaluate("()=>{const b=document.querySelector('[data-tab=\"tp-schedule\"]'); if(b)b.click();}"); pg.wait_for_timeout(500)
    out["teacher.schedule"]=h(pg,"#screen-tp-schedule")
    print("teacher.schedule req/card", pg.evaluate("()=>[...document.querySelectorAll('#tpReqListFull .req')].map(c=>Math.round(c.getBoundingClientRect().height))"), pg.evaluate("()=>[...document.querySelectorAll('#tpScheduleList .tp-sched')].map(c=>Math.round(c.getBoundingClientRect().height))"))
    pg.evaluate("()=>{const b=document.querySelector('.tabbar[data-mode=therapist] [data-tab=\"tp-journal\"]'); if(b)b.click();}"); pg.wait_for_timeout(500)
    out["teacher.journal"]=h(pg,"#screen-tp-journal")
    pg.evaluate("()=>{const b=document.querySelector('.tabbar[data-mode=therapist] [data-tab=\"tp-mypage\"]'); if(b)b.click();}"); pg.wait_for_timeout(500)
    out["teacher.mypage"]=h(pg,"#screen-tp-mypage")
    ctx.close()
    ctx=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,locale="ko-KR",device_scale_factor=2)
    pg=ctx.new_page(); login(pg,"admin")
    out["admin.today"]=h(pg,"#screen-admin")
    print("admin cards app", pg.evaluate("()=>[...document.querySelectorAll('#adminQueue .admin-card')].map(c=>Math.round(c.getBoundingClientRect().height))"),
          "resv", pg.evaluate("()=>[...document.querySelectorAll('#adminResvQueue .admin-card')].map(c=>Math.round(c.getBoundingClientRect().height))"))
    for tab,sel in (("cs","#adminCs87"),("sched","#adminSchedSec"),("settle","#adminMetricsSec"),("tools","#adminBackupSec")):
        pg.evaluate("(t)=>{const b=document.querySelector('#adminSeg88 [data-s88=\"admin:'+t+'\"]'); if(b)b.click();}", tab); pg.wait_for_timeout(450)
        out["admin."+tab]=h(pg,"#screen-admin")
    ctx.close()
    ctx=b.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,locale="ko-KR",device_scale_factor=2)
    pg=ctx.new_page(); login(pg,"customer")
    for tab in ("home","teachers","booking","journal","mypage"):
        pg.evaluate("(t)=>{const b=document.querySelector('.tabbar[data-mode=customer] [data-tab=\"'+t+'\"]'); if(b)b.click();}", tab); pg.wait_for_timeout(500)
        out["customer."+tab]=h(pg,"#screen-"+tab)
    ctx.close(); b.close()
print(json.dumps(out,ensure_ascii=False,indent=1))
