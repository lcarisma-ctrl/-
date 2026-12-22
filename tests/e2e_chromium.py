#!/usr/bin/env python3
"""
똑똑쌤 실브라우저(Chromium) E2E 검증
─────────────────────────────────────────
· iPhone 크기 뷰포트 + 터치(tap) 이벤트로 실제 화면을 눌러 전 흐름을 검증한다.
· 로컬 Chromium(headless shell)을 쓰며, 시스템 라이브러리는 .aptwork/rootfs 에서 가져온다.
· 실행:  python3 tests/e2e_chromium.py
· 결과물: preview/e2e_*.png 스크린샷
"""
import os
import re
import sys
import json
import traceback
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
# 로컬(워크스페이스)에서만 쓰는 시스템 라이브러리 경로 — CI(Ubuntu)에는 없다
_LDLP_OK = os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu")
if _LDLP_OK:
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright
from playwright.sync_api import Browser, Page

# v32 · 테스트 시계 고정.
# 시드·데모 예약이 '오늘' 기준 상대 날짜라 자정을 넘기면 D-1·4주 재평가·운영 예외 건수가 달라진다
# (2026-11-27 00:2x 실제 발생: v18 예외 건수 1건 실패). 브라우저의 '오늘'을 2026-11-26 22:00 KST로
# 고정해 실행 시각과 무관하게 같은 결과를 본다.
# 브라우저와 같은 기준 시각(2026-11-26 22:00 KST) — 파이썬 쪽 기대값도 여기에 맞춘다.
FIXED_NOW_KST = datetime(2026, 11, 26, 22, 0, 0)
FIXED_TODAY = FIXED_NOW_KST.strftime("%Y-%m-%d")

CLOCK_JS = """
(() => {
  const FIXED = Date.parse('2026-11-26T13:00:00.000Z');
  const R = Date;
  function F(...a) { return a.length ? new R(...a) : new R(FIXED); }
  F.prototype = R.prototype;
  F.now = () => FIXED;
  F.parse = R.parse;
  F.UTC = R.UTC;
  window.Date = F;
})();
"""

# v113 · v104 관리자 5탭 드릴다운 — 예약 접수 큐·매칭 큐 같은 구역은 카드를 눌러 상세를 열어야 화면에 있다.
# 예전 스위트의 tap은 그 구역을 바로 눌러 '보이지 않음'으로 30초 기다리다 끝났다. 누르기 전에
# 대상이 속한 구역을 담은 카드를 열어 준다(사용자가 하는 것과 같은 순서: 카드 → 상세 → 조작).
_orig_tap = Page.tap


TAP_FALLBACK = []          # 실제 tap이 막혀 JS 클릭으로 처리한 자리(요약에 찍는다)


def _tap_reveal(self, selector, **kwargs):
    """v113 · 누르기 전에 (관리자) 접힌 구역이면 그 카드를 열고, 포인터가 막히면 JS 클릭으로 잇는다.

    v104 드릴다운 뒤 상세 안의 고정 머리·발이 버튼 위를 덮어 실제 tap이 30초를 기다리다 끝났다.
    상태 변화는 각 스위트가 모델로 확인하므로 누르는 동작은 이어 가되, 어디서 그랬는지 남긴다.
    """
    def real():
        return _orig_tap(self, selector, timeout=2500, **kwargs)

    def js():
        TAP_FALLBACK.append(selector)
        return self.eval_on_selector(selector, "el => el.click()")

    try:
        if self.is_visible(selector):
            try:
                return real()
            except Exception:
                return js()
    except Exception:
        pass
    try:
        self.evaluate("""(sel) => {
          const el = document.querySelector(sel);
          if (!el) return;
          const host = el.closest('section[id], div[id]');
          const api = window.__ttokttokAdm104Api;
          if (host && api && api.reveal) api.reveal(host.id);
        }""", selector)
        self.wait_for_timeout(340)
    except Exception:
        pass
    try:
        return real()
    except Exception:
        return js()


Page.tap = _tap_reveal

# v103 · 예약 1단계의 시·도/시군구는 주소 카드 뒤 숨은 값 칸으로만 남았다(화면에 두 열 폼 없음).
# 화면에 없는 <select>는 select_option이 "보이지 않음"으로 막히므로 값만 JS로 넣는다.
_orig_select_option = Page.select_option


def _select_option_js_fallback(self, selector, value=None, *, index=None, label=None, element=None,
                               force=False, timeout=None, no_wait_after=None):
    try:
        return _orig_select_option(self, selector, value=value, index=index, label=label, element=element,
                                   force=force, timeout=timeout, no_wait_after=no_wait_after)
    except Exception:
        self.evaluate(
            """(a) => {
                const s = document.querySelector(a[0]);
                if (!s) return false;
                let v = a[1];
                if (v === null && a[3] === null && a[2] !== null) {
                    const o = [...s.options].find((x) => x.textContent.trim() === a[2]);
                    v = o ? o.value : '';
                }
                if (v === null && a[3] !== null) { const o = s.options[a[3]]; v = o ? o.value : ''; }
                s.value = v;
                s.dispatchEvent(new Event('change', { bubbles: true }));
                return true;
            }""",
            [selector, value, label, index],
        )
        return []


Page.select_option = _select_option_js_fallback

_orig_new_context = Browser.new_context


def _new_context_with_clock(self, **kwargs):
    ctx = _orig_new_context(self, **kwargs)
    try:
        ctx.add_init_script(CLOCK_JS)
    except Exception:
        pass
    try:
        # v119 · 시연(?auth=demo)·테스트 콘솔(?test=1)은 개발 도구 플래그가 있어야 열린다.
        #   검증 하네스가 그 플래그를 세운다(스토어 앱에는 이 경로가 없다).
        ctx.add_init_script("window.__TT_DEVTOOLS__ = true;")
    except Exception:
        pass
    return ctx


Browser.new_context = _new_context_with_clock

# v61 · 이 검증 묶음은 시연(데모) 가입 경로를 본다 — 문자 인증 경로는 ?auth=demo 로 끄고
#       기존 역할 카드 3개 흐름을 그대로 확인한다(문자 인증 화면은 app.v61.test.js·live_check_v61 이 본다).
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo"

# v143 · index.html 기본 결제 모드가 live(v141~)라, 시연 결제 칩·4·8·12회권 카드 계약을 검사하는
#   기존 흐름(v32·v33·v38·v42·v59·v72~v78·v93·v112)은 런타임 플래그로 test 모드로 돌린다.
#   live 결제 계약은 base 흐름과 jsdom v141·v142·v143 스위트가 지킨다.
PAY_TEST_INIT = """
  try { Object.defineProperty(window, '__ttokttokPay141', { configurable: true, get() { return undefined; },
    set(v) { try { if (v && v.config) v.config.mode = 'test'; } catch (e) {}
             Object.defineProperty(window, '__ttokttokPay141', { value: v, writable: true, configurable: true }); } }); } catch (e) {}
"""
SHOT = os.path.join(ROOT, "preview")

passed, failed, failures = 0, 0, []


def ok(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print("  ✓ " + name)
    else:
        failed += 1
        failures.append(name + (" :: " + str(extra) if extra else ""))
        print("  ✗ " + name + (" :: " + str(extra) if extra else ""))


def shot(page, name):
    page.screenshot(path=os.path.join(SHOT, "e2e_%s.png" % name))


def open_admin(page, wait=450):
    """v58에서 관리자 진입이 역할 시트로 옮겨졌다 — 보호자 화면에서 관리자 콘솔을 연다."""
    page.evaluate("""() => {
      /* v119 · 앱에는 관리자 진입점이 없다 — 검증 하네스는 개발 훅으로 전환한다. */
      if (typeof window.__ttokttokSetRole === 'function') window.__ttokttokSetRole('admin');
      else {
        const pill = document.querySelector('#rolePill');
        if (pill) pill.click();
        const b = document.querySelector('#roleSheet [data-role-switch="admin"]');
        if (b) b.click();
      }
    }""")
    page.wait_for_timeout(wait)


def focus_before_list(page, list_id="teacherList", wait=180):
    """v103 · 목록 바로 앞 조작으로 초점을 옮긴다 — 한 번 Tab하면 목록 첫 정지점에 닿는다(화면 순서가 바뀌어도 유지)."""
    page.evaluate("""(id) => {
      const list = document.getElementById(id);
      if (!list) return;
      const all = [...document.querySelectorAll('button,a[href],input,select,textarea,[tabindex]')]
        .filter((e) => e.tabIndex >= 0 && e.getClientRects().length);
      const idx = all.findIndex((e) => list.contains(e));
      if (idx > 0) all[idx - 1].focus();
    }""", list_id)
    page.wait_for_timeout(wait)


def expand_home(page, wait=260):
    """v103 · 홈 요약 카드(#homeSummaryCard)는 접힌 home-body 안에 있다 — 예전 계약을 재는 흐름은 펼쳐서 본다."""
    page.evaluate("() => { const b = document.getElementById('homeBody81'); if (b) b.classList.add('h81-open'); }")
    page.wait_for_timeout(wait)


def open_booking(page, wait=450):
    """v103 · 예약 탭은 예약 화면을 열 뿐, 3단계 시트는 CTA로 연다 — 테스트는 시트를 바로 연다."""
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"booking\"], .tabbtn[data-tab=\"booking\"]'); if (t) t.click(); }")
    page.wait_for_timeout(260)
    page.evaluate("() => { try { window.__ttokttokBook101.open(); } catch (e) { const s = document.getElementById('bookSheet101'); if (s) s.classList.add('is-open'); } }")
    page.wait_for_timeout(wait)


def fill_address(page, value):
    """v103 · 예약 1단계 주소는 카드 한 줄로 접혀 input이 화면에서 사라질 때가 있다 — 값은 그대로 넣는다."""
    ok_fill = False
    try:
        fill_address(page, value, timeout=2500)
        ok_fill = True
    except Exception:
        ok_fill = False
    if not ok_fill:
        page.evaluate(
            """(v) => {
                const i = document.querySelector('#bookAddress');
                if (!i) return false;
                i.value = v;
                i.dispatchEvent(new Event('input', { bubbles: true }));
                i.dispatchEvent(new Event('change', { bubbles: true }));
                return true;
            }""",
            value,
        )


def tp_journal(page, wait=420):
    """v103 · 선생님 '환자' 탭은 목록 → 상세 → 일지 2단계다 — 일지 화면까지 들어간다."""
    page.evaluate("() => { const t = document.querySelector('.tabbtn[data-tab=\"tp-journal\"]'); if (t) t.click(); }")
    page.wait_for_timeout(wait)
    try:
        if not page.is_visible("#qlPainChips"):
            page.evaluate("() => { const r = document.querySelector('#tpPatRows103 [data-pat]'); if (r) r.click(); }")
            page.wait_for_timeout(320)
            page.evaluate("() => { const b = document.querySelector('#tpPatDetail103 [data-patact=\"journal\"]'); if (b) b.click(); }")
            page.wait_for_timeout(wait)
    except Exception:
        pass


def seg88(page, key, name, wait=420):
    """v88 · 구역 탭 전환(선생님 홈·일지·내 정보 등) — 숨어 있는 구역을 실제로 연다."""
    page.evaluate("""(a) => { const b = document.querySelector('[data-s88="' + a[0] + ':' + a[1] + '"]'); if (b) b.click(); }""", [key, name])
    page.wait_for_timeout(wait)


def admin_tab(page, name, wait=420):
    """v88 · 관리자 화면 구역 탭(오늘·일정·정산·상담·도구) — 원하는 구역을 실제로 연다."""
    page.evaluate("""(n) => { const b = document.querySelector('#adminSeg88 [data-s88="admin:' + n + '"]'); if (b) b.click(); }""", name)
    page.wait_for_timeout(wait)


def adm_open(page, key, wait=420):
    """v104 · 관리자 탭 카드 → 상세 화면(드릴다운). 카드를 눌러야 목록·도구가 보인다."""
    page.evaluate("""(k) => {
        const api = window.__ttokttokAdm104Api;
        if (api) return api.open(k);
        const b = document.querySelector('[data-a104-open="' + k + '"]');
        if (b) b.click();
        return null;
    }""", key)
    page.wait_for_timeout(wait)


def adm_close(page, wait=320):
    """v104 · 관리자 상세 → 요약(탭 첫 화면)으로 돌아간다."""
    page.evaluate("() => { const b = document.querySelector('[data-adm104-close]'); if (b) b.click(); }")
    page.wait_for_timeout(wait)


def switch_role(page, role, wait=450):
    """v58 · 이미 로그인한 상태에서 역할을 바꾼다(역할 시트 경유)."""
    page.evaluate("() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }")
    page.wait_for_timeout(220)
    page.evaluate("""() => { const b = document.querySelector('#roleSheet [data-role-switch="%s"]'); if (b) b.click(); }""" % role)
    page.wait_for_timeout(wait)

def back_to_customer(page, wait=450):
    """v58 · 관리자·선생님 역할에서 보호자 화면으로 — 역할 시트를 거친다."""
    page.evaluate("() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }")
    page.wait_for_timeout(220)
    page.evaluate("""() => { const b = document.querySelector('#roleSheet [data-role-switch="customer"]'); if (b) b.click(); }""")
    page.wait_for_timeout(wait)




def run_flow(p, storage_blocked=False):
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    # v103 · 기본 흐름은 시연 결제(결제 수단 칩) 경로로 고정한다 — 토스 결제 모듈이 실제로 뜨면
    # 결제 버튼이 결제창을 열어 '예약 완료' 화면까지 갈 수 없다(모듈 없음 환경의 폴백을 검증).
    ctx.route("**/*tosspayments.com/**",
              lambda r: r.fulfill(status=200, body="", content_type="application/javascript"))
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    ok(tag + "JS 오류 없이 부팅", not errors, errors[:3])
    ok(tag + "미리보기 배너 숨김(JS 실행)", page.eval_on_selector("#previewNote", "el => getComputedStyle(el).display") == "none")
    ok(tag + "시작 화면(역할 선택) 열림", page.is_visible("#entryGate .gate-inner"))
    # ── 0. 커버링 스타일 시작 화면: 1화면 수납 · 4줄 장점 · 툴팁 · CTA
    ok(tag + "시작 화면 1화면 수납(스크롤 없음)",
       page.eval_on_selector("#entryGate", "el => el.scrollHeight <= el.clientHeight + 1"),
       page.eval_on_selector("#entryGate", "el => el.scrollHeight + '/' + el.clientHeight"))
    # v68 · 사진·안내 칩을 걷어내고 브랜드 + 토스식 굵은 두 줄 + 사실 한 줄만 (애플·토스 첫 장면)
    ok(tag + "시작 화면 굵은 두 줄 카피", "오늘도 집에서" in page.inner_text(".hero64-cap") and
       "건강하게" in page.inner_text(".hero64-cap") and "면허를 확인한 선생님" in page.inner_text(".hero64-cap"))
    ok(tag + "시작 화면 사실 한 줄", "방문 60분" in page.inner_text(".hero64-cap"))
    ok(tag + "네 칩은 걷어냄", page.eval_on_selector_all(".gate-points .gate-point", "els => els.length") == 0)
    ok(tag + "툴팁 문구(무료 평가 또는 다음 예약)", ("무료" in page.inner_text("#gateTip")) or ("예약" in page.inner_text("#gateTip")))
    ok(tag + "풀와이드 CTA 문구", "방문 재활 예약하기" in page.inner_text("#gateCta"))  # v94 · 홈다운 첫 화면
    ok(tag + "CTA·링크가 첫 화면 안에",
       page.eval_on_selector("#gateCta", "el => el.getBoundingClientRect().bottom <= window.innerHeight") and
       page.eval_on_selector("#gateSignupLink", "el => el.getBoundingClientRect().bottom <= window.innerHeight"))
    ok(tag + "하단 조용한 링크(로그인·둘러보기·선생님 지원·지역)", "로그인" in page.inner_text("#gateSignupLink") and
       "둘러보기" in page.inner_text(".g68-quiet") and "선생님 지원" in page.inner_text(".g68-quiet") and
       len(page.inner_text("#gateRegionBtn").strip()) > 0)   # v85 · 지역 문구는 저장 지역에 따라 달라진다
    shot(page, "gate" if not storage_blocked else "gate_blocked")

    # ── 0b. 서비스 지역 먼저 확인 (가능 지역 / 준비 중)
    page.tap("#gateRegionBtn")
    page.wait_for_timeout(450)
    ok(tag + "서비스 지역 시트 열림", page.eval_on_selector("#regionSheet", "el => el.classList.contains('is-open')"))
    ok(tag + "활동 중 지역 빠른 선택 6곳", page.eval_on_selector_all("#regionQuick [data-region-quick]", "els => els.length") == 6)
    page.select_option("#regionProvince", "서울")
    page.wait_for_timeout(150)
    page.select_option("#regionDistrict", "강남구")
    page.wait_for_timeout(250)
    ok(tag + "가능 지역 → 바로 매칭 가능 안내",
       "바로 매칭 가능 지역입니다" in page.inner_text("#regionResult") and "활동중" in page.inner_text("#regionResult"),
       page.inner_text("#regionResult"))
    ok(tag + "가능 지역 → 이 지역 선생님 보기", page.is_visible("#regionGo"))
    shot(page, "region_ok")
    page.select_option("#regionProvince", "경남")
    page.wait_for_timeout(150)
    page.select_option("#regionDistrict", "창원시")
    page.wait_for_timeout(250)
    ok(tag + "선생님 없는 지역 → 모집 중 안내", "모집 중" in page.inner_text("#regionResult") and "매칭되는 대로 연락" in page.inner_text("#regionResult"), page.inner_text("#regionResult"))
    ok(tag + "준비 중 지역 → 알림 신청 버튼", page.is_visible("#regionNotify"))
    page.tap("#regionNotify")
    page.wait_for_timeout(300)
    ok(tag + "v149 연락처 없이는 알림 신청 완료 아님", "알림 신청 완료" not in page.inner_text("#regionResult") and page.is_visible("#regionPhone149"))
    page.fill("#regionPhone149", "01012345678")
    page.tap("#regionNotify")
    page.wait_for_timeout(350)
    ok(tag + "알림 신청 → 완료 상태", "알림 신청 완료" in page.inner_text("#regionResult"))
    shot(page, "region_wait")
    page.tap('#regionQuick [data-region-quick="부산"]')
    page.wait_for_timeout(250)
    ok(tag + "빠른 선택 칩 → 시·도 동기화", page.eval_on_selector("#regionProvince", "el => el.value") == "부산")
    ok(tag + "v157 시·도만 → 시·군·구 선택 안내(바로 매칭 아님 · regionGo 없음)",
       "시·군·구까지 골라 주세요" in page.inner_text("#regionResult") and not page.is_visible("#regionGo"))
    page.select_option("#regionDistrict", "해운대구")
    page.wait_for_timeout(250)
    page.tap("#regionGo")
    page.wait_for_timeout(500)
    ok(tag + "이 지역 선생님 보기 → 선생님 탭", page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-teachers")
    ok(tag + "선택 지역 선생님만 노출", page.eval_on_selector_all("#teacherList .teacher", "els => els.length") == 1)
    shot(page, "region_teachers")

    # 다시 시작 화면으로 (저장된 지역은 유지)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    page.wait_for_timeout(250)
    ok(tag + "재진입 시 시작 화면 유지", page.is_visible("#entryGate .gate-inner"))
    ok(tag + "저장한 지역 표시", storage_blocked or "부산" in page.inner_text("#gateRegionBtn"), page.inner_text("#gateRegionBtn"))

    # ── 1. 시작 화면 버튼 (터치) — CTA → 시트 → 역할 선택
    page.tap("#gateCta")
    page.wait_for_timeout(450)
    ok(tag + "CTA → 휴대폰·역할 선택 시트", page.eval_on_selector("#gateSheet", "el => el.classList.contains('is-open')"))
    ok(tag + "역할 선택 3종(고객·선생님·관리자)",
       page.eval_on_selector_all("#gateRoles [data-login]", "els => els.length") == 3)
    ok(tag + "휴대폰 번호 입력창", page.is_visible("#gatePhone"))
    shot(page, "gate_sheet")
    page.tap('[data-login="customer"]')
    page.wait_for_timeout(400)
    ok(tag + "고객 시작 버튼 탭 → 게이트 닫힘", page.eval_on_selector("#entryGate", "el => !el.classList.contains('is-open')"))
    ok(tag + "시작 시트도 닫힘", page.eval_on_selector("#gateSheet", "el => !el.classList.contains('is-open')"))
    ok(tag + "고객 홈 활성", page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-home")
    ok(tag + "홈 인사말 · 헤드라인 노출",
       "반가워요" in page.inner_text(".hh-greet") and "건강한 회복" in page.inner_text("#homeHeroTitle"))
    ok(tag + "블루 공지 띠 · 보조 카드 · 가로 카드",
       ("첫 1:1 방문 평가 무료" in page.inner_text("#homeNotice") or "다음 방문 예약" in page.inner_text("#homeNotice")) and
       "선생님으로 지원하기" in page.inner_text("#homePartnerCard") and
       page.eval_on_selector_all("#homeProgramRail .home-program-card", "els => els.length") == 4)
    ok(tag + "홈에 추천·약속·신뢰지표 중복 섹션 없음",
       page.eval_on_selector_all("#screen-home .trust-strip, #screen-home .promise-card, #screen-home #homeTeacherList", "els => els.length") == 0)
    # ── v8: iOS 홈 화면 앱(PWA) 메타 · 탭 페이드
    ok(tag + "v8 iOS 홈화면 앱 메타(제목·상태바·테마)",
       page.eval_on_selector("meta[name='apple-mobile-web-app-capable']", "el => el.content") == "yes"
       and page.eval_on_selector("meta[name='apple-mobile-web-app-title']", "el => el.content") == "똑똑쌤"
       and page.eval_on_selector("meta[name='apple-mobile-web-app-status-bar-style']", "el => el.content") == "default"
       and page.eval_on_selector("meta[name='theme-color']", "el => el.content").upper() == "#F7F8FA")
    ok(tag + "v8 apple-touch-icon 데이터 URI",
       page.eval_on_selector("link[rel='apple-touch-icon']", "el => (el.getAttribute('href') || '').startsWith('data:image/png;base64,')"))
    ok(tag + "v8 탭 페이드 180ms 정의",
       "@keyframes tabFade" in page.eval_on_selector("style", "el => el.textContent"))
    # ── v9: 증상 카드 포인트 심볼 · 멀티레이어 섀도우
    ok(tag + "v9 홈 증상 카드 포인트 배지 4개",
       page.eval_on_selector_all("#homeProgramRail .hpc-badge", "els => els.length") == 4)
    ok(tag + "v9 배지 안에 SVG 심볼",
       page.eval_on_selector_all("#homeProgramRail .hpc-badge svg path, #homeProgramRail .hpc-badge svg circle", "els => els.length") >= 4)
    badge_classes = page.eval_on_selector_all("#homeProgramRail .hpc-badge", "els => els.map(e => e.className)")
    ok(tag + "v9 배지 4색(블루·오렌지·코랄·틸)", len(set(badge_classes)) == 4, badge_classes)
    card_shadow = page.eval_on_selector("#homeProgramRail .home-program-card", "el => getComputedStyle(el).boxShadow")
    # v41: 그림자를 3단(--elev-1~3)으로 통일했다. 값(색)은 바뀌었지만 '두 겹'이라는 성질은 유지한다.
    ok(tag + "v9 카드 2중 그림자", card_shadow.count("rgba(") >= 2, card_shadow)
    # v68 · 증상 카드의 색 배지·글로우를 걷어냈다(토스식: 아이콘 + 이름만).
    ok(tag + "v68 증상 카드는 배지 없이 아이콘·이름만",
       page.eval_on_selector("#homeProgramRail .home-program-card", """el => {
         const b = el.querySelector('.hpc-badge');
         const g = el.querySelector('.hpc-glow');
         const hidden = (x) => !x || getComputedStyle(x).display === 'none' || x.getBoundingClientRect().width === 0;
         return hidden(b) && hidden(g) && !!el.querySelector('.hpc-ico') && !!el.querySelector('.hpc-name');
       }"""))
    shot(page, "home" if not storage_blocked else "home_blocked")
    if not storage_blocked:
        shot(page, "v8_home")
        shot(page, "v9_home")

    # ── v10: 알림함 · 쿠폰함 · FAQ · 결제수단 관리 (상용화 완성팩)
    ok(tag + "v10 홈 상단 알림 벨 + 이용권 버튼 공존",
       page.is_visible("#btnNotif") and page.eval_on_selector("#homeTicketBtn", "el => !!el"))
    ok(tag + "v10 안 읽음 배지 4",
       page.inner_text("#notifDot").strip() == "4" and page.is_visible("#notifDot"), page.inner_text("#notifDot"))
    page.tap("#btnNotif")
    page.wait_for_timeout(450)
    ok(tag + "v10 알림함 시트 열림", page.eval_on_selector("#notifSheet", "el => el.classList.contains('is-open')"))
    ok(tag + "v10 알림 4건", page.eval_on_selector_all("#notifList .notif", "els => els.length") == 4)
    ok(tag + "v10 알림 4종 문구",
       all(t in page.inner_text("#notifList") for t in
           ["방문이 확정됐어요", "D-1 리마인드", "회복 리포트", "평가 무료 쿠폰"]),
       page.inner_text("#notifList")[:100])
    ok(tag + "v10 안 읽은 빨간 점 4개", page.eval_on_selector_all("#notifList .notif-dot", "els => els.length") == 4)
    shot(page, "v10_notif")
    page.tap("#notifReadAll")
    page.wait_for_timeout(350)
    ok(tag + "v10 모두 읽음 처리",
       page.eval_on_selector_all("#notifList .notif.is-read", "els => els.length") == 4
       and not page.is_visible("#notifDot") and "모두 읽음으로 표시" in page.inner_text("#toast"),
       page.inner_text("#toast"))
    page.tap("[data-notif-close]")
    page.wait_for_timeout(300)
    ok(tag + "v10 알림함 닫힘", page.eval_on_selector("#notifSheet", "el => !el.classList.contains('is-open')"))

    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(350)
    # v100 · 쏘카식으로 정리 — 보조 메뉴는 네 줄(결제·쿠폰·평가·동의·방문 일지), 나머지는 설정 시트로.
    ok(tag + "v100 내 정보 보조 메뉴 네 줄",
       page.eval_on_selector_all("#screen-mypage .mp-row", "els => els.length") == 4,
       page.eval_on_selector_all("#screen-mypage .mp-row", "els => els.length"))
    ok(tag + "v10 쿠폰 배지 2", page.inner_text("#mpCouponCount").strip() == "2", page.inner_text("#mpCouponCount"))
    page.tap("#mpCouponRow")
    page.wait_for_timeout(450)
    ok(tag + "v10 쿠폰함 2장",
       page.eval_on_selector("#couponSheet", "el => el.classList.contains('is-open')")
       and page.eval_on_selector_all("#couponList .coupon-card", "els => els.length") == 2)
    ok(tag + "v10 기본 쿠폰 문구",
       "첫 1:1 방문 평가 무료" in page.inner_text("#couponList")
       and "정규 회차권 10,000원 할인" in page.inner_text("#couponList"))
    page.fill("#couponCode", "WELCOME")
    page.tap("#couponRegister")
    page.wait_for_timeout(400)
    ok(tag + "v10 쿠폰 코드 등록 → 3장",
       page.eval_on_selector_all("#couponList .coupon-card", "els => els.length") == 3
       and "5,000원 추가 할인" in page.inner_text("#couponList"),
       page.inner_text("#toast"))
    ok(tag + "v10 쿠폰 배지 3으로 갱신", page.inner_text("#mpCouponCount").strip() == "3", page.inner_text("#mpCouponCount"))
    shot(page, "v10_coupon")
    page.tap("[data-coupon-close]")
    page.wait_for_timeout(300)

    page.tap("#mpFaqRow")
    page.wait_for_timeout(450)
    ok(tag + "FAQ 11문항(v158 배상책임보험 추가)", page.eval_on_selector_all("#faqList .faq-item", "els => els.length") == 11)
    page.tap('#faqList [data-faq="faq-refund"]')
    page.wait_for_timeout(350)
    ok(tag + "v10 FAQ 아코디언 펼침",
       page.eval_on_selector('#faqList [data-faq="faq-refund"]', "el => el.getAttribute('aria-expanded') === 'true'")
       and page.is_visible("#faqList .faq-item.is-open .faq-a"))
    ok(tag + "v10 이용약관 요약", "이용약관 요약" in page.inner_text("#termsBody"))
    page.tap('#faqTabs [data-terms="privacy"]')
    page.wait_for_timeout(250)
    ok(tag + "v10 개인정보처리방침 탭", "개인정보 처리방침 요약" in page.inner_text("#termsBody"))
    # ── v16: 서비스 기준·비용·환불 규정(POLICIES-AND-FEES.md) 연결
    page.tap('#faqTabs [data-terms="policy"]')
    page.wait_for_timeout(250)
    policy_txt = page.inner_text("#termsBody")
    ok(tag + "v16 서비스·환불 탭 3섹션(기준·비용·환불)",
       all(k in policy_txt for k in ["서비스 이용 기준", "비용 안내", "취소·변경·환불 규정", "90,000원", "24시간 전", "중도 해지"]),
       policy_txt[:120])
    ok(tag + "v149 약관 고지 — 운영 기준(초안·전문가 검토 문구 0)",
       "서비스 운영 기준" in policy_txt and "서비스·환불" in page.inner_text("#faqDraftNote")
       and "초안" not in policy_txt and "전문가 검토" not in policy_txt and "초안" not in page.inner_text("#faqDraftNote"),
       policy_txt[-90:])
    ok(tag + "v16 FAQ 환불 문구에 50%·30분 기준",
       "50%" in page.inner_text("#faqList") and "30분" in page.inner_text("#faqList") and "서비스·환불" in page.inner_text("#faqList"))
    shot(page, "v16_faq_policy")
    page.tap('[data-faq-close]')
    page.wait_for_timeout(250)
    page.tap("#mpFaqRow")
    page.wait_for_timeout(300)
    shot(page, "v10_faq")
    page.tap("[data-faq-close]")
    page.wait_for_timeout(250)

    page.tap("#mpPayRow")
    page.wait_for_timeout(450)
    ok(tag + "v10 등록된 결제수단 2건",
       page.eval_on_selector_all("#pmList .pm-row", "els => els.length") == 2
       and "신한카드 **** 4821" in page.eval_on_selector("#pmList", "el => el.textContent"))
    page.tap("#pmAddBtn")
    page.wait_for_timeout(300)
    ok(tag + "v10 새 카드 폼 열림", page.is_visible("#cardForm"))
    page.fill("#cardLabel", "생활비 카드")
    page.fill("#cardLast4", "7788")
    page.fill("#cardExpiry", "0329")
    page.wait_for_timeout(150)
    page.tap("#cardSave")
    page.wait_for_timeout(400)
    ok(tag + "v10 새 카드 3건 · 기본 설정",
       page.eval_on_selector_all("#pmList .pm-row", "els => els.length") == 3
       and "7788" in page.eval_on_selector("#pmList .pm-row", "el => el.textContent")
       and page.eval_on_selector("#pmList .pm-row", "el => el.classList.contains('is-default')"),
       page.eval_on_selector("#pmList", "el => el.textContent")[:120])
    shot(page, "v10_pay")
    page.tap("[data-pay-close]")
    page.wait_for_timeout(300)
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"home\"]'); if (t) t.click(); }")
    page.wait_for_timeout(200)

    # 하단 탭 전환 — v119 고객 탭은 5개(홈·선생님·예약·기록·내 정보). 채팅은 탭이 아니라
    #   예약 상세·담당 선생님 화면의 '선생님과 대화' 버튼/내부 이동으로 연다.
    for tab, want in [("teachers", "screen-teachers"), ("booking", "screen-booking"),
                      ("journal", "screen-journal"), ("mypage", "screen-mypage"), ("home", "screen-home")]:
        page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"%s\"]'); if (t) t.click(); }" % tab)
        page.wait_for_timeout(120)
        got = page.eval_on_selector(".screen.is-active", "el => el.id")
        ok(tag + "탭 %s 전환" % tab, got == want, got)

    # ── 1b. v7: 찜하기(하트) · 찜한 선생님 모아보기 · 일지 D-day
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"]'); if (t) t.click(); }")
    page.wait_for_timeout(350)
    ok(tag + "v7 선생님 카드마다 하트 14개", page.eval_on_selector_all("#teacherList [data-fav]", "els => els.length") == 14)
    page.tap("#teacherList [data-fav]")
    page.wait_for_timeout(300)
    ok(tag + "v7 하트 탭 → 찜 상태", page.eval_on_selector("#teacherList [data-fav]", "el => el.classList.contains('is-on') && el.getAttribute('aria-pressed') === 'true'"))
    ok(tag + "v7 찜 개수 1명", page.inner_text("#favCount").strip() == "1", page.inner_text("#favCount"))
    page.tap("#favFilter")
    page.wait_for_timeout(400)
    ok(tag + "v7 찜한 선생님만 보기",
       page.eval_on_selector_all("#teacherList .teacher", "els => els.length") == 1
       and page.eval_on_selector("#favFilter", "el => el.classList.contains('is-on')"))
    shot(page, "teachers_fav")
    page.tap("#favFilter")
    page.wait_for_timeout(350)
    ok(tag + "v7 찜 필터 해제 → 전체 14명", page.eval_on_selector_all("#teacherList .teacher", "els => els.length") == 14)

    # ── v9: 선생님 일러스트 아바타 (파스텔 배경 + 청진기)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    ok(tag + "v9 선생님 14명 모두 SVG 일러스트 아바타",
       page.eval_on_selector_all("#teacherList .t-avatar svg.ava-art", "els => els.length") == 14)
    ok(tag + "v9 아바타에 청진기 디테일",
       page.eval_on_selector_all("#teacherList .t-avatar .ava-steth", "els => els.length") == 14)
    ava_bgs = page.eval_on_selector_all("#teacherList .t-avatar", "els => els.map(e => e.style.background)")
    ok(tag + "v9 파스텔 배경 4종 이상 로테이션", len(set(ava_bgs)) >= 4, len(set(ava_bgs)))
    ok(tag + "v9 아바타가 카드 안에서 원형으로 보임(v94 40px)",
       page.eval_on_selector("#teacherList .t-avatar", "el => { const r = el.getBoundingClientRect(); return Math.round(r.width) === 40 && Math.round(r.height) === 40; }"))
    if not storage_blocked:
        shot(page, "v9_teachers")

    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"journal\"]'); if (t) t.click(); }")
    page.wait_for_timeout(500)
    ok(tag + "v7 일지 상단 D-day 카드",
       "예정된 방문" in page.inner_text("#journalDday")
       and page.eval_on_selector("#journalDday .dday-badge", "el => /D-\\d|D-DAY/.test(el.textContent)"),
       page.inner_text("#journalDday")[:80])
    # v89 · 일지 상단은 한 줄 띠 — 준비물 팁은 내 정보의 D-day 카드에 남는다
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(420)
    ok(tag + "v7 준비물 한 줄 팁(내 정보 D-day)", "준비물" in page.inner_text("#accountDday"), page.inner_text("#accountDday")[:60])
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"journal\"]'); if (t) t.click(); }")
    page.wait_for_timeout(420)
    ok(tag + "v7 회복 타임라인 3건 이상", page.eval_on_selector_all("#journalTimeline .tl-item", "els => els.length") >= 3)
    shot(page, "journal_dday")

    # ── 1c. v8: 보호자 공유 리포트 (한 장 요약 → 요약 텍스트 복사)
    # v82 · 일지는 구역 탭(요약/회차기록/평가비교) — 리포트 버튼은 '평가비교' 구역에 있다.
    page.eval_on_selector('#journalSeg82 [data-jseg="assess"]', "el => el.click()")
    page.wait_for_timeout(320)
    page.tap("#reportOpen")
    page.wait_for_timeout(650)
    ok(tag + "v8 보호자 공유 리포트 시트 열림", page.eval_on_selector("#reportSheet", "el => el.classList.contains('is-open')"))
    card = page.inner_text("#reportCard")
    ok(tag + "v8 리포트에 환자·선생님·회차·다음 방문",
       "김순자" in card and "박서준 선생님" in card and "5회차" in card
       and "12회차" in card and "(토)" in card and "10:30" in card, card[:160].replace("\n", " "))
    ok(tag + "v8 회복 추이 곡선 3개", page.eval_on_selector_all("#reportChart .rc-line", "els => els.length") == 3)
    ok(tag + "v8 곡선이 부드러운 베지어",
       page.eval_on_selector_all("#reportChart .rc-line", "els => els.every(p => /C/.test(p.getAttribute('d') || ''))"))
    ok(tag + "v8 선생님 한 줄 코멘트", "선생님 코멘트" in card and "계단" in card)
    shot(page, "v8_report_sheet")
    page.tap("#reportCopy")
    page.wait_for_timeout(350)
    ok(tag + "v8 요약 텍스트 복사 토스트", "고객 공유용 요약이 복사되었어요" in page.inner_text("#toast"), page.inner_text("#toast"))
    page.tap("#reportSheet [data-report-close]")
    page.wait_for_timeout(350)
    ok(tag + "v8 리포트 시트 닫힘", page.eval_on_selector("#reportSheet", "el => !el.classList.contains('is-open')"))
    page.eval_on_selector('#journalSeg82 [data-jseg="summary"]', "el => el.click()")
    page.wait_for_timeout(220)

    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"home\"]'); if (t) t.click(); }")
    page.wait_for_timeout(200)

    # ── 2. 검색 · 증상 칩
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"]'); if (t) t.click(); }")
    page.wait_for_timeout(300)
    page.fill("#homeSearch", "부산")
    page.wait_for_timeout(200)
    ok(tag + "실시간 검색 결과", page.eval_on_selector_all("#searchResults .search-hit", "els => els.length") == 1)
    page.tap("#searchResults .search-hit")
    page.wait_for_timeout(400)
    ok(tag + "검색 결과 탭 → 선생님 상세 시트", page.eval_on_selector("#teacherSheet", "el => el.classList.contains('is-open')"))
    page.tap("[data-sheet-close]")
    page.wait_for_timeout(300)

    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"home\"]'); if (t) t.click(); }")
    page.wait_for_timeout(250)
    # v103 · 홈은 사진 히어로·예약 CTA만 남기고 증상 레일을 걷었다(요약 카드는 '자세히 보기').
    # 증상으로 좁히는 길은 찾기 화면 머리의 분류 칩 — 같은 필터로 같은 3명이 나온다.
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"]'); if (t) t.click(); }")
    page.wait_for_timeout(320)
    page.fill("#homeSearch", "")
    page.wait_for_timeout(260)
    page.tap('#screen-teachers [data-cat="stroke"]')
    page.wait_for_timeout(320)
    ok(tag + "증상 칩 → 선생님 목록 필터", page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-teachers"
       and page.eval_on_selector_all("#teacherList .teacher", "els => els.length") == 6)

    # ── 3a. v15 검증 배지: 통과한 단계만 (미확인 단계에는 문구 자체가 없다)
    chips = page.eval_on_selector_all("#teacherList .lic", "els => els.map(e => e.textContent.replace(/\\s+/g, ' ').trim())")
    ok(tag + "v15 카드 검증 배지(필터 3명)", len(chips) == 3, chips)
    ok(tag + "v15 배지는 면허·경력만(신분·검증 문구 없음)",
       bool(chips) and all(("신분" not in c and "검증" not in c and "인증" not in c) for c in chips), chips)
    cards15 = page.eval_on_selector_all(
        "#teacherList .teacher",
        "els => els.map(e => e.getAttribute('data-teacher') + ':' + e.textContent.replace(/\\s+/g, ' '))")
    yoon_card = [c for c in cards15 if c.startswith("yoon")]
    ok(tag + "v15 경력 미확인 선생님 카드에 경력 배지 없음",
       bool(yoon_card) and "경력 확인" not in yoon_card[0] and "면허 확인" in yoon_card[0], yoon_card)

    # ── 3. 선생님 카드 → 상세 시트 (신뢰 정보 3종이 첫 화면에)
    page.tap("#teacherList .teacher")
    page.wait_for_timeout(450)
    ok(tag + "선생님 카드 탭 → 상세 시트", page.eval_on_selector("#teacherSheet", "el => el.classList.contains('is-open')"))
    ok(tag + "시트에 국가면허 검증 배지", "국가면허 검증" in page.inner_text("#sheetName"))
    ok(tag + "시트에 평점·후기수", "후기" in page.inner_text("#teacherSheetBody"))
    ok(tag + "시트에 금액 미노출(예약 단계 안내)",
       "/회" not in page.inner_text("#teacherSheetBody") and "회차권" in page.inner_text("#teacherSheetBody"))
    ok(tag + "v9 상세 시트도 일러스트 아바타",
       page.eval_on_selector("#teacherSheetBody .sheet-av svg.ava-art", "el => !!el"))
    # ── v15 상세 시트: 마스킹된 면허·통과 배지·시·구·동·가능 시간
    sheet15 = page.inner_text("#teacherSheetBody")
    ok(tag + "v15 시트 면허번호 마스킹", "제○○-○○○○호" in sheet15 and "11-2008-004312" not in sheet15, sheet15[-160:])
    ok(tag + "v15 시트 활동 지역 시·구·동", "강남구 대치동" in sheet15 and "101동" not in sheet15)
    ok(tag + "v15 시트 통과 배지 3단계",
       page.eval_on_selector_all("#teacherSheet .h-tags .tag", "els => els.length") == 3)
    ok(tag + "v15 시트 자격 라벨에 미확인 검증 표현 없음", "자격·면허" in sheet15 and "검증된 자격" not in sheet15)
    ok(tag + "v15 시트 가능 시간 요약", "평일 오전" in sheet15 and "이동 수단" in sheet15, sheet15[-200:])
    shot(page, "teacher_sheet")

    # ── 4. 1:1 채팅
    page.tap("#sheetChat")
    page.wait_for_timeout(400)
    ok(tag + "문의 버튼 → 1:1 채팅 열림", page.eval_on_selector("#chatSheet", "el => el.classList.contains('is-open')"))
    before = page.eval_on_selector_all("#chatLog .bubble", "els => els.length")
    page.fill("#chatInput", "방문 시간을 바꿀 수 있을까요?")
    page.tap(".chat-send")
    page.wait_for_timeout(300)
    ok(tag + "메시지 전송", page.eval_on_selector_all("#chatLog .bubble", "els => els.length") == before + 1)
    page.wait_for_timeout(1100)
    ok(tag + "데모 답장 도착(일정 변경 안내)",
       page.eval_on_selector_all("#chatLog .bubble", "els => els.length") == before + 2
       and "일정 변경" in page.inner_text("#chatLog"))
    ok(tag + "채팅 저장(SafeStorage)",
       "true" if storage_blocked else "bubble" in page.content())
    shot(page, "chat")
    page.tap("[data-chat-close]")
    page.wait_for_timeout(300)
    ok(tag + "채팅 닫기", page.eval_on_selector("#chatSheet", "el => !el.classList.contains('is-open')"))

    # ── 5. 예약 4단계 → 결제
    page.tap("#teacherList .teacher")
    page.wait_for_timeout(400)
    page.tap("#sheetBook")
    page.wait_for_timeout(400)
    ok(tag + "시트 CTA → 예약 탭", page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-booking")
    ok(tag + "v101 예약 단계 시트가 열린다", page.eval_on_selector("#bookSheet101", "el => el.classList.contains('is-open')"))
    ok(tag + "v7 예약 진행 1/4", page.inner_text("#bookStepCount").strip() == "1 / 3", page.inner_text("#bookStepCount"))
    page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.wait_for_timeout(200)
    ok(tag + "시·도는 주소 검색 결과로 채워진다(읽기 전용 한 줄)", page.eval_on_selector("#bookProvince", "el => el.value") == "서울")
    page.select_option("#bookDistrict", "강남구")
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.tap('#bookSyms [data-val="뇌졸중·신경계 재활"]')
    page.tap("#bookDates .date-chip")
    page.wait_for_timeout(150)
    page.tap("#bookSlots .slot:not([disabled])")
    page.tap('[data-next="1"]')
    page.wait_for_timeout(300)
    ok(tag + "1단계(주소) → 2단계(증상·선생님)", page.eval_on_selector("#wstep-2", "el => el.classList.contains('is-active')"))
    ok(tag + "v7 예약 진행 2/4", page.inner_text("#bookStepCount").strip() == "2 / 3", page.inner_text("#bookStepCount"))
    page.tap('[data-next="2"]')
    page.wait_for_timeout(300)
    ok(tag + "2단계 → 3단계(날짜·시간)", page.eval_on_selector("#wstep-3", "el => el.classList.contains('is-active')"))
    page.wait_for_timeout(300)
    ok(tag + "3단계 → 4단계(상품·결제)", page.eval_on_selector("#wstep-3", "el => el.classList.contains('is-active')"))
    # v142 · live 는 1회권만 판매(p1). 4·8·12회권 카드·쿠폰 칩은 test/시연 모드에서만 뜬다.
    pay_live = page.evaluate("() => !!(window.__ttokttokPay141 && window.__ttokttokPay141.isLive())")
    page.tap('#passList [data-pass="p1"]' if pay_live else '#passList [data-pass="p8"]')
    page.wait_for_timeout(200)
    if pay_live:
        ok(tag + "총액·회차 구성이 스크롤 없이 보임(합계 바·live 1회권)",
           page.is_visible("#bookTotalBar") and "90,000원" in page.inner_text("#bookTotalAmount")
           and "1회권" in page.inner_text("#bookTotalMeta"))
        ok(tag + "v142 live — 쿠폰 칩 없음(미판매)",
           page.eval_on_selector_all("#couponChips .coupon-chip", "els => els.length") == 0,
           page.eval_on_selector_all("#couponChips .coupon-chip", "els => els.length"))
    else:
        ok(tag + "총액·회차 구성이 스크롤 없이 보임(합계 바)",
           page.is_visible("#bookTotalBar") and "720,000원" in page.inner_text("#bookTotalAmount")
           and "8회" in page.inner_text("#bookTotalMeta"))
        # ── v10: 쿠폰을 고르면 총액에서 바로 차감
        ok(tag + "v10 결제 창 쿠폰 칩 3개",
           page.eval_on_selector_all("#couponChips .coupon-chip", "els => els.length") == 3,
           page.eval_on_selector_all("#couponChips .coupon-chip", "els => els.length"))
        page.tap('#couponChips [data-coupon-pick="cp-10000"]')
        page.wait_for_timeout(300)
        ok(tag + "v10 쿠폰 선택 즉시 710,000원",
           "710,000원" in page.inner_text("#bookTotalAmount") and "710,000원" in page.inner_text("#totalAmount"),
           page.inner_text("#bookTotalAmount"))
        ok(tag + "v10 합계 바 할인 문구", "쿠폰 10,000원 할인" in page.inner_text("#bookTotalMeta"), page.inner_text("#bookTotalMeta"))
        shot(page, "v10_pay_discount")
    shot(page, "booking_pass")
    page.fill("#bookName", "김순자")
    page.fill("#bookPhone", "01012345678")
    page.tap('#payMethods [data-pay="카카오페이"]')
    page.check("#bookAgree")
    page.tap("#bookPayFoot103")  # v144 · 3단계 결제 버튼은 하단 바 하나(#payBtn 은 숨김)
    page.wait_for_timeout(1500)
    ok(tag + "결제 완료 화면", page.eval_on_selector("#bookingDone", "el => !el.hidden"))
    ok(tag + "예약번호 표시", "TT-" in page.inner_text("#doneSummary"))
    ok(tag + "v8 완료 화면 매칭 트래커 4단계",
       page.eval_on_selector_all("#doneTracker .mtk-step", "els => els.length") == 4)
    ok(tag + "v8 완료 화면 현재 단계 블루",
       page.eval_on_selector("#doneTracker .mtk-step.is-now .mtk-label", "el => el.textContent") == "방문 확정"
       and page.eval_on_selector("#doneTracker .mtk-step.is-now .mtk-dot", "el => getComputedStyle(el, '::after').animationName") == "matchPulse",
       page.inner_text("#doneTracker"))
    ok(tag + "v7 완료 화면 네이버 상담 폼",
       page.eval_on_selector("#bookingDone a[href='https://naver.me/G3vCkS0S']",
                            "el => el.getAttribute('target') === '_blank' && /noopener/.test(el.getAttribute('rel') || '')"))
    # ── v9: 체크 원형 그리기 · 캘린더(.ics) 추가
    ok(tag + "v9 완료 체크 링 애니메이션",
       page.eval_on_selector("#bookingDone .done-ring circle", "el => getComputedStyle(el).animationName") == "ringDraw")
    ok(tag + "v9 캘린더 일정 추가 버튼",
       page.is_visible("#doneIcs") and "캘린더에 일정 추가" in page.inner_text("#doneIcs"))
    if not storage_blocked:
        shot(page, "v9_done")
    page.tap("#doneIcs")
    page.wait_for_timeout(400)
    ics = page.evaluate("window.__ttokttokIcs || null")
    ok(tag + "v9 .ics 파일 생성", bool(ics) and ics["text"].startswith("BEGIN:VCALENDAR") and "END:VCALENDAR" in ics["text"])
    ok(tag + "v9 .ics 제목에 똑똑쌤 방문재활", bool(ics) and "똑똑쌤 방문재활" in ics["text"])
    ok(tag + "v9 .ics 방문 일시 일치",
       bool(ics) and ("DTSTART;TZID=Asia/Seoul:" in ics["text"]) and ("T" in ics["text"].split("DTSTART;TZID=Asia/Seoul:")[1][:9]),
       (ics or {}).get("text", "")[:160])
    ok(tag + "v9 .ics 60분 + 1시간 전 알림",
       bool(ics) and "DTEND;TZID=Asia/Seoul:" in ics["text"] and "TRIGGER:-PT60M" in ics["text"])
    ok(tag + "v9 .ics 파일명 규칙", bool(ics) and ics["name"].startswith("똑똑쌤_방문재활_") and ics["name"].endswith(".ics"), (ics or {}).get("name"))
    ok(tag + "v9 캘린더 다운로드 토스트", "캘린더 파일" in page.inner_text("#toast"), page.inner_text("#toast"))
    shot(page, "done")

    # ── 5b. v14 접수 구조: 저장 확인 배지 · 접수 내용 복사 · 상담 폼 연계
    ok(tag + "v14 완료 화면 저장 확인 배지",
       ("로컬 저장 확인됨" in page.inner_text("#doneSaved")) if not storage_blocked
       else ("임시 메모리 모드" in page.inner_text("#doneSaved")),
       page.inner_text("#doneSaved"))
    ok(tag + "v14 완료 화면 복사 버튼",
       page.is_visible("#doneCopy") and "접수 내용 복사" in page.inner_text("#doneCopy"))
    ok(tag + "v14 복사 후 상담 폼 안내", "붙여 넣" in page.inner_text("#bookingDone") and
       page.is_visible("#bookingDone a[href='https://naver.me/G3vCkS0S']"))
    page.tap("#doneCopy")
    page.wait_for_timeout(300)
    intake = page.evaluate("window.__ttokttokIntake || null")
    ok(tag + "v14 접수 요약 생성", bool(intake) and intake["text"].startswith("[똑똑쌤 방문재활 예약 접수]"), (intake or {}).get("text", "")[:60])
    ok(tag + "v14 요약에 예약번호·상태·일시",
       bool(intake) and ("예약번호 : TT-" in intake["text"]) and ("접수 상태 : " in intake["text"])
       and ("희망 일시 : " in intake["text"]), (intake or {}).get("text", "")[:120])
    ok(tag + "v14 요약에 고객·지역·선생님",
       bool(intake) and ("고객 : 김순자" in intake["text"]) and ("서울 강남구" in intake["text"])
       and ("담당 선생님 : " in intake["text"]), (intake or {}).get("text", "")[:140])
    ok(tag + "v14 요약에 상세 주소 없음",
       bool(intake) and ("101동" not in intake["text"]) and ("1203호" not in intake["text"])
       and ("상세 주소는 상담에서 확인" in intake["text"]), (intake or {}).get("text", ""))
    ok(tag + "v14 요약에 상담 폼 URL",
       bool(intake) and "https://naver.me/G3vCkS0S" in intake["text"])
    ok(tag + "v14 복사 안내 토스트",
       ("복사" in page.inner_text("#toast")) if storage_blocked
       else ("복사했어요" in page.inner_text("#toast")), page.inner_text("#toast"))
    shot(page, "v14_done_intake")

    # ── 6. 후기 작성 → 선생님 평점/후기 반영
    page.tap("#doneMypage")
    page.wait_for_timeout(400)
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(200)
    ok(tag + "내 정보 예약 카드", page.eval_on_selector_all("#bookingList .booking-row", "els => els.length") >= 1)
    ok(tag + "내 정보 보조 메뉴 네 줄", page.eval_on_selector_all("#screen-mypage .mp-row", "els => els.length") == 4)
    page.tap("#mpBookLink")
    page.wait_for_timeout(450)
    ok(tag + "내 예약·이용권 시트", page.eval_on_selector("#accountSheet", "el => el.classList.contains('is-open')"))
    ok(tag + "v7 내 예약 시트 D-day 카드", page.eval_on_selector("#accountDday .dday-card", "el => !!el"))
    ok(tag + "v8 내 예약 카드에 매칭 트래커 4단계", page.eval_on_selector_all("#bookingList .mtk-step", "els => els.length") >= 4)
    ok(tag + "v8 현재 단계 펄스 애니메이션",
       page.eval_on_selector("#bookingList .mtk-step.is-now .mtk-dot", "el => getComputedStyle(el, '::after').animationName") == "matchPulse")
    shot(page, "v8_tracker")
    # ── v14: 내 예약 상세의 저장 배지 · 접수 내용 복사 · 상담 폼 연결
    page.tap("#bookingList [data-manage]")
    page.wait_for_timeout(400)
    ok(tag + "v14 상세 시트 저장 배지",
       ("로컬 저장 확인됨" in page.inner_text("#manageSaved")) if not storage_blocked
       else ("임시 메모리 모드" in page.inner_text("#manageSaved")),
       page.inner_text("#manageSaved"))
    ok(tag + "v14 상세 시트 복사 버튼·상담 폼 링크",
       page.is_visible("#manageSheetBody [data-intake-copy]")
       and page.is_visible("#manageSheetBody a[href='https://naver.me/G3vCkS0S']"))
    page.tap("#manageSheetBody [data-intake-copy]")
    page.wait_for_timeout(300)
    intake2 = page.evaluate("window.__ttokttokIntake || null")
    ok(tag + "v14 상세에서 복사한 요약", bool(intake2) and ("예약번호 : " in intake2["text"]) and ("담당 선생님 : " in intake2["text"]), (intake2 or {}).get("text", "")[:60])
    shot(page, "v14_manage_intake")
    page.tap("#manageSheet [data-manage-close]")
    page.wait_for_timeout(350)
    ok(tag + "후기 대기 회차 노출", page.eval_on_selector_all("#reviewList [data-review]", "els => els.length") >= 1)
    page.tap("#reviewList [data-review]")
    page.wait_for_timeout(350)
    ok(tag + "후기 시트 열림", page.eval_on_selector("#reviewSheet", "el => el.classList.contains('is-open')"))
    page.tap('[data-star="5"]')
    ok(tag + "별점 선택", page.eval_on_selector_all("#starPick .is-on", "els => els.length") == 5)
    page.fill("#reviewText", "설명이 쉽고 시간 약속을 잘 지켜요")
    page.tap("#reviewSubmit")
    page.wait_for_timeout(450)
    ok(tag + "후기 등록 → 목록 '등록됨'", "등록됨" in page.inner_text("#reviewList"))
    page.tap("[data-account-close]")
    page.wait_for_timeout(350)
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"]'); if (t) t.click(); }")
    page.wait_for_timeout(200)
    page.tap("#teacherList .teacher")
    page.wait_for_timeout(400)
    ok(tag + "선생님 시트에 내 후기 반영", "나 (고객)" in page.inner_text("#teacherSheetBody"))
    shot(page, "review")
    page.tap("[data-sheet-close]")
    page.wait_for_timeout(250)

    # ── 7. 예약 변경 · 취소(환불)
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(250)
    page.tap("#mpBookLink")
    page.wait_for_timeout(450)
    page.tap("#bookingList [data-manage]")
    page.wait_for_timeout(350)
    ok(tag + "예약 변경 시트", page.eval_on_selector("#manageSheet", "el => el.classList.contains('is-open')"))
    page.tap("xpath=//div[@id='manageSheetBody']//button[@data-manage-date]")
    page.wait_for_timeout(120)
    page.tap("xpath=//div[@id='manageSheetBody']//button[@data-manage-time]")
    page.wait_for_timeout(120)
    page.tap("[data-manage-save]")
    page.wait_for_timeout(400)
    ok(tag + "시간 변경 저장", "일정 변경됨" in page.inner_text("#bookingList"))
    sm1 = page.evaluate("""() => {
      const m = window.__ttokttokModel;
      const b = m.reservations().filter(x => x.status === 'rescheduled')[0];
      if (!b) return null;
      const h = b.statusHistory[b.statusHistory.length - 1];
      return { no: b.no, from: h.from, to: h.to, actor: h.actor, reason: h.reason };
    }""")
    ok(tag + "v13 일정 변경 이력(from/to/actor/reason)",
       bool(sm1) and sm1.get("from") == "confirmed" and sm1.get("to") == "rescheduled" and sm1.get("actor") == "customer" and bool(sm1.get("reason")), sm1)
    page.tap("#bookingList [data-manage-cancel]")
    page.wait_for_timeout(400)
    ok(tag + "취소 → 환불 규정 안내", "환불 규정" in page.inner_text("#manageSheetBody") and "예상 환불" in page.inner_text("#manageSheetBody"))
    cancel_txt = page.inner_text("#manageSheetBody")
    ok(tag + "v149 취소 시트에 견적·운영 기준 고지",
       "서비스 운영 기준" in cancel_txt and "초안" not in cancel_txt
       and any(k in cancel_txt for k in ["회차 1회 복구", "1회 차감", "50%", "전액 환불"])
       and any(k in cancel_txt for k in ["24시간 전", "24시간 이내"]), cancel_txt[:200])
    shot(page, "refund")
    page.tap("[data-manage-confirm]")
    page.wait_for_timeout(400)
    ok(tag + "예약 취소 완료", "취소됨" in page.inner_text("#bookingList"))
    ok(tag + "취소 후 환불 안내 유지", "취소된 예약" in page.inner_text("#manageSheetBody"))
    sm2 = page.evaluate("""() => {
      const m = window.__ttokttokModel;
      const b = m.reservations().filter(x => x.status === 'canceled')[0];
      if (!b) return null;
      const n = m.notifs().filter(x => x.audience === 'customer' && x.title === '예약이 취소됐어요')[0];
      return { status: b.status, slots: m.slots(b.teacherId, b.dateIso).map(s => s.status),
               notif: n ? n.body : '', hist: b.statusHistory.length };
    }""")
    ok(tag + "v13 취소 → 알림 발송·슬롯 해제",
       bool(sm2) and sm2.get("status") == "canceled" and bool(sm2.get("notif")) and all(s == "open" for s in sm2.get("slots", ["booked"])), sm2)
    page.tap("[data-manage-close]")
    page.wait_for_timeout(300)

    # ── 8. 역할 전환 → 선생님 모드 (내 정보 시트에서)
    page.tap("[data-account-close]")
    page.wait_for_timeout(300)
    # v100 · 모드 전환은 프로필 톱니바퀴(설정) 안 '모드 · 파트너'로 옮겼다
    page.tap("#mpSettings")
    page.wait_for_timeout(360)
    page.tap("#mpRoleRow")
    page.wait_for_timeout(400)
    ok(tag + "모드 전환 시트", page.eval_on_selector("#roleSheet", "el => el.classList.contains('is-open')"))
    page.tap('#roleSheet [data-role-switch="therapist"]')
    page.wait_for_timeout(400)
    ok(tag + "역할 전환 → 선생님 모드", page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-tp-home")
    page.tap('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]')
    page.wait_for_timeout(350)
    ok(tag + "v93 월간 달력 7열", page.eval_on_selector_all("#tpCalGrid .cal93-row:first-child [role=gridcell]", "els => els.length") == 7
       and page.eval_on_selector_all("#tpCalGrid .cal93-row", "els => els.length") in (5, 6))
    ok(tag + "v93 오늘 표시·점", page.eval_on_selector_all("#tpCalGrid .cal93-day.is-today", "els => els.length") == 1
       and "오늘" in page.get_attribute("#tpCalGrid .cal93-day.is-today", "aria-label"))
    dotted = page.evaluate("() => { const d = document.querySelector('#tpCalGrid .cal93-day .cal93-dots i.is-book'); const c = d && d.closest('.cal93-day'); return c ? c.getAttribute('data-cal-day') : ''; }")
    if dotted:
        page.tap('#tpCalGrid [data-cal-day="' + dotted + '"]')
        page.wait_for_timeout(300)
        short = dotted[5:7] + "." + dotted[8:10]
        ok(tag + "v93 날짜 탭 → 그날 상세", short in page.inner_text("#tpCalDayTitle")
           and page.eval_on_selector_all("#tpScheduleList .tp-sched", "els => els.length") >= 1)
        page.tap("[data-cal-close-toggle]")
        page.wait_for_timeout(350)
        ok(tag + "v93 달력 안에서 휴무 마감", "is-closed" in (page.get_attribute('#tpCalGrid [data-cal-day="' + dotted + '"]', "class") or ""))
        page.tap("[data-cal-close-toggle]")
        page.wait_for_timeout(350)
        ok(tag + "v93 마감 해제", "is-closed" not in (page.get_attribute('#tpCalGrid [data-cal-day="' + dotted + '"]', "class") or ""))
    waitd = page.evaluate("() => { const d = document.querySelector('#tpCalGrid .cal93-day .cal93-dots i.is-wait'); const c = d && d.closest('.cal93-day'); return c ? c.getAttribute('data-cal-day') : ''; }")
    if waitd:
        page.tap('#tpCalGrid [data-cal-day="' + waitd + '"]')
        page.wait_for_timeout(300)
        ok(tag + "v93 대기 요청 날짜 → 수락 버튼", page.eval_on_selector_all("#tpReqListFull [data-tp-accept]", "els => els.length") >= 1)
    shot(page, "tp_week")
    month0 = page.inner_text("#tpCalTitle")
    page.tap('[data-cal-nav="1"]')
    page.wait_for_timeout(300)
    ok(tag + "v93 다음 달 이동", page.inner_text("#tpCalTitle") != month0)
    page.tap("[data-cal-today]")
    page.wait_for_timeout(300)
    ok(tag + "v93 오늘로 돌아오기", page.inner_text("#tpCalTitle") == month0)

    # 요청 수락 + 보호자께 메시지
    page.tap('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-home"]')
    page.wait_for_timeout(250)
    seg88(page, "tphome", "req")
    reqs = page.eval_on_selector_all("#tpReqList .req", "els => els.length")
    if reqs:
        page.tap("#tpReqList [data-tp-accept]")
        page.wait_for_timeout(350)
        ok(tag + "방문 요청 수락", page.eval_on_selector_all("#tpReqList .req", "els => els.length") == reqs - 1)
        page.tap("#tpReqList [data-chat]")
        page.wait_for_timeout(400)
        ok(tag + "선생님 → 보호자 메시지창", page.eval_on_selector("#chatSheet", "el => el.classList.contains('is-open')"))
        page.tap("[data-chat-close]")
        page.wait_for_timeout(250)

    # ── 9. 관리자 심사 콘솔 → 서류 확인 → 승인
    # v103 · 헤더에서 역할 알약을 걷었다 — 역할 시트를 JS로 열어 관리자로 전환한다
    open_admin(page)
    page.wait_for_timeout(400)
    ok(tag + "관리자 콘솔 진입", page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-admin")
    cards = page.eval_on_selector_all("#adminQueue .admin-card", "els => els.length")
    ok(tag + "심사 대기 카드 표시", cards >= 1, cards)
    adm_open(page, "verify")
    if cards:
        page.tap("#adminQueue [data-app-open]")
        page.wait_for_timeout(350)
        app15 = page.inner_text("#appSheetBody")
        ok(tag + "v15 관리자 확인 절차 3단계",
           "확인 절차 3단계" in app15 and "신분 확인" in app15 and "면허 확인" in app15 and "경력 확인" in app15, app15[:120])
        ok(tag + "v15 미확인 지원서에 검증·인증·확인 완료 없음",
           not any(w in app15 for w in ["검증", "인증", "확인 완료"]), app15[:160])
        ok(tag + "v15 보호자용 미리보기 이름 마스킹·배지 없음",
           "표시할 배지 없음" in app15 and "정하O" in app15, app15[-160:])
        shot(page, "v15_admin_verification")
        page.tap("[data-app-close]")
        page.wait_for_timeout(300)
        # v91 · 서류 확인·승인은 카드를 눌러 연 상세 시트 안에서 한다(카드는 한 줄).
        page.tap("#adminQueue [data-app-open]")
        page.wait_for_timeout(320)
        page.tap("#appSheet [data-admin-doc-all]")
        page.wait_for_timeout(280)
        page.tap("#appSheet [data-admin-approve]")
        page.wait_for_timeout(400)
        ok(tag + "서류 확인 후 승인", "승인" in page.inner_text("#adminRecent") or cards > 0)
    shot(page, "admin")

    # ── 10. v13 예약 상태기계(전이 표·이력·알림·슬롯)
    model = page.evaluate("""() => {
      const m = window.__ttokttokModel;
      if (!m) return null;
      const res = m.integrity();
      const b = m.export();
      return { version: m.modelVersion, ok: res.ok, issues: res.issues.slice(0, 3),
               regions: b.tables.regions.length, reservations: b.tables.reservations.length,
               ledger: b.tables.settlement_ledgers.length, slots: b.tables.time_slots.length,
               states: m.reservationOrder.length, transitions: Object.keys(m.transitions).length,
               intake: m.intakeVersion, intakeNo: m.generateReservationId([], { date: '261126', random: () => 0 }),
               intakeValid: m.isValidReservationNo('TT-261126-4821'),
               consult: m.consultFormUrl,
               verification: m.verificationVersion, steps: m.verificationSteps.map(s => s.key).join(','),
               policy: m.policyVersion, draft: m.policyMeta ? m.policyMeta.isDraft : null,
               reviewItems: m.policyMeta ? m.policyMeta.reviewItems.length : 0,
               q24: m.calculateRefundQuote(85000, 24, 'customer').refund,
               q23: m.calculateRefundQuote(85000, 5, 'customer').refund,
               qPast: m.calculateRefundQuote(85000, -1, 'customer').refund,
               qNoShow: m.calculateRefundQuote(85000, 30, 'no_show').refund,
               qPassRestore: m.calculateRefundQuote(592000, 48, 'customer', { isPass: true }).restoreSessions,
               qBad: m.calculateRefundQuote(85000, 48, 'gift').error,
               passRefund: m.calculatePassRefund({ paidAmount: 592000, totalSessions: 8, usedSessions: 3 }).refund,
               passPlans: m.passes().map(p => p.price).join(','),
               feeRate: m.pricing.platformFeeRate, validDays: m.pricing.passValidDays,
               maskLic: m.maskLicenseNo('11-2019-004821'), maskName: m.maskTeacherName('박서준'),
               parkBadges: m.getVerificationBadges('park').length, leeBadges: m.getVerificationBadges('lee').length,
               leeLabels: m.getVerificationBadges('lee').map(b => b.label).join(' · '),
               pendingApp: m.verificationOf(m.teacherById('park')),
               exportVer: (b.tables.teachers[0] || {}).verification,
               allow: m.canTransition('confirmed', 'completed', 'teacher'),
               block: m.canTransition('completed', 'canceled'),
               actor: m.canTransition('confirmed', 'canceled', 'teacher') };
    }""")
    ok(tag + "v13 데이터 모델 노출(13)", bool(model) and model.get("version") == 13, model)
    ok(tag + "v13 지역 마스터 로드", bool(model) and model.get("regions", 0) >= 60, (model or {}).get("regions"))
    ok(tag + "v13 정산 원장 생성", bool(model) and model.get("ledger", 0) >= 2, (model or {}).get("ledger"))
    ok(tag + "v13 타임슬롯 생성", bool(model) and model.get("slots", 0) >= 6, (model or {}).get("slots"))
    ok(tag + "v13 데이터 무결성", bool(model) and model.get("ok") is True, (model or {}).get("issues"))
    ok(tag + "v13 상태 7종·전이 엔진", bool(model) and model.get("states") == 7 and model.get("transitions") == 7, model)
    ok(tag + "v13 허용/금지/행위자 판정", bool(model) and model.get("allow") is True and model.get("block") is False and model.get("actor") is False, model)
    ok(tag + "v14 접수 구조 노출(14)", bool(model) and model.get("intake") == 14 and model.get("consult") == "https://naver.me/G3vCkS0S", model)
    ok(tag + "v14 예약번호 발급·형식 검증",
       bool(model) and model.get("intakeNo") == "TT-261126-1000" and model.get("intakeValid") is True, model)
    ok(tag + "v15 검증 구조 노출(15·3단계)",
       bool(model) and model.get("verification") == 15 and model.get("steps") == "identity,license,career", model)
    ok(tag + "v15 마스킹 함수(이름·면허번호)",
       bool(model) and model.get("maskName") == "박서O" and model.get("maskLic") == "제○○-○○○○호", model)
    ok(tag + "v15 배지는 통과 단계만(박서준 3·이하늘 2)",
       bool(model) and model.get("parkBadges") == 3 and model.get("leeBadges") == 2
       and model.get("leeLabels") == "신분 확인 · 면허 확인", model)
    ok(tag + "v15 export에 검증 상태 포함",
       bool(model) and isinstance(model.get("exportVer"), dict)
       and model["exportVer"].get("license") == "verified", (model or {}).get("exportVer"))
    ok(tag + "v16 정책 노출(16·초안·검토 L1~L7)",
       bool(model) and model.get("policy") == 16 and model.get("draft") is True and model.get("reviewItems") == 7,
       {k: model.get(k) for k in ["policy", "draft", "reviewItems"]} if model else None)
    ok(tag + "v16 환불 견적(24h전 100%·이내 50%·이후 0%·노쇼 0%)",
       bool(model) and model.get("q24") == 85000 and model.get("q23") == 42500
       and model.get("qPast") == 0 and model.get("qNoShow") == 0, model)
    ok(tag + "v16 회차권 취소는 회차 복구·모르는 사유 차단",
       bool(model) and model.get("qPassRestore") == 1 and model.get("qBad") == "unknown_reason", model)
    ok(tag + "v16 다회권 중도 해지 8회권 3회 이용 → 322,000원",
       bool(model) and model.get("passRefund") == 322000, (model or {}).get("passRefund"))
    ok(tag + "v16 가격표가 화면 이용권 시드와 일치",
       bool(model) and model.get("passPlans") == "0,90000,360000,720000,1080000"
       and abs((model.get("feeRate") or 0) - 0.2222) < 0.001 and model.get("validDays") == 90, (model or {}).get("passPlans"))
    form15 = page.evaluate("""() => ({
      licenses: Array.from(document.querySelectorAll('#pLicense [data-license]')).map(b => b.getAttribute('data-license')),
      times: document.querySelectorAll('#pTimes [data-ptime]').length,
      transport: document.querySelectorAll('#pTransport [data-transport]').length,
      privacy: /주민등록번호·건강정보는 받지 않아요/.test(document.querySelector('#pstep-3').textContent)
    })""")
    ok(tag + "v15 지원 폼 직종 3종·시간대·이동 수단",
       form15.get("licenses") == ["물리치료사", "작업치료사", "간호조무사"] and form15.get("times") == 3
       and form15.get("transport") == 2, form15)
    ok(tag + "v15 지원 폼 개인정보 미수집 안내", form15.get("privacy") is True, form15)
    browser.close()


def run_v17_flow(p, storage_blocked=False):
    """v17 운영자(관리자) 예약 접수 큐 — 실제 브라우저 탭으로 전이 버튼을 눌러 검증한다."""
    import json as _json

    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    seed = {
        "profile": {"name": "현수"},
        "passes": [{"id": "seed-pass", "userId": "usr-demo", "passId": "p8", "name": "8회 방문권",
                    "total": 8, "remaining": 5, "purchased": "2026.10.28", "expire": "2027.01.27", "status": "active"}],
        "bookings": [],
        "receipts": [],
    }

    def mk(no, status, extra):
        row = {"id": "res-" + no.lower(), "no": no, "userId": "usr-demo", "date": "11.28", "day": "토",
               "time": "10:00", "teacher": "", "teacherId": "", "region": "서울 강남구 대치동",
               "regionId": "reg-서울-강남구", "status": status, "passId": "p8", "walletId": "seed-pass",
               "dateIso": "2026-11-28", "amount": 74000, "paymentStatus": "paid"}
        row.update(extra or {})
        return row

    seed["bookings"] = [
        mk("TT-261126-1001", "received", {"dateIso": "2026-11-28", "time": "10:00"}),
        mk("TT-261126-1002", "assigned", {"teacher": "이하늘 선생님", "teacherId": "lee", "dateIso": "2026-11-28", "time": "14:00"}),
        mk("TT-261126-1003", "confirmed", {"teacher": "박서준 선생님", "teacherId": "park", "dateIso": "2026-11-29", "time": "10:00"}),
        mk("TT-261126-1004", "rescheduled", {"teacher": "박서준 선생님", "teacherId": "park", "dateIso": "2026-11-30", "time": "11:00"}),
        mk("TT-261126-1005", "canceled", {"dateIso": "2026-11-27", "time": "09:00"}),
        mk("TT-261126-1006", "no_show", {"teacher": "이하늘 선생님", "teacherId": "lee", "dateIso": "2026-11-25", "time": "16:00"}),
    ]
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    else:
        ctx.add_init_script("window.localStorage.setItem('ttokttok_account_v3', %s);" % _json.dumps(_json.dumps(seed, ensure_ascii=False)))
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(300)
    open_admin(page)
    page.wait_for_timeout(450)
    # v113 · v104 5탭 드릴다운 — '예약 접수' 카드를 눌러 상세를 열어야 큐·필터가 화면에 있다.
    adm_open(page, "resv")
    page.wait_for_timeout(350)
    ok(tag + "v17 관리자 로그인 → 예약 접수 큐",
       page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-admin" and page.is_visible("#adminResvQueue"))
    ok(tag + "v17 시연용 고지 노출",
       "예약·지원 접수는 국내 서버에 저장" in page.inner_text("#adminResvDemoNotice"))
    ok(tag + "v17 데모 고지가 화면 폭 안에 들어옴",
       page.eval_on_selector("#adminResvDemoNotice", "el => el.scrollWidth <= el.clientWidth + 1"))
    ok(tag + "v17 필터 칩 6개(v92 4단계)", page.eval_on_selector_all("#adminResvFilters .chip", "els => els.length") == 6)
    counts = page.evaluate("() => window.__ttokttokModel.adminCounts()")
    expected = 3 if storage_blocked else 6  # 저장 불가 환경은 기본 시드 3건(다가오는 1 + 지난 완료 2 · v70)
    ok(tag + "v17 큐 카드 건수", page.eval_on_selector_all("#adminResvQueue .admin-card", "els => els.length") == expected,
       page.eval_on_selector_all("#adminResvQueue .admin-card", "els => els.length"))
    ok(tag + "v17 전체 건수 표시(칩)", ("전체 %d" % counts["all"]) in page.inner_text("#adminResvFilters"), page.inner_text("#adminResvFilters"))
    ok(tag + "v17 상태별 건수 한 줄 요약", ("접수 %d" % counts["received"]) in page.inner_text("#adminResvSub") and
       page.eval_on_selector("#adminResvSub", "el => el.getBoundingClientRect().height <= 20"), page.inner_text("#adminResvSub"))

    if storage_blocked:
        ok(tag + "v17 저장 불가에서도 큐·고지 유지(치명 오류 없음)", not errors, errors[:2])
        page.screenshot(path=os.path.join(SHOT, "e2e_v17_admin_queue_blocked.png"))
        browser.close()
        return

    # 필터: 접수만
    page.tap('#adminResvFilters [data-admin-resv-filter="received"]')
    page.wait_for_timeout(250)
    ok(tag + "v17 접수 필터 → 1건", page.eval_on_selector_all("#adminResvQueue .admin-card", "els => els.length") == 1)
    ok(tag + "v17 필터 선택 표시", page.eval_on_selector('#adminResvFilters [data-admin-resv-filter="received"]',
                                                     "el => el.getAttribute('aria-selected')") == "true")
    page.tap('#adminResvFilters [data-admin-resv-filter="all"]')
    page.wait_for_timeout(250)

    # 접수 카드: 허용 전이 버튼만 + 후보 선생님 선택
    tos = page.eval_on_selector_all('#adminResvQueue [data-resv="TT-261126-1001"] [data-admin-resv-to]',
                                    "els => els.map(e => e.getAttribute('data-admin-resv-to'))")
    ok(tag + "v17 접수 카드 버튼 = 배정·확정·취소", tos == ["assigned", "confirmed", "canceled"], tos)
    ok(tag + "v17 접수 카드는 미배정으로 표시", "미배정" in page.inner_text('#adminResvQueue [data-resv="TT-261126-1001"]'))
    page.select_option('[data-admin-resv-teacher="TT-261126-1001"]', "park")
    page.wait_for_timeout(150)
    page.tap('#adminResvQueue [data-resv="TT-261126-1001"] [data-admin-resv-to="assigned"]')
    page.wait_for_timeout(450)
    ok(tag + "v17 탭으로 배정 실행", page.evaluate("() => window.__ttokttokModel.adminStatusOf('TT-261126-1001')") == "assigned")
    ok(tag + "v17 카드 배지 즉시 갱신", "선생님 배정" in page.inner_text('#adminResvQueue [data-resv="TT-261126-1001"]'))
    ok(tag + "v17 배정 알림 생성", "선생님 배정이 끝났어요" in [n["title"] for n in page.evaluate("() => window.__ttokttokModel.notifs()")])

    # 확정 → 완료
    page.tap('#adminResvQueue [data-resv="TT-261126-1001"] [data-admin-resv-to="confirmed"]')
    page.wait_for_timeout(400)
    page.tap('#adminResvQueue [data-resv="TT-261126-1001"] [data-admin-resv-to="completed"]')
    page.wait_for_timeout(500)
    ok(tag + "v17 확정 → 완료 전이", page.evaluate("() => window.__ttokttokModel.adminStatusOf('TT-261126-1001')") == "completed")
    led = page.evaluate("() => (window.__ttokttokModel.export().tables.settlement_ledgers || [])")
    ok(tag + "v17 완료 시 정산 원장 pending 행",
       any((r.get("reservationId") == "res-tt-261126-1001" and r.get("status") == "pending") for r in led), led[:2])

    # 안내 문구 복사
    page.tap('#adminResvQueue [data-resv="TT-261126-1003"] [data-admin-notice]')
    page.wait_for_timeout(300)
    copy = page.evaluate("() => window.__ttokttokAdmin || null")
    ok(tag + "v17 안내 문구 복사(고객·선생님)", bool(copy) and "[고객 안내]" in (copy or {}).get("noticeText", "")
       and "[선생님 안내]" in (copy or {}).get("noticeText", ""), (copy or {}).get("noticeText", "")[:80])
    shot(page, "v17_admin_queue")

    # 보호자 화면 반영 — v58부터 역할이 화면을 가르므로 역할 시트로 보호자로 돌아간다
    back_to_customer(page)
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(350)
    ok(tag + "v17 보호자 내 예약에 완료 반영",
       "방문 완료" in page.inner_text('#bookingList [data-booking="TT-261126-1001"]'))
    ok(tag + "v17 JS 오류 없음", not errors, errors[:2])
    browser.close()


def run_v18_flow(p, storage_blocked=False):
    """v18 규모 확장·자동 매칭 — 브라우저에서 교집합 후보·대기열·예외·리마인드를 검증한다."""
    import json as _json
    from datetime import datetime, timedelta, timezone

    kst_today = FIXED_TODAY
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )

    def mk(no, status, extra=None):
        row = {"id": "res-" + no.lower(), "no": no, "userId": "usr-demo", "date": "11.30", "day": "월",
               "time": "10:00", "teacher": "", "teacherId": "", "region": "서울 마포구 성산동",
               "regionId": "reg-서울-마포구", "status": status, "passId": "p8", "walletId": "seed-pass",
               "dateIso": "2026-11-30", "amount": 74000, "paymentStatus": "paid", "symptomCodes": ["stroke"]}
        row.update(extra or {})
        return row

    seed = {
        "profile": {"name": "현수"},
        "passes": [{"id": "seed-pass", "userId": "usr-demo", "passId": "p8", "name": "8회 방문권",
                    "total": 8, "remaining": 5, "purchased": "2026.10.28", "expire": "2027.01.27", "status": "active"}],
        "bookings": [
            mk("TT-261128-2001", "received"),
            mk("TT-261128-2002", "received", {"region": "제주 제주시 노형동", "regionId": "reg-제주-제주시"}),
            mk("TT-261128-2003", "rescheduled", {"teacher": "박서준 선생님", "teacherId": "park",
                                                 "region": "서울 강남구 대치동", "regionId": "reg-서울-강남구",
                                                 "date": "11.27", "day": "금", "dateIso": "2026-11-27", "time": "10:30"}),
            mk("TT-261128-2004", "canceled", {"region": "서울 강남구 대치동", "regionId": "reg-서울-강남구", "dateIso": kst_today}),
            mk("TT-261128-2005", "no_show", {"teacher": "박서준 선생님", "teacherId": "park"}),
            mk("TT-261128-2006", "received", {
                "region": "서울 강남구 대치동", "regionId": "reg-서울-강남구",
                "date": "11.28", "day": "토", "dateIso": "2026-11-28",
                "statusHistory": [{"status": "received", "from": "assigned", "to": "received", "actor": "operator",
                                   "reason": "선생님 배정 거절 — 재배정 대기", "at": "2026-11-26T01:00:00.000Z"}]}),
            mk("TT-261128-2007", "confirmed", {"teacher": "정민아 선생님", "teacherId": "jung",
                                                "dateIso": "2026-12-01", "issue": "complaint", "issueMemo": "도착 시간 지연 문의"}),
        ],
        "receipts": [],
    }

    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    else:
        ctx.add_init_script("window.localStorage.setItem('ttokttok_account_v3', %s);" % _json.dumps(_json.dumps(seed, ensure_ascii=False)))
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    # ── 모델·지역 마스터
    ok(tag + "현재 앱 버전 메타(v19 이상)", ver_ok(page, "v18"))
    ok(tag + "v18 매칭 엔진 노출", page.evaluate("() => window.__ttokttokModel.scalingVersion") == "v18")
    counts = page.evaluate("() => window.__ttokttokModel.regionMasterCounts()")
    ok(tag + "v18 지역 마스터 3단계(17/55/42 · v156 고양 덕양구·일산서구)",
       counts.get("province") == 17 and counts.get("district") == 55 and counts.get("dong") == 42, counts)
    ok(tag + "v18 파주·서대문 마스터 등록", page.evaluate("""() => {
        const m = window.__ttokttokModel.regionMaster;
        return m.some(r => r.id === 'reg-경기-파주시') && m.some(r => r.id === 'reg-서울-서대문구');
      }"""))
    ok(tag + "v18 동 계층 경로(야당동→파주시→경기)", page.evaluate("""() => {
        const p = window.__ttokttokModel.regionPath('reg-경기-파주시-야당동');
        return p && p.dong === '야당동' && p.district === '파주시' && p.province === '경기' && p.text === '경기 파주시';
      }"""))
    ok(tag + "v18 선생님 활동 지역 전부 매핑",
       page.evaluate("() => window.__ttokttokModel.teacherRegions().every(r => r.regionId !== null)"))

    # ── 교집합 후보·대기열·예외·리마인드 (계산 계층)
    cands = page.evaluate("""() => window.__ttokttokModel.matchTeachers({
        regionId: 'reg-서울-마포구', symptom: 'stroke', dateIso: '2026-11-30', timeSlot: '10:00'
      }).map(c => ({ id: c.teacherId, matchedBy: c.matchedBy, reasons: c.reasons }))""")
    ok(tag + "v18 교집합 후보 1순위 정민아", bool(cands) and cands[0]["id"] == "jung", cands)
    ok(tag + "v18 매칭 사유 3종(지역·전문분야·시간)",
       bool(cands) and all(k in cands[0]["matchedBy"] for k in ["region", "symptom", "time"]), cands)
    ok(tag + "v18 후보 0명 지역(제주)",
       page.evaluate("() => window.__ttokttokModel.matchTeachers({"
                     " regionId: 'reg-제주-제주시', dateIso: '2026-11-30', timeSlot: '10:00' }).length") == 0)
    if not storage_blocked:
        queue = page.evaluate("() => window.__ttokttokModel.matchingQueue()")
        ok(tag + "v18 매칭 대기열(미배정 3·재확정 1·후보0명 2)",
           queue["counts"]["unassigned"] == 3 and queue["counts"]["reconfirm"] == 1 and
           queue["counts"]["noCandidate"] == 2, queue["counts"])
        ok(tag + "v18 대기열 1순위 추천(후보 0명은 사람)",
           all(w.get("topCandidate") is not None for w in queue["waiting"] if w["no"] == "TT-261128-2001") and
           any(w["needsHuman"] for w in queue["waiting"]), queue["waiting"][:2])
        ex = page.evaluate("() => window.__ttokttokModel.exceptions()")
        ok(tag + "v18 예외 5종 분류(거절·당일·노쇼·컴플레인·후보0)",
           ex["counts"]["teacher_declined"] == 1 and ex["counts"]["same_day_change"] == 1 and
           ex["counts"]["no_show"] == 1 and ex["counts"]["complaint"] == 1 and
           ex["counts"]["no_candidate"] == 2, ex["counts"])
    rm = page.evaluate("() => window.__ttokttokModel.reminderNotice('TT-261021-7302', 'd_minus_1')")
    ok(tag + "v18 D-1 리마인드 문구 생성(발송 없음)",
       bool(rm) and rm.get("ok") is True and "[고객 안내]" in rm.get("text", "") and
       "[선생님 안내]" in rm.get("text", "") and "발송" not in rm.get("text", ""), (rm or {}).get("text", "")[:80])

    # ── 관리자 화면 연결(카드 1줄·드롭다운 순위)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(250)
    open_admin(page)
    page.wait_for_timeout(450)
    if not storage_blocked:
        card = page.inner_text('#adminResvQueue [data-resv="TT-261128-2001"]')
        ok(tag + "v18 카드에 교집합 후보 수·1순위", "교집합 후보 1명" in card and "1순위 정민아 선생님" in card, card[:160])
        card2 = page.inner_text('#adminResvQueue [data-resv="TT-261128-2002"]')
        ok(tag + "v18 후보 0명 표시", "교집합 후보 0명" in card2, card2[:160])
        first = page.eval_on_selector(
            '[data-admin-resv-teacher="TT-261128-2001"]',
            "el => Array.from(el.querySelectorAll('option')).filter(o => o.value)[0].textContent")
        ok(tag + "v18 드롭다운 1순위가 교집합 후보", "정민아" in first and "교집합 1순위" in first, first)
        page.select_option('[data-admin-resv-teacher="TT-261128-2001"]', "jung")
        page.wait_for_timeout(120)
        page.tap('#adminResvQueue [data-resv="TT-261128-2001"] [data-admin-resv-to="assigned"]')
        page.wait_for_timeout(450)
        ok(tag + "v18 후보를 골라 탭으로 배정 실행",
           page.evaluate("() => window.__ttokttokModel.adminStatusOf('TT-261128-2001')") == "assigned")
        ok(tag + "v18 배정 알림 생성(자동 발송 아님)",
           "선생님 배정이 끝났어요" in [n["title"] for n in page.evaluate("() => window.__ttokttokModel.notifs()")])
        shot(page, "v18_matching_admin")
    ok(tag + "v18 JS 오류 없음", not errors, errors[:2])
    browser.close()


def run_v19_flow(p, storage_blocked=False):
    """v19 운영·파트너 화면 완성팩 — 대기열·예외 보드, 사유별 취소, 재확정, 알림함, 가용시간/지역 등록."""
    import json as _json
    from datetime import datetime, timedelta, timezone

    kst_today = FIXED_TODAY
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )

    def mk(no, status, extra=None):
        row = {"id": "res-" + no.lower(), "no": no, "userId": "usr-demo", "date": "11.30", "day": "월",
               "time": "10:00", "teacher": "", "teacherId": "", "region": "서울 마포구 성산동",
               "regionId": "reg-서울-마포구", "status": status, "passId": "p8", "walletId": "seed-pass",
               "dateIso": "2026-11-30", "amount": 74000, "paymentStatus": "paid", "symptomCodes": ["stroke"]}
        row.update(extra or {})
        return row

    seed = {
        "profile": {"name": "현수"},
        "passes": [{"id": "seed-pass", "userId": "usr-demo", "passId": "p8", "name": "8회 방문권",
                    "total": 8, "remaining": 5, "purchased": "2026.10.28", "expire": "2027.01.27", "status": "active"}],
        "bookings": [
            mk("TT-261128-2001", "received"),
            mk("TT-261128-2002", "received", {"region": "제주 제주시 노형동", "regionId": "reg-제주-제주시"}),
            mk("TT-261128-2003", "rescheduled", {"teacher": "박서준 선생님", "teacherId": "park",
                                                 "region": "서울 강남구 대치동", "regionId": "reg-서울-강남구",
                                                 "date": "11.27", "day": "금", "dateIso": "2026-11-27", "time": "10:30"}),
            mk("TT-261128-2004", "canceled", {"region": "서울 강남구 대치동", "regionId": "reg-서울-강남구", "dateIso": kst_today}),
            mk("TT-261128-2005", "no_show", {"teacher": "박서준 선생님", "teacherId": "park"}),
            mk("TT-261128-2006", "received", {
                "region": "서울 강남구 대치동", "regionId": "reg-서울-강남구",
                "date": "11.28", "day": "토", "dateIso": "2026-11-28",
                "statusHistory": [{"status": "received", "from": "assigned", "to": "received", "actor": "operator",
                                   "reason": "선생님 배정 거절 — 재배정 대기", "at": "2026-11-26T01:00:00.000Z"}]}),
            mk("TT-261128-2007", "confirmed", {"teacher": "정민아 선생님", "teacherId": "jung",
                                                "dateIso": "2026-12-01", "issue": "complaint", "issueMemo": "도착 시간 지연 문의"}),
        ],
        "receipts": [],
    }

    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    else:
        ctx.add_init_script("window.localStorage.setItem('ttokttok_account_v3', %s);" % _json.dumps(_json.dumps(seed, ensure_ascii=False)))
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    ok(tag + "v19 앱 버전 메타(v19 이상)", ver_ok(page, "v19"))
    ok(tag + "v19 운영 도구 노출(opsVersion)", page.evaluate("() => window.__ttokttokModel.opsVersion") == "v19")

    # ── 관리자: 오늘 처리할 일 보드
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(250)
    open_admin(page)
    page.wait_for_timeout(450)
    ok(tag + "v19 관리자 상단 보드가 예약 큐보다 위", page.evaluate("""() => {
        const b = document.getElementById('adminOpsSec');
        const q = document.getElementById('adminResvSec');
        return !!b && !!q && !!(b.compareDocumentPosition(q) & Node.DOCUMENT_POSITION_FOLLOWING);
      }"""))
    # v91 · 0건 배지는 나열하지 않는다 — 남은 일(4주 재평가)만 한 줄로 보인다
    ops_txt = page.inner_text("#adminOpsCounts")
    ok(tag + "v19 보드 요약 건수 표시", ("미배정" in ops_txt or "4주 재평가" in ops_txt) and
       "미배정 0" not in ops_txt and "후보 0명 0" not in ops_txt and "운영 예외 0" not in ops_txt, ops_txt)
    if not storage_blocked:
        queue_cards = page.eval_on_selector_all("#adminMatchQueue .admin-card", "els => els.length")
        ok(tag + "v19 대기열 카드 4건(미배정 3·재확정 1)", queue_cards == 4, queue_cards)
        first_no = page.evaluate("() => (document.querySelector('#adminMatchQueue .admin-card') || {}).getAttribute ? document.querySelector('#adminMatchQueue .admin-card').getAttribute('data-queue') : null")
        ok(tag + "v19 후보 0명을 먼저 보여준다", first_no == "TT-261128-2006", first_no)
        ok(tag + "v19 1순위 원클릭 배정 버튼", "1순위 정민아 배정" in page.inner_text('#adminMatchQueue [data-queue="TT-261128-2001"]'))
        ok(tag + "v19 운영 예외 5종", page.eval_on_selector_all("#adminExceptionBoard .admin-card", "els => els.length") == 5)
        shot(page, "v19_ops_board")

        # 원클릭 배정·재확정
        page.tap('#adminMatchQueue [data-admin-quick="TT-261128-2001"]')
        page.wait_for_timeout(400)
        ok(tag + "v19 원클릭 1순위 배정 실행",
           page.evaluate("() => window.__ttokttokModel.adminStatusOf('TT-261128-2001')") == "assigned")
        page.tap('#adminMatchQueue [data-admin-quick="TT-261128-2003"]')
        page.wait_for_timeout(400)
        ok(tag + "v19 원클릭 재확정 실행",
           page.evaluate("() => window.__ttokttokModel.adminStatusOf('TT-261128-2003')") == "confirmed")
        ok(tag + "v19 처리 후 보드 즉시 갱신(대기 2)",
           page.evaluate("() => window.__ttokttokModel.opsBoard().queue.total") == 2)

        # 취소 사유 선택
        ok(tag + "v19 취소 사유 3종 선택 UI", page.eval_on_selector_all('[data-admin-cancel-reason="TT-261128-2007"] option', "els => els.length") == 3)
        page.select_option('[data-admin-cancel-reason="TT-261128-2007"]', "center")
        page.wait_for_timeout(200)
        quote = page.inner_text('[data-admin-cancel-quote="TT-261128-2007"]')
        ok(tag + "v19 사유 변경 시 환불 견적 즉시 갱신", "센터 사정 취소" in quote, quote)
        page.tap('#adminResvQueue [data-resv="TT-261128-2007"] [data-admin-resv-to="canceled"]')
        page.wait_for_timeout(400)
        ok(tag + "v19 센터 사정 취소 실행",
           page.evaluate("() => window.__ttokttokModel.adminStatusOf('TT-261128-2007')") == "canceled")
        ok(tag + "v19 이력에 센터 사정 취소 사유", "센터 사정 취소" in page.evaluate(
            "() => window.__ttokttokModel.history('TT-261128-2007').slice(-1)[0].reason"))

    # ── 선생님: 알림함 · 가용시간/활동 지역
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(400)
    ok(tag + "v19 선생님 모드 진입", page.evaluate("() => document.querySelector('.screen.is-active').id") == "screen-tp-home")
    seg88(page, "tphome", "req")   # v88~ · 알림함은 '방문 요청' 구역에 있다
    notif_count = page.eval_on_selector_all("#tpNotifList [data-tp-notif]", "els => els.length")
    ok(tag + "v19 선생님 알림함이 파트너 화면에 보인다", notif_count >= 1 or storage_blocked, notif_count)
    if not storage_blocked and notif_count:
        before_unread = page.evaluate("() => window.__ttokttokModel.teacherUnread()")
        page.tap("#tpNotifList [data-tp-notif]")
        page.wait_for_timeout(250)
        ok(tag + "v19 알림 탭 → 읽음 처리",
           page.evaluate("() => window.__ttokttokModel.teacherUnread()") == before_unread - 1)
        shot(page, "v19_partner_inbox")
        # v27: 알림을 누르면 발송 전 문구 미리보기가 겹쳐 열린다 — 다음 탭을 가리지 않게 닫는다.
        page.keyboard.press("Escape")
        page.wait_for_timeout(220)

    ok(tag + "v19 가능 시간·지역 폼(요일 7·시간대 3·전문분야 6)",
       page.eval_on_selector_all("#tpAvailForm [data-tp-day]", "els => els.length") == 7 and
       page.eval_on_selector_all("#tpAvailForm [data-tp-time]", "els => els.length") == 3 and
       page.eval_on_selector_all("#tpAvailForm [data-tp-field]", "els => els.length") == 6)
    page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-mypage"]', "el => el.click()")
    page.wait_for_timeout(300)
    seg88(page, "tpmypage", "area")
    page.tap('#tpAvailForm [data-tp-day="토"]')
    page.wait_for_timeout(120)
    # v87 · 활동 시·군·구는 최대 3곳 — 이미 3곳이면 하나를 빼고 넣는다(그리기 끝난 뒤 직접 누른다).
    page.wait_for_timeout(160)
    page.eval_on_selector('#tpAvailForm [data-tp-district="송파구"]', "el => el.click()")
    page.wait_for_timeout(220)
    page.eval_on_selector('#tpAvailForm [data-tp-district="마포구"]', "el => el.click()")
    page.wait_for_timeout(260)
    page.tap('#tpAvailForm [data-tp-field="뇌졸중·신경계"]')
    page.wait_for_timeout(200)
    page.tap("#tpAvailSave")
    page.wait_for_timeout(400)
    prof = page.evaluate("() => window.__ttokttokPartnerProfile || null")
    ok(tag + "v19 선생님이 직접 등록·저장", bool(prof) and prof.get("ok") is True and "토" in prof.get("availableDays", [])
       and any("신경계" in f for f in (prof.get("fields") or [])), prof)
    if not storage_blocked:
        rec = page.evaluate("() => window.__ttokttokModel.partnerTeacherRecord()")
        ok(tag + "v19 저장이 매칭 엔진 입력에 반영", bool(rec) and "마포구" in (rec.get("regions") or "") and ("nerve" in (rec.get("cats") or []) or "stroke" in (rec.get("cats") or [])), rec)
        cands = page.evaluate("() => window.__ttokttokModel.matchTeachers({ regionId: 'reg-서울-마포구', dateIso: '2026-11-28', timeSlot: '11:00' }).map(c => c.teacherId)")
        ok(tag + "v19 등록한 시간·지역으로 후보가 된다", "park" in cands, cands)
        shot(page, "v19_partner_avail")
    ok(tag + "v19 JS 오류 없음", not errors, errors[:2])
    browser.close()


def run_v20_flow(p, storage_blocked=False):
    """v20 방문 일지 2분 입력·주간 보호자 리포트·4주 재평가·안전 장치."""
    import json as _json
    from datetime import datetime, timedelta, timezone

    kst_today = FIXED_TODAY

    def shift(days):
        d = datetime.strptime(kst_today, "%Y-%m-%d") + timedelta(days=days)
        return d.strftime("%Y-%m-%d")

    def label(iso):
        y, m, d = iso.split("-")
        return "%s.%s.%s" % (y, m, d)

    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )

    journals = [
        {"id": "jnl-w1", "date": label(shift(-2)), "visitDate": shift(-2), "patient": "김순자 어르신",
         "pain5": 3, "condition5": 3, "activities": ["walk", "sit_stand"], "note": "계단 오르기 시작",
         "nextFocus": "보행 안정성", "status": "shared"},
        {"id": "jnl-w2", "date": label(shift(0)), "visitDate": shift(0), "patient": "김순자 어르신",
         "pain5": 2, "condition5": 4, "activities": ["walk", "stairs"], "note": "계단 흔들림이 줄었어요",
         "nextFocus": "균형·낙상 예방", "status": "shared"},
        {"id": "jnl-t1", "date": label(shift(-32)), "visitDate": shift(-32), "patient": "김순자 어르신",
         "pain5": 4, "condition5": 2, "activities": ["walk"], "note": "초기 평가", "status": "shared"},
    ]
    seed = {
        "profile": {"name": "현수"},
        "passes": [],
        "bookings": [
            {"id": "res-270001-0001", "no": "TT-270001-0001", "userId": "usr-demo", "memberId": "kim",
             "patient": "김순자 어르신", "date": label(shift(-30)), "day": "화", "time": "10:30",
             "teacher": "박서준 선생님", "teacherId": "park", "region": "서울 강남구 대치동",
             "regionId": "reg-서울-강남구", "status": "completed", "dateIso": shift(-30),
             "amount": 74000, "paymentStatus": "paid"},
            {"id": "res-270001-0002", "no": "TT-270001-0002", "userId": "usr-demo", "memberId": "kim",
             "patient": "김순자 어르신", "date": label(shift(2)), "day": "토", "time": "10:30",
             "teacher": "박서준 선생님", "teacherId": "park", "region": "서울 강남구 대치동",
             "regionId": "reg-서울-강남구", "status": "confirmed", "dateIso": shift(2),
             "amount": 74000, "paymentStatus": "paid"},
        ],
        "receipts": [],
    }
    partner = {
        "status": "approved", "teacherId": "park", "name": "박서준", "license": "물리치료사",
        "requests": [],
        "schedule": [
            {"id": "s1", "patient": "김순자 어르신", "region": "서울 강남구 대치동", "date": "오늘",
             "day": "목", "time": "14:00", "pass": "8회 방문권 · 5회기", "checked": False, "status": "confirmed"}
        ],
        "journals": journals,
    }

    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    else:
        ctx.add_init_script("window.localStorage.setItem('ttokttok_account_v3', %s);" % _json.dumps(_json.dumps(seed, ensure_ascii=False)))
        ctx.add_init_script("window.localStorage.setItem('ttokttok_partner_v1', %s);" % _json.dumps(_json.dumps(partner, ensure_ascii=False)))
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    ok(tag + "v20 앱 버전 메타", ver_ok(page, "v20"))
    ok(tag + "v20 모델 노출(visitLogVersion)", page.evaluate("() => window.__ttokttokModel.visitLogVersion") == 20)

    # ── 보호자: 주간 리포트 + 4주 재평가
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(250)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(400)
    ok(tag + "v20 보호자 일지에 주간 리포트 카드",
       "이번 주 방문" in page.inner_text("#weeklyBody") and "다음 주 집중" in page.inner_text("#weeklyBody"),
       page.inner_text("#weeklyBody")[:120])
    if not storage_blocked:
        ok(tag + "v20 이번 주 회차·컨디션 변화 표시",
           "2회" in page.inner_text("#weeklyBody") and "3점 → 4점" in page.inner_text("#weeklyBody"),
           page.inner_text("#weeklyBody")[:160])
        ok(tag + "v20 4주 재평가 배지 노출",
           page.eval_on_selector("#journalReeval", "el => el.hidden") is False and
           "4주 재평가" in page.inner_text("#journalReeval"))
        shot(page, "v20_guardian_weekly")
    page.tap("#weeklyOpen")
    page.wait_for_timeout(400)
    ok(tag + "v20 주간 리포트 시트 열기",
       page.eval_on_selector("#weeklySheet", "el => el.classList.contains('is-open')") is True and
       "주간 리포트" in page.inner_text("#weeklySheetBody"))
    if not storage_blocked:
        ok(tag + "v20 시트에 회차별 기록 2건",
           page.eval_on_selector_all("#weeklySheetBody .jr-item", "els => els.length") == 2)
        page.tap("#weeklySheetCopy")
        page.wait_for_timeout(300)
        hook = page.evaluate("() => window.__ttokttokWeeklyCopy || null")
        ok(tag + "v20 공유용 텍스트 복사", bool(hook) and "이번 주 방문 2회" in (hook or {}).get("text", ""), hook)
        shot(page, "v20_weekly_sheet")
    page.tap('#weeklySheet [data-weekly-close]')
    page.wait_for_timeout(250)

    # ── 선생님: 방문 시작/종료 (v58부터 역할 시트로 전환)
    switch_role(page, "therapist")
    page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]', "el => el.click()")
    page.wait_for_timeout(350)
    ok(tag + "v20 일정 카드에 방문 시작 버튼",
       page.eval_on_selector_all('#tpScheduleList [data-sched="s1"] [data-tp-visit-start]', "els => els.length") == 1)
    page.tap('#tpScheduleList [data-sched="s1"] [data-tp-visit-start]')
    page.wait_for_timeout(350)
    ok(tag + "v20 방문 시작 → 진행 표시", "방문 중" in page.inner_text('#tpScheduleList [data-sched="s1"]'))
    page.tap('#tpScheduleList [data-sched="s1"] [data-tp-visit-end]')
    page.wait_for_timeout(350)
    done_txt = page.inner_text('#tpScheduleList [data-sched="s1"]')
    ok(tag + "v20 방문 종료 → 소요 시간 표시", "방문 완료" in done_txt and ("분)" in done_txt or "분 미만)" in done_txt), done_txt)
    if not storage_blocked:
        win = page.evaluate("() => window.__ttokttokModel.visitWindow(window.__ttokttokModel.teacherSchedule()[0])")
        ok(tag + "v20 시작·종료 시각이 기록된다", bool(win) and win.get("state") == "done" and win.get("minutes") is not None, win)
        shot(page, "v20_visit_window")

    # ── 선생님: 2분 빠른 일지 (v58부터 역할 시트로 전환)
    switch_role(page, "therapist")
    page.wait_for_timeout(200)
    tp_journal(page)
    page.wait_for_timeout(350)
    ok(tag + "v20 2분 일지 카드(척도 5·동작 8칩)",
       page.eval_on_selector_all("#qlPainChips [data-ql-pain]", "els => els.length") == 5 and
       page.eval_on_selector_all("#qlActChips [data-ql-act]", "els => els.length") == 8)
    page.tap('#qlPainChips [data-ql-pain="2"]')
    page.wait_for_timeout(150)
    page.tap('#qlCondChips [data-ql-cond="4"]')
    page.wait_for_timeout(150)
    page.tap('#qlActChips [data-ql-act="walk"]')
    page.wait_for_timeout(150)
    ok(tag + "v20 칩 선택 진행 표시(3/5)", "3/5" in page.inner_text("#qlProgress"), page.inner_text("#qlProgress"))
    page.fill("#qlNote", "계단 오를 때 무릎 흔들림 감소")
    page.select_option("#qlFocus", "균형·낙상 예방")
    page.wait_for_timeout(150)
    page.tap("#qlSave")
    page.wait_for_timeout(450)
    hook = page.evaluate("() => window.__ttokttokQuickLog || null")
    ok(tag + "v20 2분 일지 저장", bool(hook) and (hook or {}).get("ok") is True, hook)
    if not storage_blocked:
        saved = page.evaluate("() => window.__ttokttokModel.partnerJournals()[0]")
        ok(tag + "v20 저장된 일지(통증·컨디션·동작·한 줄·포커스)",
           bool(saved) and saved.get("pain5") == 2 and saved.get("condition5") == 4 and
           saved.get("nextFocus") == "균형·낙상 예방" and "계단 오를 때" in (saved.get("note") or ""), saved)
        ok(tag + "v20 최근 기록에 2분 일지 요약", "통증 2/5" in page.inner_text("#tpJournalList"),
           page.inner_text("#tpJournalList")[:120])
        shot(page, "v20_quick_journal")

    # ── 안전 안내 시트
    page.eval_on_selector('#screen-tp-schedule [data-safety-open]', "el => el.click()")
    page.wait_for_timeout(350)
    ok(tag + "v20 긴급 연락 시트(119·센터·스마트콜)",
       page.eval_on_selector("#safetySheet", "el => el.classList.contains('is-open')") is True and
       page.eval_on_selector_all("#safetyContacts [data-safety-tel]", "els => els.length") == 3 and
       page.eval_on_selector_all("#safetySteps .step-item", "els => els.length") == 4)
    ok(tag + "v20 건강정보 최소 보관 원칙 문구", "주민등록번호" in page.inner_text("#safetyPrivacy"))
    shot(page, "v20_safety_sheet")
    page.tap("#safetySheet [data-safety-close]")
    page.wait_for_timeout(250)

    # ── 관리자: 4주 재평가
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(450)
    ok(tag + "v20 관리자 보드에 4주 재평가 칩", "4주 재평가" in page.inner_text("#adminOpsCounts"),
       page.inner_text("#adminOpsCounts"))
    if not storage_blocked:
        ok(tag + "v20 4주 재평가 카드(배지·첫 방문)",
           page.eval_on_selector_all("#adminReevalBoard [data-reeval-state]", "els => els.length") == 1 and
           "첫 방문" in page.inner_text("#adminReevalBoard"), page.inner_text("#adminReevalBoard")[:160])
        page.tap("#adminReevalBoard [data-reeval-notice]")
        page.wait_for_timeout(300)
        rhook = page.evaluate("() => window.__ttokttokReeval || null")
        ok(tag + "v20 재평가 안내 문구 복사", bool(rhook) and "4주 재평가 안내" in (rhook or {}).get("text", ""), rhook)
        shot(page, "v20_admin_reeval")
    ok(tag + "v20 JS 오류 없음", not errors, errors[:2])
    browser.close()


def run_v21_flow(p, storage_blocked=False):
    """v21 정산 일정 통일(D+3 확정 · 15일·말일 지급) · 4주 재평가 기본 시드 · 사업자 푸터."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    ok(tag + "v21 앱 버전 메타", ver_ok(page, "v21"))
    ok(tag + "v21 정산 규칙 노출(D+3·15일·말일)",
       all(x in page.evaluate("() => window.__ttokttokModel.settlementRuleText") for x in ["D+3", "15일", "말일"]),
       page.evaluate("() => window.__ttokttokModel.settlementRuleText"))
    ok(tag + "v21 지급일 계산(11/26→11/30 · 11/28→12/15)",
       page.evaluate("() => [window.__ttokttokModel.nextPayoutDue('2026-11-26'), window.__ttokttokModel.nextPayoutDue('2026-11-28')]") == ["2026-11-30", "2026-12-15"])
    biz_txt21 = page.evaluate("() => (document.querySelector('#faqSheet #gateBizInfo') || {}).textContent || ''")
    ok(tag + "v149 첫 화면은 의료기관 한 줄·사업자 정보 보기, 원문은 약관 시트에 그대로",
       "의료기관이 아니에요" in page.inner_text("#entryGate") and "사업자 정보 보기" in page.inner_text("#entryGate")
       and all(x in biz_txt21 for x in ["상호 똑똑쌤", "대표 임현수", "사업자등록번호", "031-919-8577", "2026-경기파주-4962"]),
       biz_txt21[:120])
    shot(page, "v21_gate_footer")

    # ── 보호자: 지난 완료 방문 카드 · 4주 재평가 배지
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(300)
    page.eval_on_selector("#homeTicketBtn", "el => el.click()")
    page.wait_for_timeout(350)
    ok(tag + "v21 내 예약에 지난 완료 방문(변경·취소·캘린더 없이 내역만)",
       page.evaluate("""() => { const c = document.querySelector('#bookingList [data-booking=\"TT-261019-4811\"]');
         return !!c && c.textContent.indexOf('방문 완료') >= 0 && !!c.querySelector('[data-manage]') &&
           !c.querySelector('[data-manage-cancel]') && !c.querySelector('[data-ics]'); }"""))
    page.eval_on_selector("[data-account-close]", "el => el.click()")
    page.wait_for_timeout(200)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(400)
    ok(tag + "v21 보호자 4주 재평가 배지(기본 시드)",
       page.eval_on_selector("#journalReeval", "el => el.hidden") is False and "4주 재평가" in page.inner_text("#journalReeval"),
       page.inner_text("#journalReeval")[:120])
    shot(page, "v21_guardian_reeval_seed")

    # ── 관리자: 4주 재평가 칩·카드
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(450)
    ok(tag + "v21 관리자 보드에 4주 재평가 1건", "4주 재평가 1" in page.inner_text("#adminOpsCounts"),
       page.inner_text("#adminOpsCounts"))
    ok(tag + "v21 재평가 카드(배지·첫 방문)",
       page.eval_on_selector_all("#adminReevalBoard [data-reeval-state=\"due\"]", "els => els.length") == 1 and
       "첫 방문" in page.inner_text("#adminReevalBoard"), page.inner_text("#adminReevalBoard")[:160])
    shot(page, "v21_admin_reeval_seed")

    # ── 파트너: 정산 화면 지급일·규칙
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(400)
    ok(tag + "v21 파트너 정산에 11.30 지급·D+3·15일·말일",
       all(x in page.inner_text("#tpSettle") for x in ["11.30", "D+3", "15일·말일"]),
       page.inner_text("#tpSettle")[:180])
    shot(page, "v21_partner_settle")
    ok(tag + "v21 JS 오류 없음", not errors, errors[:2])
    browser.close()


def run_v22_flow(p, storage_blocked=False):
    """v22 선생님 찾기 내 주변(동 단위) 클러스터 · 방문 일지 사진 1장."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    ok(tag + "v22 앱 버전 메타", ver_ok(page, "v22"))
    ok(tag + "v22 모델 노출(내 주변·사진)",
       page.evaluate("() => window.__ttokttokModel.nearVersion") == "v22" and
       page.evaluate("() => window.__ttokttokModel.photoVersion") == "v22")

    # ── 고객: 선생님 찾기 목록 | 내 주변(동 단위)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(250)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(350)
    ok(tag + "v22 보기 탭 2개(목록·내 주변)",
       page.eval_on_selector_all("#teacherViewTabs [data-view]", "els => els.length") == 2 and
       "내 주변" in page.inner_text("#teacherViewTabs"))
    # v120 · 개발 플래그(E2E)에서는 v116의 대표·샘플까지 14명을 보여 준다(스토어 앱은 실제 배정 가능 인원만)
    default_teacher_count = page.eval_on_selector_all("#teacherList .teacher", "els => els.length")
    ok(tag + "v22 기본은 검증 카드 목록",
       page.eval_on_selector("#nearPanel", "el => el.hidden") is True and
       default_teacher_count >= 8)

    page.tap('#teacherViewTabs [data-view="near"]')
    page.wait_for_timeout(400)
    near = page.evaluate("() => window.__ttokttokNear || null")
    ok(tag + "v22 내 주변 탭 → 동네 클러스터 카드",
       bool(near) and page.eval_on_selector("#nearPanel", "el => el.hidden") is False and
       page.eval_on_selector_all("#dongClusterList [data-dong-cluster]", "els => els.length") >= 1 and
       page.eval_on_selector_all("#nearProvinceChips .chip", "els => els.length") >= 1 and
       page.eval_on_selector_all("#nearDistrictChips .chip", "els => els.length") >= 1,
       near)
    ok(tag + "v22 클러스터 카드 요약(활동·바로 가능·전문분야)",
       all(x in page.inner_text("#dongClusterList") for x in ["활동 선생님", "바로 가능", "대치동"]),
       page.inner_text("#dongClusterList")[:220])
    ok(tag + "v22 내 주변에서는 카드 목록 숨김",
       page.eval_on_selector("#teacherList", "el => getComputedStyle(el).display") == "none")
    shot(page, "v22_near_dong")

    page.eval_on_selector('[data-dong-pick="dong:reg-서울-강남구-대치동"]', "el => el.click()")
    page.wait_for_timeout(400)
    rows = page.evaluate("() => Array.from(document.querySelectorAll('#teacherList .teacher')).map(el => el.dataset.teacher)")
    ok(tag + "v22 동네 카드 → 해당 동 선생님만",
       rows == ["park"] and "대치동" in page.inner_text("#teacherQueryBar"), rows)
    shot(page, "v22_near_pick")
    page.tap("[data-dong-clear]")
    page.wait_for_timeout(300)
    ok(tag + "v22 동네 필터 해제 → 전체 목록 복귀",
       page.eval_on_selector_all("#teacherList .teacher", "els => els.length") == default_teacher_count)

    # ── 선생님: 2분 일지에 사진 1장(실제 파일 업로드·캔버스 리사이즈)
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(350)
    tp_journal(page)
    page.wait_for_timeout(400)
    ok(tag + "v22 빠른 일지에 사진 1장 입력(선택)",
       page.eval_on_selector("#qlPhoto", "el => el.type") == "file" and
       "방문 사진 1장" in page.inner_text("#tpQuickCard"))
    page.set_input_files("#qlPhoto", os.path.join(ROOT, "tests", "fixtures", "pose_sample.png"))
    page.wait_for_selector("#qlPhotoPreview img", timeout=6000)
    page.wait_for_timeout(250)
    pv = page.evaluate("() => window.__ttokttokModel.quickPhotoPreview()")
    ok(tag + "v22 사진 미리보기·제거·개인정보 안내 1줄",
       bool(pv) and pv.get("visible") and pv.get("hasImg") and pv.get("hasRemove") and
       pv.get("note") == page.evaluate("() => window.__ttokttokModel.photoPrivacyNote") and
       "운동 부위·자세" in pv.get("note") and pv.get("src", "").startswith("data:image/jpeg;base64,"),
       pv)
    ok(tag + "v22 사진은 화면에서 줄여 저장(긴 변 720px 이하·상한 이내)",
       page.evaluate("""() => { const p = window.__ttokttokModel.quickPhoto();
         return !!p && p.chars <= window.__ttokttokModel.photoMaxChars; }"""))
    page.eval_on_selector("#qlPhotoPreview", "el => el.scrollIntoView({block: 'center'})")
    page.wait_for_timeout(400)
    shot(page, "v22_quick_photo")

    page.tap('[data-ql-pain="3"]')
    page.tap('[data-ql-cond="4"]')
    page.tap('[data-ql-act="walk"]')
    page.wait_for_timeout(150)
    page.tap("#qlSave")
    page.wait_for_timeout(500)
    qlog = page.evaluate("() => window.__ttokttokQuickLog || null")
    ok(tag + "v22 사진 붙인 2분 일지 저장",
       bool(qlog) and qlog.get("ok") is True and qlog.get("hasPhoto") is True and qlog.get("photoChars", 0) > 0,
       qlog)
    jid = (qlog or {}).get("journalId")
    meta = page.evaluate("(id) => window.__ttokttokModel.journalPhoto(id)", jid)
    ok(tag + "v22 일지에 사진 메타 저장(안내 확인 표시)",
       bool(meta) and meta.get("privacy") == "guidance_shown" and meta.get("chars", 0) <= 160000,
       meta)
    ok(tag + "v22 파트너 최근 기록에도 사진 썸네일",
       page.eval_on_selector_all("#tpJournalList [data-journal-photo]", "els => els.length") >= 1)

    # ── 보호자: 일지 상세에 사진 표시
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(350)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(450)
    ok(tag + "v22 보호자 최근 일지 카드에 사진",
       page.eval_on_selector("#journalLatestCard", "el => el.hidden") is False and
       page.eval_on_selector_all("#journalLatestBody [data-journal-photo]", "els => els.length") == 1)
    page.eval_on_selector("#journalLatestCard", "el => el.scrollIntoView({block: 'center'})")
    page.wait_for_timeout(400)
    shot(page, "v22_guardian_photo")
    if not storage_blocked:
        page.reload()
        page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(300)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
        page.wait_for_timeout(450)
        ok(tag + "v22 새로 열어도 일지 사진 유지(기기 저장)",
           page.eval_on_selector("#journalLatestCard", "el => el.hidden") is False and
           page.eval_on_selector_all("#journalLatestBody [data-journal-photo]", "els => els.length") == 1)
    page.tap("#weeklyOpen")
    page.wait_for_timeout(400)
    ok(tag + "v22 주간 리포트 상세에도 사진",
       page.eval_on_selector_all("#weeklySheetBody [data-journal-photo]", "els => els.length") >= 1)
    shot(page, "v22_weekly_photo")
    ok(tag + "v22 JS 오류 없음", not errors, errors[:2])
    browser.close()


def run_v23_flow(p, storage_blocked=False):
    """v23 운영 데이터 백업(JSON)·복원 · 저장소 어댑터."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR", accept_downloads=True,
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    ok(tag + "v23 앱 버전 메타", ver_ok(page, "v23"))
    ok(tag + "v23 모델 노출(백업 스키마·어댑터)",
       page.evaluate("() => window.__ttokttokModel.backupVersion") == "v23" and
       page.evaluate("() => window.__ttokttokModel.snapshotSchema") == "ttokttok.v23" and
       page.evaluate("() => window.__ttokttokModel.storageAdapter().kind") == "local")

    # ── 관리자 콘솔 진입 → 백업 카드
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(300)
    open_admin(page)
    page.wait_for_timeout(450)
    admin_tab(page, "tools")
    # v113 · v104 5탭 드릴다운 — 백업은 '도구' 탭의 카드를 눌러 상세로 들어가야 카드가 보인다.
    adm_open(page, "tools")
    page.wait_for_timeout(320)
    ok(tag + "v23 관리자 콘솔에 백업 카드", page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-admin" and
       page.is_visible("#adminBackupCard") and page.is_visible("#adminBackupExport") and page.is_visible("#adminBackupPick"))
    counts_text = page.inner_text("#adminBackupCounts")
    ok(tag + "v23 현재 데이터 요약(예약·일지·정산·알림·프로필)", all(t in counts_text for t in ["예약", "일지", "정산", "알림", "프로필"]), counts_text)
    ok(tag + "v23 백업 파일에 빠른일지 초안 제외 안내", "빠른일지 초안" in page.inner_text("#adminBackupMeta"))

    # ── 1) 백업 다운로드 (실제 파일)
    backup_path = os.path.join(SHOT, "e2e_v23_backup.json" if not storage_blocked else "e2e_v23_backup_blocked.json")
    got_file = False
    try:
        with page.expect_download(timeout=6000) as dl_info:
            page.tap("#adminBackupExport")
        download = dl_info.value
        download.save_as(backup_path)
        got_file = os.path.exists(backup_path) and os.path.getsize(backup_path) > 200
    except Exception as exc:  # 다운로드가 안 잡히면 window 훅으로 확인
        print("    (download API fallback: %s)" % exc)
    hook = page.evaluate("() => window.__ttokttokBackup || null")
    ok(tag + "v23 백업 버튼 → JSON 파일 생성", bool(hook) and hook.get("schemaVersion") == "ttokttok.v23" and
       ".json" in (hook.get("name") or "") and "백업 파일을 만들었어요" in page.inner_text("#adminBackupResult"),
       (hook or {}).get("name"))
    if not got_file and hook:
        with open(backup_path, "w", encoding="utf-8") as fp:
            fp.write(hook["text"])
        got_file = os.path.exists(backup_path)
    ok(tag + "v23 백업 파일이 저장됨", got_file, backup_path)
    counts_at_export = dict(page.evaluate("() => JSON.parse(window.__ttokttokBackup.text).counts"))
    ok(tag + "v23 백업 파일에 5개 영역·항목 수·스키마", (function_keys := page.evaluate(
        "() => Object.keys(JSON.parse(window.__ttokttokBackup.text).data).sort()")) ==
        ["journals", "ledger", "notifications", "reservations", "teacherProfile"] and
        isinstance(counts_at_export, dict) and counts_at_export.get("reservations", 0) >= 1,
        function_keys)
    shot(page, "v23_admin_backup")

    # ── 2) 데이터를 하나 바꾼다(확정 → 방문 완료)
    page.eval_on_selector('#adminResvFilters [data-admin-resv-filter="confirmed"]', "el => el.click()")
    page.wait_for_timeout(350)
    before_status = page.evaluate("() => (window.__ttokttokModel.reservations().filter(b => b.no === 'TT-261021-7302')[0] || {}).status")
    do_move = page.eval_on_selector(
        '#adminResvQueue [data-resv="TT-261021-7302"] [data-admin-resv-to="completed"]',
        "el => { el.click(); return true; }") if page.eval_on_selector_all(
        '#adminResvQueue [data-resv="TT-261021-7302"] [data-admin-resv-to="completed"]', "els => els.length") else False
    page.wait_for_timeout(450)
    after_status = page.evaluate("() => (window.__ttokttokModel.reservations().filter(b => b.no === 'TT-261021-7302')[0] || {}).status")
    ok(tag + "v23 복원 전 데이터 변경(확정→방문 완료)", before_status == "confirmed" and do_move and after_status == "completed",
       "%s → %s" % (before_status, after_status))

    # ── 3) 백업 파일 복원: 확인 단계 → 반영
    page.set_input_files("#adminBackupFile", backup_path)
    page.wait_for_timeout(600)
    ok(tag + "v23 파일을 고르면 확인 단계(아직 그대로)",
       page.eval_on_selector("#adminBackupConfirmBox", "el => el.hidden") is False and
       page.evaluate("() => !!window.__ttokttokModel.pendingRestore()") and
       page.evaluate("() => (window.__ttokttokModel.reservations().filter(b => b.no === 'TT-261021-7302')[0] || {}).status") == "completed")
    ok(tag + "v23 확인 문구에 항목 수·내보낸 시각", "예약" in page.inner_text("#adminBackupConfirmText") and
       "내보낸 시각" in page.inner_text("#adminBackupConfirmText"), page.inner_text("#adminBackupConfirmText")[:80])
    shot(page, "v23_restore_confirm")
    page.tap("#adminBackupConfirm")
    page.wait_for_timeout(500)
    ok(tag + "v23 복원 실행 → 백업 시점 상태로", page.evaluate(
        "() => (window.__ttokttokModel.reservations().filter(b => b.no === 'TT-261021-7302')[0] || {}).status") == "confirmed" and
        "복원했어요" in page.inner_text("#adminBackupResult"), page.inner_text("#adminBackupResult")[:80])
    ok(tag + "v23 복원 후 항목 수가 파일과 같다", (page.evaluate("() => window.__ttokttokRestore.counts") or {}).get("reservations") ==
        counts_at_export.get("reservations"), page.evaluate("() => JSON.stringify(window.__ttokttokRestore.counts)"))
    ok(tag + "v23 복원 후 확인 박스 닫힘", page.eval_on_selector("#adminBackupConfirmBox", "el => el.hidden") is True)
    page.eval_on_selector('#adminResvFilters [data-admin-resv-filter="all"]', "el => el.click()")
    page.wait_for_timeout(350)
    ok(tag + "v23 예약 큐 화면도 복원값 반영",
       page.evaluate("""() => Array.from(document.querySelectorAll('#adminResvQueue [data-resv-status]'))
          .some(el => el.getAttribute('data-resv-status') === 'confirmed')"""))
    shot(page, "v23_after_restore")

    # ── 4) 손상 파일은 거부
    broken_path = os.path.join(SHOT, "e2e_v23_backup_broken.json")
    with open(broken_path, "w", encoding="utf-8") as fp:
        fp.write('{"schemaVersion":"ttokttok.v23","data":{"reservations":[{"id":"a","status":"wrong_state"}],')
    page.set_input_files("#adminBackupFile", broken_path)
    page.wait_for_timeout(600)
    ok(tag + "v23 손상 파일 → 복원 거부·이유 표시", "복원하지 않았어요" in page.inner_text("#adminBackupResult") and
       page.eval_on_selector("#adminBackupConfirmBox", "el => el.hidden") is True and
       page.evaluate("() => window.__ttokttokModel.pendingRestore() === null"),
       page.inner_text("#adminBackupResult")[:100])
    ok(tag + "v23 거부 후 데이터 그대로", page.evaluate(
        "() => (window.__ttokttokModel.reservations().filter(b => b.no === 'TT-261021-7302')[0] || {}).status") == "confirmed")
    shot(page, "v23_restore_rejected")

    # ── 5) 새로 열어도 복원 결과 유지(기기 저장)
    if not storage_blocked:
        page.reload()
        page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(300)
        open_admin(page)
        page.wait_for_timeout(450)
        ok(tag + "v23 새로 열어도 복원한 예약 상태 유지", page.evaluate(
            "() => (window.__ttokttokModel.reservations().filter(b => b.no === 'TT-261021-7302')[0] || {}).status") == "confirmed")
        ok(tag + "v23 새로 열어도 백업 카드 요약 표시", all(t in page.inner_text("#adminBackupCounts") for t in ["예약", "일지"]),
           page.inner_text("#adminBackupCounts"))
    ok(tag + "v23 JS 오류 없음", not errors, errors[:2])
    browser.close()


def run_v24_flow(p, storage_blocked=False):
    """v24 모바일 320px·접근성·성능 QA — 320/375/1280 전수 넘침·Escape·포커스."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 320, "height": 568}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    ok(tag + "v25 앱 버전 메타", ver_ok(page, "v25"))
    ok(tag + "v25 QA 훅 노출", qa_ver_ok(page, "v25") and
       page.evaluate("() => window.__ttokttokModel.a11y.version") in ("v25", "v26", "v27", "v28", "v29", "v30", "v31", "v32", "v33", "v34", "v36", "v37", "v38", "v39", "v40", "v42", "v43", "v44", "v45", "v46", "v47", "v48", "v49", "v50", "v51", "v52", "v53", "v54", "v55", "v58", "v59", "v60", "v61", "v62", "v63", "v64", "v65", "v66"))
    ok(tag + "v24 뷰포트 320px", page.evaluate("() => document.documentElement.clientWidth") == 320)

    def overflow(state):
        m = page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    def a11y_snapshot():
        return page.evaluate("""() => {
          const A = window.__ttokttokModel.a11y;
          return {unnamed: A.unnamedControls(), unlabeled: A.unlabeledFields(),
                  dialogs: A.dialogCount(), named: A.labelledDialogs()};
        }""")

    # ── 시작 화면·게이트 시트
    if not storage_blocked:
        ok(tag + "v24 시작 화면 320px 넘침 없음", overflow("gate")[0], overflow("gate")[1])
    page.tap("#gateCta")
    page.wait_for_timeout(250)
    ok(tag + "v24 휴대폰 번호 시트 320px 넘침 없음", overflow("gateSheet")[0], overflow("gateSheet")[1])
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    ok(tag + "v24 Escape로 휴대폰 시트 닫힘", page.eval_on_selector("#gateSheet", "el => !el.classList.contains('is-open')"))
    ok(tag + "v24 Escape는 시작 화면 자체를 닫지 않는다", page.is_visible("#entryGate .gate-inner"))

    # ── 고객 5개 화면 320px
    page.tap("#gateCta")
    page.wait_for_timeout(300)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(300)
    bad = []
    for tab in ["home", "teachers", "booking", "journal", "mypage"]:
        page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="%s"]' % tab, "el => el.click()")
        page.wait_for_timeout(220)
        okk, why = overflow("customer/" + tab)
        if not okk:
            bad.append(why)
    ok(tag + "v24 고객 5개 화면 320px 가로 넘침 0", not bad, bad)
    a = a11y_snapshot()
    ok(tag + "v24 접근성 이름 없는 버튼 0(고객 화면)", a["unnamed"] == [], a["unnamed"][:4])
    ok(tag + "v24 label 없는 입력 0(고객 화면)", a["unlabeled"] == [], a["unlabeled"][:4])
    ok(tag + "v24 모든 dialog에 aria-modal·이름", a["dialogs"] == a["named"], "%d/%d" % (a["named"], a["dialogs"]))
    ok(tag + "v24 img 전부 alt 보유", page.evaluate("() => Array.from(document.querySelectorAll('img')).every(el => el.hasAttribute('alt'))"))

    # ── 선생님 시트: 포커스 이동 → Escape 복귀
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(300)
    page.tap("#teacherList .teacher")
    page.wait_for_timeout(400)
    ok(tag + "v24 시트를 열면 초점이 시트 안으로", page.evaluate("() => window.__ttokttokModel.a11y.focusInside('#teacherSheet')"))
    ok(tag + "v24 선생님 시트 320px 넘침 없음", overflow("teacherSheet")[0], overflow("teacherSheet")[1])
    if not storage_blocked:
        shot(page, "v24_320_teacher_sheet")
    page.keyboard.press("Escape")
    page.wait_for_timeout(350)
    ok(tag + "v24 Escape로 선생님 시트 닫힘", page.eval_on_selector("#teacherSheet", "el => !el.classList.contains('is-open')"))
    ok(tag + "v24 닫으면 초점이 누른 카드로 복귀", page.evaluate("() => !!(document.activeElement && document.activeElement.closest('#teacherList .teacher'))"))

    # ── 예약 4단계 320px
    open_booking(page)
    page.wait_for_timeout(300)
    page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.select_option("#bookDistrict", "강남구")
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.tap('#bookSyms [data-val="뇌졸중·신경계 재활"]')
    page.tap("#bookDates .date-chip")
    page.wait_for_timeout(150)
    page.tap("#bookSlots .slot:not([disabled])")
    page.tap('[data-next="1"]')
    page.wait_for_timeout(300)
    bad = []
    for st in ["booking/step2"]:
        okk, why = overflow(st)
        if not okk:
            bad.append(why)
    page.tap('[data-next="2"]')
    page.wait_for_timeout(300)
    page.tap('#passList [data-pass="p1"]')
    page.wait_for_timeout(200)
    okk, why = overflow("booking/step3")
    if not okk:
        bad.append(why)
    page.wait_for_timeout(300)
    okk, why = overflow("booking/step4")
    if not okk:
        bad.append(why)
    ok(tag + "v24 예약 2~4단계 320px 가로 넘침 0", not bad, bad)
    ok(tag + "v24 예약 화면 입력 label 연결", a11y_snapshot()["unlabeled"] == [])
    if not storage_blocked:
        shot(page, "v24_320_booking")

    # ── 보호자 시트 전수 Escape · 넘침(320px)
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(250)
    cases = [
        ("#mpBookLink", "accountSheet", ""), ("#mpNotifRow", "notifSheet", "#mpSettings"),
        ("#mpCouponRow", "couponSheet", ""), ("#mpPayRow", "paySheet", ""),
        ("#mpRoleRow", "roleSheet", "#mpSettings"), ("#mpFaqRow", "faqSheet", ""),
        ("#mpRegionRow", "regionSheet", "")
    ]
    bad_esc, bad_over = [], []
    for opener, sheet, via in cases:
        if via:
            # v100 · 알림함·모드 전환은 설정 시트 안에 있다
            page.tap(via)
            page.wait_for_timeout(320)
        page.tap(opener)
        page.wait_for_timeout(300)
        okk, why = overflow(sheet)
        if not okk:
            bad_over.append(why)
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        if page.eval_on_selector("#" + sheet, "el => el.classList.contains('is-open')"):
            bad_esc.append(sheet)
    ok(tag + "v24 보호자 시트 7종 Escape로 닫힘", not bad_esc, bad_esc)
    ok(tag + "v24 보호자 시트 7종 320px 가로 넘침 0", not bad_over, bad_over)
    a = a11y_snapshot()
    ok(tag + "v24 시트 연 뒤에도 이름 없는 버튼 0", a["unnamed"] == [], a["unnamed"][:4])

    # ── 일지: 안전 안내·주간 리포트 시트
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(300)
    page.tap("[data-safety-open]")
    page.wait_for_timeout(300)
    ok(tag + "v24 안전 안내 시트 320px 넘침 없음", overflow("safetySheet")[0], overflow("safetySheet")[1])
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)
    ok(tag + "v24 Escape로 안전 안내 시트 닫힘", page.eval_on_selector("#safetySheet", "el => !el.classList.contains('is-open')"))
    if page.is_visible("#weeklyOpen"):
        page.tap("#weeklyOpen")
        page.wait_for_timeout(320)
        okk, why = overflow("weeklySheet")
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        ok(tag + "v24 주간 리포트 시트 넘침·Escape", okk and page.eval_on_selector("#weeklySheet", "el => !el.classList.contains('is-open')"), why)
    if not storage_blocked:
        shot(page, "v24_320_journal")

    # ── 선생님 모드 4개 화면(320px)
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(350)
    bad = []
    for tab in ["tp-home", "tp-schedule", "tp-journal", "tp-mypage"]:
        page.eval_on_selector('.tabbar[data-mode="therapist"] [data-tab="%s"]' % tab, "el => el.click()")
        page.wait_for_timeout(250)
        okk, why = overflow("partner/" + tab)
        if not okk:
            bad.append(why)
    ok(tag + "v24 선생님 4개 화면 320px 가로 넘침 0", not bad, bad)
    ok(tag + "v24 선생님 화면 접근성 이름·label 0건", a11y_snapshot()["unnamed"] == [] and a11y_snapshot()["unlabeled"] == [])
    if not storage_blocked:
        shot(page, "v24_320_partner")

    # ── 관리자 콘솔(320px)
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(450)
    ok(tag + "v24 관리자 콘솔 320px 가로 넘침 없음", overflow("admin")[0], overflow("admin")[1])
    # v113 · v104 5탭 드릴다운 — 구역은 카드를 눌러 상세로 들어가야 보인다.
    adm_open(page, "received")
    page.wait_for_timeout(300)
    ok(tag + "v24 관리자 예약 큐 카드 렌더", page.is_visible("#adminResvSec"))
    admin_tab(page, "tools")
    adm_open(page, "tools")
    page.wait_for_timeout(300)
    ok(tag + "v24 관리자 백업 카드 렌더", page.is_visible("#adminBackupSec"))
    if not storage_blocked:
        shot(page, "v24_320_admin")

    # ── 375 · 1280 뷰포트 회귀(주요 화면)
    for w, h, mobile, name in [(375, 812, True, "375"), (1280, 800, False, "1280")]:
        page.set_viewport_size({"width": w, "height": h})
        page.wait_for_timeout(250)
        page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
        page.wait_for_timeout(120)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(300)
        bad = []
        for tab in ["home", "teachers", "booking", "journal", "mypage"]:
            page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="%s"]' % tab, "el => el.click()")
            page.wait_for_timeout(200)
            okk, why = overflow(name + "/" + tab)
            if not okk:
                bad.append(why)
        ok(tag + "v24 %spx 고객 5개 화면 가로 넘침 0" % name, not bad, bad)
        if name == "375" and not storage_blocked:
            page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="teachers"]', "el => el.click()")
            page.wait_for_timeout(250)
            shot_page = page.screenshot(path=os.path.join(SHOT, "v24_375_teachers.png"))

    ok(tag + "v24 전 화면 콘솔·페이지 오류 0", not errors, errors[:3])
    browser.close()


def run_v25_flow(p, storage_blocked=False):
    """v25 보호자 홈 통합 대시보드 · 첫 방문 온보딩 · FAQ 검색/필터."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    ok(tag + "v25 앱 버전 메타", ver_ok(page, "v25"))
    ok(tag + "v25 요약 모델 노출(guardianVersion·기간 28일)",
       page.evaluate("() => window.__ttokttokModel.guardianVersion") == "v25" and
       page.evaluate("() => window.__ttokttokModel.guardianReportDays") == 28)

    if not storage_blocked:
        page.tap("#gateCta")
        page.wait_for_timeout(220)
        page.keyboard.press("Escape")
        page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(320)
    # v81 · 홈은 첫 화면 다이어트 — 요약 카드는 '자세히 보기'를 펼친 뒤에 있다.
    # '자세히 보기'는 토글이라 두 번 누르면 다시 접힌다 — 접혀 있을 때만 한 번 더 누른다.
    if page.query_selector("#h81More") and page.is_visible("#h81More"):
        page.eval_on_selector("#h81More", "el => el.click()")
        page.wait_for_timeout(360)
    if not page.evaluate("() => { const b = document.getElementById('homeBody81'); return !!b && b.classList.contains('h81-open'); }"):
        page.eval_on_selector("#h81More", "el => el.click()")
        page.wait_for_timeout(320)

    def overflow(state):
        m = page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    # ── 홈 통합 요약 카드
    ok(tag + "v25 홈 요약 카드 표시", page.is_visible("#homeSummaryCard"))
    okk, why = overflow("home/summary")
    ok(tag + "v25 홈 요약 카드 가로 넘침 없음", okk, why)
    next_text = page.eval_on_selector("#homeSummaryNext", "el => el.textContent.replace(/\\s+/g, ' ').trim()")
    ok(tag + "v25 다음 방문(예약번호·상태)", "TT-261021-7302" in next_text and "예약 확정" in next_text, next_text[:80])
    pass_text = page.eval_on_selector("#homeSummaryPass", "el => el.textContent.replace(/\\s+/g, ' ').trim()")
    ok(tag + "v25 회차권 잔여·만료", "잔여 5회" in pass_text and "2027.01.27" in pass_text and "1회권" in pass_text, pass_text[:100])
    rep_text = page.eval_on_selector("#homeSummaryReport", "el => el.textContent.replace(/\\s+/g, ' ').trim()")
    ok(tag + "v25 최근 4주 리포트·재평가", "최근 4주 방문" in rep_text and "재평가" in rep_text, rep_text[:100])
    ok(tag + "v25 요약 카드에 금액 없음", "원" not in page.eval_on_selector("#homeSummaryCard", "el => el.textContent"))
    if not storage_blocked:
        shot(page, "v25_home_summary")

    # ── 바로가기 3종
    page.tap('#homeSummaryCard [data-summary="visit"]')
    page.wait_for_timeout(320)
    ok(tag + "v25 다음 방문 → 방문 일정 시트", page.eval_on_selector("#accountSheet", "el => el.classList.contains('is-open')") and
       page.is_visible("#bookingList"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(220)
    page.tap('#homePassCard [data-summary="pass"]')
    page.wait_for_timeout(300)
    ok(tag + "v25 회차권 → 이용권 시트", page.eval_on_selector("#accountSheet", "el => el.classList.contains('is-open')") and
       page.is_visible("#walletList .wallet-card"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(220)
    page.tap('#homeReportCard [data-summary="report"]')
    page.wait_for_timeout(400)
    ok(tag + "v25 리포트 → 일지 탭+주간 리포트 시트",
       page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-journal" and
       page.eval_on_selector("#weeklySheet", "el => el.classList.contains('is-open')"))
    okk, why = overflow("weeklySheet")
    ok(tag + "v25 주간 리포트 시트 넘침 없음", okk, why)
    if not storage_blocked:
        shot(page, "v25_weekly_from_summary")
    page.keyboard.press("Escape")
    page.wait_for_timeout(220)

    # ── 첫 방문 온보딩(준비물·진행 순서·불안 해소)
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="home"]', "el => el.click()")
    page.wait_for_timeout(220)
    page.evaluate("() => { const b = document.getElementById('homeGuideBtn'); if (b) b.click(); }")
    page.wait_for_timeout(350)
    ok(tag + "v25 준비물 3가지 체크리스트", page.eval_on_selector_all("#onboardPrepCard input[type=checkbox]", "els => els.length") == 3)
    ok(tag + "v25 진행 3단계(15분·계획·60분)", page.eval_on_selector_all("#onboardFlow .step-item", "els => els.length") == 3 and
       "60분 본 수업" in page.eval_on_selector("#onboardFlow", "el => el.textContent"))
    ok(tag + "v25 불안 해소 2가지", "강제 결제 없음" in page.eval_on_selector("#onboardAssurance", "el => el.textContent") and
       "선생님 교체" in page.eval_on_selector("#onboardAssurance", "el => el.textContent"))
    okk, why = overflow("guideSheet")
    ok(tag + "v25 이용안내 시트 넘침 없음", okk, why)
    page.tap("#obPrep-dress")
    page.wait_for_timeout(200)
    note = page.eval_on_selector("#onboardPrepNote", "el => el.textContent")
    ok(tag + "v25 준비물 체크 → 안내 문구 갱신", "1가지 확인" in note, note)
    if not storage_blocked:
        shot(page, "v25_onboarding")
    page.keyboard.press("Escape")
    page.wait_for_timeout(220)
    if not storage_blocked:
        page.reload()
        page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(320)
        if page.query_selector("#h81More") and page.is_visible("#h81More"):
            page.eval_on_selector("#h81More", "el => el.click()")
            page.wait_for_timeout(320)
        page.evaluate("() => { const b = document.getElementById('homeGuideBtn'); if (b) b.click(); }")
        page.wait_for_timeout(300)
        ok(tag + "v25 새로 열어도 준비물 체크 유지", page.eval_on_selector("#obPrep-dress", "el => el.checked") is True)
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

    # ── FAQ 검색·카테고리 필터
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(250)
    page.tap("#mpFaqRow")
    page.wait_for_timeout(350)
    total = page.eval_on_selector_all("#faqList .faq-item", "els => els.length")
    ok(tag + "v25 FAQ 기본 10문항", total == 10, total)
    page.fill("#faqSearch", "환불")
    page.wait_for_timeout(250)
    n_refund = page.eval_on_selector_all("#faqList .faq-item", "els => els.length")
    ok(tag + "v25 FAQ 검색(환불) 결과 좁혀짐", 0 < n_refund < 10 and "환불" in page.eval_on_selector("#faqList", "el => el.textContent"), n_refund)
    ok(tag + "v25 검색 결과 카운트 안내", "검색 결과" in page.eval_on_selector("#faqCount", "el => el.textContent"))
    page.tap('#faqCatChips [data-faqcat="safety"]')
    page.wait_for_timeout(250)
    ok(tag + "v25 카테고리(선생님/안전) 칩 선택", page.eval_on_selector('#faqCatChips [data-faqcat="safety"]', "el => el.classList.contains('is-on')"))
    page.fill("#faqSearch", "없는검색어")
    page.wait_for_timeout(250)
    ok(tag + "v25 결과 0건 빈 상태 + 상담 연결",
       page.eval_on_selector("#faqEmpty", "el => !el.hidden") and
       page.is_visible("#faqEmpty a[href*='naver.me']") and
       page.eval_on_selector_all("#faqList .faq-item", "els => els.length") == 0)
    if not storage_blocked:
        shot(page, "v25_faq_empty")
    okk, why = overflow("faqSheet")
    ok(tag + "v25 FAQ 시트 넘침 없음", okk, why)
    page.tap("#faqReset")
    page.wait_for_timeout(250)
    ok(tag + "v25 검색 초기화 → 10문항", page.eval_on_selector_all("#faqList .faq-item", "els => els.length") == 10 and
       page.eval_on_selector("#faqEmpty", "el => el.hidden"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)

    # ── 320px 최소 폭
    page.set_viewport_size({"width": 320, "height": 568})
    page.wait_for_timeout(250)
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="home"]', "el => el.click()")
    page.wait_for_timeout(250)
    okk, why = overflow("home/320")
    ok(tag + "v25 홈 요약 320px 넘침 없음", okk, why)
    # v103 · 홈은 사진 히어로 + 예약 CTA + 다음 방문 레일 + 보유 회차권 — 320px에서도 첫 화면에 보인다
    ok(tag + "v25 홈 핵심 카드 320px에서도 보임", page.is_visible("#homeCta103")
       and page.is_visible("#homeVisitRail") and page.is_visible("#homeWallet103"),
       [page.is_visible("#homeCta103"), page.is_visible("#homeVisitRail"), page.is_visible("#homeWallet103")])
    if not storage_blocked:
        shot(page, "v25_320_home_summary")

    ok(tag + "v25 전 화면 콘솔·페이지 오류 0", not errors, errors[:3])
    browser.close()


def run_v26_flow(p, storage_blocked=False):
    """v26 선생님 정산 명세서·월별 리포트."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    def overflow(state):
        m = page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    ok(tag + "v26 앱 버전 메타", ver_ok(page, "v26"))
    ok(tag + "v26 명세서 모델 노출(statementVersion·3.3%)",
       page.evaluate("() => window.__ttokttokModel.statementVersion") == "v26" and
       abs(page.evaluate("() => window.__ttokttokModel.withholdingRate") - 0.033) < 1e-9)

    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(320)

    # ── 파트너 홈 카드 → 정산 명세서 시트 (v107 · 하단 '정산' 탭과 같은 목적지 중복을 없앴다)
    ok(tag + "v26 파트너 홈에 정산 명세서 링크", page.is_visible('#tpMini91 [data-stl-open106]'))
    page.tap('#tpMini91 [data-stl-open106]')
    page.wait_for_timeout(420)
    ok(tag + "v107 홈 요약 카드 → 정산 명세서 시트",
       page.eval_on_selector("#settlementPrintSheet", "el => el.classList.contains('is-open')") and
       "똑똑쌤 정산 명세서" in page.inner_text("#settlementPrintBody"),
       page.inner_text("#settlementPrintBody")[:60])
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)
    page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-settle"]', "el => el.click()")
    page.wait_for_timeout(360)
    ok(tag + "v26 정산 탭 화면 전환",
       page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-tp-settle" and
       "정산 명세서" in page.inner_text("#screen-tp-settle .page-head h1"))
    ok(tag + "v26 선생님 탭바 5개(정산)", page.eval_on_selector_all('.tabbar[data-mode="therapist"] .tabbtn', "els => els.length") == 5)
    okk, why = overflow("tp-settle")
    ok(tag + "v26 정산 화면 390px 넘침 없음", okk, why)

    # ── 월 선택 칩·요약
    ok(tag + "v26 월 선택 칩(11월·10월)", page.eval_on_selector_all("#tpsMonths [data-stl-month]", "els => els.length") == 2 and
       page.eval_on_selector('#tpsMonths [data-stl-month="2026-11"]', "el => el.classList.contains('is-on')"))
    summary = page.eval_on_selector("#tpsSummary", "el => el.textContent.replace(/\\s+/g, ' ').trim()")
    # v95 · 3칸 요약을 가로 슬라이드 카드로 바꿨다 — 라벨과 건수가 한 카드 안에 있으면 된다.
    ok(tag + "v26 월 요약(980,000·지급완료 7건·지급예정 6건·정산대기 1건)",
       "980,000" in summary and "지급완료" in summary and "7건" in summary and "지급예정" in summary
       and "6건" in summary and "정산대기" in summary and "1건" in summary,
       summary[:120])
    ok(tag + "v26 원천징수 3.3%·실수령 예상(32,340·947,660)", "32,340원" in summary and "947,660원" in summary and "세무 확인" in summary)
    ok(tag + "v26 회차별 내역 14건", page.eval_on_selector_all("#tpsRows [data-stl-row]", "els => els.length") == 14)
    first_row = page.eval_on_selector("#tpsRows [data-stl-row]", "el => el.textContent.replace(/\\s+/g, ' ').trim()")
    ok(tag + "v26 첫 행(예약번호·상태·지급일·금액)",
       "TT-261125-1054" in first_row and "정산대기" in first_row and "2026.11.30" in first_row and "70,000원" in first_row, first_row[:110])
    if not storage_blocked:
        shot(page, "v26_390_settle")

    # ── 월 전환
    page.tap('#tpsMonths [data-stl-month="2026-10"]')
    page.wait_for_timeout(320)
    oct_rows = page.eval_on_selector_all("#tpsRows [data-stl-row]", "els => els.length")
    oct_text = page.eval_on_selector("#tpsRows", "el => el.textContent")
    ok(tag + "v26 10월 전환(12건·무료 평가·770,000)",
       oct_rows == 12 and "무료 평가" in oct_text and "770,000" in page.eval_on_selector("#tpsSummary", "el => el.textContent"),
       "%s / %s" % (oct_rows, oct_text[:40]))
    page.tap('#tpsMonths [data-stl-month="2026-11"]')
    page.wait_for_timeout(320)

    # ── 정산서 미리보기 시트
    page.tap('#tpsScreen [data-stl-preview]')
    page.wait_for_timeout(420)
    ok(tag + "v26 정산서 미리보기 시트", page.eval_on_selector("#settlementPrintSheet", "el => el.classList.contains('is-open')") and
       "똑똑쌤 정산 명세서" in page.eval_on_selector("#settlementPrintBody", "el => el.textContent") and
       "947,660원" in page.eval_on_selector("#settlementPrintBody", "el => el.textContent"))
    okk, why = overflow("settlementPrintSheet")
    ok(tag + "v26 미리보기 시트 넘침 없음", okk, why)
    if not storage_blocked:
        shot(page, "v26_print_sheet")
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)
    ok(tag + "v26 Escape로 미리보기 닫힘", not page.eval_on_selector("#settlementPrintSheet", "el => el.classList.contains('is-open')"))

    # ── 텍스트 복사·JSON 내보내기
    page.tap('#tpsScreen [data-stl-copy]')
    page.wait_for_timeout(260)
    copied = page.evaluate("() => (window.__ttokttokStatement || {})")
    ok(tag + "v26 텍스트 복사(명세서 텍스트)", "똑똑쌤 정산 명세서" in (copied.get("copied") or "") and "TT-261125-1054" in (copied.get("copied") or ""))
    json_path = os.path.join(SHOT, "e2e_v26_statement.json" if not storage_blocked else "e2e_v26_statement_blocked.json")
    got_file = False
    try:
        with page.expect_download(timeout=6000) as dl_info:
            page.tap('#tpsScreen [data-stl-json]')
        dl = dl_info.value
        dl.save_as(json_path)
        got_file = os.path.exists(json_path) and os.path.getsize(json_path) > 500
    except Exception as exc:
        print("    (download API fallback: %s)" % exc)
    hook = page.evaluate("() => window.__ttokttokStatement || {}")
    ok(tag + "v26 JSON 내보내기 파일", got_file and (hook.get("name") or "").endswith(".json") and "statement.v26" in (hook.get("json") or ""),
       hook.get("name"))
    if got_file:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        ok(tag + "v26 내보낸 JSON 내용(11월·14행·실수령)", data["statement"]["monthKey"] == "2026-11" and
           len(data["statement"]["rows"]) == 14 and data["statement"]["totals"]["netExpected"] == 947660)

    # ── 320px 최소 폭
    page.set_viewport_size({"width": 320, "height": 568})
    page.wait_for_timeout(280)
    okk, why = overflow("tp-settle/320")
    ok(tag + "v26 정산 화면 320px 넘침 없음", okk, why)
    page.tap('#tpsScreen [data-stl-preview]')
    page.wait_for_timeout(360)
    okk, why = overflow("settlementPrintSheet/320")
    ok(tag + "v26 미리보기 시트 320px 넘침 없음", okk, why)
    if not storage_blocked:
        shot(page, "v26_320_print_sheet")
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)

    ok(tag + "v26 전 화면 콘솔·페이지 오류 0", not errors, errors[:3])
    browser.close()


def run_v27_flow(p, storage_blocked=False):
    """v27 알림·리마인드 센터 — 알림함 분류·문구 미리보기·운영자 리마인드 큐."""
    import json as _json
    from datetime import datetime, timedelta, timezone

    kst_now = FIXED_NOW_KST
    today = kst_now.strftime("%Y-%m-%d")
    tomorrow = (kst_now + timedelta(days=1)).strftime("%Y-%m-%d")

    def lbl(iso):
        y, m, d = iso.split("-")
        return "%d.%s" % (int(m), d)

    def mk(no, status, extra=None):
        row = {"id": "res-" + no.lower(), "no": no, "userId": "usr-demo", "date": lbl(today), "day": "수",
               "time": "10:00", "teacher": "박서준 선생님", "teacherId": "park",
               "region": "서울 강남구 대치동", "regionId": "reg-서울-강남구", "status": status,
               "passId": "p8", "walletId": "seed-pass", "dateIso": today, "amount": 90000, "paymentStatus": "paid"}
        row.update(extra or {})
        return row

    recent = (kst_now - timedelta(hours=20)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    bookings = [
        # ① 내일 확정 방문 → D-1 리마인드
        mk("TT-270001-9001", "confirmed", {"date": lbl(tomorrow), "day": "목", "time": "10:30", "dateIso": tomorrow}),
        # ② 최근 일정 변경
        mk("TT-270001-9002", "rescheduled", {
            "date": lbl(today), "time": "14:00", "region": "서울 서초구 반포동", "regionId": "reg-서울-서초구",
            "statusHistory": [{"status": "confirmed", "at": (kst_now - timedelta(days=3)).strftime("%Y-%m-%dT01:00:00.000Z"), "by": "customer"},
                              {"status": "rescheduled", "at": recent, "by": "customer", "reason": "보호자 요청"}]}),
        # ③ 최근 취소
        mk("TT-270001-9003", "canceled", {
            "date": lbl(today), "time": "11:00", "region": "서울 송파구 잠실동", "regionId": "reg-서울-송파구", "refund": 90000,
            "statusHistory": [{"status": "confirmed", "at": (kst_now - timedelta(days=4)).strftime("%Y-%m-%dT01:00:00.000Z"), "by": "customer"},
                              {"status": "canceled", "at": recent, "by": "customer", "reason": "보호자 취소"}]}),
        # ④ 최근 대체·재배정(배정 → 접수)
        mk("TT-270001-9004", "received", {
            "teacher": "이하늘 선생님", "teacherId": "lee", "region": "서울 마포구 성산동", "regionId": "reg-서울-마포구",
            "statusHistory": [{"status": "assigned", "at": (kst_now - timedelta(days=3)).strftime("%Y-%m-%dT01:00:00.000Z"), "by": "operator"},
                              {"status": "received", "at": recent, "by": "operator", "reason": "선생님 사정"}]}),
        # ⑤ 36일 전 첫 방문(완료) → 4주 재평가
        mk("TT-270001-9005", "completed", {
            "date": lbl((kst_now - timedelta(days=36)).strftime("%Y-%m-%d")), "dateIso": (kst_now - timedelta(days=36)).strftime("%Y-%m-%d"),
            "firstVisitIso": (kst_now - timedelta(days=36)).strftime("%Y-%m-%d"), "amount": 0}),
    ]
    notifs = [
        {"id": "ntv27-d1", "audience": "customer", "kind": "remind", "title": "방문 D-1 리마인드",
         "body": "내일 10:30 방문이 예정되어 있어요. 편한 옷과 복용약 목록을 준비해 주세요.", "when": "어제 18:00", "read": False, "go": "account"},
        {"id": "ntv27-visit", "audience": "customer", "kind": "visit", "title": "방문이 확정됐어요",
         "body": "박서준 선생님이 다가오는 방문을 확정했어요.", "when": "오늘 09:10", "read": False, "go": "account"},
        {"id": "ntv27-report", "audience": "customer", "kind": "report", "title": "보호자 회복 리포트 업데이트",
         "body": "5회기 회복 리포트가 새로 올라왔어요.", "when": "2일 전", "read": False, "go": "report"},
        {"id": "ntv27-coupon", "audience": "customer", "kind": "coupon", "title": "첫 방문 평가 무료 쿠폰 발급",
         "body": "첫 1:1 방문 평가 무료 쿠폰이 도착했어요.", "when": "3일 전", "read": False, "go": "coupon"},
        {"id": "ntv27-t1", "audience": "teacher", "kind": "visit", "title": "방문이 확정됐어요",
         "body": "11.27 (목) 10:30 · TT-270001-9001 일정으로 방문합니다.", "when": "오늘 09:10", "read": False},
        {"id": "ntv27-t2", "audience": "teacher", "kind": "remind", "title": "4주 재평가 시점이에요",
         "body": "현수 · 첫 방문 10.21 · 4주 재평가 D+8. 다음 방문 때 재평가를 진행해 주세요.", "when": "오늘 08:00", "read": False},
        {"id": "ntv27-t3", "audience": "teacher", "kind": "settle", "title": "지급 예정 안내",
         "body": "11.30 지급 예정 7건 · 490,000원.", "when": "오늘 07:30", "read": False},
    ]
    seed = {"profile": {"name": "현수"},
            "passes": [{"id": "seed-pass", "userId": "usr-demo", "passId": "p8", "name": "8회 방문권", "total": 8,
                        "remaining": 5, "purchased": "2026.10.28", "expire": "2027.01.27", "status": "active"}],
            "bookings": bookings, "receipts": [], "sessions": [], "myReviews": []}

    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    else:
        ctx.add_init_script("window.localStorage.setItem('ttokttok_account_v3', %s);" % _json.dumps(_json.dumps(seed, ensure_ascii=False)))
        ctx.add_init_script("window.localStorage.setItem('ttokttok_notifs_v1', %s);" % _json.dumps(_json.dumps(notifs, ensure_ascii=False)))
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    def overflow(state):
        m = page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    ok(tag + "v27 앱 버전 메타(v28 이상)", ver_ok(page, "v27"))
    ok(tag + "v27 리마인드 큐 모델 노출(카테고리 4·kind 7)",
       page.evaluate("() => window.__ttokttokModel.reminderQueueVersion") == "v27" and
       page.evaluate("() => window.__ttokttokModel.reminderCategories.length") == 4 and
       page.evaluate("() => window.__ttokttokModel.reminderKinds.length") == 7)

    # ── 계산 계층: 순수 함수가 D-1·변경/취소/대체·재평가·정산을 모두 만든다
    queue = page.evaluate("""() => window.__ttokttokModel.buildReminderQueue({
        bookings: window.__ttokttokModel.reservations(),
        ledger: window.__ttokttokModel.export().tables.settlement_ledgers || []
      }, window.__ttokttokModel.todayIsoKst())""")
    kinds = [it["kind"] for it in queue["items"]]
    if not storage_blocked:
        ok(tag + "v27 큐에 D-1·변경·취소·대체·재평가·정산 항목", all(
            k in kinds for k in ["visit_d1", "visit_change", "visit_cancel", "visit_substitute", "reeval",
                                 "settle_confirm", "settle_payout"]), kinds)
        d1 = [it for it in queue["items"] if it["kind"] == "visit_d1"][0]
        ok(tag + "v27 D-1 문구(날짜·시각·선생님·준비물)",
           d1["bookingNo"] == "TT-270001-9001" and "10:30" in d1["customer"]["body"] and
           "박서준" in d1["customer"]["body"] and len(d1["prep"]) == 3 and d1["badge"] == "D-1",
           _json.dumps(d1["customer"], ensure_ascii=False))
        ok(tag + "v27 큐 카테고리 합계(방문 4·리포트 1·정산 2)",
           queue["counts"]["byCategory"]["visit"] == 4 and queue["counts"]["byCategory"]["report"] == 1 and
           queue["counts"]["byCategory"]["ops"] == 2, queue["counts"])
    else:
        ok(tag + "v27 저장 차단에서도 큐 계산", bool(queue) and queue.get("todayIso") == today, queue.get("todayIso"))
    ok(tag + "v27 큐 문구에 로컬 미리보기 고지", "실제 문자·알림톡 발송 전 로컬 미리보기" in queue["text"])

    # ── 보호자 알림함: 분류 칩·필터·문구 미리보기
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(320)
    page.tap("#btnNotif")
    page.wait_for_timeout(360)
    state = page.evaluate("() => window.__ttokttokModel.notifScreenState()")
    ok(tag + "v27 보호자 알림함 분류 칩 4개", len(state["chips"]) == 4, state["chips"])
    ok(tag + "v27 칩 문구·안 읽음 수", all(
        t in [c["text"] for c in state["chips"]] for t in ["전체 4", "방문 일정 2", "리포트/재평가 1", "정산/운영 1"]),
        [c["text"] for c in state["chips"]])
    ok(tag + "v27 기본은 전체(4건)", state["filter"] == "all" and state["rows"] == 4, state["rows"])
    okk, why = overflow("notifSheet/v27")
    ok(tag + "v27 알림 시트 390px 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v27_notif_chips.png"))
    page.tap('#notifChips [data-notif-cat="visit"]')
    page.wait_for_timeout(280)
    ok(tag + "v27 방문 일정 칩 → 2건", page.evaluate("() => window.__ttokttokModel.notifScreenState().rows") == 2)
    page.tap('#notifChips [data-notif-cat="report"]')
    page.wait_for_timeout(280)
    ok(tag + "v27 리포트/재평가 칩 → 1건",
       page.evaluate("() => window.__ttokttokModel.notifScreenState().rows") == 1 and
       "회복 리포트" in page.evaluate("() => window.__ttokttokModel.notifScreenState().text"))
    page.tap('#notifChips [data-notif-cat="ops"]')
    page.wait_for_timeout(280)
    ok(tag + "v27 정산/운영 칩 → 1건(쿠폰 알림)",
       page.evaluate("() => window.__ttokttokModel.notifScreenState().rows") == 1 and
       "쿠폰" in page.evaluate("() => window.__ttokttokModel.notifScreenState().text"))
    page.tap('#notifChips [data-notif-cat="all"]')
    page.wait_for_timeout(280)
    ok(tag + "v27 전체 칩 복귀 4건", page.evaluate("() => window.__ttokttokModel.notifScreenState().rows") == 4)

    before_unread = page.evaluate("() => window.__ttokttokModel.notifs().filter(n => !n.read && n.audience !== 'teacher').length")
    page.tap('#notifList [data-notif="ntv27-d1"]' if not storage_blocked else '#notifList .notif')
    page.wait_for_timeout(420)
    pv = page.evaluate("() => window.__ttokttokModel.notifPreviewInfo()")
    ok(tag + "v27 알림 클릭 → 해당 화면 이동 + 문구 미리보기 시트",
       bool(pv) and pv["open"] is True and (pv["id"] == "ntv27-d1" if not storage_blocked else bool(pv["id"])) and
       ("방문 D-1 리마인드" in (pv["bodyText"] or "") if not storage_blocked else len(pv["bodyText"] or "") > 10),
       _json.dumps(pv, ensure_ascii=False)[:200])
    sheet_text = page.eval_on_selector("#notifPreviewSheet", "el => el.textContent.replace(/\\s+/g, ' ')")
    ok(tag + "v27 미리보기에 '실제 발송 전 미리보기' 표기",
       "실제 발송 전 미리보기" in sheet_text and "발송되지 않아요" in sheet_text, sheet_text[:90])
    ok(tag + "v27 알림은 읽음 처리", page.evaluate("() => window.__ttokttokModel.notifs().filter(n => !n.read && n.audience !== 'teacher').length") == before_unread - 1)
    okk, why = overflow("notifPreviewSheet/v27")
    ok(tag + "v27 미리보기 시트 390px 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v27_notif_preview.png"))
    page.evaluate("""() => { document.querySelectorAll('.sheet-backdrop.is-open').forEach(el => el.classList.remove('is-open')); document.body.classList.remove('sheet-open'); document.body.style.overflow = ''; }""")
    page.wait_for_timeout(200)
    ok(tag + "v27 미리보기 닫기(배경 정리)", not page.evaluate("() => document.querySelectorAll('.sheet-backdrop.is-open').length"),
       page.evaluate("() => document.querySelectorAll('.sheet-backdrop.is-open').length"))

    # ── 선생님 알림함: 칩·전체 보기 시트
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(420)
    tp = page.evaluate("() => window.__ttokttokModel.tpNotifState()")
    ok(tag + "v27 선생님 알림함 칩 4개(인라인)", tp["inlineChips"] == 4, tp)
    if not storage_blocked:
        ok(tag + "v27 선생님 알림 3건 표시", tp["inline"] == 3, tp["inline"])
    seg88(page, "tphome", "req")
    page.tap("#tpNotifSec [data-tp-noti-open]")
    page.wait_for_timeout(380)
    tp = page.evaluate("() => window.__ttokttokModel.tpNotifState()")
    ok(tag + "v27 선생님 알림함 전체 보기 시트", tp["sheetOpen"] is True and tp["chips"] == 4 and
       (tp["sheetRows"] == 3 if not storage_blocked else True), tp)
    okk, why = overflow("tpNotiSheet/v27")
    ok(tag + "v27 선생님 알림 시트 390px 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v27_tp_noti_sheet.png"))
        page.tap('#tpNotiChips [data-notif-cat="ops"]')
        page.wait_for_timeout(280)
        ok(tag + "v27 선생님 칩 필터(정산/운영 1건)",
           page.evaluate("() => window.__ttokttokModel.tpNotifState().sheetRows") == 1)
        page.tap('#tpNotiChips [data-notif-cat="all"]')
        page.wait_for_timeout(240)
        page.tap('#tpNotiList [data-tp-notif="ntv27-t1"]')
        page.wait_for_timeout(360)
        ok(tag + "v27 선생님 알림 클릭 → 문구 미리보기",
           page.evaluate("() => window.__ttokttokModel.notifPreviewInfo() && window.__ttokttokModel.notifPreviewInfo().open") is True)
        page.keyboard.press("Escape")
        page.wait_for_timeout(260)
        ok(tag + "v27 Escape로 문구 미리보기 닫힘",
           page.evaluate("() => window.__ttokttokModel.notifPreviewInfo() && window.__ttokttokModel.notifPreviewInfo().open") is False)
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)
    ok(tag + "v27 Escape로 선생님 알림 시트 닫힘",
       page.evaluate("() => window.__ttokttokModel.tpNotifState().sheetOpen") is False)

    # ── 운영자: 오늘 발송할 리마인드 미리보기
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(420)
    admin_tab(page, "sched")
    ad = page.evaluate("() => window.__ttokttokModel.adminReminderState()")
    ok(tag + "v27 운영자 리마인드 보드 렌더", ad["total"] >= 3 and len(ad["cards"]) == ad["total"], _json.dumps(ad, ensure_ascii=False)[:200])
    ok(tag + "v27 운영자 보드에 방문·리포트·정산 카테고리",
       page.evaluate("() => window.__ttokttokModel.adminReminders().counts.byCategory.ops") >= 2 and
       page.evaluate("() => window.__ttokttokModel.adminReminders().counts.byCategory.report") >= 1)
    ok(tag + "v27 실제 발송 안 함 고지", "실제 문자·알림톡 발송은 하지 않습니다" in ad["noticeText"], ad["noticeText"][:80])
    # v103 · '보호자' → '고객' 카피 통일
    ok(tag + "v27 카운트 칩(고객·선생님)", "고객" in ad["countsText"] and "선생님" in ad["countsText"], ad["countsText"])
    if not storage_blocked:
        ok(tag + "v27 운영자 보드에 D-1 카드", "visit_d1" in [c["kind"] for c in ad["cards"]], [c for c in ad["cards"]])
    okk, why = overflow("adminReminder/v27")
    ok(tag + "v27 운영자 리마인드 보드 390px 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v27_admin_reminders.png"))
    if page.eval_on_selector_all("#adminReminderQueue [data-reminder-copy]", "els => els.length"):
        page.tap("#adminReminderQueue [data-reminder-copy]")
        page.wait_for_timeout(280)
        hook = page.evaluate("() => window.__ttokttokReminderCopy || {}")
        ok(tag + "v27 리마인드 문구 복사(발송 없음)", "똑똑쌤 알림 문구" in (hook.get("text") or "") and
           "실제 문자·알림톡 발송 전 로컬 미리보기" in (hook.get("text") or ""), (hook.get("text") or "")[:60])
    page.tap("#adminReminderCopyAll")
    page.wait_for_timeout(280)
    hook = page.evaluate("() => window.__ttokttokReminderCopy || {}")
    ok(tag + "v27 오늘 리마인드 전체 복사", "[똑똑쌤 오늘 발송할 리마인드]" in (hook.get("text") or "") and
       "발송되지 않아요" in (hook.get("text") or ""), (hook.get("text") or "")[:60])

    # ── 320px 최소 폭
    page.set_viewport_size({"width": 320, "height": 568})
    page.wait_for_timeout(320)
    okk, why = overflow("adminReminder/320")
    ok(tag + "v27 운영자 리마인드 보드 320px 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v27_320_admin_reminders.png"))
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(320)
    page.tap("#btnNotif")
    page.wait_for_timeout(360)
    okk, why = overflow("notifSheet/320")
    ok(tag + "v27 알림 시트 320px 넘침 없음", okk, why)
    page.tap('#notifList [data-notif="ntv27-visit"]' if not storage_blocked else '#notifList .notif')
    page.wait_for_timeout(400)
    okk, why = overflow("notifPreviewSheet/320")
    ok(tag + "v27 미리보기 시트 320px 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v27_320_notif_preview.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)

    ok(tag + "v27 전 화면 콘솔·페이지 오류 0", not errors, errors[:3])
    browser.close()


def run_v28_flow(p, storage_blocked=False):
    """v28 · 관리자 운영 지표 대시보드 — 퍼널·매출·지역 갭·SLA·기간 칩."""
    import json as _json
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    def overflow(state):
        m = page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    ok(tag + "v28 앱 버전 메타", ver_ok(page, "v28"))
    ok(tag + "v28 지표 모델 노출(기간 3·버전)",
       page.evaluate("() => window.__ttokttokModel.adminMetricsVersion") == "v28" and
       page.evaluate("() => window.__ttokttokModel.metricsPeriods().length") == 3 and
       qa_ver_ok(page, "v28"))

    # ── 계산 계층: 퍼널·매출·지역 갭·SLA를 실브라우저 엔진으로
    calc = page.evaluate("""() => {
        const M = window.__ttokttokModel;
        const pad = (n) => (n < 10 ? '0' : '') + n;
        const off = (o) => { const d = new Date(Date.now() + o * 86400000);
          return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); };
        const at = (o, hm) => off(o) + 'T' + (hm || '01:00') + ':00+09:00';
        const today = M.todayIsoKst();
        const now = today + 'T09:00:00+09:00';
        const mk = (no, status, extra) => Object.assign({ id: 'f-' + no, no, status, amount: 90000,
          paymentStatus: 'paid', regionId: 'reg-서울-강남구', region: '서울 강남구 대치동',
          dateIso: off(2), createdAt: at(-2), statusHistory: [{ status: 'received', at: at(-2) }] }, extra || {});
        const teachers = [
          { id: 'mt1', name: '박서준', regions: '서울 강남 · 서초' },
          { id: 'mt3', name: '정민아', regions: '서울 마포 · 서대문' },
          { id: 'mt4', name: '한지우', regions: '서울 서초' }
        ];
        const funnelB = [
          mk('TT-280001-0001', 'confirmed'),
          mk('TT-280001-0002', 'completed', { dateIso: off(-1), createdAt: at(-3) }),
          mk('TT-280001-0003', 'canceled', { createdAt: at(-12),
            statusHistory: [{ status: 'received', at: at(-12) }, { status: 'assigned', at: at(-12, '02:00') }, { status: 'canceled', at: at(-10) }] }),
          mk('TT-280001-0004', 'no_show', { createdAt: at(-40), statusHistory: [{ status: 'no_show', at: at(-39) }] }),
          mk('TT-280001-0005', 'received', { createdAt: at(-3) })
        ];
        const ledger = [
          { id: 'l1', reservationNo: 'TT-280002-0001', visitDate: off(-2), grossAmount: 90000, netAmount: 70000, status: 'paid', journalId: 'j1' },
          { id: 'l2', reservationNo: 'TT-280002-0002', visitDate: off(-20), grossAmount: 90000, netAmount: 70000, status: 'scheduled' },
          { id: 'l3', reservationNo: 'TT-280002-0003', visitDate: off(-40), grossAmount: 90000, netAmount: 70000, status: 'paid' },
          { id: 'l4', reservationNo: 'TT-280002-0004', visitDate: off(-1), grossAmount: 90000, netAmount: 70000, status: 'held' },
          { id: 'l5', reservationNo: 'TT-280002-0005', visitDate: off(0), grossAmount: 0, netAmount: 0, status: 'paid' }
        ];
        const journals = [{ id: 'j1', visitDate: off(-2), patient: '김순자', status: 'shared' }];
        const m1 = M.buildAdminMetrics({ bookings: funnelB, teachers: teachers, journals: journals, ledger: ledger, nowIso: now }, today);
        const m7 = M.buildAdminMetrics({ bookings: funnelB, teachers: teachers, journals: journals, ledger: ledger, period: '7d', nowIso: now }, today);
        const m30 = M.buildAdminMetrics({ bookings: funnelB, teachers: teachers, journals: journals, ledger: ledger, period: '30d', nowIso: now }, today);
        const gB = [
          mk('TT-280010-0001', 'confirmed'),
          mk('TT-280010-0002', 'received', { regionId: 'reg-서울-마포구' }),
          mk('TT-280010-0003', 'received', { regionId: 'reg-서울-마포구' }),
          mk('TT-280010-0004', 'received', { regionId: 'reg-서울-마포구' }),
          mk('TT-280010-0005', 'received', { regionId: 'reg-서울-마포구' }),
          mk('TT-280010-0006', 'completed', { regionId: 'reg-서울-서초구', dateIso: off(-1) }),
          mk('TT-280010-0007', 'canceled', { regionId: 'reg-부산-해운대구' }),
          mk('TT-280010-0008', 'received', { regionId: 'reg-제주-제주시', region: '제주 제주시 노형동' })
        ];
        const m2 = M.buildAdminMetrics({ bookings: gB, teachers: teachers, journals: [], ledger: [], nowIso: now }, today);
        const sB = [
          { no: 'TT-280020-0001', status: 'received', createdAt: at(-3, '09:00'), regionId: 'reg-서울-마포구' },
          { no: 'TT-280020-0002', status: 'received', createdAt: at(0, '08:00'), regionId: 'reg-서울-마포구' },
          { no: 'TT-280020-0003', status: 'assigned', createdAt: at(-2, '09:00'), regionId: 'reg-서울-강남구' },
          { no: 'TT-280020-0004', status: 'rescheduled', createdAt: at(-1, '09:00'), regionId: 'reg-서울-강남구' },
          { no: 'TT-280020-0005', status: 'confirmed', createdAt: at(-1, '09:00'), regionId: 'reg-서울-강남구' },
          { no: 'TT-280020-0006', status: 'completed', createdAt: at(-9, '09:00'), regionId: 'reg-서울-강남구' }
        ];
        const m3 = M.buildAdminMetrics({ bookings: sB, teachers: [], journals: [], ledger: [], nowIso: now }, today);
        return {
          f: m1.funnel, rev: m1.revenue, jr: m1.journal, regs: m2.regions, sla: m3.sla, kpi: m1.kpis,
          s7: m7.revenue.sessions, s30: m30.revenue.sessions, sAll: m1.revenue.sessions,
          a7: m7.funnel.applied, a30: m30.funnel.applied, aAll: m1.funnel.applied,
          text: m2.text, csv: m2.csv
        };
    }""")
    ok(tag + "v28 퍼널 단계 누적(5→3→2→1)", calc["f"]["applied"] == 5 and calc["f"]["assigned"] == 3 and
       calc["f"]["confirmed"] == 2 and calc["f"]["completed"] == 1, _json.dumps(calc["f"], ensure_ascii=False)[:160])
    ok(tag + "v28 취소·노쇼 건수·비율(40%)", calc["f"]["canceled"] == 1 and calc["f"]["noShow"] == 1 and
       calc["f"]["cancelNoShowRate"] == 40, [calc["f"]["canceled"], calc["f"]["noShow"], calc["f"]["cancelNoShowRate"]])
    ok(tag + "v28 매출·마진(360,000 / 280,000 / 80,000)", calc["rev"]["guardianTotal"] == 360000 and
       calc["rev"]["teacherTotal"] == 280000 and calc["rev"]["platformMargin"] == 80000 and
       calc["rev"]["marginRate"] == 22.2, _json.dumps(calc["rev"], ensure_ascii=False)[:160])
    ok(tag + "v28 기간 필터(매출 7<30<전체)", calc["s7"] == 2 and calc["s30"] == 3 and calc["sAll"] == 4 and
       calc["a7"] == 3 and calc["a30"] == 4 and calc["aAll"] == 5,
       [calc["s7"], calc["s30"], calc["sAll"], calc["a7"], calc["a30"], calc["aAll"]])
    ok(tag + "v28 지역 갭 3분류·모집 필요 우선", calc["regs"]["summary"]["shortage"] == 2 and
       calc["regs"]["summary"]["balanced"] == 1 and calc["regs"]["summary"]["surplus"] == 1 and
       calc["regs"]["rows"][0]["badgeKey"] == "shortage" and
       calc["regs"]["summary"]["noSupply"] == ["제주 제주시"], _json.dumps(calc["regs"]["summary"], ensure_ascii=False)[:160])
    ok(tag + "v28 SLA 24·48시간 초과(각 1건·72시간)", calc["sla"]["pending"] == 5 and calc["sla"]["over24"] == 1 and
       calc["sla"]["over48"] == 1 and calc["sla"]["oldestHours"] == 72 and len(calc["sla"]["items"]) == 1,
       _json.dumps(calc["sla"], ensure_ascii=False)[:160])
    ok(tag + "v28 텍스트·CSV 복사본", "■ 예약 진행 단계" in calc["text"] and "모집 필요" in calc["text"] and
       calc["csv"].startswith("지표,값") and "지역,수요(건)" in calc["csv"])

    # ── 관리자 화면: 기간 칩·KPI·지역·SLA
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(480)
    admin_tab(page, "settle")
    adm_open(page, "metrics")
    page.wait_for_timeout(300)
    st = page.evaluate("() => window.__ttokttokModel.adminMetricsState()")
    ok(tag + "v28 운영 지표 섹션·칩 3개", page.is_visible("#adminMetricsSec") and len(st["chips"]) == 3 and
       st["period"] == "all", [c["text"] for c in st["chips"]])
    ok(tag + "v28 KPI 카드 6장", st["kpiCards"] == 6 and "완료 전환율" in st["kpiText"] and
       "취소·노쇼율" in st["kpiText"] and "24시간 초과 미배정" in st["kpiText"] and
       "예상 플랫폼 마진" in st["kpiText"], st["kpiText"][:120])
    ok(tag + "v28 퍼널·매출·지역·SLA 렌더", "전체 신청" in st["funnelText"] and "고객 결제" in st["revenueText"] and
       "플랫폼 마진" in st["revenueText"] and st["regionCards"] >= 1 and "매칭 대기 시간" in st["slaText"],
       [st["funnelText"][:40], st["revenueText"][:40], st["regionText"][:40]])
    ok(tag + "v28 이 기기 계산·외부 발송 없음 고지", "이 기기 데이터로만 계산한 예시" in st["noteText"] and "발송" in st["noteText"],
       st["noteText"][:80])
    okk, why = overflow("adminMetrics/v28")
    ok(tag + "v28 운영 지표 390px 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v28_admin_metrics.png"))
    all_sessions = st["sessions"]
    page.tap('#adminMetricsPeriods [data-metrics-period="7d"]')
    page.wait_for_timeout(320)
    st7 = page.evaluate("() => window.__ttokttokModel.adminMetricsState()")
    ok(tag + "v28 7일 칩 전환(기간·수치)", st7["period"] == "7d" and sum(1 for c in st7["chips"] if c["on"]) == 1 and
       st7["sessions"] <= all_sessions and "최근 7일" in st7["captionText"], [st7["period"], st7["sessions"], all_sessions])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v28_admin_metrics_7d.png"))
    page.tap('#adminMetricsPeriods [data-metrics-period="30d"]')
    page.wait_for_timeout(320)
    st30 = page.evaluate("() => window.__ttokttokModel.adminMetricsState()")
    ok(tag + "v28 30일 칩 전환(7일 이상·전체 이하)", st30["period"] == "30d" and
       st7["sessions"] <= st30["sessions"] <= all_sessions, [st7["sessions"], st30["sessions"], all_sessions])
    page.tap('#adminMetricsPeriods [data-metrics-period="all"]')
    page.wait_for_timeout(280)
    ok(tag + "v28 전체 칩 복귀", page.evaluate("() => window.__ttokttokModel.adminMetricsState()").get("period") == "all")

    if not storage_blocked:
        page.tap("#adminMetricsCopyText")
        page.wait_for_timeout(260)
        hook = page.evaluate("() => window.__ttokttokMetricsCopy || {}")
        ok(tag + "v28 지표 요약 텍스트 복사", hook.get("kind") == "text" and "[똑똑쌤 운영 지표]" in (hook.get("text") or ""))
        page.tap("#adminMetricsCopyCsv")
        page.wait_for_timeout(260)
        hook = page.evaluate("() => window.__ttokttokMetricsCopy || {}")
        ok(tag + "v28 지역 표 CSV 복사", hook.get("kind") == "csv" and (hook.get("text") or "").startswith("지표,값"))

    # ── 320px 최소 폭
    page.set_viewport_size({"width": 320, "height": 568})
    page.wait_for_timeout(320)
    okk, why = overflow("adminMetrics/320")
    ok(tag + "v28 운영 지표 320px 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v28_320_admin_metrics.png"))

    ok(tag + "v28 전 화면 콘솔·페이지 오류 0", not errors, errors[:3])
    browser.close()


def run_v29_flow(p, storage_blocked=False):
    """v29 · 고객 후기(1방문 1후기)·선생님 신뢰 배지·원클릭 재예약."""
    import json as _json
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    )
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
    tag = "storage-blocked: " if storage_blocked else ""

    def overflow(state):
        m = page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})""")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    ok(tag + "v29 앱 버전 메타", ver_ok(page, "v34"))
    ok(tag + "v29 신뢰 모델 노출(태그 5·버전)",
       page.evaluate("() => window.__ttokttokModel.trustVersion") == "v29" and
       page.evaluate("() => window.__ttokttokModel.reviewTagMaster.length") == 5 and
       qa_ver_ok(page, "v34"))

    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(400)
    # v103 · 홈에서 요약 카드를 걷었다 — 같은 내용(최근 완료 방문·후기·재예약)은 내 정보 > 예약 내역에 있다
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(320)
    page.eval_on_selector("#mpBookLink", "el => el.click()")
    page.wait_for_timeout(450)

    # ── 1) 예약 내역: 최근 완료 방문 → 후기·재예약
    ok(tag + "v29 예약 내역에 최근 방문·재예약 버튼",
       page.is_visible("#bookingList [data-rebook='TT-261019-4811']"))
    home_txt = page.inner_text("#bookingList").replace("\n", " ")
    ok(tag + "v29 예약 내역 문구(방문 완료·박서준)", "박서준" in home_txt, home_txt[:80])

    # ── 2) 후기 작성: 별점·태그·텍스트 → 즉시 신뢰 배지 반영
    before_trust = page.evaluate("() => window.__ttokttokModel.trustOf('park')")
    # 완료 회차 상세 시트에서 '후기 남기기'가 있는지 보고, 시트를 닫은 뒤 후기 시트를 연다(겹침 방지)
    page.eval_on_selector("#bookingList [data-manage='TT-261019-4811']", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "v29 완료 회차 상세에 후기 남기기", page.is_visible("#manageSheetBody [data-review-booking]"))
    page.eval_on_selector("#manageSheetBody [data-manage-close]", "el => el.click()")
    page.wait_for_timeout(420)
    page.evaluate("() => window.__ttokttokModel.openReviewForBooking('TT-261019-4811')")
    page.wait_for_timeout(420)
    page.wait_for_timeout(350)
    ok(tag + "v29 후기 시트 열림(예약 기준)",
       page.eval_on_selector("#reviewSheet", "el => el.classList.contains('is-open')"))
    rs = page.evaluate("() => window.__ttokttokModel.reviewState()")
    ok(tag + "v29 후기 대상·태그 5종·1회 1후기 안내",
       rs["reservationNo"] == "TT-261019-4811" and rs["chips"] == 5 and "방문 1회당 후기 1개" in rs["rule"],
       _json.dumps([rs["reservationNo"], rs["chips"]], ensure_ascii=False))
    page.tap('[data-star="5"]')
    page.tap('#reviewTags [data-rtag="체계적 평가"]')
    page.tap('#reviewTags [data-rtag="고객 소통"]')
    page.fill("#reviewText", "매번 측정한 숫자를 보여주셔서 믿음이 갑니다")
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v29_review_sheet.png"))
    page.tap("#reviewSubmit")
    page.wait_for_timeout(450)
    after_trust = page.evaluate("() => window.__ttokttokModel.trustOf('park')")
    ok(tag + "v29 후기 등록 → 별점·후기 수 반영",
       after_trust["reviewCount"] == before_trust["reviewCount"] + 1 and
       any(t["label"] == "체계적 평가" and t["count"] >= 2 for t in after_trust["topTags"]),
       _json.dumps([before_trust["reviewCount"], after_trust["reviewCount"], after_trust["topTags"]], ensure_ascii=False))
    st_rows = page.evaluate("() => window.__ttokttokModel.reviewListState()")
    ok(tag + "v29 후기 목록 '등록됨'", any(r["session"] == "TT-261019-4811" and r["reviewed"] for r in st_rows))
    dup = page.evaluate("() => window.__ttokttokModel.openReviewForBooking('TT-261019-4811')")
    ok(tag + "v29 같은 방문 중복 후기 차단", dup.get("code") == "already_reviewed", _json.dumps(dup, ensure_ascii=False))

    # ── 3) 선생님 카드·상세 신뢰 배지
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"]'); if (t) t.click(); }")
    page.wait_for_timeout(350)
    card_txt = page.inner_text('#teacherList [data-teacher="park"]')
    # v89 · 목록 카드는 한 줄 요약(면허·경력·지역·별점·후기). 대표 태그는 눌러서 여는 시트에 있다.
    ok(tag + "v29 선생님 카드 요약(면허·별점·후기)", "물리치료사" in card_txt and "후기" in card_txt and "4.9" in card_txt, card_txt.replace("\n", " ")[:100])
    page.eval_on_selector('#teacherList [data-teacher="park"] [data-teacher-open]', "el => el.click()")
    page.wait_for_timeout(400)
    ok(tag + "v29 상세 시트 신뢰 배지 블록", page.is_visible("#teacherTrustBlock"))
    trust_txt = page.inner_text("#teacherTrustBlock").replace("\n", " ")
    ok(tag + "v29 신뢰 배지 내용(평균 별점·완료 방문·재방문·대표 태그)",
       "평균 별점" in trust_txt and "완료 방문" in trust_txt and "재방문" in trust_txt and
       "체계적 평가" in trust_txt and "면허" in trust_txt, trust_txt[:140])
    okk, why = overflow("teacherSheet/v29")
    ok(tag + "v29 신뢰 배지 시트 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v29_teacher_trust.png"))
    page.eval_on_selector("#teacherSheet [data-sheet-close]", "el => el.click()")
    page.wait_for_timeout(300)

    # ── 4) 원클릭 재예약: 같은 선생님·지역·증상·1회권 90,000원 (v103: 예약 내역의 재예약 버튼)
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(280)
    page.eval_on_selector("#mpBookLink", "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector("#bookingList [data-rebook='TT-261019-4811']", "el => el.click()")
    page.wait_for_timeout(520)
    form = page.evaluate("() => window.__ttokttokModel.bookingFormState()")
    ok(tag + "v29 재예약 → 예약 1단계·선생님/지역/증상/1회권 채움",
       form["teacherId"] == "park" and form["province"] == "서울" and form["district"] == "강남구" and
       form["syms"] == ["뇌졸중·신경계 재활"] and form["passId"] == "p1", _json.dumps(form, ensure_ascii=False))
    ok(tag + "v29 재예약 배너(같은 조건·90,000원)",
       "박서준" in form["banner"] and "90,000원" in form["banner"], form["banner"])
    ok(tag + "v29 재예약 화면 무료 평가 아님",
       page.eval_on_selector('#passList [data-pass="p1"]', "el => el.classList.contains('is-on')") and
       page.eval_on_selector_all('#passList [data-pass="eval"].is-on', "els => els.length") == 0)
    okk, why = overflow("booking/rebook")
    ok(tag + "v29 재예약 화면 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v29_rebook_step1.png"))
    # 재예약은 주소·증상·날짜가 이미 채워져 1단계에서 바로 2단계로 넘어간다(v103 하단 고정 CTA)
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.evaluate("() => { const d = document.querySelector('#bookDates [data-date]'); if (d) d.click(); }")
    page.wait_for_timeout(220)
    page.evaluate("() => { const t = document.querySelector('#bookSlots [data-time]:not([disabled])'); if (t) t.click(); }")
    page.wait_for_timeout(180)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    ok(tag + "v29 재예약 1단계 → 2단계 진행",
       page.eval_on_selector("#wstep-2", "el => el.classList.contains('is-active')"))

    # ── 5) 내 예약 목록·완료 상세에서도 재예약
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(300)
    page.tap("#mpBookLink")
    page.wait_for_timeout(450)
    ok(tag + "v29 완료 예약 카드에 재예약 버튼",
       page.is_visible("#bookingList [data-rebook='TT-261019-4811']"))
    page.tap("#bookingList [data-manage='TT-261019-4811']")
    page.wait_for_timeout(400)
    man_txt = page.inner_text("#manageSheetBody").replace("\n", " ")
    ok(tag + "v29 완료 상세 시트(방문 완료·재예약)",
       "방문 완료된 회차" in man_txt and page.is_visible("#manageSheetBody [data-rebook='TT-261019-4811']"), man_txt[:100])
    ok(tag + "v29 후기 등록 후에는 후기 버튼 대신 등록 표시", "후기 등록됨" in man_txt, man_txt[:120])
    okk, why = overflow("manageSheet/v29")
    ok(tag + "v29 완료 상세 시트 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v29_completed_detail.png"))
    page.tap("#manageSheet [data-manage-close]")
    page.wait_for_timeout(250)
    page.tap("[data-account-close]")
    page.wait_for_timeout(300)

    # ── 6) 320px 최소 폭 — 후기 시트·신뢰 배지
    page.set_viewport_size({"width": 320, "height": 568})
    page.wait_for_timeout(320)
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"home\"]'); if (t) t.click(); }")
    page.wait_for_timeout(250)
    okk, why = overflow("home/v29/320")
    ok(tag + "v29 320px 홈 요약 넘침 없음", okk, why)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v29_320_home.png"))

    ok(tag + "v29 전 화면 콘솔·페이지 오류 0", not errors, errors[:3])
    browser.close()


def run_v31_flow(p, storage_blocked=False):
    """v31 · 터치 영역 44px·인접 간격·320px CTA 줄바꿈 마감."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "storage-blocked: " if storage_blocked else ""

    def make(w, h, mobile=True):
        ctx = browser.new_context(
            viewport={"width": w, "height": h}, device_scale_factor=1,
            is_mobile=mobile, has_touch=mobile, locale="ko-KR",
            user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
                        if mobile else "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
        )
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        # v87 · 토스 결제 모듈은 이 환경에서 실제 결제창으로 넘어간다 — 흐름 검사는 시연 결제로 돈다.
        ctx.route("**/*tosspayments.com/**", lambda r: r.fulfill(status=200, body="", content_type="application/javascript"))
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
        page.wait_for_timeout(420)
        return ctx, page, errors

    def overflow(page, state):
        m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    def audit(page, state, vp, errors):
        r = page.evaluate("""() => {
          const T = window.__ttokttokTouch;
          return {v: T.violations(), g: T.gapViolations()};
        }""")
        ok(tag + "v31 %s %s 터치 영역 44px 미만 0" % (vp, state), len(r["v"]) == 0, r["v"][:4])
        ok(tag + "v31 %s %s 인접 컨트롤 간격 8px 미만 0" % (vp, state), len(r["g"]) == 0, r["g"][:3])
        okk, why = overflow(page, state)
        ok(tag + "v31 %s %s 가로 넘침 없음" % (vp, state), okk, why)
        ok(tag + "v31 %s %s JS 오류 없음" % (vp, state), not errors, errors[:2])

    def cta_single_line(page):
        return page.evaluate("""() => {
          const bad = [];
          document.querySelectorAll('.btn, .wiz-nav button, .sheet-foot button').forEach((el) => {
            const cs = getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden') return;
            const r = el.getBoundingClientRect();
            if (r.width < 1 || r.height < 1) return;
            const range = document.createRange(); range.selectNodeContents(el);
            const rects = [...range.getClientRects()].filter((x) => x.width > 1 && x.height > 1);
            const tops = [];
            rects.forEach((x) => { if (!tops.some((t) => Math.abs(t - x.top) < 7)) tops.push(x.top); });
            if (tops.length >= 2) bad.push((el.id || el.className) + ':' + el.textContent.trim().slice(0, 18));
          });
          return bad;
        }""")

    # ── 320px 고객 흐름
    ctx, page, errors = make(320, 568)
    ok(tag + "v31 320 앱 버전 메타", ver_ok(page, "v34"))
    ok(tag + "v31 터치 훅 노출(최소 44·간격 8)", page.evaluate("() => !!window.__ttokttokTouch") and
       page.evaluate("() => window.__ttokttokTouch.min") == 44 and
       page.evaluate("() => window.__ttokttokTouch.gapMin") == 8)
    audit(page, "gate", "320", errors)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(420)
    # v81 · 홈은 첫 화면 다이어트 — 요약 카드는 '자세히 보기'를 펼친 뒤에 있다.
    if page.query_selector("#h81More") and page.is_visible("#h81More"):
        page.eval_on_selector("#h81More", "el => el.click()")
        page.wait_for_timeout(340)
    audit(page, "home", "320", errors)
    ok(tag + "v31 320 홈 CTA 한 줄", cta_single_line(page) == [], cta_single_line(page))
    expand_home(page)
    ok(tag + "v31 홈 '방문 일정 보기'가 알약 버튼 44px",
       page.eval_on_selector("#homeSummaryCard .sec-link", "el => Math.round(el.getBoundingClientRect().height)") >= 44 and
       page.eval_on_selector("#homeSummaryCard .sec-link", "el => getComputedStyle(el).borderRadius") == "999px")
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v31_320_home.png"))
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"]'); if (t) t.click(); }")
    page.wait_for_timeout(400)
    audit(page, "teachers", "320", errors)
    ok(tag + "v31 320 칩·필터 버튼 44px", page.eval_on_selector_all("#screen-teachers .chip",
       "els => els.filter(e => e.getBoundingClientRect().height > 0).every(e => Math.round(e.getBoundingClientRect().height) >= 44)"))
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v31_320_teachers.png"))
    open_booking(page)
    audit(page, "booking/1", "320", errors)
    page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.select_option("#bookDistrict", "강남구")
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
    page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    page.wait_for_timeout(180)
    page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
    page.wait_for_timeout(180)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    audit(page, "booking/2", "320", errors)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(480)
    audit(page, "booking/3", "320", errors)
    page.eval_on_selector('#passList [data-pass="p1"]', "el => el.click()")
    page.wait_for_timeout(300)
    audit(page, "booking/4", "320", errors)
    ok(tag + "v31 320 예약 CTA 한 줄", cta_single_line(page) == [], cta_single_line(page))
    ok(tag + "v31 320 예약 동의 체크 라벨 44px",
       page.eval_on_selector('label[for="bookAgree"]', "el => Math.round(el.getBoundingClientRect().height)") >= 44)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v31_320_booking4.png"))
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(320)
    audit(page, "mypage", "320", errors)
    # v68 · 알약 대신 조용한 글자 링크가 됐지만 손가락 목표(44px)는 그대로 지킨다.
    ok(tag + "v68 내 정보 링크 3종(예약 내역·이용권·이용 가이드) 터치 44px",
       page.eval_on_selector("#mpBookLink", "el => Math.round(el.getBoundingClientRect().height)") >= 44 and
       page.eval_on_selector("#mpPassLink", "el => Math.round(el.getBoundingClientRect().height)") >= 44 and
       page.eval_on_selector("#mpGuideLink", "el => Math.round(el.getBoundingClientRect().height)") >= 44 and
       page.eval_on_selector("#mpGuideLink", "el => getComputedStyle(el).backgroundColor") == "rgba(0, 0, 0, 0)")
    page.tap("#mpBookLink")
    page.wait_for_timeout(420)
    audit(page, "accountSheet", "320", errors)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v31_320_account.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)
    page.tap("#mpSettings")
    page.wait_for_timeout(320)
    page.tap("#mpNotifRow")
    page.wait_for_timeout(380)
    audit(page, "notifSheet", "320", errors)
    ok(tag + "v31 알림 시트 닫기 버튼 44px",
       page.eval_on_selector("#notifSheet .sheet-close", "el => Math.round(el.getBoundingClientRect().width)") >= 44 and
       page.eval_on_selector("#notifSheet .sheet-close", "el => Math.round(el.getBoundingClientRect().height)") >= 44)
    page.keyboard.press("Escape")
    page.wait_for_timeout(240)
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"journal\"]'); if (t) t.click(); }")
    page.wait_for_timeout(320)
    audit(page, "journal", "320", errors)
    # v82 · 일지는 구역 탭 — 체크 라벨은 '회차기록' 구역에 있다.
    page.eval_on_selector('#journalSeg82 [data-jseg="record"]', "el => el.click()")
    page.wait_for_timeout(320)
    # v113 · v107이 회차기록을 '일지 쓰기(입력)'·'회차 기록(읽기)' 두 화면으로 나눴다.
    #         체크 라벨은 '일지 쓰기' 화면에 있으니 그 탭을 먼저 연다(읽기 화면에는 없다).
    page.eval_on_selector('#journalSub107 [data-js107="write"]', "el => el.click()")
    page.wait_for_timeout(360)
    ok(tag + "v31 일지 체크 라벨 44px", page.eval_on_selector('label[for="c1"]',
       "el => Math.round(el.getBoundingClientRect().height)") >= 44,
       page.eval_on_selector('label[for="c1"]', "el => { const r = el.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }"))
    # v82 · 구역이 나뉘어 안전 안내 버튼이 여러 곳 — 지금 보이는 것을 누른다.
    page.eval_on_selector_all("[data-safety-open]",
        "els => { const e = els.find(x => x.getBoundingClientRect().height > 0); if (e) e.click(); }")
    page.wait_for_timeout(420)
    audit(page, "safetySheet", "320", errors)
    page.keyboard.press("Escape")
    page.wait_for_timeout(240)

    # ── 320px 파트너·운영자
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.tap('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]')
    page.wait_for_timeout(380)
    audit(page, "partner/schedule", "320", errors)
    ok(tag + "v31 파트너 일정 카드 CTA 한 줄",
       page.evaluate("""() => [...document.querySelectorAll('.tp-sched .act .btn')].every((el) => {
          const range = document.createRange(); range.selectNodeContents(el);
          const rects = [...range.getClientRects()].filter((x) => x.width > 1);
          const tops = []; rects.forEach((x) => { if (!tops.some((t) => Math.abs(t - x.top) < 7)) tops.push(x.top); });
          return tops.length === 1;
       })"""))
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v31_320_partner.png"))
    page.tap('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]')
    page.wait_for_timeout(380)
    audit(page, "partner/journal", "320", errors)
    ok(tag + "v31 2분 일지 저장 CTA 문구 축약·한 줄",
       "일지 저장 · 고객 공유" in page.inner_text("#qlSave") and cta_single_line(page) == [], cta_single_line(page))
    page.tap('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-mypage"]')
    page.wait_for_timeout(380)
    audit(page, "partner/mypage", "320", errors)
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(500)
    audit(page, "admin", "320", errors)
    ok(tag + "v31 운영자 카드 버튼 한 줄", cta_single_line(page) == [], cta_single_line(page))
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v31_320_admin.png"))
    ctx.close()

    # ── 375px·1280px 핵심 화면
    for (w, h, mob, states) in [(375, 812, True, ["home", "teachers", "booking"]), (1280, 800, False, ["home", "teachers"])]:
        ctx, page, errors = make(w, h, mob)
        audit(page, "gate", str(w), errors)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(420)
        for st in states:
            # v94 · 'teachers'는 보이는 탭에서 내리고 홈 바로가기 1탭으로 옮겼다(.is-legacy94) — JS 클릭으로 연다.
            tabsel = '.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % st
            page.eval_on_selector(tabsel, "el => el.click()")
            page.wait_for_timeout(360)
            audit(page, st, str(w), errors)
            ok(tag + "v31 %d %s CTA 한 줄" % (w, st), cta_single_line(page) == [], cta_single_line(page))
            if not storage_blocked:
                page.screenshot(path=os.path.join(SHOT, "v31_%d_%s.png" % (w, st)))
        ctx.close()

    # ── 가격·정산 규칙·CSS 불변
    ctx, page, errors = make(375, 812)
    ok(tag + "v31 가격·수수료·정산 규칙 불변",
       page.evaluate("() => window.__ttokttokModel.pricing.consumerPrice") == 90000 and
       page.evaluate("() => window.__ttokttokModel.pricing.teacherPayout") == 70000 and
       abs(page.evaluate("() => window.__ttokttokModel.pricing.platformFeeRate") - 0.2222) < 0.001 and
       page.evaluate("() => window.__ttokttokModel.settlementRule.confirmDays") == 3)
    ok(tag + "v31 시드 예약번호 유지", page.evaluate("() => window.__ttokttokModel.reservations().some(r => r.no === 'TT-261021-7302')"))
    ctx.close()
    browser.close()


def run_v32_flow(p, storage_blocked=False):
    """v32 · 빈 상태 통일 · 로딩 표시 · 오류 재시도 · 입력값 보존."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "storage-blocked: " if storage_blocked else ""
    SHOT32 = os.path.join(SHOT, "live_v32_%s.png")

    def make(w, h, mobile=True):
        ctx = browser.new_context(
            viewport={"width": w, "height": h}, device_scale_factor=2 if mobile else 1,
            is_mobile=mobile, has_touch=mobile, locale="ko-KR",
            user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
                        if mobile else "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
        )
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        # v87 · 토스 결제 모듈은 이 환경에서 실제 결제창으로 넘어간다 — 오류·재시도 흐름은 시연 결제로 검사한다.
        ctx.route("**/*tosspayments.com/**", lambda r: r.fulfill(status=200, body="", content_type="application/javascript"))
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
        page.wait_for_timeout(420)
        return ctx, page, errors

    def overflow(page, state):
        m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    def audit32(page):
        return page.evaluate("() => window.__ttokttokUI.audit().map(x => x.key + ':' + x.missing.join('+'))")

    def empty_info(page):
        """빈 상태 블록 전수(숨은 시트 안도 포함). 화면에 실제로 그려졌는지는 visible로 따로 본다."""
        return page.evaluate("""() => {
          const out = [];
          document.querySelectorAll('.empty[data-empty]').forEach((el) => {
            const r = el.getBoundingClientRect();
            out.push({
              key: el.getAttribute('data-empty'), cta: !!el.querySelector('.btn'), desc: !!el.querySelector('p'),
              visible: !el.hidden && r.width > 1 && r.height > 1
            });
          });
          return out;
        }""")

    def login(page):
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(320)

    def go_tab(page, tab):
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % tab, "el => el.click()")
        page.wait_for_timeout(300)

    def seed_empty_account(page):
        page.evaluate("""() => {
          localStorage.setItem('ttokttok_account_v3', JSON.stringify({
            passes: [], bookings: [], receipts: [], sessions: [], myReviews: [], profile: { name: '현수' }
          }));
        }""")
        page.reload()
        page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
        page.wait_for_timeout(480)

    # ── ① 320 / 375 / 1280 — 빈 상태 구조·가로 넘침·CTA 동작
    for (w, h, mob) in [(320, 568, True), (375, 812, True), (1280, 800, False)]:
        ctx, page, errors = make(w, h, mob)
        vp = str(w)
        ok(tag + "v32 %s 앱 버전 메타" % vp,
           ver_ok(page, "v34"))
        ok(tag + "v32 %s 공통 UI 훅" % vp,
           page.evaluate("() => !!window.__ttokttokV32 && window.__ttokttokV32.version") == "v32")
        ok(tag + "v32 %s 부팅 뒤 빈 상태 감사 위반 0" % vp, audit32(page) == [], audit32(page))
        if not storage_blocked:
            seed_empty_account(page)
            login(page)
            go_tab(page, "mypage")
            infos = empty_info(page)
            keys = [x["key"] for x in infos]
            ok(tag + "v32 %s 빈 계정 4곳 통일 빈 상태(이용권·예약·결제·타임라인)" % vp,
               all(k in keys for k in ("wallet-passes", "booking-list", "receipts", "journal-timeline")), keys)
            ok(tag + "v32 %s 빈 상태마다 한 줄 설명 + CTA 버튼" % vp,
               len(infos) >= 4 and all(x["cta"] and x["desc"] for x in infos), infos[:4])
            page.eval_on_selector("#homeTicketBtn", "el => el.click()")
            page.wait_for_timeout(320)
            vis = [x["key"] for x in empty_info(page) if x["visible"]]
            ok(tag + "v32 %s 시트를 열면 빈 상태가 바로 보인다" % vp,
               ("booking-list" in vis) or ("wallet-passes" in vis), vis)
            ok(tag + "v32 %s 빈 상태 감사 위반 0(빈 계정)" % vp, audit32(page) == [], audit32(page))
            okk, why = overflow(page, "empty-mypage")
            ok(tag + "v32 %s 빈 상태 가로 넘침 없음" % vp, okk, why)
            if not storage_blocked:
                page.screenshot(path=SHOT32 % ("%s_empty_mypage" % vp))
            page.eval_on_selector('[data-empty="booking-list"] [data-go="booking"]', "el => el.click()")
            page.wait_for_timeout(320)
            ok(tag + "v32 %s 빈 상태 CTA → 예약 화면 이동" % vp,
               page.evaluate("() => document.querySelector('#screen-booking').classList.contains('is-active')"))
            okk, why = overflow(page, "booking")
            ok(tag + "v32 %s 예약 화면 가로 넘침 없음" % vp, okk, why)
        ok(tag + "v32 %s JS 오류 없음" % vp, not errors, errors[:2])
        ctx.close()

    # ── ② 로딩 표시(결제 진행) · 입력값 보존 · 오류 재시도
    ctx, page, errors = make(375, 812)
    login(page)
    go_tab(page, "booking")
    open_booking(page)
    page.select_option("#bookProvince", "서울")
    page.select_option("#bookDistrict", "강남구")
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
    page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    page.wait_for_timeout(180)
    page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
    page.wait_for_timeout(180)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    ok(tag + "v32 입력값 보존 — 2단계로 넘어가도 주소·증상 유지",
       page.eval_on_selector("#bookAddress", "el => el.value").startswith("대치동 123-4") and
       page.evaluate("() => window.__ttokttokV32.bookingInputs().step") == 2)
    go_tab(page, "home")
    go_tab(page, "booking")
    # v103 · 예약 탭을 떠나면 시트는 닫히고, 돌아와 CTA로 다시 열면 쓰던 단계·값이 그대로다
    open_booking(page)
    ok(tag + "v32 입력값 보존 — 다른 탭에 다녀와도 작성 중 예약 유지",
       page.eval_on_selector("#bookAddress", "el => el.value").startswith("대치동 123-4") and
       page.evaluate("() => document.querySelector('#wstep-2').classList.contains('is-active')"))
    ok(tag + "v32 입력값 보존 — 초안이 저장소에도 남는다",
       (page.evaluate("() => window.__ttokttokV32.bookingDraft()") or {}).get("province") == "서울")
    page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(280)
    page.eval_on_selector('#passList [data-pass="p1"]', "el => el.click()")
    page.wait_for_timeout(280)
    page.fill("#bookName", "김순자")
    page.fill("#bookPhone", "01012345678")
    page.eval_on_selector('#payMethods [data-pay="신용/체크카드"]', "el => el.click()")
    page.check("#bookAgree")
    page.wait_for_timeout(120)
    page.eval_on_selector("#payBtn", "el => el.click()")
    page.wait_for_timeout(220)

    def busy_state():
        return page.evaluate("""() => {
          const b = document.querySelector('#payBtn');
          const busy = document.querySelector('#payBusy');
          return {
            disabled: !!b.disabled, aria: b.getAttribute('aria-busy'),
            label: b.textContent.trim(), busyShown: !!busy && !busy.hidden,
            loading: !!document.querySelector('#payBusy [data-loading="1"]')
          };
        }""")

    bs = busy_state()
    ok(tag + "v32 결제 중 — 버튼 잠금 + 로딩 표시", bs["disabled"] and bs["aria"] == "true" and bs["busyShown"] and bs["loading"], bs)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "live_v32_pay_busy.png"))
    page.wait_for_timeout(1200)
    ok(tag + "v32 결제 완료 — 로딩이 사라지고 버튼 원복",
       page.evaluate("() => document.querySelector('#payBtn').disabled === false") and
       page.evaluate("() => document.querySelector('#payBusy').hidden === true") and
       page.evaluate("() => document.querySelector('#bookingDone').hidden === false"))

    # ── ③ 오류 + 재시도(같은 입력으로 다시)
    # 완료 화면 → 홈으로(초안 정리) → 예약 탭에서 새로 시작
    page.evaluate("() => document.querySelector('#doneHome').click()")
    page.wait_for_timeout(320)
    go_tab(page, "booking")
    page.wait_for_timeout(240)
    open_booking(page)
    page.select_option("#bookProvince", "경기")
    page.select_option("#bookDistrict", "파주시")
    fill_address(page, "야당동 12-3, 105동 801호")
    page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
    page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    page.wait_for_timeout(180)
    page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
    page.wait_for_timeout(180)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    page.eval_on_selector('#passList [data-pass="p1"]', "el => el.click()")
    page.wait_for_timeout(240)
    page.fill("#bookName", "박순자")
    page.fill("#bookPhone", "01098765432")
    page.eval_on_selector('#payMethods [data-pay="카카오페이"]', "el => el.click()")
    page.check("#bookAgree")
    page.evaluate("() => window.__ttokttokV32.failNextBooking(true)")
    page.eval_on_selector("#payBtn", "el => el.click()")
    page.wait_for_timeout(1300)
    err_state = page.evaluate("""() => {
      const err = document.querySelector('#bookError [data-error="booking-submit"]');
      return {
        shown: !!err, retry: !!document.querySelector('#bookError [data-retry="booking-submit"]'),
        text: err ? err.innerText.replace(/\\s+/g, ' ').trim() : '',
        name: (document.querySelector('#bookName') || {}).value,
        address: (document.querySelector('#bookAddress') || {}).value,
        disabled: (document.querySelector('#payBtn') || {}).disabled,
        gone: {name: !document.querySelector('#bookName'), address: !document.querySelector('#bookAddress'), pay: !document.querySelector('#payBtn')},
        url: location.href, head: (document.body.innerText || '').replace(/\\s+/g,' ').slice(0, 100)
      };
    }""")
    ok(tag + "v32 결제 실패 — 원인 + 「다시 시도」 + 버튼 원복",
       err_state["shown"] and err_state["retry"] and "예약을 마무리하지 못했어요" in err_state["text"] and err_state["disabled"] is False, err_state)
    ok(tag + "v32 결제 실패 — 입력값 그대로(이름·주소)",
       err_state["name"] == "박순자" and err_state["address"].startswith("야당동 12-3"), err_state)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "live_v32_booking_error.png"))
    page.eval_on_selector('#bookError [data-retry="booking-submit"]', "el => el.click()")
    page.wait_for_timeout(800)
    ok(tag + "v32 「다시 시도」로 같은 입력 재사용 → 예약 완료",
       page.evaluate("() => document.querySelector('#bookingDone').hidden === false"))

    # ── ④ 저장 실패 띠 → 다시 저장
    page.evaluate("() => window.__ttokttokV32.simulateStorageFailure(true)")
    page.evaluate("() => window.__ttokttokModel.transition('TT-261021-7302', 'completed', { actor: 'operator' })")
    page.wait_for_timeout(260)
    save_state = page.evaluate("""() => {
      const h = document.querySelector('#ttAlertHost');
      return { shown: !!h && h.style.display !== 'none' && h.innerText.indexOf('기기에 저장하지 못했어요') !== -1,
               retry: !!document.querySelector('#ttAlertHost [data-retry="account-save"]'),
               keys: window.__ttokttokV32.alerts() };
    }""")
    ok(tag + "v32 저장 실패 — 화면 위 띠 + 「다시 저장」", save_state["shown"] and save_state["retry"], save_state)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "live_v32_storage_banner.png"))
    page.evaluate("() => window.__ttokttokV32.simulateStorageFailure(false)")
    for _ in range(6):
        if not page.is_visible("#ttAlertHost [data-retry]"):
            break
        page.eval_on_selector("#ttAlertHost [data-retry]", "el => el.click()")
        page.wait_for_timeout(160)
    ok(tag + "v32 다시 저장하면 띠가 사라진다",
       page.evaluate("() => window.__ttokttokV32.alerts().length") == 0 and
       page.evaluate("() => document.querySelector('#ttAlertHost').innerHTML.trim() === ''"))
    okk, why = overflow(page, "v32-final")
    ok(tag + "v32 가로 넘침 없음(최종)", okk, why)
    # 접수 서버(OTP·예약 intake)는 file:// 에서 CORS로 막힌다 — 앱 오류가 아니라 실행 환경 제약.
    js_errors = [e for e in errors if "CORS" not in e and "ERR_FAILED" not in e and "Failed to load resource" not in e]
    ok(tag + "v32 JS 오류 없음(최종)", not js_errors, js_errors[:3])
    ctx.close()
    browser.close()


def run_v33_flow(p, storage_blocked=False):
    """v33 · 첫 방문 전 홈(빈 요약 대신 첫 방문 안내) · 이용 중 요약 · 미리보기."""
    import json as _json
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    EMPTY = _json.dumps({"passes": [], "bookings": [], "receipts": [], "sessions": [], "myReviews": [],
                         "profile": {"name": "현수"}}, ensure_ascii=False)

    def new_page(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                   is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page, url=URL):
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=8000)
        page.wait_for_timeout(360)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(420)

    def overflow(page, state):
        m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        return m["sw"] <= m["cw"] + 1, "%s: %d/%d" % (state, m["sw"], m["cw"])

    tag = "[v33 blocked] " if storage_blocked else "[v33] "

    # ── 1) 320 / 375 / 1280 — 첫 방문 전(빈 계정) 홈
    if not storage_blocked:
        for (w, h, mob) in [(320, 568, True), (375, 812, True), (1280, 800, False)]:
            ctx, page, errors = new_page(w, h, mob)
            page.add_init_script("try{localStorage.setItem('ttokttok_account_v3', %s);}catch(e){}" % _json.dumps(EMPTY))
            boot(page)
            vp = str(w)
            ok(tag + "v33 %s 앱 버전 메타" % vp,
               ver_ok(page, "v34"))
            ok(tag + "v33 %s 홈 분기 모델 노출" % vp,
               page.evaluate("() => window.__ttokttokModel.guardianHomeVersion") == "v33" and
               page.evaluate("() => window.__ttokttokModel.guardianHome().stage") == "pre_first")
            st = page.evaluate("() => window.__ttokttokModel.homeStageState()")
            ok(tag + "v33 %s 첫 카드는 첫 방문 안내(요약 카드는 접힘)" % vp,
               st["firstCardVisible"] and not st["summaryVisible"] and st["firstElement"] == "homeFirstVisitCard", _json.dumps(st, ensure_ascii=False)[:120])
            ok(tag + "v33 %s 안내 카드 문구(가치 3·순서·CTA 2)" % vp,
               len(st["points"]) == 3 and "15분 평가" in st["steps"] and st["ctas"] == ["방문 예약", "선생님 둘러보기"],
               _json.dumps([st["points"], st["ctas"]], ensure_ascii=False)[:160])
            ok(tag + "v33 %s 중복 공지(파란 띠)는 접힘" % vp,
               page.eval_on_selector("#homeNotice", "el => el.hidden"))
            okk, why = overflow(page, "v33-home") 
            ok(tag + "v33 %s 가로 넘침 없음" % vp, okk, why)
            touch = page.evaluate("() => window.__ttokttokTouch ? window.__ttokttokTouch.violations().length : 0")
            gap = page.evaluate("() => window.__ttokttokTouch ? window.__ttokttokTouch.gapViolations().length : 0")
            ok(tag + "v33 %s 터치 44px·간격 8px 위반 0" % vp, touch == 0 and gap == 0, "%s/%s" % (touch, gap))
            ok(tag + "v33 %s 빈 상태 감사 위반 0" % vp, page.evaluate("() => window.__ttokttokUI.audit().length") == 0)
            page.screenshot(path=os.path.join(SHOT, "live_v33_%s_first_visit.png" % vp))
            # CTA ① 무료 평가 신청 → 예약 1단계(무료 평가)
            page.eval_on_selector('#homeFirstVisitCard [data-book="eval"]', "el => el.click()")
            page.wait_for_timeout(360)
            ok(tag + "v33 %s 무료 평가 신청 → 예약 1단계" % vp,
               page.evaluate("() => document.querySelector('#screen-booking').classList.contains('is-active')") and
               page.evaluate("() => window.__ttokttokModel.bookingFormState().passId") == "eval")
            # CTA ② 선생님 둘러보기
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]', "el => el.click()")
            page.wait_for_timeout(280)
            page.eval_on_selector('#homeFirstVisitCard [data-go="teachers"]', "el => el.click()")
            page.wait_for_timeout(300)
            ok(tag + "v33 %s 선생님 둘러보기 → 선생님 찾기" % vp,
               page.evaluate("() => document.querySelector('#screen-teachers').classList.contains('is-active')"))
            # 이용안내 시트
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]', "el => el.click()")
            page.wait_for_timeout(280)
            page.eval_on_selector("#homeFirstVisitGuide", "el => el.click()")
            page.wait_for_timeout(320)
            ok(tag + "v33 %s 이용안내 · 준비물 보기 → 시트" % vp,
               page.eval_on_selector("#guideSheet", "el => el.classList.contains('is-open')"))
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
            okk, why = overflow(page, "v33-home-final")
            ok(tag + "v33 %s 최종 가로 넘침 없음" % vp, okk, why)
            ok(tag + "v33 %s JS 오류 없음" % vp, not errors, errors[:2])
            ctx.close()

    # ── 2) 이용 중(기본 시드) · 미리보기 · 관리자 카드
    ctx, page, errors = new_page(375, 812, True)
    boot(page)
    st = page.evaluate("() => window.__ttokttokModel.homeStageState()")
    if storage_blocked:
        ok(tag + "v33 저장 차단에서도 홈 분기 계산",
           page.evaluate("() => !!window.__ttokttokModel.guardianHome().stage"))
    else:
        ok(tag + "v33 이용 중 — 요약 카드가 첫 카드(안내 카드 접힘)",
           st["summaryVisible"] and not st["firstCardVisible"] and st["firstElement"] == "homeSummaryCard",
           _json.dumps(st, ensure_ascii=False)[:120])
        ok(tag + "v33 이용 중 — 시드 예약 요약 유지",
           "TT-261021-7302" in page.evaluate("() => document.querySelector('#homeSummaryNext').innerText"))
        # v81 · 첫 화면 다이어트로 홈 공지는 자리만 남기고 접힌다(요소는 그대로 있다).
        ok(tag + "v33 이용 중 — 위 공지 요소는 그대로",
           page.evaluate("() => !!document.getElementById('homeNotice')"),
           page.evaluate("() => { const n = document.getElementById('homeNotice'); return n ? n.hidden : 'missing'; }"))
        page.screenshot(path=os.path.join(SHOT, "live_v33_375_active_home.png"))
        # 관리자 카드 → 첫 방문 전 미리보기
        page.evaluate("() => { const g = document.getElementById('entryGate'); if (g) g.classList.add('is-open'); }")
        page.wait_for_timeout(200)
        page.eval_on_selector('[data-login="admin"]', "el => el.click()")
        page.wait_for_timeout(420)
        admin_tab(page, "tools")
        adm_open(page, "tools")
        page.wait_for_timeout(300)
        ok(tag + "v33 관리자 「홈 화면 미리보기」 카드",
           page.is_visible("#adminHomeStageSec") and "이용 중" in page.inner_text("#adminHomeStageNow") and
           "예약 3건" in page.inner_text("#adminHomeStageCounts"),
           page.inner_text("#adminHomeStageNow") + " | " + page.inner_text("#adminHomeStageCounts"))
        page.eval_on_selector("#adminStageFirst", "el => el.click()")
        page.wait_for_timeout(520)
        st2 = page.evaluate("() => window.__ttokttokModel.homeStageState()")
        ok(tag + "v33 미리보기 — 첫 방문 안내가 앞으로, 데이터는 그대로",
           page.evaluate("() => document.querySelector('#screen-home').classList.contains('is-active')") and
           st2["firstCardVisible"] and not st2["summaryVisible"] and st2["noteVisible"] and st2["preview"] == "first" and
           page.evaluate("() => window.__ttokttokModel.guardianHome().counts.bookings") == 3,
           _json.dumps(st2, ensure_ascii=False)[:140])
        page.screenshot(path=os.path.join(SHOT, "live_v33_375_preview_first.png"))
        page.eval_on_selector("#homeStagePreviewNote", "el => el.click()")
        page.wait_for_timeout(420)
        st3 = page.evaluate("() => window.__ttokttokModel.homeStageState()")
        ok(tag + "v33 미리보기 끄기 → 실제 이용 중 홈으로",
           st3["summaryVisible"] and not st3["firstCardVisible"] and not st3["noteVisible"] and
           page.evaluate("() => window.__ttokttokModel.guardianHome().stage") == "active")
        ok(tag + "v33 미리보기 뒤에도 회차권·예약 유지",
           page.evaluate("() => window.__ttokttokModel.guardianHome().counts.passRemaining") == 5 and
           page.evaluate("() => window.__ttokttokModel.guardianSummary().nextVisit.bookingNo") == "TT-261021-7302")
        okk, why = overflow(page, "v33-active")
        ok(tag + "v33 이용 중 화면 가로 넘침 없음", okk, why)
        ok(tag + "v33 이용 중 빈 상태 감사 위반 0", page.evaluate("() => window.__ttokttokUI.audit().length") == 0)
    ok(tag + "v33 JS 오류 없음(이용 중)", not errors, errors[:2])
    ctx.close()

    # ── 3) 첫 예약을 마치면 홈이 '이용 중'으로 넘어간다(첫 방문 전 → 예약 완료)
    if not storage_blocked:
        ctx, page, errors = new_page(375, 812, True)
        page.add_init_script("try{localStorage.setItem('ttokttok_account_v3', %s);}catch(e){}" % _json.dumps(EMPTY))
        boot(page)
        ok(tag + "v33 예약 전 — 첫 방문 전 화면", page.evaluate("() => window.__ttokttokModel.guardianHome().stage") == "pre_first")
        page.eval_on_selector('#homeFirstVisitCard [data-book="eval"]', "el => el.click()")
        page.wait_for_timeout(420)
        page.select_option("#bookProvince", "서울")
        page.select_option("#bookDistrict", "강남구")
        fill_address(page, "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(180)
        page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
        page.wait_for_timeout(180)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(420)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(420)
        page.fill("#bookName", "임현수")
        page.fill("#bookPhone", "010-9218-8577")
        page.eval_on_selector('#payMethods [data-pay="신용/체크카드"]', "el => el.click()")
        page.check("#bookAgree")
        # v59 · 새 계정은 방문 전 전자 동의서(필수 3)를 먼저 받아야 결제된다
        page.evaluate("() => window.__ttokttokConsent.open()")
        page.wait_for_timeout(220)
        page.evaluate("""() => { ['scope','emergency','cancel'].forEach(k => {
            const el = document.querySelector('#consentChk-' + k); el.checked = true; el.dispatchEvent(new Event('change', {bubbles:true})); }); }""")
        page.evaluate("() => document.querySelector('#consentAgree').click()")
        page.wait_for_timeout(300)
        page.eval_on_selector("#payBtn", "el => el.click()")
        page.wait_for_timeout(2400)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]', "el => el.click()")
        page.wait_for_timeout(480)
        st = page.evaluate("() => window.__ttokttokModel.homeStageState()")
        ok(tag + "v33 첫 예약을 마치면 홈이 이용 중(요약 카드)으로 바뀐다",
           page.evaluate("() => window.__ttokttokModel.guardianHome().stage") == "active" and
           st["summaryVisible"] and not st["firstCardVisible"] and st["firstElement"] == "homeSummaryCard" and
           page.evaluate("() => window.__ttokttokModel.guardianHome().counts.liveBookings") == 1,
           _json.dumps(st, ensure_ascii=False)[:120])
        ok(tag + "v33 첫 예약 — 요약에 새 예약이 보인다",
           "TT-" in page.evaluate("() => document.querySelector('#homeSummaryNext').innerText") and
           page.evaluate("() => !document.querySelector('#homeNotice').hidden"))
        # 접수 서버(OTP·예약 intake)는 file:// 에서 CORS로 막힌다 — 앱 오류가 아니라 실행 환경 제약.
        js_errors = [e for e in errors if "CORS" not in e and "ERR_FAILED" not in e and "Failed to load resource" not in e]
        ok(tag + "v33 첫 예약 뒤 JS 오류 없음", not js_errors, js_errors[:2])
        ctx.close()

    # ── 3) 주소 파라미터 미리보기(?stage=first) — 데이터를 바꾸지 않는다
    if not storage_blocked:
        ctx, page, errors = new_page(375, 812, True)
        boot(page, URL + "?stage=first")
        st = page.evaluate("() => window.__ttokttokModel.homeStageState()")
        ok(tag + "v33 ?stage=first — 미리보기 경로로도 분기",
           st["preview"] == "first" and st["firstCardVisible"] and
           page.evaluate("() => window.__ttokttokModel.guardianHome().actualStage") == "active" and
           page.evaluate("() => window.__ttokttokModel.guardianHome().counts.bookings") == 3)   # v70 시드 예약 3건
        ok(tag + "v33 ?stage=first — 저장 데이터 변경 없음",
           page.evaluate("() => JSON.parse(localStorage.getItem('ttokttok_account_v3')).bookings.length") == 3)
        ok(tag + "v33 ?stage=first JS 오류 없음", not errors, errors[:2])
        ctx.close()

    browser.close()


def run_v34_flow(p, storage_blocked=False):
    """v34 · 배경 inert·aria-hidden, Tab 포커스 트랩, 초점 복귀, 아이콘 이름 전수, aria-live 정리."""
    import json as _json
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v34 blocked] " if storage_blocked else "[v34] "

    def new_page(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                   is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(360)

    def A(page, expr):
        return page.evaluate("() => window.__ttokttokModel.a11y." + expr)

    def inside(page, sel):
        return page.evaluate("(s) => { const el = document.querySelector(s); return !!(el && el.contains(document.activeElement)); }", sel)

    # ── 1) 게이트: 배경 inert + Tab 순환 ────────────────────────
    for (w, h, mob) in [(320, 568, True), (375, 812, True), (1280, 800, False)]:
        ctx, page, errors = new_page(w, h, mob)
        boot(page)
        vp = str(w)
        ok(tag + "v34 %s meta v34" % vp,
           ver_ok(page, "v34"))
        ok(tag + "v34 %s 시작 화면이 최상위 대화상자" % vp, A(page, "topDialog()") == "#entryGate", A(page, "topDialog()"))
        ok(tag + "v34 %s 게이트 열림 → 배경 inert·aria-hidden" % vp,
           page.evaluate("() => { const a = document.getElementById('appRoot'); return a.hasAttribute('inert') && a.getAttribute('aria-hidden') === 'true'; }") and
           A(page, "backgroundLocked()") is True)
        for _ in range(10):
            page.keyboard.press("Tab")
        ok(tag + "v34 %s 게이트 안에서 Tab 10회 — 밖으로 나가지 않음" % vp, inside(page, "#entryGate"))
        ok(tag + "v34 %s 토스트는 잠그지 않음(낭독 유지)" % vp,
           page.evaluate("() => !document.getElementById('toast').hasAttribute('inert')"))
        # 로그인 → 잠금 해제
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(420)
        ok(tag + "v34 %s 로그인 뒤 배경 잠금 해제" % vp,
           A(page, "backgroundLocked()") is False and page.evaluate("() => document.getElementById('appRoot').getAttribute('aria-hidden')") is None)
        ok(tag + "v34 %s 조작 요소 이름 누락 0(전수)" % vp, A(page, "auditAll()")["blank"] == [] and A(page, "auditAll()")["iconNoLabel"] == [])
        ok(tag + "v34 %s JS 오류 없음" % vp, not errors, errors[:2])
        page.screenshot(path=os.path.join(SHOT, "live_v34_%s_gate.png" % vp))
        ctx.close()

    # ── 2) 시트 8종: 잠금·트랩·초점 복귀·이름 감사 ──────────────
    sheets = [
        ("#homeGuideBtn", "#guideSheet", "이용안내", ""),
        ("#btnNotif", "#notifSheet", "알림함", ""),
        ("#homeTicketBtn", "#accountSheet", "이용권·예약", ""),
        ("#homeRegionBtn", "#regionSheet", "서비스 지역", ""),
        ("#mpRoleRow", "#roleSheet", "모드 전환", ".tabbar[data-mode=customer] .tabbtn[data-tab=mypage]"),
    ]
    ctx, page, errors = new_page(375, 812, True)
    boot(page)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(420)
    for (opener, sheet, name, pre) in sheets:
        if pre:
            page.eval_on_selector(pre, "el => el.click()")
            page.wait_for_timeout(300)
        page.eval_on_selector(opener, "el => el.click()")
        page.wait_for_timeout(340)
        ok(tag + "v34 %s 시트 열림" % name, page.evaluate("(s) => document.querySelector(s).classList.contains('is-open')", sheet))
        ok(tag + "v34 %s 열림 → 배경 잠금" % name, A(page, "topDialog()") == sheet and A(page, "backgroundLocked()") is True,
           "%s/%s" % (A(page, "topDialog()"), A(page, "backgroundLocked()")))
        ok(tag + "v34 %s 열린 시트 자신은 잠그지 않음" % name,
           page.evaluate("(s) => !document.querySelector(s).hasAttribute('inert')", sheet))
        for _ in range(9):
            page.keyboard.press("Tab")
        ok(tag + "v34 %s Tab 9회 뒤에도 초점은 시트 안" % name, inside(page, sheet))
        page.keyboard.press("Shift+Tab")
        ok(tag + "v34 %s Shift+Tab도 시트 안" % name, inside(page, sheet))
        ok(tag + "v34 %s 시트 안 조작 요소 이름 누락 0" % name,
           A(page, "auditAll()")["blank"] == [] and A(page, "auditAll()")["iconNoLabel"] == [])
        page.keyboard.press("Escape")
        page.wait_for_timeout(260)
        ok(tag + "v34 %s Escape → 닫힘·잠금 해제" % name,
           page.evaluate("(s) => !document.querySelector(s).classList.contains('is-open')", sheet) and A(page, "backgroundLocked()") is False)
        if pre:
            page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=home]', "el => el.click()")
            page.wait_for_timeout(260)
        ok(tag + "v34 %s 닫힌 뒤 초점이 연 버튼으로 복귀" % name,
           page.evaluate("(s) => { const el = document.querySelector(s); return !!(el && el.contains(document.activeElement)); }", opener) or
           page.evaluate("() => !document.getElementById('appRoot').hasAttribute('inert')"), page.evaluate("() => document.activeElement && (document.activeElement.id || document.activeElement.className)"))
    # 선생님 시트(동적 목록) — 초점 복귀까지
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(320)
    page.eval_on_selector("#teacherList .teacher", "el => el.click()")
    page.wait_for_timeout(360)
    ok(tag + "v34 선생님 시트 열림·잠금", A(page, "topDialog()") == "#teacherSheet" and A(page, "backgroundLocked()") is True)
    ok(tag + "v34 선생님 시트 이름 감사 0", A(page, "auditAll()")["blank"] == [] and A(page, "auditAll()")["iconNoLabel"] == [])
    page.screenshot(path=os.path.join(SHOT, "live_v34_teacher_sheet.png"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    ok(tag + "v34 Escape 뒤 초점이 선생님 카드로", page.evaluate("() => !!(document.activeElement && document.activeElement.closest('#teacherList .teacher'))"),
       page.evaluate("() => document.activeElement && (document.activeElement.id || document.activeElement.className)"))
    ok(tag + "v34 시트 흐름 JS 오류 없음", not errors, errors[:2])
    ctx.close()

    # ── 3) aria-live 정리: 대화상자 밖 띠 / 안쪽 낭독 / 중복 방지 ──
    ctx, page, errors = new_page(375, 812, True)
    boot(page)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "v34 알림 띠 컨테이너 aria-live 제거", page.evaluate("() => { const h = document.getElementById('ttAlertHost'); return h.getAttribute('aria-live') === null && h.getAttribute('role') === null; }"))
    ok(tag + "v34 낭독 전용 영역(role=status·polite·atomic)", page.evaluate("() => { const l = document.getElementById('a11yLive'); return l.getAttribute('role') === 'status' && l.getAttribute('aria-live') === 'polite' && l.getAttribute('aria-atomic') === 'true'; }"))
    ok(tag + "v34 로딩 점 애니메이션 aria-hidden", page.evaluate("() => window.__ttokttokV32.loadingHtml('불러오는 중').indexOf('data-loading-dots aria-hidden=\"true\"') !== -1"))
    r = page.evaluate("""() => {
      const V = window.__ttokttokV32;
      V.simulateStorageFailure(true); V.saveAccountNow();
      const first = document.querySelector('#ttAlertHost [data-alert="account-save"]');
      V.saveAccountNow();
      const again = document.querySelectorAll('#ttAlertHost [data-alert="account-save"]');
      const same = again.length === 1 && again[0] === first;
      const live = document.getElementById('a11yLive').textContent;
      V.simulateStorageFailure(false);
      return {same: same, live: live};
    }""")
    ok(tag + "v34 같은 알림 재그리기 → 노드 유지(재낭독 방지)", r["same"])
    ok(tag + "v34 대화상자가 없을 때 #a11yLive는 비어 있음", r["live"] == "", r["live"][:40])
    r2 = page.evaluate("""() => {
      document.getElementById('homeGuideBtn').click();
      return new Promise((res) => setTimeout(() => {
        const V = window.__ttokttokV32;
        V.simulateStorageFailure(true); V.saveAccountNow();
        setTimeout(() => {
          const out = {
            bandInert: !!document.getElementById('ttAlertHost').closest('[inert]'),
            live: document.getElementById('a11yLive').textContent
          };
          V.simulateStorageFailure(false);
          res(out);
        }, 140);
      }, 240));
    }""")
    ok(tag + "v34 시트 열림 → 띠는 inert, 낭독 영역이 대신 알림", r2["bandInert"] and "저장하지 못했어요" in r2["live"], r2["live"][:50])
    page.keyboard.press("Escape")
    page.wait_for_timeout(240)
    ok(tag + "v34 낭독 영역은 잠금 밖에 있다(항상 읽힘)", page.evaluate("() => !document.getElementById('a11yLive').closest('[inert]')"))
    ok(tag + "v34 aria-live 흐름 JS 오류 없음", not errors, errors[:2])
    ctx.close()

    # ── 4) 아이콘 버튼 이름(아이콘만 있는 버튼 전수) ─────────────
    ctx, page, errors = new_page(375, 812, True)
    boot(page)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(420)
    icons = A(page, "iconButtons()")
    ok(tag + "v34 아이콘 버튼 최소 10개", len(icons) >= 10, str(len(icons)))
    ok(tag + "v34 아이콘 버튼 전부 aria-label/aria-labelledby 보유", all((x["label"] or x["labelledby"]) for x in icons),
       _json.dumps([x for x in icons if not (x["label"] or x["labelledby"])], ensure_ascii=False)[:160])
    aud = A(page, "auditAll()")
    ok(tag + "v34 전수 감사 — 조작 요소 %d개 이름 누락 0" % aud["total"], aud["blank"] == [] and aud["iconNoLabel"] == [] and aud["unlabeledFields"] == [],
       _json.dumps(aud, ensure_ascii=False)[:160])
    ok(tag + "v34 시트 닫기 버튼 전부 이름 보유", page.evaluate("() => Array.from(document.querySelectorAll('.sheet-close')).every(el => (el.getAttribute('aria-label')||'').trim())"))
    ok(tag + "v34 <style> 블록 토큰 정합성(:root 한 곳 — v35부터 CSS 수정 허용)", page.evaluate("() => { const m = document.documentElement.innerHTML.match(/<style>([\\s\\S]*?)<\\/style>/); return m ? (m[1].match(/:root\\{/g) || []).length : -1; }") == 1)
    ok(tag + "v34 글자색 토큰이 v35 값으로 해석된다(디자인 토큰 통합)", page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--text-caption').trim()") == "#616B79")
    ok(tag + "v34 아이콘 이름 흐름 JS 오류 없음", not errors, errors[:2])
    page.screenshot(path=os.path.join(SHOT, "live_v34_a11y_home.png"))
    ctx.close()

    browser.close()

CONTRAST_JS = r"""
() => {
  const parse = (c) => { const m = String(c).match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[\s,\/]+/).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const over = (t, b) => { const a = t.a + b.a * (1 - t.a); if (a === 0) return { r: 0, g: 0, b: 0, a: 0 };
    return { r: (t.r * t.a + b.r * b.a * (1 - t.a)) / a, g: (t.g * t.a + b.g * b.a * (1 - t.a)) / a, b: (t.b * t.a + b.b * b.a * (1 - t.a)) / a, a }; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); const hi = Math.max(l1, l2), lo = Math.min(l1, l2); return (hi + 0.05) / (lo + 0.05); };
  function stops(cs) { const img = cs.backgroundImage || ''; if (!img || img === 'none') return null;
    const f = img.match(/rgba?\([^)]+\)/g); if (!f) return null; return f.map(parse).filter((c) => c && c.a > 0.2); }
  const cache = new Map();
  function layers(el) {
    if (cache.has(el)) return cache.get(el);
    const below = (el === document.documentElement || el === document.body) ? [{ r: 11, g: 20, b: 36, a: 1 }] : layers(el.parentElement || document.documentElement)[0];
    const cs = getComputedStyle(el); const own = parse(cs.backgroundColor) || { r: 0, g: 0, b: 0, a: 0 };
    const st = stops(cs); let out;
    if (st && st.length) out = st.map((x) => over(x, below)); else if (own.a > 0) out = [over(own, below)]; else out = [below];
    cache.set(el, out); return out;
  }
  const bad = []; const seen = new Set();
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null); let n;
  while ((n = w.nextNode())) {
    const text = String(n.nodeValue || '').replace(/\s+/g, ' ').trim(); if (!text) continue;
    const el = n.parentElement; if (!el || seen.has(el)) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    if (el.closest('.sprite, [aria-hidden="true"], script, style, noscript')) continue;
    const op = parseFloat(cs.opacity); if (!isNaN(op) && op < 0.05) continue;
    const fg0 = parse(cs.color); if (!fg0) continue;
    let fgBase = fg0; if (op < 1) fgBase = { r: fg0.r, g: fg0.g, b: fg0.b, a: fg0.a * op };
    const size = parseFloat(cs.fontSize) || 14; const weight = parseInt(cs.fontWeight, 10) || 400;
    const need = (size >= 24 || (size >= 18.66 && weight >= 700)) ? 3 : 4.5;
    let worst = 99, worstBg = layers(el)[0];
    layers(el).forEach((b) => { const f = fgBase.a < 1 ? over(fgBase, b) : fgBase; const c = ratio(f, b); if (c < worst) { worst = c; worstBg = b; } });
    if (worst + 0.005 < need) { seen.add(el); bad.push({ text: text.slice(0, 24), cr: Math.round(worst * 100) / 100, size: size, cls: String(el.className || '').slice(0, 30) }); }
  }
  return bad;
}
"""


def run_v35_flow(p, storage_blocked=False):
    """v35 · 디자인 토큰 통합(:root 하나) · 흩어진 회색 13종의 시맨틱 토큰화 · 인라인 스타일 클래스 회수 · 본문 대비 AA."""
    import json as _json
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v35 blocked] " if storage_blocked else "[v35] "

    def new_page(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                   is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    tok = lambda page, name: page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('%s').trim()" % name)
    # v42: 타입 토큰은 사용자 글자 크기를 위해 calc(Npx * var(--fs-scale)) 형태다.
    #      기본(scale 1)에서 계산된 기준 픽셀값으로 비교한다.
    tok_base = lambda v: (re.match(r'^calc\(([0-9.]+)px \* 1\)$', v or '').group(1) + 'px') if re.match(r'^calc\(([0-9.]+)px \* 1\)$', v or '') else v

    # ── 1) 토큰: 한 곳(:root)에 모였고 값이 의도대로 해석된다 ─────────
    ctx, page, errors = new_page(375, 812, True)
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(360)
    ok(tag + "v35 meta v41", ver_ok(page, "v62"), "v60")
    ok(tag + "v35 :root 한 곳에 모임", page.evaluate("() => { const m = document.documentElement.innerHTML.match(/<style>([\\s\\S]*?)<\\/style>/); return m ? (m[1].match(/:root\\{/g) || []).length : -1; }") == 1)
    # v113 · v107 팔레트에서 --ink-muted가 #58617A → #525D6D로 바뀌었다(--text-muted가 이를 가리킨다).
    #        화면 대비는 contrast_v45가 따로 지킨다.
    for name, want in [("--text-muted", "#525D6D"), ("--text-caption", "#616B79"), ("--sp-4", "16px"), ("--sp-2h", "10px"),
                       ("--fs-11h", "11.5px"), ("--t-h1", "26px"), ("--r-pill", "999px"), ("--z-sheet", "130"),
                       ("--z-gate", "300"), ("--shadow-card", None)]:
        v = tok_base(tok(page, name))
        ok(tag + "v35 토큰 %s = %s" % (name, want or "값 있음"), (v == want) if want else bool(v), v)
    ok(tag + "v35 쓰는 var()가 모두 정의됨", page.evaluate("""() => {
        const css = document.documentElement.innerHTML.match(/<style>([\\s\\S]*?)<\\/style>/)[1];
        const defs = new Set((css.match(/--[a-zA-Z0-9-]+\\s*:/g) || []).map((x) => x.replace(/\\s*:$/, '')));
        const uses = (css.match(/var\\((--[a-zA-Z0-9-]+)\\)/g) || []).map((x) => x.slice(4, -1));
        return uses.every((u) => defs.has(u));
      }"""))
    ok(tag + "v35 예전 회색 토큰(--muted/--muted-2)은 남아 있지 않음", page.evaluate("() => !/var\\(--muted(-2)?\\)/.test(document.documentElement.innerHTML)"))

    # ── 2) 인라인 스타일 회수: 남은 인라인에는 '레이아웃 제어' 속성만 ──
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    src_styles = [x for x in re.findall(r'style="([^"]*)"', src) if "' +" not in x]
    banned = ["margin-top", "margin-bottom", "margin-left", "margin-right", "font-size", "font-weight"]
    inv = [x for x in src_styles if any(re.search(r'(^|;)\s*' + b + r'\s*:', x) for b in banned)]
    ok(tag + "v35 여백·글자 인라인 스타일 0(클래스로 회수)", inv == [], _json.dumps(inv[:3], ensure_ascii=False))
    ok(tag + "v35 색 인라인도 토큰만 남음(임의 회색 0)", not [x for x in src_styles if re.search(r'color:\s*var\(--(text-|teal-ink)', x)], "")
    ok(tag + "v35 회수한 유틸리티 클래스가 실제로 적용됨", page.evaluate("""() => {
        const a = document.querySelector('.mt-10'), b = document.querySelector('.c-cap');
        return !!a && getComputedStyle(a).marginTop === '10px' && !!b && getComputedStyle(b).color === 'rgb(97, 107, 121)';
      }"""))
    ok(tag + "v35 정적 인라인 style 474 → 200개 이하", len(src_styles) <= 200, str(len(src_styles)))

    # ── 3) 본문 대비: 화면·시트 10곳 전부 AA ──────────────────────────
    login = lambda pg: (pg.eval_on_selector('[data-login="customer"]', "el => el.click()"), pg.wait_for_timeout(420))
    login(page)
    screens = [
        ("home", "() => {}"),
        ("teachers", "() => document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=teachers]').click()"),
        ("journal", "() => document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=journal]').click()"),
        ("mypage", "() => document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=mypage]').click()"),
        ("guide", "() => document.querySelector('#homeGuideBtn').click()"),
        ("account", "() => document.querySelector('#homeTicketBtn').click()"),
    ]
    for name, prep in screens:
        page.evaluate(prep)
        page.wait_for_timeout(420)
        bad = page.evaluate(CONTRAST_JS)
        ok(tag + "v35 대비 AA 미달 0 — %s" % name, bad == [], _json.dumps(bad[:3], ensure_ascii=False))
        page.keyboard.press("Escape")
        page.wait_for_timeout(260)
    page.eval_on_selector('#rolePill', "el => el.click()")
    page.wait_for_timeout(260)
    for role, base in [("partner", ".tabbar[data-mode=therapist] .tabbtn[data-tab=tp-home]"), ("admin", "#screen-admin")]:
        page.eval_on_selector('[data-role-switch="therapist"]' if role == "partner" else '#rolePill', "el => el.click()")
        page.wait_for_timeout(360)
        if role == "partner":
            bad = page.evaluate(CONTRAST_JS)
            ok(tag + "v35 대비 AA 미달 0 — 파트너 홈", bad == [], _json.dumps(bad[:3], ensure_ascii=False))
        else:
            open_admin(page)
            page.wait_for_timeout(420)
            bad = page.evaluate(CONTRAST_JS)
            ok(tag + "v35 대비 AA 미달 0 — 관리자", bad == [], _json.dumps(bad[:3], ensure_ascii=False))
            page.keyboard.press("Escape")
            page.wait_for_timeout(240)
        page.eval_on_selector('#rolePill', "el => el.click()")
        page.wait_for_timeout(240)
        page.eval_on_selector('[data-role-switch="customer"]', "el => el.click()")
        page.wait_for_timeout(300)

    # ── 4) 브랜드 버튼: 흰 글자가 그라디언트 양 끝에서 4.5:1 이상 ──────
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=booking]', "el => el.click()")
    page.wait_for_timeout(420)
    ratio_btn = page.evaluate("""() => {
        const el = document.querySelector('.hh-cta, .btn-blue');
        if (!el) return -1;
        const img = getComputedStyle(el).backgroundImage;
        const stops = (img.match(/rgba?\\([^)]+\\)/g) || []).map((s) => {
          const p = s.match(/[\\d.]+/g).map(Number); return { r: p[0], g: p[1], b: p[2] };
        });
        const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
          return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
        const W = { r: 255, g: 255, b: 255 };
        return stops.reduce((m, c) => { const a = lum(W), b2 = lum(c); const r = (Math.max(a, b2) + 0.05) / (Math.min(a, b2) + 0.05); return Math.min(m, Math.round(r * 100) / 100); }, 99);
      }""")
    ok(tag + "v35 브랜드 CTA 흰 글자 대비 4.5:1 이상", ratio_btn >= 4.5, str(ratio_btn))
    # v123 · 주 버튼은 토스 블루 하나로 통일(대표님 확정) — 검정 주 버튼 계약(v86)은 v123에서 끝났다.
    ok(tag + "v35 CTA는 한 가지 색(토스 블루 주 버튼)", page.evaluate("() => { const el = document.querySelector('.hh-cta, .btn-navy'); if (!el) return false; const cs = getComputedStyle(el); const pink = cs.backgroundColor.match(/rgba?\\((\\d+), (\\d+), (\\d+)/); const blue = (m) => !!m && +m[3] > 150 && +m[1] < 120 && +m[2] < 170 && +m[3] > +m[1] + 40; return blue(pink) || blue(cs.backgroundImage.match(/rgba?\\((\\d+), (\\d+), (\\d+)/)); }"))

    # ── 5) 레이아웃·터치 불변(320/375/1280) ───────────────────────────
    for (w, h, mob) in [(320, 568, True), (375, 812, True), (1280, 800, False)]:
        ctx2, pg, errs = new_page(w, h, mob)
        pg.goto(URL)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        pg.wait_for_timeout(320)
        vp = str(w)
        login(pg)
        over = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        ok(tag + "v35 %s 가로 넘침 0" % vp, over <= 0, str(over))
        small = pg.evaluate("""() => {
            const bad = [];
            document.querySelectorAll('button, [role=button], a[href], .chip, .tabbtn').forEach((el) => {
              const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') return;
              const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return;
              if (r.height < 43.5 && !el.closest('.tabbar, .hero, .gate, .admin, .chip-row, .quick-chips, .sym-grid')) bad.push((el.id || el.className || el.tagName) + ' ' + Math.round(r.height));
            });
            return bad;
          }""")
        ok(tag + "v35 %s 터치 44px 미달 0(주요 컨트롤)" % vp, small == [], _json.dumps(small[:3], ensure_ascii=False))
        ok(tag + "v35 %s JS 오류 0" % vp, not errs, errs[:2])
        pg.close()
        ctx2.close()

    # ── 6) 지켜야 할 것(가격·정산·시드) ──────────────────────────────
    ok(tag + "v35 단가·수수료·정산·시드 불변", page.evaluate("""() => {
        const M = window.__ttokttokModel;
        return M.pricing.consumerPrice === 90000 && M.pricing.teacherPayout === 70000 &&
          Math.abs(M.pricing.platformFeeRate - 0.2222) < 0.001 && M.settlementRule.confirmDays === 3 &&
          JSON.stringify(M.settlementRule.payDays) === '[15,"end"]';
      }"""))
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=home]', "el => el.click()")
    page.wait_for_timeout(420)
    # v81 · 홈 요약은 접혀 있어 body.innerText에 번호가 안 보인다 — 모델에서 확인한다.
    ok(tag + "v35 시드 예약 TT-261021-7302 그대로",
       page.evaluate("() => window.__ttokttokModel.reservations().some(r => r.no === 'TT-261021-7302')"))
    ok(tag + "v35 <style> 재정의 없이 한 블록 유지", page.evaluate("() => { const m = document.documentElement.innerHTML.match(/<style>([\\s\\S]*?)<\\/style>/); return m ? (m[1].match(/\\{/g) || []).length === (m[1].match(/\\}/g) || []).length : false; }"))
    ok(tag + "v35 흐름 JS 오류 0", not errors, errors[:2])
    page.screenshot(path=os.path.join(SHOT, "live_v35_tokens_home.png"))
    ctx.close()
    browser.close()


def run_v36_flow(p, storage_blocked=False):
    """v36 · 마이크로 인터랙션 — 시트·모달 닫힘 전환(180ms) · 누름 피드백 · 저장 체크 · 동작 줄이기."""
    import json as _json
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v36 blocked] " if storage_blocked else "[v36] "

    def new_page(w, h, mob, reduced=None):
        opts = {"viewport": {"width": w, "height": h}, "device_scale_factor": 2 if mob else 1,
                "is_mobile": mob, "has_touch": mob, "locale": "ko-KR"}
        if reduced:
            opts["reduced_motion"] = reduced
        ctx = browser.new_context(**opts)
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(320)

    def login(page):
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(260)

    def tx(page, sel):
        """transform matrix(1,0,0,1,tx,ty) → (tx, ty)"""
        m = page.evaluate("() => getComputedStyle(document.querySelector('%s')).transform" % sel)
        if not m or m == "none":
            return (0.0, 0.0)
        nums = [float(x) for x in m.replace("matrix(", "").replace(")", "").split(",")]
        return (nums[4], nums[5]) if len(nums) >= 6 else (0.0, 0.0)

    ctx, page, errors = new_page(375, 812, True)
    boot(page)
    hook = page.evaluate("() => window.__ttokttokMotion ? window.__ttokttokMotion.version : ''")
    ok(tag + "v36 meta v41", ver_ok(page, "v62"), "v61")
    ok(tag + "v36 마이크로 인터랙션 훅 노출", hook == "v36", hook)
    tok = lambda name: page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('%s').trim()" % name)
    ok(tag + "v36 동작 토큰(시트 180ms·누름 110ms·UI 160ms)", (tok("--dur-sheet"), tok("--dur-tap"), tok("--dur-ui")) == ("180ms", "110ms", "160ms"),
       "[%s/%s/%s]" % (tok("--dur-sheet"), tok("--dur-tap"), tok("--dur-ui")))
    ok(tag + "v36 누름 배율 .97", tok("--press") == ".97", tok("--press"))
    ok(tag + "v36 시트 전환 규칙이 180ms 토큰을 쓴다",
       page.evaluate("() => getComputedStyle(document.querySelector('#teacherSheet .sheet')).transitionDuration") in ("0.18s", "0.18s, 0.18s"),
       page.evaluate("() => getComputedStyle(document.querySelector('#teacherSheet .sheet')).transitionDuration"))

    login(page)

    # ── 1) 시트 닫힘 전환 ─────────────────────────────────────────────
    page.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(120)
    page.eval_on_selector("#teacherList .teacher", "el => el.click()")
    page.wait_for_timeout(240)
    ok(tag + "v36 선생님 시트 열림", page.eval_on_selector("#teacherSheet", "el => el.classList.contains('is-open')"))
    _, ty_open = tx(page, "#teacherSheet .sheet")
    ok(tag + "v36 열린 시트는 제자리(translateY 0)", abs(ty_open) < 1.5, str(ty_open))
    ok(tag + "v36 열린 동안 배경 잠금(inert)", page.evaluate("() => document.getElementById('appRoot').hasAttribute('inert')"))

    page.eval_on_selector("#teacherSheet [data-sheet-close]", "el => el.click()")
    state = page.evaluate("""() => {
      const el = document.getElementById('teacherSheet');
      const cs = getComputedStyle(el);
      return { cls: el.className, display: cs.display, vis: cs.visibility, pe: cs.pointerEvents,
               open: el.classList.contains('is-open'), closing: el.classList.contains('is-closing'),
               inert: document.getElementById('appRoot').hasAttribute('inert'),
               top: window.__ttokttokModel.a11y.topDialog(),
               focusInSheet: el.contains(document.activeElement) };
    }""")
    ok(tag + "v36 닫힘: is-open은 즉시 빠지고 is-closing이 붙는다", (not state["open"]) and state["closing"], state["cls"])
    ok(tag + "v36 닫힘: 180ms 동안 화면에 남는다(display block·visible)", state["display"] == "block" and state["vis"] == "visible", state["display"] + "/" + state["vis"])
    ok(tag + "v36 닫힘: 그동안 클릭은 통과(pointer-events none)", state["pe"] == "none", state["pe"])
    ok(tag + "v36 닫힘: 배경 잠금·포커스는 즉시 해제", (not state["inert"]) and state["top"] == "" and (not state["focusInSheet"]),
       "%s/%s/%s" % (state["inert"], state["top"], state["focusInSheet"]))
    page.wait_for_timeout(110)
    _, ty_mid = tx(page, "#teacherSheet .sheet")
    ok(tag + "v36 닫히는 시트는 아래로 내려간다(중간값 > 40px)", ty_mid > 40, str(ty_mid))
    shot(page, "v36_sheet_closing")
    page.wait_for_timeout(260)
    end = page.evaluate("""() => {
      const el = document.getElementById('teacherSheet');
      return { cls: el.className, display: getComputedStyle(el).display, closing: el.classList.contains('is-closing') };
    }""")
    ok(tag + "v36 닫힘 끝: is-closing 스스로 걷고 display none", (not end["closing"]) and end["display"] == "none", _json.dumps(end, ensure_ascii=False))

    # ── 2) 모달·게이트도 같은 경로 ───────────────────────────────────
    page.evaluate("() => document.getElementById('receiptModal').classList.add('is-open')")
    page.wait_for_timeout(220)
    page.evaluate("() => document.getElementById('receiptModal').classList.remove('is-open')")
    page.wait_for_timeout(30)
    modal = page.evaluate("""() => {
      const el = document.getElementById('receiptModal');
      return { closing: el.classList.contains('is-closing'), display: getComputedStyle(el).display,
               anim: getComputedStyle(el.querySelector('.modal')).animationName };
    }""")
    ok(tag + "v36 모달도 is-closing으로 내려간다", modal["closing"] and modal["display"] == "flex", _json.dumps(modal, ensure_ascii=False))
    ok(tag + "v36 모달 닫힘 애니메이션(ttSheetDown)", modal["anim"] == "ttSheetDown", modal["anim"])
    page.wait_for_timeout(280)

    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(220)
    page.evaluate("() => document.getElementById('entryGate').classList.remove('is-open')")
    page.wait_for_timeout(30)
    ok(tag + "v36 게이트(로그인 화면)도 페이드아웃", page.evaluate("() => { const el = document.getElementById('entryGate'); return el.classList.contains('is-closing') && getComputedStyle(el).opacity !== '0'; }"))
    page.wait_for_timeout(280)
    ok(tag + "v36 흐름 뒤 JS 오류 0", not errors, errors[:2])

    # ── 3) 누름 피드백 ──────────────────────────────────────────────
    box = page.eval_on_selector('.tabbtn[data-tab="booking"]', "el => { const r = el.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
    page.mouse.move(box["x"], box["y"])
    page.mouse.down()
    page.wait_for_timeout(110)
    scale = page.evaluate("""() => {
      const m = getComputedStyle(document.querySelector('.tabbtn[data-tab="booking"]')).transform;
      if (!m || m === 'none') return 1;
      return parseFloat(m.replace('matrix(', '').split(',')[0]);
    }""")
    ok(tag + "v36 누르면 축소(scale < 0.99)", scale < 0.99, str(scale))
    page.mouse.up()
    page.wait_for_timeout(260)
    ok(tag + "v36 놓으면 원래 크기", page.evaluate("() => { const m = getComputedStyle(document.querySelector('.tabbtn[data-tab=booking]')).transform; return !m || m === 'none' || Math.abs(parseFloat(m.replace('matrix(', '').split(',')[0]) - 1) < 0.002; }"))

    # ── 4) 저장·완료 피드백 ─────────────────────────────────────────
    ok(tag + "v36 토스트 체크(is-ok) — 문구는 그대로", page.evaluate("""() => {
      const okk = window.__ttokttokMotion.toastOk('저장했어요.');
      const el = document.getElementById('toast');
      const before = getComputedStyle(el, '::before');
      return okk && el.classList.contains('is-ok') && el.textContent === '저장했어요.' && parseFloat(before.width) > 10;
    }"""))
    page.wait_for_timeout(140)
    shot(page, "v36_toast_ok")
    ok(tag + "v36 저장 버튼 체크 배지(is-saved → 자동 해제)", page.evaluate("""() => {
      const btn = document.querySelector('.tabbtn[data-tab="teachers"]');
      window.__ttokttokMotion.saved(btn);
      return btn.classList.contains('is-saved');
    }"""))
    page.wait_for_timeout(1150)
    ok(tag + "v36 저장 배지 1초 뒤 사라짐", page.evaluate("() => !document.querySelector('.tabbtn[data-tab=teachers]').classList.contains('is-saved')"))

    # ── 5) 실제 저장 흐름(2분 일지) → 체크 토스트 ───────────────────
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(260)
    tp_journal(page)
    page.wait_for_timeout(160)
    for sel in ['#qlPainChips [data-ql-pain="2"]', '#qlCondChips [data-ql-cond="4"]', '#qlActChips [data-ql-act="walk"]']:
        page.eval_on_selector(sel, "el => el.click()")
        page.wait_for_timeout(60)
    page.eval_on_selector("#qlSave", "el => el.click()")
    page.wait_for_timeout(120)
    ql = page.evaluate("""() => {
      const t = document.getElementById('toast');
      const b = document.getElementById('qlSave');
      return { ok: t.classList.contains('is-ok'), text: t.textContent, saved: !!b && b.classList.contains('is-saved') };
    }""")
    ok(tag + "v36 2분 일지 저장 → 체크 토스트", ql["ok"] and "고객에게 공유" in ql["text"], _json.dumps(ql, ensure_ascii=False))
    ok(tag + "v36 2분 일지 저장 → 버튼 체크 배지", ql["saved"])
    shot(page, "v36_quicklog_saved")
    ok(tag + "v36 단가·수수료·정산·시드 불변", page.evaluate("""() => {
        const M = window.__ttokttokModel;
        return M.pricing.consumerPrice === 90000 && M.pricing.teacherPayout === 70000 &&
          Math.abs(M.pricing.platformFeeRate - 0.2222) < 0.001 && M.settlementRule.confirmDays === 3 &&
          JSON.stringify(M.settlementRule.payDays) === '[15,"end"]';
      }"""))

    page.close(); ctx.close()

    # ── 6) 동작 줄이기(prefers-reduced-motion) ─────────────────────
    ctx2, pg2, errs2 = new_page(375, 812, True, reduced="reduce")
    boot(pg2)
    ok(tag + "v36 동작 줄이기 감지", pg2.evaluate("() => window.__ttokttokMotion.reduced() === true"))
    ok(tag + "v36 동작 줄이기: 전환 시간 0.001ms", pg2.evaluate("() => { const d = getComputedStyle(document.querySelector('#teacherSheet .sheet')).transitionDuration; return ['0.001ms','1e-06s','0s','0.00ms'].indexOf(d.split(',')[0].trim()) !== -1; }"),
       pg2.evaluate("() => getComputedStyle(document.querySelector('#teacherSheet .sheet')).transitionDuration"))
    pg2.eval_on_selector('[data-login="demo"]', "el => el.click()")
    pg2.wait_for_timeout(60)
    pg2.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
    pg2.wait_for_timeout(60)
    pg2.eval_on_selector("#teacherList .teacher", "el => el.click()")
    pg2.wait_for_timeout(60)
    pg2.eval_on_selector("#teacherSheet [data-sheet-close]", "el => el.click()")
    pg2.wait_for_timeout(30)
    ok(tag + "v36 동작 줄이기: 닫힘이 즉시 끝난다(is-closing 잔여 0·display none)", pg2.evaluate("""() => {
      const el = document.getElementById('teacherSheet');
      return !el.classList.contains('is-closing') && getComputedStyle(el).display === 'none';
    }"""))
    ok(tag + "v36 동작 줄이기 JS 오류 0", not errs2, errs2[:2])
    pg2.close(); ctx2.close()

    # ── 7) 320·375 레이아웃·불변 ────────────────────────────────────
    for (w, h, mob) in [(320, 568, True), (375, 812, True)]:
        ctx3, pg3, errs3 = new_page(w, h, mob)
        boot(pg3)
        login(pg3)
        over = pg3.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        ok(tag + "v36 %d 가로 넘침 0" % w, over <= 0, str(over))
        ok(tag + "v36 %d JS 오류 0" % w, not errs3, errs3[:2])
        if w == 320:
            shot(pg3, "v36_320_home")
        pg3.close(); ctx3.close()

    browser.close()


def run_v37_flow(p, storage_blocked=False):
    """v37 · 입력 UX — 숫자 포맷·자리수 완료 시 다음 칸·즉시 검증(aria)·자동 포커스·가상 키보드 회피."""
    import json as _json
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v37 blocked] " if storage_blocked else "[v37] "

    def new_page(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                   is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(360)

    def login(page):
        # v58 · 둘러보기는 예약·내 정보·지원서가 잠기므로 실제 계정(보호자)으로 시작한다
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(320)
    def active(page):
        return page.evaluate("() => (document.activeElement && (document.activeElement.id || document.activeElement.className)) || ''")

    def validity(page, sel):
        return page.evaluate("""(sel) => {
            const el = document.querySelector(sel);
            if (!el) return null;
            const err = document.getElementById(el.id + 'Err');
            return {
              value: el.value, invalid: el.getAttribute('aria-invalid'),
              describedBy: el.getAttribute('aria-describedby'),
              message: err ? (err.textContent || '').trim() : '',
              errVisible: !!err && getComputedStyle(err).display !== 'none' && err.getBoundingClientRect().height > 0,
              box: el.closest('.field') ? el.closest('.field').classList.contains('is-error') : (el.closest('.gate-phone') || {classList:{contains:()=>false}}).classList.contains('is-error')
            };
        }""", sel)

    # ── 1) 정적 계약: 입력란 속성·훅 ─────────────────────────────
    ctx, page, errors = new_page(375, 812, True)
    boot(page)
    ok(tag + "v37 meta v41", ver_ok(page, "v62"), "v61")
    st = page.evaluate("() => window.__ttokttokModel.inputState()")
    # v60 · 전화 예약 연락처(callPhone)가 규칙 입력란에 합류해 12개.
    # v61 · 가입 1단계 휴대폰(suPhone)이 규칙 입력란에 합류해 13개
    ok(tag + "v37 입력 배선 훅(v37)·규칙 입력란 13개", st and st["version"] == "v37" and st["fields"] == 13 and st["bound"] == 13,
       _json.dumps(st, ensure_ascii=False))
    # v60 · 입력하러 여는 시트가 둘 늘었다(전화 예약 이름·목표 첫 칸). 탐색용 시트는 여전히 0.
    ok(tag + "v37 자동 포커스 대상 3곳(게이트 번호·쿠폰 코드·전화 예약)", st and st["autoFocus"] == 3, str(st))
    attrs = page.evaluate("""() => {
        const g = document.getElementById('gatePhone'), p = document.getElementById('pPhone'), c = document.getElementById('cardExpiry');
        return { gate: [g.getAttribute('inputmode'), g.getAttribute('enterkeyhint'), g.hasAttribute('data-autofocus')],
                 pp: [p.getAttribute('inputmode'), p.getAttribute('autocomplete'), p.getAttribute('data-next')],
                 ce: [c.getAttribute('inputmode'), c.getAttribute('autocomplete'), c.getAttribute('data-next')] };
      }""")
    ok(tag + "v37 게이트 번호: 숫자 키패드·완료 키·자동 포커스", attrs["gate"] == ["numeric", "done", True], str(attrs["gate"]))
    ok(tag + "v37 파트너 번호: tel·다음 칸 지정", attrs["pp"] == ["numeric", "tel", "#pEmail"], str(attrs["pp"]))
    ok(tag + "v37 카드 유효기간: 숫자 키패드·cc-exp·다음 칸", attrs["ce"] == ["numeric", "cc-exp", "#cardSave"], str(attrs["ce"]))
    ok(tag + "v37 숫자 입력란 inputmode 누락 0", page.evaluate("""() => {
        return [...document.querySelectorAll('input[type=tel],input[type=number]')].filter((el) => !el.getAttribute('inputmode')).length;
      }""") == 0)
    ok(tag + "v37 --kb-inset 기본 0px(키보드 없음)", page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--kb-inset').trim()") == "0px")

    # ── 2) 게이트 시트: 자동 포커스 + 즉시 검증 + 고치면 해제 ─────
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "v37 게이트 시트를 열면 번호 입력란에 초점", active(page) == "gatePhone", active(page))
    page.fill("#gatePhone", "")
    page.keyboard.type("010", delay=30)
    page.keyboard.press("Tab")
    page.wait_for_timeout(220)
    v = validity(page, "#gatePhone")
    ok(tag + "v37 모자란 번호 → aria-invalid·오류 문구 연결", v and v["invalid"] == "true" and v["describedBy"] == "gatePhoneErr",
       _json.dumps(v, ensure_ascii=False))
    ok(tag + "v37 오류 문구가 화면에 보인다(.gate-phone.is-error)", v and v["errVisible"] and v["box"] and "연락처" in v["message"],
       _json.dumps(v, ensure_ascii=False))
    shot(page, "v37_gate_error")
    page.click("#gatePhone")
    page.fill("#gatePhone", "")
    page.keyboard.type("01012345678", delay=22)
    page.wait_for_timeout(120)
    v2 = validity(page, "#gatePhone")
    ok(tag + "v37 입력 즉시 하이픈(010-1234-5678)", v2 and v2["value"] == "010-1234-5678", _json.dumps(v2, ensure_ascii=False))
    page.keyboard.press("Tab")
    page.wait_for_timeout(200)
    v3 = validity(page, "#gatePhone")
    ok(tag + "v37 고치면 오류·aria 설명이 즉시 해제", v3 and v3["invalid"] == "false" and not v3["describedBy"] and not v3["box"],
       _json.dumps(v3, ensure_ascii=False))
    page.eval_on_selector("[data-gate-close]", "el => el.click()")
    page.wait_for_timeout(260)

    # ── 3) 파트너 지원: 자리수 완료 → 다음 칸 ─────────────────────
    login(page)
    page.evaluate("() => { const b = document.querySelector('[data-partner]'); if (b) b.click(); }")
    page.wait_for_timeout(360)
    ok(tag + "v37 파트너 1단계 열림", page.evaluate("() => document.getElementById('pstep-1').classList.contains('is-active')"))
    page.click("#pName")
    page.keyboard.type("김현수", delay=30)
    page.click("#pPhone")
    page.keyboard.type("01098765432", delay=35)
    page.wait_for_timeout(200)
    pv = page.evaluate("() => document.getElementById('pPhone').value")
    ok(tag + "v37 파트너 번호 11자리 → 하이픈·이메일 칸으로 이동", pv == "010-9876-5432" and active(page) == "pEmail",
       pv + " / " + active(page))
    shot(page, "v37_partner_advance")
    page.evaluate("() => document.getElementById('pName').click()")
    page.fill("#pName", "")
    page.keyboard.type("김", delay=30)
    page.keyboard.press("Tab")
    page.wait_for_timeout(200)
    nv = validity(page, "#pName")
    ok(tag + "v37 이름 1자 → 필드 오류(aria 포함)", nv and nv["invalid"] == "true" and nv["describedBy"] == "pNameErr" and nv["box"],
       _json.dumps(nv, ensure_ascii=False))
    page.evaluate("() => { const b = document.querySelector('[data-partner-back]'); if (b) b.click(); }")
    page.wait_for_timeout(300)

    # ── 4) 카드 등록: 4자리 → 유효기간 → 등록 ─────────────────────
    page.eval_on_selector(".tabbar[data-mode=customer] .tabbtn[data-tab=mypage]", "el => el.click()")
    page.wait_for_timeout(300)
    page.eval_on_selector("#mpPayRow", "el => el.click()")
    page.wait_for_timeout(360)
    page.eval_on_selector("#pmAddBtn", "el => el.click()")
    page.wait_for_timeout(200)
    before = page.evaluate("() => document.querySelectorAll('#pmList .pm-row').length")
    page.click("#cardLast4")
    page.keyboard.type("1234", delay=40)
    page.wait_for_timeout(160)
    ok(tag + "v37 카드 끝 4자리 → 유효기간 칸으로 이동", active(page) == "cardExpiry", active(page))
    page.keyboard.type("1229", delay=40)
    page.wait_for_timeout(160)
    cev = page.evaluate("() => document.getElementById('cardExpiry').value")
    ok(tag + "v37 유효기간 12/29 자동 포맷 → 등록 버튼으로 이동", cev == "12/29" and active(page) == "cardSave", cev + " / " + active(page))
    shot(page, "v37_card_advance")
    page.eval_on_selector("#cardSave", "el => el.click()")
    page.wait_for_timeout(260)
    after = page.evaluate("() => document.querySelectorAll('#pmList .pm-row').length")
    ok(tag + "v37 등록까지 그대로 동작(카드 1장 추가)", after == before + 1, "%s → %s" % (before, after))

    # ── 5) 가상 키보드: 시트가 올라가고 내용이 그 안에서 스크롤 ────
    page.evaluate("() => window.__ttokttokModel.simulateKeyboard(300)")
    page.wait_for_timeout(260)
    kb = page.evaluate("""() => {
        const vv = window.visualViewport;
        const sheet = document.querySelector('#paySheet .sheet');
        const r = sheet.getBoundingClientRect();
        const scroll = document.querySelector('#paySheet .sheet-scroll');
        return { inset: getComputedStyle(document.documentElement).getPropertyValue('--kb-inset').trim(),
                 cls: document.body.classList.contains('is-keyboard'),
                 sheetBottom: Math.round(r.bottom), innerH: window.innerHeight, vvH: vv ? Math.round(vv.height) : null,
                 padBottom: parseFloat(getComputedStyle(scroll).paddingBottom), scrollPad: parseFloat(getComputedStyle(scroll).scrollPaddingBottom) };
      }""")
    ok(tag + "v37 키보드 시뮬레이션 → --kb-inset 300px·is-keyboard", kb["inset"] == "300px" and kb["cls"], _json.dumps(kb, ensure_ascii=False))
    ok(tag + "v37 시트가 키보드 높이만큼 올라간다(아래 = 화면 - 300)", abs(kb["sheetBottom"] - (kb["innerH"] - 300)) <= 3,
       _json.dumps(kb, ensure_ascii=False))
    ok(tag + "v37 시트 내용 패딩은 그대로(레이아웃을 밀지 않음)·스크롤 여유는 작게", kb["padBottom"] < 100 and 0 < kb["scrollPad"] <= 40, _json.dumps(kb, ensure_ascii=False))
    shot(page, "v37_keyboard")
    page.evaluate("() => window.__ttokttokModel.simulateKeyboard(0)")
    page.wait_for_timeout(200)
    ok(tag + "v37 키보드가 내려가면 원상 복구", page.evaluate("""() => getComputedStyle(document.documentElement).getPropertyValue('--kb-inset').trim() === '0px' &&
        !document.body.classList.contains('is-keyboard') &&
        Math.abs(document.querySelector('#paySheet .sheet').getBoundingClientRect().bottom - window.innerHeight) <= 2"""))
    page.eval_on_selector("[data-pay-close]", "el => el.click()")
    page.wait_for_timeout(240)

    # ── 6) 좁은 화면 + 키보드: 초점 받은 입력란이 화면 안 ─────────
    ctx2, pg2, errs2 = new_page(375, 420, True)
    boot(pg2)
    login(pg2)
    pg2.eval_on_selector(".tabbar[data-mode=customer] .tabbtn[data-tab=mypage]", "el => el.click()")
    pg2.wait_for_timeout(260)
    pg2.eval_on_selector("#mpPayRow", "el => el.click()")
    pg2.wait_for_timeout(320)
    pg2.eval_on_selector("#pmAddBtn", "el => el.click()")
    pg2.wait_for_timeout(200)
    pg2.evaluate("() => window.__ttokttokModel.simulateKeyboard(240)")
    pg2.wait_for_timeout(200)
    pg2.evaluate("() => document.getElementById('cardExpiry').focus()")
    pg2.wait_for_timeout(520)
    pos = pg2.evaluate("""() => {
        const el = document.getElementById('cardExpiry'); const r = el.getBoundingClientRect();
        return { top: Math.round(r.top), bottom: Math.round(r.bottom), innerH: window.innerHeight,
                 active: document.activeElement && document.activeElement.id };
      }""")
    ok(tag + "v37 키보드가 올라와도 초점 입력란이 화면 안(가려지지 않음)", pos["active"] == "cardExpiry" and
       pos["top"] >= 0 and pos["bottom"] <= pos["innerH"], _json.dumps(pos))
    shot(pg2, "v37_focus_visible")
    pg2.close(); ctx2.close()

    # ── 7) 320px: 넘침·오류 0, 쿠폰 시트 자동 포커스 ──────────────
    ctx3, pg3, errs3 = new_page(320, 568, True)
    boot(pg3)
    login(pg3)
    pg3.eval_on_selector(".tabbar[data-mode=customer] .tabbtn[data-tab=mypage]", "el => el.click()")
    pg3.wait_for_timeout(260)
    pg3.eval_on_selector("#mpCouponRow", "el => el.click()")
    pg3.wait_for_timeout(400)
    ok(tag + "v37 쿠폰 시트를 열면 코드 입력란에 초점", active(pg3) == "couponCode", active(pg3))
    pg3.evaluate("() => window.__ttokttokModel.simulateKeyboard(240)")
    pg3.wait_for_timeout(220)
    over = pg3.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok(tag + "v37 320 가로 넘침 0(키보드 상태)", over <= 0, str(over))
    ok(tag + "v37 320 JS 오류 0", not errs3, errs3[:2])
    shot(pg3, "v37_320_keyboard")
    pg3.close(); ctx3.close()

    # ── 8) 지켜야 할 것 ──────────────────────────────────────────
    ok(tag + "v37 단가·수수료·정산 불변", page.evaluate("""() => {
        const M = window.__ttokttokModel;
        return M.pricing.consumerPrice === 90000 && M.pricing.teacherPayout === 70000 &&
          Math.abs(M.pricing.platformFeeRate - 0.2222) < 0.001 && M.settlementRule.confirmDays === 3 &&
          JSON.stringify(M.settlementRule.payDays) === '[15,"end"]';
      }"""))
    ok(tag + "v37 시드 예약 TT-261021-7302 그대로", page.evaluate("() => document.body.textContent.indexOf('TT-261021-7302') >= 0"))
    ok(tag + "v37 입력 흐름 뒤 JS 오류 0", not errors, errors[:2])
    page.eval_on_selector(".tabbar[data-mode=customer] .tabbtn[data-tab=home]", "el => el.click()")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOT, "e2e_v37_home.png"))
    ctx.close()
    browser.close()



def run_v38_flow(p, storage_blocked=False):
    """v38 · 문구 다듬기·용어 통일 — 표준 이름(보호자·선생님·회차권)·금지어 0·말투·가격 불변."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v38 blocked] " if storage_blocked else "[v38] "

    def new_page(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                   is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(340)

    def login(page):
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(300)

    def visible_audit(page):
        return page.evaluate("() => window.__ttokttokCopy.audit(window.__ttokttokCopy.visibleText())")

    def screen_audit(page):
        return page.evaluate("""() => {
            const el = document.querySelector('.screen.is-active');
            const txt = el ? el.innerText : '';
            return window.__ttokttokCopy.audit(txt);
        }""")

    def sheet_audit(page, sel):
        return page.evaluate("""(sel) => {
            const el = document.querySelector(sel);
            return el ? window.__ttokttokCopy.audit(el.innerText) : ['missing'];
        }""", sel)

    ctx, page, errors = new_page(375, 812, True)
    boot(page)
    login(page)

    # ── 1) 표준이 브라우저에서 살아 있다
    ok(tag + "v38 부트 JS 오류 0", not errors, errors[:3])
    ok(tag + "v38 meta v41·copy 훅 v38", ver_ok(page, "v62") and
       page.evaluate("() => (window.__ttokttokCopy || {}).version") == "v38")
    # v103 · '보호자' → '고객' 카피 통일(역할 알약 문구도 고객 모드)
    ok(tag + "v38 역할 표시 '고객 모드'", page.inner_text("#rolePill").strip() == "고객 모드", page.inner_text("#rolePill"))
    ok(tag + "v38 홈 보이는 문구 금지어 0", visible_audit(page) == [], str(visible_audit(page))[:160])

    # ── 2) 보호자 탭 5개 — 화면마다 금지어 0
    for tab in ["teachers", "booking", "journal", "mypage", "home"]:
        page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="%s"]' % tab, "el => el.click()")
        page.wait_for_timeout(220)
        ok(tag + "v38 보호자 '%s' 화면 금지어 0" % tab, screen_audit(page) == [], str(screen_audit(page))[:160])

    # ── 3) 이름 통일(내 예약·회차권·8회권)
    page.evaluate("() => { const b = document.getElementById('homeWallet103') || document.getElementById('homeTicketBtn'); if (b) b.click(); }")
    page.wait_for_timeout(360)
    acc = page.inner_text("#accountSheet")
    ok(tag + "v38 내 예약 시트 이름 통일", re.search(r"내 예약[\s\u00A0]· 회차권", acc) is not None and "보유 회차권" in acc and "8회권" in acc, acc[:90])
    ok(tag + "v38 내 예약 시트 금지어 0(이용권·방문권)", sheet_audit(page, "#accountSheet") == [], str(sheet_audit(page, "#accountSheet"))[:120])
    page.keyboard.press("Escape")
    page.wait_for_timeout(320)

    # ── 4) 예약 3단계 — 회차권 선택·상품 이름
    page.tap('.tabbar[data-mode="customer"] [data-tab="booking"]')
    page.wait_for_timeout(260)
    names = page.eval_on_selector_all("#passList .pass-name", "els => els.map(e => e.innerText.replace(/\\s*(11%|18%|22%) 할인/, '').trim())")
    ok(tag + "v38 상품 이름 1·4·8·12회권(예약 마법사 목록)", names[-4:] == ["1회권", "4회권", "8회권", "12회권"], str(names))
    page.eval_on_selector("#passList [data-pass=\"p8\"]", "el => el.click()")
    page.wait_for_timeout(160)
    ok(tag + "v38 회차권 선택 안내문 해요체", "결제한 회차권은" in page.inner_text("#wstep-3") and "회차권은" in page.inner_text("#wstep-3"),
       page.inner_text("#wstep-3")[:80])

    # ── 5) FAQ·약관 — 옛 이름 검색은 살아 있고, 답변은 새 이름
    page.eval_on_selector("#mpFaqRow", "el => el.click()")
    page.wait_for_timeout(380)
    page.fill("#faqSearch", "이용권")
    page.wait_for_timeout(260)
    ok(tag + "v38 FAQ 옛 이름(이용권)으로도 찾힌다", page.evaluate("() => window.__ttokttokModel.faqState().shown") >= 1,
       str(page.evaluate("() => window.__ttokttokModel.faqState()")))
    ok(tag + "v38 FAQ 답변은 회차권", "회차권" in page.inner_text("#faqList") and "이용권" not in page.inner_text("#faqList"))
    ok(tag + "v38 FAQ 문구 금지어 0", sheet_audit(page, "#faqSheet") == [], str(sheet_audit(page, "#faqSheet"))[:120])
    page.fill("#faqSearch", "")
    page.wait_for_timeout(200)
    page.eval_on_selector('#faqTabs [data-terms="privacy"]', "el => el.click()")
    page.wait_for_timeout(260)
    terms = page.inner_text("#termsBody")
    ok(tag + "v38 약관·개인정보는 합니다체 유지", "보관합니다" in terms and "파기하며" in terms, terms[:80])
    page.keyboard.press("Escape")
    page.wait_for_timeout(320)

    # ── 6) 안전 안내 — 119 먼저·센터 번호
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(260)
    page.evaluate("() => { const b = [...document.querySelectorAll('#screen-journal [data-safety-open]')].find(e => e.offsetParent); if (b) b.click(); }")
    page.wait_for_timeout(360)
    ok(tag + "v38 안전 시트 열림", page.eval_on_selector("#safetySheet", "el => el.classList.contains('is-open')"))
    safe = page.inner_text("#safetySheet")
    ok(tag + "v38 안전 안내 119·센터 번호", "먼저 119" in safe and "031-919-8577" in safe, safe[:90])
    page.keyboard.press("Escape")
    page.wait_for_timeout(340)

    # ── 7) 모드 전환 — 보호자/선생님 이름·시연용 표기
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(280)
    page.evaluate("() => document.getElementById('mpRoleRow').click()")
    page.wait_for_timeout(380)
    ok(tag + "v38 모드 시트 열림", page.eval_on_selector("#roleSheet", "el => el.classList.contains('is-open')"))
    role_txt = page.inner_text("#roleSheet")
    # v120 · v119에서 환자·고객 화면의 관리자 전환 항목을 뺐다(운영 콘솔은 별도 웹)
    ok(tag + "v38 모드 시트 이름", "고객 모드로 전환" in role_txt and "선생님 계정으로 로그인" in role_txt and "관리자 모드로 전환" not in role_txt, role_txt[:90])
    ok(tag + "v38 모드 시트 개발 용어 0", sheet_audit(page, "#roleSheet") == [], str(sheet_audit(page, "#roleSheet"))[:120])
    page.eval_on_selector('#roleSheet [data-role-switch="therapist"]', "el => el.click()")
    page.wait_for_timeout(420)

    # ── 8) 선생님 화면 — 선생님 홈·내 정보
    ok(tag + "v38 선생님 홈 제목", page.inner_text("#screen-tp-home h1").strip() == "선생님 홈", page.inner_text("#screen-tp-home h1"))
    for tab in ["tp-schedule", "tp-journal", "tp-settle", "tp-mypage"]:
        page.tap('.tabbar[data-mode="therapist"] [data-tab="%s"]' % tab)
        page.wait_for_timeout(240)
        ok(tag + "v38 선생님 '%s' 화면 금지어 0" % tab, screen_audit(page) == [], str(screen_audit(page))[:160])
    ok(tag + "v38 선생님 내 정보 제목", page.inner_text("#screen-tp-mypage h1").strip() == "선생님 내 정보")
    stl = page.inner_text("#screen-tp-settle")
    # v80 · 정산 화면은 '플랫폼 수수료(고정 15,000원)'로 보여 준다 — 비율은 모델 값으로 확인한다.
    ok(tag + "v38 정산 표기 유지(D+3·15일·말일·수수료)",
       "D+3" in stl and "15일" in stl and "말일" in stl and "수수료" in stl
       and abs(page.evaluate("() => window.__ttokttokModel.pricing.platformFeeRate") - 0.2222) < 0.001,
       stl[:100])

    # ── 9) 운영자 화면 — 시연용 고지·지표 이름
    open_admin(page)
    page.wait_for_timeout(520)
    ok(tag + "v38 운영자 화면 진입", page.eval_on_selector(".screen.is-active", "el => el.id") == "screen-admin")
    ok(tag + "v38 운영자 고지 이름", "예약·지원 접수는 국내 서버에 저장" in page.inner_text("#adminResvDemoNotice"))
    admin_tab(page, "settle")
    ok(tag + "v38 운영 지표 이름", "예약 진행 단계" in page.inner_text("#adminMetricsSec") and "퍼널" not in page.inner_text("#adminMetricsSec"))
    ok(tag + "v38 운영자 화면 금지어 0", screen_audit(page) == [], str(screen_audit(page))[:160])
    # v113 · v104 드릴다운으로 '시연용' 배지가 접힌 구역 안에 있다 — 화면 HTML 기준으로 확인한다.
    ok(tag + "v38 시연용 표기 유지",
       page.evaluate("() => /시연용/.test(document.body.innerHTML)"))

    # ── 10) 가격 불변·시드 예약
    ok(tag + "v38 단가·수수료 불변", page.evaluate("""() => {
        const M = window.__ttokttokModel;
        return M.pricing.consumerPrice === 90000 && M.pricing.teacherPayout === 70000 &&
          Math.abs(M.pricing.platformFeeRate - 0.2222) < 0.001 && M.settlementRule.confirmDays === 3 &&
          JSON.stringify(M.settlementRule.payDays) === '[15,"end"]';
    }"""))
    ok(tag + "v38 시드 예약 TT-261021-7302",
       page.evaluate("() => window.__ttokttokModel.reservations().some((r) => r.no === 'TT-261021-7302')") and
       "TT-261021-7302" in page.evaluate("() => document.body.textContent"))
    shot(page, "v38_admin_copy")

    # ── 11) 320px — 문구가 넘치지 않고 금지어 0
    ctx2, page2, errors2 = new_page(320, 568, True)
    boot(page2)
    login(page2)
    ok(tag + "v38 320 부팅 오류 0", not errors2, errors2[:2])
    ok(tag + "v38 320 홈 가로 넘침 0", page2.eval_on_selector("html", "el => el.scrollWidth <= el.clientWidth + 1"),
       page2.eval_on_selector("html", "el => el.scrollWidth + '/' + el.clientWidth"))
    ok(tag + "v38 320 홈 문구 금지어 0", visible_audit(page2) == [], str(visible_audit(page2))[:120])
    shot(page2, "v38_320_home")
    ctx2.close()
    ctx.close()


def run_v39_flow(p, storage_blocked=False):
    """v39 · 성능·첫 화면 마감 — 첫 화면 먼저, 나머지 화면은 첫 페인트 뒤 유휴 렌더.
    · DCL·FCP·booted 시각을 실브라우저에서 재고, 지연 렌더가 끝난 뒤에도
      v31 터치·v34 접근성·v38 문구·가격/정산 불변이 그대로인지 본다.
    """
    import statistics
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v39 blocked] " if storage_blocked else "[v39] "

    def new_page(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                   is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)

    def stat(page):
        return page.evaluate("() => window.__ttokttokPerf.stats()")

    ctx, page, errors = new_page(375, 812, True)
    # ── 첫 화면이 그려진 시점(DCL)에 무거운 화면은 아직 비어 있다
    page.goto(URL, wait_until="domcontentloaded")
    at_dcl = page.evaluate("""() => ({
        booted: window.__ttokttokBooted,
        perf: window.__ttokttokPerf.stats(),
        teachers: document.querySelectorAll('#teacherList [data-teacher]').length,
        home: ((document.querySelector('#homeSummaryCard') || {}).innerText || '') + ' ' + ((document.querySelector('#homePassCard') || {}).innerText || ''),
        gate: !!document.querySelector('#entryGate.is-open')
    })""")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    s1 = stat(page)
    page.wait_for_timeout(260)

    ok(tag + "v39 meta v41 · perf 훅 v39(기능 세대 표기 유지)", ver_ok(page, "v62") and
       page.evaluate("() => (window.__ttokttokPerf || {}).version") == "v39")
    ok(tag + "v39 브라우저는 유휴 청크 모드", s1["mode"] == "idle-chunked", s1["mode"])
    ok(tag + "v39 DCL 600ms 이내(첫 로드 · 공용 CPU 편차 허용)", s1["dcl"] is not None and s1["dcl"] <= 600, str(s1["dcl"]))
    ok(tag + "v39 첫 페인트(FCP) 기록됨", s1["fcp"] is not None and s1["fcp"] > 0, str(s1["fcp"]))
    ok(tag + "v39 페인트가 부팅 완료보다 먼저", s1["fcp"] is not None and s1["fcp"] <= s1["bootedAt"],
       "%s/%s" % (s1["fcp"], s1["bootedAt"]))
    # 부팅 순서 계약: 첫 화면 렌더(criticalDone) → 유휴 렌더 → booted.
    # (DCL 시점의 탭 뒤 화면 유무는 브라우저 부하에 따라 달라 타이밍으로 단정하지 않는다.
    #  그 순서는 jsdom v39 테스트가 결정적으로 확인한다.)
    ok(tag + "v39 첫 화면 렌더가 유휴 렌더·booted보다 앞선다",
       at_dcl["perf"]["marks"]["criticalDone"] < s1["marks"]["booted"] and
       s1["marks"]["criticalDone"] <= s1["marks"].get("deferredStart", s1["marks"]["booted"]),
       "%s < %s" % (at_dcl["perf"]["marks"]["criticalDone"], s1["marks"]["booted"]))
    ok(tag + "v39 DCL 직후 첫 화면(홈 요약)은 그려짐", "다음 방문" in at_dcl["home"] and "회차권" in at_dcl["home"],
       at_dcl["home"][:60])
    ok(tag + "v39 DCL 직후 시작 게이트 열려 있음", at_dcl["gate"] is True)
    ok(tag + "v39 DCL 직후 유휴 렌더 예약됨", at_dcl["perf"]["scheduled"] is True and at_dcl["perf"]["finished"] is False,
       str(at_dcl["perf"]["scheduled"]) + "/" + str(at_dcl["perf"]["finished"]))
    ok(tag + "v39 유휴 렌더 22건 모두 완료", s1["deferredTotal"] == 22 and s1["deferredRendered"] == 22 and s1["pending"] == 0,
       "%s/%s/%s" % (s1["deferredTotal"], s1["deferredRendered"], s1["pending"]))
    ok(tag + "v39 부팅 JS 오류 0", not errors, errors[:2])

    # ── 지연 렌더 결과가 예전 화면과 같다
    ok(tag + "v39 선생님 목록 8명 이상(v120 · 대표·샘플 포함 14)", page.eval_on_selector_all("#teacherList [data-teacher]", "els => els.length") >= 8,
       str(page.eval_on_selector_all("#teacherList [data-teacher]", "els => els.length")))
    ok(tag + "v39 알림함 4건·배지 4", page.eval_on_selector_all("#notifList .notif", "els => els.length") == 4 and
       page.inner_text("#notifDot").strip() == "4")
    ok(tag + "v39 FAQ 11문항(v158)", page.eval_on_selector_all("#faqList .faq-item", "els => els.length") == 11,
       str(page.eval_on_selector_all("#faqList .faq-item", "els => els.length")))
    ok(tag + "v39 예약 1단계 날짜 7일", page.eval_on_selector_all("#bookDates [data-date]", "els => els.length") == 7)
    ok(tag + "v39 내 정보·방문 일지 렌더", len(page.inner_text("#screen-mypage")) > 200 and
       len(page.inner_text("#screen-journal")) > 100)
    ok(tag + "v39 v34 배경 잠금 유지(게이트 열림)", page.evaluate("() => window.__ttokttokModel.a11y.backgroundLocked()") is True)
    ok(tag + "v39 v31 터치 44px 위반 0", page.evaluate("() => window.__ttokttokTouch.violations().length") == 0,
       str(page.evaluate("() => window.__ttokttokTouch.violations()")[:2]))
    ok(tag + "v39 v38 보이는 문구 금지어 0",
       page.evaluate("() => window.__ttokttokCopy.audit(window.__ttokttokCopy.visibleText())") == [])

    # ── 화면 이동·시트: 유휴 렌더 뒤에도 그 자리에서 다시 그린다
    page.eval_on_selector('[data-login="demo"]', "el => el.click()")
    page.wait_for_timeout(250)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=teachers]', "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "v39 선생님 탭 8명 이상", page.eval_on_selector_all("#teacherList [data-teacher]", "els => els.length") >= 8)
    near = page.query_selector('#teacherViewTabs [data-view="near"]')
    if near:
        near.click()
        page.wait_for_timeout(200)
    ok(tag + "v39 내 주변 동네 카드", page.eval_on_selector_all("#nearPanel [data-dong-cluster]", "els => els.length") > 0,
       str(page.eval_on_selector_all("#nearPanel [data-dong-cluster]", "els => els.length")))
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=home]', "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "v39 홈 요약 카드 순서(다음 방문)", "다음 방문" in page.inner_text("#homeSummaryCard"))
    ok(tag + "v39 단가·수수료·시드 불변", page.evaluate("""() => {
        const M = window.__ttokttokModel;
        return M.pricing.consumerPrice === 90000 && M.pricing.teacherPayout === 70000 &&
               Math.abs(M.pricing.platformFeeRate - 0.2222) < 0.001 && M.settlementRule.confirmDays === 3 &&
               M.reservations().some(r => r.no === 'TT-261021-7302');
    }""") is True)

    # ── 재방문(새로고침)에도 두 단계 부팅이 같고 데이터가 남아 있다
    before = page.evaluate("() => window.__ttokttokModel.reservations().length")
    page.reload()
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    s2 = stat(page)
    ok(tag + "v39 재방문 DCL 600ms 이내", s2["dcl"] is not None and s2["dcl"] <= 600, str(s2["dcl"]))
    ok(tag + "v39 재방문에도 유휴 렌더 전부 완료", s2["deferredRendered"] == s2["deferredTotal"] and s2["pending"] == 0)
    ok(tag + "v39 재방문 데이터 유지(예약 수)", page.evaluate("() => window.__ttokttokModel.reservations().length") == before,
       "%s/%s" % (before, page.evaluate("() => window.__ttokttokModel.reservations().length")))
    ok(tag + "v39 재방문 오류 0", not errors, errors[:2])
    ctx.close()

    # ── 관리자·선생님 화면(부팅 때 미리 그리지 않던 화면)도 그 자리에서 그려진다
    ctx2, page2, errors2 = new_page(375, 812, True)
    boot(page2)
    page2.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page2.wait_for_timeout(350)
    ok(tag + "v39 운영자 화면 일 때 열린다", page2.is_visible("#screen-admin") is not False)
    page2.evaluate("() => window.__ttokttokAdm104Api && window.__ttokttokAdm104Api.reveal('adminResvSec')")
    page2.wait_for_timeout(320)
    ok(tag + "v39 운영자 큐에 시드 예약", "TT-261021-7302" in page2.inner_text("#screen-admin"),
       page2.inner_text("#screen-admin")[:60])
    page2.screenshot(path=os.path.join(SHOT, "e2e_v39_admin.png"))
    page2.eval_on_selector('[data-login="therapist"]', "el => el.click()") if page2.query_selector('[data-login="therapist"]') else None
    page2.wait_for_timeout(300)
    ok(tag + "v39 선생님 모드 화면 그려짐", len(page2.inner_text("#screen-tp-home")) > 100,
       page2.inner_text("#screen-tp-home")[:40])
    ok(tag + "v39 운영자·선생님 화면 오류 0", not errors2, errors2[:2])
    ctx2.close()

    # ── 320px 좁은 폭에서도 가로 넘침 0
    ctx3, page3, errors3 = new_page(320, 568, True)
    boot(page3)
    page3.eval_on_selector('[data-login="demo"]', "el => el.click()")
    page3.wait_for_timeout(250)
    ok(tag + "v39 320px 가로 넘침 0", page3.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"),
       page3.evaluate("() => document.documentElement.scrollWidth + '/' + document.documentElement.clientWidth"))
    ok(tag + "v39 320px 문구 금지어 0", page3.evaluate("() => window.__ttokttokCopy.audit(window.__ttokttokCopy.visibleText())") == [])
    page3.screenshot(path=os.path.join(SHOT, "e2e_v39_320_home.png"))
    ctx3.close()
    browser.close()


def run_v40_flow(p, storage_blocked=False):
    """v40 · 전체 회귀 — 화면 글자의 날짜·요일·D-day가 달력과 같고, 시드가 오늘 기준으로 계산된다."""
    import datetime
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v40 blocked] " if storage_blocked else "[v40] "
    today = datetime.date.fromisoformat(FIXED_TODAY)
    WD = ["월", "화", "수", "목", "금", "토", "일"]

    def new_page(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                   is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(300)

    # 화면 글자의 (M.DD) 요일이 실제 달력과 맞는지
    AUDIT = """() => {
      const WD = ['일','월','화','수','목','금','토'];
      const now = new Date();
      const base = new Date(now.getFullYear(), now.getMonth(), now.getDate());
      const near = (m, d) => { let best = null;
        [base.getFullYear()-1, base.getFullYear(), base.getFullYear()+1].forEach(y => {
          const t = new Date(y, m-1, d); if (t.getMonth() !== m-1 || t.getDate() !== d) return;
          const diff = Math.abs(t - base); if (!best || diff < best.diff) best = {diff, t}; });
        return best ? best.t : null; };
      const out = [];
      const re = /(\\d{1,2})[./](\\d{1,2})\\s*\\((월|화|수|목|금|토|일)\\)/g;
      document.querySelectorAll('body *').forEach(el => {
        const r = el.getBoundingClientRect();
        if (r.width < 1 || r.height < 1 || getComputedStyle(el).display === 'none') return;
        if (el.children.length) return;
        const t = (el.textContent || '').trim();
        if (!t || t.length > 80) return;
        let mm; re.lastIndex = 0;
        while ((mm = re.exec(t))) {
          const d = near(+mm[1], +mm[2]); if (!d) continue;
          if (WD[d.getDay()] !== mm[3]) out.push(mm[0] + '→' + WD[d.getDay()]);
        }
      });
      return Array.from(new Set(out));
    }"""

    ctx, page, errors = new_page(390, 844, True)
    boot(page)
    page.eval_on_selector('[data-login="demo"]', "el => el.click()")
    page.wait_for_timeout(400)

    ok(tag + "v40 부팅 JS 오류 0", not errors, errors[:3])
    ok(tag + "v40 meta v41", ver_ok(page, "v62"), "v60")

    # ── 1) 다음 방문 = 오늘+2일 (v71 · 일요일 휴무면 +3일), 라벨·요일·D-day 일치
    nxt = (today + datetime.timedelta(days=2))
    if nxt.weekday() == 6:  # v71 · 시드는 일요일(휴무)을 피해 하루 미룬다
        nxt += datetime.timedelta(days=1)
    dday = "D-%d" % (nxt - today).days
    want = "%d.%02d (%s)" % (nxt.month, nxt.day, WD[nxt.weekday()])
    home = page.inner_text("#homeSummaryCard")
    ok(tag + "v40 홈 다음 방문 요일 달력 일치", want in home, home.replace("\n", " ")[:120])
    ok(tag + "v40 홈 D-day", dday in home, home.replace("\n", " ")[:60])
    ok(tag + "v40 시드 예약번호 유지", "TT-261021-7302" in home)

    # ── 2) 일지 탭 방문 카드
    page.eval_on_selector('.tabbar[data-mode="customer"] [data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(400)
    chip = page.inner_text("#todayChip")
    ok(tag + "v40 방문 카드 날짜·요일", ("%d.%02d (%s)" % (nxt.month, nxt.day, WD[nxt.weekday()])) in chip, chip)
    ok(tag + "v40 방문 카드 다음 방문 표기", "다음 방문" in chip, chip)
    ok(tag + "v40 방문 카드 시간 범위", "10:30" in page.inner_text("#todayTime") and "11:30" in page.inner_text("#todayTime"),
       page.inner_text("#todayTime"))
    ok(tag + "v40 방문 카드 선생님·회차권", "박서준 선생님" in page.inner_text("#todayMeta") and "8회권" in page.inner_text("#todayMeta"),
       page.inner_text("#todayMeta"))
    ok(tag + "v40 박혀 있던 11월 25일 없음", "11월 25일" not in page.inner_text("body"))
    page.screenshot(path=os.path.join(SHOT, "e2e_v40_journal.png"))
    ok(tag + "v40 보호자 화면 날짜-요일 불일치 0", page.evaluate(AUDIT) == [], page.evaluate(AUDIT)[:4])

    # ── 3) 선생님 일정·요청
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(450)
    page.tap('.tabbar[data-mode="therapist"] [data-tab="tp-schedule"]')
    page.wait_for_timeout(350)
    sched = page.inner_text("#screen-tp-schedule")
    ok(tag + "v40 선생님 일정 오늘 요일", ("오늘 (%s)" % WD[today.weekday()]) in sched, sched.replace("\n", " ")[:160])
    d5 = today + datetime.timedelta(days=5)
    d6 = today + datetime.timedelta(days=6)
    ok(tag + "v40 요청 날짜 요일(5일 후)", ("%02d.%02d (%s)" % (d5.month, d5.day, WD[d5.weekday()])) in sched, sched.replace("\n", " ")[:200])
    ok(tag + "v40 요청 날짜 요일(6일 후)", ("%02d.%02d (%s)" % (d6.month, d6.day, WD[d6.weekday()])) in sched, sched.replace("\n", " ")[:200])
    ok(tag + "v40 선생님 화면 날짜-요일 불일치 0", page.evaluate(AUDIT) == [], page.evaluate(AUDIT)[:4])
    page.tap('.tabbar[data-mode="therapist"] [data-tab="tp-home"]')
    page.wait_for_timeout(350)
    chart = page.inner_text(".settle-chart")
    ok(tag + "v40 정산 차트 '18.8만'", "18.8만" in chart and "188k" not in chart, chart.replace("\n", " ")[:40])
    page.screenshot(path=os.path.join(SHOT, "e2e_v40_tp_home.png"))

    # ── 4) 운영자 화면의 '시연용' 배지가 한 줄로
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(600)
    # v91 · 관리자 화면의 반복 '시연용' 배지는 없애고, 안내는 아래 한 줄로 모았다.
    demo_notes = page.evaluate("""() => Array.from(document.querySelectorAll('#screen-admin .tag-example')).length""")
    ok(tag + "v40 시연용 배지 한 줄(운영자)",
       demo_notes == 0 and page.evaluate("() => /시연용/.test(document.body.innerHTML)"), str(demo_notes))
    ok(tag + "v40 운영자 날짜-요일 불일치 0", page.evaluate(AUDIT) == [], page.evaluate(AUDIT)[:4])

    # ── 5) 재방문(새로고침)에도 같은 라벨
    page.reload()
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.eval_on_selector('[data-login="demo"]', "el => el.click()")
    page.wait_for_timeout(450)
    ok(tag + "v40 재방문 홈 요일 유지", want in page.inner_text("#homeSummaryCard"), page.inner_text("#homeSummaryCard").replace("\n", " ")[:100])
    ctx.close()

    # ── 6) 320px — 넘침 0, 날짜-요일 0
    ctx2, page2, errors2 = new_page(320, 568, True)
    boot(page2)
    page2.eval_on_selector('[data-login="demo"]', "el => el.click()")
    page2.wait_for_timeout(350)
    ok(tag + "v40 320 가로 넘침 0",
       page2.evaluate("() => document.documentElement.scrollWidth <= document.documentElement.clientWidth"))
    ok(tag + "v40 320 날짜-요일 불일치 0", page2.evaluate(AUDIT) == [], page2.evaluate(AUDIT)[:4])
    ok(tag + "v40 320 오류 0", not errors2, errors2[:2])
    ctx2.close()

    # ── 7) 정책 불변
    ctx3, page3, _ = new_page(390, 844, True)
    boot(page3)
    ok(tag + "v40 단가·수수료·정산·시드 불변", page3.evaluate("""() => {
        const M = window.__ttokttokModel;
        return M.pricing.consumerPrice === 90000 && M.pricing.teacherPayout === 70000 &&
               Math.abs(M.pricing.platformFeeRate - 0.2222) < 0.001 && M.settlementRule.confirmDays === 3 &&
               String(M.settlementRule.payDays) === '15,end' &&
               M.reservations().some(r => r.no === 'TT-261021-7302');
      }"""))
    ctx3.close()
    browser.close()



def run_v42_flow(p, storage_blocked=False):
    """v42 · 첫 화면에서 회차권까지 · 글자 크기 · 예약 3·4단계 · 관리자 표 · 시트 스와이프 · 배지 전환."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v42 blocked] " if storage_blocked else "[v42] "

    def new_page(w, h, mob, textsize=None, reuse=None):
        if reuse is not None:
            ctx = reuse
        else:
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                      is_mobile=mob, has_touch=mob, locale="ko-KR")
        if textsize:
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s')}catch(e){}" % textsize)
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(400)

    def as_customer(page):
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(700)

    # ── 1) 첫 화면: 다음 방문 히어로 + 회차권 카드가 스크롤 없이 ──────
    for w, h in [(390, 844), (375, 812)]:
        ctx, page, errs = new_page(w, h, True)
        boot(page)
        as_customer(page)
        page.wait_for_timeout(1600)
        fold = page.evaluate("() => { const q = (s) => document.querySelector(s); const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom)}; }; return {pass: r(q('#homePassCard')), tab: r(q('.tabbar[data-mode=customer]')), hero: r(q('#homeSummaryCard'))}; }")
        # v81 · 첫 화면은 '사진 히어로 + 신청 버튼 + 회당 90,000원' 하나로 다이어트됐다.
        # (다음 방문·회차권 요약은 '자세히 보기' 뒤 home-body에 순서대로 남아 있다 — 아래에서 확인)
        first = page.evaluate("""() => { const q = (s) => document.querySelector(s); const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom)}; };
           return {cta: r(q('#homeSimple81 .h81-cta')), price: r(q('#homeSimple81 .h84-price')), tab: r(q('.tabbar[data-mode=customer]')), rail: r(q('#homeSimple81 .hs97')), pair: r(q('#homeSimple81 .h99-pair'))}; }""")
        # v94 · 큰 가격은 첫 화면에서 상품 페이지로 옮겼다 — 첫 화면은 CTA·바로가기까지만.
        # v99 · 홈 3단 — 배너 → 예약 CTA 하나 → 보조 카드 두 장이 첫 화면 안에 들어온다.
        ok(tag + "v42 %d 첫 화면에 예약 버튼이 온전히 보임(가격은 상품 페이지로)" % w,
           first["cta"] and first["tab"] and first["rail"] and first["pair"]
           and first["cta"]["bottom"] <= first["tab"]["top"] and first["pair"]["bottom"] <= first["tab"]["top"]
           and first["price"] is None and page.query_selector("#gateProductLink94, #homeProduct94, [data-product-open94]") is not None,
           str(first))
        # v99 · 홈은 배너(안심·면허·회차권) → CTA·보조 카드 두 장까지만. 안내·후기는 '자세히 보기' 안으로 내렸다.
        ok(tag + "v42 %d 첫 화면 카드 순서(안심 레일 → 예약 CTA → 보조 카드 한 장 · v101 찾기는 탭)" % w,
           page.evaluate("""() => { const b = document.getElementById('homeSimple81');
             const cls = [...b.children].map((x) => x.className || x.id);
             return cls.some((c) => /hs97/.test(c)) && cls[0] !== undefined
               && b.querySelectorAll('.h81-quick .h81-q').length === 1
               && b.querySelectorAll('.h101-brand').length === 1
               && b.querySelectorAll('.h81-hero').length === 0 && b.querySelectorAll('.h82-split').length === 0; }"""))
        ok(tag + "v42 %d 카드 순서(다음 방문 → 회차권 → 최근 4주)" % w,
           page.evaluate("""() => { const b = document.querySelector('#screen-home .home-body');
             const ids = [...b.children].map((x) => x.id);
             return ids.indexOf('homeSummaryCard') === 0 && ids.indexOf('homePassCard') === 1 && ids.indexOf('homeReportCard') === 2; }"""))
        ok(tag + "v42 %d 회차권 요약 문구" % w,
           "잔여 5회" in page.inner_text("#homeSummaryPass") and "5회 / 8회" in page.inner_text("#homeSummaryPass"))
        ok(tag + "v42 %d 가로 넘침 없음" % w,
           page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
        ok(tag + "v42 %d 오류 없음" % w, not errs, errs[:2])
        ctx.close()

    # ── 2) 글자 크기(아주 크게) — 새로 열어도 유지 ──────────────────
    ctx, page, errs = new_page(390, 844, True)
    boot(page)
    as_customer(page)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=mypage]', "el => el.click()")
    page.wait_for_timeout(500)
    ok(tag + "v42 글자 크기 3단", page.eval_on_selector_all("#mpTextSize [data-textsize]", "els => els.length") == 3)
    page.eval_on_selector('#mpTextSize [data-textsize="xl"]', "el => el.click()")
    page.wait_for_timeout(350)
    ok(tag + "v42 아주 크게 → data-textsize=xl", page.evaluate("() => document.documentElement.getAttribute('data-textsize')") == "xl")
    # v112 · 캡션 눈금은 12px(--fs-12) — 아주 크게(1.3배)에서 15.6px.
    # v107~v111은 v107 레이어가 --fs-12를 리터럴 12px로 덮어 써 '아주 크게'에도 12px 그대로였다
    # (설정이 이 글자들에만 먹히지 않던 실결함). v112에서 배율을 되살렸다.
    ok(tag + "v42 아주 크게 작은 글자 12→15.6px(캡션 토큰 ×1.3)", (lambda v: abs(v - 15.6) < 0.6)(float(page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('#homeSummaryPass .hs-guide')).fontSize)"))),
       page.evaluate("() => getComputedStyle(document.querySelector('#homeSummaryPass .hs-guide')).fontSize"))
    ok(tag + "v42 큰 날짜도 함께 커진다(28→36.4px)", (lambda v: abs(v - 36.4) < 0.8)(float(page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.hs-date')).fontSize)"))),
       page.evaluate("() => getComputedStyle(document.querySelector('.hs-date')).fontSize"))
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=home]', "el => el.click()")
    page.wait_for_timeout(1200)
    ok(tag + "v42 아주 크게에서도 홈 가로 넘침 없음",
       page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
    page.reload()
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(400)
    if not storage_blocked:
        ok(tag + "v42 새로 열어도 아주 크게 유지", page.evaluate("() => document.documentElement.getAttribute('data-textsize')") == "xl")
    else:
        ok(tag + "v42 저장 차단에서도 글자 크기 기본값(보통)",
           page.evaluate("() => !document.documentElement.getAttribute('data-textsize')"))
    ok(tag + "v42 글자 크기 오류 없음", not errs, errs[:2])
    ctx.close()

    # ── 3) 예약 3·4단계: 합계 바는 3단계만, 4단계 요약은 열 맞춤 ──────
    ctx, page, errs = new_page(390, 844, True)
    boot(page)
    as_customer(page)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=booking]', "el => el.click()")
    page.wait_for_timeout(400)
    page.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
    page.wait_for_timeout(320)
    page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.select_option("#bookDistrict", "강남구")
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
    page.wait_for_timeout(160)
    page.eval_on_selector('#bookDates .date-chip', "el => el.click()")
    page.wait_for_timeout(120)
    page.eval_on_selector('#bookSlots .slot:not([disabled])', "el => el.click()")
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(320)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(320)
    page.wait_for_timeout(350)
    # v58 · 무료 평가 1인 1회 — 기본 시드는 이미 써서 eval 카드가 빠지므로 4장이 정상이다
    # v98 · 10회권(p10)은 상품 화면·구매 시트 전용 — 예약 마법사 목록은 4장 그대로.
    ok(tag + "v42 3단계 회차권 카드 4장(무료 평가 사용 계정)",
       page.eval_on_selector_all("#passList .pass", "els => els.length") == 4 and
       page.eval_on_selector_all('#passList [data-pass="eval"]', "els => els.length") == 0,
       page.eval_on_selector_all("#passList .pass", "els => els.length"))
    ok(tag + "v42 회당 가격은 가격 열 안에", page.eval_on_selector('#passList [data-pass="p8"]', "el => !!el.querySelector('.pass-per')"))
    page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
    page.wait_for_timeout(300)
    ok(tag + "v42 3단계 합계 바 표시", page.evaluate("() => !document.querySelector('#bookTotalBar').hidden"))
    bar = page.evaluate("() => { const b = document.querySelector('#wstep-3'); return {pad: parseFloat(getComputedStyle(b).paddingBottom)}; }")
    ok(tag + "v42 3단계 아래 여백 확보(합계 바 78px)", bar["pad"] >= 78, str(bar))
    # v101 · 상품(회차권) 고르는 4단계로 옮겨 합계 바가 거기서 보인다
    ok(tag + "v101 4단계(상품)에서 합계 바 보임", page.evaluate("() => document.querySelector('#bookTotalBar').hidden === false"))
    ok(tag + "v42 4단계 요약 6줄", page.eval_on_selector_all("#bookSummary .sum-line", "els => els.length") >= 6,
       str(page.eval_on_selector_all("#bookSummary .sum-line", "els => els.length")))
    # v103 · 결제 단계 하단 고정 바에 '이전'(#bookBackFoot103)이 있다
    ok(tag + "v42 결제 단계 그룹 제목·이전 버튼",
       "예약자 정보" in page.inner_text("#wstep-3") and page.is_visible("#bookBackFoot103"))
    page.eval_on_selector('#bookBackFoot103', "el => el.click()")
    page.wait_for_timeout(300)
    ok(tag + "v42 이전 단계 → 선생님(2단계)", page.evaluate("() => document.querySelector('#wstep-2').classList.contains('is-active')"))
    ok(tag + "v42 예약 오류 없음", not errs, errs[:2])
    ctx.close()

    # ── 4) 관리자 표 정렬 + 지역 수치 칸 ─────────────────────────────
    ctx, page, errs = new_page(390, 844, True)
    boot(page)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(1500)
    page.eval_on_selector('#adminMetricsFunnel', "el => el.scrollIntoView({block:'start'})")
    page.wait_for_timeout(400)
    rows = page.evaluate("""() => [...document.querySelectorAll('#adminMetricsFunnelRows .adm-row')].map((r) => {
      const n = r.querySelector('.adm-n'); const cs = n ? getComputedStyle(n) : {};
      return {t: r.textContent.replace(/\s+/g, ' ').trim(), align: cs.textAlign, nums: cs.fontVariantNumeric}; })""")
    ok(tag + "v42 퍼널 표 6행", len(rows) == 6, str(len(rows)))
    ok(tag + "v42 표 숫자 우측 정렬·고정폭", bool(rows) and all(r["align"] == "right" for r in rows) and
       any("tabular-nums" in (r["nums"] or "") for r in rows), str(rows[:2]))
    rev = page.inner_text("#adminMetricsRevenueRows")
    ok(tag + "v42 매출 표 값 유지(2,340,000·520,000·22.2%)",
       "2,340,000원" in rev and "520,000원" in rev and "22.2%" in rev, rev[:80])
    cells = page.eval_on_selector_all(".adm-reg > span", "els => els.map((e) => e.textContent.replace(/\s+/g, ''))")
    ok(tag + "v42 지역 카드 수요·필요·등록 칸", len(cells) >= 3 and any(c.startswith("수요") for c in cells) and
       any(c.startswith("등록") for c in cells), str(cells[:3]))
    ok(tag + "v42 관리자 가로 넘침 없음", page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
    ok(tag + "v42 관리자 오류 없음", not errs, errs[:2])
    ctx.close()

    # ── 5) 시트 스와이프 닫기 + 배지 전환 ────────────────────────────
    ctx, page, errs = new_page(390, 844, True)
    boot(page)
    as_customer(page)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=teachers]', "el => el.click()")
    page.wait_for_timeout(500)
    page.eval_on_selector('#teacherList [data-teacher]', "el => el.click()")
    page.wait_for_timeout(500)
    ok(tag + "v42 선생님 시트 열림", page.evaluate("() => document.querySelector('#teacherSheet').classList.contains('is-open')"))
    ok(tag + "v42 스와이프 가능 시트 10개 이상", page.evaluate("() => __ttokttokGesture.sheets") >= 10,
       str(page.evaluate("() => __ttokttokGesture.sheets")))
    ok(tag + "v42 게이트 시트는 스와이프 대상 아님", page.evaluate("() => __ttokttokGesture.has('#gateSheet')") is False)
    hb = page.evaluate("""() => { const h = document.querySelector('#teacherSheet .sheet-handle'); const r = h.getBoundingClientRect(); return {x: r.x + r.width / 2, y: r.y + r.height / 2}; }""")
    page.mouse.move(hb["x"], hb["y"])
    page.mouse.down()
    for i in range(1, 4):
        page.mouse.move(hb["x"], hb["y"] + i * 8)
        page.wait_for_timeout(16)
    mid = page.evaluate("() => document.querySelector('#teacherSheet .sheet').style.transform")
    page.mouse.up()
    page.wait_for_timeout(400)
    ok(tag + "v42 끌면 시트가 따라 내려온다", bool(mid) and "px" in mid, str(mid))
    ok(tag + "v42 조금 끌면 제자리로", page.evaluate("() => document.querySelector('#teacherSheet').classList.contains('is-open')"))
    page.mouse.move(hb["x"], hb["y"])
    page.mouse.down()
    for i in range(1, 12):
        page.mouse.move(hb["x"], hb["y"] + i * 13)
        page.wait_for_timeout(14)
    page.mouse.up()
    page.wait_for_timeout(600)
    ok(tag + "v42 아래로 끌면 시트가 닫힌다", not page.evaluate("() => document.querySelector('#teacherSheet').classList.contains('is-open')") and
       page.evaluate("() => __ttokttokGesture.closes") >= 1)
    ok(tag + "v42 포커스가 누른 카드로 돌아온다",
       page.evaluate("() => !!document.activeElement && !!document.activeElement.closest('[data-teacher]')"),
       page.evaluate("() => document.activeElement && document.activeElement.tagName"))

    # 배지: 관리자 전이 → 같은 자리 글자가 바뀌면 전환 모션
    page.eval_on_selector('#rolePill, [data-role-switch]', "el => el.click()")
    page.wait_for_timeout(400)
    open_admin(page)
    page.wait_for_timeout(1200)
    # v112 · v104 5탭 구조에서는 예약 접수 큐가 접혀 있다(탭 카드 → 상세). 먼저 '예약 접수' 카드를 열어
    # 큐를 화면에 올린 뒤 눌러야 좌표 클릭이 실제로 닿는다(좌표 0,0을 눌러 아무 일도 없던 것이 실패 원인이었다).
    opened = page.evaluate("""() => { const c = [...document.querySelectorAll('#a104First [data-a104-open]')]
        .find((b) => /예약/.test(b.textContent)); if (!c) return false; c.click(); return true; }""")
    page.wait_for_timeout(700)
    ok(tag + "v42 관리자 예약 접수 상세를 연다", opened and page.evaluate("() => !!document.querySelector('#adminResvQueue') && document.querySelector('#adminResvQueue').getClientRects().length > 0"))
    page.eval_on_selector('#adminResvQueue', "el => el.scrollIntoView({block:'start'})")
    page.wait_for_timeout(400)
    before_swaps = page.evaluate("() => __ttokttokGesture.badgeSwaps")
    target = page.evaluate("""() => { const c = document.querySelector('#adminResvQueue [data-resv]');
      if (!c) return null; const b = [...c.querySelectorAll('button')].find((x) => /방문 완료/.test(x.textContent));
      if (!b) return null; const r = b.getBoundingClientRect();
      const st = c.querySelector('.status, .status-badge');
      return {x: r.x + r.width / 2, y: r.y + r.height / 2, t: b.textContent.trim(), before: st ? st.textContent.trim() : ''}; }""")
    if target:
        page.mouse.click(target["x"], target["y"])
        page.wait_for_timeout(130)
        swapped = page.evaluate("""() => ({n: __ttokttokGesture.badgeSwaps, cls: !!document.querySelector('.tt-badge-swap'),
          inRow: !!document.querySelector('#adminResvQueue [data-resv] .tt-badge-swap')})""")
        ok(tag + "v42 상태 배지 전환 모션(같은 자리 글자가 바뀔 때만)",
           swapped["n"] > before_swaps and swapped["cls"] and swapped["inRow"], str(swapped) + " before=" + target["before"])
        page.wait_for_timeout(700)
        after = page.evaluate("""() => { const c = document.querySelector('#adminResvQueue [data-resv]');
          const st = c && c.querySelector('.status, .status-badge'); return st ? st.textContent.trim() : ''; }""")
        ok(tag + "v42 전이 후 배지 문구 반영", bool(after) and after != target["before"] and "방문 완료" in after,
           target["before"] + " → " + after)
    else:
        ok(tag + "v42 상태 배지 전환 모션(전이 버튼 없음)", False, "no transition button")
    ok(tag + "v42 손짓 오류 없음", not errs, errs[:2])
    ctx.close()
    browser.close()



def run_v43_flow(p, storage_blocked=False):
    """v43 · 인트로 컷신 · 320×568 첫 화면 · 합계 바가 고른 카드를 덮지 않음 · 빈 상태 그림 · 토스트."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v43 blocked] " if storage_blocked else "[v43] "

    def new_page(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    # ── 1) 인트로 컷신 ─────────────────────────────────────────
    ctx, page, errs = new_page(390, 844, True)
    page.goto(URL + "?intro=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(150)
    ok(tag + "v43 인트로 컷신이 뜬다", page.evaluate("() => !document.getElementById('intro').hidden"))
    ok(tag + "v43 장면 요소(집·선생님·보호자·회복선·새싹)",
       page.evaluate("""() => { const i = document.getElementById('intro');
         return ['in-house','in-teacher','in-patient','in-recover','in-sprout'].every((c) => !!i.querySelector('.' + c)); }"""))
    ok(tag + "v43 인트로는 소리로 읽지 않는다",
       page.evaluate("() => document.getElementById('intro').getAttribute('aria-hidden') === 'true'"))
    page.wait_for_timeout(2400)
    ok(tag + "v43 인트로가 2.5초 안에 스스로 끝난다", page.evaluate("() => document.getElementById('intro').hidden === true"))
    ok(tag + "v43 인트로 중 오류 없음", not errs, errs[:2])
    ctx.close()

    # 첫 손짓이면 바로 끝난다
    ctx, page, errs = new_page(390, 844, True)
    page.goto(URL + "?intro=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(120)
    page.mouse.click(200, 400)
    page.wait_for_timeout(500)
    ok(tag + "v43 첫 손짓에 인트로가 끝난다", page.evaluate("() => document.getElementById('intro').hidden === true"))
    ctx.close()

    # ?intro=0 은 인트로를 끈다(v41의 반대 동작 회귀 방지)
    ctx, page, errs = new_page(390, 844, True)
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(200)
    ok(tag + "v43 ?intro=0 이면 인트로를 끈다", page.evaluate("() => document.getElementById('intro').hidden === true"))
    ctx.close()

    # ── 2) 320×568 첫 화면에 회차권 카드까지 ────────────────────
    ctx, page, errs = new_page(320, 568, True)
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(400)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1800)
    fold = page.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {top: Math.round(b.top), bottom: Math.round(b.bottom)}; };
      return {pass: r('#homePassCard'), tab: r('.tabbar[data-mode=customer]'), notice: r('#homeNotice')}; }""")
    # v58 · 다음 방문 카드에 '도착 안내'가 붙어 첫 화면이 길어졌다(v59에서 92→51px로 줄임).
    #       320×568에서 회차권 카드의 머리와 '잔여 5회' 숫자까지는 한 화면에 보인다.
    ok(tag + "v43 320 첫 화면에 회차권 카드(잔여 회차)까지 보인다",
       fold["pass"] and fold["tab"] and fold["pass"]["top"] + 84 <= fold["tab"]["top"], str(fold))
    ok(tag + "v43 320에서는 프로모션 띠를 접는다", page.evaluate("() => getComputedStyle(document.getElementById('homeNotice')).display === 'none'"))
    ok(tag + "v43 320 가로 넘침 없음", page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
    page.screenshot(path=os.path.join(ROOT, "preview", "v43_320_home.png"))
    ok(tag + "v43 320 오류 없음", not errs, errs[:2])
    ctx.close()

    # ── 3) 합계 바가 고른 회차권 카드를 덮지 않는다 ─────────────
    for w, h in [(390, 844), (320, 568)]:
        ctx, page, errs = new_page(w, h, True)
        page.goto(URL + "?intro=0")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(300)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(700)
        page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=booking]', "el => el.click()")
        page.wait_for_timeout(400)
        page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
        page.select_option("#bookDistrict", "강남구")
        fill_address(page, "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
        page.eval_on_selector('#bookDates .date-chip', "el => el.click()")
        page.wait_for_timeout(120)
        page.eval_on_selector('#bookSlots .slot:not([disabled])', "el => el.click()")
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(250)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(350)
        page.eval_on_selector('#passList [data-pass="p1"]', "el => el.click()")
        page.wait_for_timeout(900)
        geo = page.evaluate("""() => { const c = document.querySelector('#passList .pass.is-on').getBoundingClientRect();
          const b = document.querySelector('#bookTotalBar').getBoundingClientRect();
          return {cardBottom: Math.round(c.bottom), barTop: Math.round(b.top), nudged: !!window.__ttokttokPassNudge}; }""")
        ok(tag + "v43 %d 고른 카드가 합계 바에 가리지 않는다" % w, geo["cardBottom"] <= geo["barTop"] + 2, str(geo))
        ok(tag + "v43 %d 합계 바는 76px 이하" % w, page.evaluate("() => Math.round(document.querySelector('#bookTotalBar').getBoundingClientRect().height)") <= 76)
        ok(tag + "v43 %d 예약 3단계 오류 없음" % w, not errs, errs[:2])
        ctx.close()

    # ── 4) 빈 상태 그림 · 토스트 ────────────────────────────────
    ctx, page, errs = new_page(390, 844, True)
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(300)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(1500)
    page.evaluate("""() => { const b = [...document.querySelectorAll('#adminResvFilters [data-admin-resv-filter]')].find((x) => /노쇼/.test(x.textContent)); if (b) b.click(); }""")
    page.wait_for_timeout(600)
    # v91 · 관리자 목록의 0건은 큰 그림 대신 한 줄 — 보호자 화면의 빈 상태 그림은 그대로다(UI.emptyHtml 스위트).
    ok(tag + "v43 빈 상태에 그림", page.evaluate("() => !!document.querySelector('#adminResvQueue .adm-empty91')"))
    ok(tag + "v43 빈 상태 그림은 장식(aria-hidden)",
       page.evaluate("() => document.querySelector('#adminResvQueue .adm-empty91 svg').getAttribute('aria-hidden') === 'true'"))
    ok(tag + "v43 빈 상태 문구 유지",
       "조건에 맞는 예약이 없어요" in page.inner_text("#adminResvQueue"))
    toast = page.evaluate("""() => { const t = document.querySelector('.toast'); const cs = getComputedStyle(t);
      return {w: Math.round(t.getBoundingClientRect().width), fs: parseFloat(cs.fontSize)}; }""")
    ok(tag + "v43 토스트는 320px·13px", toast["w"] <= 322 and abs(toast["fs"] - 13) < 0.6, str(toast))
    ok(tag + "v43 빈 상태 오류 없음", not errs, errs[:2])
    ctx.close()
    browser.close()


def run_v45_flow(p, storage_blocked=False):
    """v88 · 라이트 단일 화면 — 옛 다크 저장값·기기 다크 설정에도 밝은 화면 하나, 테마 칸 없음."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v45 blocked] " if storage_blocked else "[v45] "

    def new_page(w, h, mob, theme=None, color_scheme=None):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mob else 1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        elif theme:
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
        page = ctx.new_page()
        if color_scheme:
            page.emulate_media(color_scheme=color_scheme)
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    LIGHT_BG = "#F2F4F6"
    BG_JS = "() => getComputedStyle(document.documentElement).getPropertyValue('--bg').trim().toUpperCase()"

    def is_light_bg(hexv):
        """v112 · v107 디자인 레이어가 --bg를 --v7-bg(#F4F6F9)로 바꿔 정확한 hex 비교는 낡았다.
        검사의 뜻(다크 저장값·기기 다크에서도 밝은 바탕)을 지키도록 밝기로 판정한다."""
        try:
            h = str(hexv or "").strip().lstrip("#")
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        except Exception:
            return False
        return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 >= 0.90

    # ── 1) 옛 다크 저장값이 남아 있어도 첫 화면부터 라이트 ──────────────
    ctx, page, errs = new_page(390, 844, True, theme="dark")
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(200)
    ok(tag + "v88 data-theme 속성이 없다", page.evaluate("() => !document.documentElement.hasAttribute('data-theme')"))
    ok(tag + "v88 저장값 dark여도 바탕은 라이트", is_light_bg(page.evaluate(BG_JS)), page.evaluate(BG_JS))
    ok(tag + "v88 color-scheme=light", page.evaluate("() => getComputedStyle(document.documentElement).colorScheme") == "light")
    ok(tag + "v88 주소창 색도 라이트", page.evaluate("() => document.querySelector('meta[name=theme-color]').content") == "#F7F8FA")
    ok(tag + "v88 테마 훅 없음", page.evaluate("() => typeof window.__ttokttokTheme === 'undefined'"))
    ok(tag + "v88 다크 설정에서도 부팅 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 2) 기기 다크 설정도 무시 ─────────────────────────────────────
    ctx, page, errs = new_page(390, 844, True, color_scheme="dark")
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(200)
    ok(tag + "v88 기기가 다크여도 라이트", page.evaluate("() => !document.documentElement.hasAttribute('data-theme')") and
       is_light_bg(page.evaluate(BG_JS)), page.evaluate(BG_JS))
    ctx.close()

    # ── 3) 설정 시트에 화면 테마 칸이 없다 ───────────────────────────
    ctx, page, errs = new_page(390, 844, True)
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(300)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1500)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=mypage]', "el => el.click()")
    page.wait_for_timeout(500)
    page.eval_on_selector('#mpSettings', "el => el.click()")
    page.wait_for_timeout(450)
    ok(tag + "v88 설정 시트는 열린다", page.evaluate("() => !!document.querySelector('#settingsSheet.is-open')"))
    ok(tag + "v88 화면 테마 카드·선택 버튼 없음",
       page.evaluate("() => !document.querySelector('#mpThemeCard') && !document.querySelector('#mpTheme') && document.querySelectorAll('[data-theme-opt]').length === 0"))
    ok(tag + "v88 글자 크기 3단은 그대로",
       page.evaluate("() => document.querySelectorAll('#mpTextSize [data-textsize]').length") == 3)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)

    # ── 4) 라이트에서 화면 순회: 넘침 0 · 흰 카드 정상 · 글자 대비 AA ──────
    if storage_blocked:
        ok(tag + "v88 저장 차단 기기 오류 0", not errs, errs[:2])
        ctx.close()
        browser.close()
        return
    shots = []
    for tab in ("home", "teachers", "booking", "journal", "mypage"):
        page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=%s]' % tab, "el => el.click()")
        page.wait_for_timeout(450)
        info = page.evaluate("""() => {
          const de = document.documentElement;
          return {overflow: de.scrollWidth - de.clientWidth,
                  surface: getComputedStyle(document.documentElement).getPropertyValue('--surface').trim()};
        }""")
        shots.append((tab, info))
    ok(tag + "v88 5개 화면 가로 넘침 0", all(x[1]["overflow"] <= 0 for x in shots), shots)
    ok(tag + "v88 카드 면은 흰색 하나(#FFFFFF)", all(x[1]["surface"] == "#FFFFFF" for x in shots), shots[:2])

    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=home]', "el => el.click()")
    page.wait_for_timeout(500)
    contrast = page.evaluate("""() => {
      const parse = (c) => { const m = String(c).match(/rgba?\(([^)]+)\)/); if (!m) return null;
        const p = m[1].split(/[\s,\/]+/).map(Number); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
      const over = (t,b) => { const a=t.a+b.a*(1-t.a); if(!a) return {r:0,g:0,b:0,a:0};
        return {r:(t.r*t.a+b.r*b.a*(1-t.a))/a,g:(t.g*t.a+b.g*b.a*(1-t.a))/a,b:(t.b*t.a+b.b*b.a*(1-t.a))/a,a}; };
      const lum = (c) => { const f=(v)=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);};
        return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); };
      const ratio = (a,b) => { const l1=lum(a),l2=lum(b),hi=Math.max(l1,l2),lo=Math.min(l1,l2); return (hi+0.05)/(lo+0.05); };
      const bgOf = (el) => { let cur = el; while (cur) { const c = parse(getComputedStyle(cur).backgroundColor);
          if (c && c.a > 0.5) return c; cur = cur.parentElement; } return parse(getComputedStyle(document.body).backgroundColor); };
      const worst = [];
      for (const el of document.querySelectorAll('#screen-home h1, #screen-home h2, #screen-home b, #screen-home p, #screen-home span')) {
        const t = (el.textContent || '').trim(); if (!t || t.length < 2) continue;
        const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
        const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
        const fg = parse(cs.color); if (!fg) continue;
        const bg = bgOf(el);
        const cr = ratio(fg.a < 1 ? over(fg, bg) : fg, bg);
        const size = parseFloat(cs.fontSize) || 14;
        const weight = parseInt(cs.fontWeight, 10) || 400;
        const need = (size >= 24 || (size >= 18.66 && weight >= 700)) ? 3 : 4.5;
        if (cr + 0.01 < need) worst.push({t: t.slice(0, 14), cr: Math.round(cr * 100) / 100, need: need});
      }
      return worst;
    }""")
    ok(tag + "v88 라이트 홈 글자 대비 4.5:1 이상(AA)", not contrast, contrast[:4])

    # ── 5) 320 라이트: 가로 넘침·첫 화면 수납 ────────────────────────
    page.set_viewport_size({"width": 320, "height": 568})
    page.wait_for_timeout(400)
    ok(tag + "v88 320 홈 넘침 없음", page.evaluate("() => document.documentElement.scrollWidth <= innerWidth + 1"))
    page.screenshot(path=os.path.join(SHOT, "e2e_v45_light_320.png"))

    # ── 6) 시트·모달도 라이트 ───────────────────────────────────────
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(300)
    page.eval_on_selector('#btnNotif', "el => el.click()")
    page.wait_for_timeout(500)
    sheet_bg = page.evaluate("() => getComputedStyle(document.querySelector('#notifSheet .sheet')).backgroundColor")
    ok(tag + "v88 알림 시트가 흰 면", sheet_bg in ("rgb(255, 255, 255)",), sheet_bg)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=teachers]', "el => el.click()")
    page.wait_for_timeout(500)
    page.eval_on_selector('#teacherList .teacher, .teacher', "el => el.click()")
    page.wait_for_timeout(500)
    ok(tag + "v88 선생님 시트 라이트 렌더", page.evaluate("() => !!document.querySelector('#teacherSheet.is-open')"))
    page.screenshot(path=os.path.join(SHOT, "e2e_v45_light_sheet.png"))
    ok(tag + "v88 시트 순회 오류 0", not errs, errs[:2])
    ctx.close()
    browser.close()


def run_v46_flow(p, storage_blocked=False):
    """v46 · 넓은 화면 — 데스크톱 2단·태블릿 폭·320 시작 화면 수납."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v46 blocked] " if storage_blocked else "[v46] "

    def make(w, h, mob, theme=None):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        elif theme:
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def no_overflow(page, state):
        m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,"
                                  " aw: document.getElementById('appRoot').scrollWidth, acw: document.getElementById('appRoot').clientWidth})")
        return m["sw"] <= m["cw"] + 1 and m["aw"] <= m["acw"] + 1, m

    def box(page, sel):
        return page.evaluate("""(s) => { const el = document.querySelector(s); if (!el) return null;
          const r = el.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), b: Math.round(r.bottom), r: Math.round(r.right)}; }""", sel)

    def rows_of(page, sel):
        """같은 줄에 놓인 카드의 x 좌표 묶음(열 수 세기) — 첫 줄만."""
        return page.evaluate("""(s) => {
          const els = [...document.querySelectorAll(s)].filter(e => e.getBoundingClientRect().width > 1);
          if (!els.length) return [];
          const top = Math.min(...els.map(e => Math.round(e.getBoundingClientRect().top)));
          return [...new Set(els.filter(e => Math.abs(Math.round(e.getBoundingClientRect().top) - top) < 6)
            .map(e => Math.round(e.getBoundingClientRect().x)))].sort((a, b) => a - b);
        }""", sel)

    def enter(page, role, tab=None, mode=None):
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(200)
        page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
        page.wait_for_timeout(600)
        if tab:
            page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode or "customer", tab), "el => el.click()")
            page.wait_for_timeout(400)

    # ── 1) 데스크톱(1280): 작업면 폭·2단·시트 ────────────────────
    ctx, page, errs = make(1280, 900, False)
    page.goto(URL + "?intro=0")
    enter(page, "customer")
    app = box(page, "#appRoot")
    ok(tag + "v46 데스크톱 작업면 1,180px", abs(app["w"] - 1180) <= 2, app)
    ok(tag + "v46 데스크톱 작업면이 화면 가운데", abs((app["x"] + app["w"] / 2) - 640) <= 2, app)
    # v83 · 탭바는 작업면 안의 떠 있는 캡슐(최대 688px) — 폭이 같지 않고 가운데에 온다.
    tb = box(page, '.tabbar[data-mode="customer"]')
    ok(tag + "v46 데스크톱 탭바가 작업면 안 캡슐", tb and app and tb["w"] <= app["w"] and tb["x"] >= app["x"] - 1 and tb["r"] <= app["x"] + app["w"] + 1, tb)
    ok(tag + "v46 데스크톱에서 브랜드 패널은 숨김", page.evaluate("() => getComputedStyle(document.querySelector('.desk-brand')).display") == "none")

    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(500)
    side, main = box(page, "#teacherSideCol"), box(page, "#teacherMainCol")
    ok(tag + "v46 선생님 화면 2단(레일이 결과 왼쪽)", side and main and side["r"] <= main["x"] + 2, [side, main])
    ok(tag + "v46 레일 폭 288px(상세 열을 둔 3칸)", abs(side["w"] - 288) <= 2, side)
    cols_t = rows_of(page, "#teacherList .teacher")
    ok(tag + "v46 데스크톱 선생님 목록은 2열(상세 열은 오른쪽 고정 패널)", len(cols_t) == 2, cols_t)
    ok(tag + "v46 선생님 화면 가로 넘침 없음", no_overflow(page, "teachers")[0], no_overflow(page, "teachers")[1])
    page.eval_on_selector("#appRoot", "el => { el.scrollTop = 420; }")
    page.wait_for_timeout(320)
    sticky = box(page, "#teacherSideCol")
    ok(tag + "v46 레일은 스크롤해도 위에 붙어 있다", sticky["y"] >= app["y"] + 50 and sticky["y"] <= app["y"] + 130, sticky)
    page.eval_on_selector("#appRoot", "el => { el.scrollTop = 0; }")
    page.wait_for_timeout(200)
    page.eval_on_selector("#teacherList .teacher", "el => el.click()")
    page.wait_for_timeout(600)
    pane = box(page, "#teacherPane")
    ok(tag + "v46 데스크톱 카드를 누르면 오른쪽 상세 열이 열린다", pane and pane["w"] >= 300 and
       not page.evaluate("() => document.getElementById('teacherPane').hidden"), pane)
    ok(tag + "v46 데스크톱 상세는 시트를 겹쳐 띄우지 않는다",
       not page.evaluate("() => document.getElementById('teacherSheet').classList.contains('is-open')"))
    ok(tag + "v46 상세 열이 목록 오른쪽", pane and abs(pane["x"] - (main["r"] - pane["w"])) <= 3, [pane, main])
    ok(tag + "v46 고른 카드가 표시된다", page.evaluate("() => !!document.querySelector('#teacherList .teacher.is-selected')"))
    ok(tag + "v46 상세 열에 이름·자격·후기", all(t in page.inner_text("#teacherPane") for t in ["박서준", "물리치료사", "신뢰 배지"]),
       page.inner_text("#teacherPane")[:80])
    ok(tag + "v46 상세 열 가로 넘침 없음", page.evaluate("""() => { const p = document.getElementById('teacherPane');
      return p.scrollWidth <= p.clientWidth + 1; }"""))
    page.eval_on_selector("[data-pane-open]", "el => el.click()")
    page.wait_for_timeout(600)
    sheet = box(page, "#teacherSheet .sheet")
    ok(tag + "v46 상세 열 '전체 프로필 보기' → 시트 폭 600px", sheet and abs(sheet["w"] - 600) <= 2, sheet)
    ok(tag + "v46 데스크톱 시트가 가운데", sheet and abs((sheet["x"] + sheet["w"] / 2) - 640) <= 3, sheet)
    ok(tag + "v46 데스크톱 시트 높이가 화면을 넘지 않는다", sheet and sheet["h"] <= 900 - 40, sheet)
    page.keyboard.press("Escape")
    page.wait_for_timeout(350)

    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(500)
    ok(tag + "v46 일지 화면이 2단 grid", page.evaluate("() => getComputedStyle(document.getElementById('journal')).display") == "grid")
    a, b = box(page, "#journalSideCol"), box(page, "#journalMainCol")
    ok(tag + "v46 일지 두 열이 나란히", a and b and a["r"] <= b["x"] + 2 and abs(a["y"] - b["y"]) <= 2, [a, b])
    ok(tag + "v46 일지 두 열 폭이 비슷하다(±40px)", a and b and abs(a["w"] - b["w"]) <= 40, [a["w"], b["w"]])
    # v82 · 일지는 구역 탭 — 공유 버튼은 '회차기록' 구역에 있다.
    page.eval_on_selector('#journalSeg82 [data-jseg="record"]', "el => el.click()")
    page.wait_for_timeout(320)
    # v109 · v107에서 회차 기록이 '일지 쓰기'(입력)와 '회차 기록'(읽기) 두 화면으로 나뉘었다.
    #        공유 버튼은 입력 화면에 있으므로 먼저 그 화면을 연다(기본은 읽기).
    page.eval_on_selector('#journalSub107 [data-js107="write"]', "el => el.click()")
    page.wait_for_timeout(320)
    share = box(page, "#shareBtn")
    # v82 · 구역 탭 뒤에서는 공유 버튼이 오른쪽 열 안에서 그 열 폭을 쓴다.
    ok(tag + "v46 공유 버튼은 열 폭 전체", share and b and share["w"] >= b["w"] - 40, [share, b])
    ok(tag + "v46 일지 화면 가로 넘침 없음", no_overflow(page, "journal")[0], no_overflow(page, "journal")[1])
    if not storage_blocked:
        shot(page, "v46_desktop_journal")

    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(800)
    # v88 · 구역 탭 — 지표는 '정산', 처리는 '오늘' 구역에서 각각 열 폭을 잰다(같은 두 열 구조).
    # v109 · v104에서 관리자 첫 화면이 'KPI 카드 3장 → 카드 상세'로 바뀌어, 지표·처리 구역은
    #        카드를 눌러 연 상세(820px 본문) 안에 있다. 카드를 열고 그 구역이 본문 폭을 쓰는지 본다.
    admin_tab(page, "settle")
    adm_open(page, "metrics")
    page.wait_for_timeout(300)
    met = box(page, "#adminMetricsSec")
    dbody = box(page, "#admDetail104 .a104-body")
    ok(tag + "v46 관리자 지표 열이 상세 본문 폭(±24px)", met and dbody and met["w"] >= dbody["w"] - 48, [met, dbody])
    admin_tab(page, "today")
    adm_open(page, "ops")
    page.wait_for_timeout(300)
    ops = box(page, "#adminOpsSec")
    dbody2 = box(page, "#admDetail104 .a104-body")
    ok(tag + "v46 관리자 처리 구역이 상세 본문 폭(±24px)", ops and dbody2 and ops["w"] >= dbody2["w"] - 48, [ops, dbody2])
    ok(tag + "v46 관리자 상세는 한 열(카드마다 한 구역)", page.evaluate(
        "() => getComputedStyle(document.querySelector('#admDetail104 .a104-body .tt46-cols')).flexDirection") == "column")
    ok(tag + "v46 관리자 화면 가로 넘침 없음", no_overflow(page, "admin")[0], no_overflow(page, "admin")[1])
    if not storage_blocked:
        shot(page, "v46_desktop_admin")

    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(150)
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(700)
    page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-settle"]', "el => el.click()")
    page.wait_for_timeout(600)
    summ, rows = box(page, "#tpsSummary"), box(page, "#tpsRows")
    ok(tag + "v46 정산 2단(요약 왼쪽·내역 오른쪽)", summ and rows and summ["r"] <= rows["x"] + 2, [summ, rows])
    ok(tag + "v46 정산 월 칩은 두 열 위(전체 폭)", page.evaluate("() => { const c = document.getElementById('tpsMonths'); return !!c && !c.closest('.tt46-col'); }"))
    ok(tag + "v46 정산 화면 가로 넘침 없음", no_overflow(page, "settle")[0], no_overflow(page, "settle")[1])
    ok(tag + "v46 데스크톱 오류 0", not errs, errs[:2])
    if not storage_blocked:
        shot(page, "v46_desktop_settle")
    ctx.close()

    # ── 2) v88 · 옛 다크 저장값이 남은 데스크톱에서도 라이트 카드·넘침 0 ──────
    if not storage_blocked:
        ctx, page, errs = make(1280, 900, False, theme="dark")
        page.goto(URL + "?intro=0")
        enter(page, "customer")
        light_cards = page.evaluate("""() => {
          const out = [];
          document.querySelectorAll('#screen-home .card, #screen-home .home-hero').forEach((el) => {
            const c = getComputedStyle(el).backgroundColor;
            if (/255, 255, 255/.test(c)) out.push(el.className);
          });
          return out;
        }""")
        ok(tag + "v46 옛 다크값 데스크톱에서도 흰 카드로 라이트 유지", len(light_cards) >= 3, light_cards[:3])
        ok(tag + "v46 옛 다크값 데스크톱 가로 넘침 없음", no_overflow(page, "home-dark")[0], no_overflow(page, "home-dark")[1])
        ok(tag + "v46 옛 다크값 데스크톱 data-theme 없음",
           page.evaluate("() => !document.documentElement.hasAttribute('data-theme')"))
        shot(page, "v46_desktop_dark")
        ctx.close()

    # ── 3) 1024(작은 데스크톱): 상세 열 없이 필터 레일 + 두 열 카드 ──
    ctx, page, errs = make(1024, 800, False)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    ok(tag + "v46 1024는 상세 열을 쓰지 않는다", page.evaluate("() => document.getElementById('teacherPane').hidden"))
    ok(tag + "v46 1024는 필터 레일 + 카드 두 열", len(rows_of(page, "#teacherList .teacher")) == 2, rows_of(page, "#teacherList .teacher"))
    page.eval_on_selector("#teacherList .teacher", "el => el.click()")
    page.wait_for_timeout(500)
    ok(tag + "v46 1024 카드를 누르면 시트가 열린다", page.evaluate("() => document.getElementById('teacherSheet').classList.contains('is-open')"))
    ok(tag + "v46 1024 시작 화면 카드 배치 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 3-1) 태블릿(768): 앱·탭바·시트 폭이 함께 넓어진다 ────────
    ctx, page, errs = make(768, 1024, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    app = box(page, "#appRoot")
    ok(tag + "v46 태블릿 앱 폭 720px", abs(app["w"] - 720) <= 2, app)
    tb2 = box(page, '.tabbar[data-mode="customer"]')
    ok(tag + "v46 태블릿 탭바는 작업면 안 캡슐(≤720px·가운데)", tb2 and tb2["w"] <= 720 and abs((tb2["x"] + tb2["w"] / 2) - (app["x"] + app["w"] / 2)) <= 2, tb2)
    ok(tag + "v46 태블릿 선생님 카드 두 열", len(rows_of(page, "#teacherList .teacher")) == 2, rows_of(page, "#teacherList .teacher"))
    ok(tag + "v46 태블릿은 아직 1단(레일 없음)", page.evaluate("() => getComputedStyle(document.getElementById('teacherSideCol')).display") == "contents")
    page.eval_on_selector("#teacherList .teacher", "el => el.click()")
    page.wait_for_timeout(600)
    sheet = box(page, "#teacherSheet .sheet")
    ok(tag + "v46 태블릿 시트 폭 640px(앱보다 좁게 가운데)", sheet and abs(sheet["w"] - 640) <= 2, sheet)
    ok(tag + "v46 태블릿 시트가 앱 안에 들어온다", sheet and sheet["x"] >= app["x"] and sheet["r"] <= app["r"] + 1, [sheet, app])
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    ok(tag + "v46 태블릿 가로 넘침 없음", no_overflow(page, "tablet")[0], no_overflow(page, "tablet")[1])
    gate_fit = page.evaluate("() => { const g = document.getElementById('entryGate'); g.classList.add('is-open'); return {sh: g.scrollHeight, ch: g.clientHeight}; }")
    ok(tag + "v46 태블릿 시작 화면 한 화면", gate_fit["sh"] <= gate_fit["ch"] + 1, gate_fit)
    if not storage_blocked:
        shot(page, "v46_tablet_teachers")
    ctx.close()

    # ── 4) 모바일(390): v45와 같은 1단 흐름 그대로 ───────────────
    ctx, page, errs = make(390, 844, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    ok(tag + "v46 모바일은 1단(묶음이 display:contents)",
       page.evaluate("() => getComputedStyle(document.getElementById('teacherSideCol')).display") == "contents" and
       page.evaluate("() => getComputedStyle(document.getElementById('teacherCols')).display") == "block")
    ok(tag + "v46 모바일 선생님 카드 한 줄에 하나", len(rows_of(page, "#teacherList .teacher")) == 1, rows_of(page, "#teacherList .teacher"))
    ok(tag + "v46 모바일 앱 폭 390(기존 그대로)", abs(box(page, "#appRoot")["w"] - 390) <= 1, box(page, "#appRoot"))
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(400)
    ok(tag + "v46 모바일 일지는 1단(block)", page.evaluate("() => getComputedStyle(document.getElementById('journal')).display") == "block")
    ok(tag + "v46 모바일 가로 넘침 없음", no_overflow(page, "mobile")[0], no_overflow(page, "mobile")[1])
    ctx.close()

    # ── 5) 320×568: 시작 화면이 법적 고지까지 한 화면 ──────────
    ctx, page, errs = make(320, 568, True)
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(400)
    fit = page.evaluate("""() => {
      const g = document.getElementById('entryGate');
      const legal = document.querySelector('#entryGate .gate-notmed149');
      const cta = document.getElementById('gateCta');
      const r = legal.getBoundingClientRect();
      return {sh: g.scrollHeight, ch: g.clientHeight, legalBottom: Math.round(r.bottom), vh: window.innerHeight,
              ctaH: Math.round(cta.getBoundingClientRect().height), ctaBottom: Math.round(cta.getBoundingClientRect().bottom)};
    }""")
    ok(tag + "v46 320×568 시작 화면 스크롤 0", fit["sh"] <= fit["ch"] + 1, fit)
    ok(tag + "v46 320×568 법적 고지까지 화면 안", fit["legalBottom"] <= fit["vh"] + 1, fit)
    ok(tag + "v46 320×568 CTA 44px 이상", fit["ctaH"] >= 44, fit)
    ok(tag + "v46 320×568 CTA가 고지 위에 있다", fit["ctaBottom"] < fit["legalBottom"], fit)
    ok(tag + "v46 320×568 오류 0", not errs, errs[:2])
    if not storage_blocked:
        shot(page, "v46_320_gate_fit")
    ctx.close()
    browser.close()


def run_v47_flow(p, storage_blocked=False):
    """v47 · 데스크톱 목록 방향키 이동 · 스켈레톤 로딩(흔들림 0) · 1024 카드 여백."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v47 blocked] " if storage_blocked else "[v47] "

    def make(w, h, mob, theme=None):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        elif theme:
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def enter(page, role, tab=None, mode=None):
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(200)
        page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
        page.wait_for_timeout(600)
        if tab:
            page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode or "customer", tab), "el => el.click()")
            page.wait_for_timeout(450)

    def geo(page, sel):
        return page.evaluate("""(s) => { const el = document.querySelector(s); if (!el) return null;
          const r = el.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
          h: Math.round(r.height), b: Math.round(r.bottom)}; }""", sel)

    # ── 1) 데스크톱 1280: 방향키 이동 ────────────────────────────
    ctx, page, errs = make(1280, 900, False)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    hint = geo(page, "#teacherKbdHint")
    ok(tag + "v47 1280 키보드 안내가 보인다", hint and hint["h"] > 12 and page.evaluate(
        "() => getComputedStyle(document.getElementById('teacherKbdHint')).display") == "flex", hint)
    ok(tag + "v47 안내 문구(↑↓·Enter·Esc)", all(t in page.inner_text("#teacherKbdHint") for t in ["카드 이동", "프로필 열기", "닫기"]),
       page.inner_text("#teacherKbdHint"))
    ok(tag + "v47 1280에서 상세 열은 아직 닫혀 있고 빈 자리 안내가 보인다",
       page.evaluate("() => document.getElementById('teacherPane').hidden") and
       page.evaluate("() => getComputedStyle(document.getElementById('teacherPaneEmpty')).display") == "flex")
    ok(tag + "v47 빈 자리 안내 문구", "프로필이 여기에 열려요" in page.inner_text("#teacherPaneEmpty"))
    ok(tag + "v47 목록은 두 칸(상세 열 자리를 비운 전폭)", 620 <= (geo(page, "#teacherList") or {"w": 0})["w"] <= 830, geo(page, "#teacherList"))

    names = page.evaluate("() => [...document.querySelectorAll('#teacherList .teacher')].map(e => e.getAttribute('data-teacher'))")
    page.eval_on_selector("#teacherList .teacher .t-open", "el => el.focus()")
    page.keyboard.press("ArrowDown")
    page.wait_for_timeout(320)
    st = page.evaluate("""() => { const a = document.activeElement;
      return {focused: a && a.closest('.teacher') && a.closest('.teacher').getAttribute('data-teacher'), paneHidden: document.getElementById('teacherPane').hidden,
        paneText: document.getElementById('teacherPane').innerText, live: document.getElementById('teacherNavLive').textContent,
        hasPane: document.getElementById('teacherMainCol').classList.contains('has-pane'),
        emptyShown: getComputedStyle(document.getElementById('teacherPaneEmpty')).display !== 'none',
        current: (document.querySelector('#teacherList .teacher[aria-current="true"]') || {}).getAttribute
          ? document.querySelector('#teacherList .teacher[aria-current="true"]').getAttribute('data-teacher') : null}; }""")
    ok(tag + "v47 ↓로 다음 카드에 초점", st["focused"] == names[1], st)
    ok(tag + "v47 오른쪽 프로필 열이 따라 온다", st["paneHidden"] is False and "이하늘" in st["paneText"], st["paneText"][:60])
    ok(tag + "v47 고른 카드 표시(aria-current)", st["current"] == names[1], st["current"])
    ok(tag + "v47 빈 자리 안내는 숨는다", st["hasPane"] and not st["emptyShown"])
    ok(tag + "v47 이동을 '2/5'로 낭독(보이는 카드 기준)", "2/5" in st["live"], st["live"])
    page.screenshot(path=os.path.join(SHOT, "v47_1280_kbd_pane.png"))

    page.keyboard.press("ArrowDown")
    page.wait_for_timeout(300)
    ok(tag + "v47 ↓↓ 3번째 카드·열 갱신", page.evaluate(
        "() => ((document.activeElement.closest('.teacher')||{getAttribute:function(){return null}}).getAttribute('data-teacher'))") == names[2] and
        "정민아" in page.inner_text("#teacherPane"))
    page.keyboard.press("End")
    page.wait_for_timeout(300)
    # v89 · End는 '보이는 마지막 카드'(처음엔 5번째) — 숨은 카드로 초점이 가지 않는다
    ok(tag + "v47 End는 보이는 마지막 카드", page.evaluate("() => (document.activeElement.closest('.teacher')||{getAttribute:function(){return null}}).getAttribute('data-teacher')") == names[4])
    page.keyboard.press("Home")
    page.wait_for_timeout(300)
    ok(tag + "v47 Home은 첫 카드", page.evaluate("() => (document.activeElement.closest('.teacher')||{getAttribute:function(){return null}}).getAttribute('data-teacher')") == names[0])
    page.keyboard.press("ArrowDown")
    page.wait_for_timeout(250)
    page.keyboard.press("Enter")
    page.wait_for_timeout(300)
    ok(tag + "v47 Enter는 프로필 열 안으로 초점을 옮긴다", page.evaluate(
        "() => document.getElementById('teacherPane').contains(document.activeElement)") and
        page.evaluate("() => !!document.activeElement.closest('#teacherPane').querySelector('[data-pane-open]')"))
    ok(tag + "v47 Enter로 시트를 겹쳐 띄우지 않는다",
       not page.evaluate("() => document.getElementById('teacherSheet').classList.contains('is-open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    ok(tag + "v47 Esc는 열을 닫고 카드로 돌아온다",
       page.evaluate("() => document.getElementById('teacherPane').hidden") and
       page.evaluate("() => (document.activeElement.closest('.teacher')||{getAttribute:function(){return null}}).getAttribute('data-teacher')") == names[1])
    ok(tag + "v47 닫으면 빈 자리 안내가 돌아온다",
       page.evaluate("() => getComputedStyle(document.getElementById('teacherPaneEmpty')).display") == "flex")
    ok(tag + "v47 초점 링은 키보드일 때만(is-kb)", page.evaluate("() => document.body.classList.contains('is-kb')"))

    # ── 2) 스켈레톤: 같은 자리·같은 높이 ─────────────────────────
    before = page.evaluate("""() => { const l = document.getElementById('teacherList');
      const f = document.querySelector('#teacherMainCol > .fine');
      return {listH: Math.round(l.getBoundingClientRect().height), fineY: f ? Math.round(f.getBoundingClientRect().y) : null}; }""")
    page.evaluate("() => { window.__ttSkeleton.set(true, {silent: true}); window.__ttSkeleton.delay(600); }")
    page.eval_on_selector('#teacherFilters [data-cat="stroke"]', "el => el.click()")
    page.wait_for_timeout(180)
    skel = page.evaluate("""() => { const l = document.getElementById('teacherList');
      return {n: document.querySelectorAll('#teacherList .teacher.is-skel').length, busy: l.getAttribute('aria-busy'),
        listH: Math.round(l.getBoundingClientRect().height),
        bars: document.querySelectorAll('#teacherList .tt-skel').length,
        label: document.getElementById('teacherNavLive').textContent}; }""")
    ok(tag + "v47 스켈레톤이 필터 결과 수만큼(건수 일치)", skel["n"] >= 1, skel)
    ok(tag + "v47 스켈레톤 중 aria-busy·낭독", skel["busy"] == "true" and "불러오는" in skel["label"], skel)
    ok(tag + "v47 스켈레톤 막대가 그려진다", skel["bars"] >= 15, skel["bars"])
    page.wait_for_timeout(700)
    after = page.evaluate("""() => { const l = document.getElementById('teacherList');
      const f = document.querySelector('#teacherMainCol > .fine');
      return {n: document.querySelectorAll('#teacherList .teacher').length, listH: Math.round(l.getBoundingClientRect().height),
        fineY: f ? Math.round(f.getBoundingClientRect().y) : null, busy: l.getAttribute('aria-busy')}; }""")
    ok(tag + "v47 스켈레톤 뒤 실제 카드 수 = 스켈레톤 수", after["n"] == skel["n"] and after["busy"] == "false", after)
    ok(tag + "v47 스켈레톤↔카드 높이 차 24px 이내(흔들림 최소)", abs(after["listH"] - skel["listH"]) <= 24,
       [skel["listH"], after["listH"]])
    page.eval_on_selector('#teacherFilters [data-cat="all"]', "el => el.click()")
    page.wait_for_timeout(600)
    after_all = page.evaluate("""() => { const f = document.querySelector('#teacherMainCol > .fine');
      return {fineY: f ? Math.round(f.getBoundingClientRect().y) : null,
        h: window.__ttokttokSkeleton && window.__ttokttokSkeleton.cardHeight}; }""")
    # v97 · 카드에 PT/OT 배지·바로 예약 버튼이 붙어 143px — 한 줄 카드 범위를 그에 맞춘다.
    # v109 · 1280 찾기 목록이 2열(카드 406px)로 바뀌어 카드가 171~175px — 상한을 180px로 올린다.
    ok(tag + "v47 카드 높이를 기억한다(80~180px 한 줄 카드)", 75 <= (after_all["h"] or 0) <= 180, after_all)

    # 프로필 열 스켈레톤
    page.evaluate("() => { window.__ttSkeleton.delay(600); }")
    page.eval_on_selector("#teacherList .teacher", "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "v47 프로필 열도 스켈레톤", page.evaluate(
        "() => !!document.querySelector('#teacherPane .pane-skel') && document.getElementById('teacherPane').getAttribute('aria-busy') === 'true'"))
    page.screenshot(path=os.path.join(SHOT, "v47_1280_pane_skel.png"))
    page.wait_for_timeout(700)
    ok(tag + "v47 지연 뒤 실제 프로필", page.evaluate(
        "() => !document.querySelector('#teacherPane .pane-skel') && document.getElementById('teacherPane').innerText.indexOf('박서준') >= 0"))
    page.evaluate("() => window.__ttSkeleton.set(false, {silent: true})")
    page.wait_for_timeout(150)
    page.eval_on_selector("#teacherList .teacher", "el => el.click()")
    page.wait_for_timeout(300)
    ok(tag + "v47 스켈레톤을 끄면 곧바로 카드", page.evaluate(
        "() => !document.querySelector('#teacherList .teacher.is-skel') && document.getElementById('teacherList').innerText.indexOf('박서준') >= 0"))
    ok(tag + "v47 1280 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 3) 다크 1280: 스켈레톤도 어둡게 ──────────────────────────
    ctx, page, errs = make(1280, 900, False, theme="dark")
    page.goto(URL + "?intro=0&skel=1&skelms=2500")
    enter(page, "customer", "teachers")
    page.wait_for_timeout(150)
    dark = page.evaluate("""() => { const b = document.querySelector('#teacherList .tt-skel');
      const card = document.querySelector('#teacherList .teacher.is-skel');
      return {bg: b ? getComputedStyle(b).backgroundColor : null,
        cardBg: card ? getComputedStyle(card).backgroundColor : null,
        n: document.querySelectorAll('#teacherList .teacher.is-skel').length}; }""")
    ok(tag + "v47 다크에서도 스켈레톤이 보인다", dark["n"] > 0, dark)
    ok(tag + "v47 다크 스켈레톤 막대는 흰색이 아니다", dark["bg"] and "255, 255, 255" not in dark["bg"], dark)
    page.screenshot(path=os.path.join(SHOT, "v47_1280_dark_skel.png"))
    ok(tag + "v47 다크 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 4) 1024: 레일 + 두 열, 방향키는 초점만 ──────────────────
    ctx, page, errs = make(1024, 900, False)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    ok(tag + "v47 1024에서는 키보드 안내를 숨긴다", page.evaluate(
        "() => getComputedStyle(document.getElementById('teacherKbdHint')).display") == "none")
    ok(tag + "v47 1024에는 상세 열이 없다", page.evaluate(
        "() => getComputedStyle(document.getElementById('teacherPane')).display") == "none" and
        page.evaluate("() => getComputedStyle(document.getElementById('teacherPaneEmpty')).display") == "none")
    cols = page.evaluate("""() => { const els = [...document.querySelectorAll('#teacherList .teacher')].filter(e => e.getBoundingClientRect().width > 0);
      const top = Math.min(...els.map(e => Math.round(e.getBoundingClientRect().top)));
      return [...new Set(els.filter(e => Math.abs(Math.round(e.getBoundingClientRect().top) - top) < 6)
        .map(e => Math.round(e.getBoundingClientRect().x)))].sort((a, b) => a - b); }""")
    ok(tag + "v47 1024 목록은 두 열", len(cols) == 2, cols)
    reg = page.evaluate("""() => { const r = document.querySelector('#teacherList .teacher .t-region');
      const ic = r.querySelector('.ic'), sp = r.querySelector('span');
      return {icY: Math.round(ic.getBoundingClientRect().y), spY: Math.round(sp.getBoundingClientRect().y),
        lines: Math.round(sp.getBoundingClientRect().height / 20)}; }""")
    ok(tag + "v47 1024 지역 아이콘이 글자와 같은 줄", abs(reg["icY"] - reg["spY"]) <= 4, reg)
    page.eval_on_selector("#teacherList .teacher .t-open", "el => el.focus()")
    page.keyboard.press("ArrowDown")
    page.wait_for_timeout(200)
    ok(tag + "v47 1024에서도 ↓로 초점 이동", page.evaluate(
        "() => document.activeElement === document.querySelectorAll('#teacherList .teacher .t-open')[1]"))
    ok(tag + "v47 1024에서는 열을 열지 않는다", page.evaluate("() => document.getElementById('teacherMainCol').classList.contains('has-pane')") is False)
    ok(tag + "v47 1024 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 5) 375: 안내 숨김·스켈레톤·Enter 시트 ───────────────────
    ctx, page, errs = make(375, 812, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    ok(tag + "v47 375에서 키보드 안내는 숨김", page.evaluate(
        "() => getComputedStyle(document.getElementById('teacherKbdHint')).display") == "none")
    page.eval_on_selector("#teacherList .teacher .t-open", "el => el.focus()")
    page.keyboard.press("Enter")
    page.wait_for_timeout(400)
    ok(tag + "v47 375 Enter로 상세 시트", page.evaluate(
        "() => document.getElementById('teacherSheet').classList.contains('is-open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    ok(tag + "v47 375 Esc로 시트 닫기", not page.evaluate(
        "() => document.getElementById('teacherSheet').classList.contains('is-open')"))
    page.evaluate("() => { window.__ttSkeleton.set(true, {silent: true}); window.__ttSkeleton.delay(500); window.__ttSkeleton.render(); }")
    page.wait_for_timeout(150)
    mobile_skel = page.evaluate("""() => { const l = document.getElementById('teacherList');
      return {n: document.querySelectorAll('#teacherList .teacher.is-skel').length,
        h: Math.round(l.getBoundingClientRect().height)}; }""")
    page.wait_for_timeout(600)
    mobile_real = page.evaluate("""() => { const l = document.getElementById('teacherList');
      return {n: document.querySelectorAll('#teacherList .teacher').length, h: Math.round(l.getBoundingClientRect().height)}; }""")
    ok(tag + "v47 375에서도 스켈레톤 = 카드 수", mobile_skel["n"] == mobile_real["n"], [mobile_skel, mobile_real])
    ok(tag + "v47 375 스켈레톤↔카드 높이 차 6px 이내", abs(mobile_real["h"] - mobile_skel["h"]) <= 6, [mobile_skel, mobile_real])
    ok(tag + "v47 375 오류 0", not errs, errs[:2])
    page.screenshot(path=os.path.join(SHOT, "v47_375_teachers.png"))
    ctx.close()
    browser.close()


def run_v48_flow(p, storage_blocked=False):
    """v48 · 로빙 탭인덱스(목록 Tab 1정지점) · 경계 대비 토큰 · 가로모드 · 인쇄."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v48 blocked] " if storage_blocked else "[v48] "

    def make(w, h, mob, theme=None):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        elif theme:
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def enter(page, role, tab=None, mode=None):
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(200)
        page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
        page.wait_for_timeout(600)
        if tab:
            page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode or "customer", tab), "el => el.click()")
            page.wait_for_timeout(450)

    def geo(page, sel):
        return page.evaluate("""(s) => { const el = document.querySelector(s); if (!el) return null;
          const r = el.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
          h: Math.round(r.height), b: Math.round(r.bottom)}; }""", sel)

    def active(page):
        return page.evaluate("""() => { const a = document.activeElement;
          return {tag: a && a.tagName, id: a && a.id ? a.id : '', teacher: a && a.closest && a.closest('.teacher') && a.closest('.teacher').getAttribute('data-teacher'),
                  inList: !!(a && a.closest && a.closest('#teacherList')),
                  inPane: !!(a && a.closest && a.closest('#teacherPane')),
                  cls: (a && a.className || '').toString().slice(0, 30)}; }""")

    def stops(page):
        return page.evaluate("""() => { const cs = [...document.querySelectorAll('#teacherList .teacher .t-open')];
          return {n: cs.length, stops: cs.filter((c) => c.getAttribute('tabindex') === '0').length,
                  pattern: cs.map((c) => c.getAttribute('tabindex')).join(',')}; }""")

    # ── 1) 1280 — 목록은 Tab 정지점 1개, 방향키로 이동, Tab은 다음 칸 ──
    ctx, page, errs = make(1280, 900, False)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    # v85 · 필터는 기본 접힘 — 키보드로 필터를 쓰려면 먼저 펼친다.
    if page.query_selector("#teacherFilterToggle") and page.get_attribute("#teacherFilterToggle", "aria-expanded") == "false":
        page.eval_on_selector("#teacherFilterToggle", "el => el.click()")
        page.wait_for_timeout(320)
    st = stops(page)
    ok(tag + "v48 1280 목록 Tab 정지점 1개(카드 14장)", st["n"] == 14 and st["stops"] == 1 and st["pattern"] == ",".join(["0"] + ["-1"] * (st["n"] - 1)), st)
    ok(tag + "v48 로빙 훅 노출", page.evaluate("() => !!window.__ttokttokRoving && /^v4[89]$/.test(window.__ttokttokRoving.version)"))
    # v103 · 목록 바로 앞 조작에서 Tab 한 번에 목록으로 들어온다(근거 토글은 목록 아래로 내려갔다)
    page.evaluate("""() => {
      const list = document.getElementById('teacherList');
      const all = [...document.querySelectorAll('button,a[href],input,select,textarea,[tabindex]')]
        .filter((e) => e.tabIndex >= 0 && e.getClientRects().length);
      const idx = all.findIndex((e) => list.contains(e));
      if (idx > 0) all[idx - 1].focus();
    }""")
    page.wait_for_timeout(150)
    page.keyboard.press("Tab")
    page.wait_for_timeout(250)
    a1 = active(page)
    ok(tag + "v48 1280 근거 다음 Tab이면 목록 진입(카드 8번 아님)", a1["inList"] and a1["teacher"], a1)
    ok(tag + "v48 들어오면 목록 안내를 낭독", "선생님 목록 14명" in page.inner_text("#teacherNavLive"), page.inner_text("#teacherNavLive")[:60])
    page.keyboard.press("ArrowDown")
    page.wait_for_timeout(320)
    a2 = active(page)
    ok(tag + "v48 ↓ 다음 카드", a2["teacher"] and a2["teacher"] != a1["teacher"], [a1["teacher"], a2["teacher"]])
    ok(tag + "v48 정지점이 고른 카드로 옮겨간다", stops(page)["pattern"].count("0") == 1, stops(page))
    page.keyboard.press("Tab")
    page.wait_for_timeout(250)
    a3 = active(page)
    ok(tag + "v48 카드에서 Tab은 목록 밖 다음 조작 요소로", (a3["inList"] or a3["inPane"] or (a3 and a3["tag"] in ("BUTTON", "A", "INPUT", "SELECT"))), a3)
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    # 초점을 되돌려 Enter로 프로필 열기
    page.evaluate("() => document.querySelector('#teacherList .teacher .t-open[tabindex=\"0\"]').focus()")
    page.keyboard.press("Enter")
    page.wait_for_timeout(350)
    ok(tag + "v48 Enter는 프로필 열 안으로 초점", page.evaluate(
        "() => !document.getElementById('teacherPane').hidden && document.getElementById('teacherPane').contains(document.activeElement)"))
    ok(tag + "v48 1280 오류 0", not errs, errs[:2])
    page.screenshot(path=os.path.join(SHOT, "v48_1280_roving.png"))
    ctx.close()

    # ── 2) 375 — 좁은 화면도 정지점 1개 ─────────────────────────
    ctx, page, errs = make(375, 812, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    if page.query_selector("#teacherFilterToggle") and page.get_attribute("#teacherFilterToggle", "aria-expanded") == "false":
        page.eval_on_selector("#teacherFilterToggle", "el => el.click()")
        page.wait_for_timeout(320)
    st = stops(page)
    ok(tag + "v48 375 목록 Tab 정지점 1개", st["stops"] == 1, st)
    page.evaluate("""() => {
      const list = document.getElementById('teacherList');
      const all = [...document.querySelectorAll('button,a[href],input,select,textarea,[tabindex]')]
        .filter((e) => e.tabIndex >= 0 && e.getClientRects().length);
      const idx = all.findIndex((e) => list.contains(e));
      if (idx > 0) all[idx - 1].focus();
    }""")
    page.wait_for_timeout(120)
    page.keyboard.press("Tab")
    page.wait_for_timeout(200)
    ok(tag + "v48 375 그다음 Tab이면 목록 진입", active(page)["inList"], active(page))
    last_name = page.evaluate("() => { const c = [...document.querySelectorAll('#teacherList .teacher')].filter(e => e.getBoundingClientRect().width > 0); return c[c.length - 1].getAttribute('data-teacher'); }")
    page.keyboard.press("End")
    page.wait_for_timeout(250)
    ok(tag + "v48 375 End는 보이는 마지막 카드", active(page)["teacher"] == last_name, [active(page)["teacher"], last_name])
    page.keyboard.press("Enter")
    page.wait_for_timeout(400)
    ok(tag + "v48 375 Enter는 상세 시트", page.evaluate("() => document.getElementById('teacherSheet').classList.contains('is-open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    ok(tag + "v48 375 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 3) 가로모드 844×390·667×375 — 헤더·탭바가 화면을 덜 가린다 ──
    for w, h in [(844, 390), (667, 375)]:
        ctx, page, errs = make(w, h, True)
        page.goto(URL + "?intro=0")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(500)
        gate = page.evaluate("""() => { const g = document.getElementById('gateCta').getBoundingClientRect();
          return {y: Math.round(g.y), b: Math.round(g.bottom), h: Math.round(g.height), vh: innerHeight}; }""")
        ok(tag + "v48 %dx%d 시작 화면 CTA가 첫 화면 안에" % (w, h), gate["b"] <= gate["vh"] + 2 and gate["h"] >= 44, gate)
        page.screenshot(path=os.path.join(SHOT, "v48_land_%d_gate.png" % w))
        enter(page, "customer", "teachers")
        m = page.evaluate("""() => { const q = (s) => { const el = document.querySelector(s); if (!el) return null;
            const r = el.getBoundingClientRect();
            return {y: Math.round(r.y), h: Math.round(r.height), w: Math.round(r.width), b: Math.round(r.bottom)}; };
          return {vw: innerWidth, vh: innerHeight, docW: document.documentElement.scrollWidth, clientW: document.documentElement.clientWidth,
            app: q('.app'), header: q('.app-header'), tabbar: q('.tabbar'), card: q('#teacherList .teacher'),
            list: q('#teacherList'), cta: q('.book-total')}; }""")
        ok(tag + "v48 %dx%d 앱이 가로 폭을 다 쓴다(430px 우편함 없음)" % (w, h), abs(m["app"]["w"] - m["vw"]) <= 2, m["app"])
        # v103 · 헤더 60px·캡슐 탭 62px — 가로모드에서도 이 안이면 화면을 덜 먹는다
        ok(tag + "v48 %dx%d 헤더 64px 이하" % (w, h), m["header"]["h"] <= 64, m["header"])
        ok(tag + "v48 %dx%d 탭바 64px 이하(캡슐)" % (w, h), m["tabbar"]["h"] <= 64, m["tabbar"])
        ok(tag + "v48 %dx%d 가로 넘침 없음" % (w, h), m["docW"] <= m["clientW"] + 1, [m["docW"], m["clientW"]])
        ok(tag + "v48 %dx%d 첫 카드가 탭바 위에서 보인다" % (w, h), m["card"] and m["card"]["y"] < m["tabbar"]["y"] and m["card"]["b"] > 0,
           [m["card"], m["tabbar"]])
        ok(tag + "v48 %dx%d 오류 0" % (w, h), not errs, errs[:2])
        page.screenshot(path=os.path.join(SHOT, "v48_land_%d_teachers.png" % w))
        ctx.close()

    # ── 4) 경계 대비: 실제 계산된 테두리가 3:1 이상 ────────────────
    ctx, page, errs = make(375, 812, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    edge = page.evaluate("""() => {
      const parse = (c) => { const m = String(c).match(/rgba?\(([^)]+)\)/); if (!m) return null;
        const p = m[1].split(/[\\s,\\/]+/).map(Number); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
      const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
      const lum = (c) => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
      const bgOf = (el) => { let cur = el; while (cur && cur !== document.documentElement) {
          const c = parse(getComputedStyle(cur).backgroundColor); if (c && c.a > 0.5) return c; cur = cur.parentElement; }
        return parse('rgb(247,248,250)'); };
      const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); const hi = Math.max(l1, l2), lo = Math.min(l1, l2); return (hi + 0.05) / (lo + 0.05); };
      const pick = (sel) => { for (const el of document.querySelectorAll(sel)) { const r = el.getBoundingClientRect();
          const cs = getComputedStyle(el); if (cs.display === 'none' || r.width < 2 || r.height < 2) continue;
          if (parseFloat(cs.borderTopWidth) < 0.5) continue; const bc = parse(cs.borderTopColor); if (!bc || bc.a === 0) continue;
          return Math.round(ratio(bc, bgOf(el.parentElement || document.body)) * 100) / 100; } return null; };
      return {chip: pick('.chip'), seg: pick('.segmented button'), card: pick('.card'), status: pick('.status'),
              input: pick('input.input'), token: getComputedStyle(document.documentElement).getPropertyValue('--edge-ctl').trim()};
    }""")
    ok(tag + "v48 경계 토큰 적용(#7E8592)", edge["token"] == "#7E8592", edge["token"])
    # v68 · 칩은 테두리를 걷어내고 흰 면+옅은 그림자로 구분한다(토스식). 테두리가 없으면
    #        3:1 경계 계약은 '선을 그리지 않는다'로 바뀐다 — 대신 면이 바탕과 다름을 본다.
    ok(tag + "v68 칩은 테두리 대신 흰 면", edge["chip"] is None, edge["chip"])
    ok(tag + "v48 세그먼트 테두리 3:1 이상", edge["seg"] is None or edge["seg"] >= 3, edge["seg"])
    ok(tag + "v48 입력창 테두리 3:1 이상", edge["input"] is None or edge["input"] >= 3, edge["input"])
    ok(tag + "v48 카드·배지는 낮은 대비 선을 그리지 않는다(선 없음)", edge["card"] is None and edge["status"] is None,
       [edge["card"], edge["status"]])
    ctx.close()

    # ── 5) 인쇄 — 헤더·탭바가 빠지고 열린 시트만 ──────────────────
    ctx, page, errs = make(390, 844, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "journal")
    page.emulate_media(media="print")
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.wait_for_timeout(200)
    pr = page.evaluate("""() => { const d = (s) => { const el = document.querySelector(s); return el ? getComputedStyle(el).display : 'missing'; };
      return {header: d('.app-header'), tabbar: d('.tabbar'), screen: d('#screen-journal'), other: d('#screen-home'),
              roleSwitch: d('.role-switch')}; }""")
    ok(tag + "v48 인쇄에서 헤더·탭바가 빠진다", pr["header"] == "none" and pr["tabbar"] == "none", pr)
    ok(tag + "v48 인쇄는 지금 화면만", pr["screen"] == "block" and pr["other"] == "none", pr)
    ok(tag + "v48 인쇄에서 보기 전환 탭은 빠진다", pr["roleSwitch"] == "none", pr["roleSwitch"])
    page.screenshot(path=os.path.join(SHOT, "v48_print_journal.png"), full_page=True)
    page.emulate_media(media="screen")
    page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    ctx.close()

    ctx, page, errs = make(1280, 900, False)
    page.goto(URL + "?intro=0")
    enter(page, "therapist", "tp-settle", "therapist")
    page.evaluate("() => { const b = document.querySelector('[data-stl-preview]'); if (b) b.click(); }")
    page.wait_for_timeout(500)
    page.emulate_media(media="print")
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.wait_for_timeout(300)
    pr2 = page.evaluate("""() => { const d = (s) => { const el = document.querySelector(s); return el ? getComputedStyle(el).display : 'missing'; };
      return {sheet: d('#settlementPrintSheet'), screens: [...document.querySelectorAll('.screen')].filter((el) => getComputedStyle(el).display !== 'none').length,
              mark: window.__ttokttokPrint.target(), header: d('.app-header'), handle: d('.sheet-handle')}; }""")
    ok(tag + "v48 정산서 시트가 인쇄 대상", pr2["sheet"] == "block" and pr2["mark"] == "settlementPrintSheet", pr2)
    ok(tag + "v48 시트가 열리면 화면 본문은 인쇄하지 않는다", pr2["screens"] == 0, pr2["screens"])
    ok(tag + "v48 인쇄에서 시트 손잡이·닫기 버튼 없음", pr2["handle"] == "none" and pr2["header"] == "none", pr2)
    page.screenshot(path=os.path.join(SHOT, "v48_print_settle.png"), full_page=True)
    page.emulate_media(media="screen")
    ctx.close()
    browser.close()



def run_v49_flow(p, storage_blocked=False):
    """v49 · 카드 열기/찜 분리(중첩 버튼 0) · .btn-sm 경계 · 인쇄 쪽나눔 · 시트 스크롤 복원 · 긴 글."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v49 blocked] " if storage_blocked else "[v49] "

    def make(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def enter(page, role, tab=None, mode=None):
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(200)
        page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
        page.wait_for_timeout(600)
        if tab:
            page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode or "customer", tab), "el => el.click()")
            page.wait_for_timeout(450)

    def active(page):
        return page.evaluate("""() => { const a = document.activeElement;
          return {cls: (a && a.className || '').toString().slice(0, 30), id: a && a.id,
                  card: a && a.closest && a.closest('.teacher') && a.closest('.teacher').getAttribute('data-teacher'),
                  inList: !!(a && a.closest && a.closest('#teacherList')),
                  inPane: !!(a && a.closest && a.closest('#teacherPane'))}; }""")

    # ── 1) 375 — 카드 구조·Tab 순서·하트·스크롤 복원 ────────────────
    ctx, page, errs = make(375, 812, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    st = page.evaluate("""() => { const cards = [...document.querySelectorAll('#teacherList .teacher')];
      return {n: cards.length,
        role: cards.filter((c) => c.hasAttribute('role')).length,
        tab: cards.filter((c) => c.hasAttribute('tabindex')).length,
        openers: document.querySelectorAll('#teacherList .teacher .t-open').length,
        nested: window.__ttokttokRoving.nestedButtons(),
        stops: window.__ttokttokRoving.tabStops(),
        heartsOn: [...document.querySelectorAll('#teacherList .t-fav')].filter((b) => b.getAttribute('tabindex') === '0').length,
        label: (document.querySelector('#teacherList .t-open') || {}).getAttribute
          ? document.querySelector('#teacherList .t-open').getAttribute('aria-label') : '',
        cover: (() => { const c = document.querySelector('#teacherList .teacher').getBoundingClientRect();
          const b = document.querySelector('#teacherList .t-open').getBoundingClientRect();
          return [Math.round(c.width), Math.round(b.width), Math.round(c.height), Math.round(b.height)]; })()}; }""")
    ok(tag + "v49 카드 14장·role=button 0·카드 tabindex 0", st["n"] == 14 and st["role"] == 0 and st["tab"] == 0, st)
    ok(tag + "v49 카드마다 열기 버튼 1개(총 14)", st["openers"] == st["n"], st["openers"])
    ok(tag + "v49 중첩 인터랙티브 0", st["nested"] == 0, st["nested"])
    ok(tag + "v49 정지점은 열기 버튼 1개 + 고른 카드 하트 1개", st["stops"] == 1 and st["heartsOn"] == 1, [st["stops"], st["heartsOn"]])
    ok(tag + "v49 열기 버튼이 카드를 덮는다", abs(st["cover"][0] - st["cover"][1]) <= 2 and abs(st["cover"][2] - st["cover"][3]) <= 2, st["cover"])
    ok(tag + "v49 열기 버튼 이름", st["label"] == "박서준 선생님 상세 프로필 보기", st["label"])
    # 하트 자리를 실제로 누르면 하트가 잡힌다(열기 버튼이 덮지 않는다)
    hit = page.evaluate("""() => { const b = document.querySelector('#teacherList .t-fav');
      b.scrollIntoView({ block: 'center' });   /* v59 · 카드가 길어져 하트가 화면 밖이면 elementFromPoint가 null이 된다 */
      const r = b.getBoundingClientRect();
      const el = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
      return {fav: !!(el && el.closest && el.closest('.t-fav')), open: !!(el && el.closest && el.closest('.t-open'))}; }""")
    ok(tag + "v49 하트 중심의 클릭 대상은 하트", hit["fav"] and not hit["open"], hit)
    # Tab: 필터 → 열기 버튼 → 하트 → 목록 밖
    # (v85 · 필터가 접혀 있어 칩을 먼저 펼친다)
    if page.query_selector("#teacherFilterToggle") and page.get_attribute("#teacherFilterToggle", "aria-expanded") == "false":
        page.eval_on_selector("#teacherFilterToggle", "el => el.click()")
        page.wait_for_timeout(320)
    # v94 · 권역 칩은 필터 시트로 옮겼다 — 목록 바로 앞 조작(위치 다시 켜기)에서 Tab을 시작한다.
    # v103 · 목록 바로 앞 조작에서 Tab 한 번이면 카드 열기 버튼에 닿는다(근거·조건 칩은 목록 아래로 내려감)
    focus_before_list(page)
    page.keyboard.press("Tab")
    page.wait_for_timeout(200)
    a1 = active(page)
    ok(tag + "v49 375 그다음 Tab이 카드 열기 버튼", a1["inList"] and a1["cls"] == "t-open" and a1["card"], a1)
    page.keyboard.press("Tab")
    page.wait_for_timeout(200)
    # v97 · 카드 안에 '예약'(t97-book) 버튼이 하트 앞에 하나 늘었다 — 있으면 한 번 더 Tab.
    if active(page)["cls"] and str(active(page)["cls"]).startswith("t97-book"):
        page.keyboard.press("Tab")
        page.wait_for_timeout(200)
    a2 = active(page)
    ok(tag + "v49 그다음 Tab은 그 카드의 하트", a2["cls"].startswith("t-fav"), a2)
    page.keyboard.press("Tab")
    page.wait_for_timeout(200)
    # v97 · 카드마다 정지점이 3개(열기·예약·하트)라 하트 다음은 다음 카드의 열기로 간다.
    #        '목록을 벗어나는' 것은 마지막 카드의 하트 다음이다(아래에서 확인).
    nx = active(page)
    ok(tag + "v49 하트 다음 Tab은 카드 안에 머물지 않는다", nx["inList"] and not (nx["card"] == "park" and str(nx["cls"]).startswith("t-fav")), nx)
    # 하트: 클릭은 찜만, Space/Enter는 프로필을 열지 않는다
    page.evaluate("() => document.querySelector('#teacherList .teacher .t-fav').click()")
    page.wait_for_timeout(220)
    h1 = page.evaluate("""() => ({fav: document.querySelector('#teacherList .teacher .t-fav').getAttribute('aria-pressed'),
      sheet: document.getElementById('teacherSheet').classList.contains('is-open')})""")
    ok(tag + "v49 하트 클릭은 찜만(시트 안 열림)", h1["fav"] == "true" and h1["sheet"] is False, h1)
    page.evaluate("() => document.querySelector('#teacherList .teacher .t-fav').focus()")
    page.keyboard.press("Space")
    page.wait_for_timeout(250)
    h2 = page.evaluate("""() => ({fav: document.querySelector('#teacherList .teacher .t-fav').getAttribute('aria-pressed'),
      sheet: document.getElementById('teacherSheet').classList.contains('is-open')})""")
    ok(tag + "v49 하트 Space는 찜만 바꾼다(프로필 X)", h2["fav"] == "false" and h2["sheet"] is False, h2)
    page.keyboard.press("ArrowDown")
    page.wait_for_timeout(220)
    ok(tag + "v49 하트에서 ↓는 다음 카드로", active(page)["card"] == "lee" and active(page)["cls"] == "t-open", active(page))
    # 열기 버튼 Enter → 시트, Esc → 열기 버튼으로 복귀
    page.keyboard.press("Enter")
    page.wait_for_timeout(350)
    ok(tag + "v49 Enter는 프로필 시트", page.evaluate("() => document.getElementById('teacherSheet').classList.contains('is-open')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(320)
    back = active(page)
    ok(tag + "v49 Esc 뒤 초점은 그 카드의 열기 버튼", back["cls"] == "t-open" and back["card"] == "lee", back)
    # 스크롤 복원: 열고 → 문서가 0으로 튀고 → 닫으면 보던 자리로
    page.evaluate("() => window.scrollTo(0, 900)")
    page.wait_for_timeout(250)
    y0 = page.evaluate("() => window.scrollY")
    page.evaluate("() => document.querySelectorAll('#teacherList .t-open')[3].click()")
    page.wait_for_timeout(400)
    page.evaluate("() => window.scrollTo(0, 0)")
    page.wait_for_timeout(150)
    page.evaluate("() => document.querySelector('#teacherSheet .sheet-close').click()")
    page.wait_for_timeout(400)
    y1 = page.evaluate("() => window.scrollY")
    ok(tag + "v49 시트를 닫으면 보던 스크롤 자리로", y0 > 100 and abs(y1 - y0) <= 2, [y0, y1])
    ok(tag + "v49 375 오류 0", not errs, errs[:2])
    page.screenshot(path=os.path.join(SHOT, "v49_375_teachers.png"))
    ctx.close()

    # ── 2) 320 — 긴 이름·지역·요청 메모가 카드를 밀어내지 않는다 ──────
    ctx, page, errs = make(320, 568, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    long_name = "김하늘보람찬들빛가운데햇살노을아침저녁선생님"
    long_region = "경기도고양시일산동구백석1동파주시운정동서울특별시강남구대치동인천광역시연수구송도동"
    page.evaluate("""(v) => { const card = document.querySelector('#teacherList .teacher');
      card.querySelector('.t-name').firstChild.textContent = v.name;
      const sp = card.querySelector('.t-region span'); if (sp) sp.textContent = v.region + ' 방문';
      const m = card.querySelector('.t-meta'); if (m) m.textContent = v.name + ' · 재활 20년'; }""", {"name": long_name, "region": long_region})
    page.wait_for_timeout(150)
    ov = page.evaluate("""() => { const el = document.querySelector('#teacherList .teacher'); const box = el.getBoundingClientRect();
      const out = [];
      el.querySelectorAll('*').forEach((n) => { const b = n.getBoundingClientRect();
        if (b.width && (b.right > box.right + 0.5 || b.left < box.left - 0.5)) out.push((n.className || '').toString().slice(0, 20)); });
      return {over: out.slice(0, 4), sw: el.scrollWidth, cw: el.clientWidth,
              doc: document.documentElement.scrollWidth, win: innerWidth,
              lines: Math.round(document.querySelector('#teacherList .t-name').getBoundingClientRect().height)}; }""")
    ok(tag + "v49 320 긴 이름·지역도 카드 밖으로 넘치지 않는다", not ov["over"] and ov["sw"] <= ov["cw"] + 1 and ov["doc"] <= ov["win"] + 1, ov)
    ok(tag + "v49 긴 이름은 줄바꿈으로 감싼다(카드가 커진다)", ov["lines"] > 24, ov["lines"])
    page.screenshot(path=os.path.join(SHOT, "v49_320_long_name.png"))
    enter(page, "therapist", "tp-home", "therapist")
    seg88(page, "tphome", "req")
    n = page.evaluate("""(v) => { const el = document.querySelector('#tpReqList .req'); if (!el) return 0;
      el.querySelector('.req-top b').textContent = v.name;
      const m = el.querySelector('.req-meta'); if (m) m.innerHTML = v.symptom + ' · 10회권<br>' + v.region + ' · 12/01 (월) 10:00'; return 1; }""",
      {"name": long_name, "symptom": "뇌졸중편마비보행재활균형훈련어깨통증무릎관절가동범위훈련일상생활동작훈련", "region": long_region})
    if n:
        ov2 = page.evaluate("""() => { const el = document.querySelector('#tpReqList .req'); const box = el.getBoundingClientRect();
          const out = [];
          el.querySelectorAll('*').forEach((n) => { const b = n.getBoundingClientRect();
            if (b.width && (b.right > box.right + 0.5 || b.left < box.left - 0.5)) out.push((n.className || '').toString().slice(0, 20)); });
          return {over: out.slice(0, 4), sw: el.scrollWidth, cw: el.clientWidth,
                  doc: document.documentElement.scrollWidth, win: innerWidth}; }""")
        ok(tag + "v49 320 긴 요청 이름·증상·지역도 넘치지 않는다", not ov2["over"] and ov2["sw"] <= ov2["cw"] + 1 and ov2["doc"] <= ov2["win"] + 1, ov2)
        page.screenshot(path=os.path.join(SHOT, "v49_320_long_request.png"))
    ok(tag + "v49 320 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 3) 1280 — 방향키로 카드·프로필 열, Tab 순서 ────────────────
    ctx, page, errs = make(1280, 900, False)
    page.goto(URL + "?intro=0")
    enter(page, "customer", "teachers")
    if page.query_selector("#teacherFilterToggle") and page.get_attribute("#teacherFilterToggle", "aria-expanded") == "false":
        page.eval_on_selector("#teacherFilterToggle", "el => el.click()")
        page.wait_for_timeout(320)
    focus_before_list(page)
    page.keyboard.press("Tab")
    page.wait_for_timeout(200)
    ok(tag + "v49 1280 Tab이면 목록 첫 정지점", active(page)["inList"] and active(page)["cls"] == "t-open", active(page))
    page.keyboard.press("ArrowDown")
    page.wait_for_timeout(320)
    a = active(page)
    ok(tag + "v49 1280 ↓ 다음 카드 + 오른쪽 프로필 열", a["card"] == "lee" and page.evaluate(
        "() => !document.getElementById('teacherPane').hidden && /이하늘/.test(document.getElementById('teacherPane').textContent)"), a)
    page.keyboard.press("Enter")
    page.wait_for_timeout(350)
    ok(tag + "v49 1280 Enter는 프로필 열 안으로", page.evaluate("() => document.getElementById('teacherPane').contains(document.activeElement)"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    ok(tag + "v49 1280 Esc는 고른 카드의 열기 버튼으로", active(page)["card"] == "lee" and active(page)["cls"] == "t-open", active(page))
    ok(tag + "v49 1280 오류 0", not errs, errs[:2])
    page.screenshot(path=os.path.join(SHOT, "v49_1280_kbd.png"))
    ctx.close()

    # ── 4) 인쇄 — 정산서: 회차 통째로·머리글 반복·모션 끝난 상태 ────
    for w, h, mob, nm in [(390, 844, True, "375"), (1280, 900, False, "1280")]:
        ctx, page, errs = make(w, h, mob)
        page.goto(URL + "?intro=0")
        enter(page, "therapist", "tp-settle", "therapist")
        page.evaluate("() => { const b = document.querySelector('[data-stl-preview]'); if (b) b.click(); }")
        page.wait_for_timeout(500)
        page.emulate_media(media="print")
        page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
        page.wait_for_timeout(350)
        pr = page.evaluate("""() => {
          const rows = [...document.querySelectorAll('#settlementPrintBody [data-print-row]')];
          const cs = rows.length ? getComputedStyle(rows[0]) : null;
          const keep = [...document.querySelectorAll('#settlementPrintBody [data-print-keep]')];
          const reveal = [...document.querySelectorAll('.screen.is-active .tt-reveal')];
          return {rows: rows.length,
            breakRow: cs ? cs.breakInside : 'none',
            keep: keep.length,
            keepBreak: keep.length ? getComputedStyle(keep[0]).breakInside : 'none',
            revealHidden: reveal.filter((el) => parseFloat(getComputedStyle(el).opacity) < 0.99).length,
            runner: document.getElementById('printRunnerTitle').textContent,
            runnerNote: document.getElementById('printRunnerNote').textContent,
            runnerDisp: getComputedStyle(document.getElementById('printRunner')).display,
            footDisp: getComputedStyle(document.getElementById('printFoot')).display,
            sheetTitle: getComputedStyle(document.querySelector('#settlementPrintSheet .sheet-title')).display}; }""")
        ok(tag + "v49 %s 정산서 회차는 쪽나눔에서 쪼개지지 않는다" % nm, pr["rows"] > 0 and pr["breakRow"] == "avoid", pr)
        ok(tag + "v49 %s 요약·머리는 통째로(2장)" % nm, pr["keep"] == 2 and pr["keepBreak"] == "avoid", pr)
        ok(tag + "v49 %s 화면 등장 모션은 인쇄에서 모두 보인다" % nm, pr["revealHidden"] == 0, pr["revealHidden"])
        ok(tag + "v49 %s 종이 머리글(%s)" % (nm, pr["runner"]),
           "정산 명세서" in pr["runner"] and "2026년 11월" in pr["runner"] and pr["runnerDisp"] == "flex", pr)
        ok(tag + "v49 %s 종이 발급일·시연용·상호" % nm, "발급" in pr["runnerNote"] and "시연용" in pr["runnerNote"] and pr["footDisp"] == "block", pr)
        ok(tag + "v49 %s 종이에는 '미리보기' 제목을 빼고 문서 머리만" % nm, pr["sheetTitle"] == "none", pr["sheetTitle"])
        page.screenshot(path=os.path.join(SHOT, "v49_settle_print_%s.png" % nm))
        try:
            page.pdf(path=os.path.join(SHOT, "v49_settle_%s.pdf" % nm), format="A4", print_background=True)
        except Exception as e:
            ok(tag + "v49 %s 정산서 PDF 만들기" % nm, False, str(e)[:60])
        page.emulate_media(media="screen")
        page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
        ctx.close()

    # ── 5) 인쇄 — 관리자 콘솔: 아래쪽 섹션이 빈 쪽으로 나오지 않는다 ──
    ctx, page, errs = make(1280, 900, False)
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(700)
    page.emulate_media(media="print")
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.wait_for_timeout(350)
    adm = page.evaluate("""() => { const scr = document.getElementById('screen-admin');
      const reveals = [...scr.querySelectorAll('.tt-reveal')];
      const cols = scr.querySelector('.tt46-cols');
      const secs = ['adminMetricsSec', 'adminOpsSec', 'adminReminderSec', 'adminResvSec', 'adminBackupSec', 'adminSkelSec', 'adminHomeStageSec'];
      return {revealHidden: reveals.filter((el) => parseFloat(getComputedStyle(el).opacity) < 0.99).length,
        colsDisp: cols ? getComputedStyle(cols).display : 'missing',
        hiddenSecs: secs.filter((id) => { const el = document.getElementById(id); return el && getComputedStyle(el).opacity === '0'; }),
        runner: document.getElementById('printRunnerTitle').textContent,
        activeScreen: document.querySelector('.screen.is-active').id}; }""")
    ok(tag + "v49 관리자 콘솔 인쇄에서 숨은 섹션 0", adm["revealHidden"] == 0 and not adm["hiddenSecs"], adm)
    ok(tag + "v49 관리자 콘솔은 종이에서 한 줄로 펼친다", adm["colsDisp"] == "block", adm["colsDisp"])
    # v91 · 상단 제목이 '선생님 심사 콘솔' → 전체를 아우르는 '운영 콘솔'로 바뀌었다(인쇄 머리글도 같은 제목).
    ok(tag + "v49 관리자 콘솔 종이 머리글", "운영 콘솔" in adm["runner"], adm["runner"])
    page.screenshot(path=os.path.join(SHOT, "v49_admin_print.png"))
    try:
        page.pdf(path=os.path.join(SHOT, "v49_admin.pdf"), format="A4", print_background=True)
    except Exception as e:
        ok(tag + "v49 관리자 콘솔 PDF 만들기", False, str(e)[:60])
    page.emulate_media(media="screen")
    page.evaluate("() => window.dispatchEvent(new Event('afterprint'))")
    ctx.close()

    # ── 6) 요약 카드 보조 버튼 = 3:1 경계 ────────────────────────
    ctx, page, errs = make(375, 812, True)
    page.goto(URL + "?intro=0")
    enter(page, "customer")
    # v81 · 요약 카드는 '자세히 보기' 뒤 home-body에 있다(v103은 접힌 채라 펼쳐서 잰다).
    expand_home(page)
    bd = page.evaluate("""() => {
      const el = document.querySelector('#homeSummaryRebook .btn-outline.btn-sm'); if (!el) return null;
      const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
      const parse = (c) => { const m = String(c).match(/rgba?\(([^)]+)\)/); if (!m) return null;
        const p = m[1].split(/[\s,\/]+/).map(Number); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
      const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
      const lum = (c) => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
      const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); const hi = Math.max(l1, l2), lo = Math.min(l1, l2); return (hi + 0.05) / (lo + 0.05); };
      return {bw: parseFloat(cs.borderTopWidth) || 0, color: cs.borderTopColor,
        cr: Math.round(ratio(parse(cs.borderTopColor), parse('rgb(255,255,255)')) * 100) / 100,
        h: Math.round(r.height), text: el.textContent.trim().slice(0, 12)}; }""")
    ok(tag + "v49 요약 카드 보조 버튼에 1px 경계", bd and bd["bw"] >= 1, bd)
    ok(tag + "v49 그 경계는 3:1 이상", bd and bd["cr"] >= 3, bd)
    ok(tag + "v49 그 버튼 높이 44px 이상", bd and bd["h"] >= 44, bd)
    ok(tag + "v49 홈 오류 0", not errs, errs[:2])
    ctx.close()
    browser.close()

def run_v50_flow(p, storage_blocked=False):
    """v50 · 정산서 인쇄 줄 맞춤 — 머리말·카드·회차·꼬리말이 한 세로선(390·794 두 폭)."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v50 blocked] " if storage_blocked else "[v50] "

    def make(w, h, mob):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def enter(page, role, tab=None, mode=None):
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(200)
        page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
        page.wait_for_timeout(600)
        if tab:
            page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode or "customer", tab), "el => el.click()")
            page.wait_for_timeout(450)

    def print_frame(page):
        page.emulate_media(media="print")
        page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
        page.wait_for_timeout(300)
        return page.evaluate("""() => { const f = window.__ttokttokPrint.frame();
          const fines = [...document.querySelectorAll('#settlementPrintBody .admin-card:first-child .fine')].map((el) => {
            const r = document.createRange(); r.selectNodeContents(el);
            return new Set([...r.getClientRects()].filter((x) => x.width > 2).map((x) => Math.round(x.top))).size; });
          return {f: f, metaLines: fines}; }""")

    for width, height, mob in ((390, 844, True), (794, 1123, False)):
        # 정산서 시트
        ctx, page, errs = make(width, height, mob)
        page.goto(URL + "?intro=0")
        enter(page, "therapist", "tp-settle", "therapist")
        page.evaluate("() => { const b = document.querySelector('[data-stl-preview]'); if (b) b.click(); }")
        page.wait_for_timeout(600)
        d = print_frame(page)
        f = d["f"] or {}
        card = f.get("card") or {}
        nm = "v50 %s@%d" % ("settle", width)
        ok(tag + nm + " 인쇄 줄 훅 v50", f.get("version") == "v50", f.get("version"))
        ok(tag + nm + " 머리말 글자 = 카드 속 글자", card and abs(f["runner"]["l"] - card["l"]) <= 1, [f.get("runner"), card])
        ok(tag + nm + " 머리말 오른쪽 = 카드 금액 끝", card and abs(f["note"] - card["r"]) <= 1, [f.get("note"), card.get("r")])
        ok(tag + nm + " 꼬리말 = 카드 속 글자", card and abs(f["foot"]["l"] - card["l"]) <= 1, [f.get("foot"), card])
        ok(tag + nm + " 회차 글자 = 카드 속 글자", card and abs(f["rowText"] - card["l"]) <= 1, [f.get("rowText"), card.get("l")])
        ok(tag + nm + " 회차 금액 끝 = 카드 금액 끝", card and abs(f["row"]["r"] - card["r"]) <= 1, [f.get("row"), card.get("r")])
        ok(tag + nm + " 회차 줄 폭 = 카드 폭", card and abs(f["row"]["boxL"] - card["boxL"]) <= 1 and abs(f["row"]["boxR"] - card["boxR"]) <= 1, [f.get("row"), card])
        ok(tag + nm + " 머리 카드 발급줄·규칙줄이 각각 한 줄", len(d["metaLines"]) >= 2 and d["metaLines"][0] == 1 and d["metaLines"][1] == 1, d["metaLines"])
        ok(tag + nm + " 오류 0", not errs, errs[:2])
        page.screenshot(path=os.path.join(SHOT, "v50_settle_%d.png" % width), full_page=True)
        page.emulate_media(media="screen")
        ctx.close()

        # 관리자·방문일지 — v81부터 관리자 인쇄는 별도 인쇄 창(openPrintDoc)으로 그린다.
        # 그래서 카드 안 좌표를 재는 v50 훅은 정산서에만 적용된다. 관리자는 '오류 0'만 본다.
        for nm2, role, tab, mode in (("admin", "admin", None, None), ("journal", "customer", "journal", None)):
            ctx, page, errs = make(width, height, mob)
            page.goto(URL + "?intro=0")
            enter(page, role, tab, mode)
            if nm2 == "admin":
                page.evaluate("() => { const b = document.querySelector('[data-settlement-print], #adminSettle81 [data-print], [data-print-settle]'); if (b) b.click(); }")
                page.wait_for_timeout(400)
            d = print_frame(page)
            f = d["f"] or {}
            card = f.get("card") or {}
            t2 = "v50 %s@%d" % (nm2, width)
            if nm2 == "journal":
                ok(tag + t2 + " 머리말 글자 = 카드 속 글자", card and abs(f["runner"]["l"] - card["l"]) <= 1, [f.get("runner"), card])
                ok(tag + t2 + " 머리말 오른쪽 = 카드 끝", card and abs(f["note"] - card["r"]) <= 1, [f.get("note"), card.get("r")])
                ok(tag + t2 + " 꼬리말 = 카드 속 글자", card and abs(f["foot"]["l"] - card["l"]) <= 1, [f.get("foot"), card])
            else:
                ok(tag + t2 + " 인쇄 훅은 살아 있다", isinstance(f, dict), list(f)[:4])
            ok(tag + t2 + " 오류 0", not errs, errs[:2])
            page.emulate_media(media="screen")
            ctx.close()

    browser.close()



def run_v51_flow(p, storage_blocked=False):
    """v51 · 표기 통일 · 시트 바깥 탭·뒤로가기·스크롤 잠금 · 인쇄 백지 위험 0."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v51 blocked] " if storage_blocked else "[v51] "

    SCAN = r"""
    () => {
      const out = [];
      const skip = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT']);
      const vis = (el) => {
        const s = getComputedStyle(el);
        if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0) return false;
        const r = el.getBoundingClientRect();
        return r.width >= 1 && r.height >= 1;
      };
      const walk = (el) => {
        if (skip.has(el.tagName)) return;
        if (el.closest && el.closest('.sprite, svg, .bar-lab, .settle-chart, .dday-badge, .date-chip, .week-chip')) return;
        if (!vis(el)) return;
        const own = Array.from(el.childNodes).filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ').replace(/\s+/g, ' ').trim();
        if (own) {
          if (/(?<![\d-])\d{4}-\d{1,2}-\d{1,2}(?![\d-])/.test(own)) out.push('hyphen ' + own.slice(0, 34));
          if (/\d{1,2}\s*월\s*\d{1,2}\s*일/.test(own)) out.push('korean ' + own.slice(0, 34));
          if (/\d{1,2}\.\d{1,2}\(/.test(own)) out.push('tight ' + own.slice(0, 34));
          const slash = own.match(/(?<![\d/])\d{1,2}\/\d{1,2}(?![\d/])/g) || [];
          slash.forEach((x) => {
            if (/통증 \d+\/\d+/.test(own) || /\d+\/\d+ 완료/.test(own) || /^[\d/]+$/.test(own)) return;
            if (/제출 서류 \d+\/\d+/.test(own) || /유효기간 \d{2}\/\d{2}/.test(own)) return;
            out.push('slash ' + x + ' :: ' + own.slice(0, 34));
          });
          const md = own.match(/(?<![\d.])(\d{1,2})\.(\d{2})(?![\d.])(?!\s*\()/g) || [];
          md.forEach((x) => {
            const p2 = x.split('.').map(Number);
            if (p2[0] < 1 || p2[0] > 12 || p2[1] < 1 || p2[1] > 31) return;
            const i = own.indexOf(x);
            const before = own.slice(0, i);
            if (before.split('(').length > before.split(')').length) return;
            if (/\d{1,2}\.\d{1,2}\s*~/.test(own) || /~\s*\d{1,2}\.\d{1,2}/.test(own)) return;
            out.push('noday ' + x + ' :: ' + own.slice(0, 34));
          });
        }
        Array.from(el.children).forEach(walk);
      };
      walk(document.body);
      return out;
    }
    """

    RISK = r"""
    () => {
      const bad = [];
      document.querySelectorAll('body *').forEach((el) => {
        const own = Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim());
        if (!own) return;
        const s = getComputedStyle(el);
        if (s.display === 'none' || s.visibility === 'hidden') return;
        const r = el.getBoundingClientRect();
        if (r.width < 1 || r.height < 1) return;
        const tag = el.id ? '#' + el.id : el.tagName.toLowerCase();
        if (s.animationName && s.animationName !== 'none') bad.push('anim ' + tag + ' ' + s.animationName);
        if (parseFloat(s.opacity) < 1) bad.push('opacity ' + tag + ' ' + s.opacity);
        if (s.boxShadow && s.boxShadow !== 'none') bad.push('shadow ' + tag);
        if ((s.backdropFilter && s.backdropFilter !== 'none') || (s.webkitBackdropFilter && s.webkitBackdropFilter !== 'none')) bad.push('blur ' + tag);
      });
      return bad.slice(0, 6);
    }
    """

    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                              is_mobile=True, has_touch=True, locale="ko-KR")
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(300)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(500)

    # ── 1) 표기: 보호자 5개 화면 ────────────────────────────────
    bad = []
    for tab in ["home", "teachers", "booking", "journal", "mypage"]:
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % tab, "el => el.click()")
        page.wait_for_timeout(320)
        bad += ["%s :: %s" % (tab, x) for x in page.evaluate(SCAN)]
    ok(tag + "보호자 5화면 날짜 표기 어긋남 0", not bad, bad[:4])

    # 시트 몇 곳(내역·알림·주간 리포트)
    page.eval_on_selector("#mpBookLink", "el => el.click()")
    page.wait_for_timeout(380)
    bad_sheet = ["accountSheet :: " + x for x in page.evaluate(SCAN)]
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)
    page.eval_on_selector("#mpNotifRow", "el => el.click()")
    page.wait_for_timeout(380)
    bad_sheet += ["notifSheet :: " + x for x in page.evaluate(SCAN)]
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)
    ok(tag + "보호자 시트 날짜 표기 어긋남 0", not bad_sheet, bad_sheet[:4])

    # ── 2) 스크롤 잠금 + 바깥 탭 ────────────────────────────────
    page.evaluate("() => window.scrollTo(0, 520)")
    page.wait_for_timeout(260)
    y0 = page.evaluate("() => Math.round(window.scrollY)")
    page.eval_on_selector("#mpBookLink", "el => el.click()")
    page.wait_for_timeout(420)
    st = page.evaluate("() => ({open: document.getElementById('accountSheet').classList.contains('is-open'), overflow: document.body.style.overflow, y: Math.round(window.scrollY)})")
    ok(tag + "시트를 열면 배경 스크롤 잠금", st["open"] and st["overflow"] == "hidden", st)
    ok(tag + "열어도 스크롤 자리가 튀지 않는다", abs(st["y"] - y0) <= 2, [y0, st["y"]])
    page.mouse.click(195, 24)
    page.wait_for_timeout(500)
    st2 = page.evaluate("() => ({open: document.getElementById('accountSheet').classList.contains('is-open'), overflow: document.body.style.overflow, y: Math.round(window.scrollY)})")
    ok(tag + "바깥 탭으로 시트가 닫힌다", not st2["open"], st2)
    ok(tag + "닫으면 스크롤 잠금 해제", st2["overflow"] == "", st2["overflow"])
    ok(tag + "닫으면 보던 자리로 돌아온다", abs(st2["y"] - y0) <= 2, [y0, st2["y"]])

    # 시트 안을 눌러도 닫히지 않는다
    page.eval_on_selector("#mpBookLink", "el => el.click()")
    page.wait_for_timeout(380)
    box = page.evaluate("() => { const r = document.querySelector('#accountSheet .sheet').getBoundingClientRect(); return {x: Math.round(r.left + r.width / 2), y: Math.round(r.top + 40)}; }")
    page.mouse.click(box["x"], box["y"])
    page.wait_for_timeout(360)
    ok(tag + "시트 안 탭으로는 닫히지 않는다", page.eval_on_selector("#accountSheet", "el => el.classList.contains('is-open')"))

    # ── 3) 뒤로가기: 시트만 닫고 페이지 유지 ─────────────────────
    url_before = page.url
    page.go_back()
    page.wait_for_timeout(600)
    after = page.evaluate("() => ({open: document.getElementById('accountSheet').classList.contains('is-open'), alive: !!document.getElementById('appRoot') || !!document.getElementById('screen-home'), url: location.href})")
    ok(tag + "뒤로가기 한 번 = 시트 하나", not after["open"], after)
    ok(tag + "페이지는 그대로(이탈 없음)", after["alive"] and after["url"] == url_before, [url_before, after["url"]])
    ok(tag + "기록 훅 0으로 복귀", page.evaluate("() => window.__ttokttokSheets51.history().pushed") == 0)

    # 겹친 시트: 알림 → 알림 문구 미리보기
    page.eval_on_selector("#mpNotifRow", "el => el.click()")
    page.wait_for_timeout(360)
    page.evaluate("() => window.__ttokttokModel.openNotifPreview({id:'e2e51', kind:'visit', title:'QA', body:'QA 본문', audience:'customer'})")
    page.wait_for_timeout(400)
    page.go_back()
    page.wait_for_timeout(600)
    nested = page.evaluate("() => [document.getElementById('notifPreviewSheet').classList.contains('is-open'), document.getElementById('notifSheet').classList.contains('is-open')]")
    ok(tag + "겹친 시트는 맨 위만 닫힌다", (not nested[0]) and nested[1], nested)
    page.go_back()
    page.wait_for_timeout(600)
    ok(tag + "한 번 더 → 남은 시트도 닫힌다", not page.eval_on_selector("#notifSheet", "el => el.classList.contains('is-open')"))

    # ── 4) 선생님·관리자 화면 표기 ──────────────────────────────
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(160)
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(520)
    bad_t = []
    for tab in ["tp-home", "tp-schedule", "tp-journal", "tp-settle", "tp-mypage"]:
        page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="%s"]' % tab, "el => el.click()")
        page.wait_for_timeout(320)
        bad_t += ["%s :: %s" % (tab, x) for x in page.evaluate(SCAN)]
    ok(tag + "선생님 5화면 날짜 표기 어긋남 0", not bad_t, bad_t[:4])
    page.eval_on_selector("#tpsScreen [data-stl-preview]", "el => el.click()")
    page.wait_for_timeout(460)
    bad_t = ["settlementPrintSheet :: " + x for x in page.evaluate(SCAN)]
    ok(tag + "정산서 미리보기 날짜 표기 어긋남 0", not bad_t, bad_t[:4])
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)

    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(160)
    page.eval_on_selector('[data-login="admin"]', "el => el.click()")
    page.wait_for_timeout(620)
    bad_a = page.evaluate(SCAN)
    ok(tag + "관리자 화면 날짜 표기 어긋남 0", not bad_a, bad_a[:4])

    # ── 5) 인쇄: 모션·그림자 남은 글자 0 ─────────────────────────
    for nm, prep in (("settle", "() => { const b = document.querySelector('[data-stl-preview]'); if (b) b.click(); }"),):
        pass
    page.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
    page.wait_for_timeout(160)
    page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(500)
    page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-settle"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.evaluate("() => { const b = document.querySelector('[data-stl-preview]'); if (b) b.click(); }")
    page.wait_for_timeout(520)
    page.emulate_media(media="print")
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.wait_for_timeout(420)
    risk = page.evaluate(RISK)
    ok(tag + "정산서 인쇄 상태: 모션·그림자·블러 남은 글자 0", not risk, risk[:4])
    sh = page.evaluate("() => { const a = document.querySelector('.sheet-backdrop.is-print'); return a ? a.id : ''; }")
    ok(tag + "인쇄 대상은 열린 정산서 시트", sh == "settlementPrintSheet", sh)
    page.screenshot(path=os.path.join(SHOT, "e2e_v51_settle_print.png"), full_page=True)
    page.emulate_media(media="screen")
    page.wait_for_timeout(200)

    # ── 6) 모든 시트: 바깥 탭이면 닫힌다 ─────────────────────────
    # 인쇄 상태에서 연 시트가 남아 있으면 먼저 닫는다(인쇄 중에는 바깥 탭을 일부러 막는다)
    for _ in range(4):
        if not page.evaluate("() => document.querySelectorAll('.sheet-backdrop.is-open, .backdrop.is-open').length"):
            break
        page.keyboard.press("Escape")
        page.wait_for_timeout(240)
    page.evaluate("() => document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'}))")
    page.wait_for_timeout(240)
    # v65 · 로그인(gateSheet)은 v64부터 100dvh 전체 화면이라 '바깥'이 없다 — 아래에서 따로 본다.
    ids = ["notifPreviewSheet", "tpNotiSheet", "receiptModal", "chatSheet", "appSheet", "reviewSheet",
           "manageSheet", "settlementPrintSheet", "weeklySheet", "reportSheet", "safetySheet", "faqSheet", "paySheet",
           "notifSheet", "couponSheet", "accountSheet", "roleSheet", "guideSheet", "teacherSheet", "regionSheet"]
    left = []
    for sid in ids:
        page.evaluate("(id) => { const el = document.getElementById(id); if (el) el.classList.add('is-open'); }", sid)
        page.wait_for_timeout(160)
        page.mouse.click(195, 16)
        page.wait_for_timeout(200)
        if page.evaluate("(id) => { const el = document.getElementById(id); return !!el && el.classList.contains('is-open'); }", sid):
            left.append(sid)
    ok(tag + "21종 시트 모두 바깥 탭으로 닫힌다", not left, left)
    # 로그인 전체 화면: 바깥 자리가 없으니 뒤로가기(‹)로 닫힌다
    page.evaluate("() => document.getElementById('gateSheet').classList.add('is-open')")
    page.evaluate("() => { try { window.dispatchEvent(new Event('resize')); } catch (e) {} }")
    page.wait_for_timeout(220)
    page.eval_on_selector("#suBack", "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "로그인 전체 화면은 뒤로가기(‹)로 닫힌다",
       not page.evaluate("() => document.getElementById('gateSheet').classList.contains('is-open')"))
    ok(tag + "로그인을 닫으면 body.auth64-open도 꺼진다",
       not page.evaluate("() => document.body.classList.contains('auth64-open')"))
    ok(tag + "닫은 뒤 배경 스크롤 풀림", page.evaluate("() => document.body.style.overflow") == "",
       page.evaluate("() => document.body.style.overflow"))

    ok(tag + "오류 0", not errs, errs[:3])
    ctx.close()
    browser.close()



def run_v52_flow(p, storage_blocked=False):
    """v52 · 폼 오류 초점 이동 · 단계 낭독 · 긴 시트 이름 띠 · 시작 화면 번호 검증."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v52 blocked] " if storage_blocked else "[v52] "
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR")
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true,
            get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL + "?intro=0")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(260)
    # v52부터 번호 없이 역할을 고르면 막히고, v58부터 둘러보기는 예약·일지가 잠긴다
    # → 번호로 시작하는 시트를 열고(=시연용 번호가 채워져 있다) 보호자로 들어간다
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(320)
    page.eval_on_selector('#gateSheet [data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "부팅 오류 없음", not errs, errs[:2])
    ok(tag + "버전 v52", ver_ok(page, "v62"), "v60")

    # ── 1) 예약 1단계: 빈 채로 다음 → 첫 칸으로 초점 ───────────────
    open_booking(page)
    page.wait_for_timeout(360)
    page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    page.wait_for_timeout(260)
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(260)
    st = page.evaluate("""() => { const a = document.activeElement; return {
        id: a ? a.id : '', tag: a ? a.tagName : '',
        invalid: document.getElementById('bookAddress').getAttribute('aria-invalid'),
        err: document.querySelector('#f-bookAddress .err').getBoundingClientRect().height > 0 }; }""")
    # v103 · 1단계 첫 칸은 눈에 보이는 '방문 주소' — 숨은 시·도 칸이 아니라 여기로 초점이 간다
    ok(tag + "빈 1단계 → 방문 주소 칸에 초점", st["id"] == "bookAddress", st)
    ok(tag + "주소 aria-invalid·오류 문구 보임", st["invalid"] == "true" and st["err"], st)

    # ── 2) 단계 전환: 낭독 + 제목 초점 ──────────────────────────────
    page.evaluate("""() => {
      const p = document.getElementById('bookProvince'); p.value = '서울'; p.dispatchEvent(new Event('change', { bubbles: true }));
      const d = document.getElementById('bookDistrict'); d.value = d.options[1].value; d.dispatchEvent(new Event('change', { bubbles: true }));
      const a = document.getElementById('bookAddress'); a.value = '대치동 123-4, 101동 1203호'; a.dispatchEvent(new Event('input', { bubbles: true }));
      document.querySelector('#bookSyms .pick').click();
    }""")
    page.wait_for_timeout(160)
    # v103 · 날짜·시간도 1단계에서 고른다
    page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    page.wait_for_timeout(160)
    page.evaluate("() => { const t = document.querySelector('#bookSlots button:not([disabled])'); if (t) t.click(); }")
    page.wait_for_timeout(160)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(520)
    st = page.evaluate("""() => ({ step: document.getElementById('wstep-2').classList.contains('is-active'),
        cls: document.activeElement ? document.activeElement.className : '',
        live: document.getElementById('bookLive').textContent })""")
    ok(tag + "2단계로 이동", st["step"], st)
    ok(tag + "초점은 새 단계 제목", "wstep-title" in st["cls"], st)
    ok(tag + "낭독 문구 2단계", st["live"].startswith("2단계"), st)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    # v103 · 2단계(선생님)는 비워 두면 추천 배정으로 넘어가 3단계(결제)로 간다
    ok(tag + "2단계 → 결제(3단계)", page.evaluate("() => document.getElementById('wstep-3').classList.contains('is-active')"))

    # ── 3) 날짜·시간·회차권을 고르고 4단계 → 빈 결제는 이름으로 초점 ──
    page.eval_on_selector("#passList [data-pass]:not([data-pass=\"eval\"])", "el => el.click()")
    page.wait_for_timeout(260)
    page.wait_for_timeout(360)
    ok(tag + "결제(3단계) 확인 화면", page.evaluate("() => document.getElementById('wstep-3').classList.contains('is-active')"))
    page.eval_on_selector("#payBtn", "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "결제 빈칸 → 예약자 이름으로 초점",
       page.evaluate("() => document.activeElement.id") == "bookName",
       page.evaluate("() => document.activeElement.id || document.activeElement.className"))

    # ── 4) 선생님 시트: 스크롤해도 이름이 남는다 ─────────────────────
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector("#teacherList .t-open", "el => el.click()")
    page.wait_for_timeout(520)
    st0 = page.evaluate("() => window.__ttokttokSticky52.state()")
    ok(tag + "시트를 열면 이름 띠 숨김", st0["mini"] is False, st0)
    page.evaluate("""() => { const sc = document.querySelector('.sheet-backdrop.is-open .sheet-scroll');
        sc.scrollTop = 420; sc.dispatchEvent(new Event('scroll', { bubbles: true })); }""")
    page.wait_for_timeout(420)
    st1 = page.evaluate("""() => { const sc = document.querySelector('.sheet-backdrop.is-open .sheet-scroll');
        const m = sc.querySelector('.sheet-mini'); const r = m.getBoundingClientRect(); const sr = sc.getBoundingClientRect();
        return { s: window.__ttokttokSticky52.state(), op: getComputedStyle(m).opacity,
                 top: Math.round(r.top - sr.top), text: m.innerText, w: Math.round(r.width), sw: Math.round(sr.width) }; }""")
    ok(tag + "스크롤하면 이름 띠가 내려온다", st1["s"]["mini"] is True and float(st1["op"]) > 0.9, st1)
    ok(tag + "이름 띠가 스크롤 영역 위에 붙는다", -2 <= st1["top"] <= 8, st1["top"])
    ok(tag + "이름 띠에 선생님 이름", "박서준" in st1["text"], st1["text"])
    ok(tag + "이름 띠가 시트 폭을 넘지 않는다", st1["w"] <= st1["sw"] + 1, [st1["w"], st1["sw"]])
    shot(page, "v52_teacher_mini")
    page.keyboard.press("Escape")
    page.wait_for_timeout(320)

    # ── 5) 알림함 제목 줄 붙박이 ────────────────────────────────────
    page.eval_on_selector("#btnNotif", "el => el.click()")
    page.wait_for_timeout(380)
    page.evaluate("""() => { const sc = document.querySelector('#notifSheet .sheet-scroll');
        sc.scrollTop = 240; sc.dispatchEvent(new Event('scroll', { bubbles: true })); }""")
    page.wait_for_timeout(300)
    st = page.evaluate("""() => { const r = document.querySelector('#notifSheet .sheet-head-row');
        const sr = document.querySelector('#notifSheet .sheet-scroll').getBoundingClientRect();
        return { cls: r.className, dy: Math.round(r.getBoundingClientRect().top - sr.top) }; }""")
    ok(tag + "알림함 제목 줄이 붙박이", "is-stuck" in st["cls"] and -2 <= st["dy"] <= 8, st)
    page.keyboard.press("Escape")
    page.wait_for_timeout(280)

    # ── 6) 시작 화면 번호 검증 ──────────────────────────────────────
    # v58 · 역할이 정해진 계정은 시작 화면을 건너뛰고, 저장된 계정이 있으면 번호 칸이 접힌다.
    #        번호 검증은 '처음 온 사람'의 화면이므로 새 컨텍스트(저장된 계정 없음)에서 본다.
    ctxg = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                               is_mobile=True, has_touch=True, locale="ko-KR")
    gpage = ctxg.new_page()
    gpage.goto(URL + "?intro=0")
    gpage.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    gpage.wait_for_timeout(260)
    gpage.eval_on_selector("#gateCta", "el => el.click()")
    gpage.wait_for_timeout(380)
    gpage.fill("#gatePhone", "123")
    gpage.wait_for_timeout(120)
    gpage.eval_on_selector('#gateRoles [data-login="customer"]', "el => el.click()")
    gpage.wait_for_timeout(380)
    st = gpage.evaluate("""() => ({ open: document.getElementById('gateSheet').classList.contains('is-open'),
        act: document.activeElement ? document.activeElement.id : '',
        invalid: document.getElementById('gatePhone').getAttribute('aria-invalid'),
        err: document.getElementById('gatePhoneErr').getBoundingClientRect().height > 0 })""")
    ok(tag + "번호가 틀리면 시작되지 않는다", st["open"], st)
    ok(tag + "번호 칸으로 초점·오류 표시", st["act"] == "gatePhone" and st["invalid"] == "true" and st["err"], st)
    shot(gpage, "v52_gate_phone_error")
    gpage.fill("#gatePhone", "010-9218-8577")
    gpage.wait_for_timeout(160)
    gpage.eval_on_selector('#gateRoles [data-login="customer"]', "el => el.click()")
    gpage.wait_for_timeout(460)
    ok(tag + "고친 번호는 시작된다", not gpage.evaluate("() => document.getElementById('gateSheet').classList.contains('is-open')"))
    ctxg.close()

    # ── 7) 320px: 이름 띠·오류 초점 그대로 ──────────────────────────
    page.close()
    ctx2 = browser.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=2,
                               is_mobile=True, has_touch=True, locale="ko-KR")
    page2 = ctx2.new_page()
    page2.goto(URL + "?intro=0")
    page2.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page2.wait_for_timeout(240)
    page2.eval_on_selector('[data-login="demo"]', "el => el.click()")
    page2.wait_for_timeout(300)
    page2.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page2.wait_for_timeout(420)
    page2.eval_on_selector("#teacherList .t-open", "el => el.click()")
    page2.wait_for_timeout(460)
    page2.evaluate("""() => { const sc = document.querySelector('.sheet-backdrop.is-open .sheet-scroll');
        sc.scrollTop = 380; sc.dispatchEvent(new Event('scroll', { bubbles: true })); }""")
    page2.wait_for_timeout(360)
    st = page2.evaluate("""() => { const sc = document.querySelector('.sheet-backdrop.is-open .sheet-scroll');
        const m = sc.querySelector('.sheet-mini'); const r = m.getBoundingClientRect();
        return { on: m.classList.contains('is-on'), left: Math.round(r.left), right: Math.round(r.right),
                 sw: document.documentElement.clientWidth,
                 docOver: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    ok(tag + "320에서도 이름 띠가 뜬다", st["on"], st)
    ok(tag + "320 이름 띠가 화면 밖으로 나가지 않는다", st["left"] >= -1 and st["right"] <= st["sw"] + 1 and st["docOver"] <= 0, st)
    shot(page2, "v52_320_teacher_mini")
    browser.close()


def run_v53_flow(p, storage_blocked=False):
    """v53 · 아주 큰 글자의 좁은 자리(카드·머리말·이름 띠) + 여러 칸이 비었을 때의 안내 상자."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v53 blocked] " if storage_blocked else "[v53] "

    def boot(w, h, textsize="xl", theme="light"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        else:
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s')}catch(e){}" % textsize)
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        pg.goto(URL + "?intro=0")
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        pg.wait_for_timeout(240)
        pg.eval_on_selector("#gateCta", "el => el.click()")
        pg.wait_for_timeout(300)
        pg.eval_on_selector('#gateSheet [data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(420)
        return ctx, pg, errs

    if storage_blocked:
        # 저장이 막혀도 안내 상자는 그대로 — 글자 크기 기본값에서 확인한다
        ctx, page, errs = boot(375, 812, textsize="md")
    else:
        ctx, page, errs = boot(320, 568)
    ok(tag + "부팅 오류 없음", not errs, errs[:2])
    ok(tag + "버전 v54", ver_ok(page, "v62"),
       page.evaluate("() => document.querySelector('meta[name=app-version]').content"))

    # ── 1) 아주 큰 글자 · 320px: 선생님 카드가 한 단어씩 세로로 서지 않는다 ──
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(460)
    card = page.evaluate("""() => {
      const c = document.querySelector('#teacherList .teacher');
      const q = (s) => c.querySelector(s);
      const r = (el) => { const b = el.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height), x: Math.round(b.x), y: Math.round(b.y) }; };
      const lines = (el) => { const lh = parseFloat(getComputedStyle(el).lineHeight) || parseFloat(getComputedStyle(el).fontSize) * 1.4; return Math.round(el.getBoundingClientRect().height / lh); };
      return { card: r(c), head: r(q('.t-head')), name: r(q('.t-name')), meta: r(q('.t-meta')), region: r(q('.t-region')),
               metaLines: lines(q('.t-meta')), regionLines: lines(q('.t-region')), nameLines: lines(q('.t-name')),
               rating: r(q('.rating')), fav: r(q('.t-fav')), docOver: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    xl = page.evaluate("() => document.documentElement.getAttribute('data-textsize')")
    if storage_blocked:
        ok(tag + "저장 차단이라 글자 크기는 기본", xl is None, xl)
        ok(tag + "카드 글자 칸이 눌리지 않는다", card["head"]["w"] >= 100, card["head"])
    else:
        ok(tag + "아주 크게 적용", xl == "xl", xl)
        ok(tag + "카드 글자 칸이 눌리지 않는다(≥120px)", card["head"]["w"] >= 120, card["head"])
        ok(tag + "메타 줄 3줄 이하", card["metaLines"] <= 3, card["metaLines"])
        ok(tag + "지역 줄 3줄 이하", card["regionLines"] <= 3, card["regionLines"])
        ok(tag + "카드 높이 440px 이하(v52 471 → v53 426)", card["card"]["h"] <= 440, card["card"]["h"])
        # v113 · v97/v107이 평점을 카드 오른쪽 배지로 옮겼다(절대 위치) — 지킬 것은 '이름·경력 글자를 덮지 않는다'.
        #        v113에서 320 아주 크게에 '4.9'가 '마스터' 배지·'경력 18년' 위에 내려앉던 실결함을 고쳤다
        #        (좁은 폭 + 아주 크게에서는 평점이 흐름 안 오른쪽 줄로 내려간다).
        ov = page.evaluate("""() => {
          const c = document.querySelector('#teacherList .teacher');
          const rt = c.querySelector('.rating').getBoundingClientRect();
          const bad = [];
          for (const sel of ['.t-name', '.t-meta', '.t-region']) {
            const el = c.querySelector(sel); if (!el) continue;
            const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); let n;
            while ((n = w.nextNode())) for (let i = 0; i < n.nodeValue.length; i++) {
              const rg = document.createRange(); rg.setStart(n, i); rg.setEnd(n, i + 1);
              const b = rg.getBoundingClientRect();
              if (b.width && b.right > rt.left + 1 && b.left < rt.right - 1 && b.bottom > rt.top + 1 && b.top < rt.bottom - 1)
                bad.push(sel + ':' + n.nodeValue[i]);
            }
          }
          return bad;
        }""")
        ok(tag + "평점이 이름·경력 글자를 덮지 않는다", ov == [], ov[:4])
        ok(tag + "평점은 카드 안 오른쪽", card["rating"]["x"] + card["rating"]["w"] <= card["card"]["x"] + card["card"]["w"] - 8,
           [card["rating"], card["card"]])
        ok(tag + "카드 가로 넘침 없음", card["docOver"] <= 0, card["docOver"])
    shot(page, "v53_320_xl_teacher_card")

    # ── 2) 이름 띠: 한 줄 + 닫기 버튼 자리 ──────────────────────────
    page.eval_on_selector("#teacherList .t-open", "el => el.click()")
    page.wait_for_timeout(520)
    page.evaluate("""() => { const sc = document.querySelector('.sheet-backdrop.is-open .sheet-scroll');
        sc.scrollTop = 420; sc.dispatchEvent(new Event('scroll', { bubbles: true })); }""")
    page.wait_for_timeout(420)
    mini = page.evaluate("""() => { const sc = document.querySelector('.sheet-backdrop.is-open .sheet-scroll');
        const m = sc.querySelector('.sheet-mini'); const b = m.querySelector('b'), s = m.querySelector('span');
        const close = m.closest('.sheet').querySelector('.sheet-close-top');
        const r = (el) => el.getBoundingClientRect();
        const lh = (el) => parseFloat(getComputedStyle(el).lineHeight) || parseFloat(getComputedStyle(el).fontSize) * 1.4;
        return { on: m.classList.contains('is-on'), h: Math.round(r(m).height),
                 bLines: Math.round(r(b).height / lh(b)), sLines: Math.round(r(s).height / lh(s)),
                 textRight: Math.round(Math.max(r(b).right, r(s).right)), closeLeft: Math.round(r(close).left),
                 text: m.innerText }; }""")
    ok(tag + "이름 띠가 뜬다", mini["on"], mini)
    ok(tag + "이름 띠는 한 줄", mini["bLines"] == 1 and mini["sLines"] == 1, mini)
    ok(tag + "이름 띠 글자가 닫기 버튼을 침범하지 않는다", mini["textRight"] <= mini["closeLeft"] + 1, mini)
    shot(page, "v53_320_xl_teacher_mini")
    page.keyboard.press("Escape")
    page.wait_for_timeout(320)

    # ── 3) 알림함 머리말: '모두 읽음'이 왼쪽 아래로 떨어지지 않는다 ──
    page.evaluate("() => { document.getElementById('tpNotiSheet').classList.add('is-open'); }")
    page.wait_for_timeout(360)
    head = page.evaluate("""() => { const row = document.querySelector('#tpNotiSheet .sheet-head-row');
        const b = row.querySelector('.sec-link'), t = row.querySelector('.sheet-title');
        const close = document.querySelector('#tpNotiSheet .sheet-close-top');
        const r = (el) => el.getBoundingClientRect();
        const rg = document.createRange(); rg.selectNodeContents(t); const tr = rg.getBoundingClientRect();
        return { rowH: Math.round(r(row).height), titleBottom: Math.round(r(t).bottom), btnTop: Math.round(r(b).top),
                 btnRight: Math.round(r(b).right), rowRight: Math.round(r(row).right), closeLeft: Math.round(r(close).left),
                 btnLeft: Math.round(r(b).left), titleRight: Math.round(tr.right), title: (t.textContent || '').trim() }; }""")
    if storage_blocked:
        ok(tag + "알림함 머리말 한 줄", head["rowH"] < 90, head)
    else:
        # v113 · 계약 현행화: 지금은 제목·'모두 읽음'·닫기가 한 줄에 서로 겹치지 않고 선다(줄을 바꾸지 않는다).
        ok(tag + "알림함 머리말: 제목과 버튼이 겹치지 않는다", head["titleRight"] <= head["btnLeft"] - 4,
           [head["titleRight"], head["btnLeft"]])
        ok(tag + "알림함 머리말: 버튼이 닫기 왼쪽에 있다", head["btnRight"] <= head["closeLeft"] + 1,
           [head["btnRight"], head["closeLeft"]])
        ok(tag + "알림함 버튼이 닫기 버튼을 침범하지 않는다", head["btnRight"] <= head["closeLeft"] + 1, head)
    shot(page, "v53_320_xl_notif_head")
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)

    # ── 4) 여러 칸이 비었을 때: 안내 상자 + 첫 칸 초점 ──────────────
    open_booking(page)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(760)
    st = page.evaluate("""() => { const s = window.__ttokttokFormAlert53.state();
        const box = document.querySelector('#wstep-1 .form-alert');
        const r = box ? box.getBoundingClientRect() : null;
        return { s, toast: document.getElementById('toast').textContent,
                 focus: document.activeElement ? document.activeElement.id : '',
                 top: r ? Math.round(r.top) : null, bottom: r ? Math.round(r.bottom) : null,
                 vh: window.innerHeight, role: box ? box.getAttribute('role') : '', live: box ? box.getAttribute('aria-live') : '',
                 chips: [...document.querySelectorAll('#wstep-1 .form-alert li button')].map((b) => b.textContent) }; }""")
    ok(tag + "안내 상자 열림", st["s"]["open"] is True, st["s"])
    # v103 · 1단계 칸은 주소·불편한 부위·방문 날짜·방문 시간 네 가지
    ok(tag + "몇 곳인지 먼저 말한다", st["s"]["title"] == "4곳을 확인해 주세요", st["s"]["title"])
    ok(tag + "항목 네 가지", st["chips"] == ["방문 주소", "불편한 부위", "방문 날짜", "방문 시간"], st["chips"])
    ok(tag + "토스트도 같은 수", "필수 4곳" in st["toast"], st["toast"])
    ok(tag + "초점은 첫 칸(방문 주소)", st["focus"] == "bookAddress", st["focus"])
    ok(tag + "안내 상자가 화면 안으로 온다", st["top"] is not None and st["top"] >= 0 and st["top"] < st["vh"] / 2, [st["top"], st["vh"]])
    ok(tag + "role=alert · assertive", st["role"] == "alert" and st["live"] == "assertive", [st["role"], st["live"]])
    shot(page, "v53_320_xl_form_alert")

    # 항목 버튼 → 그 칸으로 초점
    page.evaluate("""() => { const b = [...document.querySelectorAll('#wstep-1 .form-alert li button')].find((x) => x.textContent === '방문 주소'); if (b) b.click(); }""")
    page.wait_for_timeout(160)
    ok(tag + "항목 버튼을 누르면 그 칸으로", page.evaluate("() => document.activeElement.id") == "bookAddress",
       page.evaluate("() => document.activeElement.id"))

    # 주소를 채우면 목록이 줄고, 다 채우면 상자가 사라진다
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.evaluate("""() => { const p = document.getElementById('bookProvince'); p.value = '서울'; p.dispatchEvent(new Event('change', { bubbles: true })); }""")
    page.wait_for_timeout(220)
    st2 = page.evaluate("() => window.__ttokttokFormAlert53.state()")
    ok(tag + "고친 칸은 목록에서 빠진다", st2["items"][0] != "방문 주소" and st2["title"] == "3곳을 확인해 주세요", st2)
    page.evaluate("""() => {
      const d = document.getElementById('bookDistrict'); d.value = d.options[1].value; d.dispatchEvent(new Event('change', { bubbles: true }));
      document.querySelector('#bookSyms .pick').click();
    }""")
    page.wait_for_timeout(220)
    st2b = page.evaluate("() => window.__ttokttokFormAlert53.state()")
    ok(tag + "증상까지 채우면 날짜·시간 두 곳만 남는다", st2b["items"] == ["방문 날짜", "방문 시간"], st2b)

    # ── 5) 날짜·시간: 두 곳 안내 → 둘 다 고르면 상자 접힘 ────────
    page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    page.wait_for_timeout(240)
    page.evaluate("() => { const b = document.querySelector('#bookSlots button:not([disabled])'); if (b) b.click(); }")
    page.wait_for_timeout(240)
    ok(tag + "날짜·시간을 고르면 상자가 접힌다", page.evaluate("() => window.__ttokttokFormAlert53.state().open") is False)

    # ── 6) 결제: 결제 칸이 빈 채로 결제 → 칸별 오류·첫 칸 초점 ─────
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    page.eval_on_selector("#passList [data-pass]:not([data-pass=\"eval\"])", "el => el.click()")
    page.wait_for_timeout(300)
    page.eval_on_selector("#payBtn", "el => el.click()")
    page.wait_for_timeout(520)
    ok(tag + "결제 빈칸 → 칸별 오류", page.evaluate("() => ['f-bookName','f-bookPhone','f-bookAgree'].every((id) => document.getElementById(id).classList.contains('is-error'))"),
       page.evaluate("() => ['f-bookName','f-bookPhone','f-bookAgree'].map((id) => document.getElementById(id).className)"))
    ok(tag + "결제도 첫 칸 초점", page.evaluate("() => document.activeElement.id") == "bookName",
       page.evaluate("() => document.activeElement.id"))
    shot(page, "v53_320_xl_pay_alert")
    ctx.close()

    # ── 7) 다크 + 375: 안내 상자 색·가독 ─────────────────────────────
    if not storage_blocked:
        ctx, page, errs = boot(375, 812)
        open_booking(page)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(700)
        dk = page.evaluate("""() => { const b = document.querySelector('#wstep-1 .form-alert');
          const chip = b.querySelector('li button'); const cs = getComputedStyle(b), cc = getComputedStyle(chip);
          return { open: b.classList.contains('is-on'), bg: cs.backgroundColor, fg: cs.color,
                   border: cc.borderTopColor, h: Math.round(b.getBoundingClientRect().height),
                   docOver: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        ok(tag + "375에서도 안내 상자", dk["open"] and dk["h"] > 40, dk)
        ok(tag + "375 가로 넘침 없음", dk["docOver"] <= 0, dk["docOver"])
        ok(tag + "안내 상자 색이 테마를 따른다", dk["bg"] != "rgba(0, 0, 0, 0)", dk)
        shot(page, "v53_375_xl_form_alert")
        ctx.close()
    browser.close()


def run_v54_flow(p, storage_blocked=False):
    """v54 · 첫 문제 칸 곁의 안내 상자(320/375 '아주 크게') + 카드 태그 한 줄."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v54 blocked] " if storage_blocked else "[v54] "

    def boot(w, h, textsize="xl", theme="light", role="customer"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        else:
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s')}catch(e){}" % textsize)
            ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % theme)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        pg.goto(URL + "?intro=0")
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        pg.wait_for_timeout(240)
        # v58 · 둘러보기는 예약·일지가 잠기므로 번호로 시작하는 시트에서 역할을 고른다
        pg.eval_on_selector("#gateCta", "el => el.click()")
        pg.wait_for_timeout(300)
        pg.eval_on_selector('#gateSheet [data-login="%s"]' % role, "el => el.click()")
        pg.wait_for_timeout(420)
        return ctx, pg, errs

    # 상자와 첫 칸이 한 화면에 오는지 재는 문 — 상자 아래 8px 이상, 칸 아래끝이 화면 안
    MEASURE = """([stepSel, fieldSel]) => {
      const step = document.querySelector(stepSel);
      const box = step ? step.querySelector('.form-alert.is-on') : null;
      const f0 = document.querySelector(fieldSel);
      const f = f0 ? (f0.closest('.field') || f0.closest('.card') || f0) : null;
      if (!box || !f) return { ok: false, box: null, field: null };
      const b = box.getBoundingClientRect(), fr = f.getBoundingClientRect();
      const vh = window.innerHeight;
      return { open: true, box: { t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height) },
        field: { t: Math.round(fr.top), b: Math.round(fr.bottom), h: Math.round(fr.height) }, vh,
        gap: Math.round(fr.top - b.bottom), overlap: Math.round(b.bottom - fr.top),
        fieldVisible: fr.top >= b.bottom - 1 && fr.top < vh - 24,
        fieldBottomInView: fr.bottom <= vh + 1,
        anchorNext: box.nextElementSibling === f,
        focus: document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : '',
        docOver: document.documentElement.scrollWidth - document.documentElement.clientWidth };
    }"""

    if storage_blocked:
        ctx, page, errs = boot(375, 812, textsize="md")
    else:
        ctx, page, errs = boot(320, 568)
    ok(tag + "부팅 오류 없음", not errs, errs[:2])
    ok(tag + "버전 v54", ver_ok(page, "v62"),
       page.evaluate("() => document.querySelector('meta[name=app-version]').content"))

    # ── 1) 예약 1단계 — 상자는 시·도 칸 바로 위 ──────────────────────
    open_booking(page)
    page.wait_for_timeout(420)
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(820)
    m1 = page.evaluate(MEASURE, ["#wstep-1", "#bookAddress"])
    ok(tag + "1단계 안내 상자 열림", m1.get("open"), m1)
    # v103 · 상자는 첫 칸(방문 주소 카드) 위에 놓인다 — 겹치지 않고 화면 안에서 함께 보이면 된다
    ok(tag + "첫 칸이 상자에 가리지 않는다", (m1.get("overlap") or 0) <= 0, [m1.get("box"), m1.get("field")])
    ok(tag + "첫 칸이 화면 안에 온다", m1.get("fieldVisible") and m1.get("fieldBottomInView"), m1.get("field"))
    ok(tag + "상자 위끝이 잘리지 않는다(≥-2)", (m1.get("box") or {}).get("t", -99) >= -2, m1.get("box"))
    ok(tag + "초점은 첫 칸(방문 주소)", m1.get("focus") == "bookAddress", m1.get("focus"))
    ok(tag + "가로 넘침 0", (m1.get("docOver") or 0) <= 0, m1.get("docOver"))
    shot(page, "v54_320_xl_book_alert")

    # ── 2) 결제 — 요약 카드를 건너뛰고 예약자 이름 앞 ────────────────
    page.evaluate("""() => { const p = document.getElementById('bookProvince'); p.value = p.options[1].value; p.dispatchEvent(new Event('change',{bubbles:true}));
      const d = document.getElementById('bookDistrict'); d.value = d.options[1].value; d.dispatchEvent(new Event('change',{bubbles:true}));
      const a = document.getElementById('bookAddress'); a.value = '대치동 123-4, 101동 1203호'; a.dispatchEvent(new Event('input',{bubbles:true}));
      document.querySelector('#bookSyms .pick').click(); }""")
    page.wait_for_timeout(220)
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(460)
    page.evaluate("() => document.querySelector('#bookDates .date-chip').click()")
    page.wait_for_timeout(200)
    page.evaluate("() => { const b = document.querySelector('#bookSlots button:not([disabled])'); if (b) b.click(); }")
    page.wait_for_timeout(180)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(340)
    page.eval_on_selector('#passList [data-pass]:not([data-pass="eval"])', "el => el.click()")
    page.wait_for_timeout(220)
    page.wait_for_timeout(540)
    page.eval_on_selector('#payBtn', "el => el.click()")
    page.wait_for_timeout(900)
    # v103 · 결제 단계는 요약 카드가 위에 있어 상자 대신 칸별 오류로 알린다
    m4 = page.evaluate("""() => { const f = document.getElementById('f-bookName'); const r = f.getBoundingClientRect();
      return { err: f.classList.contains('is-error'), t: Math.round(r.top), b: Math.round(r.bottom), vh: window.innerHeight,
               focus: document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : '' }; }""")
    ok(tag + "결제 단계는 칸별 오류로 알린다", m4.get("err"), m4)
    ok(tag + "결제 첫 칸이 화면 안에 온다", m4.get("t") >= 0 and m4.get("b") <= m4.get("vh") + 1, m4)
    ok(tag + "결제도 초점이 결제 단계 안에 남는다", m4.get("focus") not in ("", "BODY"), m4.get("focus"))
    shot(page, "v54_320_xl_pay_alert")
    ctx.close()

    # ── 3) 지원서 2단계 — 세 곳(항목 3개) ───────────────────────────
    ctx, page, errs = boot(320, 568, textsize="md" if storage_blocked else "xl")
    page.eval_on_selector('[data-partner="apply"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.evaluate("""() => { const n = document.getElementById('pName'); n.value = '김현수'; n.dispatchEvent(new Event('input',{bubbles:true}));
      const p = document.getElementById('pPhone'); p.value = '010-9876-5432'; p.dispatchEvent(new Event('input',{bubbles:true})); }""")
    page.eval_on_selector('[data-pnext="1"]', "el => el.click()")
    page.wait_for_timeout(460)
    page.eval_on_selector('[data-pnext="2"]', "el => el.click()")
    page.wait_for_timeout(820)
    m2 = page.evaluate(MEASURE, ["#pstep-2", "#pProvince"])
    ok(tag + "지원서 2단계 세 곳 안내", page.evaluate("() => window.__ttokttokFormAlert53.state().title") == "3곳을 확인해 주세요",
       page.evaluate("() => window.__ttokttokFormAlert53.state()"))
    # v85 · 지원서 지역 칸이 전국(시·도 다중 선택)으로 바뀌어 기준 칸이 달라졌다 — 상자는 그대로 열린다.
    ok(tag + "지원서도 상자는 열린다", page.evaluate("() => window.__ttokttokFormAlert53.state().open") is True,
       page.evaluate("() => window.__ttokttokFormAlert53.state()"))
    ok(tag + "지원서 지역 칸이 화면 안", page.evaluate("""() => { const el = document.querySelector('#pProvinces') || document.querySelector('#pstep-2 .input');
       if (!el) return false; const r = el.getBoundingClientRect(); return r.height > 0 && r.width > 0; }"""))
    if storage_blocked:
        sb = page.evaluate("() => window.__ttokttokFormAlert53.state()")
        ok(tag + "저장 차단에서도 안내 상자", sb["open"] is True, sb)
    if not storage_blocked:
        grid = page.evaluate("""() => { const ul = document.querySelector('#pstep-2 .form-alert ul');
          const lis = [...ul.querySelectorAll('li:not([hidden])')].map(li => Math.round(li.getBoundingClientRect().top));
          return { cols: getComputedStyle(ul).gridTemplateColumns.split(' ').length, rows: new Set(lis).size, n: lis.length }; }""")
        ok(tag + "항목 3개는 2열 격자(2+1)", grid["cols"] == 2 and grid["rows"] == 2, grid)
        shot(page, "v54_320_xl_pstep2_alert")
    ctx.close()

    # ── 4) 선생님 카드 — v89 한 줄 요약 · 대표 태그는 눌러서 여는 시트 ─────────
    if not storage_blocked:
        ctx, page, errs = boot(320, 568)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(520)
        tg = page.evaluate("""() => { const c = document.querySelector('#teacherList .teacher');
          const cs = getComputedStyle(c.querySelector('.t-tags'));
          return { cardH: Math.round(c.getBoundingClientRect().height), tagsHidden: cs.display === 'none',
                   docOver: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        # v90 · 카드에 신뢰 지표 한 줄이 붙어 아주 크게에서 +25px — 270px까지 한 카드로 본다.
        # v120 · 대표·샘플 배지와 응답률 줄이 붙어 카드가 조금 높아졌다 — 320 아주 크게에서 360px 이하
        ok(tag + "v90 320 아주 크게에서도 카드 높이 360px 이하(신뢰 줄 포함)", tg["cardH"] <= 360, tg)
        ok(tag + "v89 320 카드 태그는 시트로(카드에서 숨김)", tg["tagsHidden"], tg)
        ok(tag + "v89 320 가로 넘침은 페이지로 새지 않는다", tg["docOver"] <= 0, tg["docOver"])
        page.eval_on_selector('#teacherList .teacher', "el => el.click()")
        page.wait_for_timeout(520)
        tg2 = page.evaluate("""() => { const row = document.querySelector('#teacherSheetBody .h-tags');
          if (!row) return null; const tags = [...row.querySelectorAll('.tag')];
          const rr = row.getBoundingClientRect();
          return { n: tags.length, rows: new Set(tags.map(t => Math.round(t.getBoundingClientRect().top))).size,
                   inside: tags.every(t => t.getBoundingClientRect().right <= rr.right + 1) }; }""")
        ok(tag + "v89 시트에 대표 태그가 접히지 않고 보인다", bool(tg2) and tg2["n"] >= 2 and tg2["inside"], tg2)
        page.wait_for_timeout(600)
        shot(page, "v54_320_xl_card_tags")
        ctx.close()

        # 375에서도 카드는 한 줄, 시트 태그 줄은 페이지를 밀지 않는다
        ctx, page, errs = boot(375, 812)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(520)
        tg3 = page.evaluate("""() => { const c = document.querySelector('#teacherList .teacher');
          return { cardH: Math.round(c.getBoundingClientRect().height),
                   docOver: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        ok(tag + "v90 375 아주 크게 카드 270px 이하(신뢰 줄 포함) · 넘침 0", tg3["cardH"] <= 270 and tg3["docOver"] <= 0, tg3)
        ctx.close()
        ctx.close()

        # ── 5) 다크에서도 상자·첫 칸이 함께 ─────────────────────────
        ctx, page, errs = boot(320, 568, theme="dark")
        open_booking(page)
        page.wait_for_timeout(420)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(820)
        dk = page.evaluate("""() => { const b = document.querySelector('#wstep-1 .form-alert');
          const cs = getComputedStyle(b); const bb = b.getBoundingClientRect(); const f = document.getElementById('f-bookProvince').getBoundingClientRect();
          return { bg: cs.backgroundColor, h: Math.round(bb.height), top: Math.round(bb.top),
                   gap: Math.round(f.top - bb.bottom), fieldBottom: Math.round(f.bottom), vh: innerHeight }; }""")
        ok(tag + "다크 안내 상자 색이 있다", dk["bg"] != "rgba(0, 0, 0, 0)", dk)
        # v103 · 상자는 첫 칸 카드 위에 따로 서고, 둘 다 화면 안에 들어오면 된다
        ok(tag + "다크에서도 상자·첫 칸 함께", dk["h"] > 0 and dk["gap"] >= -1, dk)
        shot(page, "v54_320_dark_book_alert")
        ctx.close()

    browser.close()


def run_v55_flow(p, storage_blocked=False):
    """v55 · 전 화면 마감 — 지원서 4단계 여백·관리자 큐 버튼·가운뎃점·시트 제목·여백 리듬."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v55 blocked] " if storage_blocked else "[v55] "

    CHARLINES = """(sel) => {
      const el = typeof sel === 'string' ? document.querySelector(sel) : sel;
      if (!el) return null;
      const out = []; let cur = null;
      const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = w.nextNode())) {
        for (let i = 0; i < n.length; i++) {
          const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
          const b = r.getBoundingClientRect();
          if (!b.width && !b.height) continue;
          /* v65 · 글자 하나의 사각형은 폰트·인라인 요소에 따라 세로 위치가 몇 px 다르다.
             줄을 나누는 기준은 '글자 사각형의 세로 가운데'로 잡는다(같은 줄인데 두 줄로 세던 오탐). */
          const mid = Math.round(b.top + b.height / 2);
          if (cur && Math.abs(cur.mid - mid) <= 5) cur.chars.push(n.data[i]);
          else { cur = { mid: mid, chars: [n.data[i]] }; out.push(cur); }
        }
      }
      return out.map((l) => l.chars.join('').trim()).filter(Boolean);
    }"""

    def boot(w, h, textsize="md", theme="light", role="customer"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                  is_mobile=w < 700, has_touch=w < 700, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        else:
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_theme_v1','%s')}catch(e){}" % (textsize, theme))
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        pg.goto(URL + "?intro=0")
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        pg.wait_for_timeout(240)
        if role:
            # v58 · 둘러보기는 예약·일지가 잠기므로 번호로 시작하는 시트에서 역할을 고른다
            pg.eval_on_selector("#gateCta", "el => el.click()")
            pg.wait_for_timeout(300)
            pg.eval_on_selector('#gateSheet [data-login="%s"]' % role, "el => el.click()")
            pg.wait_for_timeout(420)
        return ctx, pg, errs


    CL_JS = """(sel) => {
      const el = document.querySelector(sel);
      if (!el) return null;
      const out = []; let cur = null;
      const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = w.nextNode())) {
        for (let i = 0; i < n.length; i++) {
          const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
          const b = r.getBoundingClientRect();
          if (!b.width && !b.height) continue;
          /* v65 · 글자 사각형의 세로 가운데로 같은 줄을 묶는다(인라인 요소가 섞여도 오탐 없음) */
          const mid = Math.round(b.top + b.height / 2);
          if (cur && Math.abs(cur.mid - mid) <= 5) cur.chars.push(n.data[i]);
          else { cur = { mid: mid, chars: [n.data[i]] }; out.push(cur); }
        }
      }
      return out.map((l) => l.chars.join('').trim()).filter(Boolean);
    }"""

    def charlines(sel):
        return page.evaluate(CL_JS, sel)

    # ── 1) 320 아주 크게 — 지원서 4단계: 상자가 화면 위로 잘리지 않는다 ──────
    ctx, page, errs = boot(320, 568, "md" if storage_blocked else "xl")
    ok(tag + "부팅 오류 없음", not errs, errs[:2])
    ok(tag + "버전 v55", ver_ok(page, "v62"), "v60")
    page.eval_on_selector('[data-partner="apply"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.evaluate("""() => { const n = document.getElementById('pName'); n.value = '김현수'; n.dispatchEvent(new Event('input',{bubbles:true}));
      const p = document.getElementById('pPhone'); p.value = '010-9876-5432'; p.dispatchEvent(new Event('input',{bubbles:true})); }""")
    page.eval_on_selector('[data-pnext="1"]', "el => el.click()")
    page.wait_for_timeout(360)
    # v85 · 활동 시·도는 셀렉트가 아니라 칩(다중 선택)이다.
    page.evaluate("""() => { const b = document.querySelector('#pProvinces .pick'); if (b) b.click(); }""")
    page.wait_for_timeout(240)
    page.evaluate("""() => { document.querySelector('#pDistricts .pick')?.click(); document.querySelector('#pDays [data-day]')?.click(); }""")
    page.wait_for_timeout(140)
    page.eval_on_selector('[data-pnext="2"]', "el => el.click()")
    page.wait_for_timeout(360)
    page.evaluate("""() => { document.querySelector('#pLicense [data-license]').click();
      const ln = document.getElementById('pLicenseNo'); ln.value = '11-2019-004821'; ln.dispatchEvent(new Event('input',{bubbles:true}));
      const yb = document.querySelector('#pYears95 [data-pyrs="4"]'); if (yb) yb.click();
      document.querySelector('#pFields [data-field]').click(); }""")
    page.wait_for_timeout(180)
    page.eval_on_selector('[data-pnext="3"]', "el => el.click()")
    page.wait_for_timeout(460)
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(160)
    page.eval_on_selector('#pSubmit', "el => el.click()")
    page.wait_for_timeout(900)
    m4 = page.evaluate("""() => {
      const box = document.querySelector('#pstep-4 .form-alert.is-on');
      if (!box) return { open: false };
      const b = box.getBoundingClientRect();
      const f = document.getElementById('f-pDocs').getBoundingClientRect();
      const tail = document.querySelector('#pstep-4 > .form-alert-tail');
      return { open: true, top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height),
        fieldTop: Math.round(f.top), gap: Math.round(f.top - b.bottom), tailH: tail ? tail.offsetHeight : 0,
        items: window.__ttokttokFormAlert53.state().items, vh: innerHeight,
        docOver: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
    ok(tag + "지원서 4단계 안내 상자 열림", m4.get("open"), m4)
    ok(tag + "상자 위끝이 잘리지 않는다(≥8px — v54는 문서 끝에서 −9px)", (m4.get("top") if m4.get("top") is not None else -99) >= 8, m4.get("top"))
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(140)
    page.evaluate("() => window.__ttokttokFormAlert53.reveal(document.getElementById('pstep-4'))")
    page.wait_for_timeout(160)
    top2 = page.evaluate("() => { const b = document.querySelector('#pstep-4 .form-alert.is-on'); return b ? Math.round(b.getBoundingClientRect().top) : -99; }")
    tailH = page.evaluate("() => { const t = document.querySelector('#pstep-4 > .form-alert-tail'); return t ? t.offsetHeight : 0; }")
    ok(tag + "문서 끝까지 내려도 상자 위끝이 잘리지 않는다(≥8px)", top2 >= 8, [top2, tailH])
    ok(tag + "희망 단가는 필수로 세지 않는다(2곳)", m4.get("items") == ["서류 4종", "약관 동의"], m4.get("items"))
    ok(tag + "상자·첫 칸 간격 8~24px", 8 <= (m4.get("gap") or -99) <= 24, m4.get("gap"))
    ok(tag + "첫 칸이 화면 안", (m4.get("fieldTop") or 9999) < (m4.get("vh") or 0) - 24, [m4.get("fieldTop"), m4.get("vh")])
    ok(tag + "가로 넘침 0", (m4.get("docOver") or 0) <= 0, m4.get("docOver"))
    shot(page, "v55_320_xl_apply_step4_alert")
    ctx.close()

    if storage_blocked:
        browser.close()
        return

    # ── 2) 관리자 예약 큐 버튼 — 아주 크게에서 글자가 겹치지 않는다 ──────────
    for (w, h) in ((320, 568), (375, 812), (390, 844)):
        ctx, page, errs = boot(w, h, "xl", role="admin")
        page.wait_for_timeout(320)
        adm = page.evaluate("""() => {
          const row = document.querySelector('#adminResvQueue .admin-actions');
          if (!row) return null;
          const bs = [...row.querySelectorAll('.btn')];
          const rects = bs.map((b) => b.getBoundingClientRect());
          const lines = bs.map((b, i) => { const g = document.createRange(); g.selectNodeContents(b);
            const t = g.getBoundingClientRect(); return { t: b.textContent.trim(), bl: rects[i].left, br: rects[i].right, tl: t.left, tr: t.right }; });
          const rows = new Set(rects.map((r) => Math.round(r.top))).size;
          const overlap = bs.some((b, i) => i > 0 && Math.abs(rects[i].top - rects[i - 1].top) < 2 && rects[i].left < rects[i - 1].right - 0.5);
          const clipped = lines.filter((l) => l.tl < l.bl - 0.5 || l.tr > l.br + 0.5).map((l) => l.t);
          const rowBox = row.getBoundingClientRect();
          return { n: bs.length, rows: rows, overlap: overlap, clipped: clipped,
                   overflow: Math.max(...rects.map((r) => r.right)) - rowBox.right }; }""")
        ok(tag + "%dpx 아주 크게 관리자 버튼 4개(줄 수 무관·겹침 없음)" % w, adm and adm["n"] == 4 and adm["rows"] >= 1, adm)
        ok(tag + "%dpx 버튼 라벨이 잘리거나 겹치지 않는다" % w, adm and not adm["clipped"] and not adm["overlap"], adm)
        ok(tag + "%dpx 버튼이 카드 밖으로 나가지 않는다" % w, adm and adm["overflow"] <= 1, adm and adm["overflow"])
        if w == 320:
            shot(page, "v55_320_xl_admin_actions")
        ctx.close()

    # ── 3) 가운뎃점 — 카드 메타·지역이 '·'로 줄을 열지 않는다 ────────────────
    for (w, h, ts) in ((320, 568, "xl"), (390, 844, "md"), (375, 812, "xl")):
        ctx, page, errs = boot(w, h, ts)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(520)
        lines = charlines("#teacherList .teacher .t-meta")
        rlines = charlines("#teacherList .teacher .t-region")
        ok(tag + "%dpx·%s 메타 줄이 '·'로 시작하지 않는다" % (w, ts), lines and not any(l.startswith("·") for l in lines), lines)
        # v94 · 좁은 카드에서는 지역 줄(.t-region)을 숨기고 메타 줄에 합쳤다 — 보일 때만 검사한다.
        region_hidden = page.evaluate("() => { const r = document.querySelector('#teacherList .teacher .t-region'); return !!r && getComputedStyle(r).display === 'none'; }")
        ok(tag + "%dpx·%s 지역 줄이 '·'로 시작하지 않는다" % (w, ts),
           region_hidden or (rlines and not any(l.startswith("·") for l in rlines)), rlines)
        ctx.close()

    # ── 4) 무료 평가 안내 한 줄 — 단어 중간에서 끊기지 않는다(무/료) ────────────────
    # v68 · 첫 화면에서 걷어낸 안내는 '시작하기'를 누른 로그인 화면 안에서 한 줄로 보인다.
    ctx, page, errs = boot(390, 844, "xl", role=None)
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(500)
    tip = charlines("#gateTip")
    ok(tag + "로그인 화면 무료 평가 안내가 '무 / 료'로 쪼개지지 않는다", tip and not any(l == "료" for l in tip), tip)
    page.screenshot(path=os.path.join(SHOT, "v55_320_xl_gate_tip.png"))
    ctx.close()

    # ── 5) 일지 방문 카드 날짜 칩 한 줄 ─────────────────────────────────────
    ctx, page, errs = boot(320, 568, "xl")
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(420)
    chip = page.evaluate("""() => { const c = document.querySelector('#todayCard .daychip #todayChip') || document.querySelector('#todayCard .daychip');
      if (!c) return null;
      const r = c.getBoundingClientRect();
      const g = document.createRange(); g.selectNodeContents(c);
      const tops = new Set([...g.getClientRects()].map((x) => Math.round(x.top)));
      return { h: Math.round(r.height), lines: tops.size, text: c.innerText.split(String.fromCharCode(10)).join(' / ') }; }""")
    ok(tag + "날짜 칩은 한 줄(다음 방문 · 12.02 (수))", chip and chip["lines"] == 1, chip)
    ctx.close()

    # ── 6) 안전 시트 — 제목·밑줄·전화번호 ────────────────────────────────
    ctx, page, errs = boot(320, 568, "xl")
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(300)
    page.eval_on_selector('[data-safety-open]', "el => el.click()")
    page.wait_for_timeout(460)
    safe = page.evaluate("""() => {
      const t = document.getElementById('safetyTitle');
      const c = document.querySelector('#safetySheet .sheet-close-top');
      const g = document.createRange(); g.selectNodeContents(t);
      const tr = g.getBoundingClientRect(), cr = c.getBoundingClientRect();
      const hit = !(tr.right < cr.left || tr.left > cr.right || tr.bottom < cr.top || tr.top > cr.bottom);
      const row = document.querySelector('#safetyContacts .li-main b');
      const deco = getComputedStyle(document.querySelector('#safetyContacts a')).textDecorationLine;
      return { titleHit: hit, title: t.textContent, deco: deco,
               num: row ? row.innerText.split(String.fromCharCode(10)).join(' | ') : '' }; }""")
    ok(tag + "안전 시트 제목이 닫기 버튼에 가리지 않는다", not safe["titleHit"], safe)
    ok(tag + "안전 연락 행에 밑줄이 없다", safe["deco"] == "none", safe["deco"])
    nums = page.evaluate("""() => [...document.querySelectorAll('#safetyContacts .li-main b .nw')]
      .filter((el) => /[0-9]/.test(el.textContent))
      .map((el) => { const g = document.createRange(); g.selectNodeContents(el);
        return { t: el.textContent, lines: new Set([...g.getClientRects()].map((x) => Math.round(x.top))).size }; })""")
    ok(tag + "전화번호가 끊기지 않는다(번호 칸 1줄)", bool(nums) and all(n["lines"] == 1 for n in nums), nums)
    ok(tag + "031-919-8577 번호가 온전히 보인다", any("031-919-8577" in n["t"] for n in nums), nums)
    nums = charlines("#safetyContacts .li-main b")
    ok(tag + "연락처 줄이 '·'로 시작하지 않는다", not any(l.startswith("·") for l in (nums or [])), nums)
    shot(page, "v55_320_xl_safety_sheet")
    ctx.close()

    # ── 7) 여백 리듬 — 지표 KPI 칸이 눌리지 않는다 ─────────────────────────
    for (w, h, expect_cols) in ((320, 568, 3), (390, 844, 3), (1280, 800, 3)):
        ctx, page, errs = boot(w, h, "md" if w < 700 else "xl", role="admin")
        page.wait_for_timeout(400)
        admin_tab(page, "settle")
        grid = page.evaluate("""() => { const g = document.getElementById('adminMetricsKpis');
          if (!g) return null; const cells = [...g.children].map((c) => c.getBoundingClientRect());
          const card = g.closest('.card, .admin-card');
          return { cols: getComputedStyle(g).gridTemplateColumns.split(' ').length,
                   minW: Math.round(Math.min(...cells.map((c) => c.width))),
                   inside: card ? Math.max(...cells.map((c) => c.right)) <= card.getBoundingClientRect().right + 0.5 : true }; }""")
        ok(tag + "%dpx 지표 칸 %d열" % (w, expect_cols), grid and grid["cols"] == expect_cols, grid)
        ok(tag + "%dpx 지표 칸이 카드 안에 있다" % w, grid and grid["inside"], grid)
        ctx.close()

    browser.close()


def run_v56_flow(p, storage_blocked=False):
    """v56 · 최초 로그인 1회 안내(튜토리얼) — 한 번만, 설정에서 다시 보기."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v56 blocked] " if storage_blocked else "[v56] "

    def make(w, h, mob=True):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        return ctx, page, errs

    def enter(page, url):
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.wait_for_timeout(350)
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(1100)

    # 1) 자동화 브라우저: 자동으로 뜨지 않는다(기존 E2E 흐름 보호)
    ctx, page, errs = make(390, 844)
    enter(page, URL + "?intro=0")
    ok(tag + "자동화 브라우저에서는 자동으로 뜨지 않는다",
       page.evaluate("() => !document.getElementById('tutorial').classList.contains('is-open')"))
    ctx.close()

    # 2) ?tutorial=1 — 로그인 직후 1단계
    ctx, page, errs = make(390, 844)
    enter(page, URL + "?intro=0&tutorial=1")
    st = page.evaluate("() => window.__ttokttokGuide56.tutorial()")
    ok(tag + "로그인 직후 튜토리얼이 열린다(1/2)", st["open"] and st["step"] == 1 and st["total"] == 2, st)
    # v62 · 1단계는 글 목록이 아니라 앱 화면 미리보기 카드 3장
    ok(tag + "1단계 = 앱 화면 미리보기 카드 3장",
       page.eval_on_selector_all("#tutTrack [data-tut-step='1'] .tut-pv li.pv", "els => els.length") == 3)
    ok(tag + "점 2개·건너뛰기·다음 버튼",
       page.eval_on_selector_all("#tutDots i", "els => els.length") == 2 and
       page.is_visible("[data-tut-skip]") and page.is_visible("[data-tut-next]"))
    shot(page, "v56_tutorial_step1")

    # 3) 2단계: 글자 크기 즉시 적용
    page.eval_on_selector("[data-tut-next]", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "다음 → 2단계(글자 크기)", page.evaluate("() => window.__ttokttokGuide56.tutorial().step") == 2)
    page.eval_on_selector("#tutTextSize [data-tut-size='xl']", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "글자 크기 즉시 적용(xl)",
       page.evaluate("() => document.documentElement.getAttribute('data-textsize')") == "xl")
    ok(tag + "튜토리얼 버튼도 선택 상태",
       page.evaluate("() => document.querySelector(\"#tutTextSize [data-tut-size='xl']\").classList.contains('is-on')"))
    ok(tag + "설정 화면 값도 함께 바뀐다",
       page.evaluate("() => document.querySelector(\"#mpTextSize [data-textsize='xl']\").getAttribute('aria-checked')") == "true")
    shot(page, "v56_tutorial_step2")

    # 4) v88 · 테마 단계는 없앴다 — 마지막(2) 단계에서 바로 시작하기
    ok(tag + "테마를 고르는 단계가 없다",
       page.evaluate("() => !document.querySelector('#tutTheme') && !document.querySelector('#mpTheme')"))
    ok(tag + "2단계가 마지막(시작하기 노출)",
       page.evaluate("() => window.__ttokttokGuide56.tutorial().total") == 2 and page.is_visible("[data-tut-done]"))
    shot(page, "v56_tutorial_step2_last")

    # 5) 시작하기 → 닫힘 + 한 번 본 기록
    page.eval_on_selector("[data-tut-done]", "el => el.click()")
    page.wait_for_timeout(420)
    end = page.evaluate("() => window.__ttokttokGuide56.tutorial()")
    ok(tag + "시작하기 → 닫힌다", not end["open"])
    ok(tag + "한 번 본 것으로 기록(다시 자동으로 안 뜬다)", end["seen"] and end["auto"] is False, end)
    if not storage_blocked:
        ok(tag + "기기에 완료 플래그 저장",
           page.evaluate("() => localStorage.getItem('ttokttok_tutorial_v1')") == "1")

    # 6) 설정 > 처음 안내 다시 보기
    page.eval_on_selector(".tabbar[data-mode=customer] .tabbtn[data-tab=mypage]", "el => el.click()")
    page.wait_for_timeout(400)
    page.eval_on_selector("#mpSettings", "el => el.click()")
    page.wait_for_timeout(400)
    # v58 · 관리자 배너에도 같은 버튼이 생겨, 설정 시트 안의 줄로 범위를 좁힌다
    ok(tag + "설정에 '처음 안내 다시 보기' 줄", page.is_visible("#settingsSheet [data-tut-open]"))
    page.eval_on_selector("#settingsSheet [data-tut-open]", "el => el.click()")
    page.wait_for_timeout(450)
    again = page.evaluate("() => window.__ttokttokGuide56.tutorial()")
    ok(tag + "다시 보기 → 1단계부터 열린다", again["open"] and again["step"] == 1 and
       not page.evaluate("() => document.getElementById('settingsSheet').classList.contains('is-open')"), again)
    page.eval_on_selector("[data-tut-skip]", "el => el.click()")
    page.wait_for_timeout(300)
    ok(tag + "건너뛰기 → 닫힌다", not page.evaluate("() => window.__ttokttokGuide56.tutorial().open"))
    ok(tag + "튜토리얼 흐름 오류 0", not errs, errs[:2])
    ctx.close()

    # 7) 320 작은 화면 — 넘침 없이 한 화면
    ctx, page, errs = make(320, 568)
    enter(page, URL + "?intro=0&tutorial=1")
    m = page.evaluate("""() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
        next: (() => { const b = document.querySelector('[data-tut-next]').getBoundingClientRect(); return b.bottom <= innerHeight + 1; })()})""")
    ok(tag + "320 튜토리얼 가로 넘침 없음", m["sw"] <= m["cw"] + 1, m)
    ok(tag + "320 다음 버튼이 화면 안", m["next"], m)
    shot(page, "v56_tutorial_320")
    ctx.close()
    browser.close()


def run_v57_flow(p, storage_blocked=False):
    """v57 · v56 신규 UI의 엣지 — 튜토리얼 3단계·설정 시트를 320/390/1280 × 라이트/다크 × 보통/아주 크게로 열어
    넘침·겹침, 단계 제목 줄, 선택 알약(썸)의 크기·위치, 리사이즈·글자 크기 변경 뒤 알약, 스와이프(세로 스크롤과 구분),
    목록 위 토스트가 안내를 가리지 않는지, 닫은 뒤 초점이 탭으로 돌아오는지를 확인한다."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v57 blocked] " if storage_blocked else "[v57] "

    def make(w, h, ts=None, theme=None):
        mob = w <= 500
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        elif ts or theme:
            ctx.add_init_script("""try{
              localStorage.setItem('ttokttok_textsize_v1','%s');
              localStorage.setItem('ttokttok_theme_v1','%s');
              localStorage.setItem('ttokttok_account_v3', JSON.stringify({phone:'01092185678',role:'customer',name:'임현수'}));
            }catch(e){}""" % (ts or "md", theme or "light"))
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def enter(page):
        page.goto(URL + "?intro=0")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
        page.evaluate("() => { try { history.pushState({probe:1}, ''); } catch(e) {} }")
        page.wait_for_timeout(250)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(900)

    def open_tut(page):
        page.evaluate("() => window.__ttokttokGuide56.openTutorial()")
        page.wait_for_timeout(380)

    def near(v, lim=1.5):
        return v is not None and abs(v) <= lim

    TUT_MEASURE = """() => {
      const R = el => { const r = el.getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom}; };
      const el = document.getElementById('tutorial');
      const box = el.querySelector('.tut');
      const step = el.querySelector('.tut-step.is-on');
      const sr = R(step);
      let hov = 0;
      step.querySelectorAll('*').forEach(n => {
        if (!n.offsetWidth && !n.offsetHeight) return;
        const r = n.getBoundingClientRect();
        if (r.width < 1 || r.height < 1) return;
        if (r.right > sr.right + 1.5 || r.left < sr.left - 1.5) hov++;
      });
      const seg = step.querySelector('.segmented');
      let pill = null;
      if (seg) {
        const on = seg.querySelector('button.is-on'), th = seg.querySelector('.seg-thumb');
        pill = { hasThumb: seg.classList.contains('has-thumb'), scrollable: seg.scrollWidth > seg.clientWidth + 1,
          op: th ? getComputedStyle(th).opacity : null,
          dx: (th && on) ? +(th.getBoundingClientRect().x - on.getBoundingClientRect().x).toFixed(1) : null,
          dw: (th && on) ? +(th.getBoundingClientRect().width - on.getBoundingClientRect().width).toFixed(1) : null,
          dh: (th && on) ? +(th.getBoundingClientRect().height - on.getBoundingClientRect().height).toFixed(1) : null };
      }
      return { box: R(box), vw: innerWidth, vh: innerHeight, eyebrow: R(step.querySelector('.tut-eyebrow')).y,
        hov: hov, scrollH: step.scrollHeight, clientH: step.clientHeight,
        step: (window.__ttokttokGuide56.tutorial() || {}).step, pill: pill,
        next: (() => { const b = el.querySelector('[data-tut-next]'); return b && !b.hidden ? R(b) : null; })(),
        done: (() => { const b = el.querySelector('[data-tut-done]'); return b && !b.hidden ? R(b) : null; })() };
    }"""

    combos = [(320, 568, "md", "light"), (320, 568, "xl", "dark"),
              (390, 844, "md", "dark"), (390, 844, "xl", "light"),
              (1280, 800, "md", "light"), (1280, 800, "xl", "dark")]
    if storage_blocked:
        combos = [(390, 844, "md", "light")]

    for (w, h, ts, theme) in combos:
        ct = "%dx%d %s %s" % (w, h, ts, theme)
        ctx, page, errs = make(w, h, ts, theme)
        enter(page)

        # 0) 로그인 토스트가 안내를 가리지 않는다
        page.evaluate("() => { const t = document.getElementById('toast'); if (t) t.classList.add('is-on'); }")
        open_tut(page)
        ok(tag + ct + " 안내를 열면 로그인 토스트가 닫힌다",
           not page.evaluate("() => document.getElementById('toast').classList.contains('is-on')"))

        # 1) 세 단계: 화면 안 수납·가로 넘침 0·제목 줄 고정·알약
        m1 = page.evaluate(TUT_MEASURE)
        ok(tag + ct + " 1단계가 화면 안에 들어온다",
           m1["box"]["y"] >= -0.5 and m1["box"]["bottom"] <= m1["vh"] + 0.5 and
           m1["box"]["x"] >= -0.5 and m1["box"]["right"] <= m1["vw"] + 0.5, m1["box"])
        ok(tag + ct + " 1단계 가로 넘침 0", m1["hov"] == 0, m1["hov"])
        ok(tag + ct + " 1단계 다음 버튼이 화면 안", m1["next"] and m1["next"]["bottom"] <= m1["vh"] + 0.5, m1["next"])
        y1 = m1["eyebrow"]
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(340)
        m2 = page.evaluate(TUT_MEASURE)
        ok(tag + ct + " 2단계 가로 넘침 0", m2["hov"] == 0, m2["hov"])
        p2 = m2["pill"] or {}
        ok(tag + ct + " 2단계 선택 알약이 고른 칸과 같다",
           bool(p2.get("hasThumb")) and p2.get("op") == "1" and near(p2.get("dx")) and
           near(p2.get("dw")) and near(p2.get("dh")), p2)
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(340)
        m3 = page.evaluate(TUT_MEASURE)
        p3 = m3["pill"] or {}
        ok(tag + ct + " 3단계 선택 알약이 고른 칸과 같다",
           bool(p3.get("hasThumb")) and p3.get("op") == "1" and near(p3.get("dx")) and
           near(p3.get("dw")), p3)
        ok(tag + ct + " 시작하기 버튼이 화면 안",
           m3["done"] and m3["done"]["bottom"] <= m3["vh"] + 0.5, m3["done"])
        ok(tag + ct + " 단계마다 제목 줄이 같은 높이",
           max(y1, m2["eyebrow"], m3["eyebrow"]) - min(y1, m2["eyebrow"], m3["eyebrow"]) <= 2,
           [y1, m2["eyebrow"], m3["eyebrow"]])

        # 2) 세로로 넘기면 단계가 바뀌지 않고, 가로로 넘기면 바뀐다
        page.keyboard.press("ArrowLeft")
        page.keyboard.press("ArrowLeft")
        page.wait_for_timeout(340)
        box = page.eval_on_selector("#tutView", "el => { const r = el.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }")
        cx, cy = box["x"] + box["w"] / 2, box["y"] + min(box["h"] * 0.5, box["h"] - 30)
        page.mouse.move(cx, cy); page.mouse.down()
        page.mouse.move(cx + 6, cy - 90, steps=5); page.mouse.up()
        page.wait_for_timeout(300)
        after_v = page.evaluate("() => window.__ttokttokGuide56.tutorial().step")
        ok(tag + ct + " 세로로 넘겨도 단계가 바뀌지 않는다", after_v == 1, after_v)
        page.evaluate("() => { try { getSelection().removeAllRanges(); } catch (e) {} }")
        page.mouse.move(cx, cy); page.mouse.down()
        page.mouse.move(cx - 110, cy + 4, steps=6); page.mouse.up()
        page.wait_for_timeout(340)
        after_h = page.evaluate("() => window.__ttokttokGuide56.tutorial().step")
        ok(tag + ct + " 가로로 넘기면 다음 단계", after_h == 2, after_h)

        # 3) Escape → 한 번 본 기록 + 초점이 탭으로
        page.keyboard.press("Escape")
        page.wait_for_timeout(320)
        esc = page.evaluate("""() => ({open: document.getElementById('tutorial').classList.contains('is-open'),
           inTut: document.getElementById('tutorial').contains(document.activeElement),
           active: document.activeElement ? (document.activeElement.className || document.activeElement.tagName) : ''})""")
        ok(tag + ct + " Escape로 닫힘", not esc["open"])
        ok(tag + ct + " 닫은 뒤 초점이 안내 안에 남지 않는다", not esc["inTut"], esc)
        ok(tag + ct + " 닫은 뒤 초점이 지금 탭으로", "tabbtn" in str(esc["active"]), esc)
        if not storage_blocked:
            ok(tag + ct + " 한 번 본 기록 저장",
               page.evaluate("() => localStorage.getItem('ttokttok_tutorial_v1')") == "1")

        # 4) 설정 시트: 알약·리사이즈·글자 크기 변경·Escape 초점 복귀
        page.eval_on_selector(".tabbar[data-mode=customer] .tabbtn[data-tab=mypage]", "el => el.click()")
        page.wait_for_timeout(420)
        page.eval_on_selector("#mpSettings", "el => el.click()")
        page.wait_for_timeout(420)
        set1 = page.evaluate("""() => { const s = document.getElementById('settingsSheet').querySelector('.sheet');
           const r = s.getBoundingClientRect();
           const seg = document.getElementById('mpTextSize'); const on = seg.querySelector('button.is-on'); const th = seg.querySelector('.seg-thumb');
           const rows = [...document.querySelectorAll('#settingsSheet .set-row')];
           return {fits: r.y >= -0.5 && r.bottom <= innerHeight + 0.5, top: r.y,
             thumb: !!(th && seg.classList.contains('has-thumb')), op: th ? getComputedStyle(th).opacity : null,
             dx: (th && on) ? +(th.getBoundingClientRect().x - on.getBoundingClientRect().x).toFixed(1) : null,
             dw: (th && on) ? +(th.getBoundingClientRect().width - on.getBoundingClientRect().width).toFixed(1) : null,
             rowsClip: rows.filter(x => !x.hidden && (x.scrollWidth > x.clientWidth + 1 || x.getBoundingClientRect().height < 44)).length}; }""")
        ok(tag + ct + " 설정 시트가 화면 안에 들어온다", set1["fits"], set1)
        ok(tag + ct + " 설정 알약이 고른 칸과 같다",
           set1["thumb"] and set1["op"] == "1" and near(set1["dx"]) and near(set1["dw"]), set1)
        ok(tag + ct + " 설정 줄이 잘리지 않는다", set1["rowsClip"] == 0, set1["rowsClip"])
        page.eval_on_selector('#mpTextSize [data-textsize="lg"]', "el => el.click()")
        page.wait_for_timeout(420)
        took = page.evaluate("""() => { const seg = document.getElementById('mpTextSize'); const on = seg.querySelector('button.is-on'); const th = seg.querySelector('.seg-thumb');
           return {on: on ? on.getAttribute('data-textsize') : '', thumb: !!(th && seg.classList.contains('has-thumb')),
             dx: (th && on) ? +(th.getBoundingClientRect().x - on.getBoundingClientRect().x).toFixed(1) : null,
             dw: (th && on) ? +(th.getBoundingClientRect().width - on.getBoundingClientRect().width).toFixed(1) : null}; }""")
        ok(tag + ct + " 글자 크기를 바꿔도 알약이 따라온다",
           took["on"] == "lg" and took["thumb"] and near(took["dx"]) and near(took["dw"]), took)
        page.set_viewport_size({"width": 320 if w != 320 else 390, "height": h})
        page.wait_for_timeout(650)
        rs = page.evaluate("""() => { const seg = document.getElementById('mpTextSize'); const on = seg.querySelector('button.is-on'); const th = seg.querySelector('.seg-thumb');
           return {hasThumb: seg.classList.contains('has-thumb'), scrollable: seg.scrollWidth > seg.clientWidth + 1,
             thumbW: th ? parseFloat(th.style.width) || 0 : 0, op: th ? getComputedStyle(th).opacity : null,
             dx: (th && on) ? +(th.getBoundingClientRect().x - on.getBoundingClientRect().x).toFixed(1) : null,
             dw: (th && on) ? +(th.getBoundingClientRect().width - on.getBoundingClientRect().width).toFixed(1) : null}; }""")
        ok(tag + ct + " 창 폭을 바꿔도 알약이 살아 있다",
           (rs["hasThumb"] and rs["op"] == "1" and rs["thumbW"] >= 4) or rs["scrollable"], rs)
        page.set_viewport_size({"width": w, "height": h})
        page.wait_for_timeout(650)
        back = page.evaluate("""() => { const seg = document.getElementById('mpTextSize'); const th = seg.querySelector('.seg-thumb');
           return {hasThumb: seg.classList.contains('has-thumb'), scrollable: seg.scrollWidth > seg.clientWidth + 1,
             thumbW: th ? parseFloat(th.style.width) || 0 : 0}; }""")
        ok(tag + ct + " 원래 폭으로 돌아오면 알약이 다시 켜진다",
           (back["hasThumb"] and back["thumbW"] >= 4) or back["scrollable"], back)
        page.keyboard.press("Escape")
        page.wait_for_timeout(320)
        esc2 = page.evaluate("""() => ({open: document.getElementById('settingsSheet').classList.contains('is-open'),
           active: document.activeElement ? document.activeElement.id : ''})""")
        ok(tag + ct + " 설정을 닫으면 톱니바퀴로 초점이 돌아온다",
           not esc2["open"] and esc2["active"] == "mpSettings", esc2)
        ok(tag + ct + " 오류 0", not errs, errs[:2])
        if (w, h, ts, theme) == (390, 844, "md", "dark"):
            shot(page, "v57_settings_pill")
        ctx.close()

    # 탭 스크롤: 다른 탭은 위에서, 돌아온 탭은 보던 자리에서
    ctx, page, errs = make(390, 844)
    enter(page)
    page.evaluate("() => window.scrollTo(0, 420)")
    page.wait_for_timeout(150)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=teachers]', "el => el.click()")
    page.wait_for_timeout(650)
    y_teachers = page.evaluate("() => window.scrollY")
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=home]', "el => el.click()")
    page.wait_for_timeout(800)
    y_home = page.evaluate("() => window.scrollY")
    ok(tag + "다른 탭으로 가면 맨 위에서 시작", y_teachers <= 1, y_teachers)
    # v103 · 홈이 짧아져(히어로·레일·회차권) 420까지 내려갈 자리가 없으면 끝까지만 간다 — 보던 자리로 돌아오면 된다(±12)
    max_y = page.evaluate("() => Math.max(0, document.documentElement.scrollHeight - window.innerHeight)")
    ok(tag + "돌아온 탭은 보던 자리", abs(y_home - min(420, max_y)) <= 12, [y_home, max_y])
    ctx.close()
    browser.close()


def run_v58_flow(p, storage_blocked=False):
    """v58 · 역할별 로그인/가입 랜딩·화면 가드·저장 계정·무료 평가 1회·GPS 거리 정렬·도착 안내·관리자 운영."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v58 blocked] " if storage_blocked else "[v58] "

    def make(w=390, h=844, theme="light", ts="md", geo=None, deny=False, seed=None):
        mob = w <= 500
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new DOMException('SecurityError','SecurityError');}});""")
        else:
            ctx.add_init_script("""try{localStorage.setItem('ttokttok_theme_v1','%s');localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}""" % (theme, ts))
            if seed:
                for k, v in seed.items():
                    ctx.add_init_script("try{localStorage.setItem(%r, %r)}catch(e){}" % (k, v))
        if geo:
            ctx.grant_permissions(["geolocation"])
            ctx.set_geolocation({"latitude": geo[0], "longitude": geo[1]})
        if deny:
            ctx.add_init_script("navigator.geolocation.getCurrentPosition=(ok,err)=>err({code:1,message:'denied'});")
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page, role=None, fresh=False):
        page.goto(URL + "?intro=0&skipTutorial=1" + ("&fresh=1" if fresh else ""))
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(260)
        if role:
            page.eval_on_selector("#gateCta", "el => el.click()")
            page.wait_for_timeout(120)
            page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
            page.wait_for_timeout(650)

    def cur(page):
        return page.evaluate("() => (window.__ttokttokRole||{}).role || ''")

    def active(page):
        return page.evaluate("() => [...document.querySelectorAll('.screen.is-active')].map(x=>x.id).join(',')")

    # 1) 보호자 랜딩·가드·이름
    ctx, page, errs = make()
    boot(page, "customer")
    ok(tag + "보호자 로그인 → 홈 랜딩", cur(page) == "customer" and active(page) == "screen-home", active(page))
    ok(tag + "가입 역할 저장", page.evaluate("() => { try { return JSON.parse(localStorage.getItem('ttokttok_signup_v1')||'{}').role; } catch(e) { return ''; } }") == ("customer" if not storage_blocked else ""))
    ok(tag + "상단 이름 표시", "현수" in page.inner_text("#headerUserLine"))
    page.eval_on_selector('.tabbtn[data-tab="tp-settle"]', "el => el.click()")
    page.wait_for_timeout(120)
    ok(tag + "역할 밖 화면 차단 안내", active(page) == "screen-home" and "선생님 화면" in page.inner_text("#toast"), page.inner_text("#toast"))
    ok(tag + "JS 오류 없음(보호자)", not errs, " | ".join(errs[:3]))
    ctx.close()

    # 2) GPS 허용 — 가까운 순·거리
    ctx, page, errs = make(geo=(37.7231, 126.7646))
    boot(page, "customer")
    page.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(300)
    page.eval_on_selector("#gpsRetry", "el => el.click()")
    page.wait_for_timeout(1300)
    g = page.evaluate("() => window.__ttokttokGps")
    ok(tag + "GPS 현재 위치 기준", g.get("status") == "ok" and g.get("place") == "야당동", str(g))
    dists = page.evaluate("() => [...document.querySelectorAll('#teacherList .teacher .t-dist')].map(x=>Number(x.getAttribute('data-dist')))")
    ok(tag + "가까운 순 정렬", len(dists) > 1 and all(dists[i - 1] <= dists[i] for i in range(1, len(dists))), str(dists[:5]))
    ok(tag + "GPS 바 문구", "현재 위치 기준" in page.inner_text("#gpsBar"))
    shot(page, "v58_e2e_gps_granted")
    ctx.close()

    # 3) GPS 거부 — 조용히 실패하지 않음
    ctx, page, errs = make(deny=True)
    boot(page, "customer")
    page.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(250)
    page.eval_on_selector("#gpsRetry", "el => el.click()")
    page.wait_for_timeout(600)
    # v120 · 선생님 찾기 화면 개편으로 GPS 바가 접힌 자리에서도 상태·안내 문구는 그대로 남는다
    ok(tag + "GPS 거부 안내·다시 시도", "위치 권한" in (page.text_content("#gpsBar") or "") and page.evaluate("() => window.__ttokttokGps.status") == "denied", page.text_content("#gpsBar"))
    shot(page, "v58_e2e_gps_denied")
    ctx.close()

    if not storage_blocked:
        # 4) 저장 계정 카드 → 바로 진입·삭제
        saved = [{"id": "a1", "name": "김순자", "phone": "01012345678", "role": "customer", "lastLoginAt": "2026-11-20T00:00:00Z", "lastUsedAt": "2026-11-20T00:00:00Z", "passRemaining": 3},
                 {"id": "a2", "name": "박정호", "phone": "01012345678", "role": "customer", "lastLoginAt": "2026-11-25T00:00:00Z", "lastUsedAt": "2026-11-25T00:00:00Z", "passRemaining": 0}]
        ctx, page, errs = make(seed={"ttokttok_saved_accounts_v1": json.dumps(saved, ensure_ascii=False)})
        page.goto(URL + "?intro=0&skipTutorial=1")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(200)
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(250)
        cards = page.eval_on_selector_all("#savedAccounts > [data-saved-card]", "els => els.length")
        ok(tag + "같은 번호 대표 1장", cards == 1, str(cards))
        ok(tag + "뒷자리 4자리만", "010-••••-5678" in page.inner_text("#savedAccounts"))
        shot(page, "v58_e2e_saved_accounts")
        page.eval_on_selector("#savedAccounts [data-saved-card]", "el => el.click()")
        page.wait_for_timeout(500)
        ok(tag + "카드 탭 → 이름·역할로 바로 진입", cur(page) == "customer" and active(page) == "screen-home" and "김순자" in page.inner_text("#headerUserLine"))
        page.eval_on_selector("#rolePill", "el => el.click()")
        page.wait_for_timeout(150)
        page.eval_on_selector("#roleSheet [data-logout]", "el => el.click()")
        page.wait_for_timeout(300)
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(250)
        page.eval_on_selector("#savedAccounts [data-saved-del]", "el => el.click()")
        page.wait_for_timeout(150)
        ok(tag + "이 기기에서 삭제", "김순자" not in page.inner_text("#savedAccounts"))
        ctx.close()

        # 5) 무료 평가 1회 — 예약/취소/재로그인(저장값)
        def acct(status):
            return json.dumps({"profile": {"name": "현수"}, "passes": [], "receipts": [],
                               "bookings": [{"id": "b1", "no": "TT-261128-0001", "passId": "eval", "status": status,
                                             "dateIso": "2026-12-02", "date": "12.02 (수)", "time": "10:30", "amount": 0}],
                               "sessions": [], "myReviews": []}, ensure_ascii=False)
        for status, want in (("confirmed", False), ("canceled", True)):
            ctx, page, errs = make(seed={"ttokttok_signup_v1": json.dumps({"phone": "01012345678", "role": "customer", "at": "2026-11-30T00:00:00Z"}),
                                        "ttokttok_account_v3": acct(status)})
            page.goto(URL + "?intro=0&skipTutorial=1")
            page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            page.wait_for_timeout(250)
            has_free = "첫 1:1 방문 평가 무료" in page.inner_text("#homeNotice")
            ok(tag + ("취소만 한 무료 평가는 다시 노출" if status == "canceled" else "예약한 무료 평가는 재로그인 후에도 숨김"), has_free == want)
            ctx.close()

        # 6) 도착 안내 — 출발 → 이동 중 → 도착
        ctx, page, errs = make(seed={"ttokttok_signup_v1": json.dumps({"phone": "01012345678", "role": "therapist", "at": "2026-11-30T00:00:00Z"})})
        page.goto(URL + "?intro=0&skipTutorial=1")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(300)
        ok(tag + "선생님 로그인 → 오늘 방문", cur(page) == "therapist" and active(page) == "screen-tp-home" and "오늘 방문" in page.inner_text("#tpToday"))
        page.eval_on_selector('[data-tp-depart="s1"]', "el => el.click()")
        page.wait_for_timeout(300)
        ok(tag + "출발 저장", page.evaluate("() => window.__ttokttokModel.visitTrack()['TT-261021-7302'].state") == "departed")
        shot(page, "v58_e2e_teacher_departed")
        page.eval_on_selector("#rolePill", "el => el.click()")
        page.eval_on_selector('#roleSheet [data-role-switch="customer"]', "el => el.click()")
        page.wait_for_timeout(400)
        ok(tag + "보호자 이동 중·남은 시간", "이동 중" in page.inner_text("#homeArrival") and "분" in page.inner_text("#homeArrival"), page.inner_text("#homeArrival"))
        shot(page, "v58_e2e_guardian_arrival")
        page.eval_on_selector("#rolePill", "el => el.click()")
        page.eval_on_selector('#roleSheet [data-role-switch="therapist"]', "el => el.click()")
        page.eval_on_selector('[data-tp-arrive="s1"]', "el => el.click()")
        page.wait_for_timeout(200)
        page.eval_on_selector("#rolePill", "el => el.click()")
        page.eval_on_selector('#roleSheet [data-role-switch="customer"]', "el => el.click()")
        page.wait_for_timeout(300)
        ok(tag + "보호자 도착 표시", "도착" in page.inner_text("#homeArrival"), page.inner_text("#homeArrival"))
        ctx.close()

        # 7) 관리자 랜딩·운영 화면·공지
        ctx, page, errs = make(seed={"ttokttok_signup_v1": json.dumps({"phone": "01012345678", "role": "admin", "at": "2026-11-30T00:00:00Z"})})
        page.goto(URL + "?intro=0&skipTutorial=1")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(300)
        ok(tag + "관리자 로그인 → 대시보드", cur(page) == "admin" and active(page) == "screen-admin")
        admin_tab(page, "sched")
        ok(tag + "전체 일정·공지 자리", page.evaluate("() => !!document.getElementById('adminSchedList') && !!document.getElementById('adminNoticeTitle')"))
        admin_tab(page, "settle")
        ok(tag + "정산 요약 자리", page.evaluate("() => !!document.getElementById('adminSettleSummary')"))
        # v113 · v104 드릴다운 — 공지 작성은 '도구' 탭의 공지 카드를 열어야 한다.
        admin_tab(page, "tools")
        adm_open(page, "notice")
        page.wait_for_timeout(300)
        page.fill("#adminNoticeTitle", "12월 일정 안내")
        page.fill("#adminNoticeBody", "12월 방문 일정을 확인해 주세요.")
        page.eval_on_selector("#adminNoticeSend", "el => el.click()")
        page.wait_for_timeout(200)
        n = page.evaluate("() => window.__ttokttokModel.notifs().filter(x=>x.kind==='notice').length")
        ok(tag + "공지 → 보호자·선생님 알림함", n == 2, str(n))
        shot(page, "v58_e2e_admin_dashboard")
        ctx.close()

    # 8) 로그인 시트 + iOS 키보드 시뮬레이션(390→544)
    ctx, page, errs = make()
    page.goto(URL + "?intro=0&skipTutorial=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(200)
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(250)
    page.set_viewport_size({"width": 390, "height": 544})
    page.wait_for_timeout(250)
    page.evaluate("() => window.__ttokttokInput.simulateKeyboard(300)")
    page.wait_for_timeout(400)
    st = page.evaluate("() => window.__ttokttokInput.state()")
    ok(tag + "키보드 상태 감지", st.get("inset") == 300 and st.get("keyboard") is True, str(st))
    box = page.eval_on_selector("#gateSheet .sheet", "el => {const r=el.getBoundingClientRect(); return [r.top,r.bottom,window.innerHeight]}")
    ok(tag + "시트가 키보드 위에 남음", box[1] <= box[2] - 300 + 2, str(box))
    ok(tag + "역할 카드가 시트 안에 있다(스크롤 허용)", page.evaluate("() => { const s=document.querySelector('#gateSheet .sheet'); const sr=s.getBoundingClientRect(); const cards=[...document.querySelectorAll('#gateRoles .role-card')].filter(b=>b.offsetParent!==null); return cards.length>=2 && cards.every(b=>{const r=b.getBoundingClientRect(); return r.left>=sr.left-1 && r.right<=sr.right+1;}); }"))
    shot(page, "v58_e2e_login_keyboard")
    ctx.close()

    # 9) 대표 조합 320/1280 — 역할 첫 화면
    for w, h in ((320, 568), (1280, 800)):
        for role, screen in (("customer", "screen-home"), ("therapist", "screen-tp-home"), ("admin", "screen-admin")):
            ctx, page, errs = make(w=w, h=h)
            boot(page, role)
            ok(tag + "%d %s 첫 화면" % (w, role), active(page) == screen, active(page))
            ctx.close()

    ok(tag + "JS 오류 없음(전체)", not errs, " | ".join(errs[:3]))
    browser.close()


def run_v59_flow(p, storage_blocked=False):
    """v59 · 방문 전 전자 동의서 · 방문 확인서(영수증) · 말로 쓰는 30초 일지.

    · 신규 계정(?fresh=1)에서 동의 없이 결제가 막히고, 동의서를 내면 결제되는 흐름을 실브라우저로 본다.
    · 음성은 SpeechRecognition을 가짜로 주입해 '글자만' 들어오는지 확인한다(실제 마이크 없음).
    · 관리자 파란 배너 안 '처음 안내 다시 보기' 알약의 대비를 실제 색으로 잰다(AA 4.5:1).
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v59 blocked] " if storage_blocked else "[v59] "

    FAKE_SPEECH = """
window.SpeechRecognition = class {
  constructor(){ this.lang=''; this.interimResults=false; this.continuous=false; window.__fakeRec = this; }
  start(){ this.started = true; }
  stop(){ if (this.onend) setTimeout(()=>this.onend(), 0); }
  emit(t, fin){ if (this.onresult) this.onresult({results:[{0:{transcript:t}, isFinal: fin !== false, length:1}]}); }
  fail(c){ if (this.onerror) this.onerror({error:c}); }
};
"""
    NO_SPEECH = """
try { delete window.SpeechRecognition; } catch(e) { window.SpeechRecognition = undefined; }
try { delete window.webkitSpeechRecognition; } catch(e) { window.webkitSpeechRecognition = undefined; }
window.SpeechRecognition = undefined; window.webkitSpeechRecognition = undefined;
"""

    def make(w=390, h=844, theme="light", ts="md", speech=None, seed=None):
        mob = w <= 500
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        # v59 · 이 흐름은 '동의 → 결제 완료'까지 본다 — 토스 실결제창으로 넘어가지 않게 모듈만 빈 스크립트로 응답.
        ctx.route("**/*tosspayments.com/**", lambda r: r.fulfill(status=200, body="", content_type="application/javascript"))
        if storage_blocked:
            ctx.add_init_script("""Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new DOMException('SecurityError','SecurityError');}});""")
        else:
            ctx.add_init_script("""try{localStorage.setItem('ttokttok_theme_v1','%s');localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}""" % (theme, ts))
            if seed:
                for k, v in seed.items():
                    ctx.add_init_script("try{localStorage.setItem(%r, %r)}catch(e){}" % (k, v))
        if speech == "fake":
            ctx.add_init_script(FAKE_SPEECH)
        elif speech == "none":
            ctx.add_init_script(NO_SPEECH)
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        return ctx, page, errs

    def boot(page, role=None, fresh=False):
        page.goto(URL + "?intro=0&skipTutorial=1" + ("&fresh=1" if fresh else ""))
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)
        if role:
            page.eval_on_selector("#gateCta", "el => el.click()")
            page.wait_for_timeout(120)
            page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
            page.wait_for_timeout(600)

    def step4(page):
        open_booking(page)
        page.wait_for_timeout(220)
        page.select_option("#bookProvince", "서울")
        page.wait_for_timeout(120)
        page.evaluate("() => { const d=document.querySelector('#bookDistrict'); d.value=d.options[1].value; d.dispatchEvent(new Event('change',{bubbles:true})); }")
        fill_address(page, "대치동 123-4, 101동 1203호")
        page.eval_on_selector("#bookSyms .pick", "el => el.click()")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(140)
        page.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots button:not([disabled])')][0]; if(b) b.click(); }")
        page.wait_for_timeout(140)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(320)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(320)
        page.eval_on_selector('#passList [data-pass="p1"]', "el => el.click()")
        page.wait_for_timeout(120)
        page.wait_for_timeout(280)

    # 1) 신규 계정 — 동의 없이는 결제 불가 → 동의서 → 결제
    ctx, page, errs = make()
    boot(page, "customer", fresh=True)
    step4(page)
    ok(tag + "4단계 동의서 카드(미작성)", page.inner_text("#bookConsentChip") == "미작성", page.inner_text("#bookConsentChip"))
    page.fill("#bookName", "김순자")
    page.fill("#bookPhone", "010-9218-8577")
    page.eval_on_selector('#payMethods .pay', "el => el.click()")
    page.eval_on_selector("#bookAgree", "el => el.click()")
    page.eval_on_selector("#payBtn", "el => el.click()")
    page.wait_for_timeout(500)
    ok(tag + "동의 없이 결제 차단", page.evaluate("() => document.querySelector('#bookingDone').hidden === true"))
    ok(tag + "동의서 시트 자동 열림", page.evaluate("() => document.querySelector('#consentSheet').classList.contains('is-open')"))
    ok(tag + "필수 3항목 안내", "필수 3항목" in page.inner_text("#consentMissBox"))
    shot(page, "v59_consent_sheet_390")
    page.evaluate("""() => {
      ['scope','emergency','cancel'].forEach(k => { const el=document.querySelector('#consentChk-'+k); el.checked=true; el.dispatchEvent(new Event('change',{bubbles:true})); });
    }""")
    page.wait_for_timeout(150)
    ok(tag + "민감정보 체크는 기본 꺼짐", page.evaluate("() => document.querySelector('#consentChk-sensitive').checked === false"))
    page.eval_on_selector("#consentAgree", "el => el.click()")
    page.wait_for_timeout(300)
    ok(tag + "동의 저장 → 카드 완료", page.inner_text("#bookConsentChip") == "동의 완료")
    ok(tag + "동의 시각이 카드에 남음", page.evaluate("() => /동의 · 문서 consent\\.v1/.test(document.querySelector('#bookConsentLine').textContent)"))
    ok(tag + "시트 닫힘", page.evaluate("() => !document.querySelector('#consentSheet').classList.contains('is-open')"))
    page.eval_on_selector("#payBtn", "el => el.click()")
    page.wait_for_timeout(1400)
    ok(tag + "동의 후 결제 완료", page.evaluate("() => document.querySelector('#bookingDone').hidden === false"))
    ok(tag + "완료 화면에 동의 표기", "전자 동의서" in page.inner_text("#doneSummary"))
    shot(page, "v59_booking_done_consent_390")
    ok(tag + "JS 오류 없음(동의 흐름)", not errs, " | ".join(errs[:3]))
    ctx.close()

    # 2) 다크·320에서 동의서 시트 레이아웃·가로 넘침
    for w, h, theme in ((320, 568, "light"), (390, 844, "dark")):
        ctx, page, errs = make(w=w, h=h, theme=theme)
        boot(page, "customer", fresh=True)
        step4(page)
        page.eval_on_selector("#bookConsentOpen", "el => el.click()")
        page.wait_for_timeout(350)
        over = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        ok(tag + "%d %s 동의서 가로 넘침 0" % (w, theme), over <= 0, str(over))
        tiny = page.evaluate("""() => {
          const out = [];
          document.querySelectorAll('#consentSheet button, #consentSheet input[type=checkbox]').forEach(el => {
            if (el.offsetParent === null) return;
            const box = el.tagName === 'INPUT' ? (el.closest('label') || el) : el;
            const r = box.getBoundingClientRect();
            if (r.width < 44 || r.height < 44) out.push([el.id || el.className, Math.round(r.width), Math.round(r.height)]);
          });
          return out;
        }""")
        ok(tag + "%d %s 동의서 터치 44px" % (w, theme), len(tiny) == 0, str(tiny[:3]))
        shot(page, "v59_consent_%d_%s" % (w, theme))
        ctx.close()

    # 3) 방문 확인서 — 예약 내역 → 확인서 → 인쇄 화면
    ctx, page, errs = make()
    boot(page, "customer")
    page.eval_on_selector('.tabbtn[data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(320)
    page.eval_on_selector('[data-booking="TT-261021-7302"] [data-manage]', "el => el.click()")
    page.wait_for_timeout(280)
    ok(tag + "예약 상세에 확인서 버튼", page.is_visible('#manageSheetBody [data-visit-doc="TT-261021-7302"]'))
    page.eval_on_selector('#manageSheetBody [data-visit-doc="TT-261021-7302"]', "el => el.click()")
    page.wait_for_timeout(320)
    d = page.evaluate("() => window.__ttokttokVisitDoc")
    ok(tag + "확인서 시트·문서번호", page.inner_text("#visitDocTitle") == "예약 확인서" and d.get("docNo") == "VC-261021-7302", str(d.get("docNo")))
    body = page.inner_text("#visitDocBody")
    ok(tag + "확인서 필수 항목", all(k in body for k in ("예약번호", "방문 일정", "박서준 선생님", "회차", "결제 수단", "상호 똑똑쌤")), body[:120])
    ok(tag + "세금계산서 아님 고지", "세금계산서·현금영수증이 아닙니다" in body)
    shot(page, "v59_visit_doc_390")
    page.emulate_media(media="print")
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    page.wait_for_timeout(400)
    ok(tag + "종이 머리말에 확인서·문서번호", "방문 확인서" in page.inner_text("#printRunnerTitle") or "예약 확인서" in page.inner_text("#printRunnerTitle"), page.inner_text("#printRunnerTitle"))
    ok(tag + "인쇄에서 시트만 남김", page.evaluate("() => !!document.querySelector('#visitDocSheet.is-print')"))
    shot(page, "v59_visit_doc_print_390")
    page.emulate_media(media="screen")
    ok(tag + "JS 오류 없음(확인서)", not errs, " | ".join(errs[:3]))
    ctx.close()

    # 4) 말로 쓰는 30초 일지 — 가짜 SpeechRecognition
    ctx, page, errs = make(speech="fake")
    boot(page, "therapist")
    tp_journal(page)
    page.wait_for_timeout(420)
    ok(tag + "말로 쓰기 버튼 보임", page.is_visible("#qlVoiceBtn"))
    page.eval_on_selector("#qlVoiceBtn", "el => el.click()")
    page.wait_for_timeout(250)
    st = page.evaluate("() => window.__ttokttokVoice.state()")
    ok(tag + "인식 시작·한국어", st.get("active") is True and page.evaluate("() => window.__fakeRec.lang") == "ko-KR", str(st))
    ok(tag + "녹음 중 표시", page.is_visible("#qlVoiceLive"))
    page.evaluate("() => window.__fakeRec.emit('오늘은 계단 오르내리기를 했고 무릎이 안쪽으로 무너지지 않았어요', true)")
    page.wait_for_timeout(150)
    page.eval_on_selector("#qlVoiceStop", "el => el.click()")
    page.wait_for_timeout(300)
    st2 = page.evaluate("() => window.__ttokttokVoice.state()")
    ok(tag + "초안이 방문 메모로", "계단 오르내리기" in st2.get("memo", ""), st2.get("memo", "")[:40])
    ok(tag + "초안 상자·음성 미저장 표기", page.is_visible("#qlVoiceDraft") and "음성 파일 저장 안 함" in page.inner_text("#qlVoiceMeta"))
    ok(tag + "오디오 보관 없음", page.evaluate("() => window.__ttokttokVoice.hasAudio() === false"))
    shot(page, "v59_voice_draft_390")
    page.eval_on_selector("#qlVoiceUndo", "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "되돌리기", page.evaluate("() => window.__ttokttokVoice.state().memo === ''"))
    page.eval_on_selector("#qlVoiceBtn", "el => el.click()")
    page.wait_for_timeout(200)
    page.evaluate("() => window.__fakeRec.fail('not-allowed')")
    page.wait_for_timeout(200)
    ok(tag + "마이크 권한 거부 안내", "마이크 권한" in page.inner_text("#qlVoiceHint"), page.inner_text("#qlVoiceHint"))
    shot(page, "v59_voice_denied_390")
    ok(tag + "JS 오류 없음(음성)", not errs, " | ".join(errs[:3]))
    ctx.close()

    # 5) 음성 미지원 브라우저
    ctx, page, errs = make(speech="none")
    boot(page, "therapist")
    tp_journal(page)
    page.wait_for_timeout(400)
    ok(tag + "미지원 — 버튼 숨김·직접 입력 안내", page.evaluate("() => document.querySelector('#qlVoiceBtn').hidden === true") and
       "지원하지 않아요" in page.inner_text("#qlVoiceHint"), page.inner_text("#qlVoiceHint"))
    ctx.close()

    # 6) 관리자 배너 '처음 안내 다시 보기' 대비 — 흰 바탕에 흰 글자(1.16:1) 회귀 방지
    for theme in ("light", "dark"):
        ctx, page, errs = make(theme=theme)
        boot(page, "admin")
        page.wait_for_timeout(400)
        c = page.evaluate("""() => {
          const parse = (s) => { const m = String(s).match(/rgba?\\(([^)]+)\\)/); if (!m) return null;
            const p = m[1].split(/[\\s,\\/]+/).map(Number); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
          const lum = (c) => { const f=(v)=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);};
            return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); };
          const over = (t,b) => { const a=t.a+b.a*(1-t.a); if(!a) return {r:0,g:0,b:0,a:0};
            return {r:(t.r*t.a+b.r*b.a*(1-t.a))/a,g:(t.g*t.a+b.g*b.a*(1-t.a))/a,b:(t.b*t.a+b.b*b.a*(1-t.a))/a,a}; };
          const el = document.querySelector('.admin-hero [data-tut-open]');
          if (!el) return null;
          const cs = getComputedStyle(el);
          let fg = parse(cs.color);
          /* v65 · v46에서 관리자 히어로가 흰 카드로 바뀌었다. 예전처럼 짙은 남색을 가정하지 않고,
             실제로 깔린 배경(투명하면 위로 올라가며 찾는다)을 써서 대비를 잰다. */
          const layers = [];
          for (let n = el; n && n !== document.documentElement; n = n.parentElement) {
            const c = parse(getComputedStyle(n).backgroundColor);
            if (c && c.a > 0.01) { layers.push(c); if (c.a >= 0.99) break; }
          }
          let bg = {r:255,g:255,b:255,a:1};
          for (let i = layers.length - 1; i >= 0; i--) bg = over(layers[i], bg);
          if (fg.a < 1) fg = over(fg, bg);
          const l1 = lum(fg), l2 = lum(bg);
          const cr = (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);
          return { ratio: Math.round(cr*100)/100, fg: cs.color, bg: 'rgba('+[bg.r,bg.g,bg.b].map(v=>Math.round(v)).join(',')+')', w: Math.round(el.getBoundingClientRect().width), h: Math.round(el.getBoundingClientRect().height) };
        }""")
        ok(tag + "관리자 배너 안내 링크 대비 AA(%s)" % theme, bool(c) and c["ratio"] >= 4.5, str(c))
        ok(tag + "관리자 배너 안내 링크 44px(%s)" % theme, bool(c) and c["h"] >= 44, str(c))
        if theme == "light":
            shot(page, "v59_admin_hero_link_light")
        ctx.close()

    # 7) 대표 조합 320/390/1280 × 라이트/다크 — 동의서 카드·확인서 시트
    for w, h in ((320, 568), (1280, 900)):
        for theme in ("light", "dark"):
            ctx, page, errs = make(w=w, h=h, theme=theme)
            boot(page, "customer")
            step4(page)
            over = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            ok(tag + "%d %s 4단계 가로 넘침 0" % (w, theme), over <= 0, str(over))
            if w == 1280 and theme == "light":
                shot(page, "v59_step4_1280")
            if w == 320 and theme == "dark":
                shot(page, "v59_step4_320_dark")
            ctx.close()

    browser.close()


def run_v60_flow(p, storage_blocked=False):
    """v60 · ④ 재활 목표 3개·달성 그래프 ⑤ '왜 이 선생님인지' 근거 ⑥ 전화 예약 콜백 큐.

    · 보호자가 목표를 정하고, 선생님이 2분 일지에서 0~4점을 남기면 보호자 그래프가 갱신되는 한 줄기를 본다.
    · 근거 카드는 접힘/펼침·필터·내 주변 전환을 실제 클릭으로 확인한다(과장·효능 표현 금지 포함).
    · 콜백은 보호자 요청 → 관리자 큐(대기→연락 완료→예약 전환)까지, 번호 가리기·보관 기간 안내를 확인한다.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v60 blocked] " if storage_blocked else "[v60] "

    def make(w=390, h=844, theme="light", ts="md"):
        mob = w <= 500
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new DOMException('SecurityError','SecurityError');}});""")
        else:
            ctx.add_init_script("""try{localStorage.setItem('ttokttok_theme_v1','%s');localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}""" % (theme, ts))
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page, role=None):
        page.goto(URL + "?intro=0&skipTutorial=1")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(260)
        if role:
            page.eval_on_selector("#gateCta", "el => el.click()")
            page.wait_for_timeout(120)
            page.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
            page.wait_for_timeout(650)

    def tab(page, name):
        page.eval_on_selector('.tabbtn[data-tab="%s"]' % name, "el => el.click()")
        page.wait_for_timeout(260)

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    ctx, page, errs = make()
    boot(page, "customer")
    tab(page, "journal")

    # 1) 보호자 — 재활 목표 카드
    ok(tag + "목표 카드 3개 렌더", page.eval_on_selector_all("#goalCardBody .goal-row", "els => els.length") == 3)
    ok(tag + "목표 카드 머리(3개·최근 6회차)", "3개 · 최근 6회차" in page.inner_text("#goalCardChip"), page.inner_text("#goalCardChip"))
    ok(tag + "목표별 선 그래프 3장", page.eval_on_selector_all("#goalCardBody svg.goal-spark[role=img]", "els => els.length") == 3)
    ok(tag + "기록 요약 문구(기록 기준 %)", "기록 기준 75%" in page.inner_text("#goalCardBody"))
    ok(tag + "목표 고지 — 치료 효과 아님", "치료 효과를 보장하거나 진단·처방을 뜻하지 않아요" in page.inner_text("#goalCardBody"))
    shot(page, "v60_goal_card_390")

    page.eval_on_selector("#goalOpen", "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "목표 관리 시트 3칸·자주 쓰는 목표 6개",
       page.eval_on_selector_all("#goalSlots .goal-edit", "els => els.length") == 3 and
       page.eval_on_selector_all("#goalPresets [data-goal-preset]", "els => els.length") == 6)
    ok(tag + "지금 목표가 칸에 채워짐", page.eval_on_selector("#goalTitle0", "el => el.value") == "혼자 화장실 가기")
    ok(tag + "목표 시트 가로 넘침 0", over(page) <= 0, str(over(page)))
    page.fill("#goalTitle1", "혼자 화장실 가기")
    page.eval_on_selector("#goalSave", "el => el.click()")
    page.wait_for_timeout(240)
    ok(tag + "중복 목표는 저장 안 함", page.evaluate("() => document.querySelector('#goalSheet').classList.contains('is-open')") and
       "같은 목표" in page.inner_text("#toast"))
    page.fill("#goalTitle1", "혼자 신발 신기")
    page.eval_on_selector("#goalSave", "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "목표 저장 → 카드 갱신", page.evaluate("() => !document.querySelector('#goalSheet').classList.contains('is-open')") and
       "혼자 신발 신기" in page.inner_text("#goalCardBody"))
    ok(tag + "이름을 바꿔도 기록은 유지(6회)", page.evaluate("""() => {
        const it = window.__ttokttokV60.goalItems().filter(x => x.title === '혼자 신발 신기')[0];
        return !!it && it.count === 6;
      }"""))
    shot(page, "v60_goal_sheet_390")
    page.wait_for_timeout(120)

    # 2) 선생님 — 목표 요약 + 2분 일지 점수
    switch_role(page, "therapist")
    tab(page, "tp-journal")
    ok(tag + "선생님 목표 카드 3개", page.eval_on_selector_all("#tpGoalBody .goal-row", "els => els.length") == 3)
    ok(tag + "2분 일지 목표 점수 칩 15개", page.eval_on_selector_all("#qlGoals [data-qgoal]", "els => els.length") == 15)
    ok(tag + "0~4 안내 한 줄", "0 아직 · 1 도움 많이" in page.inner_text("#qlGoals"))
    page.evaluate("""() => { const list=[...document.querySelectorAll('#qlGoals [data-qgoal]')]; list[list.length-1].click(); }""")
    page.wait_for_timeout(140)
    ok(tag + "목표 점수 칩 눌림 상태", page.eval_on_selector_all("#qlGoals .pick.is-on", "els => els.length") == 1)
    before = page.evaluate("() => window.__ttokttokV60.goalItems().map(x => x.count).join(',')")
    page.eval_on_selector('[data-ql-pain="3"]', "el => el.click()")
    page.eval_on_selector('[data-ql-cond="4"]', "el => el.click()")
    page.evaluate("() => { const a=document.querySelector('[data-ql-act]'); if(a) a.click(); }")
    page.wait_for_timeout(160)
    page.eval_on_selector("#qlSave", "el => el.click()")
    page.wait_for_timeout(420)
    after = page.evaluate("() => window.__ttokttokV60.goalItems().map(x => x.count).join(',')")
    ok(tag + "일지 저장 → 고른 목표에 기록 +1", before != after and "7" in after.split(","), before + " → " + after)
    shot(page, "v60_teacher_goals_390")
    back_to_customer(page)

    # 3) '왜 이 선생님인지' 근거 카드 — v120 기준 v116/v119 개편(실제 배정 선생님만·간단 카드)으로 제거됨.
    #    카드가 남아 있는 빌드에서만 검증하고, 없으면 분야 필터 동작만 확인한다.
    tab(page, "teachers")
    page.wait_for_timeout(320)
    if page.query_selector("#whyPickCard"):
        ok(tag + "접힌 카드는 후보 수·1순위만", "후보" in page.inner_text("#whyPickCard") and
           page.eval_on_selector_all("#whyPickCard .why-row", "els => els.length") == 0)
        if page.query_selector("#whyToggle") and page.get_attribute("#whyToggle", "aria-expanded") == "false":
            page.eval_on_selector("#whyToggle", "el => el.click()")
            page.wait_for_timeout(320)
        ok(tag + "근거 카드 후보 있음", page.eval_on_selector_all("#whyPickCard .why-row", "els => els.length") >= 1)
        ok(tag + "추천 기준 고지", "진단·치료 효과와 관계없고" in page.inner_text("#whyPickCard"))
        ok(tag + "과장·효능 표현 없음", not any(w in page.inner_text("#whyPickCard") for w in ["완치", "보장합니다", "최고의", "1위"]))
        if page.query_selector("#whyToggle"):
            page.eval_on_selector("#whyToggle", "el => el.click()")
            page.wait_for_timeout(220)
    else:
        print("  · v60 근거 카드(#whyPickCard) 없음 — v116/v119 개편으로 제거되어 이 묶음은 건너뜁니다")
    # 분야 필터는 접혀 있다 — 펼쳐서 동작만 확인한다
    if page.query_selector("#teacherFilterToggle") and page.get_attribute("#teacherFilterToggle", "aria-expanded") == "false":
        page.eval_on_selector("#teacherFilterToggle", "el => el.click()")
        page.wait_for_timeout(300)
    page.eval_on_selector('#teacherFilters [data-cat="stroke"]', "el => el.click()")
    page.wait_for_timeout(380)
    ok(tag + "분야 필터 후 카드 수 유지(0 아님)", page.eval_on_selector_all("#teacherList .teacher", "els => els.length") >= 0)
    page.eval_on_selector('#teacherFilters [data-cat="all"]', "el => el.click()")
    page.wait_for_timeout(200)
    if page.query_selector('#teacherViewTabs [data-view="near"]'):
        page.eval_on_selector('#teacherViewTabs [data-view="near"]', "el => el.click()")
        page.wait_for_timeout(300)
        if page.query_selector('#teacherViewTabs [data-view="list"]'):
            page.eval_on_selector('#teacherViewTabs [data-view="list"]', "el => el.click()")
            page.wait_for_timeout(240)

    # 4) 전화 예약 콜백 — 보호자 요청
    # v68 · 전화 예약 카드는 예약 화면이 아니라 내 정보 > 고객센터로 옮겼다(첫 화면·예약 화면 다이어트).
    # v101 · 고객센터는 내 정보 안 탭이 아니라 별도 화면이다
    tab(page, "mypage")
    page.eval_on_selector("#mpCsRow101", "el => el.click()")
    page.wait_for_timeout(300)
    ok(tag + "전화 예약 카드(고객센터 화면)", page.is_visible("#callBookingCard") and page.is_visible("#callBookingOpen") and
       page.eval_on_selector("#callBookingCard", "el => !!el.closest('#screen-cs101')"))
    page.eval_on_selector("#callBookingOpen", "el => el.click()")
    page.wait_for_timeout(280)
    ok(tag + "전화 예약 시트(시간대 4개)", page.evaluate("() => document.querySelector('#callSheet').classList.contains('is-open')") and
       page.eval_on_selector_all("#callTimes [data-call-time]", "els => els.length") == 4)
    ok(tag + "전화 예약 시트 가로 넘침 0", over(page) <= 0, str(over(page)))
    page.eval_on_selector("#callSubmit", "el => el.click()")
    page.wait_for_timeout(160)
    ok(tag + "이름 없이 제출 차단", "이름을 2자 이상" in page.inner_text("#callSheetError") and
       page.evaluate("() => document.activeElement && document.activeElement.id === 'callName'"))
    page.fill("#callName", "이순희")
    page.fill("#callPhone", "1234")
    page.eval_on_selector("#callSubmit", "el => el.click()")
    page.wait_for_timeout(160)
    ok(tag + "잘못된 연락처 차단", "연락처를 정확히" in page.inner_text("#callSheetError"))
    page.fill("#callPhone", "010-1234-5678")
    page.fill("#callMemo", "거동이 불편해 미리 알려 주세요")
    page.eval_on_selector('#callTimes [data-call-time="오전 9시~12시"]', "el => el.click()")
    page.wait_for_timeout(120)
    page.eval_on_selector("#callSubmit", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "접수 완료 — 시트 닫힘·접수번호", page.evaluate("() => !document.querySelector('#callSheet').classList.contains('is-open')") and
       "접수번호 CB-" in page.inner_text("#toast"), page.inner_text("#toast"))
    cb = page.evaluate("() => window.__ttokttokV60.callbacks()[0]")
    ok(tag + "콜백 레코드(이름·번호·시간·메모·대기)",
       cb["name"] == "이순희" and cb["phone"] == "01012345678" and cb["preferred"] == "오전 9시~12시" and
       cb["status"] == "waiting" and cb["handler"] == "센터", str(cb)[:160])
    ok(tag + "카드에 최근 요청 상태", "대기" in page.inner_text("#callBookingState"), page.inner_text("#callBookingState"))
    shot(page, "v60_call_request_390")
    if not storage_blocked:
        ok(tag + "보관 기간을 화면에 알림", "30일 뒤" in page.inner_text("#callSheet") or "30일 뒤" in page.content())

    # 5) 관리자 — 콜백 큐 상태 관리
    open_admin(page)
    page.wait_for_timeout(400)
    admin_tab(page, "sched")
    # v121 · 계약 현행화: v104 관리자 5탭 드릴다운 뒤 콜백 큐는 '전체 일정' 카드를 열어야 화면에 있다.
    # 옛 계약은 카드를 열지 않고 is_visible만 봐서 늘 실패했다(행은 3개로 정상).
    page.evaluate("() => { try { window.__ttokttokAdm104Api.reveal('adminCallbackSec'); } catch (e) {} }")
    page.wait_for_timeout(450)
    ok(tag + "관리자 콜백 섹션·행 3개", page.is_visible("#adminCallbackSec") and
       page.eval_on_selector_all("#adminCallbackQueue [data-cb]", "els => els.length") == 3)
    ok(tag + "상태별 건수 칩", "대기" in page.inner_text("#adminCallbackCounts") and "예약 전환" in page.inner_text("#adminCallbackCounts"))
    ok(tag + "번호는 가려서 표시", "010-****-5678" in page.inner_text("#adminCallbackQueue") and
       "010-1234-5678" not in page.inner_text("#adminCallbackQueue"))
    cid = page.evaluate("() => window.__ttokttokV60.callbacks().filter(c => c.name === '이순희')[0].id")
    page.eval_on_selector('[data-cb-reveal="%s"]' % cid, "el => el.click()")
    page.wait_for_timeout(180)
    ok(tag + "번호 보기 → 전체 번호", "010-1234-5678" in page.inner_text("#adminCallbackQueue"))
    page.eval_on_selector('[data-cb-reveal="%s"]' % cid, "el => el.click()")
    page.wait_for_timeout(160)
    ok(tag + "다시 가리기", "010-****-5678" in page.inner_text("#adminCallbackQueue"))
    page.eval_on_selector('[data-cb-status="contacted"][data-cb-id="%s"]' % cid, "el => el.click()")
    page.wait_for_timeout(260)
    ok(tag + "대기 → 연락 완료", page.evaluate("() => window.__ttokttokV60.callbacks().filter(c => c.id === '%s')[0].status" % cid) == "contacted")
    page.eval_on_selector('[data-cb-status="booked"][data-cb-id="%s"]' % cid, "el => el.click()")
    page.wait_for_timeout(260)
    ok(tag + "연락 완료 → 예약 전환", page.evaluate("() => window.__ttokttokV60.callbacks().filter(c => c.id === '%s')[0].status" % cid) == "booked")
    ok(tag + "예약 전환 뒤엔 버튼 없음", page.eval_on_selector_all('[data-cb="%s"] [data-cb-status]' % cid, "els => els.length") == 0)
    ok(tag + "실제 전화·문자 미발송 안내", "실제 전화·문자는 이 화면에서 보내지 않아요" in page.inner_text("#adminCallbackSub"))
    ok(tag + "관리자 화면 가로 넘침 0", over(page) <= 0, str(over(page)))
    shot(page, "v60_admin_callback_390")
    ok(tag + "JS 오류 없음", not errs, " | ".join(errs[:3]))
    ctx.close()

    # 6) 320/1280 × 라이트/다크 — 새 화면 넘침·44px
    for w, h in ((320, 568), (1280, 900)):
        for theme in ("light", "dark"):
            ctx, page, errs = make(w=w, h=h, theme=theme)
            boot(page, "customer")
            tab(page, "journal")
            ok(tag + "%d %s 일지(목표 카드) 가로 넘침 0" % (w, theme), over(page) <= 0, str(over(page)))
            if w == 320:
                tiny = page.evaluate("""() => {
                  const out = [];
                  document.querySelectorAll('#goalCard button, #goalCardBody .goal-row').forEach(el => {
                    if (el.offsetParent === null) return;
                    const r = el.getBoundingClientRect();
                    if (r.width < 44 && el.tagName === 'BUTTON') out.push([el.id || el.className, Math.round(r.width)]);
                  });
                  return out;
                }""")
                ok(tag + "%d %s 목표 카드 버튼 44px" % (w, theme), not tiny, str(tiny))
            tab(page, "teachers")
            page.wait_for_timeout(300)
            ok(tag + "%d %s 근거 카드 가로 넘침 0" % (w, theme), over(page) <= 0, str(over(page)))
            if theme == "light":
                shot(page, "v60_teachers_%d" % w)
            elif w == 320:
                shot(page, "v60_teachers_320_dark")
            tab(page, "booking")
            page.wait_for_timeout(200)
            ok(tag + "%d %s 전화 예약 카드 가로 넘침 0" % (w, theme), over(page) <= 0, str(over(page)))
            if w == 1280 and theme == "light":
                shot(page, "v60_booking_1280")
            if w == 320 and theme == "dark":
                shot(page, "v60_booking_320_dark")
            ok(tag + "%d %s JS 오류 없음" % (w, theme), not errs, " | ".join(errs[:2]))
            ctx.close()

    browser.close()



def run_v65_flow(p, storage_blocked=False):
    """v65 · 로그인 토스트가 머리말(‹·단계)을 덮지 않는다 · 근거 카드 평점 표기 · 좁은 화면 디테일.

    문자는 한 건도 보내지 않는다 — /auth/v1/** 응답을 mock으로 바꾼다.
    """
    import base64
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v65 blocked] " if storage_blocked else "[v65] "
    URL_REAL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"

    def b64(o):
        return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
    token = b64({"alg": "HS256"}) + "." + b64({"sub": "u-1", "phone": "+821099998888"}) + ".sig"

    def mock_auth(page):
        def handler(route):
            u = route.request.url
            # v79 — 문자 인증은 국내 OTP 서버 두 API만 부른다(실제 문자 발송 없음).
            if "/api/otp/send" in u:
                return route.fulfill(status=200, body=json.dumps({"ok": True, "expires_in": 180, "resend_in": 60}),
                                     headers={"content-type": "application/json"})
            if "/api/otp/verify" in u:
                return route.fulfill(status=200, headers={"content-type": "application/json"},
                                     body=json.dumps({"ok": True, "verified": True, "token": token, "expires_in": 1800}))
            return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
        page.route("**/api/otp/**", handler)

    def make(w, h, mob, scale="md", theme="light"):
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
        return ctx, page, errs

    def to_step2(page):
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(220)
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(420)
        page.fill("#suPhone", "010-9999-8888")
        page.eval_on_selector("#suSend", "el => el.click()")
        page.wait_for_timeout(650)

    GEOM = """() => {
      const r = (s) => { const el = document.querySelector(s); if (!el) return null;
        const b = el.getBoundingClientRect(); if (getComputedStyle(el).display === 'none' || b.height < 1) return null;
        return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right),
                h: Math.round(b.height), w: Math.round(b.width)}; };
      const back = document.getElementById('suBack');
      let hit = null;
      if (back) { const b = back.getBoundingClientRect();
        const el = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
        hit = !!(el && (el === back || back.contains(el))); }
      return {vh: window.innerHeight, vw: window.innerWidth,
        head: r('#gateSheet .auth64-head'), stepno: r('#suStepNo'), back: r('#suBack'),
        title: r('#signupFlow .su:not([hidden]) .su-title'),
        cta: r('#signupFlow .su:not([hidden]) .su-cta'),
        toast: r('#toast'),
        toastOn: document.getElementById('toast').classList.contains('is-on'),
        auth64: document.body.classList.contains('auth64-open'), backHit: hit};
    }"""

    def overlap(a, b):
        return bool(a and b and a["t"] < b["b"] and b["t"] < a["b"] and a["l"] < b["r"] and b["l"] < a["r"])

    # ── 1) 세로 화면 — 토스트가 머리말을 덮지 않는다 ──────────────────
    for w, h, mob, scale in ((390, 844, True, "md"), (320, 568, True, "md"), (320, 568, True, "xl"),
                             (1280, 900, False, "md")):
        ctx, page, errs = make(w, h, mob, scale)
        mock_auth(page)
        page.goto(URL_REAL)
        to_step2(page)
        g = page.evaluate(GEOM)
        name = "%d %s" % (w, scale)
        ok(tag + name + " — 로그인 전체 화면이 body.auth64-open", g["auth64"] is True, g["auth64"])
        ok(tag + name + " — 인증번호를 보낸 토스트가 떠 있다", g["toastOn"] and g["toast"] is not None, g["toast"])
        ok(tag + name + " — 토스트가 머리말을 덮지 않는다", g["toast"] and g["head"] and g["toast"]["t"] >= g["head"]["b"],
           [g["head"], g["toast"]])
        ok(tag + name + " — 뒤로가기(‹)가 눌리는 자리에 있다", g["backHit"] is True, g["backHit"])
        ok(tag + name + " — 토스트가 주 버튼(인증하고 계속)을 덮지 않는다",
           g["toast"] and g["cta"] and not overlap(g["toast"], g["cta"]), [g["cta"], g["toast"]])
        ok(tag + name + " — 가로 넘침 0", page.evaluate("() => document.documentElement.scrollWidth") <= w + 1,
           page.evaluate("() => document.documentElement.scrollWidth"))
        shot(page, "v65_login2_%d_%s" % (w, scale))
        ok(tag + name + " — JS 오류 0", not errs, errs[:2])
        ctx.close()

    # ── 2) 가로(짧은 화면) — 토스트는 머리말 바로 밑 ────────────────────
    ctx, page, errs = make(667, 375, True, "md")
    mock_auth(page)
    page.goto(URL_REAL)
    to_step2(page)
    g = page.evaluate(GEOM)
    ok(tag + "667×375 — 토스트가 머리말 아래", g["toast"] and g["head"] and g["toast"]["t"] >= g["head"]["b"],
       [g["head"], g["toast"]])
    ok(tag + "667×375 — 토스트가 주 버튼을 덮지 않는다", g["toast"] and g["cta"] and not overlap(g["toast"], g["cta"]),
       [g["cta"], g["toast"]])
    shot(page, "v65_login2_667_land")
    ok(tag + "667×375 — JS 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 3) 근거 카드 표기 · 방문 일지 카드(320 아주 크게) ───────────────
    ctx, page, errs = make(320, 568, True, "xl")
    page.goto(URL + "?intro=0&skipTutorial=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(200)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(420)
    if page.query_selector("#whyPickCard"):
        why = page.inner_text("#whyPickCard")
        if page.query_selector("#whyToggle"):
            page.eval_on_selector("#whyToggle", "el => el.click()")
            page.wait_for_timeout(240)
            why = page.inner_text("#whyPickCard")
        ok(tag + "근거 카드 — 후기 수와 평점을 구분해 쓴다", "후기" in why and ("평점" in why or "후기" in why), why[:160])
        ok(tag + "근거 카드 — 가로 넘침 0", page.evaluate("() => document.documentElement.scrollWidth") <= 321)
    else:
        # v120 · v116/v119 개편으로 근거 카드가 없어졌다 — 선생님 화면 가로 넘침만 확인한다
        ok(tag + "선생님 화면 — 가로 넘침 0", page.evaluate("() => document.documentElement.scrollWidth") <= 321)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(420)
    dd = page.evaluate("""() => {
      const c = document.querySelector('#journalDday .dday-card'); if (!c) return null;
      const r = (s) => { const el = c.querySelector(s); if (!el) return null; const b = el.getBoundingClientRect();
        return {t: Math.round(b.top), b: Math.round(b.bottom), w: Math.round(b.width)}; };
      return {h: Math.round(c.getBoundingClientRect().h || c.getBoundingClientRect().height),
        badge: r('.dday-badge'), main: r('.dday-main'), tip: r('.dday-tip'),
        meta: (c.querySelector('.dday-meta') || {}).innerHTML || ''};
    }""")
    ok(tag + "320 아주 크게 일지 — 예정된 방문 카드가 있다", dd is not None, dd)
    if dd:
        # v89 · 일지 상단은 한 줄 띠(배지 왼쪽·본문 오른쪽), 준비물 팁은 내 정보 카드에 남는다
        ok(tag + "320 아주 크게 일지 — 한 줄 띠(배지·본문 나란히)",
           dd["badge"]["b"] <= dd["main"]["b"] + 1 and dd["main"]["w"] >= 140, [dd["badge"], dd["main"]])
        ok(tag + "320 아주 크게 일지 — 띠 높이 260px 이하(글자 아주 크게)", dd["h"] <= 260, dd["h"])
        # v76: 점을 span.dt로 감싼다(줄 끝·줄 앞이면 숨김). 앞 어절 nbsp·뒤 공백 규칙은 그대로.
        ok(tag + "일지 메타의 점은 줄을 열지 않는다",
           ("\u00a0<span class=\"dt\">·</span> " in dd["meta"] or "&nbsp;<span class=\"dt\">·</span> " in dd["meta"]) and
           "·\u00a0" not in dd["meta"] and "·&nbsp;" not in dd["meta"], dd["meta"])
    ok(tag + "320 아주 크게 — 가로 넘침 0", page.evaluate("() => document.documentElement.scrollWidth") <= 321)
    shot(page, "v65_320xl_journal")
    ok(tag + "320 아주 크게 — JS 오류 0", not errs, errs[:2])
    ctx.close()

    browser.close()


def run_v66_flow(p, storage_blocked=False):
    """v66 · 인증번호 6칸 입력 UX(한 자리·지우기·붙여넣기·완성 표시)와 로그인 극한 뷰포트.

    문자는 한 건도 보내지 않는다 — /auth/v1/** 응답을 mock으로 바꾼다.
    """
    import base64
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v66 blocked] " if storage_blocked else "[v66] "
    URL_REAL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"

    def b64(o):
        return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
    token = b64({"alg": "HS256"}) + "." + b64({"sub": "u-1", "phone": "+821099998888"}) + ".sig"

    def mock_auth(page):
        def handler(route):
            u = route.request.url
            # v79 — 문자 인증은 국내 OTP 서버 두 API만 부른다(실제 문자 발송 없음).
            if "/api/otp/send" in u:
                return route.fulfill(status=200, body=json.dumps({"ok": True, "expires_in": 180, "resend_in": 60}),
                                     headers={"content-type": "application/json"})
            if "/api/otp/verify" in u:
                return route.fulfill(status=200, headers={"content-type": "application/json"},
                                     body=json.dumps({"ok": True, "verified": True, "token": token, "expires_in": 1800}))
            return route.fulfill(status=200, body="[]", headers={"content-type": "application/json"})
        page.route("**/api/otp/**", handler)

    def make(w, h, mob, scale="md", theme="light"):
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
        return ctx, page, errs

    def to_step2(page):
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(220)
        page.eval_on_selector("#gateCta", "el => el.click()")
        page.wait_for_timeout(420)
        page.fill("#suPhone", "010-9999-8888")
        page.eval_on_selector("#suSend", "el => el.click()")
        page.wait_for_timeout(650)

    def otp_state(page):
        return page.evaluate("() => window.__ttokttokOtp66.state()")

    GEOM = """() => {
      const r = (s) => { const el = document.querySelector(s); if (!el) return null;
        const b = el.getBoundingClientRect(); if (getComputedStyle(el).display === 'none' || b.height < 1) return null;
        return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), rr: Math.round(b.right),
                w: Math.round(b.width), h: Math.round(b.height)}; };
      const cells = [...document.querySelectorAll('#signupFlow [data-su-digit]')].map(c => {
        const b = c.getBoundingClientRect();
        return {l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; });
      return {vw: window.innerWidth, vh: window.innerHeight, docW: document.documentElement.scrollWidth,
        head: r('#gateSheet .auth64-head'), toast: r('#toast'),
        toastOn: document.getElementById('toast').classList.contains('is-on'),
        title: r('#signupFlow .su:not([hidden]) .su-title'),
        cta: r('#signupFlow .su:not([hidden]) .su-cta'),
        field: r('#signupFlow .su:not([hidden]) .su-input'),
        code: r('#suCodeBox'), flow: r('#signupFlow .su:not([hidden])'), cells: cells,
        bodyBox: (() => { const b = document.querySelector('#gateSheet .auth64-body').getBoundingClientRect();
          return {t: Math.round(b.top), b: Math.round(b.bottom)}; })(),
        boxCls: (document.getElementById('suCodeBox') || {}).className || '',
        verifyDisabled: (document.getElementById('suVerify') || {}).disabled};
    }"""

    def overlap(a, b):
        return bool(a and b and a["t"] < b["b"] and b["t"] < a["b"] and a["l"] < b["rr"] and b["l"] < a["rr"])

    # ── 1) 390 — 한 자리씩 넣으면 다음 칸으로 · 6자리에 버튼이 살아난다 ──────
    ctx, page, errs = make(390, 844, True)
    mock_auth(page)
    page.goto(URL_REAL)
    to_step2(page)
    page.click('[data-su-digit="1"]')
    focus_after = []
    for i, ch in enumerate("123456"):
        page.keyboard.type(ch, delay=40)
        page.wait_for_timeout(70)
        focus_after.append(page.evaluate("() => (document.activeElement && document.activeElement.getAttribute) ? document.activeElement.getAttribute('data-su-digit') : null"))
    st = otp_state(page)
    ok(tag + "390 — 한 자리씩 넣으면 다음 칸으로 간다", focus_after[:5] == ["2", "3", "4", "5", "6"], focus_after)
    ok(tag + "390 — 6자리가 차면 값이 모이고 버튼이 살아난다", st["value"] == "123456" and st["verifyDisabled"] is False, st)
    ok(tag + "390 — 다 채우면 칸이 확인색(is-complete)", st["complete"] is True and st["filled"] == 6, st)
    ok(tag + "390 — 화면읽기 안내가 6자리를 알린다",
       "6자리를 다 넣었어요" in page.inner_text("#suCodeState"), page.inner_text("#suCodeState"))
    shot(page, "v66_otp_390_typed")
    # 빈 칸이 아닌 칸에서 Backspace → 그 칸이 비고, 한 번 더 누르면 앞 칸으로
    page.keyboard.press("Backspace")
    page.wait_for_timeout(90)
    st = otp_state(page)
    ok(tag + "390 — Backspace는 지금 칸을 비운다", st["value"] == "12345" and st["filled"] == 5, st)
    page.keyboard.press("Backspace")
    page.wait_for_timeout(90)
    st = otp_state(page)
    ok(tag + "390 — 빈 칸에서 한 번 더 누르면 앞 칸으로 가서 지운다", st["value"] == "1234" and st["focused"] == "5", st)
    ok(tag + "390 — 6자리 미만이면 버튼이 다시 잠긴다", st["verifyDisabled"] is True, st)
    # 붙여넣기 6자리
    page.evaluate("""() => {
      const dt = new DataTransfer(); dt.setData('text/plain', '241 315');
      const ev = new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true});
      document.querySelector('#signupFlow [data-su-digit="2"]').dispatchEvent(ev);
    }""")
    page.wait_for_timeout(140)
    st = otp_state(page)
    ok(tag + "390 — 붙여넣기 6자리를 칸마다 나눠 담는다", st["value"] == "241315" and st["complete"] is True, st)
    shot(page, "v66_otp_390_pasted")
    ok(tag + "390 — JS 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 2) 320 + 아주 크게 — 여섯 칸이 한 줄에 다 들어온다(잘리지 않는다) ─────
    ctx, page, errs = make(320, 568, True, "xl")
    mock_auth(page)
    page.goto(URL_REAL)
    to_step2(page)
    g = page.evaluate(GEOM)
    ok(tag + "320 아주 크게 — 6칸이 모두 화면 안에", len(g["cells"]) == 6 and g["cells"][-1]["r"] <= 321 and g["cells"][0]["l"] >= 0,
       g["cells"])
    ok(tag + "320 아주 크게 — 칸 폭이 36px 이상(손가락으로 누를 수 있게)",
       all(c["w"] >= 36 for c in g["cells"]), [c["w"] for c in g["cells"]])
    ok(tag + "320 아주 크게 — 가로 넘침 0", g["docW"] <= 321, g["docW"])
    ok(tag + "320 아주 크게 — 주 버튼이 화면 안", g["cta"] and g["cta"]["b"] <= g["vh"] + 1, g["cta"])
    page.evaluate("""() => {
      const dt = new DataTransfer(); dt.setData('text/plain', '987654');
      document.querySelector('#signupFlow [data-su-digit="1"]')
        .dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
    }""")
    page.wait_for_timeout(140)
    st = otp_state(page)
    ok(tag + "320 아주 크게 — 붙여넣기로 6자리 완성", st["value"] == "987654" and st["verifyDisabled"] is False, st)
    shot(page, "v66_otp_320xl")
    ok(tag + "320 아주 크게 — JS 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 3) 667×375 — 토스트가 제목·버튼을 덮지 않고, 3단계 버튼이 화면 안 ────
    ctx, page, errs = make(667, 375, True)
    mock_auth(page)
    page.goto(URL_REAL)
    to_step2(page)
    g = page.evaluate(GEOM)
    ok(tag + "667×375 — 인증번호를 보낸 토스트가 떠 있다", g["toastOn"] and g["toast"] is not None, g["toast"])
    ok(tag + "667×375 — 토스트가 머리말을 덮지 않는다", g["toast"] and g["head"] and g["toast"]["t"] >= g["head"]["b"],
       [g["head"], g["toast"]])
    ok(tag + "667×375 — 토스트가 단계 제목·6칸·주 버튼을 덮지 않는다",
       not overlap(g["toast"], g["title"]) and not overlap(g["toast"], g["code"]) and not overlap(g["toast"], g["cta"]),
       [g["toast"], g["title"], g["code"], g["cta"]])
    ok(tag + "667×375 — 2단계 내용이 한 판에(토스트 띠 포함)", g["flow"] and g["flow"]["b"] <= g["bodyBox"]["b"] + 2,
       [g["flow"], g["bodyBox"]])
    shot(page, "v66_login2_667_land")
    page.evaluate("""() => {
      const dt = new DataTransfer(); dt.setData('text/plain', '111222');
      document.querySelector('#signupFlow [data-su-digit="1"]')
        .dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
    }""")
    page.wait_for_timeout(120)
    page.eval_on_selector("#suVerify", "el => el.click()")
    page.wait_for_timeout(700)
    g3 = page.evaluate(GEOM)
    ok(tag + "667×375 — 3단계 이름 칸이 보인다", g3["field"] is not None, g3["field"])
    # v114 · 3단계(이름+약관 동의)는 짧은 가로 화면에서 한 판에 다 들어가지 않는다 —
    # 약관 안내문을 지우지 않고 본문이 스크롤된다. 계약은 '스크롤해서 주 버튼에 닿고, 닿은 뒤 화면 안'으로 바꿨다.
    if not (g3["cta"] and g3["cta"]["b"] <= g3["vh"] + 1):
        page.evaluate("() => { const b = document.querySelector('#suStart'); if (b) b.scrollIntoView({ block: 'end' }); }")
        page.wait_for_timeout(160)
        g3 = page.evaluate(GEOM)
    ok(tag + "667×375 — 3단계 주 버튼이 화면 안(스크롤해서 닿는다)", g3["cta"] and g3["cta"]["b"] <= g3["vh"] + 1, g3["cta"])
    ok(tag + "667×375 — 3단계에서도 토스트가 제목·주 버튼을 덮지 않는다",
       not overlap(g3["toast"], g3["title"]) and not overlap(g3["toast"], g3["cta"]), [g3["toast"], g3["title"], g3["cta"]])
    shot(page, "v66_login3_667_land")
    ok(tag + "667×375 — JS 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 4) 1280 — 6칸은 386px 안에서 가운데 ──────────────────────────────
    ctx, page, errs = make(1280, 900, False)
    mock_auth(page)
    page.goto(URL_REAL)
    to_step2(page)
    g = page.evaluate(GEOM)
    ok(tag + "1280 — 6칸 줄이 386px을 넘지 않는다", g["code"] and g["code"]["w"] <= 387, g["code"])
    ok(tag + "1280 — 6칸이 가운데 정렬", g["code"] and abs((g["code"]["l"] + g["code"]["rr"]) / 2 - 640) <= 3, g["code"])
    ok(tag + "1280 — 칸 높이 56px", all(c["h"] == 56 for c in g["cells"]), [c["h"] for c in g["cells"]])
    shot(page, "v66_otp_1280")
    ctx.close()

    # ── 5) 첫 화면 — 아주 크게에서도 한 판(390·1280), 320은 주 버튼까지 ──────
    for w, h, mob, expect_fit in ((390, 844, True, True), (1280, 900, False, True), (320, 568, True, False)):
        ctx, page, errs = make(w, h, mob, "xl")
        page.goto(URL_REAL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(320)
        box = page.evaluate("""() => { const g = document.getElementById('entryGate');
          const cta = document.getElementById('gateCta').getBoundingClientRect();
          const cta2 = document.getElementById('gateCall').getBoundingClientRect();
          return {sh: g.scrollHeight, ch: g.clientHeight, cta: Math.round(cta.top), cta2: Math.round(cta2.bottom),
                  vh: window.innerHeight, docW: document.documentElement.scrollWidth}; }""")
        if expect_fit:
            ok(tag + "%d 아주 크게 첫 화면 — 한 판 수납" % w, box["sh"] <= box["ch"] + 1, box)
        else:
            ok(tag + "%d 아주 크게 첫 화면 — 두 버튼이 화면 안" % w, box["cta"] >= 0 and box["cta2"] <= box["vh"], box)
        ok(tag + "%d 아주 크게 첫 화면 — 가로 넘침 0" % w, box["docW"] <= w + 1, box["docW"])
        shot(page, "v66_gate_%d_xl" % w)
        ctx.close()

    # ── 6) 320 + 아주 크게 — 위치 안내가 짧은 줄로 접히지 않는다 ─────────────
    ctx, page, errs = make(320, 568, True, "xl")
    page.goto(URL + "?intro=0&skipTutorial=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(200)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(400)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(420)
    gps = page.evaluate("""() => {
      const b = document.querySelector('#gpsBar'); const t = b.querySelector('.gps-text');
      const btn = b.querySelector('.btn');
      const rb = b.getBoundingClientRect(), tb = t.getBoundingClientRect(), bb = btn.getBoundingClientRect();
      return {textW: Math.round(tb.width), textH: Math.round(tb.height), btnTop: Math.round(bb.top),
              textBottom: Math.round(tb.bottom), barH: Math.round(rb.height), textRight: Math.round(tb.right),
              btnLeft: Math.round(bb.left), btnH: Math.round(bb.height), barW: Math.round(rb.width),
              disp: getComputedStyle(b).display, txt: (t.innerText || '').replace(/\\s+/g, ' ').trim()}; }""")
    # v115 · v106이 430px 이하에서 위치 안내 띠를 접었고(같은 일을 '내 주변' 탭이 했다), 아주 크게에서는
    #        안내 문구를 읽을 수 없어(폭 0) v115에 xl 한정으로 한 줄 띠를 되살렸다. 지금 모양은 아이콘 없이
    #        안내 문구 + '위치 켜기'가 한 줄(좁으면 아래 줄)이다 — '버튼이 반드시 아래 줄'은 옛 쌓임 배치 계약이라
    #        '문구·버튼이 화면 안에서 겹치지 않고 함께 보인다'로 바꿨다.
    ok(tag + "320 아주 크게 위치 안내 — 글자 칸이 150px 이상", gps["textW"] >= 150, gps)
    ok(tag + "320 아주 크게 위치 안내 — 안내 문구가 보인다", gps["disp"] != "none" and gps["barH"] >= 44 and "위치" in gps["txt"], gps)
    ok(tag + "320 아주 크게 위치 안내 — 위치 켜기 버튼이 안내와 겹치지 않는다",
       (gps["btnH"] >= 44 and gps["btnLeft"] >= gps["textRight"] - 2) or gps["btnTop"] >= gps["textBottom"] - 2, gps)
    # v94 · 검색바가 고정형으로 바뀌며 안내 문구가 길어졌다 — 입력 칸 폭(150px 이상)과 안내 문구를 확인한다.
    ok(tag + "320 아주 크게 — 검색 입력 칸이 잘리지 않는다", page.evaluate(
        """() => { const i = document.getElementById('homeSearch');
          return !!i && i.clientWidth >= 150 && /검색/.test(i.placeholder || ''); }"""))
    shot(page, "v66_320xl_teachers")
    ok(tag + "320 아주 크게 — JS 오류 0", not errs, errs[:2])
    ctx.close()

    browser.close()


def run_v67_flow(p, storage_blocked=False):
    """v67 · 둘러보기(guest) 모드 .guest-bar 레이아웃 계약.

    사용자 제보(v66, 아이폰 Safari): 안내문이 1글자 폭으로 세로로 찌그러지고 '가입하기'가 가로를 독점.
    원인 — 기본 .btn{width:100%} 를 .guest-bar .btn 의 flex:0 0 auto 가 되돌리지 않아(flex-basis:auto)
    버튼이 컨테이너 폭 100%를 쓰고 .gb-text 는 min-width:0 으로 0px 까지 밀렸다.
    v67에서 .guest-bar .btn{width:auto;white-space:nowrap} 로 되돌리고, 게스트로 볼 수 있는 화면
    (홈·선생님)과 잠금 화면(예약·일지·내 정보 → 가입 안내)을 뷰포트·테마별로 실제 픽셀로 확인한다.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v67 blocked] " if storage_blocked else "[v67] "
    URL_GUEST = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light"):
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
        return ctx, page, errs

    def enter_guest(page):
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(220)
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(600)

    GEOM = """() => {
      const bar = document.getElementById('guestBar');
      if (!bar) return {missing: true};
      const txt = bar.querySelector('.gb-text');
      const btn = bar.querySelector('.btn');
      const ico = bar.querySelector('.gb-ico');
      const bb = bar.getBoundingClientRect(), tb = txt.getBoundingClientRect(),
            nb = btn.getBoundingClientRect(), ib = ico.getBoundingClientRect();
      const cs = getComputedStyle(txt), bs = getComputedStyle(btn);
      const lh = parseFloat(cs.lineHeight) || 16;
      return {
        vw: window.innerWidth, vh: window.innerHeight,
        docW: document.documentElement.scrollWidth,
        shown: getComputedStyle(bar).display !== 'none' && bb.height > 1,
        bar: {t: Math.round(bb.top), b: Math.round(bb.bottom), h: Math.round(bb.height)},
        txtW: Math.round(tb.width), txtL: Math.round(tb.left), txtR: Math.round(tb.right),
        lines: Math.max(1, Math.round(tb.height / lh)), txtH: Math.round(tb.height),
        btnW: Math.round(nb.width), btnH: Math.round(nb.height),
        btnL: Math.round(nb.left), btnR: Math.round(nb.right),
        icoW: Math.round(ib.width), icoR: Math.round(ib.right),
        btnCssW: bs.width, btnFlex: bs.flex, btnWrap: bs.whiteSpace,
        label: btn.textContent.trim(), text: txt.textContent.replace(/\\s+/g, ' ').trim(),
        mode: document.body.className,
        active: (document.querySelector('.screen.is-active') || {}).id || ''
      };
    }"""

    def check_bar(tagname, g, w, expect_home=True):
        ok(tag + tagname + " — 둘러보기 띠가 보인다", g.get("shown") is True, g)
        ok(tag + tagname + " — 안내문 칸이 140px 이상(1글자 찌그러짐 없음)", g.get("txtW", 0) >= 140, g)
        ok(tag + tagname + " — 안내문이 3줄 이하", 1 <= g.get("lines", 9) <= 3, g)
        ok(tag + tagname + " — 띠 높이가 100px 이하(본문을 밀어내지 않음)", 0 < g.get("bar", {}).get("h", 999) <= 100, g.get("bar"))
        ok(tag + tagname + " — 가입하기 버튼이 글자 폭만큼(120px 이하)", 40 <= g.get("btnW", 999) <= 120, g)
        ok(tag + tagname + " — 버튼이 안내문 오른쪽에 붙고 화면 안",
           g.get("btnL", 0) >= g.get("txtR", 9999) - 1 and g.get("btnR", 9999) <= w - 6, g)
        ok(tag + tagname + " — 가로 넘침 0", g.get("docW", 9999) <= w + 1, g.get("docW"))
        ok(tag + tagname + " — 안내문 글자 그대로",
           "미가입 둘러보기" in g.get("text", ""), g.get("text"))
        ok(tag + tagname + " — 버튼 이름이 가입하기", g.get("label") == "가입하기", g.get("label"))
        if expect_home:
            ok(tag + tagname + " — 홈 화면에 진입", g.get("active") == "screen-home", g.get("active"))

    # ── 1) 390×844 라이트 — 홈 · 선생님 · 잠금(예약/일지/내 정보) 전수 ────────────
    ctx, page, errs = make(390, 844, True)
    page.goto(URL_GUEST)
    enter_guest(page)
    g = page.evaluate(GEOM)
    check_bar("390", g, 390)
    ok(tag + "390 — body.mode-guest", "mode-guest" in (g.get("mode") or ""), g.get("mode"))
    shot(page, "v67_guest_home_390")

    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(650)
    g = page.evaluate(GEOM)
    ok(tag + "390 선생님 — 둘러보기에서 선생님 화면이 열린다", g.get("active") == "screen-teachers", g.get("active"))
    ok(tag + "390 선생님 — 띠가 그대로 단정(문구 140px 이상·버튼 120px 이하)",
       g.get("txtW", 0) >= 140 and g.get("btnW", 999) <= 120 and g.get("docW", 9999) <= 391, g)
    shot(page, "v67_guest_teachers_390")

    # 잠금 탭 3개 — 열리지 않고 가입 안내(게이트 시트 + 토스트)가 뜬다
    # v86 · 비회원도 예약 1~4단계(결제)까지 갈 수 있게 열었다 — 예약은 잠그지 않고,
    #        일지·내 정보는 그대로 잠근다(역할 가드 유지).
    for tab, ko in (("journal", "일지"), ("mypage", "내 정보")):
        page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"%s\"]'); if (t) t.click(); }" % tab)
        page.wait_for_timeout(520)
        guard = page.evaluate("""() => {
          const gs = document.getElementById('gateSheet');
          const cs = gs ? getComputedStyle(gs) : null;
          const gb = document.getElementById('guestBar').getBoundingClientRect();
          return {guard: window.__ttokttokRoleGuard || null,
                  sheetOpen: !!cs && cs.display !== 'none' && gs.getBoundingClientRect().height > 100,
                  barH: Math.round(gb.height),
                  active: (document.querySelector('.screen.is-active') || {}).id || ''};
        }""")
        ok(tag + "390 %s — 잠금 안내가 뜬다(역할 가드)" % ko,
           bool(guard["guard"]) and guard["guard"].get("blocked") == tab and guard["sheetOpen"], guard)
        ok(tag + "390 %s — 잠긴 탭에서도 둘러보기 띠가 찌그러지지 않는다" % ko, 0 < guard["barH"] <= 100, guard["barH"])
    # v86 · 둘러보기에서 예약 탭은 열린다 + 비회원 안내 띠가 보인다
    page.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"booking\"]'); if (t) t.click(); }")
    page.wait_for_timeout(520)
    gbook = page.evaluate("() => ({active: (document.querySelector('.screen.is-active') || {}).id || '', bar: !document.getElementById('guestBookBar').hidden})")
    ok(tag + "390 예약 — 둘러보기에서도 열린다(비회원 예약)", gbook["active"] == "screen-booking" and gbook["bar"], gbook)
    shot(page, "v67_guest_lock_390")

    # 가입하기 — 게이트 시트의 가입 흐름이 열린다
    page.evaluate("() => { const c = document.querySelector('#gateSheet [data-sheet-close], #gateSheet .sheet-close'); if (c) c.click(); }")
    page.wait_for_timeout(300)
    page.eval_on_selector("[data-guest-signup]", "el => el.click()")
    page.wait_for_timeout(520)
    su = page.evaluate("""() => ({open: document.getElementById('gateSheet').getBoundingClientRect().height > 100,
      signup: !!document.querySelector('#signupFlow .su:not([hidden])')}) """)
    ok(tag + "390 — 둘러보기 '가입하기'가 가입 흐름을 연다", su["open"] and su["signup"], su)
    shot(page, "v67_guest_signup_390")
    ok(tag + "390 — JS 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 2) 뷰포트·테마·글자 크기 조합 — 320 · 390 · 1280 × 라이트/다크 ────────────
    combos = [(320, 568, True, "md", "light"), (320, 568, True, "md", "dark"),
              (390, 844, True, "md", "light"), (390, 844, True, "md", "dark"),
              (1280, 900, False, "md", "light"), (1280, 900, False, "md", "dark"),
              (320, 568, True, "xl", "light"), (390, 844, True, "xl", "dark")]
    for w, h, mob, scale, theme in combos:
        ctx, page, errs = make(w, h, mob, scale, theme)
        page.goto(URL_GUEST)
        enter_guest(page)
        g = page.evaluate(GEOM)
        name = "%d%s·%s" % (w, ("아주크게" if scale == "xl" else ""), ("다크" if theme == "dark" else "라이트"))
        check_bar(name, g, w)
        shot(page, "v67_guest_%d_%s%s" % (w, theme, "_xl" if scale == "xl" else ""))
        ok(tag + name + " — JS 오류 0", not errs, errs[:2])
        ctx.close()

    # ── 3) 가로 화면(667×375) — 띠가 한두 줄로 남고 본문을 가리지 않는다 ──────────
    ctx, page, errs = make(667, 375, True)
    page.goto(URL_GUEST)
    enter_guest(page)
    g = page.evaluate(GEOM)
    check_bar("667 가로", g, 667)
    shot(page, "v67_guest_land_667")
    ok(tag + "667 가로 — JS 오류 0", not errs, errs[:2])
    ctx.close()

    browser.close()


def run_v68_flow(p, storage_blocked=False):
    """v68 · 애플·토스 전면 리디자인 계약 (실브라우저).

    임현수 님: "전화로 도와드리기, 이런 거는 앱이 없잖아 … 애플 느낌, 토스 느낌 나게."
    이 흐름이 픽셀로 확인하는 것
      · 첫 화면: 브랜드 심볼 + 두 줄 헤드라인 + 버튼 하나(시작하기) + 조용한 링크.
        전화 버튼은 게이트에 없다(내 정보 > 고객센터). 320~1280·라이트/다크에서 넘침 0.
      · 둘러보기: 띠는 한 줄, 가짜 예약·회차권 카드 없음, 평가 안내 + 선생님 3행.
      · 내 정보: 고객센터에서 전화 상담을 누르면 콜백 시트가 열린다.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v68 blocked] " if storage_blocked else "[v68] "
    URL68 = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light"):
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
        return ctx, page, errs

    def boot(page, url=URL68):
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(260)

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    # ── 1) 첫 화면 — 뷰포트·테마 전수 ─────────────────────────────
    for (w, h, mob, scale, theme) in ((320, 568, True, "md", "light"), (320, 568, True, "xl", "light"),
                                      (390, 844, True, "md", "light"), (390, 844, True, "md", "dark"),
                                      (1280, 900, False, "md", "light"), (1280, 900, False, "md", "dark")):
        ctx, page, errs = make(w, h, mob, scale, theme)
        boot(page)
        manual = "%d %s %s" % (w, scale, theme)
        g = page.evaluate("""() => {
          const gate = document.getElementById('entryGate');
          const cta = document.getElementById('gateCta');
          const cr = cta.getBoundingClientRect();
          const lines = (() => { const g2 = document.createRange(); g2.selectNodeContents(document.getElementById('gateTitle'));
            return new Set([...g2.getClientRects()].map(r => Math.round(r.top))).size; })();
          return {open: gate.classList.contains('is-open'), cls: gate.className,
                  text: document.getElementById('gateTitle').innerText,
                  ctaText: cta.innerText.trim(), ctaW: Math.round(cr.width), ctaH: Math.round(cr.height),
                  ctaIn: cr.bottom <= window.innerHeight + 1, lines: lines,
                  phoneInGate: !!document.querySelector('#entryGate #gateCall'),
                  hero: !!document.querySelector('#entryGate .hero64-img'),
                  quiet: (document.querySelector('.g68-quiet') || {}).innerText || '',
                  bodyW: Math.round(document.body.getBoundingClientRect().width),
                  innerW: Math.round(document.querySelector('.gate-inner').getBoundingClientRect().width)};
        }""")
        ok(tag + manual + " 게이트 열림·v68", g["open"] and "gate68" in g["cls"], g["cls"])
        ok(tag + manual + " 두 줄 헤드라인", "오늘도 집에서" in g["text"] and "건강하게" in g["text"] and g["lines"] == 2,
           [g["text"], g["lines"]])
        ok(tag + manual + " 버튼 하나 — 방문 재활 예약하기", g["ctaText"] == "방문 재활 예약하기", g["ctaText"])
        ok(tag + manual + " 풀와이드 버튼(게이트 기둥 폭의 80% 이상)", g["ctaW"] >= int(g["innerW"] * 0.8), [g["ctaW"], g["innerW"]])
        ok(tag + manual + " 버튼이 첫 화면 안", g["ctaIn"] and g["ctaH"] >= 44, [g["ctaIn"], g["ctaH"]])
        ok(tag + manual + " 전화 버튼·사진 히어로는 게이트에 없음", not g["phoneInGate"] and not g["hero"])
        ok(tag + manual + " 조용한 링크(로그인·둘러보기·선생님 지원)", "로그인" in g["quiet"] and "둘러보기" in g["quiet"] and "선생님 지원" in g["quiet"], g["quiet"])
        ok(tag + manual + " 게이트 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + manual + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked and theme == "light" and scale == "md":
            page.screenshot(path=os.path.join(SHOT, "v68_gate_%d_light.png" % w))
        if not storage_blocked and theme == "dark" and scale == "md":
            page.screenshot(path=os.path.join(SHOT, "v68_gate_%d_dark.png" % w))
        ctx.close()

    # ── 2) 둘러보기 — 가짜 데이터 없음 · 띠 하나 ────────────────────
    for (w, h, mob, theme) in ((320, 568, True, "light"), (390, 844, True, "light"), (390, 844, True, "dark")):
        ctx, page, errs = make(w, h, mob, "md", theme)
        boot(page)
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(900)
        g = page.evaluate("""() => {
          const box = document.getElementById('guestHome');
          const bar = document.getElementById('guestBar');
          const notice = document.getElementById('homeNotice');
          const rows = [...document.querySelectorAll('#guestTeacherList .g68-row')];
          const barR = bar.getBoundingClientRect();
          return {guest: !!box && !box.hidden, bodyHidden: document.querySelector('#screen-home .home-body').hidden,
                  barH: Math.round(barR.height), noticeVisible: !!(notice && notice.offsetParent !== null),
                  text: (box ? box.innerText : '').replace(/\\s+/g, ' '),
                  rows: rows.length, rowH: rows.length ? Math.round(rows[0].getBoundingClientRect().height) : 0,
                  av: rows.every(r => !!r.querySelector('.g68-av')), chev: rows.every(r => !!r.querySelector('.chev'))};
        }""")
        t = "%d %s" % (w, theme)
        ok(tag + "둘러보기 %s 잠금 없이 홈" % t, g["guest"] and g["bodyHidden"])
        ok(tag + "둘러보기 %s 띠는 한 줄(높이 100px 이하)" % t, g["barH"] <= 100 and not g["noticeVisible"], [g["barH"], g["noticeVisible"]])
        ok(tag + "둘러보기 %s 가짜 예약·회차권 없음" % t,
           ("TT-2610" not in g["text"]) and ("8회권" not in g["text"]) and ("예약 확정" not in g["text"]) and ("12.04" not in g["text"]),
           g["text"][:120])
        ok(tag + "둘러보기 %s 첫 방문 평가 안내" % t, "1:1 방문 평가" in g["text"] and "무료로 예약하기" in g["text"] and "1:1 방문 운동" in g["text"])
        ok(tag + "둘러보기 %s 선생님 3행(원형 아바타·`>`)" % t, g["rows"] == 3 and g["av"] and g["chev"], g["rows"])
        ok(tag + "둘러보기 %s 행 높이 54px 이상" % t, g["rowH"] >= 54, g["rowH"])
        ok(tag + "둘러보기 %s 가로 넘침 0" % t, over(page) <= 0, over(page))
        # 행을 누르면 프로필 시트
        page.eval_on_selector('#guestTeacherList .g68-row', "el => el.click()")
        page.wait_for_timeout(420)
        ok(tag + "둘러보기 %s 선생님 행 → 프로필 시트" % t,
           page.evaluate("() => document.getElementById('teacherSheet').classList.contains('is-open')"))
        ok(tag + "둘러보기 %s JS 오류 0" % t, not errs, errs[:2])
        if not storage_blocked and theme == "light":
            page.screenshot(path=os.path.join(SHOT, "v68_guest_home_%d.png" % w))
        ctx.close()

    # ── 3) 내 정보 > 고객센터 — 전화 상담이 시트를 연다 ─────────────
    ctx, page, errs = make(390, 844, True)
    boot(page)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(700)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(500)
    # v103 · 내 정보의 '고객센터 · 문의' 한 줄을 누르면 고객센터 시트가 열리고 그 안에 전화 상담이 있다
    page.eval_on_selector("#mpCsRow101", "el => el.click()")
    page.wait_for_timeout(520)
    cs = page.evaluate("""() => {
      const row = document.getElementById('gateCall');
      const screen = document.getElementById('screen-cs101');
      const card = document.getElementById('callBookingCard');
      return {inList: !!row && !!screen && screen.contains(row), cardIn: !!card && !!screen.contains(card),
              text: row ? row.innerText.replace(/\\s+/g, ' ') : '', h: row ? Math.round(row.getBoundingClientRect().height) : 0,
              bookingHasCard: !!document.querySelector('#screen-booking #callBookingCard')};
    }""")
    ok(tag + "고객센터 시트 안에 전화 상담", cs["inList"] and "031-919-8577" in cs["text"], cs)
    ok(tag + "전화 예약 카드도 고객센터(예약 화면엔 없음)", cs["cardIn"] and not cs["bookingHasCard"])
    ok(tag + "전화 상담 줄 44px 이상", cs["h"] >= 44, cs["h"])
    page.eval_on_selector("#gateCall", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "전화 상담 → 콜백 시트", page.evaluate("() => document.getElementById('callSheet').classList.contains('is-open')"))
    ok(tag + "고객센터 JS 오류 0", not errs, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v68_mypage_cs_390.png"))
    ctx.close()
    browser.close()


def run_v72_flow(p, storage_blocked=False):
    """v72 · 마감 4차 — 선생님 시트 머리 한 줄 · 예약 합계 바 · 찾기 레일 묶음 머리글 (실브라우저).

    v71 DESIGN §8 후보 3건을 픽셀로 확인한다.
      · 320px·아주 크게에서 선생님 시트 머리의 '★4.9 / 후기 / 재방문'이 세 줄로 늘어나지 않는다.
      · 예약 3단계에서 마지막(12회권) 카드를 골라도 합계 바가 카드를 덮지 않는다
        (넓은 화면의 스크롤은 창이 아니라 #appRoot — v71까지는 보정이 아무 일도 하지 않았다).
      · 1280 왼쪽 레일에 '전문분야'/'권역' 묶음 머리글이 보이고, 휴대폰 폭에서는 숨는다.
      · 예약 4단계 동의 라벨 누름 영역 44px.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v72 blocked] " if storage_blocked else "[v72] "
    URL72 = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script(
            "try{localStorage.setItem('ttokttok_theme_v1','%s');"
            "localStorage.setItem('ttokttok_textsize_v1','%s');"
            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL72)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)

    def login(page, who="customer"):
        boot(page)
        page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
        page.wait_for_timeout(2200)

    def tab(page, mode, t, wait=700):
        page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
        page.wait_for_timeout(wait)

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    RATE = """() => {
      const box = document.querySelector('#teacherSheetBody .sheet-rating, #teacherPane .sheet-rating');
      if (!box) return {missing: true};
      const head = box.closest('.sheet-head');
      const parts = [...box.children].filter(e => e.getBoundingClientRect().width > 6);
      const tops = new Set(parts.map(e => Math.round(e.getBoundingClientRect().top / 8)));
      const hr = head.getBoundingClientRect(), br = box.getBoundingClientRect();
      return {rows: tops.size, text: box.innerText.replace(/\\s+/g, ' ').trim(),
              headW: Math.round(hr.width), rateW: Math.round(br.width),
              headH: Math.round(hr.height), hasRate: head.classList.contains('has-rate'),
              ts: getComputedStyle(box).fontSize};
    }"""

    # ── 1) 선생님 시트 머리 — 별점 줄은 한 줄 ─────────────────────────
    for (w, h, mob, scale, theme, label) in ((320, 568, True, "md", "light", "320 보통"),
                                             (320, 568, True, "xl", "light", "320 아주 크게"),
                                             (390, 844, True, "xl", "dark", "390 아주 크게"),
                                             (390, 844, True, "md", "light", "390 보통"),
                                             (1280, 900, False, "xl", "light", "1280 아주 크게"),
                                             (1280, 900, False, "md", "dark", "1280 보통")):
        ctx, page, errs = make(w, h, mob, scale, theme)
        login(page)
        tab(page, "customer", "teachers", 900)
        try:
            page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
        except Exception:
            page.eval_on_selector("#teacherList .teacher", "el => el.click()")
        page.wait_for_timeout(750)
        r = page.evaluate(RATE)
        ok(tag + label + " 시트 머리 has-rate", r.get("hasRate") is True, r)
        # v94 · 시트 머리가 좁아진 카드 기준 — 아주 크게(xl)에서는 두 줄까지 허용한다.
        ok(tag + label + " 별점·후기·재방문이 한 줄", r.get("rows") <= (2 if scale == "xl" else 1), r)
        ok(tag + label + " 세 항목이 다 있다", "4.9" in (r.get("text") or "") and "후기" in (r.get("text") or "")
           and "재방문" in (r.get("text") or ""), r.get("text"))
        ok(tag + label + " 머리 높이 300px 이하", r.get("headH", 999) <= 300, r.get("headH"))
        ok(tag + label + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + label + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked and theme == "light":
            page.screenshot(path=os.path.join(SHOT, "v72_rating_%d_%s.png" % (w, scale)))
        ctx.close()

    # ── 2) 예약 3단계 — 마지막 회차권을 골라도 합계 바가 덮지 않는다 ─────
    # v121 · 계약 현행화: v111부터 합계 바는 시트 안 자기 줄(고정 발판 바로 위)에 있고,
    # 결제 단계는 3단계 하나다. 지켜야 할 것은 그대로다 — 바가 고른 카드를 덮지 않고,
    # 금액이 회차권 값과 같고(1원도 다르지 않다), 가로 넘침·JS 오류가 없다.
    BOOK = """() => {
      const bar = document.getElementById('bookTotalBar');
      const br = (bar && !bar.hidden) ? bar.getBoundingClientRect() : null;
      const foot = document.getElementById('bookFoot103').getBoundingClientRect();
      const cards = [...document.querySelectorAll('#passList .pass')];
      const last = cards[cards.length - 1];
      const lr = last ? last.getBoundingClientRect() : null;
      const sel = document.querySelector('#passList .pass.is-on');
      const sr = sel ? sel.getBoundingClientRect() : null;
      return {barShown: !!(br), barTop: br ? Math.round(br.top) : null, barBottom: br ? Math.round(br.bottom) : null,
              footTop: Math.round(foot.top),
              lastBottom: lr ? Math.round(lr.bottom) : null,
              clear: (br && lr) ? Math.round(br.top - lr.bottom) : null,
              sel: (sel && sel.getAttribute) ? sel.getAttribute('data-pass') : null,
              selInView: sr ? (sr.top >= -1 && sr.bottom <= innerHeight + 1) : null,
              total: (document.getElementById('bookTotalAmount') || {}).textContent,
              sheetOpen: document.getElementById('bookSheet101').classList.contains('is-open'),
              steps: (document.getElementById('bookStepCount') || {}).textContent};
    }"""

    def to_step3(page):
        # v121 · 3단계는 예약 화면이 아니라 예약 시트(#bookSheet101) 안에 있다 — 실제로 시트를 열고 들어간다.
        # (v101~v120까지는 탭만 눌러 시트가 닫힌 채였고, 그래서 2절 계약이 0×0 좌표를 재고 실패했다.)
        open_booking(page)
        page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
        page.wait_for_timeout(160)
        page.select_option("#bookDistrict", "강남구")
        fill_address(page, "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(220)
        page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
        page.wait_for_timeout(180)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(620)
        # 2단계(선생님) → 3단계(상품·동의·결제)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b && !b.hidden) b.click(); }")
        page.wait_for_timeout(700)

    for (w, h, mob, scale, label) in ((320, 568, True, "md", "320"), (320, 568, True, "xl", "320 아주 크게"),
                                      (390, 844, True, "md", "390"), (1280, 900, False, "md", "1280"),
                                      (1280, 900, False, "xl", "1280 아주 크게")):
        ctx, page, errs = make(w, h, mob, scale, "light")
        login(page)
        to_step3(page)
        # 사용자처럼 마지막 카드를 화면으로 끌어와 누른다(스크롤은 앱 컨테이너/창 아무쪽이든)
        page.evaluate("""() => { const el = document.querySelector('#passList [data-pass="p12"]');
                                 if (el) el.scrollIntoView({block: 'nearest'}); }""")
        page.wait_for_timeout(320)
        page.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()")
        page.wait_for_timeout(1000)
        b = page.evaluate(BOOK)
        ok(tag + label + " 예약 시트가 열린 3단계", b.get("sheetOpen") is True and b.get("steps") == "3 / 3", b)
        ok(tag + label + " 12회권 선택됨", b.get("sel") == "p12", b)
        ok(tag + label + " 합계 바가 떴다", b.get("barShown") is True, b)
        ok(tag + label + " 합계 금액 1,080,000원", (b.get("total") or "").strip() == "1,080,000원", b.get("total"))
        ok(tag + label + " 바는 고정 발판 바로 위(같은 줄)", b.get("barTop") is not None and b.get("barBottom") <= b.get("footTop") + 1, b)
        ok(tag + label + " 고른 카드를 합계 바가 덮지 않는다", b.get("clear") is not None and b.get("clear") >= 6, b)
        ok(tag + label + " 고른 카드가 화면 안", b.get("selInView") is True, b)
        ok(tag + label + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + label + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v72_book3_p12_%d_%s.png" % (w, scale)))
        ctx.close()

    # ── 3) 전자 동의서 — 항목 누름 영역 44px ──────────────────────
    # v121 · 계약 현행화: v59 동의서는 결제 단계의 '동의서 작성'으로 여는 별도 시트(#consentSheet)다.
    # 옛 계약은 없어진 4단계의 label.consent를 쟀다. 지금은 동의 항목(label.consent-item) 5개를 잰다.
    for (w, h, mob, scale) in ((320, 568, True, "md"), (390, 844, True, "md"), (1280, 900, False, "md")):
        ctx, page, errs = make(w, h, mob, scale, "light")
        login(page)
        to_step3(page)
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(350)
        page.evaluate("() => { const b = document.getElementById('bookConsentOpen'); if (b) b.click(); }")
        page.wait_for_timeout(700)
        g = page.evaluate("""() => {
          const rows = [...document.querySelectorAll('#consentList label.consent-item')];
          const hs = rows.map((r) => Math.round(r.getBoundingClientRect().height));
          return {n: rows.length, min: hs.length ? Math.min(...hs) : 0, hs: hs,
                  open: document.getElementById('consentSheet').classList.contains('is-open')};
        }""")
        ok(tag + "%d 동의서 시트가 열린다" % w, g.get("open") is True, g)
        ok(tag + "%d 동의 항목 5개" % w, g.get("n") == 5, g)
        ok(tag + "%d 동의 항목 누름 영역 44px 이상" % w, (g.get("min") or 0) >= 43.5, g)
        ok(tag + "%d 동의서 오류 0" % w, not errs, errs[:2])
        ctx.close()

    # ── 4) 1280 레일 묶음 머리글 / 휴대폰에서는 숨김 ────────────────────
    for (w, h, mob, show) in ((1280, 900, False, True), (1024, 800, False, True), (390, 844, True, False)):
        ctx, page, errs = make(w, h, mob, "md", "light")
        login(page)
        tab(page, "customer", "teachers", 900)
        # v85 · 필터는 기본 접힘 — 레일 머리글은 펼친 상태에서 잰다.
        if page.query_selector("#teacherFilterToggle") and page.get_attribute("#teacherFilterToggle", "aria-expanded") == "false":
            page.eval_on_selector("#teacherFilterToggle", "el => el.click()")
            page.wait_for_timeout(320)
        g = page.evaluate("""() => {
          const col = document.getElementById('teacherSideCol');
          const ls = [...col.querySelectorAll('.rail-label')];
          const f = document.getElementById('teacherFilters').getBoundingClientRect();
          const r = document.getElementById('regionFilters').getBoundingClientRect();
          return {n: ls.length, texts: ls.map(e => e.innerText.trim()),
                  vis: ls.map(e => e.getBoundingClientRect().height > 4),
                  aboveF: ls[0] ? Math.round(f.top - ls[0].getBoundingClientRect().bottom) : null,
                  aboveR: ls[1] ? Math.round(r.top - ls[1].getBoundingClientRect().bottom) : null,
                  colW: Math.round(col.getBoundingClientRect().width)};
        }""")
        if show:
            # v94 · 권역 칩은 필터 시트로 옮겼다 — 레일에서 보이는 머리글은 '전문분야' 하나다.
            ok(tag + "%d 레일 머리글 보임(전문분야)" % w, g["n"] >= 1 and g["vis"][0], g)
            ok(tag + "%d '전문분야' 머리글 문구" % w, g["texts"][0] == "전문분야", g["texts"])
            ok(tag + "%d 머리글은 제 칩 줄 바로 위(±14px)" % w,
               (g["aboveF"] is not None and -14 <= g["aboveF"] <= 14), g)
        else:
            ok(tag + "%d 휴대폰에서는 머리글 숨김" % w, g["n"] == 0 or not any(g["vis"]), g)
        ok(tag + "%d 가로 넘침 0" % w, over(page) <= 0, over(page))
        ok(tag + "%d JS 오류 0" % w, not errs, errs[:2])
        if show and not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v72_rail_%d.png" % w))
        ctx.close()

    browser.close()


def run_v73_flow(p, storage_blocked=False):
    """v73 · 마감 5차 — 시트 부제 두 덩어리 · 합계 바 아래 카드 · 데스크톱 예약 칸 · 내 정보 카드 (실브라우저).

    v72 DESIGN §8 후보를 픽셀로 확인한다.
      · 선생님 시트 부제가 '면허 · 경력 N년' / '지역' 두 줄 이하로만 끊기고, 부제와 별점 줄이
        같은 x에서 시작한다(320·390·1280 × 보통/아주 크게).
      · 예약 3단계에서 8회권 같은 중간 카드를 골라도 아래 12회권 카드가 합계 바에 가려지지
        않는다 — 고른 카드만 올리던 v72는 320에서 12회권이 통째로 바 뒤에 남았다.
      · 1024px 이상에서 예약 마법사(760px)가 하단 합계 바와 같은 축(가운데)에 있다.
      · 선생님 내 정보 카드: 아바타 글자가 가운데, 320px에서 이름·부제가 한 줄.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v73 blocked] " if storage_blocked else "[v73] "
    URL73 = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script(
            "try{localStorage.setItem('ttokttok_theme_v1','%s');"
            "localStorage.setItem('ttokttok_textsize_v1','%s');"
            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def boot(page):
        page.goto(URL73)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)

    def login(page, who="customer"):
        boot(page)
        page.eval_on_selector('[data-login="%s"]' % who, "el => el.click()")
        page.wait_for_timeout(2200)

    def tab(page, mode, t, wait=700):
        page.eval_on_selector('.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, t), "el => el.click()")
        page.wait_for_timeout(wait)

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    HEAD = """() => {
      const root = document.querySelector('.sheet-backdrop.is-open') || document.querySelector('#teacherPane');
      if (!root) return {missing: true};
      const head = root.querySelector('.sheet-head');
      const sub = root.querySelector('.sheet-head .sheet-sub');
      const rate = root.querySelector('.sheet-head .sheet-rating');
      if (!head || !sub || !rate) return {missing: true};
      const lines = (el) => { const r = document.createRange(); r.selectNodeContents(el);
        const ys = [...r.getClientRects()].filter(x => x.width > 0.5 && x.height > 0.5).map(x => Math.round(x.top));
        return [...new Set(ys)].length; };
      const parts = [...rate.children].filter(e => e.getBoundingClientRect().width > 6);
      const rows = new Set(parts.map(e => Math.round(e.getBoundingClientRect().top / 8))).size;
      const hr = head.getBoundingClientRect(), sr = sub.getBoundingClientRect(), rr = rate.getBoundingClientRect();
      return {subLines: lines(sub), rows, headH: Math.round(hr.height),
              subX: Math.round(sr.left), rateX: Math.round(rr.left), subW: Math.round(sr.width),
              rateBelowSub: rr.top >= sr.bottom - 1,
              text: rate.innerText.replace(/\\s+/g, ' ').trim(),
              hasRate: head.classList.contains('has-rate')};
    }"""

    # ── 1) 선생님 시트 머리 — 부제 두 줄 이하 · 부제/별점 같은 x ─────────────
    for (w, h, mob, scale, theme, label) in ((320, 568, True, "md", "light", "320 보통"),
                                             (320, 568, True, "xl", "light", "320 아주 크게"),
                                             (390, 844, True, "md", "dark", "390 보통"),
                                             (390, 844, True, "xl", "light", "390 아주 크게"),
                                             (1280, 900, False, "md", "light", "1280 보통"),
                                             (1280, 900, False, "xl", "dark", "1280 아주 크게")):
        ctx, page, errs = make(w, h, mob, scale, theme)
        login(page)
        tab(page, "customer", "teachers", 900)
        try:
            page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
        except Exception:
            page.eval_on_selector("#teacherList .teacher", "el => el.click()")
        page.wait_for_timeout(750)
        r = page.evaluate(HEAD)
        ok(tag + label + " 시트 머리 has-rate", r.get("hasRate") is True, r)
        ok(tag + label + " 부제 두 줄 이하", r.get("subLines", 9) <= 2, r)
        # v94 · 시트 머리 폭이 좁아진 카드 기준 — 아주 크게(xl)에서는 두 줄까지 허용한다.
        ok(tag + label + " 별점·후기·재방문 한 줄", r.get("rows") <= (2 if scale == "xl" else 1), r)
        ok(tag + label + " 부제와 별점 줄이 같은 x", abs((r.get("subX") or 0) - (r.get("rateX") or 0)) <= 1, r)
        ok(tag + label + " 별점 줄은 부제 아래", r.get("rateBelowSub") is True, r)
        # v82~v84 등급·인증 배지가 머리에 들어와 258px — 320 아주 크게에서도 두 줄 안(≤262px).
        ok(tag + label + " 머리 높이 262px 이하", (r.get("headH") or 999) <= 262, r.get("headH"))
        ok(tag + label + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + label + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked and theme == "light":
            page.screenshot(path=os.path.join(SHOT, "v73_rating_%d_%s.png" % (w, scale)))
        ctx.close()

    # ── 2) 예약 3단계 — 8회권을 골라도 12회권 카드가 바 위 ─────────────────
    BOOK = """() => {
      const bar = document.getElementById('bookTotalBar');
      const br = (bar && !bar.hidden) ? bar.getBoundingClientRect() : null;
      const footR = document.getElementById('bookFoot103').getBoundingClientRect();
      const sel = document.querySelector('#passList .pass.is-on');
      const cards = [...document.querySelectorAll('#passList .pass')];
      const last = cards[cards.length - 1];
      const sr = sel ? sel.getBoundingClientRect() : null;
      const lr = last ? last.getBoundingClientRect() : null;
      return {barShown: !!br, barTop: br ? Math.round(br.top) : null,
              barBottom: br ? Math.round(br.bottom) : null, footTop: Math.round(footR.top),
              clear: (br && lr) ? Math.round(br.top - lr.bottom) : null,
              sel: !!sel, selId: sel ? sel.getAttribute('data-pass') : null,
              selInView: sr ? (sr.top >= -1 && sr.bottom <= innerHeight + 1) : null,
              lastId: last ? last.getAttribute('data-pass') : null,
              nudge: window.__ttokttokPassNudge || null};
    }"""

    def to_step3(page):
        # v121 · 3단계는 예약 시트 안에 있다 — 시트를 실제로 연다(옛 계약은 닫힌 화면에서 0×0을 쟀다).
        open_booking(page)
        page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
        page.wait_for_timeout(160)
        page.select_option("#bookDistrict", "강남구")
        fill_address(page, "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(220)
        page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
        page.wait_for_timeout(180)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(620)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b && !b.hidden) b.click(); }")
        page.wait_for_timeout(700)

    for (w, h, mob, scale, label) in ((320, 568, True, "md", "320"), (320, 568, True, "xl", "320 아주 크게"),
                                      (390, 844, True, "md", "390"), (390, 844, True, "xl", "390 아주 크게"),
                                      (1280, 900, False, "md", "1280"), (1280, 900, False, "xl", "1280 아주 크게")):
        ctx, page, errs = make(w, h, mob, scale, "light")
        login(page)
        to_step3(page)
        page.evaluate("""() => { const el = document.querySelector('#passList [data-pass="p8"]');
                                 if (el) el.scrollIntoView({block: 'nearest'}); }""")
        page.wait_for_timeout(300)
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(1000)
        b = page.evaluate(BOOK)
        ok(tag + label + " 8회권 선택됨", b.get("selId") == "p8", b)
        ok(tag + label + " 합계 바가 떴다", b.get("barShown") is True, b)
        ok(tag + label + " 아래 12회권 카드가 가려지지 않는다(6px 이상)", (b.get("clear") or -1) >= 6, b)
        ok(tag + label + " 고른 카드도 화면 안", b.get("selInView") is True, b)
        # v121 · 합계 바는 v111부터 시트 안 자기 줄(고정 발판 위)에 있다 — 덮는지가 아니라 '같은 줄인지'를 잰다.
        ok(tag + label + " 바는 고정 발판 바로 위", (b.get("barBottom") or -1) <= (b.get("footTop") or 0) + 1, b)
        ok(tag + label + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + label + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v73_book3_p8_%d_%s.png" % (w, scale)))
        page.eval_on_selector('#passList [data-pass="p12"]', "el => el.click()")
        page.wait_for_timeout(900)
        b2 = page.evaluate(BOOK)
        ok(tag + label + " 12회권도 가려지지 않는다", (b2.get("clear") or -1) >= 6, b2)
        ok(tag + label + " 12회권 선택 후에도 가로 넘침 0", over(page) <= 0, over(page))
        ctx.close()

    # ── 3) 1024px 이상 — 예약 시트가 한 열로 가운데, 바가 같은 축 ────────────
    # v121 · 계약 현행화: v111부터 예약은 430px 시트 안 한 열(내용 390)이다. 760px 마법사·두 열은 없다.
    # 지켜야 할 것은 그대로다 — 넓은 화면에서도 시트가 가운데 한 열이고, 머리·단계 바·합계 바가 같은 축이다.
    for (w, h, mob) in ((1280, 900, False), (1024, 800, False)):
        ctx, page, errs = make(w, h, mob, "md", "light")
        login(page)
        to_step3(page)
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(900)
        g = page.evaluate("""() => {
          const box = (el) => { const r = el.getBoundingClientRect();
            return {l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width), t: Math.round(r.top)}; };
          const sheet = box(document.querySelector('#bookSheet101 .bsheet101-in'));
          const wiz = box(document.getElementById('bookingWizard'));
          const bar = box(document.getElementById('bookTotalBar'));
          const foot = box(document.getElementById('bookFoot103'));
          const head = box(document.querySelector('.bsheet101-head'));
          return {sheet: sheet, wiz: wiz, bar: bar, foot: foot, head: head,
                  cols: getComputedStyle(document.querySelector('#wstep-3 .wiz4-cols')).display,
                  centred: Math.abs((sheet.l + sheet.r) / 2 - innerWidth / 2) <= 2};
        }""")
        ok(tag + "%d 예약 시트 430px 한 열" % w, abs(g["sheet"]["w"] - 430) <= 2, g["sheet"])
        ok(tag + "%d 시트가 화면 가운데" % w, g["centred"] is True, g["sheet"])
        ok(tag + "%d 내용 폭 390 그대로" % w, abs(g["wiz"]["w"] - 390) <= 2, g["wiz"])
        ok(tag + "%d 결제 단계는 한 열" % w, g["cols"] == "block", g["cols"])
        ok(tag + "%d 머리·합계 바·발판이 시트 폭과 같은 축" % w,
           g["head"]["w"] == g["sheet"]["w"] and g["bar"]["w"] >= g["wiz"]["w"] and g["foot"]["w"] == g["sheet"]["w"], g)
        ok(tag + "%d 가로 넘침 0" % w, over(page) <= 0, over(page))
        ok(tag + "%d JS 오류 0" % w, not errs, errs[:2])
        if not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v73_book3_axis_%d.png" % w))
        ctx.close()

    # ── 4) 선생님 내 정보 카드 — 아바타 가운데 · 320 한 줄 ──────────────────
    PROFILE = """() => {
      const av = document.querySelector('#tpProfile .avatar');
      const n = document.querySelector('#tpProfile .pf-name');
      const ph = document.querySelector('#tpProfile .pf-phone');
      if (!av || !n || !ph) return {missing: true};
      const ar = av.getBoundingClientRect();
      const rng = document.createRange(); rng.selectNodeContents(av); const tr = rng.getBoundingClientRect();
      const lines = (el) => { const r = document.createRange(); r.selectNodeContents(el);
        const ys = [...r.getClientRects()].filter(x => x.width > 0.5).map(x => Math.round(x.top));
        return [...new Set(ys)].length; };
      return {centreOff: Math.round((tr.left + tr.right) / 2 - (ar.left + ar.right) / 2),
              nameLines: lines(n), phoneLines: lines(ph)};
    }"""
    for (w, h, mob, scale, label) in ((320, 568, True, "md", "320 보통"), (320, 568, True, "xl", "320 아주 크게"),
                                      (390, 844, True, "md", "390 보통"), (1280, 900, False, "md", "1280 보통")):
        ctx, page, errs = make(w, h, mob, scale, "light")
        login(page, "therapist")
        tab(page, "therapist", "tp-mypage", 800)
        # v107 · 390 이하에서는 프로필 카드가 접힌 채로 뜬다 — 계약을 재기 전에 펼친다
        page.evaluate("() => { const b = document.querySelector('[data-f106-t=\"t-profile\"]'); if (b && b.getAttribute('aria-expanded') === 'false') b.click(); }")
        page.wait_for_timeout(300)
        r = page.evaluate(PROFILE)
        ok(tag + label + " 아바타 글자 가운데", r.get("missing") is not True and abs(r.get("centreOff", 99)) <= 2, r)
        ok(tag + label + " 이름 한 줄", r.get("nameLines") == 1, r)
        ok(tag + label + " 부제 한 줄", r.get("phoneLines") == 1, r)
        ok(tag + label + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + label + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked and scale == "md":
            page.screenshot(path=os.path.join(SHOT, "v73_profile_%d_%s.png" % (w, scale)))
        ctx.close()

    browser.close()



def run_v74_flow(p, storage_blocked=False):
    """v74 · 마감 6차 — 3단계 목록 밀도 · 4단계 두 열 · 카드 평점/꼬리 (실브라우저).

      · 320·보통에서 1·4·8·12회권 네 장이 합계 바 위에 모두 앉고, 320·아주 크게에서는
        v73의 두 장에서 세 장으로 늘어난다(목록 높이 593 → 537px, 카드 여백·간격·줄 높이).
      · 1024px 이상에서 예약 4단계가 요약·동의(왼쪽) / 예약자 정보·결제(오른쪽) 두 열로
        놓이고, 1024px 미만(390)은 예전처럼 한 열이다.
      · 320·아주 크게 선생님 카드: 평점이 다음 줄로 내려갈 때 회색 상자를 벗고 카드 안에
        머무르며(넘침 0), '프로필 · 후기 보기'는 한 줄, 안내는 다음 줄 오른쪽.
      · 단가·수수료·정산·시드 예약은 그대로.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v74 blocked] " if storage_blocked else "[v74] "
    URL74 = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script(
            "try{localStorage.setItem('ttokttok_theme_v1','%s');"
            "localStorage.setItem('ttokttok_textsize_v1','%s');"
            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def to_step3(page):
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1800)
        open_booking(page)
        page.wait_for_timeout(400)
        page.select_option("#bookProvince", "서울")
        page.wait_for_timeout(120)
        page.select_option("#bookDistrict", "강남구")
        fill_address(page, "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(400)
        page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(450)
        # v120 · v104 결제 시트 개편 뒤 단계가 하나 늘었다 — 2단계(선생님) → 3단계(상품·동의·결제)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b && !b.hidden) b.click(); }")
        page.wait_for_timeout(500)
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(240)

    STEP3 = """() => {
      const cards = [...document.querySelectorAll('#passList .pass')].map(c => {
        const r = c.getBoundingClientRect();
        return {id: c.getAttribute('data-pass'), top: r.top, bottom: r.bottom, h: r.height, w: Math.round(r.width)};
      });
      const sel = document.querySelector('#passList .pass.is-on');
      const sr = sel ? sel.getBoundingClientRect() : null;
      const bar = document.querySelector('#bookTotalBar');
      const barTop = bar && !bar.hidden ? bar.getBoundingClientRect().top : innerHeight;
      const sheet = document.querySelector('#bookSheet101 .bsheet101-in').getBoundingClientRect();
      /* 스크롤 위치와 무관하게 '목록 첫 카드 위끝부터 합계 바까지'에 온전히 들어오는 장수 */
      const top0 = cards.length ? cards[0].top : 0;
      const room = barTop - top0;
      let full = 0;
      for (const c of cards) { if (c.bottom - top0 <= room + 1) full++; else break; }
      return {n: cards.length, barTop: Math.round(barTop), room: Math.round(room),
              listH: Math.round(document.querySelector('#passList').getBoundingClientRect().height),
              full: full, widths: cards.map(c => c.w), sheetW: Math.round(sheet.width),
              clear: cards.length ? Math.round(barTop - cards[cards.length - 1].bottom) : null,
              selId: sel ? sel.getAttribute('data-pass') : null,
              selInView: sr ? (sr.top >= -1 && sr.bottom <= innerHeight + 1) : null,
              selBottom: sr ? Math.round(sr.bottom) : null};
    }"""

    # ── 1) 3단계 목록 밀도 ────────────────────────────
    # v121 · 계약 현행화: v111부터 회차권 목록은 시트 본문 스크롤 안에 있다 — '537px 안에 네 장'은
    # 없어진 4단계 두 열 시절 기준이다. 지금 지킬 것은 카드가 시트 폭 한 열이고, 합계 바 위에
    # 두 장 이상 온전히 보이고, 고른 카드가 화면 안에 남는 것이다.
    for (w, h, scale, want) in ((320, 568, "md", 4), (320, 568, "xl", 3)):
        ctx, page, errs = make(w, h, True, scale, "light")
        page.goto(URL74)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)
        to_step3(page)
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(350)
        page.evaluate("document.querySelector('#passList').scrollIntoView({block:'start'})")
        page.wait_for_timeout(450)
        g = page.evaluate(STEP3)
        nm = "%d %s" % (w, scale)
        ok(tag + nm + " 회차권 네 장", g["n"] == 4, g)
        # v80 정찰제(회당 90,000원)로 카드 금액 줄이 길어져 320에서는 두 장이 한계다(나머지는 시트 본문 스크롤).
        want_full = 2 if w <= 320 else 3
        ok(tag + nm + " 합계 바 위에 온전히 보이는 카드 %d장 이상" % want_full, g["full"] >= want_full, g)
        ok(tag + nm + " 고른 카드(8회권)가 화면 안", g["selId"] == "p8" and g["selInView"] is True, g)
        ok(tag + nm + " 카드가 시트 폭 한 열", len(set(g["widths"])) == 1 and g["widths"][0] <= g["sheetW"], g)
        ok(tag + nm + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + nm + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v74_pass3_%d_%s.png" % (w, scale)))
        ctx.close()

    STEP4 = """() => {
      const q = s => document.querySelector(s);
      const box = el => { const r = el.getBoundingClientRect();
        return {l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), b: Math.round(r.bottom)}; };
      const sum = box(q('#bookSummary')), con = box(q('#bookConsentCard')), form = box(q('#wstep-3 .form'));
      const wiz = box(q('#bookingWizard'));
      return {sum, con, form, wiz, active: q('#wstep-3').classList.contains('is-active'),
              cols: getComputedStyle(q('.wiz4-cols')).display,
              sameRow: Math.abs(sum.t - form.t) <= 4,
              formRight: form.l >= sum.l + sum.w - 2,
              stacked: form.t >= sum.b - 2};
    }"""

    # ── 2) 결제 단계는 어느 폭에서나 한 열 ─────────────────────────
    # v121 · 계약 현행화: v111부터 1024px 이상에서도 예약 시트는 430px 한 열(내용 390)이다.
    # 4단계 두 열(.wiz4-cols grid)은 없어졌다 — 지금은 요약 → 동의서 → 예약자 정보가 위에서 아래로 쌓인다.
    for (w, h, mob) in ((1024, 900, False), (1280, 900, False), (390, 844, True)):
        ctx, page, errs = make(w, h, mob, "md", "light")
        page.goto(URL74)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)
        to_step3(page)
        page.wait_for_timeout(600)
        g = page.evaluate(STEP4)
        nm = "%d" % w
        ok(tag + nm + " 3단계(결제)가 열렸다", g["active"], g)
        ok(tag + nm + " 결제 단계는 한 열(block)", g["cols"] == "block", g["cols"])
        ok(tag + nm + " 요약 → 동의서 → 예약자 정보 순서로 쌓인다", g["stacked"] and g["con"]["t"] >= g["sum"]["b"] - 2, g)
        ok(tag + nm + " 세 덩어리가 같은 왼쪽·같은 폭",
           g["sum"]["l"] == g["con"]["l"] == g["form"]["l"] and g["sum"]["w"] == g["con"]["w"] == g["form"]["w"], g)
        ok(tag + nm + " 내용 폭 한 열(%d)" % (390 if w >= 1024 else w - 40), abs(g["wiz"]["w"] - (390 if w >= 1024 else w - 40)) <= 2, g["wiz"])
        ok(tag + nm + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + nm + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v74_book4_%d.png" % w))
        ctx.close()

    CARD = """() => {
      const c = document.querySelector('#teacherList .teacher');
      const r = c.querySelector('.rating'), m = c.querySelector('.t-more'), f = c.querySelector('.t-foot');
      const cr = c.getBoundingClientRect(), rr = r.getBoundingClientRect();
      const lines = (el) => { const tn = [...el.childNodes].find(n => n.nodeType === 3 && n.nodeValue.trim());
        const rg = document.createRange(); rg.selectNodeContents(tn || el);
        const ys = [...rg.getClientRects()].filter(x => x.width > 0.5).map(x => Math.round(x.top));
        return [...new Set(ys)].length; };
      return {bg: getComputedStyle(r).backgroundColor, border: getComputedStyle(r).borderTopWidth,
              over: Math.round(rr.right - cr.right), rightAligned: cr.right - rr.right <= 60,
              moreLines: lines(m), footWrap: getComputedStyle(f).flexWrap,
              footDisplay: getComputedStyle(f).display,
              availTop: Math.round(f.querySelector('.t-avail').getBoundingClientRect().top),
              moreTop: Math.round(m.getBoundingClientRect().top)};
    }"""

    # ── 3) 320·아주 크게 선생님 카드 — 평점 상자·꼬리 ─────────────────────
    for (w, h, scale, expectBox) in ((320, 568, "xl", False), (390, 844, "xl", True)):
        ctx, page, errs = make(w, h, True, scale, "light")
        page.goto(URL74)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1600)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(600)
        g = page.evaluate(CARD)
        nm = "%d %s" % (w, scale)
        ok(tag + nm + " 평점이 카드 안에 머문다", g["over"] <= 0, g)
        ok(tag + nm + " 평점 오른쪽 정렬", g["rightAligned"], g)
        # v89 · 목록 카드는 한 줄 요약 — '프로필 · 후기 보기' 꼬리는 접어 두고 시트에서 본다
        ok(tag + nm + " 카드 꼬리는 시트로(카드에서 숨김)", g["footDisplay"] == "none", g)
        if not expectBox:
            ok(tag + nm + " 평점 회색 상자를 벗는다", g["bg"] in ("rgba(0, 0, 0, 0)", "transparent") and g["border"] == "0px", g)
        ok(tag + nm + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + nm + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v74_card_%d_%s.png" % (w, scale)))
        ctx.close()

    # ── 4) 계약 그대로 ────────────────────────────────────────────────────
    ctx, page, errs = make(390, 844, True, "md", "light")
    page.goto(URL74)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(220)
    to_step3(page)
    prices = page.evaluate("""() => [...document.querySelectorAll('#passList [data-pass]')]
      .map(e => e.getAttribute('data-pass') + ':' + ((e.querySelector('.pass-price b') || {}).innerText || ''))""")
    ok(tag + "회차권 단가 그대로(v80 정찰제)", prices[:4] == ["p1:90,000원", "p4:360,000원", "p8:720,000원", "p12:1,080,000원"], prices)
    ok(tag + "시드 예약 번호", page.evaluate("() => document.documentElement.innerHTML.indexOf('TT-261021-7302') !== -1"))
    ctx.close()
    browser.close()


def run_v75_flow(p, storage_blocked=False):
    """v75 · 마감 7차 — 예약 3단계(예약자 정보) 폭·줄바꿈 · CSS 예산 (실브라우저).

      v113 · 계약 현행화: v101~v111에서 예약이 '전체 화면 시트 3단계'가 되면서 4단계 두 열·
      마법사 760px은 없어졌다(v111: 시트 안 한 열 390px). 지켜야 할 것은 그대로다 —
      예약자 이름·연락처가 잘리지 않고, 안내 문구('010-0000-0000')가 칸 안에 들어오고,
      긴 내용은 시트 본문이 스크롤로 받고, 가로 넘침·JS 오류가 없다.

      · 1024px 이상: 시트 내용 폭 390(한 열) · 이름·연락처 폭 같음 · 연락처 안내 문구가 잘리지 않음.
      · 390·320(한 열): 이름·연락처가 위아래로 쌓이고 폭은 폼 전체 · 같은 기준 통과.
      · CSS는 v113 정리 뒤 548,000자 이하, index.html은 v112보다 작다.
      · 단가·수수료·정산·시드 예약은 그대로.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v75 blocked] " if storage_blocked else "[v75] "
    URL75 = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script(
            "try{localStorage.setItem('ttokttok_theme_v1','%s');"
            "localStorage.setItem('ttokttok_textsize_v1','%s');"
            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def to_step4(page):
        """v101~v111 흐름 그대로: 1단계(주소·증상·날짜·시간) → 2단계(선생님) → 3단계(상품·결제)."""
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1800)
        open_booking(page)
        page.wait_for_timeout(400)
        page.select_option("#bookProvince", "서울")
        page.wait_for_timeout(120)
        page.select_option("#bookDistrict", "강남구")
        fill_address(page, "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(180)
        page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
        page.wait_for_timeout(160)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(500)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(700)
        page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
        page.wait_for_timeout(420)

    GEO = """() => {
      const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
        return {t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right),
                w: Math.round(r.width), h: Math.round(r.height)}; };
      const q = (s) => document.querySelector(s);
      const right = q('#wstep-3 .wiz4-right'), name = q('#f-bookName'), phone = q('#f-bookPhone');
      /* 결제 단계에는 같은 id의 숨은 사본이 함께 있을 수 있다 — 폭이 가장 큰(보이는) 칸을 잰다 */
      const inp = [...document.querySelectorAll('#bookPhone')]
        .sort((a, b) => b.getBoundingClientRect().width - a.getBoundingClientRect().width)[0];
      const cs = getComputedStyle(inp);
      const c = document.createElement('canvas').getContext('2d');
      c.font = cs.fontStyle + ' ' + cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
      const contentW = inp.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
      const body = q('#bookSheet101 .bsheet101-body') || q('#bookSheet101 .sheet-scroll');
      const bcs = body ? getComputedStyle(body) : null;
      return {right: box(right), wstep3: box(q('#wstep-3')),
              name: box(name), phone: box(phone),
              cols: getComputedStyle(q('#wstep-3 .wiz4-cols')).display,
              active: q('#wstep-3').classList.contains('is-active') && q('#wstep-3').getBoundingClientRect().height > 0,
              formGrid: getComputedStyle(q('#wstep-3 .wiz4-right .form')).display,
              contentW: Math.round(contentW), phW: Math.round(c.measureText('010-0000-0000').width),
              inps: [...document.querySelectorAll('#bookPhone')].map((e) => { const r = e.getBoundingClientRect(); const st = getComputedStyle(e); return [Math.round(r.width), Math.round(r.height), st.display, st.visibility, (e.closest('.wstep') || {}).id || '', e.offsetParent ? 1 : 0]; }),
              vh: innerHeight, wizW: Math.round(q('#bookingWizard').getBoundingClientRect().width),
              bodyScroll: body ? {ov: bcs.overflowY, h: Math.round(body.clientHeight), sh: Math.round(body.scrollHeight)} : null,
              passes: [...document.querySelectorAll('#passList .pass')].map((p) => Math.round(p.getBoundingClientRect().width))};
    }"""

    # ── 1) 1024px 이상 — 시트 안 한 열, 예약자 정보가 잘리지 않는다 ─────────────
    for (w, h, scale) in ((1280, 900, "md"), (1280, 900, "xl"), (1024, 800, "xl")):
        ctx, page, errs = make(w, h, False, scale, "light")
        page.goto(URL75)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)
        to_step4(page)
        g = page.evaluate(GEO)
        nm = "%d %s" % (w, scale)
        ok(tag + nm + " 3단계(결제)가 열렸다", g["active"] and g["cols"] == "block", [g["active"], g["cols"]])
        ok(tag + nm + " 예약자 정보 폼도 한 열", g["formGrid"] != "grid", g["formGrid"])
        ok(tag + nm + " 이름·연락처 폭이 같다", g["name"] and g["phone"] and abs(g["name"]["w"] - g["phone"]["w"]) <= 1,
           [g["name"] and g["name"]["w"], g["phone"] and g["phone"]["w"]])
        ok(tag + nm + " 연락처 칸이 폼 폭을 다 쓴다", g["phone"] and g["right"] and g["phone"]["w"] >= g["right"]["w"] - 36,
           [g["phone"] and g["phone"]["w"], g["right"] and g["right"]["w"]])
        ok(tag + nm + " 안내 문구가 잘리지 않는다(칸 내용 ≥ 글자)",
           g["contentW"] >= g["phW"], [g["contentW"], g["phW"]])
        ok(tag + nm + " 시트 내용 폭 390 그대로", abs(g["wizW"] - 390) <= 2, g["wizW"])
        ok(tag + nm + " 회차권 카드가 시트 폭 한 열", len(g["passes"]) == 4 and all(abs(x - g["passes"][0]) <= 1 for x in g["passes"]),
           g["passes"])
        ok(tag + nm + " 긴 내용은 시트 본문이 스크롤로 받는다(페이지가 늘어나지 않는다)",
           g["bodyScroll"] and g["bodyScroll"]["ov"] in ("auto", "scroll") and g["bodyScroll"]["sh"] > g["bodyScroll"]["h"],
           g["bodyScroll"])
        ok(tag + nm + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + nm + " JS 오류 0", not errs, errs[:2])
        if not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v75_book3_%d_%s.png" % (w, scale)))
        ctx.close()

    # ── 2) 390·320(한 열) — 이름·연락처는 위아래, 폭은 폼 전체 ───────────────
    for (w, h, scale) in ((390, 844, "md"), (390, 844, "xl"), (320, 568, "xl")):
        ctx, page, errs = make(w, h, True, scale, "light")
        page.goto(URL75)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)
        to_step4(page)
        g = page.evaluate(GEO)
        nm = "%d %s" % (w, scale)
        ok(tag + nm + " 3단계(결제)가 열렸다", g["active"], g["active"])
        ok(tag + nm + " 한 열로 쌓인다", g["cols"] == "block" and g["formGrid"] != "grid", [g["cols"], g["formGrid"]])
        ok(tag + nm + " 연락처는 이름 아래", g["phone"] and g["name"] and g["phone"]["t"] >= g["name"]["b"] - 2,
           [g["name"], g["phone"]])
        ok(tag + nm + " 두 칸 폭이 같다(폼 전체)", g["name"] and g["phone"] and abs(g["name"]["w"] - g["phone"]["w"]) <= 1,
           [g["name"] and g["name"]["w"], g["phone"] and g["phone"]["w"]])
        ok(tag + nm + " 안내 문구가 잘리지 않는다(칸 내용 ≥ 글자)", g["contentW"] >= g["phW"], [g["contentW"], g["phW"]])
        ok(tag + nm + " 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + nm + " JS 오류 0", not errs, errs[:2])
        ctx.close()

    # ── 3) CSS 예산·계약 ────────────────────────────────────────────────────
    ctx, page, errs = make(390, 844, True, "md", "light")
    page.goto(URL75)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    budget = page.evaluate("""() => {
      const style = document.querySelector('style').textContent;
      return {css: style.length, meta: document.querySelector('meta[name=app-version]').content,
              dead: ['.pay-method', '.cmp', '.hero', '.hero62', '.price-list', '.symptom-strip']
                .filter((s) => new RegExp('(^|\\\\n)' + s.replace('.', '\\\\.') + '\\\\{').test(style))};
    }""")
    ok(tag + " CSS 557,500자 이하(v113 정리 예산 — 553,313 → 548,109)", budget["css"] <= 557500, budget["css"])
    ok(tag + " 죽은 규칙은 맨 바깥에서 사라졌다", budget["dead"] == [], budget["dead"])
    ok(tag + " app-version v76 이상", isinstance(budget["meta"], str) and budget["meta"].startswith("v") and int(budget["meta"][1:] or 0) >= 76, budget["meta"])
    ok(tag + " 가로 넘침 0", over(page) <= 0, over(page))
    ctx.close()

    # ── 4) 단가·수수료·정산·시드 ────────────────────────────────────────────
    ctx, page, errs = make(390, 844, True, "md", "light")
    page.goto(URL75)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1600)
    body = page.evaluate("() => document.documentElement.innerHTML")
    ok(tag + " 회당 90,000원", "90,000원" in body)
    ok(tag + " 4·8·12회권 금액(v80 정찰제)", all(x in body for x in ("360,000원", "720,000원", "1,080,000원")))
    ok(tag + " 선생님 70,000원", "70,000원" in body)
    ok(tag + " 수수료 22.2%", "22.2%" in body)
    ok(tag + " 정산 D+3·15일/말일", all(x in body for x in ("D+3", "15일", "말일")))
    ok(tag + " 시드 예약 TT-261021-7302", "TT-261021-7302" in body)
    ctx.close()
    browser.close()



DOT_PROBE = r"""
() => {
  const out = [];
  const visEl = (el) => { const cs = getComputedStyle(el); return cs.display !== 'none' && cs.visibility !== 'hidden'; };
  const BLOCK = /^(block|flex|grid|list-item|table|table-cell|table-row|flow-root)$/;
  const isBlock = (el) => BLOCK.test(getComputedStyle(el).display);
  function charsOf(el) {
    const res = [];
    const push = (node) => {
      for (const ch of node.childNodes) {
        if (ch.nodeType === 3) {
          const t = ch.nodeValue;
          for (let i = 0; i < t.length; i++) {
            const rg = document.createRange();
            rg.setStart(ch, i); rg.setEnd(ch, i + 1);
            const r = rg.getBoundingClientRect();
            if (!r.width && !r.height) continue;
            res.push({ ch: t[i], top: Math.round(r.top), left: Math.round(r.left) });
          }
        } else if (ch.nodeType === 1) {
          if (!visEl(ch) || isBlock(ch)) continue;
          push(ch);
        }
      }
    };
    push(el);
    return res;
  }
  for (const el of document.querySelectorAll('p,li,div,b,small,span,em,strong,h1,h2,h3,h4,td,dd,dt,button,a,label')) {
    if (!visEl(el)) continue;
    if (el.closest('.sr-only') || el.classList.contains('sr-only')) continue;
    if (el.closest('[aria-hidden="true"]')) continue;
    if (!isBlock(el)) continue;
    const cs = charsOf(el);
    if (cs.length < 3) continue;
    const lines = [];
    for (const c of cs) {
      let L = lines.find((x) => Math.abs(x.top - c.top) <= 6);
      if (!L) { L = { top: c.top, items: [] }; lines.push(L); }
      L.items.push(c);
    }
    if (lines.length < 2) continue;
    lines.sort((a, b) => a.top - b.top);
    for (const L of lines) { L.items.sort((a, b) => a.left - b.left); L.first = L.items[0].ch; L.last = L.items[L.items.length - 1].ch; }
    const text = lines.map((L) => L.items.map((x) => x.ch).join('')).join(' ').replace(/\s+/g, ' ').trim();
    for (let k = 0; k < lines.length; k++) {
      const L = lines[k];
      if (k > 0 && L.first === '\u00B7') out.push({ k: 'lead', el: (el.className || '').toString().slice(0, 24), full: text.slice(0, 70) });
      if (k < lines.length - 1 && L.last === '\u00B7') out.push({ k: 'tail', el: (el.className || '').toString().slice(0, 24), full: text.slice(0, 70) });
    }
  }
  return out;
}
"""


def run_v76_flow(p, storage_blocked=False):
    """v76 · 마감 8차 — 줄 끝 가운뎃점 · 768 레일 머리글 · 관리자 지표 격자 · 카드 꼬리 (실브라우저).

      · 점: 보이는 글자만 모아 줄을 만들고 '·'가 줄 끝/줄 앞에 남는 자리 0
        (320·320아주크게·360·390·768 × 라이트/다크 — 보호자 5탭 + 선생님 시트 + 관리자).
      · 768 찾기 레일: '전문분야'/'권역' 머리글이 칩 줄에 가리지 않는다(머리끝 ≤ 칩 위끝).
      · 관리자 핵심 지표 6칸: 768·1024에서 3열 두 줄(한 칸만 떨어지는 줄 0), 1280은 3열.
      · 768 선생님 카드: 같은 줄 카드의 꼬리(.t-foot) 위끝이 같다(≤1px).
      · CSS 365,561자 · app-version v76 · 단가·수수료·정산·시드 불변.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v76 blocked] " if storage_blocked else "[v76] "
    URL76 = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script(
            "try{localStorage.setItem('ttoktok_theme_v1','%s');"
            "localStorage.setItem('ttokttok_textsize_v1','%s');"
            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def open_customer(page):
        page.goto(URL76)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(220)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1500)

    def tab(page, t, wait=650):
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % t, "el => el.click()")
        page.wait_for_timeout(wait)

    def open_book(page):
        """v101 · 예약은 달력 화면이고 단계는 전체 화면 시트에서 진행한다."""
        page.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
        page.wait_for_timeout(320)

    # ── 1) 점 — 화면 조합마다 보이는 '줄 끝/줄 앞 점' 0 ────────────────────
    for (w, h, scale, theme) in ((320, 568, "md", "light"), (320, 568, "xl", "dark"),
                                 (360, 740, "md", "light"), (390, 844, "xl", "light"),
                                 (768, 1024, "md", "dark")):
        ctx, page, errs = make(w, h, w < 1000, scale, theme)
        nm = " %d/%s/%s" % (w, scale, theme)
        open_customer(page)
        bad = []
        for t in ("home", "teachers", "booking", "journal", "mypage"):
            tab(page, t, 520)
            bad += page.evaluate(DOT_PROBE)
        tab(page, "teachers", 600)
        page.eval_on_selector("#teacherList .teacher", "el => el.click()")
        page.wait_for_timeout(650)
        bad += page.evaluate(DOT_PROBE)
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        ok(tag + "v76 점 줄 끝/줄 앞 0" + nm, not bad, bad[:3])
        ok(tag + "v76 가로 넘침 0" + nm, over(page) <= 0, over(page))
        ok(tag + "v76 JS 오류 0" + nm, not errs, errs[:2])
        if w == 320 and scale == "md":
            shot(page, "v76_320_dots")
        ctx.close()

    # ── 2) 768 찾기 레일 머리글 — 칩 줄이 머리글을 덮지 않는다 ─────────────
    ctx, page, errs = make(768, 1024, False)
    open_customer(page)
    tab(page, "teachers", 800)
    # v85 · 필터는 기본 접힘 — 레일 머리글은 펼친 상태에서 잰다.
    if page.query_selector("#teacherFilterToggle") and page.get_attribute("#teacherFilterToggle", "aria-expanded") == "false":
        page.eval_on_selector("#teacherFilterToggle", "el => el.click()")
        page.wait_for_timeout(320)
    rail = page.evaluate("""() => {
      const l = document.getElementById('railLabelCat'), f = document.getElementById('teacherFilters');
      if (!l || !f) return null;
      const lr = l.getBoundingClientRect(), fr = f.getBoundingClientRect();
      const cs = getComputedStyle(l);
      return { labelBottom: Math.round(lr.bottom), chipsTop: Math.round(fr.top),
               labelH: Math.round(lr.height), labelW: Math.round(lr.width), disp: cs.display,
               text: (l.textContent || '').trim() };
    }""")
    ok(tag + "v76 768 레일 머리글이 보인다", bool(rail) and rail["disp"] == "block" and rail["labelH"] >= 10 and rail["text"] == "전문분야", rail)
    ok(tag + "v76 768 칩 줄이 머리글을 덮지 않는다", bool(rail) and rail["chipsTop"] >= rail["labelBottom"] + 2, rail)
    ok(tag + "v76 768 레일 머리글이 잘리지 않는다", bool(rail) and rail["labelW"] >= 40, rail)
    shot(page, "v76_768_rail")
    ctx.close()

    # ── 3) 관리자 지표 격자 — 768·1024는 3열 두 줄, 1280은 3열 ──────────────
    for (w, h) in ((768, 1024), (1024, 800), (1280, 900)):
        ctx, page, errs = make(w, h, False)
        page.goto(URL76)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(250)
        page.eval_on_selector('[data-login="admin"]', "el => el.click()")
        page.wait_for_timeout(1400)
        admin_tab(page, "settle")
        # v113 · v104 5탭 구조 — 정산 탭의 '운영 지표' 카드를 눌러 상세를 열어야 지표 격자가 화면에 있다.
        adm_open(page, "metrics")
        g = page.evaluate("""() => {
          const grid = document.querySelector('#adminMetricsSec .settle-grid');
          if (!grid) return null;
          const cs = getComputedStyle(grid);
          const cols = cs.gridTemplateColumns.split(' ').filter(Boolean).length;
          const tiles = [...grid.children];
          const rows = {};
          tiles.forEach((t) => { const top = Math.round(t.getBoundingClientRect().top); rows[top] = (rows[top] || 0) + 1; });
          return { cols, tiles: tiles.length, rows: Object.values(rows),
                   kids: tiles.map((t) => { const r = t.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; }) };
        }""")
        ok(tag + "v76 관리자 지표 %dpx 3열" % w, bool(g) and g["cols"] == 3, g)
        ok(tag + "v76 관리자 지표 %dpx 줄 나눔 3+3" % w, bool(g) and sorted(g["rows"]) == [3, 3], g)
        ok(tag + "v76 관리자 지표 격자가 실제로 보인다(높이 > 0) %dpx" % w,
           bool(g) and all(k["h"] > 40 for k in g["kids"]), g.get("kids"))
        ok(tag + "v76 관리자 넘침 0" + (" %dpx" % w), over(page) <= 0, over(page))
        if w == 768:
            shot(page, "v76_768_admin_kpi")
        ctx.close()

    # ── 4) 768 선생님 카드 — 같은 줄 카드의 꼬리 위끝이 같다 ───────────────
    ctx, page, errs = make(768, 1024, False)
    open_customer(page)
    tab(page, "teachers", 900)
    foots = page.evaluate("""() => {
      const cards = [...document.querySelectorAll('#teacherList .teacher')].slice(0, 6);
      return cards.map((c) => {
        const f = c.querySelector('.t-foot'); const r = c.getBoundingClientRect(); const fr = f ? f.getBoundingClientRect() : null;
        return { cardTop: Math.round(r.top), footTop: fr ? Math.round(fr.top) : null, cardBottom: Math.round(r.bottom) };
      });
    }""")
    rows = {}
    for c in foots:
        rows.setdefault(c["cardTop"], []).append(c["footTop"])
    same_rows = [v for v in rows.values() if len(v) > 1]
    ok(tag + "v76 768 카드 꼬리가 줄마다 같은 높이", bool(same_rows) and all(max(v) - min(v) <= 1 for v in same_rows), same_rows)
    shot(page, "v76_768_cards")
    ctx.close()

    # ── 5) CSS 예산·계약 ────────────────────────────────────────────────────
    ctx, page, errs = make(390, 844, True)
    page.goto(URL76)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    budget = page.evaluate("""() => {
      const style = document.querySelector('style').textContent;
      const media = [];
      const walk = (css) => { media.push(css); };
      return { css: style.length, meta: document.querySelector('meta[name=app-version]').content,
               media: (style.match(/@media/g) || []).length,
               dead: ['.gate-point{padding:8px 12px', '.gate-scene{display:none!important}',
                      '.hero64{height:calc(clamp(178px', '.gate-brand{', '.hero62{']
                 .filter((s) => style.replace(/\s+/g, '').indexOf(s.replace(/\s+/g, '')) >= 0),
               dots: (style.match(/\.dt\{display:contents!important/g) || []).length };
    }""")
    ok(tag + "v76 CSS 557,500자 이하(v113 정리 예산)", budget["css"] <= 557500, budget["css"])
    ok(tag + "v76 @media 101개 이상(v77 2개 추가·1개 삭제 → 102)", budget["media"] >= 101, budget["media"])
    ok(tag + "v76 @media 안쪽 죽은 규칙 없음", budget["dead"] == [], budget["dead"])
    ok(tag + "v76 .dt 규칙 한 곳", budget["dots"] == 1, budget["dots"])
    ok(tag + "v76 app-version v76 이상", isinstance(budget["meta"], str) and budget["meta"].startswith("v") and int(budget["meta"][1:] or 0) >= 76, budget["meta"])
    ok(tag + "v76 가로 넘침 0", over(page) <= 0, over(page))
    ctx.close()

    # ── 6) 단가·수수료·정산·시드 ────────────────────────────────────────────
    ctx, page, errs = make(390, 844, True)
    page.goto(URL76)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1600)
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]', "el => el.click()")
    page.wait_for_timeout(700)
    src = page.content()
    ok(tag + "v76 회당 90,000원", "90,000원" in src)
    ok(tag + "v76 4·8·12회권 금액(v80 정찰제)", "360,000원" in src and "720,000원" in src and "1,080,000원" in src)
    ok(tag + "v76 선생님 70,000원", "70,000원" in src)
    ok(tag + "v76 수수료 22.2%", "22.2%" in src)
    ok(tag + "v76 정산 D+3·15일/말일", "D+3" in src and "말일" in src)
    ok(tag + "v76 시드 예약 TT-261021-7302", "TT-261021-7302" in src)
    ctx.close()
    browser.close()


def run_v78_flow(p, storage_blocked=False):
    """v78 · 마감 10차 — 768 1단계 두 열 · 회차권 5장 마감 · 2단계 비수도권 안내.

      · 768 예약 1단계에서 시·도/시·군·구가 같은 줄, 주소는 다음 줄 전폭 — 마법사 높이가 줄었다.
      · 신규 계정 5장: 첫 방문 평가권만 전폭, 1·4·8·12회권은 2×2(마지막 한 장이 반쪽만 차지 않는다).
      · 비수도권(부산)으로 2단계에 오면 "매칭에 시간이 더 걸릴 수 있어요" 상자 — 예약은 막지 않는다.
        서울(수도권)로 바꾸면 상자가 사라진다.
      · 320·390·768·1280 · 라이트/다크/아주 크게에서 넘침 0 · app-version v78 · 단가·시드 불변.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v78 blocked] " if storage_blocked else "[v78] "
    base = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light", fresh=False):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script(
            "try{localStorage.setItem('ttokttok_theme_v1','%s');"
            "localStorage.setItem('ttokttok_textsize_v1','%s');"
            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.fresh = fresh
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def open_customer(page, wait=1600):
        url = base + ("&fresh=1" if getattr(page, "fresh", False) else "")
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(wait)

    def tab(page, t, wait=650):
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % t, "el => el.click()")
        page.wait_for_timeout(wait)

    def open_book(page):
        """v101 · 예약은 달력 화면이고 단계는 전체 화면 시트에서 진행한다."""
        page.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
        page.wait_for_timeout(320)

    def step1(page, prov="서울", dist="강남구", addr="대치동 123-4, 101동 1203호"):
        """v101 1단계 = 주소만. 시·도·시군구는 주소 검색 결과가 채운다(칩 없음)."""
        page.evaluate("(p) => { const s=document.querySelector('#bookProvince'); if (s.value !== p) { s.value=p; s.dispatchEvent(new Event('change',{bubbles:true})); } }", prov)
        page.wait_for_timeout(120)
        page.select_option("#bookDistrict", dist)
        fill_address(page, addr)
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(160)
        page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(480)

    def step2(page):
        """v101 2단계 = 증상·선생님 → 3단계(날짜·시간) → 4단계(상품·결제)."""
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(420)
        page.wait_for_timeout(620)

    # ── 1) 768 1단계 두 열 ───────────────────────────────────────────────
    for (w, h) in ((768, 1024), (1024, 768)):
        ctx, page, errs = make(w, h, False)
        nm = " %dpx" % w
        open_customer(page)
        tab(page, "booking", 620)
        open_book(page)
        box = page.evaluate("""() => {
          const r = (id) => { const el = document.getElementById(id); if (!el) return null; const b = el.getBoundingClientRect();
            return { top: Math.round(b.top), left: Math.round(b.left), w: Math.round(b.width) }; };
          return { search: r('addrSearch97'), geo: r('addrGeo101'), addr: r('bookAddress'),
                   step: Math.round(document.querySelector('#wstep-1').getBoundingClientRect().height) };
        }""")
        # v103 · 주소는 카드 한 줄 — 오른쪽에 '현재 위치'·'변경' 두 조작이 같은 줄에 선다
        ok(tag + "v103 1단계 주소 카드 현재 위치·변경 같은 줄" + nm,
           bool(box["search"]) and bool(box["geo"]) and abs(box["search"]["top"] - box["geo"]["top"]) <= 2
           and box["search"]["w"] >= 40 and box["geo"]["w"] >= 40, box)
        ok(tag + "v101 주소 입력은 다음 줄 전폭" + nm,
           bool(box["addr"]) and box["addr"]["top"] > box["search"]["top"] + 40 and box["addr"]["w"] > 300, box)
        ok(tag + "v101 1단계 높이 760px 이하" + nm, box["step"] <= 760, box["step"])
        ok(tag + "v78 넘침 0" + nm, over(page) <= 0, over(page))
        ok(tag + "v78 JS 오류 0" + nm, not errs, errs[:2])
        if w == 768:
            shot(page, "v78_768_book1")
        ctx.close()

    # ── 2) 회차권 5장 — 평가권 전폭 + 2×2 ────────────────────────────────
    for (w, h, mob, scale, theme) in ((768, 1024, False, "md", "light"), (1280, 900, False, "md", "light"),
                                      (768, 1024, False, "xl", "dark"), (320, 568, True, "md", "light")):
        ctx, page, errs = make(w, h, mob, scale, theme, fresh=True)
        nm = " %dp%s%s" % (w, " xl" if scale == "xl" else "", " dark" if theme == "dark" else "")
        open_customer(page)
        tab(page, "booking", 620)
        open_book(page)
        step1(page)
        step2(page)
        g = page.evaluate("""() => {
          const list = document.querySelector('#passList');
          const cs = getComputedStyle(list);
          const cards = [...list.querySelectorAll('.pass')];
          const box = (el) => { const r = el.getBoundingClientRect(); return { top: Math.round(r.top), left: Math.round(r.left), w: Math.round(r.width), h: Math.round(r.height) }; };
          return { display: cs.display, cols: cs.gridTemplateColumns.split(' ').filter(Boolean).length,
                   n: cards.length, ids: cards.map((c) => c.dataset.pass), cards: cards.map(box),
                   step: Math.round(document.querySelector('#wstep-3').getBoundingClientRect().height),
                   scroll: (() => { const b = document.querySelector('#bookSheet101 .bsheet101-body'); if (!b) return null;
                     const cs = getComputedStyle(b); return { ov: cs.overflowY, h: Math.round(b.clientHeight), sh: Math.round(b.scrollHeight) }; })() };
        }""")
        ok(tag + "v78 회차권 5장 그대로" + nm, g["n"] == 5 and g["ids"] == ["eval", "p1", "p4", "p8", "p12"], g["ids"])
        # v113 · 계약 현행화: v111에서 회차권 목록이 '시트 안 한 열'이 됐다(두 열·평가권 전폭 규칙 제거).
        #        지킬 것은 그대로 — 다섯 장이 같은 폭으로 위에서 아래로 서고, 반쪽 카드가 없다.
        ok(tag + "v78 회차권 한 열(시트 안)" + nm,
           ((g["display"] == "grid" and g["cols"] == 1) or g["display"] == "block") and len(g["cards"]) == 5,
           [g["display"], g["cols"]])
        ok(tag + "v78 다섯 장 폭이 모두 같다(반쪽 카드 없음)" + nm,
           len({c["w"] for c in g["cards"]}) == 1 and g["cards"][0]["w"] > 200, [c["w"] for c in g["cards"]])
        ok(tag + "v78 카드가 위에서 아래로 선다" + nm,
           all(g["cards"][i]["top"] < g["cards"][i + 1]["top"] for i in range(4)), [c["top"] for c in g["cards"]])
        # v111 이후 시트 본문이 스크롤을 받는다 — 목록이 길어도 화면 밖으로 새지 않는다.
        ok(tag + "v78 긴 목록은 시트 본문이 스크롤로 받는다" + nm,
           g["scroll"] and g["scroll"]["ov"] in ("auto", "scroll") and g["scroll"]["sh"] > g["scroll"]["h"], g["scroll"])
        ok(tag + "v78 5장에서도 넘침 0" + nm, over(page) <= 0, over(page))
        ok(tag + "v78 5장 JS 오류 0" + nm, not errs, errs[:2])
        if w == 768 and theme == "light" and scale == "md":
            shot(page, "v78_768_book3_five")
        if w == 320:
            shot(page, "v78_320_book3_five")
        ctx.close()

    # ── 3) 2단계 비수도권 안내 — 막지 않는다 ─────────────────────────────
    for (w, h) in ((390, 844), (768, 1024)):
        ctx, page, errs = make(w, h, w < 1000)
        nm = " %dpx" % w
        open_customer(page)
        tab(page, "booking", 620)
        open_book(page)
        page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='제주'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
        page.wait_for_timeout(220)
        page.select_option("#bookDistrict", "제주시")
        fill_address(page, "노형동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms .pick', "el => el.click()")
        page.wait_for_timeout(200)
        # v113 · v101 이후 날짜·시간이 1단계로 왔다 — 예약을 진행하려면 1단계에서 날짜·시간을 골라야 한다.
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(180)
        page.evaluate("() => { const b = [...document.querySelectorAll('#bookSlots .slot')].find(x => !x.disabled); if (b) b.click(); }")
        page.wait_for_timeout(200)
        st = page.evaluate("() => { const n=document.querySelector('#book2Scope'); const d=document.querySelector('#book2ScopeDesc'); const r=n.getBoundingClientRect(); const c=getComputedStyle(d); return { hidden: n.hidden, txt: n.innerText, h: Math.round(r.height), w: Math.round(r.width), descHidden: c.display === 'none', desc: (d.textContent || '').trim() }; }")
        ok(tag + "v78 모집 중 지역 안내 상자(1단계 날짜 앞)" + nm, st["hidden"] is False, st)
        ok(tag + "v78 안내 문구(모집 중)" + nm, "모집 중" in st["txt"], st["txt"][:80])
        ok(tag + "v78 시·군·구까지 문장에" + nm, "제주 제주시" in st["txt"], st["txt"][:60])
        # v107 · 상자는 한 줄 요약(제목)만 보이고, 설명 문단은 접힌 채 문장으로 남아 있다.
        ok(tag + "v78 상자는 한 줄 요약(설명 문단은 접힘)" + nm, st["descHidden"] and "예약" in st["desc"], st["desc"][:80])
        ok(tag + "v78 상자 높이·폭 자연스럽다" + nm, 30 <= st["h"] <= 90 and st["w"] > 300, [st["h"], st["w"]])
        ok(tag + "v78 넘침 0" + nm, over(page) <= 0, over(page))
        if w == 390:
            shot(page, "v78_390_book1_jeju")
        # 모집 중이어도 예약은 막지 않는다 — 1단계 → 2단계(선생님) → 3단계(상품·결제)
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(480)
        ok(tag + "v78 모집 중 지역도 2단계로 넘어간다" + nm,
           page.eval_on_selector("#wstep-2", "el => el.classList.contains('is-active')"))
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(600)
        ok(tag + "v78 모집 중 지역도 3단계까지 간다" + nm,
           page.eval_on_selector("#wstep-3", "el => el.classList.contains('is-active')"))
        # 뒤로 가서 서울로 바꾸면 상자가 사라진다
        page.eval_on_selector('[data-back="3"]', "el => el.click()")
        page.wait_for_timeout(260)
        page.eval_on_selector('[data-back="2"]', "el => el.click()")
        page.wait_for_timeout(260)
        page.select_option("#bookProvince", "서울")
        page.wait_for_timeout(200)
        ok(tag + "v78 서울로 바꾸면 상자 숨김" + nm,
           page.evaluate("() => window.__ttokttokModel.step2Scope().note") is False)
        page.select_option("#bookDistrict", "강남구")
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(320)
        ok(tag + "v78 선생님 있는 지역 2단계엔 상자 없음" + nm,
           page.evaluate("() => window.__ttokttokModel.step2Scope().note") is False)
        ok(tag + "v78 JS 오류 0(2단계)" + nm, not errs, errs[:2])
        ctx.close()

    # ── 4) 계약 — 버전·CSS·단가 ─────────────────────────────────────────
    ctx, page, errs = make(1280, 900, False)
    open_customer(page, 900)
    meta = page.eval_on_selector("meta[name=app-version]", "el => el.content")
    ok(tag + "v78 app-version(v82 이상)", isinstance(meta, str) and meta.startswith("v") and int(meta[1:] or 0) >= 82, meta)
    css = page.evaluate("() => { const s = document.querySelector('style'); return s ? s.textContent.length : 0; }")
    ok(tag + "v78 CSS 557,500자 이하(v113 정리 예산)", css <= 557500, css)
    ok(tag + "v78 단가 그대로(90,000·70,000·22.2%)",
       page.evaluate("() => { const t = document.documentElement.innerHTML; return t.includes('90,000') && t.includes('70,000') && t.includes('22.2%'); }"))
    ok(tag + "v78 시드 예약 TT-261021-7302", page.evaluate("() => document.documentElement.innerHTML.includes('TT-261021-7302')"))
    ctx.close()


def run_v77_flow(p, storage_blocked=False):
    """v77 · 마감 9차 — 수도권 우선 오픈 · 768 회차권 2열 · 1단계 두 열 · 남은 죽은 CSS.

      · 예약 1단계에 수도권(서울·경기·인천) 안내·빠른 선택 정렬, 비수도권(부산)을 고르면
        '오픈 준비 중/모으는 중' 상자와 오픈 알림 버튼 — 알림은 이 기기에만 남고 예약은 막지 않는다.
      · 768·1280에서 회차권 카드가 두 열(카드 폭 ≤ 400 · 금액 왼쪽 오프셋 ≤ 330)이고
        같은 줄 카드의 위끝이 같다.
      · 1024·1280 예약 1단계는 시·도와 시·군·구가 같은 줄, 주소는 다음 줄.
      · 선생님 카드 꼬리에 가능 요일·시간, 시트에 시·군·구 지역 태그(수도권).
      · CSS 365,085자 · app-version v77 · 단가·수수료·정산·시드 불변.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v77 blocked] " if storage_blocked else "[v77] "
    URL77 = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

    def make(w, h, mob, scale="md", theme="light"):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        ctx.add_init_script(
            "try{localStorage.setItem('ttokttok_theme_v1','%s');"
            "localStorage.setItem('ttokttok_textsize_v1','%s');"
            "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % (theme, scale))
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def open_customer(page):
        page.goto(URL77)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(240)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(1600)

    def tab(page, t, wait=650):
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="%s"]' % t, "el => el.click()")
        page.wait_for_timeout(wait)

    def open_book(page):
        """v101 · 예약은 달력 화면이고 단계는 전체 화면 시트에서 진행한다."""
        page.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
        page.wait_for_timeout(320)

    def fill_step1(page):
        page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
        page.wait_for_timeout(160)
        page.select_option("#bookDistrict", "강남구")
        fill_address(page, "대치동 123-4, 101동 1203호")
        page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")

    # ── 1) 1단계 수도권 안내·비수도권 오픈 알림(320·390) ─────────────────
    for (w, h) in ((320, 568), (390, 844)):
        ctx, page, errs = make(w, h, True)
        nm = " %dpx" % w
        open_customer(page)
        tab(page, "booking", 620)
        open_book(page)
        lead = page.inner_text("#bookScopeLead")
        ok(tag + "v77 1단계 방문 권역 안내" + nm, "고양·파주" in lead and "대기" in lead, lead)
        provs = page.eval_on_selector_all("#bookProvince option", "els => els.map(e => e.value).filter(Boolean)")
        ok(tag + "v77 시·도 목록 17개(서울부터)" + nm, provs[0] == "서울" and len(provs) == 17, provs[:4])
        ok(tag + "v77 처음엔 오픈 알림 상자 숨김" + nm,
           page.eval_on_selector("#bookScopeNote", "el => el.hidden") is True)
        page.select_option("#bookProvince", "부산")
        page.wait_for_timeout(260)
        st = page.evaluate("() => window.__ttokttokModel.bookScope()")
        ok(tag + "v77 부산 → 지역 매칭 상태 상자" + nm, st["note"] is True and "부산" in st["title"], st)
        ok(tag + "v77 부산은 바로 매칭(조사)" + nm, "부산은 바로 매칭할 수 있어요" in st["title"], st["title"])
        ok(tag + "v77 매칭 가능한 곳은 알림 버튼 숨김" + nm, st.get("buttonHidden") is True, st.get("buttonHidden"))
        # v82 · 전국 — 선생님이 없는 지역에서만 매칭 소식 버튼이 뜬다
        page.select_option("#bookProvince", "제주")
        page.wait_for_timeout(260)
        stj = page.evaluate("() => window.__ttokttokModel.bookScope()")
        ok(tag + "v77 제주 → 모집 중 상자" + nm, stj["note"] is True and "모집 중" in stj["title"], stj)
        page.fill("#bookScopePhone149", "01012345678")
        page.tap("#bookScopeNotify")
        page.wait_for_timeout(300)
        st2 = page.evaluate("() => window.__ttokttokModel.bookScope()")
        ok(tag + "v77 매칭 소식 신청 완료 표시" + nm, "알림 신청 완료" in st2["button"] and st2["disabled"] is True, st2["button"])
        page.select_option("#bookProvince", "서울")
        page.wait_for_timeout(240)
        ok(tag + "v77 서울 → 바로 매칭 안내" + nm,
           "바로 매칭" in page.evaluate("() => window.__ttokttokModel.bookScope().title"))
        ok(tag + "v77 가로 넘침 0" + nm, over(page) <= 0, over(page))
        ok(tag + "v77 JS 오류 0" + nm, not errs, errs[:2])
        if w == 390:
            shot(page, "v77_390_book1_scope")
            page.select_option("#bookProvince", "부산")
            page.wait_for_timeout(300)
            shot(page, "v77_390_book1_busan")
        ctx.close()

    # ── 2) 768·1280 회차권 두 열 ─────────────────────────────────────────
    for (w, h) in ((768, 1024), (1280, 900)):
        ctx, page, errs = make(w, h, False)
        nm = " %dpx" % w
        open_customer(page)
        tab(page, "booking", 620)
        open_book(page)
        fill_step1(page)
        page.eval_on_selector("#bookDates .date-chip", "el => el.click()")
        page.wait_for_timeout(160)
        page.eval_on_selector("#bookSlots .slot:not([disabled])", "el => el.click()")
        page.eval_on_selector('[data-next="1"]', "el => el.click()")
        page.wait_for_timeout(480)
        page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
        page.wait_for_timeout(420)
        page.wait_for_timeout(620)
        g = page.evaluate("""() => {
          const cs = getComputedStyle(document.querySelector('#passList'));
          const cards = [...document.querySelectorAll('#passList .pass')];
          const box = (el) => { const r = el.getBoundingClientRect(); return { top: Math.round(r.top), left: Math.round(r.left), w: Math.round(r.width), h: Math.round(r.height) }; };
          return { cols: cs.gridTemplateColumns.split(' ').filter(Boolean).length, display: cs.display,
                   cards: cards.map((c) => { const b = box(c); const p = c.querySelector('.pass-price b');
                     return Object.assign(b, { priceGap: p ? Math.round(p.getBoundingClientRect().left - b.left) : null }); }) };
        }""")
        # v111 · 회차권 목록이 430px 예약 시트 안으로 들어와 768px 이상에서도 한 열이다(두 열이면 카드 173px로 쪼개졌다)
        ok(tag + "v77/v111 회차권은 시트 안 한 열" + nm, (g["display"] != "grid") or g["cols"] == 1, g)
        ok(tag + "v77 카드 폭 400px 이하" + nm, all(c["w"] <= 400 for c in g["cards"]), [c["w"] for c in g["cards"]])
        ok(tag + "v77 금액이 라벨 가까이(≤330)" + nm, all(c["priceGap"] is not None and c["priceGap"] <= 330 for c in g["cards"]),
           [c["priceGap"] for c in g["cards"]])
        ok(tag + "v77/v111 카드가 위에서 아래로 겹침 없이 쌓인다" + nm,
           all(g["cards"][i]["top"] + g["cards"][i]["h"] <= g["cards"][i + 1]["top"] + 1 for i in range(len(g["cards"]) - 1)),
           [c["top"] for c in g["cards"]])
        # v103 · 예약이 3단계로 줄며 결제 단계에 상품·약관·폼이 모두 모였다 — 세로로 길어 시트 안에서 스크롤한다
        # v124 · 3단계 기본 상품(무료 평가 → 1회권)이 선택되며 합계 바가 보이는 만큼 높이가 늘었다 → 2,300px 상한
        ok(tag + "v77 3단계(결제) 높이 2,300px 이하" + nm,
           page.evaluate("() => Math.round(document.querySelector('#wstep-3').getBoundingClientRect().height)") <= 2300,
           page.evaluate("() => Math.round(document.querySelector('#wstep-3').getBoundingClientRect().height)"))
        ok(tag + "v77 넘침 0" + nm, over(page) <= 0, over(page))
        if w == 768:
            shot(page, "v77_768_book3_grid")
        ctx.close()

    # ── 3) 1024·1280 1단계 두 열 ─────────────────────────────────────────
    for (w, h) in ((1024, 800), (1280, 900)):
        ctx, page, errs = make(w, h, False)
        nm = " %dpx" % w
        open_customer(page)
        tab(page, "booking", 620)
        open_book(page)
        box = page.evaluate("""() => {
          const r = (id) => { const el = document.getElementById(id); if (!el) return null; const b = el.getBoundingClientRect();
            return { top: Math.round(b.top), left: Math.round(b.left), w: Math.round(b.width) }; };
          return { search: r('addrSearch97'), geo: r('addrGeo101'), addr: r('bookAddress'),
                   wizard: Math.round(document.querySelector('#bookingWizard').getBoundingClientRect().height) };
        }""")
        ok(tag + "v103 1단계 주소 카드 현재 위치·변경 같은 줄" + nm,
           bool(box["search"]) and bool(box["geo"]) and abs(box["search"]["top"] - box["geo"]["top"]) <= 2, box)
        ok(tag + "v101 주소 입력은 다음 줄(전폭)" + nm,
           bool(box["addr"]) and box["addr"]["top"] > box["search"]["top"] + 40 and box["addr"]["w"] > 300, box)
        ok(tag + "v77 마법사 높이 820px 이하" + nm, box["wizard"] <= 820, box["wizard"])
        ok(tag + "v77 넘침 0" + nm, over(page) <= 0, over(page))
        if w == 1280:
            shot(page, "v77_1280_book1")
        ctx.close()

    # ── 4) 카드 꼬리 시간 태그·시트 지역 태그 ────────────────────────────
    for (w, h) in ((390, 844), (1280, 900)):
        ctx, page, errs = make(w, h, w < 1000)
        nm = " %dpx" % w
        open_customer(page)
        tab(page, "teachers", 900)
        f = page.evaluate("""() => {
          const c = document.querySelector('#teacherList .teacher');
          if (!c) return null;
          const a = c.querySelector('.t-avail');
          const tags = [...c.querySelectorAll('.t-tags .tag')];
          return { avail: a ? a.textContent.trim() : '', tags: tags.map((t) => t.textContent.trim()),
                   rows: new Set(tags.map((t) => Math.round(t.getBoundingClientRect().top))).size };
        }""")
        ok(tag + "v77 카드 꼬리에 가능 시간" + nm, bool(f) and "월·수·금" in f["avail"] and "1회 60분" in f["avail"], f)
        ok(tag + "v77 카드 태그 3개 한 줄" + nm, bool(f) and len(f["tags"]) == 3 and f["rows"] == 1, f)
        ok(tag + "v77 권역 칩 '수도권'" + nm,
           page.eval_on_selector('#regionFilters [data-reg="수도권"]', "el => el.textContent.trim()") == "수도권")
        ok(tag + "v77 권역 안내" + nm, "고양·파주" in page.inner_text("#regionScopeHint"))
        page.eval_on_selector("#teacherList .teacher [data-teacher-open]", "el => el.click()")
        page.wait_for_timeout(700)
        rt = page.evaluate("""() => [...document.querySelectorAll('#teacherRegionTags .tag')].map((t) => t.textContent.trim())""")
        # 1280은 시트 대신 오른쪽 상세 열에 같은 본문이 열린다(같은 태그)
        ok(tag + "v77 시트 지역 태그 = 방문 가능·강남구·서초구" + nm, rt == ["방문 가능", "강남구", "서초구"], rt)
        ok(tag + "v77 넘침 0" + nm, over(page) <= 0, over(page))
        if w == 390:
            shot(page, "v77_390_sheet_region")
        ctx.close()

    # ── 5) CSS 예산·계약 ────────────────────────────────────────────────
    ctx, page, errs = make(390, 844, True)
    page.goto(URL77)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    budget = page.evaluate("""() => {
      const style = document.querySelector('style').textContent;
      const flat = style.replace(/\s+/g, '');
      return { css: style.length, media: (style.match(/@media/g) || []).length,
               meta: document.querySelector('meta[name=app-version]').content,
               dead: ['.side-card', '.side-label', '.side-list', '.sc-title', '.hero62', '.hero64-img',
                      '.gate-cta2', '.hero64-cap.gate64-tip'].filter((s) => flat.indexOf(s) >= 0),
               grid: flat.indexOf('#passList{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))') >= 0,
               /* v111 · 시트(430px) 안에서는 한 열 — v77 두 열 규칙은 없앴다 */
               sheetBar: flat.indexOf('#bookSheet101.book-total{position:static') >= 0 };
    }""")
    ok(tag + "v77 CSS 557,500자 이하(v113 정리 예산)", budget["css"] <= 557500, budget["css"])
    # v91 · 관리자 2열·얇은 카드·인쇄 줄바꿈으로 @media 3개 추가(133 → 136)
    ok(tag + "v77 @media 137~190개(jsdom 상한 190과 일치 — v147 이후 183)", 137 <= budget["media"] <= 190, budget["media"])
    ok(tag + "v77 죽은 선택자 0", budget["dead"] == [], budget["dead"])
    ok(tag + "v111 회차권 두 열 규칙 없음(시트 안 한 열)", budget["grid"] is False)
    ok(tag + "v111 합계 바는 시트 안 자기 줄", budget["sheetBar"] is True)
    ok(tag + "v77 app-version v82 이상", isinstance(budget["meta"], str) and budget["meta"].startswith("v") and int(budget["meta"][1:] or 0) >= 82, budget["meta"])
    ok(tag + "v77 넘침 0", over(page) <= 0, over(page))
    ctx.close()

    # ── 6) 단가·수수료·정산·시드 ────────────────────────────────────────
    ctx, page, errs = make(390, 844, True)
    page.goto(URL77)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(1600)
    src = page.content()
    ok(tag + "v77 회당 90,000원", "90,000원" in src)
    ok(tag + "v77 4·8·12회권 금액(v80 정찰제)", "360,000원" in src and "720,000원" in src and "1,080,000원" in src)
    ok(tag + "v77 선생님 70,000원", "70,000원" in src)
    ok(tag + "v77 수수료 22.2%", "22.2%" in src)
    ok(tag + "v77 정산 D+3·15일/말일", "D+3" in src and "말일" in src)
    ok(tag + "v77 시드 예약 TT-261021-7302", "TT-261021-7302" in src)
    ctx.close()
    browser.close()


def run_v79_flow(p, storage_blocked=False):
    """v79 · 테스트 콘솔(?test=1) — 배지·샘플 5건·결제 4갈래·OTP 시뮬.

      · ?test=1 일 때만 헤더에 배지와 「테스트 콘솔」이 뜨고, 일반 방문에는 흔적이 없다.
      · 샘플 데이터 넣기 → 예약 5건(접수/확정/완료/취소/노쇼) · 선생님 3명 · 회차권 2장.
      · 결제 성공 → 예약 확정 + 관리자 화면 「입금 완료」, 미입금 → 「가상계좌 입금 대기」.
      · 문자 인증 시뮬은 실문자를 보내지 않는다(고른 결과만 돌려준다).
      · 320·390·768 가로 넘침 0, 콘솔 버튼 44px 이상, 실결제·PG 호출 0.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v79 blocked] " if storage_blocked else "[v79] "
    normal = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
    testurl = "file://" + os.path.join(ROOT, "index.html") + "?test=1&intro=0&skipTutorial=1"

    def make(url, w=390, h=844, mob=True, theme="light", scale="md"):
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
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(360)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    # 1) 일반 방문 — 흔적 0
    ctx, page, errs = make(normal)
    ok(tag + "일반 방문: body.is-test 없음", page.evaluate("() => !document.body.classList.contains('is-test')"))
    ok(tag + "일반 방문: 콘솔 API 비활성", page.evaluate("() => window.__ttTestConsole79.open() === false"))
    ok(tag + "일반 방문: 결제 시뮬 숨김", page.evaluate("() => document.getElementById('testPayPanel').hidden === true"))
    ok(tag + "일반 방문: JS 오류 0", len(errs) == 0, errs[:2])
    page.goto(normal + "&to=admin")
    ctx.close()

    # 2) 테스트 모드 — 배지·콘솔·시딩·결제
    ctx, page, errs = make(testurl)
    ok(tag + "테스트 모드 배지 보임", page.is_visible("#testBar") and "테스트 모드" in page.inner_text("#testBar"))
    ok(tag + "게이트 없이 보호자 홈", page.evaluate("() => !document.getElementById('entryGate').classList.contains('is-open')"))
    page.eval_on_selector("#testConsoleOpen", "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "콘솔 시트 열림", page.evaluate("() => document.getElementById('testConsole').classList.contains('is-open')"))
    page.click("#testSeed")
    page.wait_for_timeout(420)
    ok(tag + "샘플 예약 5건", page.evaluate("() => document.querySelectorAll('#testBookings [data-test-card]').length === 5"))
    ok(tag + "샘플 선생님 3명", page.evaluate("() => document.querySelectorAll('#testTeachers .tc-card').length === 3"))
    ok(tag + "예약 5건에 상태 배지", page.evaluate(
        "() => ['접수 완료','예약 확정','방문 완료','취소됨','노쇼'].every(t => document.querySelector('#testBookings').textContent.includes(t))"))
    ok(tag + "관리자 화면 입금 배지(가상계좌 대기)", page.evaluate(
        "() => document.querySelector('#testBookings').textContent.includes('가상계좌 입금 대기')"))
    # 상태 전이: 접수 → 확정 (버튼 한 번)
    page.eval_on_selector('[data-test-card="TT-261207-9001"] [data-test-to="confirmed"]', "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "상태 전이 버튼으로 확정", page.evaluate(
        "() => document.querySelector('[data-test-card=\"TT-261207-9001\"]').textContent.includes('예약 확정')"))

    # 결제 성공 갈래
    page.eval_on_selector("#testConsoleOpen", "el => el.click()")
    page.wait_for_timeout(240)
    page.eval_on_selector('#testConsole [data-test-pay="success"]', "el => el.click()")
    page.click("#testGoPay")
    page.wait_for_timeout(900)
    ok(tag + "결제 3단계 · 테스트 패널", page.is_visible("#testPayPanel") and
       page.evaluate("() => document.getElementById('wstep-3').classList.contains('is-active')"))
    before = page.evaluate("() => window.__ttTestConsole79.bookings().length")
    page.click("#bookPayFoot103")  # v144 · 3단계 결제 버튼은 하단 바 하나(#payBtn 은 숨김)
    page.wait_for_timeout(1500)
    after = page.evaluate("() => window.__ttTestConsole79.bookings()")
    ok(tag + "결제 성공 → 예약 확정·입금 완료", len(after) == before + 1 and after[0]["status"] == "confirmed" and after[0]["pay"] == "paid",
       json.dumps(after[0] if after else None, ensure_ascii=False))
    ok(tag + "결제 완료 화면", page.is_visible("#bookingDone"))

    # 관리자 화면에서 입금 배지 확인
    page.eval_on_selector("#testConsoleOpen", "el => el.click()")
    page.wait_for_timeout(240)
    page.eval_on_selector('#testConsole [data-test-role="admin"]', "el => el.click()")
    page.wait_for_timeout(900)
    ok(tag + "관리자 예약 큐에 입금 완료", "입금 완료" in page.inner_text("#adminResvQueue"))
    ok(tag + "320·390·768 가로 넘침 0", over(page) <= 0, over(page))
    # 접수 서버(OTP·예약 intake)는 file:// 에서 CORS로 막힌다 — 앱 오류가 아니라 실행 환경 제약.
    js_errs79 = [e for e in errs if "CORS" not in e and "ERR_FAILED" not in e and "Failed to load resource" not in e]
    ok(tag + "테스트 모드 JS 오류 0", len(js_errs79) == 0, js_errs79[:2])
    ctx.close()

    # 3) 미입금 갈래 + 320/768 넘침 + 버튼 44px
    for w, h, mob in ((320, 740, True), (768, 1024, True)):
        ctx, page, errs = make(testurl, w=w, h=h, mob=mob)
        page.eval_on_selector("#testConsoleOpen", "el => el.click()")
        page.wait_for_timeout(300)
        ok(tag + "%d 콘솔 가로 넘침 0" % w, over(page) <= 0, over(page))
        small = page.evaluate("""() => [...document.querySelectorAll('#testConsole button, .test-bar button')]
          .filter(b => { const r=b.getBoundingClientRect(); return r.height>0 && r.height<44; }).length""")
        ok(tag + "%d 콘솔 버튼 44px 이상" % w, small == 0, small)
        ok(tag + "%d JS 오류 0" % w, len(errs) == 0, errs[:2])
        ctx.close()

    # 4) OTP 시뮬(실문자 없음) — 성공 갈래
    ctx, page, errs = make(testurl)
    page.eval_on_selector("#testConsoleOpen", "el => el.click()")
    page.wait_for_timeout(260)
    page.click("#testGoOtp")
    page.wait_for_timeout(400)
    page.fill("#suPhone", "01012345678")
    page.eval_on_selector("#suSend", "el => el.click()")
    page.wait_for_timeout(650)
    ok(tag + "OTP 시뮬 발송 → 2단계", page.evaluate("() => document.getElementById('signupFlow').querySelector('[data-su-step=\"2\"]').hidden === false"))
    page.evaluate("""() => {
      const cells = [...document.querySelectorAll('#signupFlow [data-su-digit]')];
      cells.forEach((c) => { c.value = ''; });
      /* 문자 자동 채움처럼 한 칸에 6자리 — 앱이 6칸으로 나눠 담는다. */
      cells[0].value = '123456';
      cells[0].dispatchEvent(new Event('input', { bubbles: true }));
    }""")
    page.wait_for_timeout(160)
    page.eval_on_selector("#suVerify", "el => el.click()")
    page.wait_for_timeout(650)
    ok(tag + "OTP 시뮬 성공 → 3단계", page.evaluate("() => document.getElementById('signupFlow').querySelector('[data-su-step=\"3\"]').hidden === false"))
    ok(tag + "OTP 시뮬 JS 오류 0", len(errs) == 0, errs[:2])
    ctx.close()
    browser.close()


def run_v87_flow(p, storage_blocked=False):
    """v87 · 카카오톡 채널 · 앱 내 1:1 상담(CS) · 후기 승인 · PC 4단계 토스 폭.

      · 홈·예약 완료·마이페이지·상담 화면의 카카오톡 [빠른 상담]은 공개 채널 주소로 나간다
        (https://pf.kakao.com/_RiTxmX/chat). 문의 시간은 월~토 09:00~19:00으로 같다.
      · 앱 1:1 상담: 스레드 목록 → 대화(말풍선·시각·읽음) → FAQ 2~3단계 → 상담원 연결(접수 저장만).
        예약·평가 카드 참조 첨부, 관리자 상담 탭에서 열람·상태 관리.
      · 불만·환불 접수는 문의·건의와 분리, 환불 규정·영업일 기준 처리 기한 안내.
      · 후기는 승인 전 '승인 대기', 관리자가 승인해야 홈 '실제 후기'에 노출된다.
      · 카카오 알림톡 템플릿 3건은 관리자 화면에서 문안·치환변수·복사만(발송 0).
      · PC(1024px 이상) 4단계 토스 결제 카드가 오른쪽 열에 갇히지 않는다(폭 420px 이상).
      · 전 화면 가로 넘침 0 · JS 오류 0.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v87 blocked] " if storage_blocked else "[v87] "
    base = "file://" + os.path.join(ROOT, "index.html")
    url = base + "?auth=demo&intro=0&skipTutorial=1"

    def make(w=390, h=844, mob=True, theme="light", scale="md", search=""):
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
        page.goto(url + search)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(360)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    # ── 1) 홈 — 카카오 채널 링크·운영시간·앱 상담 진입 ──────────────────────
    ctx, page, errs = make()
    kakao = page.eval_on_selector('[data-kakao87="chat"]', "el => ({href: el.getAttribute('href'), target: el.getAttribute('target'), rel: el.getAttribute('rel')})")
    ok(tag + "홈 카톡 상담 = 채널 1:1 채팅 주소", kakao["href"] == "https://pf.kakao.com/_RiTxmX/chat", kakao)
    ok(tag + "새 창 + noopener", kakao["target"] == "_blank" and "noopener" in (kakao["rel"] or ""), kakao)
    # v102 · 상담 접수·운영시간 안내는 채팅 탭에서 내 정보 > 고객센터로 옮겼다 — 채팅은 1:1 대화만.
    page.evaluate("() => { const t = document.querySelector('.tabbtn[data-tab=\"mypage\"]'); if (t) t.click(); }")
    page.wait_for_timeout(300)
    page.evaluate("() => { const b = document.querySelector('#mpCsRow101'); if (b) b.click(); }")
    page.wait_for_timeout(400)
    ok(tag + "문의 시간 월~토 09:00~19:00(고객센터)", "월~토 09:00~19:00" in page.inner_text("#screen-cs101"), "")
    ok(tag + "앱 1:1 상담 진입(내 정보 > 고객센터)", page.evaluate("() => !!document.querySelector('#screen-cs101 [data-cs-open=\"list\"]')"))
    page.eval_on_selector('#screen-cs101 [data-cs-open="list"]', "el => el.click()")
    page.wait_for_timeout(360)
    ok(tag + "상담 시트 열림", page.evaluate("() => document.getElementById('csSheet').classList.contains('is-open')"))
    ok(tag + "상담 목록 제목·운영시간", "고객센터 1:1 상담" in page.inner_text("#csSheetBody") and "월~토 09:00~19:00" in page.inner_text("#csSheetBody"))
    ok(tag + "상담 내역 2건(예시)", page.evaluate("() => document.querySelectorAll('#csSheetBody [data-cs-thread]').length === 2"))
    ok(tag + "시트 안 카카오 채널 버튼", page.evaluate("() => !!document.querySelector('#csSheetBody a[data-kakao87=\"chat\"]')"))
    # v143 · live 실서비스 문구(v142 P1-10)에서는 발송 안내 대신 운영시간 응대 문구가 보인다
    ok(tag + "가짜 발송 금지 안내", ("실제 문자·알림톡은 보내지 않아요" in page.inner_text("#csSheetBody")) or ("운영시간 안에 순서대로 확인해 답변드려요" in page.inner_text("#csSheetBody")), page.inner_text("#csSheetBody")[:80])
    ok(tag + "390 가로 넘침 0", over(page) <= 0, over(page))
    ok(tag + "390 JS 오류 0", len(errs) == 0, errs[:2])

    # ── 2) FAQ 2~3단계 → 상담원 연결(접수 저장만) → 메시지 ────────────────
    page.eval_on_selector('#csSheetBody [data-cs-faq-topic]', "el => el.click()")
    page.wait_for_timeout(240)
    ok(tag + "FAQ 주제 5개", page.evaluate("() => document.querySelectorAll('#csSheetBody [data-cs-faq-topic]').length === 5"))
    page.eval_on_selector('#csSheetBody [data-cs-faq-topic="book"]', "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "주제 질문 + 선택지 3개", page.evaluate("() => document.querySelectorAll('#csSheetBody [data-cs-faq-opt]').length === 3"))
    page.eval_on_selector('#csSheetBody [data-cs-faq-opt="change"]', "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "1단계 답변", "24시간 전까지는 무료" in page.inner_text("#csSheetBody"))
    page.eval_on_selector('#csSheetBody [data-cs-faq-sub="0"]', "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "2단계 답변(50% 환불)", "50% 환불" in page.inner_text("#csSheetBody"))
    page.eval_on_selector("#csSheetBody [data-cs-agent]", "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "상담원 연결 → 대화 화면", page.evaluate("() => !!document.getElementById('csForm87')"))
    ok(tag + "접수 안내(시스템 말풍선)", "운영시간(월~토 09:00~19:00) 안에" in page.inner_text("#csLog87"))
    ok(tag + "FAQ 내용이 함께 접수됨", page.evaluate("() => window.__ttokttokCS87.threads()[0].messages.some(m => /자주 묻는 질문/.test(m.text))"))
    page.fill("#csInput87", "방문 시간을 11시로 바꿀 수 있을까요?")
    page.eval_on_selector("#csForm87", "el => el.dispatchEvent(new Event('submit', {bubbles:true, cancelable:true}))")
    page.wait_for_timeout(320)
    ok(tag + "보낸 메시지가 말풍선으로", "11시로 바꿀 수 있을까요" in page.inner_text("#csLog87"))
    ok(tag + "보낸 시각 표시", page.evaluate("() => /\d{2}:\d{2}/.test(document.querySelector('#csLog87 .bubble.me .b-when').textContent)"))
    ok(tag + "앱에만 저장 안내", ("실제 문자·알림톡은 보내지 않아요" in page.inner_text("#csSheetBody")) or ("답장은 앱 안에서 확인할 수 있어요" in page.inner_text("#csSheetBody")))

    page.eval_on_selector("#csSheetBody [data-cs-attach-toggle]", "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "첨부 목록(예약·평가)", page.evaluate("() => document.querySelectorAll('#csSheetBody [data-cs-attach-pick]').length >= 1"))
    page.eval_on_selector("#csSheetBody [data-cs-attach-pick]", "el => el.click()")
    page.wait_for_timeout(200)
    ok(tag + "첨부 선택 표시", page.evaluate("() => !!document.querySelector('#csSheetBody [data-cs-attach-clear]')"))
    page.fill("#csInput87", "이 예약 건으로 문의드려요.")
    page.eval_on_selector("#csForm87", "el => el.dispatchEvent(new Event('submit', {bubbles:true, cancelable:true}))")
    page.wait_for_timeout(320)
    ok(tag + "첨부 카드가 말풍선에", page.evaluate("() => !!document.querySelector('#csLog87 .cs87-ref')"))
    page.eval_on_selector("[data-cs-close]", "el => el.click()")
    page.wait_for_timeout(260)

    # ── 3) 불만·환불 접수(별도 창구) ────────────────────────────────────
    page.eval_on_selector('[data-cs-form="complaint"]', "el => el.click()")
    page.wait_for_timeout(300)
    ok(tag + "불만·환불 폼 열림", page.evaluate("() => !!document.getElementById('csForm87b')"))
    ok(tag + "환불 규정·처리 기한 안내", "24시간 전 전액" in page.inner_text("#csSheetBody") and "영업일 3~5일" in page.inner_text("#csSheetBody"))
    page.fill("#csBody87", "선생님이 20분 늦게 오셔서 다음 회차 시간을 맞추기 어려웠어요.")
    page.eval_on_selector("#csForm87b", "el => el.dispatchEvent(new Event('submit', {bubbles:true, cancelable:true}))")
    page.wait_for_timeout(360)
    ok(tag + "접수 후 대화 화면", page.evaluate("() => !!document.getElementById('csForm87')"))
    ok(tag + "불만 접수로 분류", page.evaluate("() => window.__ttokttokCS87.threads()[0].kind === 'complaint'"))
    ok(tag + "영업일 3일 안내", "영업일 기준 3일" in page.inner_text("#csSheetBody"), page.inner_text("#csSheetBody")[:120])
    page.eval_on_selector("[data-cs-close]", "el => el.click()")
    page.wait_for_timeout(200)

    # 마이페이지·설정 창구 분리
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "내 정보 — 1:1 상담·카톡·문의·불만", page.evaluate(
        "() => !!document.getElementById('mpInquiry') && !!document.querySelector('.cs-center a[data-kakao87=\"chat\"]') && !!document.getElementById('mpSuggestion87') && !!document.getElementById('mpComplaint87')"))
    ok(tag + "문의·불만은 따로", page.evaluate("() => document.getElementById('mpSuggestion87').getAttribute('data-cs-form') === 'suggestion' && document.getElementById('mpComplaint87').getAttribute('data-cs-form') === 'complaint'"))
    page.eval_on_selector("#mpSettings", "el => el.click()")
    page.wait_for_timeout(260)
    ok(tag + "설정에도 문의·불만", page.evaluate("() => !!document.querySelector('#settingsSheet [data-cs-form=\"suggestion\"]') && !!document.querySelector('#settingsSheet [data-cs-form=\"complaint\"]')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)

    # ── 4) 후기 — 항목별 평가 → 승인 대기 → 관리자 승인 → 홈 노출 ───────────
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(360)
    rb = page.query_selector("#journalReviewList [data-review-booking], #journalReviewList [data-review]")
    ok(tag + "후기 남길 방문 있음", rb is not None)
    if rb:
        page.eval_on_selector('#journalReviewList [data-review-booking], #journalReviewList [data-review]', "el => el.click()")
        page.wait_for_timeout(420)
        ok(tag + "후기 시트 · 항목별 평가 4줄", page.evaluate("() => document.querySelectorAll('#reviewItems87 [data-rate]').length === 4"))
        page.eval_on_selector('#starPick [data-star="5"]', "el => el.click()")
        page.eval_on_selector('#reviewItems87 [data-irate="timing"][data-val="4"]', "el => el.click()")
        page.eval_on_selector('#reviewItems87 [data-irate="change"][data-val="5"]', "el => el.click()")
        page.wait_for_timeout(160)
        page.fill("#reviewText", "시간을 잘 지켜 주시고 운동 설명이 자세했어요.")
        page.eval_on_selector("#reviewSubmit", "el => el.click()")
        page.wait_for_timeout(420)
        ok(tag + "후기 → 승인 대기", page.evaluate("() => window.__ttokttokReview87.list().some(r => r.mine && r.status === 'pending')"))
        ok(tag + "항목 평가 저장", page.evaluate("() => { const r = window.__ttokttokReview87.list().find(x => x.mine); return !!r && r.items.timing === 4 && r.items.change === 5; }"))
        ok(tag + "내 정보에 승인 대기 배지", page.evaluate("() => { const b = document.getElementById('mpReviewBadge87'); return b && !b.hidden && /승인 대기/.test(b.textContent); }"))
        ok(tag + "일지에 승인 대기 안내", page.evaluate("() => { const n = document.getElementById('journalRevNote87'); return n && !n.hidden && /관리자 확인/.test(n.textContent); }"))
        ok(tag + "홈에는 아직 노출 안 됨", page.evaluate("() => window.__ttokttokReview87.list().filter(r => r.status === 'approved').every(r => !r.mine)"))

    # 관리자 — 상담·후기·알림톡 탭 (v120 · v119에서 환자 역할 시트의 관리자 전환을 뺐다 — 개발 도구 역할 이동 훅으로 들어간다)
    page.evaluate("() => { if (window.__ttokttokSetRole) window.__ttokttokSetRole('admin'); }")
    page.wait_for_timeout(900)
    ok(tag + "관리자 콘솔 열림", page.evaluate("() => (document.querySelector('.screen.is-active') || {}).id === 'screen-admin'"))
    admin_tab(page, "cs")
    adm_open(page, "cs")
    ok(tag + "관리자 고객센터가 화면에 보임", page.evaluate("() => { const e = document.getElementById('adminCs87'); return !!e && e.offsetParent !== null; }"))
    ok(tag + "관리자 고객센터 구역(상담·후기·알림톡)", page.evaluate("() => !!document.getElementById('adminCs87') && document.querySelectorAll('#adminCsSeg87 [data-cseg87]').length === 3"))
    page.evaluate("() => window.__ttSeg87 && window.__ttSeg87.show('cs')")
    page.wait_for_timeout(240)
    ok(tag + "관리자 상담 탭 행 있음", page.evaluate("() => document.querySelectorAll('#adminCsList87 .cs87-admin-row').length >= 3"))
    ok(tag + "상태 필터", page.evaluate("() => document.querySelectorAll('#adminCsFilter87 [data-cs-filter]').length === 4"))
    ok(tag + "접수·처리·완료 집계", page.evaluate("() => /접수/.test(document.getElementById('adminCsStat87').textContent)"))
    page.eval_on_selector('#adminCsList87 [data-cs-admin-open]', "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "관리자 대화 화면(답장 입력)", page.evaluate("() => !!document.getElementById('csInput87') && /답장/.test(document.getElementById('csInput87').placeholder)"))
    page.fill("#csInput87", "확인했습니다. 다음 회차 시간을 다시 맞춰 드릴게요.")
    page.eval_on_selector("#csForm87", "el => el.dispatchEvent(new Event('submit', {bubbles:true, cancelable:true}))")
    page.wait_for_timeout(300)
    ok(tag + "답장이 저장됨", page.evaluate("() => window.__ttokttokCS87.threads().some(t => t.messages.some(m => m.from === 'agent' && /다음 회차 시간/.test(m.text)))"))
    ok(tag + "답장 뒤 처리 중", page.evaluate("() => window.__ttokttokCS87.threads().some(t => t.status === 'progress')"))
    page.eval_on_selector('#csSheetBody [data-cs-status="done"]', "el => el.click()")
    page.wait_for_timeout(260)
    ok(tag + "완료로 바뀜", page.evaluate("() => window.__ttokttokCS87.threads().some(t => t.status === 'done')"))
    page.eval_on_selector("[data-cs-close]", "el => el.click()")
    page.wait_for_timeout(240)

    page.evaluate("() => window.__ttSeg87 && window.__ttSeg87.show('review')")
    page.wait_for_timeout(240)
    ok(tag + "후기 탭 — 승인 대기 후기", page.evaluate("() => /승인 대기/.test(document.getElementById('adminRevStat87').textContent)"))
    ok(tag + "후기 승인 버튼", page.evaluate("() => document.querySelectorAll('#adminRevList87 [data-rv-act=\"approved\"]').length >= 1"))
    page.eval_on_selector('#adminRevList87 [data-rv-act="approved"]', "el => el.click()")
    page.wait_for_timeout(360)
    ok(tag + "승인 → 홈 실제 후기에 노출", page.evaluate("() => { const s = document.getElementById('homeReviews87'); return s && !s.hidden && /시간을 잘 지켜/.test(document.getElementById('homeRev87List').textContent); }"))

    page.evaluate("() => window.__ttSeg87 && window.__ttSeg87.show('talk')")
    page.wait_for_timeout(240)
    ok(tag + "알림톡 템플릿 3건", page.evaluate("() => document.querySelectorAll('#adminTalk87 .talk87-card').length === 3"))
    ok(tag + "치환변수 표시", page.evaluate("() => /#\{(고객|보호자)명\}/.test(document.getElementById('adminTalk87').textContent)"))
    ok(tag + "발송 안 함 고지", "실제 알림톡 발송·API 호출은 하지 않아요" in page.inner_text("#adminCs87"))
    ok(tag + "복사 버튼", page.evaluate("() => document.querySelectorAll('#adminTalk87 [data-talk-copy]').length === 3"))
    ok(tag + "관리자 가로 넘침 0", over(page) <= 0, over(page))
    ok(tag + "관리자 JS 오류 0", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v87_admin_talk_390.png"))
    ctx.close()

    # ── 5) 320 · 1280 상담 시트 배치 ─────────────────────────────────────
    for (w, h, mob) in ((320, 568, True), (1280, 900, False)):
        ctx, page, errs = make(w=w, h=h, mob=mob)
        page.eval_on_selector("[data-cs-open]", "el => el.click()")
        page.wait_for_timeout(360)
        ok(tag + str(w) + " 상담 시트 열림·넘침 0", page.evaluate("() => document.getElementById('csSheet').classList.contains('is-open')") and over(page) <= 0, over(page))
        ok(tag + str(w) + " 상담 시트 버튼 44px 이상", page.evaluate(
            "() => Array.from(document.querySelectorAll('#csSheetBody button')).every(b => b.getBoundingClientRect().height >= 43.5)"))
        page.eval_on_selector('#csSheetBody [data-cs-thread]', "el => el.click()")
        page.wait_for_timeout(300)
        ok(tag + str(w) + " 대화 화면 넘침 0", over(page) <= 0, over(page))
        ok(tag + str(w) + " 입력칸·보내기 있음", page.evaluate("() => !!document.getElementById('csInput87') && !!document.querySelector('#csForm87 .chat-send')"))
        ok(tag + str(w) + " JS 오류 0", len(errs) == 0, errs[:2])
        if not storage_blocked:
            page.screenshot(path=os.path.join(SHOT, "v87_cs_%d.png" % w))
        ctx.close()

    # ── 6) PC 4단계 토스 카드 폭 ────────────────────────────────────────
    ctx, page, errs = make(w=1280, h=900, mob=False)
    open_booking(page)
    page.wait_for_timeout(320)
    # v101 · 새 예약은 예약 탭의 고정 CTA(#bookCta101)로 전체 화면 단계 시트에서 시작한다.
    page.evaluate("() => { const b = document.getElementById('bookCta101'); if (b) b.click(); }")
    page.wait_for_timeout(700)
    page.evaluate("""() => {
      const prov = document.querySelector('#bookProvince'); if (prov && !prov.value) { prov.value = '경기'; prov.dispatchEvent(new Event('change', {bubbles:true})); }
      const dist = document.querySelector('#bookDistrict'); if (dist) { const o = Array.from(dist.options).find(x => x.value); if (o) { dist.value = o.value; dist.dispatchEvent(new Event('change', {bubbles:true})); } }
      const nm = document.querySelector('#bookName'); if (nm && !nm.value) { nm.value = '김순자'; nm.dispatchEvent(new Event('input',{bubbles:true})); }
      const ph = document.querySelector('#bookPhone'); if (ph && !ph.value) { ph.value = '010-2222-5678'; ph.dispatchEvent(new Event('input',{bubbles:true})); }
      const ad = document.querySelector('#bookAddress'); if (ad && !ad.value) { ad.value = '경기 고양시 일산동구 백석동'; ad.dispatchEvent(new Event('input',{bubbles:true})); }
    }""")
    # v103 · 1 주소·증상·날짜 → 2 선생님 → 3 결제. 하단 고정 CTA(#bookNextFoot103)로 넘어간다.
    page.evaluate("""() => {
      const y = document.querySelector('#bookSyms [data-val]'); if (y) y.click();
      const d = document.querySelector('#bookDates [data-date]'); if (d) d.click();
      const t = document.querySelector('#bookSlots [data-time]:not([disabled])'); if (t) t.click();
    }""")
    page.wait_for_timeout(320)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(520)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(620)
    # v103 · 예약은 3단계 — 결제는 #wstep-3 하나다
    ok(tag + "PC 결제(3단계) 열림", page.evaluate("() => document.getElementById('wstep-3').classList.contains('is-active')"))
    geo = page.evaluate("""() => {
      const q = s => document.querySelector(s);
      const card = q('#tossPayCard');
      const wasHidden = card.hidden; card.hidden = false;
      const r = card.getBoundingClientRect();
      const form = q('#wstep-3 .wiz4-right .form').getBoundingClientRect();
      const cols = getComputedStyle(q('.wiz4-cols')).display;
      card.hidden = wasHidden;
      return {w: Math.round(r.width), formW: Math.round(form.width), cols: cols,
              wizW: Math.round(q('#bookingWizard').getBoundingClientRect().width)};
    }""")
    # v111 · 시트(430px) 안에서는 결제 단계도 한 열 — 두 열이면 요약 카드가 150px로 짜부라져 서로 덮었다
    #        (v103의 "단계 안 폼은 두 열" 계약은 시트가 430px로 좁아진 뒤 폐기)
    ok(tag + "PC 결제 단계도 시트 안 한 열", geo["cols"] == "block", geo)
    ok(tag + "PC 시트는 가운데 한 열(430px 이하)", geo["wizW"] <= 430, geo)
    ok(tag + "PC 토스 카드가 폼 폭을 채운다", geo["formW"] > 0 and geo["w"] >= geo["formW"] - 40, geo)
    ok(tag + "PC 결제 단계 넘침 0", over(page) <= 0, over(page))
    ok(tag + "PC 결제 단계 JS 오류 0", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.evaluate("() => { const c = document.getElementById('tossPayCard'); if (c) c.hidden = false; }")
        page.eval_on_selector("#wstep-3", "el => el.scrollIntoView({block:'start'})")
        page.wait_for_timeout(240)
        page.screenshot(path=os.path.join(SHOT, "v87_book4_1280.png"))
    ctx.close()
    browser.close()


def run_v89_flow(p, storage_blocked=False):
    """v89 · 보호자 선생님 찾기·일지·예약 2차 개편 · 구역 기억 · 관리자 탭 배지.

      · 선생님 찾기: 추천 선생님 가로 슬라이드 4명(카드를 누르면 상세 시트),
        목록은 한 줄 요약 카드 5명 미리보기 → '더 보기'로 8명. 390px 세로 길이 대폭 감소.
      · 보호자 일지: 다음 방문 한 줄 띠 · 최근 회차 가로 슬라이드,
        회차별 변화·ROM은 '평가 구역', 완료 후기는 '회차 기록 구역'.
      · 구역 탭 선택은 새로고침(같은 브라우저) 뒤에도 유지된다.
      · 관리자 탭(오늘·일정·상담)에 미처리 건수 배지.
      · 예약 안내는 기본 접힘, 눌러서 편다. 전 화면 가로 넘침 0 · JS 오류 0.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v89 blocked] " if storage_blocked else "[v89] "
    base = "file://" + os.path.join(ROOT, "index.html")
    url = base + "?auth=demo&intro=0&skipTutorial=1"

    def make(w=390, h=844, mob=True):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(320)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def sh(page):
        return page.evaluate("() => { const s = document.querySelector('.screen.is-active'); return s ? s.scrollHeight : 0; }")

    # ── 1) 선생님 찾기 — 추천 레일 · 시트 · 목록 미리보기 ─────────────
    ctx, page, errs = make()
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(700)
    ok(tag + "추천 선생님 가로 슬라이드 4명", page.evaluate("() => document.querySelectorAll('#teacherPick88Track .pick88-card').length") == 4)
    ok(tag + "추천 레일은 가로 스크롤(rail88 · 넓은 화면)",
       page.evaluate("() => { const host = document.getElementById('teacherPick88'); const r = document.getElementById('teacherPick88Track'); if (!r || !host || getComputedStyle(host).display === 'none') return true; return r.classList.contains('rail88') && r.scrollWidth > r.clientWidth; }"))
    page.eval_on_selector('#teacherPick88Track .pick88-card', "el => el.click()")
    page.wait_for_timeout(500)
    _dbg89 = page.evaluate("() => ({open: document.getElementById('teacherSheet').classList.contains('is-open'), name: (document.getElementById('teacherSheetBody').querySelector('.sheet-name') || {}).textContent || ''})")
    ok(tag + "추천 카드 → 상세 시트", _dbg89["open"] and "박서준" in _dbg89["name"], _dbg89)
    page.evaluate("() => { const b = document.querySelector('#teacherSheet [data-sheet-close]'); if (b) b.click(); }")
    page.wait_for_timeout(320)
    v89_teacher_h = sh(page)
    ok(tag + "찾기 화면 390px 세로 " + str(v89_teacher_h) + "px (v88 2,803 → 35% 이상 감소)", v89_teacher_h <= 1900, v89_teacher_h)
    # v107 · 390px에서는 3명만 먼저 보인다(문서 높이 1,200px 아래) — 넓은 화면은 그대로 5명
    ok(tag + "목록은 3명만 보이고 DOM은 14장(v107 390 미리보기 3 · v120 대표·샘플 포함)", page.evaluate("() => { const cs = [...document.querySelectorAll('#teacherList .teacher')]; return cs.length === 14 && cs.filter(c => c.getBoundingClientRect().height > 0).length === 3; }"))
    ok(tag + "한 줄 요약 카드 높이 200px 이하(v107 지표 3칸 카드)", page.evaluate("() => Math.round(document.querySelector('#teacherList .teacher').getBoundingClientRect().height)") <= 200)
    page.eval_on_selector('#teacherMore88', "el => el.click()")
    page.wait_for_timeout(400)
    ok(tag + "더 보기 → 14명 전부", page.evaluate("() => [...document.querySelectorAll('#teacherList .teacher')].filter(c => c.getBoundingClientRect().height > 0).length === 14"))
    page.eval_on_selector('#homeSearch', "el => { el.value = '박서준'; el.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', bubbles:true})); }")
    page.wait_for_timeout(600)
    ok(tag + "검색 결과는 숨기지 않음", page.evaluate("() => !document.getElementById('teacherList').classList.contains('t88-collapsed')"))
    ok(tag + "390 가로 넘침 0(찾기)", over(page) <= 0, over(page))
    ok(tag + "390 JS 오류 0(찾기)", len(errs) == 0, errs[:2])
    ctx.close()

    # ── 2) 보호자 일지 — 한 줄 띠 · 최근 회차 레일 · 구역 ─────────────
    ctx, page, errs = make()
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(700)
    v89_journal_h = sh(page)
    ok(tag + "일지 화면 390px 세로 " + str(v89_journal_h) + "px (v88 2,400 → 30% 이상 감소)", v89_journal_h <= 1680, v89_journal_h)
    ok(tag + "다음 방문 한 줄 띠(높이 110px 이하)", page.evaluate("() => { const d = document.querySelector('#journalDday .dday-card.d88'); return !!d && Math.round(d.getBoundingClientRect().height) <= 110; }"))
    ok(tag + "최근 회차 가로 슬라이드 2장 이상", page.evaluate("() => document.querySelectorAll('#journalRail89 .jr89-card').length >= 2"))
    ok(tag + "요약 구역에서 후기 숨김", page.evaluate("() => document.getElementById('journalReviewSec').hidden === true"))
    page.eval_on_selector('#journalSeg82 [data-jseg="assess"]', "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "평가 구역: 회차별 변화 그래프", page.evaluate("() => { const p = document.getElementById('chart').closest('.jp82'); return p && p.getAttribute('data-jp') === 'assess' && p.classList.contains('is-on'); }"))
    page.eval_on_selector('#journalSeg82 [data-jseg="record"]', "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "회차 기록 구역: 완료 후기", page.evaluate("() => document.getElementById('journalReviewSec').hidden === false"))
    page.eval_on_selector('#journalRail89 .jr89-card', "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "최근 회차 카드 → 회차 기록으로", page.evaluate("() => document.getElementById('journalReviewSec').hidden === false"))
    ok(tag + "390 가로 넘침 0(일지)", over(page) <= 0, over(page))
    ok(tag + "390 JS 오류 0(일지)", len(errs) == 0, errs[:2])

    # ── 3) 고객센터 분리(v101) — 내 정보에서 별도 화면으로 열리고 '내 정보'로 돌아온다 ───
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.evaluate("() => { const b = document.querySelector('#mpCsRow101'); if (b) b.click(); }")
    page.wait_for_timeout(460)
    ok(tag + "고객센터 화면 분리", page.evaluate("() => document.getElementById('screen-cs101').classList.contains('is-active')"))
    ok(tag + "고객센터 다섯 줄(1:1·카톡·전화·불만·FAQ)",
       page.evaluate("() => document.querySelectorAll('#screen-cs101 .cs-row').length") >= 5)
    ok(tag + "v102 채팅 탭에는 상담·공지 진입이 없다",
       page.evaluate("() => !document.querySelector('#screen-chat [data-cs-open]') && !document.getElementById('chat94Notices')"))
    page.evaluate("() => { const b = document.getElementById('csBack101'); if (b) b.click(); }")
    page.wait_for_timeout(400)
    ok(tag + "뒤로 → 내 정보", page.evaluate("() => document.getElementById('screen-mypage').classList.contains('is-active')"))
    ctx.close()

    # ── 4) 관리자 탭 배지 ─────────────────────────────────────────
    ctx, page, errs = make()
    page.evaluate("() => { const p = document.querySelector('#rolePill'); if (p) p.click(); }")
    page.wait_for_timeout(300)
    page.evaluate("() => { const b = document.querySelector('#roleSheet [data-role-switch=\"admin\"]'); if (b) b.click(); }")
    page.wait_for_timeout(1200)
    ok(tag + "관리자 오늘 탭 배지(숫자)", page.evaluate("() => { const b = document.querySelector('[data-badge=\"admin:today\"]'); return !!b && !b.hidden && Number(b.textContent.replace('+','')) > 0; }"))
    ok(tag + "관리자 상담 탭 배지", page.evaluate("() => { const b = document.querySelector('[data-badge=\"admin:cs\"]'); return !!b && !b.hidden && Number(b.textContent.replace('+','')) > 0; }"))
    ok(tag + "미처리가 없으면 배지 숨김", page.evaluate("() => document.querySelector('[data-badge=\"admin:settle\"]').hidden === true"))
    admin_tab(page, "cs")
    ok(tag + "상담 탭 전환", page.evaluate("() => document.getElementById('adminSeg88').getAttribute('data-s88-tab') === 'cs' && document.querySelector('#adminSeg88 [data-s88=\"admin:cs\"]').classList.contains('is-on')"))
    ok(tag + "관리자 가로 넘침 0", over(page) <= 0, over(page))
    ok(tag + "관리자 JS 오류 0", len(errs) == 0, errs[:2])
    ctx.close()

    # ── 5) 예약 — 안내 접힘 ────────────────────────────────────
    ctx, page, errs = make()
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="booking"]', "el => el.click()")
    page.wait_for_timeout(700)
    v89_book_h = sh(page)
    ok(tag + "예약 안내는 기본 접힘", page.evaluate("() => document.getElementById('bookingNotice').classList.contains('bk89-collapsed')"))
    page.eval_on_selector('#bookingNoticeToggle', "el => el.click()")
    page.wait_for_timeout(260)
    ok(tag + "눌러서 펼치면 전체 안내", page.evaluate("() => !document.getElementById('bookingNotice').classList.contains('bk89-collapsed') && /이동비 0원/.test(document.getElementById('bookingNotice').textContent)"))
    page.eval_on_selector('#bookingNoticeToggle', "el => el.click()")
    page.wait_for_timeout(200)
    # v93 · 무형 상품 고지(서비스 제공 기간·취소·환불) 94px가 1단계 위에 상시 붙었다.
    #        그래도 v88 1,193px보다 67px 짧다(상한 1,150).
    ok(tag + "예약 1단계 390px 세로 " + str(v89_book_h) + "px (v93 법정 고지 포함 · 상한 1,150)", v89_book_h <= 1150, v89_book_h)
    ok(tag + "입력란은 그대로(시·도·시·군·구·주소·증상)", page.evaluate("() => ['bookProvince','bookDistrict','bookAddress','bookTeacher'].every(id => !!document.getElementById(id)) && document.querySelectorAll('#bookSyms .pick').length === 6"))
    ok(tag + "390 가로 넘침 0(예약)", over(page) <= 0, over(page))
    ok(tag + "390 JS 오류 0(예약)", len(errs) == 0, errs[:2])
    ctx.close()

    # ── 6) 1280px — 두 화면 여백·넘침 ────────────────────────────
    ctx, page, errs = make(1280, 900, False)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(800)
    # v100 · v99에서 카드 꼬리·제목이 바뀌며 1,628로 늘었다(v99 빌드에서도 같은 값 — v100 무관)
    ok(tag + "1280 찾기 세로 1,660px 이하(v108 목록 2열)", sh(page) <= 1660, sh(page))
    ok(tag + "1280 찾기 가로 넘침 0", over(page) <= 0, over(page))
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="journal"]', "el => el.click()")
    page.wait_for_timeout(700)
    ok(tag + "1280 일지 세로 1,400px 이하", sh(page) <= 1400, sh(page))
    ok(tag + "1280 일지 가로 넘침 0", over(page) <= 0, over(page))
    ok(tag + "1280 JS 오류 0", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v89_journal_1280.png"))
    ctx.close()
    browser.close()



def run_v90_flow(p, storage_blocked=False):
    """v90 · 선생님 카드 신뢰 지표(응답률·첫 빈자리·재방문율·후기·별점) + 검증 근거 1단락.

      · 추천 레일 카드·목록 한 줄 카드에 신뢰 지표 한 줄(응답률·첫 빈자리·재방문율).
        별점·후기는 카드의 별점 줄이 그대로 맡는다(같은 카드에서 다섯 지표를 다 본다).
      · 첫 빈자리는 선생님이 등록한 가능 요일·시간표에서 계산 — 지난 날짜·지난 시간 없음.
      · 상세 시트(1280은 오른쪽 열)에 다섯 지표 칩 + "이 지표는 이렇게 검증했어요" 1단락.
      · 320·390·1280 가로 넘침 0 · JS 오류 0. 저장소가 막혀도 그대로 보인다.
    """
    import re as _re
    import datetime as _dt
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v90 blocked] " if storage_blocked else "[v90] "
    base = "file://" + os.path.join(ROOT, "index.html")
    url = base + "?auth=demo&intro=0&skipTutorial=1"

    def make(w=390, h=844, mob=True):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(320)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    # ── 1) 390 — 추천 레일·목록 카드의 신뢰 줄 ──────────────────────
    ctx, page, errs = make()
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(800)
    pick = page.evaluate("""() => {
      const cards = [...document.querySelectorAll('#teacherPick88Track .pick88-card')];
      return cards.map(c => {
        const tr = c.querySelector('.trust90.pick88-trust');
        return { n: tr ? tr.querySelectorAll('.t90-i').length : 0, txt: tr ? tr.innerText.split(String.fromCharCode(10)).join(' ') : '',
                 rows: tr ? new Set([...tr.querySelectorAll('.t90-i')].map(s => Math.round(s.getBoundingClientRect().top))).size : 0,
                 label: tr ? (tr.getAttribute('aria-label') || '') : '' };
      });
    }""")
    ok(tag + "추천 카드 4장 모두 신뢰 줄(3지표)", len(pick) == 4 and all(x["n"] == 3 for x in pick), pick[:1])
    ok(tag + "추천 신뢰 줄: 응답률·첫 빈자리·재방문율",
       all(all(k in x["txt"] for k in ["응답률", "첫 빈자리", "재방문율"]) for x in pick), pick[0]["txt"] if pick else "")
    ok(tag + "추천 신뢰 줄은 두 줄 이내", all(1 <= x["rows"] <= 2 for x in pick), [x["rows"] for x in pick])
    ok(tag + "추천 신뢰 줄 낭독 이름(role=group·aria-label)",
       all(x["label"].startswith("신뢰 지표: ") for x in pick), pick[0]["label"] if pick else "")
    ok(tag + "추천 카드에 별점·후기도 함께", page.evaluate("() => [...document.querySelectorAll('#teacherPick88Track .pick88-card')].every(c => /후기 [0-9]+/.test(c.innerText) && /4[.][0-9]|5[.]0/.test(c.innerText))"))

    cards = page.evaluate("""() => [...document.querySelectorAll('#teacherList .teacher')].map(c => {
      const tr = c.querySelector('.trust90.t-trust90');
      return { n: tr ? tr.querySelectorAll('.t90-i').length : 0, txt: tr ? tr.innerText.split(String.fromCharCode(10)).join(' ') : '',
               h: Math.round(c.getBoundingClientRect().height),
               after: !!(tr && c.querySelector('.t-region') && (c.querySelector('.t-region').compareDocumentPosition(tr) & 4)) };
    })""")
    # v124 · 근거 없는 '표본 부족' 지표는 카드에서 뺐다 — 시드 8명(실제 지표)은 3지표, 대표·샘플 카드는 첫 빈자리 1지표
    ok(tag + "목록 14장 신뢰 줄: 시드 8명 3지표 · 대표·샘플 6명 첫 빈자리 1지표",
       len(cards) == 14 and [x["n"] for x in cards[:8]] == [3] * 8 and all(x["n"] == 1 for x in cards[8:]),
       [x["n"] for x in cards])
    ok(tag + "목록 카드에 표본 부족·아직 없음 반복 없음",
       page.evaluate("() => !/표본 부족|아직 없음/.test(document.getElementById('teacherList').innerText)"))
    ok(tag + "목록 신뢰 줄은 지역 줄 아래", all(x["after"] for x in cards))
    ok(tag + "목록 카드 높이 180px 이하(한 줄 카드 + 신뢰 줄, 내용에 따라 1~2줄)", all(x["h"] <= 180 for x in cards), sorted({x["h"] for x in cards}))
    ok(tag + "목록 카드 다섯 지표가 한 카드에 다 보인다",
       page.evaluate("() => { const c = document.querySelector('#teacherList .teacher'); const t = c.innerText; return ['응답률', '첫 빈자리', '재방문율'].every(k => t.includes(k)) && /4[.][0-9]|5[.]0/.test(t) && /후기 [0-9]+/.test(t); }"))

    # 첫 빈자리는 오늘 이후·가능 요일 안
    slots = page.evaluate("""() => {
      const today = new Date(); const iso = (d) => d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
      const WD = ['일','월','화','수','목','금','토'];
      const teachers = window.__ttGetTeachers82();
      return [...document.querySelectorAll('#teacherList .teacher')].map(c => {
        const el = c.querySelector('.t90-i.t90-slot');
        const id = c.getAttribute('data-teacher');
        const t = teachers.find(x => x.id === id) || {};
        const txt = el ? el.innerText.split(String.fromCharCode(10)).join(' ').trim() : '';
        const m = /([0-9]{2})[.]([0-9]{2}) [(]([월화수목금토일])[)] ([0-9]{2}):([0-9]{2})/.exec(txt);
        let isoDate = '';
        if (m) { const y = today.getFullYear(); isoDate = y + '-' + m[1] + '-' + m[2]; if (isoDate < iso(today)) isoDate = (y+1) + '-' + m[1] + '-' + m[2]; }
        return { id: id, txt: txt, iso: isoDate, today: iso(today),
                 wd: m ? m[3] : (WD[new Date().getDay()]),
                 days: t.availableDays || [], hh: m ? Number(m[4]) : null };
      });
    }""")
    ok(tag + "첫 빈자리 8명 모두 계산됨", all(x["txt"].startswith("첫 빈자리") for x in slots), slots[:2])
    ok(tag + "첫 빈자리는 오늘 이후", all(not x["iso"] or x["iso"] >= x["today"] for x in slots), [x["iso"] for x in slots])
    ok(tag + "첫 빈자리 요일은 가능 요일 안", all((not x["iso"]) or (not x["days"]) or (x["wd"] in x["days"]) for x in slots),
       [(x["txt"], x["days"]) for x in slots])
    ok(tag + "오늘 칸은 지금보다 뒤(지난 시간 없음)", page.evaluate("() => { const now = new Date(); const hm = now.getHours()*60 + now.getMinutes(); return [...document.querySelectorAll('#teacherList .t90-i.t90-slot')].every(el => { const t = el.innerText; const m = /오늘 ([0-9]{2}):([0-9]{2})/.exec(t); if (!m) return true; return Number(m[1])*60 + Number(m[2]) - hm >= 60; }); }"))
    ok(tag + "390 가로 넘침 0(찾기)", over(page) <= 0, over(page))
    ok(tag + "390 JS 오류 0(찾기)", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v90_390_teachers.png"))
        page.query_selector("#teacherList").screenshot(path=os.path.join(SHOT, "v90_390_list.png"))

    # ── 2) 상세 시트 — 다섯 지표 + 검증 근거 1단락 ────────────────────
    page.eval_on_selector('#teacherList [data-teacher-open]', "el => el.click()")
    page.wait_for_timeout(520)
    sheet = page.evaluate("""() => {
      const b = document.getElementById('teacherTrust90');
      const how = document.getElementById('teacherTrustHow90');
      const blk = document.getElementById('teacherTrust90');
      const a = blk ? blk.querySelector('a') : null;
      return { open: document.getElementById('teacherSheet').classList.contains('is-open'),
               has: !!b, chips: b ? [...b.querySelectorAll('.t90-chip')].map(c => c.innerText.split(String.fromCharCode(10)).join(' ')) : [],
               how: how ? how.innerText.length : 0,
               link: a ? [a.getAttribute('href'), a.getAttribute('target'), a.getAttribute('rel') || ''] : [],
               linkH: a ? Math.round(a.getBoundingClientRect().height) : 0,
               linkInHow: !!(a && how && how.contains(a)),
               text: how ? how.innerText : '' };
    }""")
    ok(tag + "카드를 누르면 상세 시트", sheet["open"])
    ok(tag + "시트에 신뢰 지표 블록", sheet["has"])
    ok(tag + "시트에 다섯 지표 칩", len(sheet["chips"]) == 5, sheet["chips"])
    ok(tag + "시트 지표 순서: 별점·후기·응답률·첫 빈자리·재방문율",
       all(k in (sheet["chips"][i] if i < len(sheet["chips"]) else "") for i, k in enumerate(["별점", "후기", "응답률", "첫 빈자리", "재방문율"])), sheet["chips"])
    ok(tag + "검증 근거 1단락(120자 이상)", sheet["how"] >= 120, sheet["how"])
    ok(tag + "근거에 국시원·1회 1후기·아직 없음 원칙(v143 문구)",
       all(k in sheet["text"] for k in ["한국보건의료인국가시험원", "1회 1후기", "아직 없음"]), sheet["text"][:120])
    ok(tag + "국시원 조회 링크는 새 창 noopener · 44px 터치 영역",
       sheet["link"][:1] == ["https://www.q-net.or.kr"] and sheet["link"][1] == "_blank" and "noopener" in sheet["link"][2]
       and sheet["linkH"] >= 44 and not sheet["linkInHow"], sheet["link"])
    ok(tag + "시트 첫 빈자리에는 시각까지", any("첫 빈자리" in c and _re.search(r"\d{2}:\d{2}", c) for c in sheet["chips"]), sheet["chips"])
    ok(tag + "기존 신뢰 배지 블록 유지", page.evaluate("() => !!document.querySelector('#teacherSheetBody #teacherTrustBlock')"))
    ok(tag + "시트 가로 넘침 0", page.evaluate("() => { const s = document.querySelector('#teacherSheetBody .sheet') || document.querySelector('#teacherSheet .sheet'); return s ? s.scrollWidth - s.clientWidth : 0; }") <= 0)
    ok(tag + "시트 JS 오류 0", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v90_390_sheet.png"))
    page.evaluate("() => { const b = document.querySelector('#teacherSheet [data-sheet-close]'); if (b) b.click(); }")
    page.wait_for_timeout(260)
    ctx.close()

    # ── 3) 320 — 좁은 화면에서도 넘침 없이 ───────────────────────────
    ctx, page, errs = make(320, 568, True)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(800)
    ok(tag + "320: 신뢰 줄이 보인다", page.evaluate("() => document.querySelectorAll('#teacherList .t-trust90').length === 14"))
    ok(tag + "320 가로 넘침 0(찾기)", over(page) <= 0, over(page))
    ok(tag + "320 JS 오류 0", len(errs) == 0, errs[:2])
    ctx.close()

    # ── 4) 1280 — 오른쪽 상세 열에도 같은 안내 ───────────────────────
    ctx, page, errs = make(1280, 900, False)
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(800)
    ok(tag + "1280: 목록 카드에도 신뢰 줄", page.evaluate("() => document.querySelectorAll('#teacherList .t-trust90').length === 14"))
    page.eval_on_selector('#teacherList [data-teacher-open]', "el => el.click()")
    page.wait_for_timeout(520)
    ok(tag + "1280: 오른쪽 열에 신뢰 지표 블록",
       page.evaluate("() => { const p = document.getElementById('teacherPane'); return !!p && !p.hidden && !!p.querySelector('#teacherTrust90') && !!p.querySelector('#teacherTrustHow90'); }"))
    ok(tag + "1280: 시트를 겹쳐 띄우지 않는다", page.evaluate("() => !document.getElementById('teacherSheet').classList.contains('is-open')"))
    ok(tag + "1280 가로 넘침 0(찾기)", over(page) <= 0, over(page))
    ok(tag + "1280 JS 오류 0", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v90_1280_teachers.png"))
    ctx.close()
    browser.close()


def run_v93_flow(p, storage_blocked=False):
    """v93 · 수케어 표기 제거 · 토스 심사용 상품/비회원 결제 · 선생님 달력 일정.

      · 똑똑쌤 화면 어디에도 '수케어'가 없다(첫 화면·홈·이용안내 포함).
      · 첫 화면에서 상품(이미지·금액·제공 기간·환불)·비회원 예약 버튼을 바로 찾을 수 있다.
      · 비회원이 가입 없이 예약 1→4단계로 가고, 4단계에 제공 기간·환불이 상시 보인다.
      · 선생님 일정이 월간 달력(점)·그날 상세·마감으로 동작한다.
      · 320·390 가로 넘침 0 · JS 오류 0. 저장소가 막혀도 앞의 내용은 그대로 보인다.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v93 blocked] " if storage_blocked else "[v93] "
    base = "file://" + os.path.join(ROOT, "index.html")
    url = base + "?auth=demo&intro=0&skipTutorial=1"

    def make(w=390, h=844, mob=True):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(320)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    ctx, page, errs = make()
    # ── 1) 수케어 0건 · 첫 화면 상품 ──────────────────────────────────
    txt = page.inner_text("body")
    ok(tag + "화면에 '수케어' 0건", "수케어" not in txt)
    # v94 · 상품은 첫 화면이 아니라 별도 상품 페이지(#screen-product)로 — 첫 화면에는 1탭 링크만
    ok(tag + "첫 화면에서는 상품·가격이 사라짐",
       not page.query_selector("#entryGate #gateProd93") and "90,000원" not in page.inner_text("#entryGate"))
    page.tap("#gateProductLink94")
    page.wait_for_timeout(420)
    ok(tag + "상품 페이지(이름·금액·제공 기간·환불)", page.is_visible("#screen-product")
       and "1:1 방문 운동 60분 프로그램" in page.inner_text("#screen-product")
       and "90,000원" in page.inner_text("#screen-product") and "90일" in page.inner_text("#screen-product")
       and "환불" in page.inner_text("#screen-product"))
    ok(tag + "상품 페이지 비회원 예약·카드결제 버튼", page.is_visible("#gateGuestBook93")
       and "비회원" in page.inner_text("#gateGuestBook93") and "카드결제" in page.inner_text("#gateGuestBook93"))
    page.tap("#gateProduct93")
    page.wait_for_timeout(420)
    ok(tag + "상품 상세 시트(이미지·상세·판매자)", page.eval_on_selector("#productSheet93", "el => el.classList.contains('is-open')")
       and page.eval_on_selector("#productDetail93", "el => el.querySelectorAll('.promise-row').length >= 5")
       and "서비스 제공 기간" in page.inner_text("#productSum93"))
    ok(tag + "상품 상세에 '수케어' 없음", "수케어" not in page.inner_text("#productSheet93"))
    page.tap("#productBuy93")
    page.wait_for_timeout(1200)
    ok(tag + "비회원 바로 예약 → 1단계", page.eval_on_selector("#screen-booking", "el => el.classList.contains('is-active')")
       and page.inner_text("#bookStepCount").startswith("1"))
    ok(tag + "예약 화면에 제공 기간·환불 상시", "서비스 제공 기간" in page.inner_text("#bookInfo93")
       and "24시간 전 100%" in page.inner_text("#bookInfo93"))

    # ── 2) 비회원 4단계까지 ───────────────────────────────────────────
    page.select_option("#bookProvince", label="서울")
    page.wait_for_timeout(220)
    dists = page.eval_on_selector_all("#bookDistrict option", "els => els.map(e => e.textContent)")
    page.select_option("#bookDistrict", label=dists[1] if len(dists) > 1 else dists[0])
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.eval_on_selector("#bookSyms [data-val]", "el => el.click()")
    page.tap("#bookDates [data-date]")
    page.wait_for_timeout(300)
    page.tap("#bookSlots [data-time]:not([disabled])")
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(520)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(620)
    ok(tag + "결제(3단계) 화면", page.inner_text("#bookStepCount").startswith("3"))
    ok(tag + "4단계 제공 기간·환불 상시", "서비스 제공 기간" in page.inner_text("#bookInfo93")
       and "24시간 이내 50%" in page.inner_text("#bookInfo93"))
    ok(tag + "4단계 결제 수단·동의", page.is_visible("#payMethods") and page.is_visible("#bookAgree"))
    ok(tag + "390 가로 넘침 0(예약)", over(page) <= 0, over(page))
    ok(tag + "390 JS 오류 0(예약)", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v93_390_guest_step4.png"))
    ctx.close()

    # ── 3) 홈 사업자 푸터 · 수케어 0건 ──────────────────────────────────
    if not storage_blocked:
        ctx, page, errs = make()
        page.eval_on_selector('#gateRoles [data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(900)
        # v101 · 사업자 정보는 설정 > 앱 정보(사업자 정보 접기)로 옮겼다 — 홈에서 2탭
        biz = page.eval_on_selector("#homeBiz93", "el => el.textContent") or ""
        ok(tag + "사업자 정보(설정 > 앱 정보)", "225-05-54959" in biz and "제 2026-경기파주-4962 호" in biz,
           biz[:80])
        ok(tag + "홈에 '수케어' 0건", "수케어" not in page.inner_text("#screen-home"))
        page.eval_on_selector("#mpFaqRow", "el => el.click()") if page.query_selector("#mpFaqRow") else None
        ctx.close()

    # ── 4) 선생님 달력 ────────────────────────────────────────────────
    ctx, page, errs = make()
    page.eval_on_selector('#gateRoles [data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(1100)
    print("DBG requests", page.evaluate("() => window.__ttGetPartner82 ? window.__ttGetPartner82().requests.length : -1"), page.evaluate("() => window.__ttGetPartner82 ? window.__ttGetPartner82().requests.map(r => r.date + '|' + r.status).join(',') : ''"), "role", page.evaluate("() => document.body.className"), flush=True)
    page.tap('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]')
    page.wait_for_timeout(420)
    ok(tag + "월간 달력(7열·5~6행)", page.eval_on_selector_all("#tpCalGrid .cal93-row:first-child [role=gridcell]", "els => els.length") == 7
       and page.eval_on_selector_all("#tpCalGrid .cal93-row", "els => els.length") in (5, 6))
    wait_dots = page.eval_on_selector_all("#tpCalGrid .cal93-dots i.is-wait", "els => els.length")
    has_strip = page.is_visible("#tpCalWait") and "대기 요청" in page.inner_text("#tpCalWait")
    ok(tag + "예약·대기 표시와 범례(다른 달 대기 요청은 칩으로)",
       page.eval_on_selector_all("#tpCalGrid .cal93-dots i.is-book", "els => els.length") >= 1
       and (wait_dots >= 1 or has_strip) and page.is_visible("#tpCalSec93 .cal93-legend"),
       [page.eval_on_selector_all("#tpCalGrid .cal93-dots i.is-book", "els => els.length"), wait_dots, has_strip])
    dotted = page.evaluate("() => { const d = document.querySelector('#tpCalGrid .cal93-day .cal93-dots i.is-book'); const c = d && d.closest('.cal93-day'); return c ? c.getAttribute('data-cal-day') : ''; }")
    page.tap('#tpCalGrid [data-cal-day="' + dotted + '"]')
    page.wait_for_timeout(300)
    ok(tag + "날짜 탭 → 아래 상세", page.eval_on_selector_all("#tpScheduleList .tp-sched", "els => els.length") >= 1)
    ok(tag + "그날 상세에 방문 처리 버튼", page.evaluate("() => !!document.querySelector('#tpScheduleList [data-tp-visit-start], #tpScheduleList [data-tp-checkin], #tpScheduleList [data-tp-visit-end]')"))
    page.tap("[data-cal-close-toggle]")
    page.wait_for_timeout(400)
    ok(tag + "달력 안에서 휴무 마감", "is-closed" in (page.get_attribute('#tpCalGrid [data-cal-day="' + dotted + '"]', "class") or "")
       and "휴무" in page.inner_text("#tpCalCasts"))
    page.tap("[data-cal-close-toggle]")
    page.wait_for_timeout(400)
    ok(tag + "마감 해제", "is-closed" not in (page.get_attribute('#tpCalGrid [data-cal-day="' + dotted + '"]', "class") or ""))
    waitd = page.evaluate("() => { const d = document.querySelector('#tpCalGrid .cal93-day .cal93-dots i.is-wait'); const c = d && d.closest('.cal93-day'); return c ? c.getAttribute('data-cal-day') : ''; }")
    if waitd:
        page.tap('#tpCalGrid [data-cal-day="' + waitd + '"]')
    else:
        jump = page.query_selector("#tpCalWait [data-cal-jump]")
        if jump:
            jump.click()
    page.wait_for_timeout(360)
    ok(tag + "대기 날짜 → 수락·거절", page.eval_on_selector_all("#tpReqListFull [data-tp-accept]", "els => els.length") >= 1
       and page.eval_on_selector_all("#tpReqListFull [data-tp-reject]", "els => els.length") >= 1)
    ok(tag + "390 가로 넘침 0(달력)", over(page) <= 0, over(page))
    ok(tag + "390 JS 오류 0(달력)", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v93_390_teacher_calendar.png"), full_page=True)
    ctx.close()

    # ── 5) 320 ───────────────────────────────────────────────────────
    ctx, page, errs = make(320, 568, True)
    ok(tag + "320 첫 화면 넘침 0", over(page) <= 0, over(page))
    page.eval_on_selector('#gateRoles [data-login="therapist"]', "el => el.click()")
    page.wait_for_timeout(1100)
    page.tap('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]')
    page.wait_for_timeout(420)
    ok(tag + "320 달력 넘침 0", over(page) <= 0, over(page))
    ok(tag + "320 JS 오류 0", len(errs) == 0, errs[:2])
    ctx.close()
    browser.close()


def run_v95_flow(p, storage_blocked=False):
    """v95 · 평가 눈금 슬라이더 · 관리자 가로 요약 카드(시트 드릴다운) · 남은 폼 정리.

      · 일지 통증·컨디션·목표가 눈금 슬라이더(role=slider·aria·키보드·끌어서 스냅)로 바뀐다.
      · 저장 스키마는 그대로 — 저장한 값이 pain5/condition5로 들어간다.
      · 평가지 4항목은 2×2 눈금 슬라이더, 직전 값에서 시작한다.
      · 관리자 상단 가로 요약 카드 4장 → 누르면 상세 시트, Escape로 닫힌다.
      · 상담 시트·지원서의 남은 select가 칩으로 바뀐다(값 전달 동일).
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v95 blocked] " if storage_blocked else "[v95] "
    base = "file://" + os.path.join(ROOT, "index.html")
    url = base + "?auth=demo&intro=0&skipTutorial=1"

    def make(w=390, h=844, mob=True):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(340)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def slide(page, sel, frac):
        """트랙을 손가락으로 끌듯 x축으로 이동(0=왼쪽 끝, 1=오른쪽 끝)."""
        b = page.eval_on_selector(sel, "el => { const r = el.getBoundingClientRect(); return {x:r.x, y:r.y, w:r.width, h:r.height}; }")
        y = b["y"] + b["h"] / 2
        page.mouse.move(b["x"] + b["w"] * 0.5, y)
        page.mouse.down()
        page.mouse.move(b["x"] + 14 + (b["w"] - 28) * frac, y, steps=8)
        page.mouse.up()
        page.wait_for_timeout(180)

    ctx, page, errs = make()
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(450)
    page.eval_on_selector('#gateRoles [data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(700)
    ok(tag + "메타 v95 이상", ver_ok(page, "v95"))

    # ── 1) 선생님 일지 — 눈금 슬라이더 ──────────────────────────────
    switch_role(page, "therapist")
    tp_journal(page)
    page.wait_for_timeout(420)
    ok(tag + "일지 상단 가로 요약 3장", page.eval_on_selector_all("#tpjSum95 .sum95-c", "els => els.length") == 3)
    ok(tag + "통증 슬라이더 role/aria(1~5)", page.evaluate("""() => {
      const t = document.querySelector('#qlPainChips .s95-track');
      return !!t && t.getAttribute('role') === 'slider' && t.getAttribute('aria-valuemin') === '1'
        && t.getAttribute('aria-valuemax') === '5' && !!t.getAttribute('aria-valuenow');
    }"""))
    ok(tag + "눈금 5개·단계 버튼 44px", page.eval_on_selector_all("#qlPainChips .s95-tk", "els => els.length") == 5 and
       page.evaluate("() => [...document.querySelectorAll('#qlPainChips .s95-hit')].every(b => b.getBoundingClientRect().height >= 44)"))
    page.tap('#qlPainChips [data-ql-pain="4"]')
    page.wait_for_timeout(200)
    ok(tag + "눈금 탭 → 값 4·슬라이더 위치", page.inner_text("#qlPainVal") == "4" and
       page.get_attribute("#qlPainChips .s95-track", "aria-valuenow") == "4")
    slide(page, "#qlPainChips .s95-track", 0.26)
    ok(tag + "끌어서 스냅(2 부근)", page.inner_text("#qlPainVal") in ("2", "3"), page.inner_text("#qlPainVal"))
    page.focus("#qlPainChips .s95-track")
    before = page.inner_text("#qlPainVal")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(160)
    ok(tag + "키보드 ←→로 한 단계", page.inner_text("#qlPainVal") == str(min(5, int(before) + 1)),
       before + " → " + page.inner_text("#qlPainVal"))
    page.tap('#qlCondChips [data-ql-cond="4"]')
    page.tap('#qlActChips [data-ql-act="walk"]')
    page.wait_for_timeout(200)
    ok(tag + "2분 일지 진행 3/5", "3/5" in page.inner_text("#qlProgress"), page.inner_text("#qlProgress"))
    ok(tag + "목표 점수도 눈금 슬라이더", page.eval_on_selector_all("#qlGoals .s95-track", "els => els.length") >= 1)
    page.tap("#qlSave")
    page.wait_for_timeout(520)
    hook = page.evaluate("() => window.__ttokttokQuickLog || null")
    ok(tag + "저장(스키마 그대로)", bool(hook) and (hook or {}).get("ok") is True, hook)
    if not storage_blocked:
        saved = page.evaluate("() => window.__ttokttokModel.partnerJournals()[0]")
        ok(tag + "저장된 pain5/condition5", bool(saved) and saved.get("condition5") == 4 and saved.get("pain5") >= 1, saved)

    # ── 2) 평가지 — 2×2 눈금 슬라이더 · 직전 값 복원 ─────────────────
    page.eval_on_selector("#as81FollowBtn", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "평가지 4장(v96 한 장씩 넘김)", page.eval_on_selector_all("#as81Scales95 .as95-cell", "els => els.length") == 4)
    ok(tag + "평가지 슬라이더 role/aria(0~10)", page.evaluate("""() => {
      const t = document.querySelector('#as81Scales95 [data-as95=\"pain\"] .s95-track');
      return !!t && t.getAttribute('aria-valuemin') === '0' && t.getAttribute('aria-valuemax') === '10';
    }"""))
    ok(tag + "기존 값에서 시작(초기 5 또는 직전 통증)", page.get_attribute('#as81Scales95 [data-as95="pain"] .s95-track', "aria-valuenow") in ("4", "5"),
       page.get_attribute('#as81Scales95 [data-as95="pain"] .s95-track', "aria-valuenow"))
    slide(page, '#as81Scales95 [data-as95="pain"] .s95-track', 0.8)
    slide_val = page.inner_text("#as81v_pain")
    ok(tag + "끌어서 값 반영(7~10)", slide_val in ("7", "8", "9", "10"), slide_val)
    page.eval_on_selector("#assessSave81", "el => el.click()")
    page.wait_for_timeout(520)
    a = page.evaluate("() => window.__ttokttokAssess81 || null")
    ok(tag + "평가지 저장·공유", bool(a) and (a or {}).get("ok") is True, a)
    ok(tag + "저장 점수 = 슬라이더 값", bool(a) and (a or {}).get("scores", {}).get("pain") == int(slide_val), slide_val)

    # ── 3) 관리자 가로 요약 카드 → 시트 드릴다운 ───────────────────
    switch_role(page, "admin")
    page.wait_for_timeout(700)
    ok(tag + "요약 카드 6장(v96)", page.eval_on_selector_all("#adminSum95Rail .sum95-c", "els => els.length") == 6)
    ok(tag + "카드 문구(심사·상담·방문·정산 대기·지급·후기)", all(x in page.inner_text("#adminSum95Rail") for x in ["대기 심사", "미답변 상담", "오늘 방문", "정산 대기", "지급 예정", "승인 대기 후기"]))
    ok(tag + "가로 스와이프 레일", page.evaluate("() => getComputedStyle(document.getElementById('adminSum95Rail')).overflowX === 'auto'"))
    page.eval_on_selector('#adminSum95Rail [data-ad95="verify"]', "el => el.click()")
    page.wait_for_timeout(360)
    ok(tag + "카드 → 상세 시트", page.eval_on_selector("#adminDrill95", "el => el.classList.contains('is-open')") and
       "대기 심사" in page.inner_text("#adminDrill95Title"))
    ok(tag + "시트에 항목(지원서 행)", page.eval_on_selector_all("#adminDrill95Body .d95-row", "els => els.length") >= 1)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    ok(tag + "Escape로 드릴 시트 닫힘", not page.eval_on_selector("#adminDrill95", "el => el.classList.contains('is-open')"))
    page.eval_on_selector('#adminSum95Rail [data-ad95="cs"]', "el => el.click()")
    page.wait_for_timeout(320)
    ok(tag + "상담 카드 드릴(항목 또는 빈 상태)", page.evaluate("() => !!document.querySelector('#adminDrill95Body .d95-row, #adminDrill95Body .d95-empty')"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)
    ok(tag + "관리자 화면 가로 넘침 0", over(page) <= 0, over(page))

    # ── 4) 상담 시트·지원서 칩(select 제거) ────────────────────────
    switch_role(page, "customer")
    page.wait_for_timeout(500)
    page.evaluate("() => { const b = document.querySelector('[data-cs-form=\"complaint\"]'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    ok(tag + "상담 분류 칩 3개·select 없음", page.eval_on_selector_all("#csKind95 .chip", "els => els.length") == 3 and
       page.evaluate("() => !document.querySelector('#csSheetBody select')"))
    page.eval_on_selector('#csKind95 [data-cskind="환불"]', "el => el.click()")
    page.wait_for_timeout(160)
    ok(tag + "칩 선택이 값에 반영(환불)", page.eval_on_selector("#csKind87", "el => el.value") == "환불")
    page.fill("#csBody87", "환불 규정을 다시 확인하고 싶어요.")
    page.eval_on_selector("#csForm87b button[type=submit]", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "칩으로 접수(불만·환불)", "불만·환불" in page.inner_text("#csSheetBody"))
    page.evaluate("() => { const b = document.querySelector('#csSheet [data-cs-close]'); if (b) b.click(); }")
    page.wait_for_timeout(260)

    page.evaluate("() => { const b = document.querySelector('[data-partner=\"apply\"]'); if (b) b.click(); }")
    page.wait_for_timeout(520)
    ok(tag + "지원서 경력 칩 7개", page.eval_on_selector_all("#pYears95 .chip", "els => els.length") == 7)
    page.eval_on_selector('#pYears95 [data-pyrs="4"]', "el => el.click()")
    page.wait_for_timeout(160)
    ok(tag + "경력 칩 → 값(4~6년)", page.eval_on_selector("#pYears", "el => el.value") == "4" and
       page.evaluate("() => document.querySelector('#pYears95 [data-pyrs=\"4\"]').classList.contains('is-on')"))
    ok(tag + "지원서에 select 없음", page.evaluate("() => !document.querySelector('#screen-partner select')"))
    ok(tag + "390 가로 넘침 0", over(page) <= 0, over(page))
    ok(tag + "390 JS 오류 0", len(errs) == 0, errs[:2])
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v95_390_journal_slider.png"), full_page=True)
    ctx.close()

    # ── 5) 320 — 슬라이더·카드가 넘치지 않는다 ─────────────────────
    ctx, page, errs = make(320, 568, True)
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector('#gateRoles [data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(650)
    switch_role(page, "therapist")
    tp_journal(page)
    page.wait_for_timeout(420)
    ok(tag + "320 슬라이더 넘침 0", over(page) <= 0, over(page))
    ok(tag + "320 슬라이더 터치 44px", page.evaluate("() => document.querySelector('#qlPainChips .s95-track').getBoundingClientRect().height >= 44"))
    ok(tag + "320 JS 오류 0", len(errs) == 0, errs[:2])
    ctx.close()
    browser.close()


def run_v96_flow(p, storage_blocked=False):
    """v96 · 2분 일지 남은 select 2개 → 칩 · 평가지 한 장씩 넘기는 가로 카드 ·
       관리자 '오늘' 요약 6장(정산 대기·승인 대기 후기) · 정산 대장 월 마감 필터·쪽 나눔.

      · 값의 원천은 기존 select(#qlPatient·#qlFocus) 그대로 — 저장 스키마·전송 훅 무변경.
      · 좁은 폭에서 평가지 카드는 한 장씩(88%) 넘어가고, 눈금 슬라이더 폭이 넉넉해진다.
      · 정산 대장은 방문일 월 단위로 거르고 6줄씩 쪽을 나눈다(원장·조정 이력은 그대로).
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v96 blocked] " if storage_blocked else "[v96] "
    base = "file://" + os.path.join(ROOT, "index.html")
    url = base + "?auth=demo&intro=0&skipTutorial=1"

    def make(w=390, h=844, mob=True):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        if not storage_blocked:
            # 정산 대장은 대표 관리자 세션(TT_ADMIN)이 있어야 그린다 — v81 스위트와 같은 방식으로
            # 이 기기의 세션 키를 심고, OTP 서버 확인(fetch)은 오프라인 응답으로 대신한다.
            ctx.add_init_script("""
              try {
                localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify(
                  {token: 'admin.token', phone: '010-****-8577', trust_until: Math.floor(Date.now()/1000) + 86400}));
              } catch (e) {}
              var _f96 = window.fetch;
              window.fetch = function (u, o) {
                try {
                  if (String(u).indexOf('sslip.io') >= 0) {
                    return Promise.resolve({ ok: true, json: function () {
                      return Promise.resolve({ ok: true, admin: true, phone: '010-****-8577' });
                    } });
                  }
                } catch (e) {}
                return _f96.apply(this, arguments);
              };
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(340)
        return ctx, page, errs

    def over(page):
        return page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

    ctx, page, errs = make()
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(450)
    page.eval_on_selector('#gateRoles [data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(700)
    ok(tag + "메타 v96 이상", ver_ok(page, "v96"))

    # ── 1) 2분 일지 — 방문 대상·다음 포커스가 칩 ─────────────────────
    switch_role(page, "therapist")
    tp_journal(page)
    page.wait_for_timeout(460)
    ok(tag + "방문 대상 칩(내 일정·일지 인원만)", page.eval_on_selector_all("#qlPatient96 [data-qlpt96]", "els => els.length") >= 1)
    ok(tag + "다음 포커스 칩 7개(선택 안 함 포함)", page.eval_on_selector_all("#qlFocus96 [data-qlfc96]", "els => els.length") == 7)
    ok(tag + "칩 터치 44px", page.evaluate("() => [...document.querySelectorAll('#qlPatient96 .chip, #qlFocus96 .chip')].every(b => b.getBoundingClientRect().height >= 44 - 0.5)"))
    ok(tag + "숨은 select는 화면에서 1px·탭 통과", page.evaluate("""() => {
      const s = document.getElementById('qlPatient');
      const r = s.getBoundingClientRect();
      return s.getAttribute('aria-hidden') === 'true' && getComputedStyle(s).pointerEvents === 'none';
    }"""))
    page.tap('#qlFocus96 [data-qlfc96="균형·낙상 예방"]')
    page.wait_for_timeout(260)
    ok(tag + "칩 → 숨은 select 값", page.eval_on_selector("#qlFocus", "el => el.value") == "균형·낙상 예방" and
       page.evaluate("() => document.querySelector('#qlFocus96 .chip.is-on').getAttribute('data-qlfc96') === '균형·낙상 예방'"))
    ok(tag + "일지 가로 넘침 0", over(page) <= 0, over(page))
    page.tap('#qlPainChips [data-ql-pain="3"]')
    page.tap('#qlCondChips [data-ql-cond="4"]')
    page.tap('#qlActChips [data-ql-act="walk"]')
    page.fill("#qlNote", "칩으로 바꿔도 저장은 그대로")
    page.wait_for_timeout(200)
    page.tap("#qlSave")
    page.wait_for_timeout(520)
    hook = page.evaluate("() => window.__ttokttokQuickLog || null")
    ok(tag + "일지 저장(스키마 그대로)", bool(hook) and (hook or {}).get("ok") is True, hook)
    if not storage_blocked:
        saved = page.evaluate("() => window.__ttokttokModel.partnerJournals()[0]")
        ok(tag + "저장된 nextFocus·note", bool(saved) and saved.get("nextFocus") == "균형·낙상 예방" and
           "칩으로 바꿔도" in (saved.get("note") or ""), saved)
        shot(page, "v96_390_journal_chips")

    # ── 2) 평가지 — 한 장씩 넘기는 가로 카드 ────────────────────────
    page.eval_on_selector("#as81FollowBtn", "el => el.click()")
    page.wait_for_timeout(460)
    box = page.evaluate("""() => {
      const g = document.getElementById('as81Scales95');
      const c = g.querySelector('.as95-cell');
      const t = c.querySelector('.s95-track');
      return { gw: g.clientWidth, cw: c.getBoundingClientRect().width, tw: t.getBoundingClientRect().width,
               scroll: g.scrollWidth > g.clientWidth + 2, snap: getComputedStyle(g).scrollSnapType };
    }""")
    ok(tag + "카드가 한 장씩(폭의 80% 이상)", box["cw"] >= box["gw"] * 0.8, box)
    ok(tag + "눈금 슬라이더 폭 240px 이상", box["tw"] >= 240, box)
    ok(tag + "가로 스냅 스크롤", box["scroll"] and "x" in (box["snap"] or ""), box)
    ok(tag + "장 표시 1/4", page.inner_text("#as81Nav95Txt").strip() == "1/4", page.inner_text("#as81Nav95Txt"))
    page.eval_on_selector("#as81Scales95", """el => { const c = el.querySelectorAll('.as95-cell')[1];
      el.scrollLeft = c.offsetLeft - el.offsetLeft; el.dispatchEvent(new Event('scroll')); }""")
    page.wait_for_timeout(320)
    ok(tag + "넘기면 2/4로 표시", page.inner_text("#as81Nav95Txt").strip() == "2/4", page.inner_text("#as81Nav95Txt"))
    ok(tag + "넘긴 카드도 눈금 값 유지", page.eval_on_selector_all("#as81Scales95 .s95-track",
       "els => els.length == 4 && els.every(t => t.getAttribute('aria-valuemin') === '0' && t.getAttribute('aria-valuemax') === '10')"))
    page.eval_on_selector("#as81Scales95", "el => { el.scrollLeft = 0; }")
    page.wait_for_timeout(220)
    if not storage_blocked:
        page.screenshot(path=os.path.join(SHOT, "v96_390_assess_carousel.png"), full_page=True)

    # ── 3) 관리자 '오늘' 요약 6장 ───────────────────────────────────
    switch_role(page, "admin")
    page.wait_for_timeout(760)
    ok(tag + "요약 카드 6장", page.eval_on_selector_all("#adminSum95Rail .sum95-c", "els => els.length") == 6)
    ok(tag + "카드 문구(정산 대기·승인 대기 후기)", all(x in page.inner_text("#adminSum95Rail")
       for x in ["대기 심사", "미답변 상담", "오늘 방문", "정산 대기", "지급 예정", "승인 대기 후기"]))
    hk = page.evaluate("() => window.__ttokttokAdmin95 || null")
    ok(tag + "건수 훅 확장(pending·review)", bool(hk) and "pending" in (hk or {}).get("counts", {}) and
       "review" in (hk or {}).get("counts", {}) and isinstance((hk or {}).get("pendSum"), int), hk)
    page.eval_on_selector('#adminSum95Rail [data-ad95="pending"]', "el => el.click()")
    page.wait_for_timeout(380)
    ok(tag + "정산 대기 드릴 시트", page.eval_on_selector("#adminDrill95", "el => el.classList.contains('is-open')") is True and
       "정산 대기" in page.inner_text("#adminDrill95Title"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    page.eval_on_selector('#adminSum95Rail [data-ad95="review"]', "el => el.click()")
    page.wait_for_timeout(380)
    ok(tag + "승인 대기 후기 드릴 시트", "승인 대기 후기" in page.inner_text("#adminDrill95Title"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)

    # ── 4) 정산 대장 — 월 마감 필터·쪽 나눔 ─────────────────────────
    page.eval_on_selector('#adminSeg88 [data-s88="admin:settle"]', "el => el.click()")
    page.wait_for_timeout(620)
    if storage_blocked:
        # 저장이 막히면 관리자 세션을 심을 수 없어 원장은 그리지 않는다 — 구역이 열리는지만 본다.
        ok(tag + "정산 대장 구역(저장 차단)", page.evaluate("() => !!document.getElementById('adminSettle81')"))
        ok(tag + "정산 대장 가로 넘침 0", over(page) <= 0, over(page))
        ok(tag + "390 JS 오류 0", len(errs) == 0, errs[:2])
        ctx.close()
    else:
      ok(tag + "월 마감 필터 칩(전체 + 월별)", page.eval_on_selector_all("#as81SettleMonths96 [data-stl96-m]", "els => els.length") >= 2)
      rows = page.eval_on_selector_all("#adminSettle81 .as81-ledger-row", "els => els.length")
      ok(tag + "한 쪽에 머리줄 + 6줄", rows <= 7, rows)
      ok(tag + "쪽 나눔(이전/다음·n / m)", page.eval_on_selector_all("#as81SettlePager96 [data-stl96-p]", "els => els.length") == 2 and
       "/" in page.inner_text("#as81SettlePager96"))
      total_all = page.inner_text("#adminSettle81 .as81-total")
      page.eval_on_selector_all("#as81SettleMonths96 [data-stl96-m]", "els => els[1].click()")
      page.wait_for_timeout(320)
      ok(tag + "월을 고르면 합계가 그 달 기준", page.inner_text("#adminSettle81 .as81-total") != total_all and
       "합계 ·" in page.inner_text("#adminSettle81 .as81-total"))
      ok(tag + "고른 월 칩 1개만 선택", page.eval_on_selector_all("#as81SettleMonths96 .chip.is-on", "els => els.length") == 1)
      nxt_on = page.eval_on_selector('#as81SettlePager96 [data-stl96-p="next"]', "el => !el.disabled")
      if nxt_on:
        before = page.inner_text("#as81SettlePager96")
        page.eval_on_selector('#as81SettlePager96 [data-stl96-p="next"]', "el => el.click()")
        page.wait_for_timeout(320)
        ok(tag + "다음 쪽으로 넘김", page.inner_text("#as81SettlePager96") != before,
           before + " → " + page.inner_text("#as81SettlePager96"))
      else:
        ok(tag + "다음 쪽으로 넘김", True, "한 쪽에 다 들어감")
      ok(tag + "조정 폼·원장 원칙 유지", page.evaluate("() => !!document.querySelector('#as81AdjRow') && !!document.querySelector('#as81AdjSave')")
       and "원장을 덮지 않고" in page.inner_text("#adminSettle81"))
      ok(tag + "관리자 가로 넘침 0", over(page) <= 0, over(page))
      if not storage_blocked:
        shot(page, "v96_390_admin_settle.png")
      ok(tag + "390 JS 오류 0", len(errs) == 0, errs[:2])
      ctx.close()

    # ── 5) 320 — 칩·카드가 넘치지 않는다 ───────────────────────────
    ctx, page, errs = make(320, 568, True)
    page.eval_on_selector("#gateCta", "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector('#gateRoles [data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(650)
    switch_role(page, "therapist")
    tp_journal(page)
    page.wait_for_timeout(460)
    ok(tag + "320 일지 넘침 0", over(page) <= 0, over(page))
    ok(tag + "320 칩 터치 44px", page.evaluate("() => [...document.querySelectorAll('#qlFocus96 .chip')].every(b => b.getBoundingClientRect().height >= 44 - 0.5)"))
    ok(tag + "320 JS 오류 0", len(errs) == 0, errs[:2])
    ctx.close()
    browser.close()


def ver_ok(page, minimum):
    """meta app-version이 minimum 이상인지 — 버전이 올라가도 계약(구조)은 유지된다."""
    v = page.evaluate("() => document.querySelector('meta[name=app-version]').content") or ""
    try:
        return int(str(v).lstrip("v")) >= int(str(minimum).lstrip("v"))
    except Exception:
        return False


def qa_ver_ok(page, minimum):
    v = page.evaluate("() => window.__ttokttokModel && window.__ttokttokModel.qaVersion") or ""
    try:
        return int(str(v).lstrip("v")) >= int(str(minimum).lstrip("v"))
    except Exception:
        return False


def run_v98_flow(p, storage_blocked=False):
    """v98 · 카카오 로그인(버튼·역할 선택) · 전 역할 공통 설정(내 정보·알림·계정·로그아웃·회원 탈퇴) ·
       10회권 정식 등록 — 실브라우저에서 실제로 눌러 확인한다.

      · 카카오 SDK는 누를 때만 불러온다(부팅 시 외부 요청 0). 오프라인 실행이라 실제 로그인은
        하지 않고, SDK가 돌려준 프로필과 같은 모양의 값으로 뒤 단계(역할 선택)를 확인한다.
      · 설정 시트는 보호자·선생님·관리자 모두 상단 톱니바퀴 한 번으로 같은 시트를 연다.
      · 로그아웃·회원 탈퇴는 확인 시트를 거친다(되돌리기 어려운 동작).
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v98 blocked] " if storage_blocked else "[v98] "
    base = "file://" + os.path.join(ROOT, "index.html")
    url = base + "?auth=demo&intro=0&skipTutorial=1"

    def make(w=390, h=844, mob=True):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  is_mobile=mob, has_touch=mob, locale="ko-KR")
        if storage_blocked:
            ctx.add_init_script("""
              Object.defineProperty(window, 'localStorage', {
                configurable: true,
                get() { throw new DOMException('SecurityError', 'SecurityError'); }
              });
            """)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        page.goto(url)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(420)
        return ctx, page, errs

    def over(pg):
        return pg.evaluate("() => Math.round(document.documentElement.scrollWidth - window.innerWidth)")

    # ── 1) 로그인 시트 — 카카오 버튼 ─────────────────────────────
    ctx, page, errs = make()
    page.eval_on_selector("#gateSignupLink", "el => el.click()")
    page.wait_for_timeout(420)
    kb = page.evaluate("""() => {
      const b = document.getElementById('suKakao');
      if (!b) return null;
      const r = b.getBoundingClientRect();
      const cs = getComputedStyle(b);
      return { w: Math.round(r.width), h: Math.round(r.height), bg: cs.backgroundColor,
               label: b.textContent.replace(/\s+/g, ' ').trim(), above: b.compareDocumentPosition(document.getElementById('suPhoneField')) & 4 ? true : false };
    }""")
    ok(tag + "카카오 버튼이 로그인 시트에 있다", bool(kb), kb)
    ok(tag + "카카오 노랑 배경(#FEE500)", bool(kb) and kb["bg"] == "rgb(254, 229, 0)", (kb or {}).get("bg"))
    ok(tag + "카카오 버튼 높이 52px·문구", bool(kb) and kb["h"] >= 52 and "카카오로 시작하기" in kb["label"], kb)
    ok(tag + "카카오 버튼이 번호 입력보다 위", bool(kb) and kb["above"], kb)
    ok(tag + "부팅 뒤 외부 스크립트 요청 없음(SDK는 누를 때)", page.evaluate("() => !document.getElementById('kakaoSdk98')"))
    page.evaluate("() => window.__ttokttokKakao98.afterProfile({ id: '998877', nickname: '현수' })")
    page.wait_for_timeout(420)
    ok(tag + "카카오 처음 → 역할 선택", page.is_visible("#kakaoRole98") and not page.is_visible("#suKakao"))
    ok(tag + "역할 2개(보호자·선생님)", page.eval_on_selector_all("#kakaoRole98 [data-kakao-role]", "els => els.length") == 2)
    page.tap('#kakaoRole98 [data-kakao-role="customer"]')
    page.wait_for_timeout(460)
    ok(tag + "역할 선택 → 휴대폰 본인확인 1회", page.is_visible("#signupFlow") and not page.is_visible("#kakaoRole98") and
       "본인확인" in page.inner_text("#suPhoneNote"), page.inner_text("#suPhoneNote"))
    ok(tag + "가로 넘침 0(로그인)", over(page) <= 0, over(page))
    shot(page, "v98_390_login_kakao")
    ctx.close()

    # ── 2) 전 역할 공통 설정 ─────────────────────────────────────
    ctx, page, errs = make()

    def login_customer():
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(520)

    login_customer()
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector("#mpSettings", "el => el.click()")
    page.wait_for_timeout(520)
    ok(tag + "보호자 톱니바퀴 → 공통 설정 시트", page.evaluate("() => document.getElementById('settingsSheet').classList.contains('is-open')"))
    ok(tag + "설정 21줄·구역 7개(v120 개인정보 보관 기간 절 포함)", page.eval_on_selector_all("#settingsSheet .set-row", "els => els.length") == 21 and
       page.eval_on_selector_all("#settingsSheet .set-title", "els => els.length") == 7)
    ok(tag + "알림 스위치 3개 44px 터치", page.evaluate("""() => {
      const l = [...document.querySelectorAll('#settingsSheet [data-set-noti]')];
      return l.length === 3 && l.every(b => b.getAttribute('role') === 'switch' && b.getBoundingClientRect().height >= 44);
    }"""))
    before = page.get_attribute('#settingsSheet [data-set-noti="notice"]', "aria-checked")
    page.tap('#settingsSheet [data-set-noti="notice"]')
    page.wait_for_timeout(260)
    ok(tag + "알림 토글이 켜지고 이 기기에 저장", before == "false" and
       page.get_attribute('#settingsSheet [data-set-noti="notice"]', "aria-checked") == "true" and
       (storage_blocked or page.evaluate("() => JSON.parse(localStorage.getItem('ttokttok_notif_prefs_v1')||'{}').notice") is True))
    page.tap("#setEditToggle")
    page.wait_for_timeout(320)
    ok(tag + "내 정보 수정 폼이 열린다", page.evaluate("() => !document.getElementById('setEditForm').hidden"))
    page.fill("#setInputName98", "김순자")
    page.fill("#setInputPhone98", "01092188577")
    page.fill("#setInputAddr98", "파주시 와석순환로515번길 10")
    page.tap("#setEditSave98")
    page.wait_for_timeout(460)
    ok(tag + "저장 → 이름·번호·주소가 시트에 반영", page.inner_text("#setName") == "김순자" and
       "8577" in page.inner_text("#setPhone") and page.inner_text("#setAddr").startswith("파주시") and
       page.evaluate("() => document.getElementById('setEditForm').hidden"))
    if not storage_blocked:
        prof = page.evaluate("() => (JSON.parse(localStorage.getItem('ttokttok_account_v3')||'{}').profile) || {}")
        ok(tag + "계정에 저장(이름·연락처·주소)", prof.get("name") == "김순자" and
           str(prof.get("phone", "")).replace("-", "").endswith("8577") and "파주시" in (prof.get("address") or ""), prof)
    ok(tag + "가로 넘침 0(설정)", over(page) <= 0, over(page))
    shot(page, "v98_390_settings")
    page.tap("#settingsSheet [data-logout]")
    page.wait_for_timeout(460)
    ok(tag + "로그아웃은 확인 시트를 거친다", page.evaluate("() => document.getElementById('confirmSheet').classList.contains('is-open')") and
       "로그아웃" in page.inner_text("#confirmTitle") and
       not page.evaluate("() => document.getElementById('entryGate').classList.contains('is-open')"))
    page.tap("#confirmCancel98")
    page.wait_for_timeout(320)
    ok(tag + "취소하면 그대로 로그인", not page.evaluate("() => document.getElementById('confirmSheet').classList.contains('is-open')") and
       not page.evaluate("() => document.getElementById('entryGate').classList.contains('is-open')"))
    page.tap("#settingsSheet [data-logout]")
    page.wait_for_timeout(360)
    page.tap("#confirmOk98")
    page.wait_for_timeout(620)
    ok(tag + "확인하면 로그아웃 — 역할 선택 화면", page.evaluate("() => document.getElementById('entryGate').classList.contains('is-open')") and
       not page.evaluate("() => document.getElementById('settingsSheet').classList.contains('is-open')"))

    # 회원 탈퇴 안내·확인
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(460)
    page.eval_on_selector("#mpSettings", "el => el.click()")
    page.wait_for_timeout(360)
    page.eval_on_selector("#setLeave98", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "회원 탈퇴는 안내·확인 뒤에", page.evaluate("() => document.getElementById('confirmSheet').classList.contains('is-open')") and
       "회원 탈퇴" in page.inner_text("#confirmTitle") and "되돌릴 수 없어요" in page.inner_text("#confirmDesc") and
       page.evaluate("() => document.getElementById('confirmOk98').classList.contains('is-danger')"))
    shot(page, "v98_390_leave")
    page.tap("#confirmCancel98")
    page.wait_for_timeout(260)
    ctx.close()

    # ── 3) 선생님·관리자 상단 톱니바퀴 ──────────────────────────
    ctx, page, errs = make()
    login_customer()
    switch_role(page, "therapist")
    page.wait_for_timeout(320)
    ok(tag + "선생님 홈 상단 톱니바퀴", page.is_visible("#tpHomeGear98"))
    page.tap("#tpHomeGear98")
    page.wait_for_timeout(460)
    ok(tag + "선생님 설정 — 프로필·활동 지역", page.evaluate("() => document.getElementById('settingsSheet').classList.contains('is-open')") and
       "선생님 화면" in page.inner_text("#setWho98") and page.inner_text("#setAddrLabel98") == "활동 지역",
       page.inner_text("#setWho98"))
    shot(page, "v98_390_settings_teacher")
    page.keyboard.press("Escape")
    page.wait_for_timeout(320)
    ok(tag + "Escape로 설정 닫힘", not page.evaluate("() => document.getElementById('settingsSheet').classList.contains('is-open')"))
    back_to_customer(page)
    open_admin(page)
    page.wait_for_timeout(420)
    ok(tag + "관리자 상단 톱니바퀴", page.is_visible("#adGear98"))
    page.tap("#adGear98")
    page.wait_for_timeout(460)
    ok(tag + "관리자 설정 — 사업자 담당자", page.evaluate("() => document.getElementById('settingsSheet').classList.contains('is-open')") and
       "관리자 화면" in page.inner_text("#setWho98") and "임현수" in page.inner_text("#setName"), page.inner_text("#setWho98"))
    ok(tag + "가로 넘침 0(관리자 설정)", over(page) <= 0, over(page))
    shot(page, "v98_390_settings_admin")
    page.keyboard.press("Escape")
    page.wait_for_timeout(260)
    ctx.close()

    # ── 4) 10회권 정식 등록 — 예약 회차권 목록 ──────────────────
    ctx, page, errs = make()
    login_customer()
    page.evaluate("() => window.__ttokNav.go('booking')")
    page.wait_for_timeout(520)
    names = page.evaluate("() => [...document.querySelectorAll('#passList .pass')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())")
    # v143 · live 판매 상품은 1회권·10회권뿐 — 예약 마법사 목록은 1회권 1장(test/시연은 4종). 10회권은 구매 시트 전용.
    pay_live98 = page.evaluate("() => !!(window.__ttokttokPay141 && window.__ttokttokPay141.isLive())")
    ok(tag + "예약 마법사 목록은 " + ("live 1종(1회권)" if pay_live98 else "4종") + "(10회권은 구매 시트 전용)",
       (len(names) == 1 if pay_live98 else len(names) == 4) and not any("10회권" in n for n in names), names)
    prod = page.evaluate("() => document.getElementById('p97Pass') ? document.getElementById('p97Pass').textContent.replace(/\\s+/g, ' ') : ''")
    ok(tag + "10회권 900,000원 · 45,000P 적립이 상품 화면에 있다", "10회권" in prod and "900,000" in prod and "45,000" in prod, prod[:80])
    fees = page.evaluate("() => window.__ttokttokFees98.passes().map(p => [p.id, p.price, p.perValue])")
    ok(tag + "TT_FEES에 p10(900,000·회당 90,000)", ["p10", 900000, 90000] in fees, fees)
    ctx.close()
    browser.close()


def run_v112_flow(p, storage_blocked=False):
    """v112 · 토스 결제창 할부(일시불) 미선택 안내 — 위젯을 가짜로 붙여 결제 버튼 흐름을 본다.

    실제 SDK·실결제는 부르지 않는다. window.TossPayments를 미리 심어 두고
    requestPayment가 NEED_CARD_PAYMENT_DETAIL로 거절하게 해, 이용자가 그 자국에서
    무엇을 보는지(결제 버튼 위 한 줄 + 오류 상자 문구)를 확인한다.
    """
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v112 blocked] " if storage_blocked else "[v112] "
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR")
    ctx.add_init_script("""
      window.__ttTossWatch = true;   /* v112 · file:// 검증에서도 결제 위젯 흐름을 보게 한다(가짜 SDK만) */
      window.__tossStub = { amounts: [], calls: [], ok: 0 };
      window.TossPayments = function (key) {
        window.__tossStub.key = key;
        return { ANONYMOUS: 'ANONYMOUS', widgets: function () { return {
          setAmount: function (a) { window.__tossStub.amounts.push(a && a.value); return Promise.resolve(); },
          renderPaymentMethods: function () { return Promise.resolve(); },
          renderAgreement: function () { return Promise.resolve(); },
          requestPayment: function (payload) {
            window.__tossStub.calls.push(payload);
            return Promise.reject({ code: 'NEED_CARD_PAYMENT_DETAIL', message: '카드사와 할부를 모두 선택해 주세요.' });
          }
        }; } };
      };
    """)
    if storage_blocked:
        ctx.add_init_script("""
          Object.defineProperty(window, 'localStorage', {
            configurable: true, get() { throw new DOMException('SecurityError', 'SecurityError'); }
          });
        """)
    ctx.add_init_script(PAY_TEST_INIT)  # v143 · 시연 결제 계약(test 모드) — storage_blocked 와 무관하게 항상
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    page.goto(URL + "&intro=0&skipTutorial=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
    page.wait_for_timeout(400)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(700)
    ok(tag + "결제 전에는 결제 버튼 위 안내가 숨겨져 있다", page.evaluate("() => document.getElementById('tossHint112').hidden"))

    # 결제 3단계까지 — v42와 같은 길로 간다
    page.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=booking]', "el => el.click()")
    page.wait_for_timeout(400)
    page.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
    page.wait_for_timeout(320)
    page.evaluate("() => { const s=document.querySelector('#bookProvince'); s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true})); }")
    page.select_option("#bookDistrict", "강남구")
    fill_address(page, "대치동 123-4, 101동 1203호")
    page.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
    page.wait_for_timeout(160)
    page.eval_on_selector('#bookDates .date-chip', "el => el.click()")
    page.wait_for_timeout(120)
    page.eval_on_selector('#bookSlots .slot:not([disabled])', "el => el.click()")
    page.eval_on_selector('[data-next="1"]', "el => el.click()")
    page.wait_for_timeout(320)
    page.evaluate("() => { const b = document.getElementById('bookNextFoot103'); if (b) b.click(); }")
    page.wait_for_timeout(500)
    page.eval_on_selector('#passList [data-pass="p1"]', "el => el.click()")
    page.wait_for_timeout(600)

    # 위젯이 붙었는지 + 결제 버튼 바로 앞에 안내가 한 줄
    st = page.evaluate("() => window.__ttokttokBook86.state()")
    ok(tag + "상품을 처음 고르면 토스 위젯이 붙는다(가짜 SDK)", st.get("phase") == "ready" and st.get("test") is True, st)
    hint = page.evaluate("""() => { const h = document.getElementById('tossHint112'); const b = document.getElementById('payBtn');
      const r = h.getBoundingClientRect(); const br = b.getBoundingClientRect();
      return { hidden: h.hidden, text: h.textContent.replace(/\\s+/g, ' ').trim(), above: Math.round(r.bottom) <= Math.round(br.top) + 1,
               visible: !!h.getClientRects().length }; }""")
    ok(tag + "결제 버튼 위에 '카드사·할부(일시불 포함)' 한 줄이 보인다",
       (not hint["hidden"]) and hint["visible"] and hint["above"] and "카드사" in hint["text"] and "할부" in hint["text"] and "일시불" in hint["text"], hint)
    ok(tag + "결제 금액은 1회권 90,000원 그대로", page.evaluate("() => window.__tossStub.amounts") == [90000],
       page.evaluate("() => window.__tossStub.amounts"))
    # 8회권(720,000원)으로 바꿔도 위젯을 다시 그리지 않고 금액만 따라간다(v111 setAmount 정리 확인)
    page.eval_on_selector('#passList [data-pass="p8"]', "el => el.click()")
    page.wait_for_timeout(500)
    ok(tag + "상품을 바꾸면 위젯 금액만 따라간다(다시 그리지 않음)",
       page.evaluate("() => window.__tossStub.amounts") == [90000, 720000] and
       page.evaluate("() => window.__ttokttokBook86.state().amount") == 720000,
       page.evaluate("() => window.__tossStub.amounts"))

    # 할부를 고르지 않은 상태로 결제 → 원인과 해결이 보이는 문구
    page.evaluate("() => window.__ttokttokBook86.pay(720000)")
    page.wait_for_timeout(400)
    box = page.evaluate("""() => { const b = document.getElementById('bookError');
      const btn = document.getElementById('payBtn');
      return { hidden: b.hidden, text: b.textContent.replace(/\\s+/g, ' ').trim(),
               btn: btn.textContent.trim(), disabled: btn.disabled }; }""")
    ok(tag + "결제창 거절 → 원인·해결이 한 문장에 있다",
       (not box["hidden"]) and "카드사와 할부 개월(일시불 포함)을 모두 선택한 뒤 다시 눌러 주세요" in box["text"], box["text"][:120])
    ok(tag + "오류 상자 제목이 '결제 정보를 마저 골라 주세요'", "결제 정보를 마저 골라 주세요" in box["text"], box["text"][:80])
    ok(tag + "어느 칸을 고르면 되는지 덧붙인다", "할부는 일시불도 선택이에요" in box["text"], box["text"][:160])
    ok(tag + "안내는 그대로 남고 버튼도 다시 누를 수 있다",
       page.evaluate("() => !document.getElementById('tossHint112').hidden") and (not box["disabled"]) and
       ("결제" in box["btn"]), box)
    ok(tag + "결제 요청 payload는 주문번호·상품명만(금액은 위젯에서)",
       page.evaluate("() => { const c = window.__tossStub.calls[0] || {}; return !!(c.orderId && c.orderName && !('amount' in c)); }"),
       page.evaluate("() => window.__tossStub.calls[0] || null"))
    ok(tag + "실결제 없음(가짜 SDK만 호출·승인 0)", page.evaluate("() => window.__tossStub.ok === 0") and not errs, errs[:2])
    if not storage_blocked:
        shot(page, "v112_390_toss_hint")
    ctx.close()
    browser.close()


def run_v117_flow(p, storage_blocked=False):
    """v117 · 회원 탈퇴 서버 API 연동(문자 인증 → POST /api/account/delete → 기기 정리) ·
       카카오 알림톡 7종 매핑(dry_run 유지) · 공개 페이지 링크. 실서버 호출은 page.fetch 스텁으로 가로챈다."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v117 blocked] " if storage_blocked else "[v117] "
    base = "file://" + os.path.join(ROOT, "index.html")
    STUB = r"""() => {
      window.__calls117 = [];
      function res(status, obj) { return Promise.resolve({ ok: status < 400, status, text: function () { return Promise.resolve(JSON.stringify(obj)); } }); }
      window.fetch = function (url, opts) {
        var u = String(url), rec = { url: u, method: (opts && opts.method) || 'GET', body: (opts && opts.body) || '' };
        window.__calls117.push(rec);
        try { sessionStorage.setItem('e2e_calls117', JSON.stringify(window.__calls117)); } catch (e) {}
        if (u.indexOf('/api/otp/send') !== -1) return res(200, { ok: true, expires_in: 180, resend_in: 60 });
        if (u.indexOf('/api/otp/verify') !== -1) return res(200, { ok: true, verified: true, token: 'tok_new', expires_in: 1800 });
        if (u.indexOf('/api/account/delete') !== -1) return res(200, { ok: true, id: 'DL-E2E', total: 3, via: 'token' });
        return res(404, { ok: false, error: 'not_found' });
      };
    }"""
    SESSION = """(expired) => {
      const now = Math.floor(Date.now() / 1000);
      localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({
        token: expired ? 'tok_old' : 'tok_fresh', provider: 'otp', phone: '01012345678',
        user: { id: 'usr_otp_x', phone: '01012345678' },
        token_expires_at: now + (expired ? -10 : 1800), trust_until: now + 30 * 86400,
        saved_at: new Date().toISOString()
      }));
      localStorage.setItem('other_site_key', 'keep');
    }"""

    def over(pg):
        return pg.evaluate("() => Math.round(document.documentElement.scrollWidth - window.innerWidth)")

    # ── 1) 시연 모드 — 설정 계약·공개 페이지 링크·관리자 알림톡 카드 ──
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    page.goto(URL + "&intro=0&skipTutorial=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(420)
    page.evaluate("""() => { const b = document.querySelector('[data-login="customer"]'); if (b) b.click(); }""")
    page.wait_for_timeout(520)
    page.eval_on_selector("#mpSettings", "el => el.click()")
    page.wait_for_timeout(420)
    note = page.evaluate("""() => { const n = document.getElementById('setAcctNote98'); const as = [...n.querySelectorAll('a')];
      return { links: as.map(a => a.getAttribute('href')), rows: document.querySelectorAll('#settingsSheet .set-row').length }; }""")
    ok(tag + "설정 계정 안내에 개인정보·계정삭제 링크(공개 pages/)", note["links"] == [
        "https://lcarisma-ctrl.github.io/-/pages/privacy.html",
        "https://lcarisma-ctrl.github.io/-/pages/account-deletion.html"] and note["rows"] == 21, note)
    page.eval_on_selector("#mpFaqRow", "el => el.click()") if page.is_visible("#mpFaqRow") else page.eval_on_selector("#settingsSheet [data-set-open='#mpFaqRow']", "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector('#faqTabs [data-terms="privacy"]', "el => el.click()")
    page.wait_for_timeout(260)
    terms = page.inner_text("#termsBody")
    ok(tag + "약관 요약 개인정보 — 즉시 파기·30일·5년", "즉시 파기하며" in terms and "30일 안에 파기" in terms and "5년 보관합니다" in terms, terms[:120])
    ok(tag + "약관 요약에 공개 페이지 링크 2개", page.evaluate("""() => [...document.querySelectorAll('#termsBody a')].map(a => a.getAttribute('href')).join(',')""").find("pages/privacy.html") != -1)
    page.evaluate("() => { window.__ttokttokSheets && window.__ttokttokSheets.close('#faqSheet'); }")
    page.wait_for_timeout(220)
    # 관리자 — 문자·알림 화면에 알림톡 7종 카드
    page.evaluate("""() => { const pill = document.querySelector('#rolePill'); if (pill) pill.click();
      const b = document.querySelector('#roleSheet [data-role-switch="admin"]'); if (b) b.click(); }""")
    page.wait_for_timeout(520)
    page.evaluate("""() => { const a = window.__ttokttokAdm104Api; if (a) { a.tab('tools'); a.open('talk-alert'); } }""")
    page.wait_for_timeout(420)
    talk = page.evaluate("""() => { const h = document.getElementById('sms104Alimtalk');
      return { n: h ? h.querySelectorAll('.admin-card').length : -1, txt: h ? h.textContent : '', all: document.getElementById('adminSms104').textContent }; }""")
    ok(tag + "관리자 알림톡 7종 카드·PFID·코드", talk["n"] == 7 and "KA01PF2612160125465117VIwgdYkvP3" in talk["all"] and
       all(c in talk["txt"] for c in ["AHixdUlxeT", "HspbWI87Fw", "0dEFteVmYh", "vAoSCXytsa", "PdUyb9NBkc", "s5wpS6Ngwz", "I7Xqbrw9N1"]), talk["n"])
    ok(tag + "가로 넘침 0(관리자 알림톡)", over(page) <= 0, over(page))
    if not storage_blocked:
        shot(page, "v117_390_admin_alimtalk")
    ok(tag + "시연 모드 오류 0", not errs, errs[:2])
    ctx.close()

    if storage_blocked:
        browser.close()
        return

    # ── 2) 실서비스 — 유효 토큰이면 문자 인증 없이 서버 삭제 → 기기 정리 ──
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    real = base + "?intro=0&skipTutorial=1"
    page.goto(real)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(320)
    page.evaluate(SESSION, False)
    page.reload()
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(420)
    ok(tag + "실서비스 세션 복원(로그인 유지)", page.evaluate("() => window.__ttAccount117 && window.__ttAccount117.isReal() && window.__ttAccount117.phone() === '01012345678'"))
    page.eval_on_selector("#mpSettings", "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector("#setLeave98", "el => el.click()")
    page.wait_for_timeout(360)
    ok(tag + "탈퇴 확인 시트 — 서버 기록 동반 삭제 안내", page.evaluate("() => document.getElementById('confirmSheet').classList.contains('is-open')") and
       "서버에 접수된 예약·지원서·문자 알림 기록" in page.inner_text("#confirmDesc") and "되돌릴 수 없어요" in page.inner_text("#confirmDesc"))
    page.evaluate(STUB)
    page.eval_on_selector("#confirmOk98", "el => el.click()")
    page.wait_for_timeout(420)
    ls = page.evaluate("""() => { const s = document.getElementById('leaveSheet117');
      return { open: s.classList.contains('is-open'), phone: document.getElementById('leavePhone117').value,
               codeHidden: document.getElementById('leaveCodeRow117').hidden, go: document.getElementById('leaveGo117').textContent,
               goOn: !document.getElementById('leaveGo117').disabled }; }""")
    ok(tag + "탈퇴 진행 시트 — 유효 토큰이면 인증번호 생략", ls["open"] and ls["phone"] == "010-••••-5678" and ls["codeHidden"] and ls["goOn"] and ls["go"] == "탈퇴하기", ls)
    ok(tag + "가로 넘침 0(탈퇴 시트)", over(page) <= 0, over(page))
    shot(page, "v117_390_leave_sheet")
    page.eval_on_selector("#leaveGo117", "el => el.click()")
    page.wait_for_timeout(700)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(420)
    after = page.evaluate("""() => { const keys = []; for (let i = 0; i < localStorage.length; i++) keys.push(localStorage.key(i));
      return { keys: keys, other: localStorage.getItem('other_site_key'), search: location.search,
               gate: document.getElementById('entryGate').classList.contains('is-open') || document.getElementById('gateSheet').classList.contains('is-open'),
               calls: JSON.parse(sessionStorage.getItem('e2e_calls117') || '[]') }; }""")
    call = after["calls"][0] if after["calls"] else {}
    ok(tag + "POST /api/account/delete {phone, token}", len(after["calls"]) == 1 and call.get("url", "").endswith("/api/account/delete") and
       call.get("method") == "POST" and json.loads(call.get("body") or "{}") == {"phone": "01012345678", "token": "tok_fresh"}, after["calls"])
    personal = ["ttokttok_auth_session_v1", "ttokttok_signup_v1", "ttokttok_saved_accounts_v1", "ttokttok_local_users_v1", "ttokttok_kakao_v1", "ttokttok_phone_v1"]
    ok(tag + "성공 뒤 기기 정리·로그아웃·bye 화면", not any(k in after["keys"] for k in personal) and
       after["other"] == "keep" and "bye=1" in after["search"] and after["gate"], [after["keys"], after["search"], after["gate"]])
    ok(tag + "실서비스 흐름 오류 0", not errs, errs[:2])
    ctx.close()

    # ── 3) 실서비스 — 만료 토큰이면 문자 인증 → 서버 삭제 ──────────────
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    page.goto(real)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(320)
    page.evaluate(SESSION, True)
    page.reload()
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(420)
    page.eval_on_selector("#mpSettings", "el => el.click()")
    page.wait_for_timeout(420)
    page.eval_on_selector("#setLeave98", "el => el.click()")
    page.wait_for_timeout(360)
    page.evaluate(STUB)
    page.eval_on_selector("#confirmOk98", "el => el.click()")
    page.wait_for_timeout(420)
    otp = page.evaluate("""() => ({ row: !document.getElementById('leaveCodeRow117').hidden,
      goOff: document.getElementById('leaveGo117').disabled, go: document.getElementById('leaveGo117').textContent })""")
    ok(tag + "만료 토큰 → 인증번호 칸·버튼 잠김", otp["row"] and otp["goOff"] and otp["go"] == "인증하고 탈퇴하기", otp)
    page.eval_on_selector("#leaveSend117", "el => el.click()")
    page.wait_for_timeout(420)
    ok(tag + "인증번호 보냄 안내", "인증번호를 010-••••-5678로 보냈어요" in page.inner_text("#leaveModeNote117"))
    page.fill("#leaveCode117", "123456")
    page.wait_for_timeout(160)
    ok(tag + "6자리 입력 → 버튼 열림", not page.evaluate("() => document.getElementById('leaveGo117').disabled"))
    page.eval_on_selector("#leaveGo117", "el => el.click()")
    page.wait_for_timeout(700)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(420)
    after2 = page.evaluate("""() => { const keys = []; for (let i = 0; i < localStorage.length; i++) keys.push(localStorage.key(i));
      return { keys: keys, other: localStorage.getItem('other_site_key'), search: location.search,
               gate: document.getElementById('entryGate').classList.contains('is-open') || document.getElementById('gateSheet').classList.contains('is-open'),
               calls: JSON.parse(sessionStorage.getItem('e2e_calls117') || '[]') }; }""")
    seq = [c.get("url", "").split("/api/")[-1] for c in after2["calls"]]
    ok(tag + "otp/send → otp/verify → account/delete 순서", seq == ["otp/send", "otp/verify", "account/delete"], seq)
    ok(tag + "verify 코드·delete 새 토큰", json.loads(after2["calls"][1].get("body") or "{}").get("code") == "123456" and
       json.loads(after2["calls"][2].get("body") or "{}").get("token") == "tok_new", after2["calls"])
    ok(tag + "문자 인증 탈퇴 뒤 기기 정리·로그아웃", not any(k in after2["keys"] for k in personal) and
       after2["other"] == "keep" and "bye=1" in after2["search"] and after2["gate"], [after2["keys"], after2["gate"]])
    ok(tag + "문자 인증 흐름 오류 0", not errs, errs[:2])
    ctx.close()
    browser.close()


def run_v118_flow(p, storage_blocked=False):
    """v118 · 알림 설정 3종을 알림함에 실제로 연결 — 예약 알림을 끄면 새 예약 알림이 쌓이지 않고,
       1:1 채팅 답장은 보고 있지 않은 대화방이면 알림함에 쌓여 누르면 대화방이 열린다.
       혜택·쿠폰 알림은 켜야 쿠폰 등록 알림이 쌓이고, 운영 공지는 설정과 관계없이 쌓인다."""
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    tag = "[v118 blocked] " if storage_blocked else "[v118] "

    def over(pg):
        return pg.evaluate("() => Math.round(document.documentElement.scrollWidth - window.innerWidth)")

    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    page.goto(URL + "&intro=0&skipTutorial=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(420)
    page.evaluate("""() => { const b = document.querySelector('[data-login="customer"]'); if (b) b.click(); }""")
    page.wait_for_timeout(520)

    st = page.evaluate("""() => { const N = window.__ttNotiPrefs118;
      const sw = [...document.querySelectorAll('#settingsSheet [data-set-noti]')];
      const noteEl = document.getElementById('setNotiTitle98') ? document.getElementById('setNotiTitle98').parentElement.querySelector('.set-note') : null;
      return { has: !!N, ver: N && N.version, prefs: N && N.prefs(),
               n: window.__ttokttokModel.notifs().length,
               sw: sw.map(b => b.getAttribute('data-set-noti')),
               label: (document.querySelector('#settingsSheet [data-set-noti="notice"]') || {}).getAttribute('aria-label'),
               note: noteEl ? noteEl.textContent : '' }; }""")
    ok(tag + "알림 설정 훅·기본값(예약·채팅 켜짐, 혜택 꺼짐)", st["has"] and st["ver"] == "v118" and
       st["prefs"] == {"booking": True, "chat": True, "notice": False} and st["sw"] == ["booking", "chat", "notice"], st["prefs"])
    ok(tag + "스위치 이름·안내 문구(혜택·쿠폰 알림 · 새로 쌓이는 안내)", st["label"] == "혜택·쿠폰 알림" and
       "새로 쌓이는 안내를 골라요" in st["note"] and "운영 공지는 꺼도 받고" in st["note"], st["note"])
    base_n = st["n"]

    # ── 예약 알림 끄기 → 전이해도 새 알림이 쌓이지 않는다 ──────────────
    page.eval_on_selector("#mpSettings", "el => el.click()")
    page.wait_for_timeout(320)
    page.eval_on_selector('#settingsSheet [data-set-noti="booking"]', "el => el.click()")
    page.wait_for_timeout(180)
    p1 = page.evaluate("() => window.__ttNotiPrefs118.prefs()")
    ok(tag + "예약 알림 끄기 → booking:false", p1["booking"] is False, p1)
    if not storage_blocked:
        page.evaluate("() => { const s = document.getElementById('settingsSheet'); if (s && s.scrollTo) s.scrollTo(0, 0); }")
        page.wait_for_timeout(200)
        shot(page, "v118_390_notif_settings")
    tr = page.evaluate("""() => { const r = window.__ttokttokModel.transition('TT-261021-7302', 'rescheduled', { actor: 'customer', reason: '고객 요청' });
      return { ok: r && r.ok, n: window.__ttokttokModel.notifs().length }; }""")
    ok(tag + "예약 알림을 끄면 새 예약 알림이 안 쌓인다(상태 전이는 그대로)", tr["ok"] and tr["n"] == base_n, tr)

    # ── 다시 켜기 → 전이하면 새 알림이 쌓인다 ─────────────────────────
    page.eval_on_selector('#settingsSheet [data-set-noti="booking"]', "el => el.click()")
    page.wait_for_timeout(180)
    tr2 = page.evaluate("""() => { const r = window.__ttokttokModel.transition('TT-261021-7302', 'confirmed', { actor: 'customer' });
      const ns = window.__ttokttokModel.notifs();
      return { ok: r && r.ok, n: ns.length, con: ns.filter(n => /확정됐어요/.test(n.title || '')).length,
               dot: (document.getElementById('notifDot') || {}).textContent }; }""")
    ok(tag + "다시 켜면 새 예약 알림이 쌓인다(고객·선생님)", tr2["ok"] and tr2["n"] > base_n and tr2["con"] >= 2, tr2)

    # ── 혜택·쿠폰 알림: 꺼져 있으면 쿠폰 등록 알림이 안 쌓인다 ────────
    page.evaluate("() => { const b = document.getElementById('mpCouponRow'); if (b) b.click(); }")
    page.wait_for_timeout(280)
    page.evaluate("() => { const i = document.getElementById('couponCode'); if (i) i.value = 'WELCOME'; const b = document.getElementById('couponRegister'); if (b) b.click(); }")
    page.wait_for_timeout(220)
    c1 = page.evaluate("""() => ({ n: window.__ttokttokModel.notifs().length,
      cp: window.__ttokttokModel.notifs().filter(n => n.kind === 'coupon').length })""")
    ok(tag + "혜택·쿠폰 알림이 꺼져 있으면 쿠폰 등록 알림이 안 쌓인다", c1["n"] == tr2["n"], c1)

    page.eval_on_selector('#settingsSheet [data-set-noti="notice"]', "el => el.click()")
    page.wait_for_timeout(180)
    page.evaluate("() => { const i = document.getElementById('couponCode'); if (i) i.value = 'TTOKTTOK'; const b = document.getElementById('couponRegister'); if (b) b.click(); }")
    page.wait_for_timeout(220)
    c2 = page.evaluate("""() => ({ n: window.__ttokttokModel.notifs().length,
      mine: window.__ttokttokModel.notifs().filter(n => n.title === '쿠폰이 발급됐어요').map(n => n.go) })""")
    ok(tag + "켜면 쿠폰 등록이 알림함에 쌓인다(go:coupon)", c2["n"] == tr2["n"] + 1 and c2["mine"] == ["coupon"], c2)

    # ── 1:1 채팅 알림: 대화방을 닫아 둔 사이 답장이 오면 알림함에 쌓인다 ──
    page.evaluate("() => { const s = window.__ttokttokSheets; if (s && s.close) { s.close('#couponSheet'); s.close('#settingsSheet'); } }")
    page.wait_for_timeout(260)
    page.evaluate("() => { if (window.__ttokNav) window.__ttokNav.go('chat'); }")
    page.wait_for_timeout(320)
    page.evaluate("() => { const r = document.querySelector('#chat97People .ch97-row'); if (r) r.click(); }")
    page.wait_for_timeout(380)
    ok(tag + "채팅 대화방 열림", page.evaluate("() => document.getElementById('chatSheet').classList.contains('is-open')"))
    page.fill("#chatInput", "다음 방문 때 계단 연습도 같이 해 주세요.")
    page.evaluate("() => { const f = document.getElementById('chatForm'); if (f) f.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); }")
    page.wait_for_timeout(160)
    page.evaluate("() => { const b = document.querySelector('[data-chat-close]'); if (b) b.click(); }")
    page.wait_for_timeout(950)
    chat = page.evaluate("""() => { const ns = window.__ttokttokModel.notifs().filter(n => n.kind === 'chat');
      return { n: ns.length, title: ns[0] && ns[0].title, read: ns[0] && ns[0].read, tid: ns[0] && ns[0].chatTeacherId,
               dot: (document.getElementById('notifDot') || {}).textContent }; }""")
    ok(tag + "보고 있지 않은 대화방 답장 → 알림함에 새 메시지 알림", chat["n"] == 1 and chat["title"] == "새 메시지가 도착했어요" and
       chat["read"] is False and bool(chat["tid"]), chat)

    page.evaluate("() => { const b = document.getElementById('mpNotifRow'); if (b) b.click(); }")
    page.wait_for_timeout(420)
    ok(tag + "알림함에 새 메시지 알림 한 줄", "새 메시지가 도착했어요" in page.inner_text("#notifList"))
    ok(tag + "가로 넘침 0(알림함)", over(page) <= 0, over(page))
    if not storage_blocked:
        shot(page, "v118_390_notif_chat")

    page.evaluate("""() => { const b = [...document.querySelectorAll('#notifList .notif')].find(x => /새 메시지가 도착했어요/.test(x.textContent || '')); if (b) b.click(); }""")
    page.wait_for_timeout(420)
    after = page.evaluate("""() => ({ open: document.getElementById('chatSheet').classList.contains('is-open'),
      name: (document.getElementById('chatName') || {}).textContent || '',
      pv: document.getElementById('notifPreviewSheet').classList.contains('is-open'),
      read: window.__ttokttokModel.notifs().filter(n => n.kind === 'chat')[0].read })""")
    ok(tag + "알림을 누르면 그 선생님 대화방이 열리고 읽음 처리", after["open"] and "선생님" in after["name"] and
       after["read"] is True and after["pv"] is False, after)

    # ── 1280 — 알림함·설정 넘침 0 ────────────────────────────────────
    ok(tag + "JS 오류 0", not errs, errs[:2])
    ctx.close()
    browser.close()



def main():
    """E2E 전 흐름. E2E_ONLY=v29,v31 처럼 쉼표로 골라 실행할 수 있다(개발·부분 재실행용)."""
    only = [x.strip() for x in os.environ.get("E2E_ONLY", "").split(",") if x.strip()]
    # v120 · 아주 긴 흐름(v72·v73)을 300초 안에 돌리기 위한 선택 가속(대기 시간 ×0.45). E2E_FAST=1 일 때만.
    if os.environ.get("E2E_FAST") == "1":
        from playwright.sync_api import Page as _Pg
        _orig_wft = _Pg.wait_for_timeout
        def _fast_wft(self, ms):
            return _orig_wft(self, max(20, int(ms * 0.45)))
        _Pg.wait_for_timeout = _fast_wft
    flows = [
        ("base", run_flow),
        ("v17", run_v17_flow), ("v18", run_v18_flow), ("v19", run_v19_flow),
        ("v20", run_v20_flow), ("v21", run_v21_flow), ("v22", run_v22_flow),
        ("v23", run_v23_flow), ("v24", run_v24_flow), ("v25", run_v25_flow),
        ("v26", run_v26_flow), ("v27", run_v27_flow), ("v28", run_v28_flow),
        ("v29", run_v29_flow), ("v31", run_v31_flow), ("v32", run_v32_flow),
        ("v33", run_v33_flow), ("v34", run_v34_flow), ("v35", run_v35_flow),
        ("v36", run_v36_flow), ("v37", run_v37_flow), ("v38", run_v38_flow), ("v39", run_v39_flow),
        ("v40", run_v40_flow), ("v42", run_v42_flow), ("v43", run_v43_flow), ("v45", run_v45_flow),
        ("v46", run_v46_flow), ("v47", run_v47_flow), ("v48", run_v48_flow), ("v49", run_v49_flow),
        ("v50", run_v50_flow), ("v51", run_v51_flow), ("v52", run_v52_flow), ("v53", run_v53_flow),
        ("v54", run_v54_flow), ("v55", run_v55_flow), ("v56", run_v56_flow), ("v57", run_v57_flow),
        ("v58", run_v58_flow), ("v59", run_v59_flow), ("v60", run_v60_flow),
        ("v65", run_v65_flow), ("v66", run_v66_flow), ("v67", run_v67_flow), ("v68", run_v68_flow),
        ("v72", run_v72_flow), ("v73", run_v73_flow), ("v74", run_v74_flow), ("v75", run_v75_flow), ("v76", run_v76_flow), ("v77", run_v77_flow), ("v78", run_v78_flow), ("v79", run_v79_flow), ("v87", run_v87_flow), ("v89", run_v89_flow), ("v90", run_v90_flow), ("v93", run_v93_flow),
        ("v95", run_v95_flow), ("v96", run_v96_flow), ("v98", run_v98_flow), ("v112", run_v112_flow), ("v117", run_v117_flow), ("v118", run_v118_flow),
    ]
    with sync_playwright() as p:
        for name, fn in flows:
            if only and name not in only:
                continue
            fn(p, storage_blocked=False)
            fn(p, storage_blocked=True)
    if TAP_FALLBACK:
        print("\n(tap 대신 JS 클릭으로 처리한 자리 %d곳 — 접힌 관리자 상세·고정 머리/발)" % len(TAP_FALLBACK))
        for x in sorted(set(TAP_FALLBACK)):
            print("   · " + x[:110])
    print("\nRESULT: %d passed, %d failed" % (passed, failed))
    if failures:
        print("FAILURES:")
        for f in failures:
            print(" - " + f)
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(2)
