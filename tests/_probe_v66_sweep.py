#!/usr/bin/env python3
"""v66 · 전 화면 훑기 — 레이아웃 이상(넘침·잘림·과도한 줄바꿈·겹침)을 수치로 모으고 캡처한다."""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"
OUT = os.path.join(ROOT, "preview", "_probe66")
os.makedirs(OUT, exist_ok=True)

ALL = "v66sweep"

# 화면 안의 '글자 잘림'과 '한 단어만 남는 줄' 후보를 찾는다
JS = r"""() => {
  const W = window.innerWidth;
  const out = {clip: [], overflow: [], narrow: [], docW: document.documentElement.scrollWidth,
               screen: (document.querySelector('.screen.is-active') || {}).id || ''};
  const act = document.querySelector('.screen.is-active') || document.body;
  const nodes = act.querySelectorAll('*');
  for (const el of nodes) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') continue;
    const b = el.getBoundingClientRect();
    if (b.width < 1 || b.height < 1) continue;
    // 넘침: overflow hidden/clip 인데 내용이 더 넓다
    const hid = cs.overflowX === 'hidden' || cs.overflowX === 'clip';
    if (hid && el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 20) {
      const txt = (el.textContent || '').trim().slice(0, 40);
      if (txt) out.clip.push({cls: el.className.toString().slice(0, 40), sw: el.scrollWidth, cw: el.clientWidth, txt});
    }
    // 가로 스크롤 줄 안의 항목은 넘쳐도 정상(좌우로 밀어 본다)
    let inScroller = false;
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
      const acs = getComputedStyle(a);
      if ((acs.overflowX === 'auto' || acs.overflowX === 'scroll') && a.scrollWidth > a.clientWidth + 2) { inScroller = true; break; }
    }
    if (inScroller) continue;
    // 화면 밖으로 나간 상자
    if (b.right > W + 1 || b.left < -1) {
      const txt = (el.textContent || '').trim().slice(0, 30);
      if (txt && !el.closest('.tabbar') && !el.closest('.sheet-backdrop'))
        out.overflow.push({cls: el.className.toString().slice(0, 40), l: Math.round(b.left), r: Math.round(b.right), txt});
    }
    // 블록 글자 상자 중 폭이 아주 좁은데 높이가 큰 것(세로로 한 글자씩)
    if (el.children.length === 0 && el.textContent.trim().length > 6) {
      const w = b.width, h = b.height;
      const lh = parseFloat(cs.lineHeight) || 20;
      if (w < 46 && h > lh * 3.2) out.narrow.push({cls: el.className.toString().slice(0, 30), w: Math.round(w), h: Math.round(h),
        txt: el.textContent.trim().slice(0, 30)});
    }
  }
  return out;
}"""


def b64(o):
    return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")


TOKEN = b64({"alg": "HS256"}) + "." + b64({"sub": "u-1"}) + ".sig"


def mock(pg):
    def h(route):
        u = route.request.url
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, headers={"content-type": "application/json"},
                body=json.dumps({"access_token": TOKEN, "refresh_token": "r", "expires_in": 3600, "user": {"id": "u-1"}}))
        return route.fulfill(status=200, body="{}" if "/auth/v1/" in u else "[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", h)
    pg.route("**/rest/v1/**", h)


def tab(pg, mode, name, wait=380):
    pg.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, name), "el => el.click()")
    pg.wait_for_timeout(wait)


def run():
    rows = []
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h) in ((320, 568), (390, 844), (1280, 900)):
            for theme in ("light", "dark"):
                for scale in ("md", "xl"):
                    ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                         is_mobile=w <= 500, has_touch=w <= 500, locale="ko-KR")
                    ctx.add_init_script(
                        "try{localStorage.setItem('ttokttok_theme_v1','%s');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');"
                        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
                    pg = ctx.new_page()
                    errs = []
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    mock(pg)
                    pg.goto(URL)
                    pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
                    pg.wait_for_timeout(200)
                    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
                    pg.wait_for_timeout(450)
                    tag = "%dx%d_%s_%s" % (w, h, theme, scale)
                    screens = [("customer", t) for t in ("home", "teachers", "booking", "journal", "mypage")]
                    for mode, name in screens:
                        try:
                            tab(pg, mode, name)
                        except Exception as e:
                            errs.append("tab %s: %s" % (name, e))
                        d = pg.evaluate(JS)
                        pg.screenshot(path=os.path.join(OUT, "S_%s_%s.png" % (tag, name)))
                        rows.append((tag, name, d))
                    # 선생님 모드
                    pg.evaluate("() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }")
                    pg.wait_for_timeout(220)
                    pg.evaluate("() => { const b = document.querySelector('#roleSheet [data-role-switch=\"therapist\"]'); if (b) b.click(); }")
                    pg.wait_for_timeout(450)
                    for name in ("tp-home", "tp-schedule", "tp-journal", "tp-settle", "tp-mypage"):
                        tab(pg, "therapist", name, 420)
                        d = pg.evaluate(JS)
                        pg.screenshot(path=os.path.join(OUT, "S_%s_%s.png" % (tag, name)))
                        rows.append((tag, name, d))
                    # 관리자
                    pg.evaluate("() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }")
                    pg.wait_for_timeout(220)
                    pg.evaluate("() => { const b = document.querySelector('#roleSheet [data-role-switch=\"admin\"]'); if (b) b.click(); }")
                    pg.wait_for_timeout(520)
                    for name in ("admin-queue", "admin-apps", "admin-settle", "admin-metrics", "admin-demo"):
                        try:
                            pg.evaluate("""(n) => { const b = document.querySelector('[data-admin-tab="%s"], [data-adm="%s"]'); if (b) b.click(); }""" % (name, name))
                            pg.wait_for_timeout(400)
                        except Exception:
                            pass
                        d = pg.evaluate(JS)
                        pg.screenshot(path=os.path.join(OUT, "S_%s_%s.png" % (tag, name)))
                        rows.append((tag, name, d))
                    if errs:
                        print("ERR", tag, errs[:2])
                    ctx.close()
        br.close()
    bad = 0
    for tag, name, d in rows:
        probs = []
        if d["clip"]:
            probs.append("잘림 %s" % [(c["cls"], c["sw"], c["cw"], c["txt"][:18]) for c in d["clip"][:3]])
        if d["overflow"]:
            probs.append("화면밖 %s" % [(c["cls"], c["l"], c["r"], c["txt"][:16]) for c in d["overflow"][:3]])
        if d["narrow"]:
            probs.append("좁은칸 %s" % [(c["cls"], c["w"], c["txt"][:16]) for c in d["narrow"][:2]])
        if probs:
            bad += 1
            print("✗ %s %s :: %s" % (tag, name, " | ".join(probs)))
    print("BAD %d / %d" % (bad, len(rows)))


if __name__ == "__main__":
    run()
