#!/usr/bin/env python3
"""v113 진단 — v75/v76/v78/v53/v31 실패 항목이 실결함인지 구 구조 계약인지 가른다."""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

BASE = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

def mk(browser, w, h, mob=False, scale="md", theme="light"):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                              is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script(
        "try{localStorage.setItem('ttokttok_theme_v1','%s');"
        "localStorage.setItem('ttokttok_textsize_v1','%s');"
        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    page.goto(BASE)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(260)
    return ctx, page, errs

def admin_metrics(browser, w, h):
    ctx, page, errs = mk(browser, w, h)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(1400)
    page.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn,[data-tab]')].find(x=>x.dataset.tab==='settle'); if(b) b.click(); }")
    page.wait_for_timeout(600)
    g = page.evaluate("""() => {
      const sec = document.querySelector('#adminMetricsSec');
      const grid = sec && sec.querySelector('.settle-grid');
      if (!grid) return {none:true, sec: sec ? sec.innerHTML.slice(0,300) : null};
      const cs = getComputedStyle(grid);
      const kids = [...grid.children].map(t => { const r=t.getBoundingClientRect(); return {tag:t.tagName, cls:t.className, x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height), txt:(t.innerText||'').replace(/\\s+/g,' ').slice(0,30)}; });
      const pr = grid.parentElement.getBoundingClientRect();
      return {display:cs.display, cols:cs.gridTemplateColumns, rows:cs.gridTemplateRows, gap:cs.gap,
              flow:cs.gridAutoFlow, n:grid.children.length, kids, parentW:Math.round(pr.width), gridW:Math.round(grid.getBoundingClientRect().width)};
    }""")
    print("=== ADMIN METRICS %dpx ===" % w)
    print(json.dumps(g, ensure_ascii=False, indent=1)[:2500])
    print("errs", errs[:2])
    ctx.close()

def jeju(browser, w, h, mob):
    ctx, page, errs = mk(browser, w, h, mob)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1600)
    page.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
    page.wait_for_timeout(360)
    page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='제주'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.wait_for_timeout(220)
    page.select_option("#bookDistrict", "제주시")
    page.evaluate("""() => { const a=document.querySelector('#bookAddress'); a.value='노형동 123-4, 101동 1203호';
      a.dispatchEvent(new Event('input',{bubbles:true})); a.dispatchEvent(new Event('change',{bubbles:true})); }""")
    page.eval_on_selector('#bookSyms .pick', "el => el.click()")
    page.wait_for_timeout(240)
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(480)
    st1 = page.evaluate("() => ({step: (window.__ttokttokBook103 && window.__ttokttokBook103.state && window.__ttokttokBook103.state()) || null, active: [...document.querySelectorAll('#bookingWizard .wstep')].map(e=>[e.id, e.classList.contains('is-active')]), head: document.querySelector('#bookingWizard .wiz-head, #bookingWizard .ws-head') ? document.querySelector('#bookingWizard .wiz-head, #bookingWizard .ws-head').innerText.replace(/\\s+/g,' ') : null})")
    print("=== JEJU %dpx after next-1 ===" % w); print(json.dumps(st1, ensure_ascii=False))
    scope = page.evaluate("""() => { const n=document.querySelector('#book2Scope'); if(!n) return null; const r=n.getBoundingClientRect(); const cs=getComputedStyle(n);
      return {hidden:n.hidden, txt:(n.innerText||'').replace(/\\s+/g,' '), h:Math.round(r.height), w:Math.round(r.width), disp:cs.display, html:n.outerHTML.slice(0,600)}; }""")
    print("scope@step2:", json.dumps(scope, ensure_ascii=False)[:1200])
    foot = page.evaluate("""() => { const b=document.querySelector('#bookNextFoot103'); if(!b) return null; const r=b.getBoundingClientRect(); return {txt:b.innerText.replace(/\\s+/g,' '), disabled:b.disabled, x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height), hidden:b.hidden, disp:getComputedStyle(b).display, footDisp: getComputedStyle(b.parentElement).display, footCls: b.parentElement.className}; }""")
    print("foot:", json.dumps(foot, ensure_ascii=False))
    before = page.evaluate("() => [...document.querySelectorAll('#bookingWizard .wstep')].map(e=>[e.id, e.classList.contains('is-active')])")
    page.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
    page.wait_for_timeout(600)
    after = page.evaluate("() => [...document.querySelectorAll('#bookingWizard .wstep')].map(e=>[e.id, e.classList.contains('is-active')])")
    print("steps before/after foot click:", before, after)
    scope2 = page.evaluate("""() => { const n=document.querySelector('#book2Scope'); if(!n) return null; const r=n.getBoundingClientRect(); return {hidden:n.hidden, h:Math.round(r.height), w:Math.round(r.width), txt:(n.innerText||'').replace(/\\s+/g,' ')}; }""")
    print("scope@after:", json.dumps(scope2, ensure_ascii=False)[:600])
    print("errs", errs[:3])
    ctx.close()

def rating(browser, w=320, h=568):
    ctx, page, errs = mk(browser, w, h, True)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1600)
    page.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab==='journal'); if(b) b.click(); }")
    page.wait_for_timeout(700)
    print("=== JOURNAL 320 ===")
    print(page.evaluate("""() => { const out=[]; document.querySelectorAll('label[for="c1"]').forEach(l=>{ const r=l.getBoundingClientRect(); const cs=getComputedStyle(l); out.push({w:Math.round(r.width),h:Math.round(r.height),pad:cs.padding,minH:cs.minHeight,disp:cs.display,txt:l.innerText.replace(/\\s+/g,' ').slice(0,40), html:l.outerHTML.slice(0,180)}); }); return out; }"""))
    ctx.close()

