#!/usr/bin/env python3
"""v111 · PC(1024·1280) 예약 3단계 상품 선택 시트 계측 — 두 열·겹침·넘침."""
import os, sys, json
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/work/ttokttok-v80/preview/v111_probe"
os.makedirs(OUT, exist_ok=True)

SIZES = [(390, 844, False), (1024, 768, False), (1280, 900, False)]


def main():
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
        for w, h, mob in SIZES:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                is_mobile=mob, has_touch=mob, locale="ko-KR")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(URL)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            pg.wait_for_timeout(400)
            # 로그인(보호자) — 저장된 역할이 없으면 로그인 버튼
            try:
                pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
                pg.wait_for_timeout(900)
            except Exception:
                pass
            # 예약 시트 열기
            pg.evaluate("() => { const t = document.querySelector('.tabbtn[data-tab=\"booking\"]'); if (t) t.click(); }")
            pg.wait_for_timeout(250)
            pg.evaluate("() => { try { window.__ttokttokBook101.open(); } catch(e) { const s=document.getElementById('bookSheet101'); if(s) s.classList.add('is-open'); } }")
            pg.wait_for_timeout(450)
            # 1단계 채우기
            pg.evaluate("""() => {
                const set = (sel, v) => { const e = document.querySelector(sel); if (!e) return;
                    e.value = v; e.dispatchEvent(new Event('input', {bubbles:true})); e.dispatchEvent(new Event('change', {bubbles:true})); };
                set('#bookProvince', '경기'); set('#bookDistrict', '파주시');
                set('#bookAddress', '경기도 파주시 와석순환로515번길 10, 111동 4603호');
            }""")
            pg.wait_for_timeout(200)
            # 다음 → 2단계
            pg.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
            pg.wait_for_timeout(420)
            # 2단계 증상·날짜·시간
            pg.evaluate("""() => {
                const s = document.querySelector('#bookSyms [data-val]'); if (s) s.click();
                const d = document.querySelector('#bookDates .date-chip'); if (d) d.click();
            }""")
            pg.wait_for_timeout(300)
            pg.evaluate("() => { const s = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (s) s.click(); }")
            pg.wait_for_timeout(200)
            pg.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
            pg.wait_for_timeout(560)
            pg.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
            pg.wait_for_timeout(560)
            pg.evaluate("() => { const c = document.querySelector('#passList .pass'); if (c) c.click(); }")
            pg.wait_for_timeout(400)
            info = pg.evaluate("""() => {
                const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect();
                    return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), b: Math.round(b.bottom), r: Math.round(b.right)}; };
                const pl = document.querySelector('#passList');
                const sheet = document.querySelector('#bookSheet101 .bsheet101-in');
                const body = document.querySelector('#bookSheetBody101');
                const bar = document.querySelector('#bookTotalBar');
                const step3 = document.querySelector('#wstep-3');
                const cards = [...document.querySelectorAll('#passList .pass')].map((c) => {
                    const sub = c.querySelector('.pass-sub'), nm = c.querySelector('.pass-name'), pr = c.querySelector('.pass-price');
                    const sb = sub ? sub.getBoundingClientRect() : null;
                    const lines = sub ? Math.round(sb.height / parseFloat(getComputedStyle(sub).lineHeight || 18)) : 0;
                    return {text: nm ? nm.innerText.replace(/\\s+/g,' ').slice(0,30) : '', rect: r(c),
                            sub: sub ? sub.innerText : '', subW: sb ? Math.round(sb.width) : 0, subH: sb ? Math.round(sb.height) : 0,
                            subScrollW: sub ? sub.scrollWidth : 0, lines,
                            price: r(pr), priceText: pr ? pr.innerText.replace(/\\s+/g,' ').slice(0,24) : ''};
                });
                const cs = pl ? getComputedStyle(pl) : null;
                return {
                    viewport: [innerWidth, innerHeight],
                    step: (document.querySelector('.wstep.is-active') || {}).id,
                    passList: r(pl), cols: cs ? cs.gridTemplateColumns : '', display: cs ? cs.display : '',
                    sheet: r(sheet), body: r(body), bar: bar ? {hidden: bar.hidden, rect: r(bar)} : null,
                    step3: r(step3), foot: r(document.querySelector('#bookSheet101 .bsheet101-foot')), toast: r(document.querySelector('.toast:not([hidden])')), bodyScroll: body ? {client: body.clientHeight, scroll: body.scrollHeight, top: body.scrollTop} : null,
                    cards,
                    over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                };
            }""")
            info["errs"] = errs[:3]
            res["%dx%d" % (w, h)] = info
            pg.screenshot(path=os.path.join(OUT, "step3-%dx%d.png" % (w, h)))
            print(json.dumps({"%dx%d" % (w, h): info}, ensure_ascii=False, indent=1))
            ctx.close()
        b.close()


main()
