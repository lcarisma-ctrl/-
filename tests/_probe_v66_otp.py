import base64, json, os
ROOT = "/workspace/work/ttokttok-ci-push"
os.environ["LD_LIBRARY_PATH"] = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright
URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"
def b64(o): return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
TOKEN = b64({"alg": "HS256"}) + "." + b64({"sub": "u-1"}) + ".sig"

def mock(pg):
    def h(route):
        u = route.request.url
        if "/auth/v1/otp" in u: return route.fulfill(status=200, body="{}", headers={"content-type": "application/json"})
        if "/auth/v1/verify" in u:
            return route.fulfill(status=200, headers={"content-type": "application/json"},
                body=json.dumps({"access_token": TOKEN, "refresh_token": "r", "expires_in": 3600, "user": {"id": "u-1"}}))
        return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
    pg.route("**/auth/v1/**", h); pg.route("**/rest/v1/**", h)

GEO = """() => {
  const r = (s) => { const el = document.querySelector(s); if (!el) return null;
    const b = el.getBoundingClientRect(); if (getComputedStyle(el).display === 'none' || b.height < 1) return null;
    return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), rr: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
  const t = document.getElementById('toast');
  return {vh: innerHeight, vw: innerWidth, head: r('#gateSheet .auth64-head'), toast: r('#toast'),
    on: t.classList.contains('is-on'), bodyTop: document.querySelector('#gateSheet .auth64-body').getBoundingClientRect().top,
    title: r('#signupFlow .su:not([hidden]) .su-title'), cta: r('#signupFlow .su:not([hidden]) .su-cta'),
    field: r('#signupFlow .su:not([hidden]) .su-input'), code: r('#suCodeBox'), opt: r('#suOpt'),
    scroll: (() => { const b = document.querySelector('#gateSheet .auth64-body'); return [b.scrollHeight, b.clientHeight]; })(),
    docW: document.documentElement.scrollWidth};
}"""
def ov(a, b): return bool(a and b and a["t"] < b["b"] and b["t"] < a["b"] and a["l"] < b["rr"] and b["l"] < a["rr"])

with sync_playwright() as p:
    br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    # A) landscape 667x375 — toast band, step2/3
    for w, h, mob in ((667, 375, True), (844, 390, True)):
        ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');localStorage.setItem('ttokttok_textsize_v1','md');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        mock(pg); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000); pg.wait_for_timeout(200)
        pg.eval_on_selector("#gateSignupLink", "el => el.click()"); pg.wait_for_timeout(350)
        pg.fill("#suPhone", "010-9999-8888"); pg.eval_on_selector("#suSend", "el => el.click()"); pg.wait_for_timeout(600)
        g = pg.evaluate(GEO)
        print(w, "step2", json.dumps(g, ensure_ascii=False))
        print("   toast vs head", ov(g["toast"], g["head"]), "vs title", ov(g["toast"], g["title"]), "vs cta", ov(g["toast"], g["cta"]), "vs code", ov(g["toast"], g["code"]))
        pg.screenshot(path=os.path.join(ROOT, "preview", "_probe66", "L_step2_%d.png" % w))
        pg.click('[data-su-digit="1"]')
        pg.keyboard.type("123456", delay=40); pg.wait_for_timeout(150)
        st = pg.evaluate("window.__ttokttokOtp66.state()")
        print("   typed:", st)
        pg.screenshot(path=os.path.join(ROOT, "preview", "_probe66", "L_step2_filled_%d.png" % w))
        pg.eval_on_selector("#suVerify", "el => el.click()"); pg.wait_for_timeout(600)
        g3 = pg.evaluate(GEO)
        print("   step3", json.dumps(g3, ensure_ascii=False))
        print("   toast vs title3", ov(g3["toast"], g3["title"]), "vs cta3", ov(g3["toast"], g3["cta"]), "vs field", ov(g3["toast"], g3["field"]))
        pg.screenshot(path=os.path.join(ROOT, "preview", "_probe66", "L_step3_%d.png" % w))
        print("   errs", errs[:2])
        ctx.close()

    # B) 320 — cells fit, typing/backspace/paste/arrow
    ctx = br.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');localStorage.setItem('ttokttok_textsize_v1','xl');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    mock(pg); pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000); pg.wait_for_timeout(200)
    pg.eval_on_selector("#gateSignupLink", "el => el.click()"); pg.wait_for_timeout(350)
    pg.fill("#suPhone", "010-9999-8888"); pg.eval_on_selector("#suSend", "el => el.click()"); pg.wait_for_timeout(600)
    cells = pg.evaluate("""() => [...document.querySelectorAll('#signupFlow [data-su-digit]')].map(c => {
      const b = c.getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width)}; })""")
    box = pg.evaluate("() => { const b = document.getElementById('suCodeBox').getBoundingClientRect(); return {l: Math.round(b.left), r: Math.round(b.right)}; }")
    print("320 cells", cells, "box", box, "last cell inside", cells[-1]["r"] <= 320, "docW", pg.evaluate("document.documentElement.scrollWidth"))
    pg.click('[data-su-digit="1"]'); pg.keyboard.type("12", delay=60)
    print("after 12:", pg.evaluate("window.__ttokttokOtp66.state()"))
    pg.keyboard.press("Backspace"); pg.wait_for_timeout(80)
    print("after backspace (empty cell -> prev cleared):", pg.evaluate("window.__ttokttokOtp66.state()"))
    pg.keyboard.type("3456", delay=50)
    print("after 3456:", pg.evaluate("window.__ttokttokOtp66.state()"))
    pg.keyboard.press("ArrowLeft"); pg.keyboard.press("ArrowLeft")
    print("after arrowleft x2:", pg.evaluate("window.__ttokttokOtp66.state()"))
    pg.keyboard.press("Delete")
    print("after delete:", pg.evaluate("window.__ttokttokOtp66.state()"))
    print("cls", pg.evaluate("() => document.getElementById('suCodeBox').className"))
    pg.screenshot(path=os.path.join(ROOT, "preview", "_probe66", "P_step2_partial_320xl.png"))
    # paste 6 digits
    pg.evaluate("""() => {
      const dt = new DataTransfer(); dt.setData('text/plain', '654321');
      const ev = new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true});
      document.querySelector('#signupFlow [data-su-digit="3"]').dispatchEvent(ev);
    }""")
    pg.wait_for_timeout(120)
    print("after paste:", pg.evaluate("window.__ttokttokOtp66.state()"))
    pg.screenshot(path=os.path.join(ROOT, "preview", "_probe66", "P_step2_pasted_320xl.png"))
    print("errs", errs[:3])
    ctx.close()
    br.close()
