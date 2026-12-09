import os,sys,json
os.environ["LD_LIBRARY_PATH"]="/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright
f=sys.argv[1] if len(sys.argv)>1 else "index.html"
URL="file:///workspace/work/ttokttok-v80/"+f+"?auth=demo&intro=0&skipTutorial=1"
def sc(pg,sel):
    return pg.evaluate("s=>{const e=document.querySelector(s);return e?Math.round(e.getBoundingClientRect().height):null}",sel)
def doc(pg):
    return pg.evaluate("()=>({doc:document.documentElement.scrollHeight,win:window.innerHeight})")
out={}
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files"])
    # 게이트
    pg=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,locale="ko-KR")
    pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true",timeout=20000); pg.wait_for_timeout(600)
    pg.evaluate("()=>{const g=document.getElementById('entryGate'); if(g) g.classList.add('is-open');}")
    pg.wait_for_timeout(200)
    out['gate']=doc(pg)
    # 보호자 홈
    pg.eval_on_selector('[data-login="customer"]',"e=>e.click()"); pg.wait_for_timeout(600)
    out['home_simple']=doc(pg)
    pg.eval_on_selector('#h81More',"e=>e.click()"); pg.wait_for_timeout(400)
    out['home_full']=doc(pg)
    out['home_summary_card']=sc(pg,'#homeSummaryCard')
    # 예약 목록·상세
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]',"e=>e.click()"); pg.wait_for_timeout(300)
    pg.eval_on_selector('#mpBookLink',"e=>e.click()"); pg.wait_for_timeout(400)
    out['booking_list']=sc(pg,'#bookingList')
    out['booking_row0']=pg.evaluate("()=>{const r=document.querySelector('#bookingList .booking-row');return r?Math.round(r.getBoundingClientRect().height):null}")
    pg.eval_on_selector('#bookingList [data-manage]',"e=>e.click()"); pg.wait_for_timeout(400)
    out['manage_content']=pg.evaluate("()=>{const b=document.getElementById('manageSheetBody');return {h:Math.round(b.getBoundingClientRect().height),scroll:b.scrollHeight}}")
    out['stages_block']=sc(pg,'#manageSheetBody .rst92-wrap')
    pg.close()
    # 관리자
    pg=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,locale="ko-KR")
    pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true",timeout=20000); pg.wait_for_timeout(500)
    pg.eval_on_selector('[data-login="admin"]',"e=>e.click()"); pg.wait_for_timeout(700)
    out['admin_today']=doc(pg)
    out['admin_resv_card']=pg.evaluate("()=>{const c=document.querySelector('#adminResvQueue .admin-card');return c?Math.round(c.getBoundingClientRect().height):null}")
    out['admin_resv_mini']=sc(pg,'#adminResvQueue .rst92-mini')
    pg.eval_on_selector('[data-s88="admin:sched"]',"e=>e.click()"); pg.wait_for_timeout(500)
    out['admin_sched']=doc(pg)
    pg.close()
    # 둘러보기
    pg=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,locale="ko-KR")
    pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true",timeout=20000); pg.wait_for_timeout(500)
    pg.eval_on_selector('[data-login="demo"]',"e=>e.click()"); pg.wait_for_timeout(500)
    out['guest_home']=doc(pg)
    pg.close()
    b.close()
print(json.dumps(out,ensure_ascii=False))
