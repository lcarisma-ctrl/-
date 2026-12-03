#!/usr/bin/env python3
"""v70 전 화면 회귀 훑기 — 320/390/1280 × 라이트·다크.
각 화면 캡처 + 넘침·터치 위반·말줄임/잘림 후보를 계측한다."""
import os, json, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview")
os.makedirs(SHOT, exist_ok=True)

MEASURE = """() => {
  const de = document.documentElement;
  const over = de.scrollWidth - de.clientWidth;
  const clip = [];
  document.querySelectorAll('h1,h2,h3,p,span,b,strong,label,.tag,.chip,.lic,.t-meta,.fine,.btn').forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || !el.offsetParent) return;
    if (cs.overflow !== 'visible' || cs.textOverflow === 'ellipsis') return;
    const r = el.getBoundingClientRect();
    if (r.width < 4) return;
    if (el.scrollWidth > el.clientWidth + 3 && cs.whiteSpace !== 'nowrap') {
      clip.push((el.tagName + '.' + (el.className || '')).slice(0, 34) + '|' + (el.textContent || '').trim().slice(0, 18) + '|' + el.scrollWidth + '/' + el.clientWidth);
    }
  });
  const tap = window.__ttokttokTouch ? window.__ttokttokTouch.violations().length : 0;
  const toast = document.getElementById('toast');
  return { over, tap, clip: clip.slice(0, 8), clipN: clip.length,
           toastOn: toast.classList.contains('is-on'), h: de.scrollHeight };
}"""


def shot(pg, name, full=False):
    pg.screenshot(path=os.path.join(SHOT, "v70s_%s.png" % name), full_page=full)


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
                pg.wait_for_timeout(400)
                tag = "%d_%s" % (w, theme)
                shot(pg, "gate_" + tag)
                rows = []
                rows.append(("gate", pg.evaluate(MEASURE)))

                # 로그인 1단계 → 2단계(번호) → 3단계는 demo 모드에서 생략
                pg.eval_on_selector("#gateCta", "el => el.click()")
                pg.wait_for_timeout(350)
                shot(pg, "login1_" + tag)
                rows.append(("login1", pg.evaluate(MEASURE)))
                pg.eval_on_selector('#gateSheet [data-login="customer"]', "el => el.click()")
                pg.wait_for_timeout(800)

                for tab, name in (("home", "home"), ("teachers", "teachers"), ("booking", "booking1"), ("journal", "journal"), ("mypage", "mypage")):
                    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % tab, "el => el.click()")
                    pg.wait_for_timeout(650)
                    shot(pg, name + "_" + tag, full=(w >= 1280))
                    rows.append((name, pg.evaluate(MEASURE)))

                # 예약 2·3·4단계
                pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
                pg.wait_for_timeout(400)
                pg.evaluate("""() => { const p = document.getElementById('bookProvince'); p.value = p.options[1].value; p.dispatchEvent(new Event('change',{bubbles:true}));
                  const d = document.getElementById('bookDistrict'); d.value = d.options[1].value; d.dispatchEvent(new Event('change',{bubbles:true}));
                  const a = document.getElementById('bookAddress'); a.value = '대치동 123-4, 101동 1203호'; a.dispatchEvent(new Event('input',{bubbles:true}));
                  const s = document.querySelector('#bookSyms .pick'); if (s) s.click(); }""")
                pg.wait_for_timeout(300)
                pg.eval_on_selector('[data-next="1"]', "el => el.click()")
                pg.wait_for_timeout(500)
                shot(pg, "booking2_" + tag)
                rows.append(("booking2", pg.evaluate(MEASURE)))
                pg.evaluate("() => { const d = document.querySelector('#bookDates .date-chip'); if (d) d.click(); }")
                pg.wait_for_timeout(220)
                pg.evaluate("() => { const b = document.querySelector('#bookSlots .slot:not([disabled])'); if (b) b.click(); }")
                pg.wait_for_timeout(200)
                pg.eval_on_selector('[data-next="2"]', "el => el.click()")
                pg.wait_for_timeout(420)
                pg.eval_on_selector('#passList [data-pass]:not([data-pass="eval"])', "el => el.click()")
                pg.wait_for_timeout(260)
                pg.eval_on_selector('[data-next="3"]', "el => el.click()")
                pg.wait_for_timeout(600)
                shot(pg, "booking4_" + tag, full=(w >= 1280))
                rows.append(("booking4", pg.evaluate(MEASURE)))

                # 선생님 모드
                pg.evaluate("() => { const p = document.getElementById('rolePill'); if (p) p.click(); }")
                pg.wait_for_timeout(300)
                pg.eval_on_selector('#roleSheet [data-role-switch="therapist"]', "el => el.click()")
                pg.wait_for_timeout(750)
                for tab, name in (("tp-home", "tp_home"), ("tp-schedule", "tp_schedule"), ("tp-journal", "tp_journal"), ("tp-mypage", "tp_mypage")):
                    try:
                        pg.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="%s"]' % tab, "el => el.click()")
                        pg.wait_for_timeout(560)
                        shot(pg, name + "_" + tag, full=(w >= 1280))
                        rows.append((name, pg.evaluate(MEASURE)))
                    except Exception as e:
                        rows.append((name, {"error": str(e)[:80]}))

                # 관리자 모드
                pg.evaluate("() => { const p = document.getElementById('rolePill'); if (p) p.click(); }")
                pg.wait_for_timeout(300)
                pg.eval_on_selector('#roleSheet [data-role-switch="admin"]', "el => el.click()")
                pg.wait_for_timeout(800)
                shot(pg, "admin_" + tag, full=(w >= 1280))
                rows.append(("admin", pg.evaluate(MEASURE)))

                # 둘러보기(guest)
                pg.evaluate("() => { const p = document.getElementById('rolePill'); if (p) p.click(); }")
                pg.wait_for_timeout(250)
                pg.evaluate("() => { const r = document.querySelector('#roleSheet [data-role-switch=\"customer\"]'); if (r) r.click(); }")
                pg.wait_for_timeout(400)
                pg.evaluate("() => { try { localStorage.removeItem('ttokttok_signup_v1'); localStorage.removeItem('ttokttok_role_v1'); } catch(e){} }")
                pg.goto(URL + "&guest=1")
                pg.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
                pg.wait_for_timeout(300)
                pg.eval_on_selector("#gateCta", "el => el.click()")
                pg.wait_for_timeout(300)
                pg.eval_on_selector('#gateSheet [data-login="demo"]', "el => el.click()")
                pg.wait_for_timeout(700)
                shot(pg, "guest_" + tag)
                rows.append(("guest", pg.evaluate(MEASURE)))

                out.append({"w": w, "theme": theme, "errs": errs[:3], "rows": rows})
                ctx.close()
        b.close()
    print(json.dumps(out, ensure_ascii=False))


main()
