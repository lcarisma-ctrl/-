#!/usr/bin/env python3
"""v65 · 로그인 2단계 토스트 자리 — 문자 발송 직후 화면에서 토스트와 머리말·CTA의 관계를 잰다."""
import base64
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"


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


JS = """() => {
  const r = (s) => { const el = document.querySelector(s); if (!el) return null;
    const b = el.getBoundingClientRect(); if (getComputedStyle(el).display === 'none' || b.height < 1) return null;
    return {t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height)}; };
  return {vh: window.innerHeight, vw: window.innerWidth,
    head: r('#gateSheet .auth64-head'), stepno: r('#suStepNo'), back: r('#suBack'),
    title: r('#signupFlow .su:not([hidden]) .su-title'),
    code: r('#signupFlow .su:not([hidden]) .su-code'),
    cta: r('#signupFlow .su:not([hidden]) .su-cta'),
    links: r('#signupFlow .su:not([hidden]) .su-links'),
    toast: r('#toast'), on: document.getElementById('toast').classList.contains('is-on'),
    body: getComputedStyle(document.body).getPropertyValue('--kb-inset').trim()};
}"""


def overlaps(a, b):
    return bool(a and b and a["t"] < b["b"] and b["t"] < a["b"])


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    cases = [(320, 568, True), (375, 812, True), (390, 844, True), (414, 896, True), (768, 1024, False),
             (1280, 900, False), (667, 375, True), (844, 390, True)]
    for w, h, mob in cases:
        for scale in ("", "xl"):
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=mob, has_touch=mob, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');}catch(e){}" % (scale or "md"))
            page = ctx.new_page()
            mock(page)
            page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
            page.wait_for_timeout(250)
            page.eval_on_selector("#gateCta", "el => el.click()")   # 예약하기 → 가입 흐름(단계 표시 1/3)
            page.wait_for_timeout(420)
            page.fill("#suPhone", "010-9999-8888")
            page.eval_on_selector("#suSend", "el => el.click()")
            page.wait_for_timeout(650)
            m = page.evaluate(JS)
            hits = []
            for name in ("head", "stepno", "back", "title", "code", "cta", "links"):
                if overlaps(m["toast"], m[name]):
                    hits.append(name)
            print("%4d %-3s toast %s on=%s | head %s cta %s links %s | 겹침: %s"
                  % (w, scale or "n", m["toast"], m["on"], m["head"], m["cta"], m["links"], ",".join(hits) or "없음"))
            page.screenshot(path=os.path.join(ROOT, "preview", "probe_v65_toast_%d%s.png" % (w, "_xl" if scale else "")))
            ctx.close()
    b.close()
