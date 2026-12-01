#!/usr/bin/env python3
"""v66 준비 — 첫 화면·로그인 1·2·3단계를 320×568 / 390×844 / 667×375 / 1280×900 ×
라이트·다크 × 글자 보통·아주 크게로 캡처하고, 잘림·겹침·넘침을 수치로 뽑는다."""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview", "_probe66")
os.makedirs(SHOT, exist_ok=True)


def b64(o):
    return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")


TOKEN = b64({"alg": "HS256"}) + "." + b64({"sub": "u-1", "phone": "+821099998888"}) + ".sig"


def mock(pg):
    def handler(route):
        u = route.request.url
        if "/auth/v1/otp" in u:
            return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, headers={"content-type": "application/json"},
                                 body=json.dumps({"access_token": TOKEN, "refresh_token": "r", "expires_in": 3600,
                                                  "user": {"id": "u-1", "phone": "+821099998888"}}))
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", handler)
    pg.route("**/rest/v1/**", handler)


GEOM = """() => {
  const box = (el) => { const b = el.getBoundingClientRect();
    return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right),
            w: Math.round(b.width), h: Math.round(b.height)}; };
  const vis = (el) => { if (!el) return false; const s = getComputedStyle(el);
    const b = el.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && b.height > 0 && b.width > 0; };
  const out = {vw: window.innerWidth, vh: window.innerHeight,
    docW: document.documentElement.scrollWidth, bodyW: document.body.scrollWidth};
  const sec = document.querySelector('#signupFlow [data-su-step]:not([hidden])');
  const panel = document.querySelector('#gateSheet .auth64-panel');
  out.panel = panel ? box(panel) : null;
  const body = document.querySelector('#gateSheet .auth64-body');
  out.body = body ? box(body) : null;
  out.scroll = body ? {top: body.scrollTop, sh: body.scrollHeight, ch: body.clientHeight} : null;
  if (sec) {
    out.step = sec.getAttribute('data-su-step');
    out.kids = [...sec.children].filter(vis).map(el => ({cls: el.className, tag: el.tagName, ...box(el),
      txt: (el.textContent || '').trim().slice(0, 26)}));
    out.cta = (() => { const c = sec.querySelector('.su-cta'); return c && vis(c) ? box(c) : null; })();
    out.last = out.kids.length ? out.kids[out.kids.length - 1].b : null;
  }
  const head = document.querySelector('#gateSheet .auth64-head');
  out.head = vis(head) ? box(head) : null;
  // 겹침: 단계 안의 보이는 자식들 사이
  out.overlaps = [];
  if (out.kids) for (let i = 0; i < out.kids.length; i++) for (let j = i + 1; j < out.kids.length; j++) {
    const a = out.kids[i], c = out.kids[j];
    if (a.t < c.b && c.t < a.b && a.l < c.r && c.l < a.r) out.overlaps.push([a.cls, c.cls]);
  }
  // 화면 밖으로 나간 자식
  out.off = out.kids ? out.kids.filter(k => k.b > window.innerHeight + 1 || k.t < -1) : [];
  // 코드 칸
  const digits = [...document.querySelectorAll('#signupFlow [data-su-digit]')];
  out.digits = digits.filter(vis).map(el => ({w: Math.round(el.getBoundingClientRect().width),
    h: Math.round(el.getBoundingClientRect().height)}));
  out.verify = (() => { const v = document.querySelector('#suVerify'); return v && vis(v) ? {dis: v.disabled, ...box(v)} : null; })();
  return out;
}"""


def run():
    rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for (w, h) in ((320, 568), (390, 844), (667, 375), (1280, 900)):
            for theme in ("light", "dark"):
                for scale in ("md", "xl"):
                    mob = w <= 500
                    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                               is_mobile=mob, has_touch=mob, locale="ko-KR")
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
                    pg.wait_for_timeout(260)
                    tag = "%dx%d_%s_%s" % (w, h, theme, scale)
                    pg.screenshot(path=os.path.join(SHOT, "gate_%s.png" % tag))
                    gate = pg.evaluate("""() => { const g = document.getElementById('entryGate');
                      const b = g.getBoundingClientRect();
                      return {sh: g.scrollHeight, ch: g.clientHeight, h: Math.round(b.height),
                        docW: document.documentElement.scrollWidth}; }""")
                    pg.eval_on_selector("#gateSignupLink", "el => el.click()")
                    pg.wait_for_timeout(420)
                    pg.screenshot(path=os.path.join(SHOT, "login1_%s.png" % tag))
                    g1 = pg.evaluate(GEOM)
                    pg.fill("#suPhone", "010-9999-8888")
                    pg.eval_on_selector("#suSend", "el => el.click()")
                    pg.wait_for_timeout(700)
                    pg.screenshot(path=os.path.join(SHOT, "login2_%s.png" % tag))
                    g2 = pg.evaluate(GEOM)
                    for i, d in enumerate("123456", 1):
                        pg.fill('[data-su-digit="%d"]' % i, d)
                    pg.wait_for_timeout(120)
                    pg.screenshot(path=os.path.join(SHOT, "login2_filled_%s.png" % tag))
                    g2f = pg.evaluate(GEOM)
                    pg.eval_on_selector("#suVerify", "el => el.click()")
                    pg.wait_for_timeout(700)
                    pg.screenshot(path=os.path.join(SHOT, "login3_%s.png" % tag))
                    g3 = pg.evaluate(GEOM)
                    rows.append((tag, gate, g1, g2, g2f, g3, errs[:2]))
                    ctx.close()
        browser.close()
    bad = 0
    for tag, gate, g1, g2, g2f, g3, errs in rows:
        notes = []
        if gate["sh"] > gate["ch"] + 1:
            notes.append("첫화면 세로 %d>%d" % (gate["sh"], gate["ch"]))
        if gate["docW"] > (int(tag.split("x")[0]) + 1):
            notes.append("첫화면 가로 %d" % gate["docW"])
        for nm, g in (("1", g1), ("2", g2), ("3", g3)):
            if g["docW"] > int(tag.split("x")[0]) + 1:
                notes.append("%s단계 가로 %d" % (nm, g["docW"]))
            if g.get("overlaps"):
                notes.append("%s단계 겹침 %s" % (nm, g["overlaps"]))
            if g.get("off"):
                notes.append("%s단계 화면밖 %s" % (nm, [(k["cls"], k["b"]) for k in g["off"]]))
            if g.get("scroll") and g["scroll"]["sh"] > g["scroll"]["ch"] + 1:
                notes.append("%s단계 스크롤 %d>%d" % (nm, g["scroll"]["sh"], g["scroll"]["ch"]))
            if g.get("cta") and g["cta"]["b"] > g["vh"] + 1:
                notes.append("%s단계 주버튼 아래로 %d" % (nm, g["cta"]["b"]))
            if g.get("last") and g["cta"] and g["last"] > g["cta"]["b"] + 1:
                pass
        if errs:
            notes.append("JS %s" % errs)
        if notes:
            bad += 1
        print(("✗ " if notes else "✓ ") + tag + (" :: " + " | ".join(notes) if notes else ""))
        if g2.get("digits"):
            print("     digits %s verify %s step2 last %s vh %s" % (g2["digits"][:2], g2.get("verify"), g2.get("last"), g2["vh"]))
    print("BAD %d / %d" % (bad, len(rows)))


if __name__ == "__main__":
    run()
