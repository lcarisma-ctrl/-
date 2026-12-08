import os, sys
from playwright.sync_api import sync_playwright
ROOT = "/workspace/work/ttokttok-v80"
URL = "file://" + ROOT + "/index.html?auth=demo"
OUT = os.path.join(ROOT, "downloads/ttokttok-v88")
os.makedirs(OUT, exist_ok=True)

def shot(pg, name):
    pg.screenshot(path=os.path.join(OUT, name + ".png"), full_page=False)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    for vw, vh in ((390, 844), (1280, 900)):
        tag = "390" if vw < 500 else "1280"
        ctx = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=vw < 500, has_touch=vw < 500, locale="ko-KR", device_scale_factor=1)
        pg = ctx.new_page(); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted===true")
        pg.evaluate("""() => { const g=document.getElementById('entryGate'); g.classList.add('is-open');
          document.querySelector('#gateRoles [data-login="customer"]')?.click(); }""")
        pg.wait_for_timeout(1400)
        shot(pg, "v88_%s_home" % tag)
        pg.evaluate("() => document.querySelector('#homeSeg88 [data-s88=\"home:info\"]').click()"); pg.wait_for_timeout(500)
        shot(pg, "v88_%s_home_info" % tag)
        pg.evaluate("() => document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=\"mypage\"]')?.click()"); pg.wait_for_timeout(700)
        shot(pg, "v88_%s_mypage" % tag)
        pg.evaluate("() => document.querySelector('#mypageSeg88 [data-s88=\"mypage:cs\"]').click()"); pg.wait_for_timeout(500)
        shot(pg, "v88_%s_mypage_cs" % tag)
        # therapist
        pg.evaluate("() => document.querySelector('#rolePill')?.click()"); pg.wait_for_timeout(300)
        pg.evaluate("() => document.querySelector('#roleSheet [data-role-switch=\"therapist\"]')?.click()"); pg.wait_for_timeout(1200)
        shot(pg, "v88_%s_tp_home" % tag)
        pg.evaluate("() => document.querySelector('#tpHometSeg88 [data-s88=\"tphome:week\"]').click()"); pg.wait_for_timeout(600)
        shot(pg, "v88_%s_tp_home_week" % tag)
        for tab, name in (("tp-schedule","tp_schedule"),("tp-journal","tp_journal"),("tp-mypage","tp_mypage")):
            pg.evaluate("(t)=>{const b=document.querySelector('.tabbtn[data-tab=\"'+t+'\"]'); if(b) b.click();}", tab)
            pg.wait_for_timeout(900)
            shot(pg, "v88_%s_%s" % (tag, name))
            print(tag, name, pg.evaluate("() => { const s=document.querySelector('.screen.is-active'); return [s.id, s.scrollHeight, s.querySelector('#tpProfile')?.scrollHeight]; }"))
        pg.evaluate("() => document.querySelector('#tpMypageSeg88 [data-s88=\"tpmypage:docs\"]').click()"); pg.wait_for_timeout(500)
        shot(pg, "v88_%s_tp_mypage_docs" % tag)
        pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"tp-journal\"]')?.click()"); pg.wait_for_timeout(600)
        pg.evaluate("() => document.querySelector('#tpJournalSeg88 [data-s88=\"tpjournal:assess\"]').click()"); pg.wait_for_timeout(500)
        shot(pg, "v88_%s_tp_journal_assess" % tag)
        # admin
        pg.evaluate("() => document.querySelector('#rolePill')?.click()"); pg.wait_for_timeout(300)
        pg.evaluate("() => document.querySelector('#roleSheet [data-role-switch=\"admin\"]')?.click()"); pg.wait_for_timeout(1500)
        shot(pg, "v88_%s_admin_today" % tag)
        for tab, name in (("sched","admin_sched"),("settle","admin_settle"),("cs","admin_cs"),("tools","admin_tools")):
            pg.evaluate("(t)=>{const b=document.querySelector('#adminSeg88 [data-s88=\"admin:'+t+'\"]'); if(b) b.click();}", tab)
            pg.wait_for_timeout(500)
            shot(pg, "v88_%s_%s" % (tag, name))
            print(tag, name, pg.evaluate("() => { const s=document.getElementById('screen-admin'); return [s.scrollHeight, s.scrollWidth]; }"))
        ctx.close()
    b.close()
print("shots in", OUT)
