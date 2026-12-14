#!/usr/bin/env python3
"""v111 · 3단계 결제 화면(요약|폼) 시트 안 한 열 확인."""
import os, sys
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT = "/workspace/work/ttokttok-v80/preview/v111_probe"


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        for w, h in [(390, 844), (1024, 768), (1280, 900)]:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, locale="ko-KR")
            pg = ctx.new_page()
            pg.goto(BASE)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(500)
            try:
                pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
                pg.wait_for_timeout(800)
            except Exception:
                pass
            pg.evaluate("() => { const t=document.querySelector('.tabbtn[data-tab=\"booking\"]'); if(t) t.click(); }")
            pg.wait_for_timeout(250)
            pg.evaluate("() => { try { window.__ttokttokBook101.open(); } catch(e){} }")
            pg.wait_for_timeout(400)
            pg.evaluate("""() => {
                const set=(s,v)=>{const e=document.querySelector(s); if(!e) return; e.value=v;
                  e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true}));};
                set('#bookProvince','경기'); set('#bookDistrict','파주시');
                set('#bookAddress','경기도 파주시 와석순환로515번길 10, 111동 4603호');
            }""")
            pg.wait_for_timeout(300)
            pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
            pg.wait_for_timeout(600)
            pg.evaluate("() => { const s=document.querySelector('#bookSyms [data-val]'); if(s) s.click(); const d=document.querySelector('#bookDates .date-chip'); if(d) d.click(); }")
            pg.wait_for_timeout(400)
            pg.evaluate("() => { const s=[...document.querySelectorAll('#bookSlots .slot')].find(x=>!x.disabled); if(s) s.click(); }")
            pg.wait_for_timeout(300)
            pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
            pg.wait_for_timeout(700)
            pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
            pg.wait_for_timeout(900)
            pg.evaluate("() => { const b=document.getElementById('bookSheetBody101'); const t=document.querySelector('#f-bookName'); if(b&&t) b.scrollTop = Math.max(0, t.offsetTop - 120); }")
            pg.wait_for_timeout(700)
            info = pg.evaluate("""() => {
                const r=(e)=>{if(!e) return null; const b=e.getBoundingClientRect(); return [Math.round(b.x),Math.round(b.right),Math.round(b.width)];};
                const cols=document.querySelector('#wstep-3 .wiz4-cols');
                const left=document.querySelector('#wstep-3 .wiz4-left');
                const right=document.querySelector('#wstep-3 .wiz4-right');
                const form=document.querySelector('#wstep-3 .wiz4-right .form');
                return {display: cols?getComputedStyle(cols).display:null, cols: r(cols), left: r(left), right: r(right),
                        form: form?getComputedStyle(form).display:null, sheet: r(document.querySelector('#bookSheet101 .bsheet101-in'))};
            }""")
            print(w, h, info)
            pg.screenshot(path=os.path.join(OUT, "pay-%dx%d.png" % (w, h)))
            ctx.close()
        b.close()


main()
