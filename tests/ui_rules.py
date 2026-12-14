#!/usr/bin/env python3
"""똑똑쌤 UI 규칙 검사기 — 화면을 자동 순회하며 8가지 공통 규칙을 DOM 좌표로 판정한다.

  python3 tests/ui_rules.py --widths 390,1280 --roles customer,teacher,admin
  python3 tests/ui_rules.py --base live --widths 390 --only C14 --shots /tmp/shots
  python3 tests/ui_rules.py --base local --json /tmp/ui_rules.json
  python3 tests/ui_rules.py --max-height 1500 --fail-on mid   # 문서 높이 기준·실패 기준 조절

규칙(대표님이 반복 지적한 8항목):
  R1 세그먼트/탭 칸 채우기 — 칸 수 균등 분할·좌우 빈칸(실측 px)
  R2 가로 스크롤 레일 — 점 인디케이터·peek·카드 잘림/겹침
  R3 겹침·가림 — 떠 있는 탭바·FAB·하단 고정 버튼이 본문/입력란을 덮는 면적(px²)
  R4 토큰 일관성 — 카드 간격(12px)·라운드(20px)·글자 크기(20/16/12~13px)
  R5 중복 진입 — 같은 목적지로 가는 보이는 조작 2곳 이상
  R6 스크롤 길이 — 390px 문서 높이, 1,200px 초과 목록(관리자 탭 없음 포함)
  R7 구형 UI/옛 문구 — <select>, 금지 문구(수케어·베타·시연용), 밑줄 링크
  R8 레이어 깨짐 — 카드 밖 삐져나온 자식, 잘린 텍스트, 하단 바에 물린 글자

출력: 사람이 읽는 요약 + JSON(ui_rules_report.json) + exit code(위반 0/1).
규칙 정의·화면 추가 방법은 tests/UI-RULES.md 참고. 화면을 고치지 않는다(읽기 전용).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)
try:
    from playwright.sync_api import sync_playwright
except Exception as exc:  # pragma: no cover
    sys.exit("playwright 필요: %s" % exc)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIVE = "https://lcarisma-ctrl.github.io/-/?v=100&auth=demo&intro=0&skipTutorial=1"
LOCAL = "file://" + os.path.join(ROOT, "index.html") + "?v=100&auth=demo&intro=0&skipTutorial=1"

# ---------------------------------------------------------------------------
# 화면 목록 — 새 화면을 규칙 검사에 넣을 때 여기에 한 줄 추가한다.
#   key   : 보고서·캡처 파일 이름에 쓰는 짧은 id
#   label : 사람이 읽는 이름
#   role  : customer / teacher / admin
#   nav   : 페이지를 그 화면으로 옮기는 함수(pg) — 아래 helper만 쓰면 된다.
# ---------------------------------------------------------------------------
SCREENS: list[dict] = []


def screen(key, label, role, nav):
    SCREENS.append({"key": key, "label": label, "role": role, "nav": nav})


# ---- helpers -------------------------------------------------------------
def js(pg, expr, *args):
    return pg.evaluate(expr, *args)


def click(pg, sel):
    """숨은 요소여도 JS 클릭(데모 로그인은 appRoot가 inert라 네이티브 클릭이 막힌다)."""
    return pg.evaluate(
        "(s)=>{const e=document.querySelector(s); if(!e) return false; e.click(); return true;}",
        sel,
    )


def wait(pg, ms=350):
    pg.wait_for_timeout(ms)


def go_tab(pg, mode, tab):
    ok = click(pg, '.tabbar[data-mode="%s"] .tabbtn[data-tab="%s"]' % (mode, tab))
    wait(pg, 550)
    return ok


def go_role(pg, role):
    click(pg, "#rolePill")
    wait(pg, 250)
    ok = click(pg, '#roleSheet [data-role-switch="%s"]' % role)
    wait(pg, 800)
    return ok


def close_sheets(pg):
    pg.keyboard.press("Escape")
    wait(pg, 120)
    # 남아 있는 시트는 닫기 버튼으로 정리
    js(
        pg,
        """()=>{document.querySelectorAll('.sheet-backdrop.is-open').forEach(s=>{
             const b=s.querySelector('[data-sheet-close],[data-close],[data-mp100-close],[data-tf94-close],[data-guide-close],[data-faq-close],[data-call-close],[data-consent-close]');
             if(b) b.click(); else s.classList.remove('is-open');
           });
           document.body.classList.remove('sheet-open','modal-open');}""",
    )
    wait(pg, 150)


def reset(pg):
    close_sheets(pg)
    js(pg, "()=>{const a=document.querySelector('#appRoot'); if(a) a.scrollTop=0; window.scrollTo(0,0);}")
    wait(pg, 120)


def set_select(pg, sel, index=1):
    return js(
        pg,
        """(a)=>{const s=document.querySelector(a.sel); if(!s||s.options.length<=a.i) return null;
             s.value=s.options[a.i].value; s.dispatchEvent(new Event('change',{bubbles:true}));
             return s.value;}""",
        {"sel": sel, "i": index},
    )


def set_input(pg, sel, value):
    return js(
        pg,
        """(a)=>{const i=document.querySelector(a.sel); if(!i) return null;
             i.value=a.v; i.dispatchEvent(new Event('input',{bubbles:true}));
             i.dispatchEvent(new Event('change',{bubbles:true})); return i.value;}""",
        {"sel": sel, "v": value},
    )


def click_nth(pg, sel, n=0):
    return js(
        pg,
        """(a)=>{const bs=[...document.querySelectorAll(a.sel)].filter(b=>b.offsetParent!==null||b.getClientRects().length);
             const b=bs[a.n]; if(!b) return false; b.click(); return true;}""",
        {"sel": sel, "n": n},
    )


# ---- customer routes ------------------------------------------------------
def nav_c_home(pg):
    go_tab(pg, "customer", "home")


def nav_c_teachers(pg):
    go_tab(pg, "customer", "teachers")


def nav_c_teachers_filter(pg):
    nav_c_teachers(pg)
    click(pg, "#teacherFilterBtn94")
    wait(pg, 450)


def nav_c_teacher_sheet(pg):
    nav_c_teachers(pg)
    click_nth(pg, "#screen-teachers .teacher, #screen-teachers .teacher-card, #screen-teachers [data-teacher]", 0)
    wait(pg, 500)


def _booking_fill_step1(pg):
    click(pg, '#provinceQuick [data-prov="경기"]')
    wait(pg, 300)
    set_select(pg, "#bookDistrict", 1)
    set_input(pg, "#bookAddress", "경기도 파주시 운정로 123, 101동 1203호")
    click_nth(pg, "#bookSyms [data-val]", 0)
    wait(pg, 150)


def _booking_go(pg, step):
    go_tab(pg, "customer", "booking")
    if step == 1:
        return
    _booking_fill_step1(pg)
    click(pg, '#wstep-1 [data-next="1"]')
    wait(pg, 550)
    if step == 2:
        return
    click_nth(pg, "#bookDates [role=tab]:not([disabled]), #bookDates button:not([disabled])", 1)
    wait(pg, 350)
    click_nth(pg, "#bookSlots [role=tab]:not([disabled]), #bookSlots button:not([disabled])", 1)
    wait(pg, 250)
    click(pg, '#wstep-2 [data-next="2"]')
    wait(pg, 500)
    if step == 3:
        return
    click_nth(pg, "#passList .pass, #passList button", 0)
    wait(pg, 250)
    click(pg, '#wstep-3 [data-next="3"]')
    wait(pg, 650)


def nav_c_booking1(pg):
    _booking_go(pg, 1)


def nav_c_booking2(pg):
    _booking_go(pg, 2)


def nav_c_booking3(pg):
    _booking_go(pg, 3)


def nav_c_booking4(pg):
    _booking_go(pg, 4)


def nav_c_chat(pg):
    go_tab(pg, "customer", "chat")


def _journal(pg, seg, guardian=False):
    go_tab(pg, "customer", "journal")
    if guardian:
        click(pg, '#screen-journal [data-role="guardian"]')
        wait(pg, 350)
    click(pg, '#journalSeg82 [data-jseg="%s"]' % seg)
    wait(pg, 450)


def nav_c_journal_summary(pg):
    _journal(pg, "summary")


def nav_c_journal_record(pg):
    _journal(pg, "record")


def nav_c_journal_assess(pg):
    _journal(pg, "assess")


def nav_c_journal_guardian(pg):
    _journal(pg, "summary", guardian=True)


def nav_c_mypage(pg):
    go_tab(pg, "customer", "mypage")


def nav_c_cs(pg):
    # v101부터 고객센터는 내 정보 안 구역 탭이 아니라 별도 화면(#screen-cs101)이다.
    nav_c_mypage(pg)
    click(pg, '#mpCsRow101')
    wait(pg, 500)


def nav_c_settings(pg):
    nav_c_mypage(pg)
    click(pg, "#mpSettings")
    wait(pg, 450)


def nav_c_product(pg):
    go_tab(pg, "customer", "home")
    click(pg, '[data-go="product"]')
    wait(pg, 600)


def nav_c_rec_sheet(pg):
    nav_c_mypage(pg)
    click(pg, "#mpRec100")
    wait(pg, 450)


def nav_c_pass_sheet(pg):
    nav_c_mypage(pg)
    click(pg, "#mpPassLink")
    wait(pg, 450)


def nav_c_call_sheet(pg):
    nav_c_cs(pg)
    click(pg, "#callBookingOpen")
    wait(pg, 450)


def nav_c_guide_sheet(pg):
    nav_c_mypage(pg)
    click(pg, "#mpGuideLink")
    wait(pg, 450)


def nav_c_faq_sheet(pg):
    nav_c_mypage(pg)
    click(pg, "#mpFaqRow")
    wait(pg, 500)


# ---- teacher routes -------------------------------------------------------
def nav_t_home(pg):
    go_tab(pg, "therapist", "tp-home")


def nav_t_home_req(pg):
    nav_t_home(pg)
    click(pg, '#tpHometSeg88 [data-s88="tphome:req"]')
    wait(pg, 400)


def nav_t_home_week(pg):
    nav_t_home(pg)
    click(pg, '#tpHometSeg88 [data-s88="tphome:week"]')
    wait(pg, 400)


def nav_t_schedule(pg):
    go_tab(pg, "therapist", "tp-schedule")


def nav_t_journal(pg):
    go_tab(pg, "therapist", "tp-journal")


def nav_t_journal_assess(pg):
    nav_t_journal(pg)
    click(pg, '#tpJournalSeg88 [data-s88="tpjournal:assess"]')
    wait(pg, 400)


def nav_t_journal_record(pg):
    nav_t_journal(pg)
    click(pg, '#tpJournalSeg88 [data-s88="tpjournal:record"]')
    wait(pg, 400)


def nav_t_settle(pg):
    go_tab(pg, "therapist", "tp-settle")


def nav_t_mypage(pg):
    go_tab(pg, "therapist", "tp-mypage")


def nav_t_settings(pg):
    nav_t_mypage(pg)
    click(pg, "[data-settings-open]")
    wait(pg, 450)


def nav_t_pending(pg):
    nav_t_schedule(pg)
    click_nth(pg, "#tpCalWait [data-cal-jump]", 0)
    wait(pg, 500)


def nav_t_reject(pg):
    nav_t_pending(pg)
    click_nth(pg, "[data-tp-reject]", 0)
    wait(pg, 550)


def nav_t_accept(pg):
    nav_t_schedule(pg)
    click_nth(pg, "[data-tp-accept]", 0)
    wait(pg, 550)


# ---- admin routes ---------------------------------------------------------
def nav_a_today(pg):
    click(pg, '#adminSeg88 [data-s88="admin:today"]')
    wait(pg, 450)


def nav_a_sched(pg):
    click(pg, '#adminSeg88 [data-s88="admin:sched"]')
    wait(pg, 450)


def nav_a_settle(pg):
    click(pg, '#adminSeg88 [data-s88="admin:settle"]')
    wait(pg, 450)


def nav_a_cs(pg):
    click(pg, '#adminSeg88 [data-s88="admin:cs"]')
    wait(pg, 450)


def nav_a_tools(pg):
    click(pg, '#adminSeg88 [data-s88="admin:tools"]')
    wait(pg, 450)


def nav_a_settings(pg):
    click(pg, "#adGear98")
    wait(pg, 450)


# ---- registry -------------------------------------------------------------
for _k, _l, _r, _n in [
    ("C01", "보호자 · 홈", "customer", nav_c_home),
    ("C02", "보호자 · 선생님 찾기", "customer", nav_c_teachers),
    ("C03", "보호자 · 선생님 찾기 · 필터 시트", "customer", nav_c_teachers_filter),
    ("C04", "보호자 · 선생님 상세 시트", "customer", nav_c_teacher_sheet),
    ("C05", "보호자 · 예약 1단계", "customer", nav_c_booking1),
    ("C06", "보호자 · 예약 2단계", "customer", nav_c_booking2),
    ("C07", "보호자 · 예약 3단계", "customer", nav_c_booking3),
    ("C08", "보호자 · 예약 4단계", "customer", nav_c_booking4),
    ("C09", "보호자 · 채팅", "customer", nav_c_chat),
    ("C10", "보호자 · 방문 일지 · 요약", "customer", nav_c_journal_summary),
    ("C11", "보호자 · 방문 일지 · 회차 기록", "customer", nav_c_journal_record),
    ("C12", "보호자 · 방문 일지 · 평가 비교", "customer", nav_c_journal_assess),
    ("C13", "보호자 · 방문 일지 · 보호자 시점", "customer", nav_c_journal_guardian),
    ("C14", "보호자 · 내 정보", "customer", nav_c_mypage),
    ("C15", "보호자 · 고객센터", "customer", nav_c_cs),
    ("C16", "보호자 · 설정 시트", "customer", nav_c_settings),
    ("C17", "보호자 · 상품 안내", "customer", nav_c_product),
    ("C18", "보호자 · 평가·동의 시트", "customer", nav_c_rec_sheet),
    ("C19", "보호자 · 회차권 시트", "customer", nav_c_pass_sheet),
    ("C20", "보호자 · 전화 예약 시트", "customer", nav_c_call_sheet),
    ("C21", "보호자 · 이용 가이드 시트", "customer", nav_c_guide_sheet),
    ("C22", "보호자 · FAQ 시트", "customer", nav_c_faq_sheet),
    ("T01", "선생님 · 홈(오늘)", "teacher", nav_t_home),
    ("T02", "선생님 · 홈 · 방문 요청", "teacher", nav_t_home_req),
    ("T03", "선생님 · 홈 · 이번 주 일정", "teacher", nav_t_home_week),
    ("T04", "선생님 · 일정(달력)", "teacher", nav_t_schedule),
    ("T05", "선생님 · 일지 작성(2분 일지)", "teacher", nav_t_journal),
    ("T06", "선생님 · 일지 · 평가·목표", "teacher", nav_t_journal_assess),
    ("T07", "선생님 · 일지 · 수치·지난 기록", "teacher", nav_t_journal_record),
    ("T08", "선생님 · 정산", "teacher", nav_t_settle),
    ("T09", "선생님 · 마이페이지", "teacher", nav_t_mypage),
    ("T10", "선생님 · 설정 시트", "teacher", nav_t_settings),
    ("T11", "선생님 · 요청 처리(대기 요청)", "teacher", nav_t_pending),
    ("T12", "선생님 · 요청 거절 시트", "teacher", nav_t_reject),
    ("A01", "관리자 · 오늘", "admin", nav_a_today),
    ("A02", "관리자 · 일정", "admin", nav_a_sched),
    ("A03", "관리자 · 정산", "admin", nav_a_settle),
    ("A04", "관리자 · 상담", "admin", nav_a_cs),
    ("A05", "관리자 · 도구(심사·배정·관리)", "admin", nav_a_tools),
    ("A06", "관리자 · 설정 시트", "admin", nav_a_settings),
]:
    screen(_k, _l, _r, _n)


# ---------------------------------------------------------------------------
# 측정 스크립트 — 모든 판정은 여기 한 곳에서 한다(브라우저 안에서 실행).
# ---------------------------------------------------------------------------
AUDIT_JS = r"""
(opt) => {
  const atBottom = !!opt.atBottom, MAXH = Number(opt.maxH) || 1200;
  const VW = window.innerWidth, VH = window.innerHeight;
  const out = { violations: [], metrics: {} };
  const css = (e) => getComputedStyle(e);
  const R = (e) => e.getBoundingClientRect();
  const px = (v) => Math.round(v * 10) / 10;
  const visible = (e) => {
    if (!e || !e.isConnected) return false;
    const s = css(e);
    if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0) return false;
    const r = R(e);
    return r.width > 1 && r.height > 1;
  };
  const label = (e) => ((e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim()).slice(0, 42);
  const path = (e) => {
    if (!e || e.nodeType !== 1) return '?';
    if (e.id) return '#' + e.id;
    const cls = (e.className && String(e.className).trim()) ? '.' + String(e.className).trim().split(/\s+/).slice(0, 2).join('.') : '';
    return e.tagName.toLowerCase() + cls;
  };
  const active = document.querySelector('.screen.is-active') || document.body;
  const scroller = (() => { const a = document.querySelector('#appRoot'); return (a && a.scrollHeight > a.clientHeight + 4) ? a : null; })();
  const add = (rule, sev, el, msg, nums) => out.violations.push({
    rule, sev, sel: typeof el === 'string' ? el : path(el),
    text: typeof el === 'string' ? '' : label(el), msg, nums: nums || {}
  });
  const rootStyle = css(document.documentElement);
  const tok = (n, fb) => { const v = parseFloat(rootStyle.getPropertyValue(n)); return isNaN(v) ? fb : v; };
  const T = {
    radius: tok('--r-card', 20), gap: tok('--gap-card', 12),
    fsPage: tok('--fs-page', 23), fs20: tok('--fs-20', 20), fs16: tok('--fs-16h', 16.5),
    fs13: tok('--fs-13', 13), fs12: tok('--fs-12', 12),
  };
  const CARD_SEL = '.card,.teacher,.pass,.booking-row,.admin-card,.notif,.pm-row,.p94-card,.settle,.list-item,.coupon-pick';
  const cards = [...active.querySelectorAll(CARD_SEL)].filter(visible);

  /* 바닥 측정에서는 위치·겹침(R3)만 본다 — 나머지는 위쪽 측정에서 한 번만 센다. */
  const bodyRules = !atBottom;

  /* ---------- R1 · 세그먼트/탭 칸 채우기 ---------- */
  const segs = [];
  [...document.querySelectorAll('.segmented,.role-switch,.stepper,.tabbar,[role="tablist"]')].forEach((el) => {
    if (!visible(el)) return;
    if (el.closest('.screen:not(.is-active)')) return;
    if (/dot|indicator|pager/i.test((el.id || '') + ' ' + String(el.className || ''))) return; // 점 인디케이터는 탭줄이 아니다
    const items = [...el.children].filter((c) => visible(c) && (c.matches('button,[role="tab"],a') || c.querySelector('button,[role="tab"]')));
    if (items.length < 2) return;
    if (Math.max(...items.map((i) => px(R(i).height))) < 14) return; // 점·막대 장식
    const s = css(el), cr = R(el);
    const padL = parseFloat(s.paddingLeft) || 0, padR = parseFloat(s.paddingRight) || 0;
    const gap = parseFloat(s.columnGap || s.gap) || 0;
    const ws = items.map((i) => px(R(i).width));
    const inner = px(cr.width - padL - padR);
    const sum = px(ws.reduce((a, b) => a + b, 0) + gap * (items.length - 1));
    const leftInset = px(R(items[0]).left - (cr.left + padL));
    const rightInset = px((cr.right - padR) - R(items[items.length - 1]).right);
    const variance = px(Math.max(...ws) - Math.min(...ws));
    const scrollable = el.scrollWidth > el.clientWidth + 2;
    const grid = s.display.includes('grid');
    const m = { sel: path(el), n: items.length, w: px(cr.width), inner, sum, leftInset, rightInset, variance, scrollable, grid };
    segs.push(m);
    const rows = new Set(items.map((i) => Math.round(R(i).top)));
    const inline = cr.width < Math.min(280, VW * 0.7);  // 정렬 토글 같은 작은 인라인 조작은 채우기 대상이 아니다
    if (bodyRules && !scrollable && !grid && !inline && rows.size === 1) {
      if (rightInset > 6 || leftInset > 6) {
        add('R1', 'mid', el, '칸이 폭을 채우지 않아 빈칸이 남음(좌 ' + leftInset + 'px · 우 ' + rightInset + 'px · 칸 ' + Math.max(...ws) + '/' + Math.min(...ws) + 'px)', m);
      } else if (variance > 2) {
        add('R1', 'mid', el, '칸 너비가 균등하지 않음(최대 ' + Math.max(...ws) + 'px · 최소 ' + Math.min(...ws) + 'px)', m);
      }
    }
  });
  out.metrics.segments = segs;

  /* ---------- R2 · 가로 스크롤 레일 ---------- */
  const rails = [];
  const railEls0 = [...document.querySelectorAll('*')].filter((el) => {
    if (el.closest('.screen:not(.is-active)')) return false;
    if (!visible(el)) return false;
    const s = css(el);
    const ox = s.overflowX;
    if (!(ox === 'auto' || ox === 'scroll' || ox === 'overlay')) return false;
    return el.scrollWidth > el.clientWidth + 4 && [...el.children].filter(visible).length >= 2;
  });
  const railEls = bodyRules ? railEls0 : [];
  railEls.forEach((el) => {
    const cr = R(el), s = css(el);
    const items = [...el.children].filter(visible);
    const ws = items.map((i) => px(R(i).width));
    const first = items[0], last = items[items.length - 1];
    const peek = R(first).right < cr.right - 8;
    const clipped = Math.round(R(last).right - cr.right);
    let dotsEl = null, dots = 0;
    const near = [el.nextElementSibling, el.nextElementSibling && el.nextElementSibling.nextElementSibling];
    for (const n of near) {
      if (!n || !visible(n)) continue;
      if (!/dot|indicator/i.test((n.id || '') + ' ' + String(n.className || ''))) continue;
      const d = n.querySelectorAll('i,span,b').length;
      if (d >= 2 && d <= items.length + 1) { dotsEl = n; dots = d; break; }
    }
    let overlap = 0;
    for (let i = 1; i < items.length; i++) {
      const a = R(items[i - 1]), b = R(items[i]);
      if (b.left < a.right - 1) overlap = Math.max(overlap, px(a.right - b.left));
    }
    const m = { sel: path(el), n: items.length, cw: px(cr.width), sw: px(el.scrollWidth), itemW: ws, peek, clipped, dots, overlap };
    rails.push(m);
    if (dots === 0 && !peek) add('R2', 'mid', el, '넘치는 카드 레일인데 점 인디케이터도 peek도 없음(' + items.length + '장 · 카드 ' + (ws[0] || 0) + 'px)', m);
    if (overlap > 4) add('R2', 'high', el, '레일 카드끼리 ' + overlap + 'px 겹침', m);
    const over = Math.round(el.scrollWidth - el.clientWidth);
    if (over > 2 && over <= 24) add('R2', 'mid', el, '넘치는 폭이 ' + over + 'px뿐 — 의도한 레일이 아니라 마지막 칸이 잘린 것(스크롤해도 거의 안 보임)', m);
  });
  out.metrics.rails = rails;
  const pageOverflow = Math.round(document.documentElement.scrollWidth - VW);
  out.metrics.pageOverflowX = pageOverflow;
  if (bodyRules && pageOverflow > 2) add('R2', 'high', 'html', '문서가 가로로 ' + pageOverflow + 'px 넘침(가로 스크롤 발생)', { over: pageOverflow });

  /* ---------- R3 · 겹침·가림 ---------- */
  /* v108 · 자기 스크롤 상자 밖으로 밀려 잘려 보이지 않는 글자는 덮인 것이 아니다(같은 이유는 아래와 같다). */
  const clippedByBoxR3 = (e) => {
    let p = e.parentElement;
    while (p && p !== document.body && p !== active) {
      const cs = css(p);
      if (/auto|scroll|hidden/.test(cs.overflowY + ' ' + cs.overflowX) && p.id !== 'appRoot') {
        const box = R(p);
        const r = R(e);
        if (r.bottom <= box.top + 1 || r.top >= box.bottom - 1) return true;
      }
      p = p.parentElement;
    }
    return false;
  };
  /* v109 · 상단 헤더 내비(1024+)는 '하단에 떠 있는 바'가 아니다 — 헤더(#appHeader)와 같은 이유로
     R3 대상에서 뺀다(스크롤하는 본문 위에 놓이는 것이 헤더의 정상 동작). 390 모바일의 하단 캡슐
     탭바는 지금처럼 센다. */
  const isHeaderNavR3 = (el) => el.matches('nav.tabbar') && R(el).top < innerHeight * 0.4;
  const overlays = [...document.querySelectorAll('nav.tabbar,#kakaoFab94,.b101-cta,.p94-cta,.book-total')]
    .filter(visible)
    .filter((el) => !isHeaderNavR3(el))
    .filter((el) => { const p = css(el).position; return p === 'fixed' || p === 'sticky' || el.matches('nav.tabbar'); });
  const overlayInfo = [];
  overlays.forEach((ov) => {
    const o = R(ov);
    if (o.height < 2) return;
    let area = 0, worst = null, count = 0;
    const cand = [...active.querySelectorAll('p,span,b,h1,h2,h3,li,label,input,textarea,select,button,a,td,th')];
    for (const el of cand) {
      if (el === ov || ov.contains(el) || el.contains(ov)) continue;
      if (el.closest('nav.tabbar,#kakaoFab94,.p94-cta,#appHeader,.p94-bar')) continue;
      if (!visible(el)) continue;
      const t = (el.innerText || '').trim();
      const ctl = /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.tagName === 'BUTTON';
      if (!t && !ctl) continue;
      if (el.querySelector('p,span,b,h1,h2,h3,li,button,a,input')) continue; // 말단만
      if (clippedByBoxR3(el)) continue; // 스크롤 상자 밖으로 잘린 글자
      const r = R(el);
      const ix = Math.max(0, Math.min(r.right, o.right) - Math.max(r.left, o.left));
      const iy = Math.max(0, Math.min(r.bottom, o.bottom) - Math.max(r.top, o.top));
      const a = ix * iy;
      if (a > 8) { area += a; count++; if (!worst || a > worst.a) worst = { sel: path(el), text: label(el), a: Math.round(a), top: Math.round(r.top), h: Math.round(r.height) }; }
    }
    const m = { sel: path(ov), pos: css(ov).position, top: Math.round(o.top), h: Math.round(o.height), area: Math.round(area), covered: count, worst, phase: atBottom ? 'bottom' : 'top' };
    overlayInfo.push(m);
    const isTab = ov.matches('nav.tabbar');
    if (area > 24 && (atBottom || !isTab)) add('R3', atBottom ? 'high' : 'mid', ov, (atBottom ? '스크롤 끝에서 ' : '화면에서 ') + '떠 있는 요소가 본문 ' + count + '곳을 덮음(합 ' + Math.round(area) + 'px²' + (worst ? ' · ' + worst.sel + ' "' + worst.text + '"' : '') + ')', m);
  });
  out.metrics.overlays = overlayInfo;

  /* ---------- R4 · 토큰 일관성 ---------- */
  const dev = { radius: [], gap: [], font: [] };
  cards.forEach((c) => {
    const r = parseFloat(css(c).borderTopLeftRadius) || 0;
    if (Math.abs(r - T.radius) > 1.5 && r > 0) dev.radius.push({ sel: path(c), r, expect: T.radius });
    const mt = parseFloat(css(c).marginTop) || 0;
    if (mt > 0 && Math.abs(mt - T.gap) > 1.5) dev.gap.push({ sel: path(c), mt, expect: T.gap });
  });
  const fontChecks = [
    { sel: '.page-head h1,#screen-mypage .mp97-name,.p94-head h1', expect: null, tol: 1.2, kind: '화면 제목', alt: [T.fs20, 23, 24] },
    { sel: '.sec-title,.card-head h2,.wstep-title,.p94-card h2', expect: null, tol: 1.2, kind: '카드/구역 제목', alt: [T.fs20, T.fs16] },
    { sel: '.fine,.sec-sub,.fs-meta,.hint,.mp97-role', expect: null, tol: 0.8, kind: '보조 글자', alt: [T.fs12, T.fs13] },
  ];
  fontChecks.forEach((fc) => {
    [...active.querySelectorAll(fc.sel)].filter(visible).slice(0, 200).forEach((el) => {
      const fs = parseFloat(css(el).fontSize);
      const allowed = fc.alt || [fc.expect];
      if (!allowed.some((a) => Math.abs(fs - a) <= fc.tol)) {
        dev.font.push({ sel: path(el), fs: px(fs), kind: fc.kind, allowed: allowed.map((a) => px(a)), text: label(el) });
      }
    });
  });
  // 화면 단위로 묶어 1건씩(같은 값 반복은 접는다)
  const uniq = (arr, f) => { const m = {}; arr.forEach((x) => { m[f(x)] = m[f(x)] || x; }); return Object.values(m); };
  dev.radius = uniq(dev.radius, (x) => x.r);
  dev.gap = uniq(dev.gap, (x) => x.mt);
  const fontsBySize = {};
  dev.font.forEach((f) => { fontsBySize[f.kind + ':' + f.fs] = fontsBySize[f.kind + ':' + f.fs] || f; });
  out.metrics.tokens = { expect: T, radius: dev.radius, gap: dev.gap, font: Object.values(fontsBySize) };
  dev.radius.forEach((x) => bodyRules && add('R4', 'mid', x.sel, '카드 라운드 ' + x.r + 'px(토큰 ' + px(x.expect) + 'px)', x));
  dev.gap.forEach((x) => bodyRules && add('R4', 'low', x.sel, '카드 위 간격 ' + x.mt + 'px(토큰 ' + px(x.expect) + 'px)', x));
  Object.values(fontsBySize).forEach((x) => bodyRules && add('R4', 'low', x.sel, x.kind + ' 글자 ' + x.fs + 'px(기대 ' + x.allowed.join('/') + 'px) "' + x.text + '"', x));

  /* ---------- R5 · 중복 진입 ---------- */
  const dests = {};
  const reg = (k, txt, el) => { (dests[k] = dests[k] || []).push({ txt, sel: path(el) }); };
  /* v104 · 관리자 하단 5탭은 화면 이동이 아니라 구역 탭 — 같은 층의 세그먼트로 본다 */
  [...document.querySelectorAll('nav.tabbar .tabbtn')].filter(visible).forEach((b) => { if (b.dataset.s88) return; reg('tab:' + b.dataset.tab, label(b), b); });
  [...active.querySelectorAll('[data-tab]')].filter(visible).forEach((b) => {
    if (b.closest('[role="tablist"],.segmented,.role-switch,.stepper')) return; // 구역 탭은 하단 탭과 다른 층
    reg('tab:' + b.dataset.tab, label(b), b);
  });
  const dupes = Object.entries(dests).filter(([k, v]) => v.length > 1);
  out.metrics.duplicates = dupes.map(([k, v]) => ({ dest: k, hits: v }));
  dupes.forEach(([k, v]) => bodyRules && add('R5', 'low', v[1].sel, '같은 목적지(' + k + ')로 가는 보이는 조작 ' + v.length + '곳: ' + v.map((x) => '"' + x.txt + '"').join(' · '), { dest: k, hits: v }));

  /* ---------- R6 · 스크롤 길이 ---------- */
  const docH = Math.round(Math.max(document.documentElement.scrollHeight, scroller ? scroller.scrollHeight : 0));
  out.metrics.docH = docH;
  out.metrics.scroller = scroller ? path(scroller) : null;
  out.metrics.viewport = { w: VW, h: VH, bottom: !!atBottom };
  if (bodyRules && VW <= 430 && docH > MAXH) add('R6', 'low', 'document', '390px 문서 높이 ' + docH + 'px(기준 ' + MAXH + 'px 초과)', { docH });
  const hasTab = [...document.querySelectorAll('nav.tabbar')].some((t) => visible(t));
  out.metrics.tabbar = hasTab;
  if (bodyRules && !hasTab && active.id === 'screen-admin') add('R6', 'mid', '#screen-admin', '관리자 화면에 하단 탭이 없어 다른 모드로 나가는 길이 헤더뿐', { docH });

  /* ---------- R7 · 구형 UI/옛 문구 ---------- */
  const bodyText = document.body.innerText || '';
  if (bodyRules) ["수케어", "베타", "시연용", "오픈 전"].forEach((w) => {
    let idx = bodyText.indexOf(w);
    if (idx >= 0) add('R7', 'mid', 'document', '금지 문구 "' + w + '" 노출: …' + bodyText.slice(Math.max(0, idx - 18), idx + 22).replace(/\s+/g, ' ') + '…', { word: w });
  });
  const visibleSelects = [...active.querySelectorAll('select')].filter(visible);
  out.metrics.selects = visibleSelects.map((s) => ({ id: s.id, opts: s.options.length, text: label(s) || '(선택)' }));
  if (bodyRules) visibleSelects.forEach((s) => add('R7', 'mid', s, '<select> 드로다운 사용(' + s.options.length + '개 옵션)', { id: s.id, opts: s.options.length }));
  const underline = [...active.querySelectorAll('a,button')].filter((e) => visible(e) && (e.innerText || '').trim() &&
    (css(e).textDecorationLine || '').includes('underline') && !e.closest('nav.tabbar'));
  out.metrics.underlines = underline.map((e) => ({ sel: path(e), text: label(e) }));
  if (bodyRules) underline.slice(0, 6).forEach((e) => add('R7', 'low', e, '밑줄 링크 그대로: "' + label(e) + '"', { sel: path(e) }));

  /* ---------- R8 · 레이어 깨짐 ---------- */
  if (bodyRules) cards.slice(0, 80).forEach((c) => {
    const cr = R(c);
    [...c.children].filter(visible).forEach((ch) => {
      const r = R(ch);
      const overR = Math.round(r.right - cr.right), overL = Math.round(cr.left - r.left);
      if (overR > 1 || overL > 1) add('R8', 'high', ch, '카드(' + path(c) + ') 밖으로 ' + Math.max(overR, overL) + 'px 삐져나옴', { parent: path(c), overR, overL });
    });
  });
  const clipped = [];
  if (bodyRules) [...active.querySelectorAll('*')].filter(visible).slice(0, 4000).forEach((el) => {
    const s = css(el);
    if (!(s.overflow === 'hidden' || s.overflowX === 'hidden')) return;
    if (el.scrollWidth > el.clientWidth + 2 && (s.whiteSpace === 'nowrap' || s.textOverflow === 'ellipsis') && (el.innerText || '').trim()) {
      clipped.push({ sel: path(el), text: label(el), sw: el.scrollWidth, cw: el.clientWidth });
    }
  });
  out.metrics.clipped = clipped.slice(0, 20);
  if (bodyRules) clipped.slice(0, 8).forEach((x) => add('R8', 'mid', x.sel, '글자가 잘림(' + x.sw + 'px > ' + x.cw + 'px): "' + x.text + '"', x));

  // 하단 바에 물린 글자 — 화면 맨 아래에서 측정했을 때 마지막 텍스트가 바 위/아래에 걸침
  // v108 · 자기 스크롤 상자(예: 1280 찾기의 오른쪽 상세 열 — overflow:auto) 밖으로 밀려
  //        잘려 보이지 않는 글자는 '물린 글자'가 아니다. 스크롤 상자 안에서 실제로 보이는
  //        글자만 센다(상자 자신의 화면 밖 좌표는 화면에 그려지지 않는다).
  const clippedByBox = (e) => {
    let p = e.parentElement;
    while (p && p !== document.body && p !== active) {
      const cs = css(p);
      if (/auto|scroll|hidden/.test(cs.overflowY + ' ' + cs.overflowX) && p.id !== 'appRoot') {
        const box = R(p);
        const r = R(e);
        if (r.bottom <= box.top + 1 || r.top >= box.bottom - 1) return true;
      }
      p = p.parentElement;
    }
    return false;
  };
  const tabbar = [...document.querySelectorAll('nav.tabbar')].find(visible);
  /* v109 · 상단 헤더 내비는 R3(하단 바에 글자가 물림) 대상이 아니다(위 overlays와 같은 이유). */
  if (tabbar && atBottom && !isHeaderNavR3(tabbar)) {
    const tb = R(tabbar);
    const t = [...active.querySelectorAll('p,span,b,h1,h2,h3,li,button,a')].filter((e) => {
      if (!visible(e) || e.closest('nav.tabbar')) return false;
      if (e.querySelector('p,span,b,li,button,a')) return false;
      if (clippedByBox(e)) return false;
      return (e.innerText || '').trim().length > 0;
    });
    const worst = t.filter((e) => { const r = R(e); return r.bottom > tb.top + 1 && r.top < tb.bottom; })
      .map((e) => { const r = R(e); return { sel: path(e), text: label(e), bottom: Math.round(r.bottom), barTop: Math.round(tb.top), over: Math.round(r.bottom - tb.top) }; });
    out.metrics.bottomClipped = worst;
    if (worst.length) add('R3', 'high', worst[0].sel, '스크롤 끝에서 글자 ' + worst.length + '개가 하단 바에 물림(최대 ' + Math.max(...worst.map((w) => w.over)) + 'px): "' + worst[0].text + '"', { n: worst.length, worst });
  }
  return out;
}
"""


def run(args):
    widths = [int(w) for w in args.widths.split(",") if w.strip()]
    roles = [r.strip() for r in args.roles.split(",") if r.strip()]
    role_map = {"customer": "customer", "teacher": "therapist", "admin": "admin"}
    base = LOCAL if args.base == "local" else (args.url or LIVE)
    if args.base == "local" and not os.path.exists(os.path.join(ROOT, "index.html")):
        sys.exit("로컬 index.html 없음")
    selected = [s for s in SCREENS if s["role"] in roles and (not args.only or s["key"] in args.only.split(","))]
    report = {
        "tool": "ui_rules",
        "version": 1,
        "base": base,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "widths": widths,
        "roles": roles,
        "screens": [],
        "violations": [],
        "summary": {},
    }
    shots_dir = args.shots
    if shots_dir:
        os.makedirs(shots_dir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        for width in widths:
            height = 844 if width < 500 else 900
            ctx = browser.new_context(
                viewport={"width": width, "height": height},
                device_scale_factor=1,
                is_mobile=width < 500,
                has_touch=width < 500,
                locale="ko-KR",
            )
            pg = ctx.new_page()
            errors: list[str] = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(base, wait_until="load", timeout=90000)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=45000)
            pg.wait_for_timeout(700)
            # 진입 게이트(랜딩)는 실제 사용자처럼 '가입 없이 둘러보기'로 닫는다(닫지 않으면 앱이 inert·랜딩이 화면을 덮음)
            js(pg, "()=>{const g=document.querySelector('#entryGate.is-open'); if(g){const b=g.querySelector('[data-login=\"demo\"]'); if(b) b.click();}}")
            wait(pg, 900)
            current_role = "guest"
            for sc in selected:
                want = sc["role"]
                if want != current_role:
                    go_role(pg, role_map[want])
                    current_role = want
                    wait(pg, 400)
                reset(pg)
                try:
                    sc["nav"](pg)
                except Exception as exc:  # 화면 이동 실패도 보고한다
                    report["violations"].append(
                        {"screen": sc["key"], "width": width, "rule": "NAV", "sev": "high",
                         "sel": "-", "msg": "화면 이동 실패: %s" % exc, "nums": {}}
                    )
                    continue
                wait(pg, 250)
                js(pg, "()=>{document.activeElement && document.activeElement.blur && document.activeElement.blur();}")
                top = pg.evaluate(AUDIT_JS, {"atBottom": False, "maxH": args.max_height})
                if shots_dir:
                    safe = sc["label"].replace(" ", "-").replace("·", "").replace("--", "-")
                    name = "%s-%s-%d.png" % (sc["key"], safe, width)
                    try:
                        pg.screenshot(path=os.path.join(shots_dir, name), full_page=True)
                    except Exception:
                        pass
                if shots_dir and width >= 500:
                    js(pg, "()=>{const a=document.querySelector('#appRoot'); if(a && a.scrollHeight>a.clientHeight+4){a.scrollTop=Math.round((a.scrollHeight-a.clientHeight)/2);}}")
                    wait(pg, 250)
                    try:
                        pg.screenshot(path=os.path.join(shots_dir, "%s-%s-중간-%d.png" % (sc["key"], safe, width)))
                    except Exception:
                        pass
                js(pg, "()=>{const a=document.querySelector('#appRoot'); if(a && a.scrollHeight>a.clientHeight+4){a.scrollTop=a.scrollHeight;} window.scrollTo(0, document.documentElement.scrollHeight);}")
                js(pg, "()=>{const a=document.querySelector('#appRoot'); if(a && a.scrollHeight>a.clientHeight+4){a.scrollTop=a.scrollHeight;} window.scrollTo(0, document.documentElement.scrollHeight);}")
                wait(pg, 350)
                bottom = pg.evaluate(AUDIT_JS, {"atBottom": True, "maxH": args.max_height})
                if shots_dir:
                    name = "%s-%s-하단-%d.png" % (sc["key"], safe, width)
                    try:
                        pg.screenshot(path=os.path.join(shots_dir, name.replace("--", "-")), full_page=False)
                    except Exception:
                        pass
                js(pg, "()=>{const a=document.querySelector('#appRoot'); if(a) a.scrollTop=0; window.scrollTo(0,0);}")
                entry = {
                    "key": sc["key"], "label": sc["label"], "role": sc["role"], "width": width,
                    "metrics": {"top": top["metrics"], "bottom": bottom["metrics"]},
                    "violations": [],
                }
                for v in top["violations"] + bottom["violations"]:
                    v = dict(v)
                    v.update({"screen": sc["key"], "label": sc["label"], "width": width})
                    entry["violations"].append(v)
                    report["violations"].append(v)
                report["screens"].append(entry)
                print("  %s %s @%d — 위반 %d" % (sc["key"], sc["label"], width, len(entry["violations"])))
            report.setdefault("pageErrors", {})[str(width)] = errors[:10]
            ctx.close()
        browser.close()

    # ---- 집계 ----
    by_rule, by_screen, by_sev = {}, {}, {}
    for v in report["violations"]:
        by_rule[v["rule"]] = by_rule.get(v["rule"], 0) + 1
        by_screen[v["screen"]] = by_screen.get(v["screen"], 0) + 1
        by_sev[v["sev"]] = by_sev.get(v["sev"], 0) + 1
    report["summary"] = {"total": len(report["violations"]), "byRule": by_rule, "byScreen": by_screen, "bySeverity": by_sev}
    report["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    json_path = args.json or os.path.join(HERE, "ui_rules_report.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)

    print_summary(report, json_path)
    fail_levels = {"high": ["high"], "mid": ["high", "mid"], "any": ["high", "mid", "low"], "none": []}[args.fail_on]
    failed = any(v["sev"] in fail_levels for v in report["violations"])
    return 1 if failed else 0


def print_summary(report, json_path):
    print("\n== UI 규칙 검사 결과 ==")
    print("대상: %s" % report["base"])
    print("화면 %d개 × 폭 %s" % (len(report["screens"]), report["widths"]))
    s = report["summary"]
    print("위반 %d건 (상 %d · 중 %d · 하 %d)" % (s["total"], s["bySeverity"].get("high", 0), s["bySeverity"].get("mid", 0), s["bySeverity"].get("low", 0)))
    names = {"R1": "칸 채우기", "R2": "가로 레일", "R3": "겹침·가림", "R4": "토큰", "R5": "중복 진입", "R6": "스크롤 길이", "R7": "구형 UI/문구", "R8": "레이어", "NAV": "이동 실패"}
    for k in sorted(s["byRule"]):
        print("  %-3s %-10s %d" % (k, names.get(k, ""), s["byRule"][k]))
    print("\n-- 화면별 --")
    for sc in report["screens"]:
        if sc["violations"]:
            tags = {}
            for v in sc["violations"]:
                tags[v["rule"]] = tags.get(v["rule"], 0) + 1
            print("  %-4s %-28s @%-4d %2d건  %s" % (sc["key"], sc["label"], sc["width"], len(sc["violations"]),
                  " ".join("%s×%d" % (k, n) for k, n in sorted(tags.items()))))
    print("\n-- 심한 위반(상) --")
    highs = [v for v in report["violations"] if v["sev"] == "high"]
    for v in highs[:20]:
        print("  %s @%d %s %s — %s" % (v["screen"], v["width"], v["rule"], v["sel"], v["msg"]))
    if not highs:
        print("  없음")
    print("\nJSON: %s" % json_path)


def main():
    ap = argparse.ArgumentParser(description="똑똑쌤 UI 규칙 검사기")
    ap.add_argument("--widths", default="390,1280", help="쉼표로 구분한 뷰포트 폭(기본 390,1280)")
    ap.add_argument("--roles", default="customer,teacher,admin", help="customer,teacher,admin")
    ap.add_argument("--base", default="live", choices=["live", "local", "url"])
    ap.add_argument("--url", default=None, help="--base url 일 때 주소")
    ap.add_argument("--only", default=None, help="화면 key 일부만(C01,C14)")
    ap.add_argument("--json", default=None, help="JSON 저장 경로")
    ap.add_argument("--shots", default=None, help="화면 캡처를 저장할 디렉터리")
    ap.add_argument("--fail-on", default="any", choices=["high", "mid", "any", "none"])
    ap.add_argument("--max-height", type=int, default=1200, dest="max_height", help="R6 문서 높이 기준(px, 기본 1200)")
    args = ap.parse_args()
    sys.exit(run(args))


if __name__ == "__main__":
    main()
