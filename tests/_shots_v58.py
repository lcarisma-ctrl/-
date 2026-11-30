#!/usr/bin/env python3
"""v58 대표 스크린샷 — 역할 랜딩·GPS·도착 안내·로그인 키보드·선생님 카드(라이트/다크)."""
import os, sys, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright

URL = "file://" + os.path.join(ROOT, "index.html")
SHOT = os.path.join(ROOT, "preview")
ARGS = ["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"]

def ctx(br, w, h, theme="light", ts="md", geo=None):
    c = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=False, has_touch=True, locale="ko-KR")
    c.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
    c.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s')}catch(e){}" % ts)
    c.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1')}catch(e){}")
    if geo:
        c.grant_permissions(["geolocation"])
        c.set_geolocation({"latitude": geo[0], "longitude": geo[1]})
    return c

def login(page, role):
    page.goto(URL + "?intro=0&skipTutorial=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(250)
    page.eval_on_selector('#gateCta', "el => el.click()")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
    page.wait_for_timeout(700)

def shot(page, name):
    page.screenshot(path=os.path.join(SHOT, name + ".png"))
    print("shot", name)

def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=ARGS)
        # 1) 보호자 홈 (GPS 없음) — 도착 안내(시간 추정)
        page = ctx(br, 390, 844).new_page()
        login(page, "customer")
        shot(page, "v58_guardian_home_arrival")
        # 2) 선생님 찾기 라이트/다크 + GPS 허용
        for theme in ("light", "dark"):
            pg = ctx(br, 390, 844, theme=theme, geo=(37.7231, 126.7646)).new_page()
            login(pg, "customer")
            pg.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
            pg.wait_for_timeout(300)
            pg.eval_on_selector('#gpsRetry', "el => el.click()")
            pg.wait_for_timeout(1400)
            shot(pg, "v58_teachers_gps_390_%s" % theme)
            print("gps", pg.evaluate("() => window.__ttokttokGps"))
            print("first dist", pg.eval_on_selector("#teacherList .teacher", "el => el.getAttribute('data-teacher') + ' ' + (el.querySelector('.t-dist')||{}).textContent"))
        # 3) GPS 거부
        pg = ctx(br, 390, 844).new_page()
        pg.add_init_script("navigator.geolocation.getCurrentPosition = (ok, err) => err({code:1, message:'denied'})")
        login(pg, "customer")
        pg.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
        pg.wait_for_timeout(250)
        pg.eval_on_selector('#gpsRetry', "el => el.click()")
        pg.wait_for_timeout(700)
        shot(pg, "v58_teachers_gps_denied_390")
        print("denied", pg.evaluate("() => window.__ttokttokGps"))
        # 4) 선생님 오늘 방문 → 출발 → 보호자 도착 안내
        tp = ctx(br, 390, 844).new_page()
        login(tp, "therapist")
        shot(tp, "v58_teacher_today")
        tp.eval_on_selector('[data-tp-depart="s1"]', "el => el.click()")
        tp.wait_for_timeout(500)
        shot(tp, "v58_teacher_departed")
        tp.eval_on_selector('#rolePill', "el => el.click()")
        tp.wait_for_timeout(150)
        tp.eval_on_selector('#roleSheet [data-role-switch="customer"]', "el => el.click()")
        tp.wait_for_timeout(600)
        shot(tp, "v58_guardian_arrival_moving")
        print("arrival", tp.eval_on_selector("#homeArrival", "el => el.textContent.replace(/\\s+/g,' ')"))
        # 5) 관리자 대시보드/공지
        ad = ctx(br, 390, 844).new_page()
        login(ad, "admin")
        shot(ad, "v58_admin_dashboard")
        # 6) 로그인 시트 + 키보드 시뮬레이션(390x664)
        g = ctx(br, 390, 844).new_page()
        g.goto(URL + "?intro=0&skipTutorial=1")
        g.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        g.wait_for_timeout(200)
        g.eval_on_selector('#gateCta', "el => el.click()")
        g.wait_for_timeout(300)
        shot(g, "v58_login_sheet")
        g.set_viewport_size({"width": 390, "height": 544})
        g.wait_for_timeout(300)
        g.evaluate("() => { window.__ttokttokInput.simulateKeyboard(300); }")
        g.wait_for_timeout(500)
        shot(g, "v58_login_sheet_keyboard")
        print("kb state", g.evaluate("() => window.__ttokttokInput.state()"))
        print("sheet", g.eval_on_selector("#gateSheet .sheet", "el => {const r=el.getBoundingClientRect(); return [r.top,r.bottom,window.innerHeight, getComputedStyle(el).maxHeight]}"))
        print("roles visible", g.evaluate("() => {const b=document.querySelectorAll('#gateRoles .role-card'); return [...b].map(x=>{const r=x.getBoundingClientRect();return r.bottom<=window.innerHeight})}"))
        # 7) 저장된 계정 카드
        g.evaluate("() => { const l=[{id:'a1',name:'김순자',phone:'01012345678',role:'customer',lastLoginAt:'2026-11-20T00:00:00Z',lastUsedAt:'2026-11-20T00:00:00Z',passRemaining:3},{id:'a2',name:'박정호',phone:'01012345678',role:'customer',lastLoginAt:'2026-11-25T00:00:00Z',lastUsedAt:'2026-11-25T00:00:00Z',passRemaining:0}]; localStorage.setItem('ttokttok_saved_accounts_v1', JSON.stringify(l)); }")
        g.evaluate("() => { document.querySelector('#gateSheet').classList.remove('is-open'); document.querySelector('#entryGate').classList.add('is-open'); }")
        g.eval_on_selector('#gateCta', "el => el.click()")
        g.wait_for_timeout(300)
        shot(g, "v58_saved_accounts")
        br.close()

if __name__ == "__main__":
    main()
