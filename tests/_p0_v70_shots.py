#!/usr/bin/env python3
"""v70 — P0 화면 캡처: 방문 확인서·영수증(인쇄 포함) + 재활 목표 3개/그래프.
320/390/1280 × 라이트·다크. 결과 PNG/PDF는 preview/v70_p0_*."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")
os.makedirs(SHOT, exist_ok=True)
PAID = "TT-261015-7742"


def main():
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for w, h in ((320, 568), (390, 844), (1280, 900)):
            for theme in ("light", "dark"):
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 1000 else 1,
                                    is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(URL)
                pg.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
                pg.wait_for_timeout(300)
                pg.eval_on_selector("#gateCta", "el => el.click()")
                pg.wait_for_timeout(300)
                pg.eval_on_selector('#gateSheet [data-login="customer"]', "el => el.click()")
                pg.wait_for_timeout(700)
                tag = "%d_%s" % (w, theme)

                # ── 목표 3개·그래프 (일지)
                pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
                pg.wait_for_timeout(700)
                g = pg.evaluate("""() => { const c = document.getElementById('goalCard');
                  if (!c || c.hidden) return null; c.scrollIntoView({block:'center'});
                  const r = c.getBoundingClientRect();
                  return { rows: c.querySelectorAll('.goal-row').length, sparks: c.querySelectorAll('svg.goal-spark').length,
                           h: Math.round(r.height), text: c.innerText.replace(/\\n/g,' | ').slice(0,120) }; }""")
                pg.wait_for_timeout(350)
                try:
                    pg.locator("#goalCard").screenshot(path=os.path.join(SHOT, "v70_p0_goal_%s.png" % tag))
                except Exception:
                    pg.screenshot(path=os.path.join(SHOT, "v70_p0_goal_%s.png" % tag))
                pg.screenshot(path=os.path.join(SHOT, "v70_p0_journal_%s.png" % tag))
                try:
                    pg.eval_on_selector("#goalOpen", "el => el.click()")
                    pg.wait_for_timeout(500)
                    pg.screenshot(path=os.path.join(SHOT, "v70_p0_goal_sheet_%s.png" % tag))
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(300)
                except Exception as e:
                    errs.append("goalOpen:" + str(e)[:60])

                # ── 방문 확인서(유료) + 인쇄
                pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]', "el => el.click()")
                pg.wait_for_timeout(350)
                pg.eval_on_selector("#homeTicketBtn", "el => el.click()")
                pg.wait_for_timeout(550)
                pg.screenshot(path=os.path.join(SHOT, "v70_p0_account_%s.png" % tag))
                pg.eval_on_selector('[data-manage="%s"]' % PAID, "el => el.click()")
                pg.wait_for_timeout(500)
                pg.eval_on_selector('[data-visit-doc="%s"]' % PAID, "el => el.click()")
                pg.wait_for_timeout(650)
                doc = pg.evaluate("""() => { const s = document.getElementById('visitDocSheet');
                  return { open: s.classList.contains('is-open'), text: s.innerText.replace(/\\n/g,' | ').slice(0, 400) }; }""")
                pg.screenshot(path=os.path.join(SHOT, "v70_p0_visit_%s.png" % tag))
                pg.emulate_media(media="print")
                pg.wait_for_timeout(300)
                pg.screenshot(path=os.path.join(SHOT, "v70_p0_visit_print_%s.png" % tag), full_page=True)
                try:
                    pg.pdf(path=os.path.join(SHOT, "v70_p0_visit_%s.pdf" % tag), format="A4", print_background=True)
                    pdf_ok = True
                except Exception as e:
                    pdf_ok = str(e)[:60]
                pg.emulate_media(media="screen")
                out.append({"w": w, "theme": theme, "goal": g, "doc": doc, "pdf": pdf_ok, "errs": errs[:3]})
                ctx.close()
        b.close()
    print(json.dumps(out, ensure_ascii=False, indent=1))


main()