def journal(browser, w=320, h=568):
    ctx, page, errs = mk(browser, w, h, True)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1600)
    page.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.dataset.tab==='journal'); if(b) b.click(); }")
    page.wait_for_timeout(500)
    page.evaluate("() => { const b=document.querySelector('#journalSeg82 [data-jseg=\"record\"]'); if(b) b.click(); }")
    page.wait_for_timeout(500)
    print("=== JOURNAL after record seg 320 ===")
    print(json.dumps(page.evaluate("""() => { const l=document.querySelector('label[for=\"c1\"]'); if(!l) return {none:1};
      const r=l.getBoundingClientRect(); const cs=getComputedStyle(l);
      const anc=[]; let e=l; while(e && e!==document.body){ const c=getComputedStyle(e); anc.push({tag:e.tagName, cls:(e.className||'').toString().slice(0,40), disp:c.display, h:Math.round(e.getBoundingClientRect().height)}); e=e.parentElement; }
      const row=l.parentElement.getBoundingClientRect();
      return {lh:Math.round(r.height), lw:Math.round(r.width), minH:cs.minHeight, pad:cs.padding, disp:cs.display, rowH:Math.round(row.height), anc:anc.slice(0,8), html:l.parentElement.outerHTML.slice(0,400)}; }"""), ensure_ascii=False, indent=1)[:2200])
    ctx.close()

def notify_head(browser, w=320, h=568):
    ctx, page, errs = mk(browser, w, h, True)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1600)
    print("=== NOTIFY HEAD 320 ===")
    print(json.dumps(page.evaluate("""() => {
      const cands=[...document.querySelectorAll('[id*=notif],[class*=notif]')].slice(0,6).map(n=>({id:n.id, cls:(n.className||'').toString(), txt:(n.innerText||'').replace(/\\s+/g,' ').slice(0,60)}));
      return cands; }"""), ensure_ascii=False)[:1500])
    ctx.close()


def step3geo(browser, w, h, mob=False, scale="md"):
    ctx, page, errs = mk(browser, w, h, mob, scale)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1700)
    page.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
    page.wait_for_timeout(360)
    page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.wait_for_timeout(150)
    page.select_option("#bookDistrict", "강남구")
    page.evaluate("""() => { const a=document.querySelector('#bookAddress'); a.value='대치동 123-4, 101동 1203호';
      a.dispatchEvent(new Event('input',{bubbles:true})); a.dispatchEvent(new Event('change',{bubbles:true})); }""")
    page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
    page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    page.wait_for_timeout(200)
    page.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots .slot')].find(x=>!x.disabled); if(b) b.click(); }")
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(500)
    page.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
    page.wait_for_timeout(700)
    info = page.evaluate("""() => {
      const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return {t:Math.round(r.top), b:Math.round(r.bottom), l:Math.round(r.left), r:Math.round(r.right), w:Math.round(r.width), h:Math.round(r.height)}; };
      const q = (s) => document.querySelector(s);
      const sheet = q('.bsheet101, #bookingWizard');
      const steps = [...document.querySelectorAll('#bookingWizard .wstep')].map(e=>[e.id, e.classList.contains('is-active'), Math.round(e.getBoundingClientRect().height)]);
      const cols = q('#wstep-3 .wiz4-cols'); const right = q('#wstep-3 .wiz4-right');
      const name = q('#f-bookName'), phone = q('#f-bookPhone'), inp = q('#bookPhone');
      const cs = inp ? getComputedStyle(inp) : null;
      let contentW=null, phW=null;
      if (inp && cs) { const c=document.createElement('canvas').getContext('2d'); c.font = cs.fontStyle+' '+cs.fontWeight+' '+cs.fontSize+' '+cs.fontFamily;
        contentW = Math.round(inp.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight));
        phW = Math.round(c.measureText('010-0000-0000').width); }
      const scrollHost = sheet ? sheet.querySelector('.bsheet101-scroll, .sheet-scroll, .bsheet101-body') : null;
      return {sheet: box(sheet), sheetCls: sheet && sheet.className, wizard: box(q('#bookingWizard')),
              steps, cols: cols && getComputedStyle(cols).display, formGrid: right && getComputedStyle(right.querySelector('.form')||right).display,
              right: box(right), name: box(name), phone: box(phone), inp: box(inp), contentW, phW,
              rightH: right ? Math.round(right.getBoundingClientRect().height) : null,
              scroll: scrollHost ? {cls: scrollHost.className, h: Math.round(scrollHost.getBoundingClientRect().height), sh: scrollHost.scrollHeight, ov: getComputedStyle(scrollHost).overflowY} : null,
              payCards: [...document.querySelectorAll('#wstep-3 .pass, #passList .pass')].map(box),
              bodyCls: document.body.className};
    }""")
    print("=== STEP3 %dx%d %s ===" % (w, h, scale))
    print(json.dumps(info, ensure_ascii=False, indent=1)[:3000])
    print("errs", errs[:2])
    if not mob:
        page.screenshot(path=os.path.join(ROOT, ".qa", "v113_step3_%d_%s.png" % (w, scale)))
    ctx.close()

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        if what in ("all", "admin"):
            for w, h in ((768, 1024), (1280, 900)):
                admin_metrics(b, w, h)
        if what in ("all", "jeju"):
            jeju(b, 390, 844, True)
            jeju(b, 768, 1024, False)
        if what in ("all", "rating"):
            rating(b)
        if what in ("all", "journal"):
            journal(b)
        if what in ("all", "step3"):
            step3geo(b, 1280, 900)
            step3geo(b, 1024, 800)
            step3geo(b, 390, 844, True)
        if what in ("all", "notify"):
            notify_head(b)
        b.close()
