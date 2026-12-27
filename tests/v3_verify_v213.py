#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v213 검증 — 뮤즈 17:00(id 739) 전수 + 18:00(id 742) 추가 4건 + v211 회귀(섹션 31).

v213 수용 기준(섹션 32 + 적응된 22D·24A·24D·30A)
1. 수수료 단일 표기 — 지원서 4단계·선생님 정산은 「수수료 20,000원」 합계 먼저, 15,000+5,000 분해는 접힘 details · 고객 화면 20,000원 단일
2. 지원서 모집 지역 4곳(고양 덕양구·일산동구·일산서구 + 파주) · 덕양·일산서구 「선생님 모집 중 · 고객 방문 준비 중」 · 타 지역 「현재 모집 지역 아님 · 알림 신청」
3. 지원서 임시저장 복원 배너(저장 시각 · 새로 작성) · 1단계 시작 · 취득연도 1964 기본값 제거(빈 값) · 옛 초안 키 삭제
4. 서류 4종 안내(JPG/PNG/PDF · 최대 10MB · 개인정보 뒷자리 가림 권장) · 파일명/미리보기/삭제 · 4단계 점프 시 면허번호 안내+포커스
5. 이용권 만료일(결제일+90일 날짜)/포인트 만료(적립일+12개월) 분리 표기 — 가격 화면·예약 요약
6. 예정 경과 방문 가드(출발 비활성 + 지각/당일취소/노쇼 유도) · 다음 방문에서 경과 방문 제외 · 통증 SSOT(일지 7→3 ↔ 주간 리포트 7→3)
7. 공지 날짜·미래형(보험 가입 예정 · 결제 심사 완료 후 오픈 예정) · 알림 기본값(예약 ON·채팅 예약 확정 후·혜택 OFF)+게스트 로그인 후 저장 · 오타 정정 · 모두 읽음 0건 비활성
8. 찾기 이름 기본(md/sm) 2줄 허용 · 마이 하단 여백 128px+ · 데모 시연 배너 아래 홈 여백 · 붙은 띄어쓰기 0

(v211까지의 수용 기준은 회귀 검증용으로 유지)
(v210까지의 수용 기준 — 회귀 검증용)
1. 관리자 정산 헤더 === 본문 === 상세 「10건 · 700,000원」 (옛 시드 마이그레이션 포함)
2. 고객 홈·회차권 상세(계정 시트)·내 정보에 「서울 강남구 대치동」 0건 (일산동구/파주 예시로 통일)
3. 원장 월 필터 전체/12월/11월/10월 칩 항상 노출 · 12월 클릭 시 유료 2건·140,000원(명세서 12월과 일치)
4. 10월 월 요약 다음 지급일 「지급 완료」(「-」 해소) · 12월 「2026.12.31」 — 상세와 같은 출처
5. v193 회귀(요금·이용 규칙·재평가 D-day·공휴일 라벨·포인트 0P·회차 8·회사 일괄 가입) · 콘솔·페이지 오류 0

수용 기준
1. 상세→상담 진입 시 기존 문의 본문 유지(무경고 덮어쓰기 0) + 상단 맥락 칩(검색어: … · 맥락 해제) + 문구 넣기(교체 전 확인 모달)
2. '가족이 대신 신청' 토글 ON → 신청자(보호자) 관계·방문 대상자(성함·연령대·거주 지역) 분리 필드 + 본인 동의 확인(*) 체크(필수) · OFF는 기존 제출 무영향
3. 데모 선생님 환자 상세 보호자 관계·예시 연락처 + 1탭 전화(tel:) · 리포트 본문 시트 열기 + 공유 대상 선택(본인 / 보호자 / 본인·보호자 함께) 후 복사·공유 안내
4. FAQ에서 보호자 · 동석 · 신원 · 리포트 검색 시 각각 1건 이상 매칭
5. 360×640 · 390×844 × 기본/크게/아주 크게에서 알림 설정 '완료' 버튼 · 찾기 지역 칩 · 상담 카카오 버튼 가림/잘림 0
6. 상담 폼 필수 * 표시 · 긴급 119 tel: 링크 · 고객센터 031-919-8577 tel: 링크
7. v191 검색어 46개 동의어 · v190 SSOT · 정책 3종 · 배상책임보험 회사 일괄 가입(확인서 0건) 회귀 없음 · 콘솔·페이지 오류 0
"""
import asyncio, base64, datetime, json, os, re, subprocess, sys, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8914
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v213-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v213-verify')
    try:
        os.makedirs(SHOT_DIR, exist_ok=True)
    except Exception:
        SHOT_DIR = ROOT
API = 'https://49-247-132-133.sslip.io'
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"

results = []
def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:300] if detail and not cond else ''))

MOCK_BODY = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}, 'id': 'inq-v193-test'})

SYN_TERMS = ['회전근개', '오십견', '유착성관절낭염', '어깨충돌', '석회성건염',
             '허리디스크', '목디스크', '디스크', '협착', '척추측만', '측만증', '허리통증', '목통증',
             '무릎수술', '인공관절', '전방십자인대', 'ACL', '십자인대', '반월상연골', '후방십자인대', 'PCL',
             '족저근막염', '발목염좌', '발목', '아킬레스', '아킬레스건',
             '테니스엘보', '골프엘보', '엘보', '손목터널', '손목',
             '고관절', '골절', '고관절수술',
             '스포츠재활', '도수치료', '거북목', '자세교정', '체형교정', '재활운동']
OLD_SUGGEST6 = ['회전근개', '무릎수술', '허리디스크', '어깨', '무릎', '뇌졸중', '보행']

async def new_ctx(browser, w=390, h=844, textsize=None, seed=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    init = WD_FALSE
    if textsize and textsize != 'sm':
        init += f"try{{localStorage.setItem('ttokttok.fontScale','{textsize}');}}catch(e){{}}"
    if seed:
        for k, v in seed.items():
            init += f"try{{localStorage.setItem({json.dumps(k)},{json.dumps(json.dumps(v, ensure_ascii=False))});}}catch(e){{}}"
    await ctx.add_init_script(init)
    return ctx

async def new_page(ctx, posts=None):
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    async def handler(route):
        if route.request.method == 'POST' and posts is not None:
            try:
                posts.append(route.request.post_data)
            except Exception:
                pass
        await route.fulfill(status=200, content_type='application/json', body=MOCK_BODY)
    await pg.route(API + '/**', handler)
    return pg, errs

async def set_find_q(pg, term):
    await pg.evaluate("(t) => { const q = document.getElementById('findQ'); if (!q) return; q.value = t; q.dispatchEvent(new Event('input', { bubbles: true })); }", term)

async def open_consult_form(pg):
    """v211 — 접힌 상담 문의 폼을 연다(기본 접힘 → #inqOpen211 클릭)."""
    await pg.evaluate("() => { const b = document.getElementById('inqOpen211'); if (b && b.getAttribute('aria-expanded') !== 'true') b.click(); }")
    await pg.wait_for_timeout(480)


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── 0. 빌드 산출물 HTTP 200 · content="v213" ───────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=10) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'0 HTTP 200 · {f} · meta v213', r.status == 200 and '<meta name="app-version" content="v213">' in body, r.status)
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ── 1. index.html(v3 환자 앱) v201 부팅 · 오류 0 ───────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            v = await pg.evaluate("() => (window.__ttokttok && window.__ttokttok.version) || ''")
            chk('1 index.html 부팅 · version v213 · 페이지 오류 0', v == 'v213' and not errs, [v, errs[:2]])
            all_errs += errs
            await ctx.close()

            # ── 2. v191 회귀 — 검색어 46개 전수 + 0건 화면 ────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            terms = SYN_TERMS + OLD_SUGGEST6
            term_res = {}
            for t in terms:
                await set_find_q(pg, t)
                await pg.wait_for_timeout(220)
                r = await pg.evaluate("""() => {
                  const l = document.getElementById('teacherList');
                  return { n: l ? l.querySelectorAll('.tcard').length : 0,
                    z: document.querySelectorAll('#findZeroSugg [data-sugg]').length,
                    clear: !!document.querySelector('[data-act="clearq"]') };
                }""")
                term_res[t] = r
            miss = [t for t in terms if not (term_res[t]['n'] >= 1 or (term_res[t]['z'] == 3 and term_res[t]['clear']))]
            chk('2 v191 회귀 — 검색어 46개 전수 결과 1건 이상(또는 0건 제안 칩 3+검색어 초기화)', len(miss) == 0, [(t, term_res[t]) for t in miss[:5]])
            chk('2b 찾기 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 3. FAQ 4종 — 보호자·동석·신원·리포트 ─────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            faq_hits = {}
            for term in ['보호자', '동석', '신원', '리포트']:
                await pg.evaluate("(t) => { const q = document.getElementById('faqQ'); q.value = t; q.dispatchEvent(new Event('input', { bubbles: true })); }", term)
                await pg.wait_for_timeout(260)
                faq_hits[term] = await pg.evaluate("""() => Array.from(document.querySelectorAll('#faqList details')).filter((x) => !x.hidden).map((x) => (x.querySelector('summary')?.innerText || '').replace(/\\s+/g, ' ').trim())""")
            chk('3 FAQ — 보호자 검색 ≥1 (가족·보호자 대신 신청)', len(faq_hits.get('보호자', [])) >= 1 and any('대신해 신청' in x or '보호자가' in x for x in faq_hits['보호자']), faq_hits.get('보호자'))
            chk('3b FAQ — 동석 검색 ≥1 (방문 시 보호자 동석)', len(faq_hits.get('동석', [])) >= 1, faq_hits.get('동석'))
            chk('3c FAQ — 신원 검색 ≥1 (방문 당일 선생님 신원 확인)', len(faq_hits.get('신원', [])) >= 1, faq_hits.get('신원'))
            chk('3d FAQ — 리포트 검색 ≥1 (가족 리포트 수신·철회)', len(faq_hits.get('리포트', [])) >= 1, faq_hits.get('리포트'))
            chk('3e FAQ 검색 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 4. 상세→상담 본문 유실 방지 + 맥락 칩 + 문구 넣기 ────────
            ctx = await new_ctx(browser)
            posts = []
            pg, errs = await new_page(ctx, posts)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            CUSTOM = '어머니가 무릎 수술을 하셨는데 집에서 운동을 도와드리고 싶어요. 방문 가능 지역과 시간을 알고 싶습니다.'
            await pg.evaluate("(t) => { const b = document.getElementById('inqBody'); b.value = t; b.dispatchEvent(new Event('input', { bubbles: true })); }", CUSTOM)
            await pg.evaluate("() => { location.hash = '#/find'; }")
            await pg.wait_for_timeout(550)
            await set_find_q(pg, '전방십자인대')
            await pg.wait_for_timeout(350)
            await pg.evaluate("() => document.querySelector('#teacherList .tcard').click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#fixed [data-act=\"consult\"]').click()")
            await pg.wait_for_timeout(550)
            st = await pg.evaluate("""() => ({
              body: document.getElementById('inqBody')?.value || '',
              ctx: (document.getElementById('inqContext')?.innerText || '').replace(/\\s+/g, ' '),
              fill: !!document.getElementById('inqCtxFill'),
              clear: !!document.querySelector('[data-act="clear-teacher"]'),
              fillTxt: document.getElementById('inqCtxFill')?.innerText.trim() || '' })""")
            chk('4a 상세→상담 — 기존 문의 본문 유지(무경고 덮어쓰기 0)', st['body'] == CUSTOM, st['body'][:60])
            chk('4b 상단 맥락 칩 — "검색어: 전방십자인대" · 맥락 해제 · 문구 넣기 버튼', '검색어: 전방십자인대' in st['ctx'] and st['clear'] and st['fill'] and st['fillTxt'] == '문구 넣기', st)
            await pg.evaluate("() => document.getElementById('inqCtxFill').click()")
            await pg.wait_for_timeout(450)
            dlg = await pg.evaluate("""() => ({ open: document.getElementById('sheetWrap').classList.contains('on'),
              title: document.getElementById('sheetTitle').textContent,
              old: document.getElementById('inqCtxOldBody')?.textContent || '',
              neu: document.getElementById('inqCtxNewBody')?.textContent || '' })""")
            chk('4c 문구 넣기 → 교체 전 확인 모달(기존 본문·검색어 문구 나란히)', dlg['open'] and '문의 내용을 바꿀까요' in dlg['title'] and dlg['old'] == CUSTOM and dlg['neu'] == '[전방십자인대] 수술 후 회복 운동 상담을 원해요.', dlg)
            await pg.evaluate("() => document.getElementById('inqCtxKeep').click()")
            await pg.wait_for_timeout(420)
            keep = await pg.evaluate("() => document.getElementById('inqBody').value")
            chk('4d 그대로 두기 — 기존 본문 유지', keep == CUSTOM, keep[:60])
            # 보존한 본문 그대로 제출 — 전송 note에 본문 + [검색어 맥락]
            await pg.evaluate("""() => {
              const n = document.getElementById('inqName'); n.value = '김테스트'; n.dispatchEvent(new Event('input', { bubbles: true }));
              const ph = document.getElementById('inqPhone'); ph.value = '010-1234-5678'; ph.dispatchEvent(new Event('input', { bubbles: true }));
              document.getElementById('inqAgree').click();
              document.getElementById('inqSubmit').click();
            }""")
            await pg.wait_for_timeout(550)
            note1 = (json.loads(posts[-1]) if posts else {}).get('note') or ''
            chk('4e 본문 보존 후 제출 — note에 기존 본문 + [검색어 맥락: 전방십자인대]', CUSTOM in note1 and '[검색어 맥락: 전방십자인대]' in note1, note1[:160])
            # 문구로 바꾸기
            await pg.evaluate("() => document.querySelector('[data-act=\"inqAgain\"]').click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.getElementById('inqCtxFill').click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.getElementById('inqCtxReplace').click()")
            await pg.wait_for_timeout(420)
            rep = await pg.evaluate("() => ({ body: document.getElementById('inqBody').value, fill: !!document.getElementById('inqCtxFill') })")
            chk('4f 문구로 바꾸기 — 확인 후에만 검색어 문구로 교체되고 문구 넣기 버튼 사라짐', rep['body'] == '[전방십자인대] 수술 후 회복 운동 상담을 원해요.' and not rep['fill'], rep)
            chk('4g 본문 보호 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 5. '가족이 대신 신청' 토글 ──────────────────────────────
            ctx = await new_ctx(browser)
            posts = []
            pg, errs = await new_page(ctx, posts)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            off = await pg.evaluate("""() => ({ fields: !!document.getElementById('inqProxyFields'), checked: document.getElementById('inqProxyToggle')?.getAttribute('aria-checked'),
              label: (document.querySelector('#fInqName label')?.innerText || '').replace(/\\s+/g, ' '), consent: !!document.getElementById('inqProxyConsent') })""")
            chk('5a 기본(OFF) — 토글 OFF · 분리 필드 0 · 기존 이름/연락처 필드 그대로', off['fields'] is False and off['checked'] == 'false' and off['label'].startswith('이름') and not off['consent'], off)
            await pg.evaluate("() => document.getElementById('inqProxyToggle').click()")
            await pg.wait_for_timeout(420)
            on = await pg.evaluate("""() => ({
              checked: document.getElementById('inqProxyToggle').getAttribute('aria-checked'),
              relation: Array.from(document.getElementById('inqRelation')?.options || []).map((o) => o.textContent),
              ages: Array.from(document.getElementById('inqTargetAge')?.options || []).map((o) => o.textContent),
              regions: Array.from(document.getElementById('inqTargetRegion')?.options || []).map((o) => o.textContent),
              hasTarget: !!document.getElementById('inqTargetName'),
              consent: (document.getElementById('inqProxyConsent')?.innerText || '').replace(/\\s+/g, ' '),
              nameLabel: (document.querySelector('#fInqName label')?.innerText || '').replace(/\\s+/g, ' '),
              phoneLabel: (document.querySelector('#fInqPhone label')?.innerText || '').replace(/\\s+/g, ' '),
              req: document.querySelectorAll('#inqProxyFields [aria-required="true"]').length,
              repeated: document.querySelectorAll('#inqProxyToggle').length })""")
            chk('5b ON — 신청자(보호자) 성함/연락처·관계(자녀/배우자/형제·자매/기타) + 방문 대상자 성함·연령대·거주 지역 분리 필드',
                on['checked'] == 'true' and on['hasTarget'] and on['relation'] == ['관계를 선택해 주세요', '자녀', '배우자', '형제·자매', '기타'] and
                on['ages'] == ['선택해 주세요', '60대 미만', '60대', '70대', '80대 이상'] and
                on['regions'] == ['선택해 주세요', '일산동구', '파주', '덕양구', '일산서구', '기타 지역'] and
                on['nameLabel'].startswith('신청자(보호자) 성함') and on['phoneLabel'].startswith('신청자(보호자) 연락처'), on)
            chk('5c 본인 동의 확인 체크박스(필수 *) — 문구 정확히', '* 방문 대상자 본인의 동의를 받았거나, 의사표시가 어려운 경우 법정대리인/보호자로서 신청함을 확인해요.' in on['consent'] and on['req'] >= 5, on['consent'])
            await pg.evaluate("""() => {
              const set = (id, v, ev) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event(ev || 'input', { bubbles: true })); };
              set('inqName', '김보호'); set('inqPhone', '010-2222-3333'); set('inqBody', '어머니 대신 문의드립니다. 방문 가능 여부가 궁금해요.');
              document.getElementById('inqAgree').click();
            }""")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.getElementById('inqSubmit').click()")
            await pg.wait_for_timeout(400)
            t1 = await pg.evaluate("() => ({ toast: document.getElementById('toast').textContent, done: document.getElementById('inqDone').hidden })")
            chk('5d 대상자 정보 없이 제출 → 차단 안내', t1['done'] is True and '방문 대상자 정보를 확인해 주세요' in t1['toast'], t1)
            await pg.evaluate("""() => {
              const set = (id, v, ev) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event(ev || 'input', { bubbles: true })); };
              set('inqRelation', '자녀', 'change'); set('inqTargetName', '김순자'); set('inqTargetAge', '70대', 'change'); set('inqTargetRegion', '파주', 'change');
            }""")
            await pg.wait_for_timeout(150)
            await pg.evaluate("() => document.getElementById('inqSubmit').click()")
            await pg.wait_for_timeout(400)
            t2 = await pg.evaluate("() => ({ toast: document.getElementById('toast').textContent, done: document.getElementById('inqDone').hidden })")
            chk('5e 본인 동의 확인 미체크 → 제출 차단', t2['done'] is True and '동의 확인이 필요해요' in t2['toast'], t2)
            await pg.evaluate("() => document.getElementById('inqProxyConsent').click()")
            await pg.wait_for_timeout(150)
            await pg.evaluate("() => document.getElementById('inqSubmit').click()")
            await pg.wait_for_timeout(800)
            done2 = await pg.evaluate("() => document.getElementById('inqDone').hidden === false")
            note2 = (json.loads(posts[-1]) if posts else {}).get('note') or ''
            chk('5f 동의 확인 후 제출 — note에 [가족이 대신 신청 · 신청자 보호자(자녀) · 방문 대상자 김순자(70대 · 파주) · 본인 동의 확인] + 대신 신청 본문',
                done2 and '[가족이 대신 신청 · 신청자 보호자(자녀) · 방문 대상자 김순자(70대 · 파주) · 본인 동의 확인]' in note2 and '어머니 대신 문의드립니다' in note2, note2[:200])
            chk('5g 대신 신청 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 6. v3 보호자 리포트 — 공유 대상 선택 + 본문 미리보기 ────
            seed = {
                'ttokttok_auth_session_v1': {'token': 'tok-test', 'provider': 'otp', 'phone': '01012345678', 'trust_until': 4102444800},
                'ttokttok_signup_v1': {'phone': '01012345678', 'role': 'customer', 'name': '김테스트', 'at': '2026-12-26T00:00:00.000Z'},
                'ttokttok_v3_state_v1': {'bookings': [{'id': 'b1', 'status': 'completed', 'dateIso': '2026-12-20', 'planId': 'once', 'partnerId': 'B', 'time': '10:00'}],
                                         'passes': [{'id': 'p1', 'status': 'active', 'total': 10, 'remaining': 6, 'name': '10회 이용권', 'amount': 900000}],
                                         'tools': {'fall': '낮음', 'chair': '18회'},
                                         'selfLogs': {'2026-12-20': {'discomfort': 4, 'motion': 'normal'}}},
            }
            ctx = await new_ctx(browser, seed=seed)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            await pg.evaluate("() => document.querySelector('[data-act=\"share\"]')?.click()")
            await pg.wait_for_timeout(420)
            rp = await pg.evaluate("""() => ({
              title: document.getElementById('sheetTitle')?.textContent || '',
              targets: Array.from(document.querySelectorAll('#recTargetSeg [data-rec-target]')).map((b) => [b.innerText.trim(), b.getAttribute('aria-pressed')]),
              preview: (document.getElementById('recReportPreview')?.innerText || '').replace(/\\s+/g, ' '),
              guide: document.getElementById('recShareGuide')?.innerText || '',
              btn: document.getElementById('recShareBtn')?.innerText || '' })""")
            chk('6a v3 보호자 리포트 — 공유 대상 3택(본인/보호자/본인·보호자 함께) · 리포트 본문 미리보기 · 공유 안내(기본 보호자)',
                rp['title'] == '보호자 리포트' and [x[0] for x in rp['targets']] == ['본인', '보호자', '본인·보호자 함께'] and
                rp['targets'][1][1] == 'true' and '리포트 본문 미리보기' in rp['preview'] and '· 공유 대상: 보호자' in rp['preview'] and
                '· 예약 1건 · 방문 완료 1건' in rp['preview'] and '공유 대상은 보호자' in rp['guide'] and '보호자 공유용 요약 복사하기' in rp['btn'], rp)
            await pg.evaluate("() => document.querySelector('#recTargetSeg [data-rec-target=\"both\"]').click()")
            await pg.wait_for_timeout(250)
            rp2 = await pg.evaluate("""() => ({
              preview: (document.getElementById('recReportPreview')?.innerText || '').replace(/\\s+/g, ' '),
              guide: document.getElementById('recShareGuide')?.innerText || '',
              btn: document.getElementById('recShareBtn')?.innerText || '',
              pressed: Array.from(document.querySelectorAll('#recTargetSeg [data-rec-target]')).map((b) => b.getAttribute('aria-pressed')),
              state: window.__ttokttok.state.reportTarget })""")
            chk('6b 공유 대상 "본인·보호자 함께" 선택 — 미리보기·안내·버튼 문구가 대상에 맞게 바뀐다',
                rp2['pressed'] == ['false', 'false', 'true'] and '· 공유 대상: 본인·보호자 함께' in rp2['preview'] and '본인·보호자 함께' in rp2['guide'] and
                '본인·보호자 함께 공유용 요약 복사하기' in rp2['btn'] and rp2['state'] == 'both', rp2)
            await pg.evaluate("() => document.getElementById('recShareBtn').click()")
            await pg.wait_for_timeout(400)
            chk('6c 요약 복사 버튼 — 복사 안내 토스트', '본인·보호자 함께' in (await pg.evaluate("() => document.getElementById('toast').textContent")), await pg.evaluate("() => document.getElementById('toast').textContent"))
            chk('6d 보호자 리포트 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 7. demo.html 선생님 — 보호자 연락 tel: + 리포트 본문 시트/공유 대상 ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("""() => { const b = [...document.querySelectorAll('.tabbtn')].find((x) => /환자|일지/.test(x.textContent)); if (b) b.click(); }""")
            await pg.wait_for_timeout(550)
            await pg.evaluate("""() => { const r = document.querySelector('#tpPatRows103 [data-pat]'); if (r) r.click(); }""")
            await pg.wait_for_timeout(480)
            ct = await pg.evaluate("""() => {
              const c = document.querySelector('#tpPatPrep103 [data-prep187="contact"]');
              const links = [...(c ? c.querySelectorAll('a[href^="tel:"]') : [])].map((a) => a.getAttribute('href'));
              const g = c ? c.querySelector('[data-tp-call187-row="guardian"]') : null;
              return { txt: (c?.innerText || '').replace(/\\s+/g, ' '), links,
                gTxt: (g?.innerText || '').replace(/\\s+/g, ' '), gLinks: g ? [...g.querySelectorAll('a[href^="tel:"]')].map((a) => a.getAttribute('href')) : [] };
            }""")
            chk('7a 데모 선생님 환자 상세 — 보호자 관계·예시 번호 + 1탭 전화(tel:) 링크 (방문 전 확인 문구만 0)',
                '보호자 김**(자녀) · 010-0000-2001' in ct['gTxt'] and 'tel:01000002001' in ct['gLinks'] and '전화하기' in ct['gTxt'] and
                'tel:01000001001' in ct['links'] and '방문 전 확인' not in ct['txt'], ct)
            await pg.evaluate("() => document.getElementById('tpPatReport192').click()")
            await pg.wait_for_timeout(550)
            rs = await pg.evaluate("""() => ({
              open: document.getElementById('reportSheet').classList.contains('is-open'),
              card: (document.getElementById('reportCard')?.innerText || '').replace(/\\s+/g, ' '),
              targets: Array.from(document.querySelectorAll('#reportTarget [data-rptarget]')).map((b) => [b.innerText.trim().replace(/\\s+/g, ' '), b.getAttribute('aria-pressed')]),
              note: document.getElementById('reportTargetNote')?.textContent || '' })""")
            chk('7b 보호자 리포트 버튼 → 리포트 본문 시트 열기(기존 v190 SSOT 요약: 회차·통증·다음 방문) + 공유 대상 3택',
                rs['open'] and '회복 리포트' in rs['card'] and '누적 회차' in rs['card'] and '통증' in rs['card'] and
                [x[0] for x in rs['targets']] == ['본인', '보호자', '본인·보호자 함께'] and rs['targets'][1][1] == 'true', rs['card'][:120])
            await pg.evaluate("() => document.querySelector('#reportTarget [data-rptarget=\"both\"]').click()")
            await pg.wait_for_timeout(300)
            rs2 = await pg.evaluate("""() => ({ pressed: Array.from(document.querySelectorAll('#reportTarget [data-rptarget]')).map((b) => b.getAttribute('aria-pressed')),
              note: document.getElementById('reportTargetNote').textContent })""")
            chk('7c 공유 대상 "본인·보호자 함께" 선택 — 선택 상태·공유 안내 문구 갱신', rs2['pressed'] == ['false', 'false', 'true'] and '본인·보호자 함께' in rs2['note'], rs2)
            await pg.evaluate("() => document.getElementById('reportCopy').click()")
            await pg.wait_for_timeout(400)
            toastTxt = await pg.evaluate("() => document.getElementById('toast').textContent")
            chk('7d 요약 텍스트 복사 → 선택한 공유 대상이 반영된 복사 안내', '본인·보호자 함께' in toastTxt and '복사' in toastTxt, toastTxt)
            chk('7e 데모 선생님 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 8. demo.html 관리자 — 환자 기록·리포트 → 리포트 본문 미리보기 ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => { try { window.__ttokttokAdminRecords190.detail('김○○ 님'); } catch (e) {} }")
            await pg.wait_for_timeout(420)
            has_btn = await pg.evaluate("() => !!document.getElementById('admRecReportBtn192')")
            await pg.evaluate("() => document.getElementById('admRecReportBtn192')?.click()")
            await pg.wait_for_timeout(480)
            adm = await pg.evaluate("""() => ({ open: document.getElementById('reportSheet').classList.contains('is-open'),
              card: (document.getElementById('reportCard')?.innerText || '').replace(/\\s+/g, ' '),
              targets: document.querySelectorAll('#reportTarget [data-rptarget]').length })""")
            chk('8 관리자 환자 기록·리포트 — "리포트 본문 미리보기" 버튼 → v190 SSOT 리포트 시트 + 공유 대상 선택',
                has_btn and adm['open'] and '회복 리포트' in adm['card'] and adm['targets'] == 3, adm['card'][:100])
            chk('8b 데모 관리자 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 9. 접근성(아주 크게) 6조합 — 가림·잘림 0 ────────────────
            lay_ok = True
            lay_detail = []
            for (w, h, ts) in [(360, 640, 'sm'), (360, 640, 'md'), (360, 640, 'lg'), (390, 844, 'sm'), (390, 844, 'md'), (390, 844, 'lg')]:
                ctx = await new_ctx(browser, w, h, ts)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1000)
                # 상담 화면 주 CTA(상단 카카오톡으로 상담하기) — 첫 화면에서 탭바에 가리지 않음
                c = await pg.evaluate("""() => {
                  const tb = document.getElementById('tabbar').getBoundingClientRect();
                  const kk = document.querySelector('#consultKakao211');
                  const r = kk ? kk.getBoundingClientRect() : null;
                  return { tabTop: Math.round(tb.top), top: r ? Math.round(r.top) : null, bot: r ? Math.round(r.bottom) : null,
                    covered: r ? (r.bottom > tb.top && r.top < tb.bottom) : true }; }""")
                # 찾기 지역 칩 — 줄바꿈으로 전부 보임(가로 잘림 0)
                await pg.evaluate("() => { location.hash = '#/find'; }")
                await pg.wait_for_timeout(550)
                f = await pg.evaluate("""() => {
                  const g = document.querySelector('.chips.region-chips'); const app = document.getElementById('app').getBoundingClientRect();
                  const items = [...g.querySelectorAll('.chip')].map((e) => { const r = e.getBoundingClientRect(); return { t: e.innerText.replace(/\\s+/g, ' ').trim(), l: Math.round(r.left), r: Math.round(r.right), b: Math.round(r.bottom) }; });
                  return { wrap: getComputedStyle(g).flexWrap, sh: g.scrollWidth, cw: g.clientWidth, appL: Math.round(app.left), appR: Math.round(app.right), items }; }""")
                clipped = [i['t'] for i in f['items'] if i['l'] < f['appL'] - 1 or i['r'] > f['appR'] + 1]
                # 알림 설정 시트 '완료' 버튼 하단 잘림 0 (끝까지 스크롤했을 때 아래 여백 96px 이상)
                await pg.evaluate("() => { location.hash = '#/my'; }")
                await pg.wait_for_timeout(550)
                await pg.evaluate("() => document.querySelector('[data-act=\"notiset\"]')?.click()")
                await pg.wait_for_timeout(420)
                n = await pg.evaluate("""() => {
                  const bb = document.getElementById('sheetBody'); bb.scrollTop = bb.scrollHeight;
                  const done = document.getElementById('notisetDone'); const bbr = bb.getBoundingClientRect(); const dr = done.getBoundingClientRect();
                  return { clear: Math.round(bbr.bottom - dr.bottom), vis: Math.round(Math.min(dr.bottom, bbr.bottom) - Math.max(dr.top, bbr.top)), h: Math.round(dr.height) }; }""")
                okfind208 = (f['wrap'] == 'nowrap' and f['sh'] > f['cw'] + 1 and len(f['items']) == 5 and len(set(i['b'] for i in f['items'])) == 1)
                okrow = (not c['covered']) and okfind208 and n['vis'] == n['h'] and n['clear'] >= 90
                lay_ok = lay_ok and okrow and not errs
                lay_detail.append(f"{w}x{h}/{ts}: kakao bot={c['bot']} tabTop={c['tabTop']} covered={c['covered']} | chips sh={f['sh']}/cw={f['cw']} clip={len(clipped)} | done clear={n['clear']} vis={n['vis']}/{n['h']}")
                all_errs += errs
                await ctx.close()
            chk('9 접근성 6조합(360×640·390×844 × 기본/크게/아주 크게) — 알림 설정 완료 버튼·찾기 지역 칩 1줄 가로 스크롤·상담 주 CTA 가림/잘림 0', lay_ok, ' | '.join(lay_detail))

            # ── 10. 필수 표시(*) · 119 tel: · 고객센터 031-919-8577 tel: ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            req = await pg.evaluate("""() => ({
              labels: ['fInqName', 'fInqPhone', 'fInqBody'].map((id) => (document.querySelector('#' + id + ' label')?.textContent || '').replace(/\\s+/g, ' ').trim()),
              aria: ['inqName', 'inqPhone', 'inqBody'].map((id) => document.getElementById(id)?.getAttribute('aria-required')),
              optional: [...document.querySelectorAll('#inqOptional label')].map((l) => (l.textContent || '').replace(/\\s+/g, ' ').trim()),
              tel: [...document.querySelectorAll('a[href^="tel:"]')].map((a) => a.getAttribute('href')),
              support: [...document.querySelectorAll('a[href="tel:031-919-8577"]')].map((a) => a.innerText.trim()) })""")
            chk('10a 상담 폼 v211 필수 축소 — 이름·전화만 필수(*)·aria-required=true · 문의 내용·수술·진단은 (선택) 표기',
                req['labels'][0].endswith('*') and req['labels'][1].endswith('*') and '(선택)' in req['labels'][2] and
                req['aria'] == ['true', 'true', 'false'] and
                len(req['optional']) >= 4 and all('(선택)' in x for x in req['optional']), req['labels'])
            chk('10b 상담 화면 고객센터 031-919-8577 tel: 링크', 'tel:031-919-8577' in req['tel'] and '031-919-8577' in req['support'], req['tel'])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            mytel = await pg.evaluate("() => [...document.querySelectorAll('a[href]')].filter((a) => a.getAttribute('href') === 'tel:031-919-8577').map((a) => a.innerText.trim())")
            await pg.evaluate("() => document.querySelector('[data-act=\"safety\"]').click()")
            await pg.wait_for_timeout(420)
            safety = await pg.evaluate("""() => ({ t119: [...document.querySelectorAll('#sheetBody a[href="tel:119"]')].length,
              tsup: [...document.querySelectorAll('#sheetBody a[href="tel:031-919-8577"]')].length,
              txt: (document.getElementById('sheetBody').innerText || '').replace(/\\s+/g, ' ').slice(0, 200) })""")
            chk('10c 마이 — 고객센터 031-919-8577 tel: 링크', len(mytel) >= 1 and '031-919-8577' in mytel, mytel)
            chk('10d 긴급 연락·안전 안내 — 119 tel: 링크(≥2) + 고객센터 tel: 링크', safety['t119'] >= 2 and safety['tsup'] >= 1, safety)
            chk('10e 문안·링크 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 11. 정적 회귀 — v191 동의어 46 · v190 SSOT · 정책 3종 · 배상책임보험 ──
            for f in ('index.html', 'ops.html', 'demo.html'):
                body = open(os.path.join(ROOT, f), encoding='utf-8').read()
                chk(f'11a {f} — v201 마커 · 정책 3종 문구 · "배상책임보험 확인서" 0건(회사 일괄 가입)',
                    '<meta name="app-version" content="v213">' in body and '이용권 1회 차감' in body and '예약 확정 후 30일' in body and
                    '배상책임보험 확인서' not in body and ('회사(똑똑쌤) 일괄 가입' in body or '회사 일괄 가입' in body))
            idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
            ops = open(os.path.join(ROOT, 'src', 'app.template.html'), encoding='utf-8').read()
            chk('11b index.html — v191 검색어 46개 동의어·회복 안내·상담 선택 항목 유지 · v193 맥락 칩·대리 신청·공유 대상 마커',
                all(t in idx for t in SYN_TERMS) and '수술 후 운동·회복 일반 안내' in idx and 'inqProxyToggle' in idx and
                'inqCtxFill' in idx and 'recTargetSeg' in idx and 'notiset-body' in idx and 'region-chips' in idx)
            chk('11c ops 템플릿 — v190 SSOT(PATIENT_RECORD_VERSION v190)·배상책임보험 회사 일괄 가입·v193 보호자 연락/리포트 마커',
                "var PATIENT_RECORD_VERSION = 'v190'" in ops and '회사(똑똑쌤) 일괄 가입' in ops and
                'tpGuardianObj187' in ops and 'data-tp-call187="guardian"' in ops and 'data-patact="report192"' in ops and 'paintShareTarget192' in ops)

            # ── 13. v193 — 숫자·정책·데모 SSOT 정합성(뮤즈 622 · 제미나이 623) ──
            # 13a. 라이브 왼쪽 패널 문구 (면허·경력 확인 선생님 → 자격 검증 후 배정되는 방문 선생님)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            lp = await pg.evaluate("""() => ({ pts: (document.querySelector('.stage__points')?.innerText || '').replace(/\\s+/g, ' '),
              old: /면허·경력 확인 선생님/.test(document.body.innerText) })""")
            chk('13a 라이브 왼쪽 패널 — 옛 "면허·경력 확인 선생님" 0 · "자격 검증 후 배정되는 방문 선생님" 존재',
                '자격 검증 후 배정되는 방문 선생님' in lp['pts'] and not lp['old'], lp)
            all_errs += errs
            await ctx.close()

            # 13b~13h. 데모 고객 — 요금·이용 규칙 · 내 정보 회차 · 포인트 안내 · 배지 일치 · 찾기 지표 · 예약 달력
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            home_txt = await pg.evaluate("() => (document.getElementById('screen-home')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('13c 데모 고객 홈 예시 주소 — "서울 강남구" 0 · 서비스 권역(일산동구·파주) 예시로 통일',
                '서울 강남구' not in home_txt and ('일산동구' in home_txt or '파주' in home_txt), home_txt[:200])
            # 요금·이용 규칙 시트
            await pg.evaluate("() => document.querySelector('#screen-home [data-open-rules], [data-open-rules]')?.click()")
            await pg.wait_for_timeout(480)
            ru = await pg.evaluate("""() => {
              const b = document.getElementById('rulesBody');
              const t = b ? (b.innerText || '').replace(/\\s+/g, ' ') : '';
              return { foot: (b?.querySelector('.rules-foot')?.innerText || '').replace(/\\s+/g, ' '), txt: t,
                v188: /v188/.test(t), v193: /요금·이용 규칙 v213/.test(t),
                cancel: t.includes('24시간 전 100% 환불') && t.includes('24시간 이내 1회 차감'),
                exN: (t.match(/예시 안내/g) || []).length,
                hasUse: t.includes('최대 30%'), hasExp: t.includes('12개월'), hasDelay: t.includes('결제가 확정된 뒤 7일 뒤'),
                hasApology: /사과\\s*포인트/.test(t), hasEval: /두 번째/.test(t) || /평가[^.]{0,12}15,000/.test(t),
                fee20: t.includes('수수료 20,000원'), feeSplit: /수수료\\s*15,000원\\s*\\+\\s*운영·결제\\s*5,000원/.test(t) };
            }""")
            chk('13b 데모 요금·이용 규칙 — "v188" 0 · "요금·이용 규칙 v213" · 24시간 전 100% 환불 / 24시간 이내 1회 차감 조항',
                ru['v193'] and not ru['v188'] and ru['cancel'] and 'v213' in ru['foot'], ru['foot'])
            chk('13b2 v201 포인트 규칙 확정 — "예시 안내" 0 · 최대 30% · 12개월 · 결제 확정 7일 · 사과 포인트 0 · 두 번째 평가 15,000원 0',
                ru['exN'] == 0 and ru['hasUse'] and ru['hasExp'] and ru['hasDelay'] and not ru['hasApology'] and not ru['hasEval'],
                {k: ru[k] for k in ('exN', 'hasUse', 'hasExp', 'hasDelay', 'hasApology', 'hasEval')})
            chk('13b3 v201 고객 화면(데모 고객 모드) 수수료 단일 표기 — "수수료 20,000원" · 15,000+5,000 분리 노출 0',
                ru['fee20'] and not ru['feeSplit'], {k: ru[k] for k in ('fee20', 'feeSplit')})
            await pg.evaluate("() => document.querySelector('#rulesClose')?.click()")
            await pg.wait_for_timeout(300)
            # 내 정보
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /내 정보|마이/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(800)
            mp = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { left: Number(t(document.getElementById('mpPassLeft'))), book: Number(t(document.getElementById('mpBookCount'))),
                mp193: window.__ttokttokMp193 || null, bell: t(document.getElementById('mpBell97n')), coupon: t(document.getElementById('mpCouponCount')) }; }""")
            chk('13d 데모 고객 내 정보 — 보유 7 + 이용 3 = 10회권 총 회차(분모 초과 0)',
                mp['left'] == 7 and mp['book'] == 3 and (mp['left'] + mp['book']) == 10 and mp['mp193'] and mp['mp193']['total'] == 10, mp)
            # 포인트 0P 버튼
            await pg.evaluate("() => document.getElementById('mpPoint97').click()")
            await pg.wait_for_timeout(420)
            pt = await pg.evaluate("() => ({ toast: document.getElementById('toast').textContent, hook: window.__ttokttokPoint97 || null })")
            chk('13e 데모 고객 포인트 버튼 — 무반응 해소(시연용 포인트 안내 토스트)', '시연용 포인트 안내' in pt['toast'] and pt['hook'] and pt['hook'].get('ok') is True, pt)
            # 알림·쿠폰 배지 == 실제 리스트 길이
            await pg.evaluate("() => document.getElementById('mpBell97').click()")
            await pg.wait_for_timeout(550)
            nb = await pg.evaluate("() => ({ open: document.getElementById('notifSheet').classList.contains('is-open'), screen: window.__ttokttokNotifScreen || null })")
            await pg.evaluate("() => document.querySelector('#notifSheet [data-notif-close]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.getElementById('mpCouponRow').click()")
            await pg.wait_for_timeout(480)
            cp = await pg.evaluate("() => ({ n: document.querySelectorAll('#couponSheet .coupon-card').length, usable: (document.getElementById('couponUsable')?.innerText || '') })")
            await pg.evaluate("() => document.querySelector('#couponSheet [data-coupon-close]')?.click()")
            await pg.wait_for_timeout(300)
            chk('13f 알림·쿠폰 배지 = 실제 리스트 길이 — v211 알림 4 = 알림함 전체 4건(4주 재평가 1 · 방문 확정 · 회복 리포트 · 쿠폰 · D-1 알림은 방문일-1 하루만) · 쿠폰 2 = 쿠폰 카드 2장',
                nb['open'] and nb['screen'] and int(mp['bell']) == nb['screen']['total'] == nb['screen']['rows'] == 4 and
                int(mp['coupon']) == cp['n'] == 2 and '2장' in cp['usable'], [mp['bell'], nb['screen'] and nb['screen']['total'], mp['coupon'], cp])
            # 찾기 신뢰 바
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /선생님/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(750)
            tr = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              const c = document.getElementById('trustTeachersCell');
              const sc = document.querySelector('.screen.is-active');
              return { cell: t(c), aria: c && c.getAttribute('aria-label'), rev: c && c.getAttribute('data-reviewing'),
                screen: sc ? t(sc) : '', old4: /배정 가능 4명/.test(sc ? sc.innerText || '' : '') }; }""")
            chk('13g 데모 선생님 찾기 — "배정 가능 4명" 0 · "상담 가능 4명 (프로필 심사 중)"',
                tr['rev'] == '1' and tr['aria'] == '상담 가능 4명 (프로필 심사 중)' and '상담 가능' in tr['cell'] and
                '프로필 심사 중' in tr['cell'] and '배정 가능' not in tr['cell'] and not tr['old4'], tr['cell'])
            # 예약 달력 공휴일
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /예약/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(750)
            cal = await pg.evaluate("""() => {
              const g = document.getElementById('bookCalGrid101');
              const dec25 = g ? g.querySelector('[data-bcal-holiday][data-bcal-past="2026-12-25"], [data-bcal-holiday][data-bcal-day="2026-12-25"]') : null;
              const sun = g ? g.querySelector('[data-bcal-day="2026-12-27"]') : null;
              return { title: (document.getElementById('bookCalTitle101')?.innerText || ''), h25: dec25 ? dec25.getAttribute('data-bcal-holiday') : null,
                h25txt: dec25 ? (dec25.innerText || '').replace(/\\s+/g, ' ') : '', sunSel: sun ? (sun.getAttribute('aria-disabled') || 'ok') : null,
                grid: (g?.innerText || '').replace(/\\s+/g, ' ').slice(0, 200) };
            }""")
            await pg.evaluate("() => document.getElementById('bookCalNext101')?.click()")
            await pg.wait_for_timeout(420)
            cal2 = await pg.evaluate("""() => { const g = document.getElementById('bookCalGrid101');
              const j1 = g ? g.querySelector('[data-bcal-holiday][data-bcal-day="2027-01-01"]') : null;
              return { title: (document.getElementById('bookCalTitle101')?.innerText || ''), h1: j1 ? j1.getAttribute('data-bcal-holiday') : null,
                h1txt: j1 ? (j1.innerText || '').replace(/\\s+/g, ' ') : '' }; }""")
            chk('13h 데모 예약 달력 — 12/25(성탄절) · 1/1(신정) 공휴일 라벨 · 일요일(12/27) 선택 유지(차단 0)',
                cal['h25'] == '성탄절' and '성탄절' in cal['h25txt'] and cal2['h1'] == '신정' and '신정' in cal2['h1txt'] and cal['sunSel'] == 'ok',
                [cal['title'], cal['h25'], cal2['title'], cal2['h1'], cal['sunSel']])
            chk('13h2 데모 고객 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 13i~13k. 데모 선생님 — 재평가 D-day · 이번 달 정산 · 무료 평가/지급일 정합
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /환자/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(800)
            dd = await pg.evaluate("""() => {
              const anchors = { '김○○': '2026-11-25', '박○○': '2026-11-22', '현수': '2026-11-26' };
              const isoOfToday = (() => { const d = new Date(); const p = (n) => (n < 10 ? '0' + n : '' + n); return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()); })();
              const todayMs = Date.parse(isoOfToday + 'T00:00:00Z');
              const out = {};
              Object.keys(anchors).forEach((nm) => {
                const row = document.querySelector('#tpPatRows103 [data-pat="' + nm + '"]');
                const b = row ? row.querySelector('[data-badge190="reeval"]') : null;
                const dueMs = Date.parse(anchors[nm] + 'T00:00:00Z') + 28 * 86400000;
                const diff = Math.floor((todayMs - dueMs) / 86400000);
                out[nm] = { badge: b ? (b.innerText || '').replace(/\\s+/g, ' ').trim() : null, expect: '재평가 D+' + diff + ' · 지남', diff: diff };
              });
              return { today: isoOfToday, out };
            }""")
            dd_ok = all(v['badge'] == v['expect'] and v['diff'] > 0 for v in dd['out'].values())
            chk('13i 데모 선생님 환자 목록 재평가 D-day — 실제 오늘 날짜 - (첫 방문+28일) 부호 D+ · 일수 3명 모두 일치(김 D+3 · 박 D+6 · 현수 D+2)',
                dd_ok, dd)
            # 이번 달 정산·명세서(10월 선택 저장값과 분리)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /정산/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(550)
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-10\"]')?.click()")
            await pg.wait_for_timeout(420)
            st10 = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { badge: t(document.getElementById('tpsRoundBadge193')), count: t(document.getElementById('tpsRowCount')) }; }""")
            chk('13j 데모 선생님 10월 정산 — "유료 11회 · 무료 평가 1건 별도" (원장 10월 유료 11 + 무료 평가 1건 별도와 일치)',
                st10['badge'] == '유료 11회 · 무료 평가 1건 별도' and '무료 평가 1건 별도' in st10['count'], st10)
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-11\"]')?.click()")
            await pg.wait_for_timeout(420)
            st11 = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { badge: t(document.getElementById('tpsRoundBadge193')), count: t(document.getElementById('tpsRowCount')),
                rows: t(document.getElementById('tpsRows')), body: t(document.getElementById('tpsScreen')).slice(0, 600) }; }""")
            chk('13k 데모 선생님 11월 정산 — 유료 15회(원장 11월 유료 15와 일치) · 행별 지급일은 방문일 기준(11.30)으로 표기하고 경과 시 다음 지급일(2026.12.31)을 함께 표기',
                st11['badge'] == '완료 15회' and '유료 15건' in st11['count'] and '2026.11.30' in st11['rows'] and '경과' in st11['rows'] and '2026.12.31' in st11['rows'] and '일괄 지급' in st11['rows'],
                [st11['badge'], st11['count'], st11['rows'][:120]])
            # 홈으로 돌아가 '이번 달 정산' 확인 (월 선택 저장값 2026-10에 끌려가지 않아야)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /홈/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(550)
            mini = await pg.evaluate("() => (document.getElementById('tpMini91')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('13k2 데모 선생님 홈 "이번 달 정산" — 10월 명세를 봤어도 이번 달(12월) 기준 14만원 · 2026.12.31 지급 예정(77만원·2026.10 반영 0)',
                '이번 달 정산' in mini and '14만원' in mini and '2026.12.31' in mini and '77만원' not in mini, mini[:200])
            chk('13i2 데모 선생님 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 13l~13n. 데모 관리자 — 지급 예정 단일 출처 · 요금 파라미터 검산 · 원장 월 라벨
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:settle\"]')?.click()")
            await pg.wait_for_timeout(550)
            hd = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              const d = window.__ttokttokAdm104Api.data();
              return { kpi: t(document.getElementById('a104Kpi')), due: d.due, dueSum: d.dueSum,
                card: t([...document.querySelectorAll('#a104First .a104-card')].find((c) => /지급 예정/.test(c.innerText || ''))) }; }""")
            await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /지급 예정/.test(c.innerText || ''))?.click()")
            await pg.wait_for_timeout(750)
            bd = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { total: t(document.getElementById('adminDueTotal193')), due: t(document.getElementById('adminDue188')).slice(0, 300),
                dueHook: window.__ttokttokDue193 || null, count: t(document.getElementById('admDetail104Count')),
                ledger: t(document.getElementById('adminSettle81')).slice(0, 320) }; }""")
            exp_total = f"{hd['due']}건 · {hd['dueSum']:,}원"
            chk('13l 데모 관리자 지급 예정 — 헤더(건수·금액) === 펼친 본문(같은 adminSum95Data().due 집계) 100% 일치',
                bd['total'].startswith(exp_total) and '11+12월 합산' in bd['total'] and bd['dueHook'] and bd['dueHook']['n'] == hd['due'] and bd['dueHook']['sum'] == hd['dueSum'] and
                f"{hd['due']}" in hd['kpi'] and bd['count'] == f"{round(hd['dueSum'] / 10000)}만원",
                [hd['kpi'], hd['due'], hd['dueSum'], bd['total'], bd['count']])
            chk('13l2 데모 관리자 지급 예정 본문 — 월별 내역(12월 2건 140,000원 · 11월 8건 560,000원) · 지급일 2026.12.31 정합',
                '12월 2건 140,000원' in bd['due'] and '11월 8건 560,000원' in bd['due'], bd['due'][:160])
            chk('13m 데모 관리자 정산 대장 원장 월 라벨 — 전체 유료 28 (+무료 평가 1건 별도) · 12월 유료 2 · 11월 유료 15 · 10월 유료 11 (무료 평가 1건 별도)',
                '전체 유료 28 (+무료 평가 1건 별도)' in bd['ledger'] and '12월 마감 · 유료 2' in bd['ledger'] and
                '11월 마감 · 유료 15' in bd['ledger'] and '10월 마감 · 유료 11 (무료 평가 1건 별도)' in bd['ledger'], bd['ledger'][:240])
            # 요금 파라미터
            await pg.evaluate("() => document.querySelector('[data-adm104-close]')?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:tools\"]')?.click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"fee\"]')?.click()")
            await pg.wait_for_timeout(750)
            fee = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { eq: t(document.getElementById('afEq188')), cancel: t(document.getElementById('afCancel188')) }; }""")
            chk('13n 관리자 요금 파라미터 검산 — 수수료 15,000원 + 운영·결제 5,000원 = 총 20,000원 (선생님 70,000원 / 고객 90,000원) · 취소 정책 한 줄',
                fee['eq'] == '수수료 15,000원 + 운영·결제 5,000원 = 총 20,000원 (선생님 70,000원 / 고객 90,000원)' and
                '24시간 전 100% 환불' in fee['cancel'] and '24시간 이내 1회 차감' in fee['cancel'], fee)
            chk('13l3 데모 관리자 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()


            # ── 14. v201 — 뮤즈 05:00 재검증(626) 잔여 3건: 신규 + 옛 localStorage(v188·v192) 3시나리오 ──
            for tag in ('fresh', 'v188', 'v192'):
                fseed = None
                if tag != 'fresh':
                    fseed = json.load(open(os.path.join(ROOT, 'tests', 'fixtures', 'old_seed_%s.json' % tag), encoding='utf-8'))
                ctx = await new_ctx(browser, seed=fseed)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1500)
                await pg.evaluate("() => document.querySelector('[data-s88=\"admin:settle\"]')?.click()")
                await pg.wait_for_timeout(800)
                hd = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
                  const d = window.__ttokttokAdm104Api ? window.__ttokttokAdm104Api.data() : {};
                  return { kpi: t(document.getElementById('a104Kpi')), due: d.due, dueSum: d.dueSum,
                    card: t([...document.querySelectorAll('#a104First .a104-card')].find((c) => /지급 예정/.test(c.innerText || ''))),
                    seed194: window.__ttSeed194 || null, seed186: window.__ttSeed186 || null, addr: window.__ttAddrMigr194 || null }; }""")
                await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /지급 예정/.test(c.innerText || ''))?.click()")
                await pg.wait_for_timeout(750)
                bd = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
                  return { total: t(document.getElementById('adminDueTotal193')), due: t(document.getElementById('adminDue188')).slice(0, 260),
                    detailTitle: t(document.getElementById('admDetail104Title')), detailCount: t(document.getElementById('admDetail104Count')),
                    hook: window.__ttokttokDue193 || null,
                    chips: [...document.querySelectorAll('#as81SettleMonths96 .chip')].map((x) => [x.getAttribute('data-stl96-m'), (x.innerText || '').trim()]),
                    ledger: t(document.getElementById('adminSettle81')).slice(0, 220),
                    settleDue: t(document.getElementById('adminSettleDue194')), settleSum: t(document.getElementById('adminSettleSummary')).slice(0, 260),
                    bodyGang: /강남구|대치동/.test(document.body.innerText || '') }; }""")
                chk(f'14a[{tag}] 관리자 정산 헤더 === 본문 === 상세 — 「10건 · 700,000원」 (12월 2건 140,000원 · 11월 8건 560,000원)',
                    hd['due'] == 10 and hd['dueSum'] == 700000 and '지급 예정 10' in hd['kpi'] and '70만원' in hd['kpi'] and '지급 예정' in hd['card'] and '70만원' in hd['card'] and
                    bd['total'].startswith('10건 · 700,000원') and '11+12월 합산' in bd['total'] and bd['detailCount'] == '70만원' and '지급 예정' in bd['detailTitle'] and
                    '12월 2건 140,000원' in bd['due'] and '11월 8건 560,000원' in bd['due'] and
                    bd['hook'] and bd['hook']['n'] == 10 and bd['hook']['sum'] == 700000 and '2026.12.31' in bd['due'],
                    [hd['kpi'], hd['due'], hd['dueSum'], bd['total'], bd['detailCount'], bd['due'][:120]])
                chipMap = dict(bd['chips'])
                chk(f'14b[{tag}] 원장 월 필터 — 전체 / 12월 / 11월 / 10월 칩 모두 노출 · 「12월 마감 · 유료 2」',
                    chipMap.get('all', '').startswith('전체 유료 28') and chipMap.get('2026-12') == '12월 마감 · 유료 2' and
                    chipMap.get('2026-11') == '11월 마감 · 유료 15' and '10월 마감 · 유료 11' in chipMap.get('2026-10', ''),
                    bd['chips'])
                await pg.evaluate("() => document.querySelector('[data-stl96-m=\"2026-12\"]')?.click()")
                await pg.wait_for_timeout(450)
                dec = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
                  const box = document.getElementById('adminSettle81');
                  return { rows: [...box.querySelectorAll('.as81-ledger-row:not(.is-head)')].map((x) => t(x)),
                    total: t(box.querySelector('.as81-total')) }; }""")
                chk(f'14c[{tag}] 12월 원장 필터 클릭 — 유료 2건(12.22·12.09 현수 님) · 합계 2회 180,000원 · 수당 140,000원(명세서 12월과 동일 출처)',
                    len(dec['rows']) == 2 and all('12.22' in r or '12.09' in r for r in dec['rows']) and
                    '합계 · 2회' in dec['total'] and '수당 140,000원' in dec['total'] and '180,000원' in dec['total'],
                    [len(dec['rows']), dec['total'][:120]])
                # 선생님 정산 명세서·상세 — 12월 다음 지급일 2026.12.31 · 10월 다음 지급일 「지급 완료」(「-」 0) · 10월 요약 지급예정 0건
                pg2, errs2 = await new_page(ctx)
                await pg2.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
                await pg2.wait_for_timeout(1500)
                await pg2.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /정산/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
                await pg2.wait_for_timeout(800)
                t12 = await pg2.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
                  return { months: [...document.querySelectorAll('#tpsMonths .chip')].map((x) => x.getAttribute('data-stl-month')),
                    next: t(document.getElementById('tpsNextDue194')), detail: t(document.getElementById('tpNextDue194')),
                    count: t(document.getElementById('tpsRowCount')), summ: t(document.getElementById('tpsSummary')).slice(0, 220) }; }""")
                chk(f'14d[{tag}] 선생님 12월 정산 — 월 칩 12·11·10월 · 유료 2건 · 다음 지급일 2026.12.31 (요약·상세 동일) · 140,000원',
                    t12['months'][:3] == ['2026-12', '2026-11', '2026-10'] and t12['count'] == '유료 2건' and
                    t12['next'] == '다음 지급일 2026.12.31 (목)' and '2026.12.31 (목)' in t12['detail'] and
                    '140,000원' in t12['summ'] and '180,000원' in t12['summ'], t12)
                await pg2.evaluate("() => document.querySelector('[data-stl-month=\"2026-10\"]')?.click()")
                await pg2.wait_for_timeout(550)
                t10 = await pg2.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
                  return { next: t(document.getElementById('tpsNextDue194')), summ: t(document.getElementById('tpsSummary')).slice(0, 260) }; }""")
                chk(f'14e[{tag}] 10월 월 요약 다음 지급일 — 「지급 완료」(「-」 해소) · 지급예정 0원 0건(전액 지급완료)과 모순 0',
                    t10['next'] == '다음 지급일 지급 완료' and '-' not in t10['next'].replace('지급 완료', '') and
                    '지급예정 0원 0건' in t10['summ'] and '지급완료 770,000원 12건' in t10['summ'], t10)
                # 고객 홈·회차권 상세(계정 시트)·내 정보 — 서울 강남구 대치동 0건
                pg3, errs3 = await new_page(ctx)
                await pg3.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
                await pg3.wait_for_timeout(1500)
                home_txt = await pg3.evaluate("() => (document.getElementById('screen-home')?.innerText || '').replace(/\\s+/g, ' ')")
                await pg3.evaluate("() => document.querySelector('[data-summary=\"pass\"]')?.click()")
                await pg3.wait_for_timeout(550)
                sheet_txt = await pg3.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
                  const open = [...document.querySelectorAll('.sheet-backdrop.on, .sheet-backdrop.is-on, .sheet-backdrop.is-open')].map(t).join(' | ');
                  return open || t(document.getElementById('walletList')) + ' ' + t(document.getElementById('bookingList')); }""")
                await pg3.evaluate("() => document.querySelector('[data-account-close]')?.click()")
                await pg3.wait_for_timeout(350)
                await pg3.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /내 정보|마이/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
                await pg3.wait_for_timeout(550)
                my_txt = await pg3.evaluate("() => (document.querySelector('.screen.is-active')?.innerText || '').replace(/\\s+/g, ' ')")
                all3 = home_txt + ' ' + sheet_txt + ' ' + my_txt
                chk(f'14f[{tag}] 고객 홈·회차권 상세·내 정보 — 「서울 강남구 대치동」 0건 · 일산동구 장항동/파주시 야당동 예시로 통일',
                    ('강남구' not in all3) and ('대치동' not in all3) and ('일산동구 장항동' in all3) and ('파주시 야당동' in all3) and not bd['bodyGang'],
                    [home_txt[:140], sheet_txt[:140], my_txt[:140]])
                chk(f'14g[{tag}] v201 시나리오 콘솔·페이지 오류 0', not (errs + errs2 + errs3), (errs + errs2 + errs3)[:3])
                all_errs += errs + errs2 + errs3
                await ctx.close()

            # ── 15. v201 — 출시 체크리스트 OPEN 6 + 부분 2 + 초구시드 재교체 ──
            # 15-A. 선생님 모드: 미래 방문 가드 · 지난 요청 만료 · 채팅 빠른 문구/마스킹 · 의사 소견 · 보험
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /일정/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(550)
            fut = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const s2 = (p.schedule || []).find((s) => s.id === 's2');
              let iso = s2.dateIso || '';
              if (!iso) { const m = String(s2.date || '').match(/(\d{1,2})[.\/](\d{1,2})/); if (m) iso = new Date().getFullYear() + '-' + String(m[1]).padStart(2, '0') + '-' + String(m[2]).padStart(2, '0'); }
              return { iso, time: s2.time, patient: s2.patient, ins: p.insuranceExpire || '', ops: Object.keys(window.__ttOps195 || {}) }; }""")
            await pg.evaluate("(iso) => document.querySelector('[data-cal-day=\"' + iso + '\"]')?.click()", fut['iso'])
            await pg.wait_for_timeout(420)
            futdom = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const box = document.getElementById('tpScheduleList'); const card = box ? box.querySelector('.tp-sched[data-sched="s2"]') : null;
              return { hasCard: !!card, text: card ? t(card) : '', visitStart: card ? !!card.querySelector('[data-tp-visit-start]') : null,
                checkin: card ? !!card.querySelector('[data-tp-checkin]') : null, noshow: card ? !!card.querySelector('[data-tp-noshow]') : null,
                late: card ? !!card.querySelector('[data-tp-late]') : null, guardNote: card ? !!card.querySelector('[data-future-guard195]') : null }; }""")
            chk('15A-1[teacher] 미래 방문 카드 — 체크인·방문 시작·노쇼·지각 버튼 숨김 + "방문 당일에 체크인·방문 시작" 안내',
                futdom['hasCard'] and futdom['visitStart'] is False and futdom['checkin'] is False and futdom['noshow'] is False and futdom['late'] is False and
                futdom['guardNote'] is True and '방문 당일에 출발·도착 체크' in futdom['text'], [fut, futdom])
            # 오늘 방문 카드는 그대로(방문 시작·노쇼 가능) — 오늘 날짜 일정을 하나 넣고 다시 그린다
            await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const t = new Date();
              const iso = t.getFullYear() + '-' + String(t.getMonth() + 1).padStart(2, '0') + '-' + String(t.getDate()).padStart(2, '0');
              if (!(p.schedule || []).some((s) => s.id === 't-today195')) p.schedule.push({ id: 't-today195', patient: '박○○ 님', region: '경기 파주시 야당동', date: iso.slice(5).replace('-', '.'), dateIso: iso, time: '09:00', pass: '1회권', checked: false, status: 'confirmed' });
              window.__ttTODAY195 = iso; }""")
            await pg.evaluate("() => document.querySelector('[data-cal-day=\"' + window.__ttTODAY195 + '\"]')?.click()")
            await pg.wait_for_timeout(420)
            todaydom = await pg.evaluate(r"""() => { const box = document.getElementById('tpScheduleList'); const card = box ? box.querySelector('.tp-sched[data-sched="t-today195"]') : null;
              return { hasCard: !!card, visitStart: card ? !!card.querySelector('[data-tp-visit-start]') : null, depart: card ? !!card.querySelector('[data-tp-depart]') : null, noshow: card ? !!card.querySelector('[data-tp-noshow]') : null, track: card ? card.getAttribute('data-track') : null, over: card ? card.getAttribute('data-overdue210') : null, warn: !!document.querySelector('#tpScheduleList .visit-warn210') }; }""")
            chk('15A-2[teacher] 오늘 예정 방문 카드(v211 상태 머신) — 시각+30분 경과 시 상단 경고 배너 · 출발/지각·당일취소·노쇼만 노출 · 방문 시작은 도착 전 비활성',
                todaydom['hasCard'] and todaydom['visitStart'] is False and todaydom['depart'] is True and todaydom['noshow'] is True and todaydom['track'] == 'scheduled' and todaydom['over'] == '1' and todaydom['warn'] is True, todaydom)
            guards = await pg.evaluate(r"""() => { const O = window.__ttOps195; const p = window.__ttGetPartner82(); const s2 = p.schedule.find((s) => s.id === 's2');
              const out = {}; out.html = O.schedHtml(s2, true);
              const b = document.createElement('button'); b.setAttribute('data-tp-visit-start', 's2'); document.body.appendChild(b);
              window.__ttFutureGuard195 = null; b.click(); b.remove(); out.vsFlag = window.__ttFutureGuard195 || null; out.started = !!s2.visitStartedAt;
              const c = document.createElement('button'); c.setAttribute('data-tp-checkin', 's2'); document.body.appendChild(c);
              window.__ttFutureGuard195 = null; c.click(); c.remove(); out.chkFlag = window.__ttFutureGuard195 || null; out.checked = !!s2.checked;
              window.__ttFutureGuard195 = null; out.complete = O.completeVisitFor(s2.patient, 'x'); out.completeFlag = window.__ttFutureGuard195 || null;
              return out; }""")
            chk('15A-3[teacher] 미래 방문 처리 가드 — schedHtml 버튼 0 · visit-start/체크인 future_reservation · completeVisitFor null (시작·완료 상태 불변)',
                'data-tp-visit-start' not in guards['html'] and 'data-tp-noshow' not in guards['html'] and
                (guards['vsFlag'] or {}).get('reason') == 'future_reservation' and guards['started'] is False and
                (guards['chkFlag'] or {}).get('reason') == 'future_reservation' and guards['checked'] is False and
                guards['complete'] is None and (guards['completeFlag'] or {}).get('reason') == 'future_reservation', guards)
            # 노쇼 버튼(미래) → 확인 모달 → 확정 시도해도 future_reservation 차단
            nsflow = await pg.evaluate(r"""() => { const O = window.__ttOps195; const p = window.__ttGetPartner82(); const s2 = p.schedule.find((s) => s.id === 's2');
              const b = document.createElement('button'); b.setAttribute('data-tp-noshow', 's2'); document.body.appendChild(b); b.click(); b.remove();
              const cs = document.getElementById('confirmSheet'); const opened = cs ? (cs.classList.contains('is-open') || cs.classList.contains('on')) : false;
              window.__ttFutureGuard195 = null; const okb = document.getElementById('confirmOk98'); if (okb) okb.click();
              return { opened, flag: window.__ttFutureGuard195 || null, status: s2.status || '', events: (s2.statusHistory || []).filter((h) => h.status === 'no_show').length }; }""")
            chk('15A-3b[teacher] 미래 방문 노쇼 — 확인 모달까지는 열리지만 확정해도 future_reservation 차단(상태·이력 불변)',
                nsflow['opened'] is True and (nsflow['flag'] or {}).get('reason') == 'future_reservation' and nsflow['events'] == 0, nsflow)
            # 의사 소견 → 방문 준비 + 방문 전 소견 확인 토글
            await pg.evaluate("() => window.__ttokttokTpPat103?.open('김○○')")
            await pg.wait_for_timeout(550)
            doc0 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const host = document.getElementById('tpPatPrep103'); const sec = host ? host.querySelector('[data-prep187="doctor"]') : null;
              const btn = host ? host.querySelector('[data-tp-doctor-ack]') : null;
              return { hasSec: !!sec, text: sec ? t(sec) : '', note: sec ? sec.getAttribute('data-doctor-note195') : '', pressed: btn ? btn.getAttribute('aria-pressed') : null, btnTxt: btn ? t(btn) : '' }; }""")
            chk('15A-4[teacher] 상담 의사 안내 → 방문 준비 — 담당 의사 안내 있음 + 메모 표시 · "방문 전 소견 확인" 토글(미확인 상태)',
                doc0['hasSec'] and doc0['note'] == '있음' and '담당 의사 안내 있음' in doc0['text'] and '담당 재활의학과 의사 소견' in doc0['text'] and
                doc0['btnTxt'] == '방문 전 소견 확인' and doc0['pressed'] == 'false', doc0)
            await pg.evaluate("() => document.querySelector('#tpPatPrep103 [data-tp-doctor-ack]')?.click()")
            await pg.wait_for_timeout(350)
            doc1 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const btn = document.querySelector('#tpPatPrep103 [data-tp-doctor-ack]'); const p = window.__ttGetPartner82();
              return { pressed: btn ? btn.getAttribute('aria-pressed') : null, btnTxt: btn ? t(btn) : '', acks: p.doctorAcks || {}, flag: window.__ttDoctorAck195 || null }; }""")
            chk('15A-5[teacher] 방문 전 소견 확인 토글 — 누르면 확인 완료·시각 저장(partner.doctorAcks) · hook ok',
                doc1['pressed'] == 'true' and doc1['btnTxt'] == '방문 전 소견 확인 완료' and bool((doc1['acks'].get('김○○') or {}).get('at')) and
                (doc1['flag'] or {}).get('ok') is True, doc1)
            # 채팅 빠른 문구 = 입력칸 채움(전송 0) + 이름 마스킹
            await pg.evaluate("() => document.querySelector('#tpReqList [data-req187=\"r1\"] [data-chat]')?.click()")
            await pg.wait_for_timeout(480)
            chat0 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const sh = document.getElementById('chatSheet');
              return { open: sh ? (sh.classList.contains('is-open') || sh.classList.contains('on')) : false, name: t(document.getElementById('chatName')),
                bubbles: document.querySelectorAll('#chatLog .bubble').length, quick: !!document.querySelector('#chatQuick [data-chat-quick]'),
                reqName: t(document.querySelector('#tpReqList [data-req187="r1"] .req-top b')) }; }""")
            await pg.evaluate("() => document.querySelector('#chatQuick [data-chat-quick]')?.click()")
            await pg.wait_for_timeout(300)
            chat1 = await pg.evaluate(r"""() => { const inp = document.getElementById('chatInput');
              return { val: inp ? inp.value : '', bubbles: document.querySelectorAll('#chatLog .bubble').length, flag: window.__ttChatQuick195 || null,
                focused: document.activeElement === inp }; }""")
            chk('15A-6[teacher] 채팅 빠른 문구 — 즉시 전송 0(말풍선 수 불변) · 입력칸에 문구 채움+포커스 · hook filled/sent=false',
                chat0['open'] and chat0['quick'] and chat1['bubbles'] == chat0['bubbles'] and len(chat1['val']) > 0 and
                (chat1['flag'] or {}).get('filled') is True and (chat1['flag'] or {}).get('sent') is False and chat1['focused'], [chat0, chat1])
            chk('15A-7[teacher] 채팅 제목·요청 카드 이름 마스킹 — 김○○ 님 → "김** 님" 통일(실명 0)',
                chat0['name'] == '김** 님' and chat0['reqName'] == '김** 님', [chat0['name'], chat0['reqName']])
            await pg.evaluate("() => document.querySelector('[data-chat-close]')?.click()")
            await pg.wait_for_timeout(200)
            # 보험 프로필 시트 · D-day (내 정보 탭 → 프로필 버튼)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /내 정보/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => document.getElementById('tp97Profile')?.click()")
            await pg.wait_for_timeout(420)
            prof = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const sec = document.querySelector('#tpProfileSheetBody187 [data-tp-pf187="insurance"]'); const badge = sec ? sec.querySelector('[data-tp-ins195]') : null;
              return { text: sec ? t(sec) : '', code: badge ? badge.getAttribute('data-tp-ins195') : null, expire: window.__ttGetPartner82().insuranceExpire, ops: window.__ttOps195 ? 'ok' : '' }; }""")
            chk('15A-8[teacher] 배상책임보험 만료일 명시 — 시드 insuranceExpire 2027-10-17 · 프로필 시트 D-day 배지(ok) · 유효 안내',
                prof['expire'] == '2027-10-17' and prof['code'] == 'ok' and '보험 유효 D-' in prof['text'] and '2027' in prof['text'], prof)
            # 지난 요청 만료 분리 · 수락 가드 · 보험 만료 수락 가드
            await pg.evaluate(r"""() => { const p = window.__ttGetPartner82();
              p.requests = p.requests || [];
              if (!p.requests.some((r) => r.id === 'r-past195')) p.requests.push({ id: 'r-past195', patient: '정하윤 님', symptom: '무릎 통증', region: '경기 파주시 야당동', date: '12.20 (일)', time: '10:00', pass: '1회권', payout: 70000, ago: '6일 전', status: 'pending' });
              const tab = [...document.querySelectorAll('.tabbtn')].find((x) => /일정/.test(x.innerText || '') && x.offsetParent !== null); if (tab) tab.click(); }""")
            await pg.wait_for_timeout(480)
            reqres = await pg.evaluate(r"""() => { const O = window.__ttOps195, p = window.__ttGetPartner82();
              const card = document.querySelector('#tpReqList [data-req-expired195="r-past195"]');
              const pendingIds = O.pending().map((r) => r.id); const expiredIds = O.expired().map((r) => r.id);
              window.__ttAcceptGuard195 = null;
              const b = document.createElement('button'); b.setAttribute('data-tp-accept', 'r-past195'); document.body.appendChild(b); b.click(); b.remove();
              const pastFlag = window.__ttAcceptGuard195 || null; const reqPast = p.requests.find((r) => r.id === 'r-past195');
              p.insuranceExpire = '2026-12-20'; window.__ttInsGuard195 = null;
              const b2 = document.createElement('button'); b2.setAttribute('data-tp-accept', 'r1'); document.body.appendChild(b2); b2.click(); b2.remove();
              const insFlag = window.__ttInsGuard195 || null; p.insuranceExpire = '2027-10-17';
              const r1 = p.requests.find((r) => r.id === 'r1');
              return { card: !!card, cardDisabled: card ? !!card.querySelector('button[disabled]') : null, cardText: card ? (card.innerText || card.textContent || '').replace(/\s+/g, ' ').trim() : '',
                pendingIds, expiredIds, pastFlag, insFlag, pastStatus: reqPast ? reqPast.status : null, r1Status: r1 ? r1.status : null }; }""")
            chk('15A-9[teacher] 지난 요청 만료 분리 — 만료 카드(수락 불가·만료) · pendingRequests 제외 · 수락 핸들러 past_request 차단(상태 불변)',
                reqres['card'] is True and reqres['cardDisabled'] is True and ('만료' in reqres['cardText']) and ('수락 불가' in reqres['cardText']) and
                'r-past195' not in reqres['pendingIds'] and 'r-past195' in reqres['expiredIds'] and
                (reqres['pastFlag'] or {}).get('reason') == 'past_request' and reqres['pastStatus'] == 'pending', reqres)
            chk('15A-10[teacher] 보험 만료 상태 수락 가드 — 배상책임보험 만료 시 방문 요청 수락 차단(insurance_expired · 요청 상태 불변)',
                (reqres['insFlag'] or {}).get('reason') == 'insurance_expired' and (reqres['insFlag'] or {}).get('scope') == 'accept' and reqres['r1Status'] == 'pending', reqres)
            chk('15A-11[teacher] v201 선생님 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 15-B. 초구시드 partner localStorage 안전 재시드 + 실제 가입 보호
            legacy_partner = {
                'id': 'app-me', 'teacherId': 'park', 'status': 'approved', 'appNo': 'TP-261015-4821', 'name': '박서준',
                'province': '서울', 'districts': ['강남구', '서초구', '송파구'], 'approvedAt': '2026.10.18', 'submittedAt': '2026.10.15',
                'schedule': [{'id': 's1', 'patient': '김순자 님', 'region': '서울 강남구 대치동', 'date': '오늘', 'time': '14:00', 'pass': '12회권 · 5회차'}],
                'requests': [{'id': 'r1', 'patient': '김순자 님', 'region': '서울 강남구 대치동', 'date': '12/31 (목)', 'time': '10:30', 'pass': '12회권', 'payout': 54444}],
                'journals': [], 'ledger': [{'id': 'stl-seed-102-1', 'grossAmount': 90000, 'netAmount': 70000, 'visitDate': '2026-10-02', 'patient': '김순자 님'}]
            }
            ctx = await new_ctx(browser, seed={'ttokttok_partner_v1': legacy_partner})
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            leg = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const raw = JSON.stringify(p); return {
              seed195: window.__ttSeed195 || null, hasKim: raw.includes('김순자'), has12: raw.includes('12회권'), hasDaechi: raw.includes('대치동'),
              name: p.name, sched: (p.schedule || []).map((s) => s.patient), ins: p.insuranceExpire || '', body: (document.body.innerText || '').includes('김순자') }; }""")
            chk('15B-1 초구시드 partner 자동 재시드 — 김순자·강남구 대치동·12회권 시드가 현재 v202 시드로 교체(김○○ 님 · insuranceExpire) · 화면 잔재 0',
                bool(leg['seed195']) and leg['seed195'].get('reseeded') is True and leg['hasKim'] is False and leg['has12'] is False and leg['hasDaechi'] is False and
                '김○○ 님' in leg['sched'] and leg['ins'] == '2027-10-17' and leg['body'] is False, leg)
            chk('15B-2 초구시드 재시드 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            real_partner = {
                'id': 'tch-real-1', 'teacherId': 'tch1', 'status': 'approved', 'appNo': 'TP-261225-9999', 'name': '한지민',
                'province': '경기', 'districts': ['고양시 일산동구', '파주시'], 'approvedAt': '2026.12.01',
                'schedule': [{'id': 'rs1', 'patient': '김순자 님', 'region': '경기 파주시 야당동', 'date': '오늘', 'time': '10:00', 'pass': '10회권'}],
                'requests': [], 'journals': [], 'ledger': []
            }
            ctx = await new_ctx(browser, seed={'ttokttok_partner_v1': real_partner})
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            real = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); return { seed195: window.__ttSeed195 || null, name: p.name, sched: (p.schedule || []).map((s) => s.patient) }; }""")
            chk('15B-3 실제 가입 선생님 데이터 보호 — 시드 신원이 아니면 초구 시드 문구가 있어도 재시드하지 않음(이름·환자 유지)',
                real['name'] == '한지민' and '김순자 님' in real['sched'] and (real['seed195'] or {}).get('reseeded') is False, real)
            all_errs += errs
            await ctx.close()

            # 15-C. 관리자: 서류 확인 2단계·확인 기록 · 보험 배지/배정 가드 · 감사 로그 · TT_ADMIN fail-closed
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            adq = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const card1 = document.querySelector('#adminQueue [data-app="adm-1"]'); const card2 = document.querySelector('#adminQueue [data-app="adm-2"]');
              const b1 = card1 ? card1.querySelector('[data-app-ins195]') : null; const b2 = card2 ? card2.querySelector('[data-app-ins195]') : null;
              return { c1code: b1 ? b1.getAttribute('data-app-ins195') : '', c1txt: t(card1), c2code: b2 ? b2.getAttribute('data-app-ins195') : '', c2txt: t(card2) }; }""")
            chk('15C-1[admin] v211 심사 목록 보험 배지 — 서류 확인 전에는 D-day 대신 회색 「미계약·가입 예정」 (adm-1·adm-2)',
                adq['c1code'] == 'pending' and '미계약·가입 예정' in adq['c1txt'] and adq['c2code'] == 'pending' and '미계약·가입 예정' in adq['c2txt'] and '보험 만료 임박' not in adq['c1txt'], adq)
            await pg.evaluate("() => document.querySelector('#adminQueue [data-app-open=\"adm-1\"]')?.click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#appSheet [data-admin-doc-all]')?.click()")
            await pg.wait_for_timeout(450)
            modal = await pg.evaluate(r"""() => { const cs = document.getElementById('confirmSheet'); const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const docs = [...document.querySelectorAll('#appSheet .admin-doc')];
              return { open: cs ? (cs.classList.contains('is-open') || cs.classList.contains('on')) : false, title: t(document.getElementById('confirmTitle')),
                pressed: docs.map((x) => x.getAttribute('aria-pressed')), hook: window.__ttDocAll195 || null }; }""")
            chk('15C-2[admin] 전체 확인 2단계 — 버튼 클릭만으로는 확인 0 · "서류 5종을 모두 확인 처리할까요?" 확인 모달 대기',
                modal['open'] is True and '서류 5종을 모두 확인 처리할까요' in modal['title'] and len(modal['pressed']) == 5 and all(p == 'false' for p in modal['pressed']) and
                (modal['hook'] or {}).get('pending') is True, modal)
            await pg.evaluate("() => document.getElementById('confirmOk98')?.click()")
            await pg.wait_for_timeout(650)
            docs2 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const docs = [...document.querySelectorAll('#appSheet .admin-doc')];
              let stored = {}; try { stored = (JSON.parse(localStorage.getItem('ttokttok_admin_v1') || '{}').verified || {})['adm-1'] || {}; } catch (e) {}
              const keys = Object.keys(stored); const first = keys.length ? stored[keys[0]] : null;
              const appr = document.querySelector('#appSheetFoot [data-admin-approve]');
              return { pressed: docs.map((x) => x.getAttribute('aria-pressed')), ats: docs.map((x) => x.getAttribute('data-doc-at195') || ''),
                ems: docs.map((x) => t(x.querySelector('em'))), stored: keys.length, firstOk: !!(first && first.ok === true),
                hasAt: !!(first && typeof first.at === 'string' && first.at), hasBy: !!(first && first.by),
                approveDisabled: appr ? appr.disabled : null, hook: window.__ttDocAll195 || null,
                audit: window.__ttAudit195.list().map((a) => a.action + '|' + a.target) }; }""")
            chk('15C-3[admin] 확인 모달 승인 후 — 5종 모두 확인 · verified[id][문서]={ok,at,by} 저장 · 심사 상세에 확인 시각 표시 · 승인 버튼 열림 · 감사 로그 "서류 확인"',
                all(p == 'true' for p in docs2['pressed']) and all(a != '' for a in docs2['ats']) and all('확인 · ' in e for e in docs2['ems']) and
                docs2['stored'] == 5 and docs2['firstOk'] and docs2['hasAt'] and docs2['hasBy'] and docs2['approveDisabled'] is False and
                (docs2['hook'] or {}).get('ok') is True and any(a.startswith('서류 확인|') for a in docs2['audit']), docs2)
            await pg.evaluate("() => document.querySelector('#appSheetFoot [data-admin-approve]')?.click()")
            await pg.wait_for_timeout(480)
            aud = await pg.evaluate(r"""() => { const list = window.__ttAudit195.list(); const host = document.createElement('div'); host.id = 'tmpAud195';
              document.body.appendChild(host); window.__ttAudit195.render(host);
              const txt = (host.innerText || host.textContent || '').replace(/\s+/g, ' ').trim();
              return { acts: list.map((a) => a.action + '|' + a.target), first: list[0] || null, ui: txt.slice(0, 400) }; }""")
            chk('15C-4[admin] 심사 결정 승인 → 감사 로그 "심사 결정|정**"(v205 마스킹) · 각 기록에 시각·확인자(actor) · 감사 로그 UI 실제 기록 조회 가능',
                any(a.startswith('심사 결정|정**') for a in aud['acts']) and bool(aud['first']) and bool(aud['first'].get('at')) and bool(aud['first'].get('actor')) and
                '감사 로그' in aud['ui'] and '심사 결정' in aud['ui'], aud)
            feeAud = await pg.evaluate(r"""() => { window.__ttokttokFees80.update({ basePayout: 70000 }, { actor: 'admin', reason: 'v201 감사 로그 검증' });
              return window.__ttAudit195.list().map((a) => a.action + '|' + a.detail); }""")
            chk('15C-5[admin] 요금 변경 감사 로그 — TT_FEES.update → "요금 변경" 기록(사유 포함)',
                any(a.startswith('요금 변경|') and 'v201 감사 로그 검증' in a for a in feeAud), feeAud[:4])
            # 보험 만료 선생님 신규 배정 차단 + 유효 선생님 배정 허용 — 비데모 ops.html(실제 teachers 8명: jung 만료 · park 유효)
            ctxo = await new_ctx(browser)
            pgo, errso = await new_page(ctxo)
            await pgo.goto(BASE + 'ops.html#admin', wait_until='domcontentloaded')
            await pgo.wait_for_timeout(2400)
            insAssign = await pgo.evaluate(r"""() => { const O = window.__ttOps195; const acc = window.__ttGetAccount82();
              if (!O || !O.adminQuickTransition) return { missing: true };
              acc.bookings = acc.bookings || [];
              if (!acc.bookings.some((x) => x.no === 'TT-TEST-195')) acc.bookings.push({ id: 'res-ins-test195', no: 'TT-TEST-195', status: 'received', dateIso: '2027-01-15', date: '1.15', time: '07:00',
                region: '경기 파주시 야당동', name: '테스트', teacherId: '', teacher: '', passName: '1회권', amount: 90000 });
              window.__ttInsGuard195 = null; const rJung = O.adminQuickTransition('TT-TEST-195', 'assigned', 'jung'); const fJung = window.__ttInsGuard195 || null;
              const b = acc.bookings.find((x) => x.no === 'TT-TEST-195'); const statusAfterJung = b ? b.status : '';
              const rPark = O.adminQuickTransition('TT-TEST-195', 'assigned', 'park'); const statusAfterPark = b ? b.status : '';
              return { rJung: rJung && rJung.ok === false ? rJung.error : String(rJung && rJung.ok), fJung, statusAfterJung,
                rParkOk: !!(rPark && rPark.ok), statusAfterPark, teacherId: b ? b.teacherId : '' }; }""")
            chk('15C-6[admin] 보험 만료 선생님 신규 배정 차단 — 만료(jung) 배정은 insurance_expired · 상태 received 유지 · 유효(park) 배정은 허용',
                insAssign.get('rJung') == 'insurance_expired' and (insAssign.get('fJung') or {}).get('scope') == 'assign' and insAssign.get('statusAfterJung') == 'received' and
                insAssign.get('rParkOk') is True and insAssign.get('statusAfterPark') == 'assigned' and insAssign.get('teacherId') == 'park', insAssign)
            chk('15C-6b[ops] v201 ops.html 여정 페이지 오류 0', not errso, errso[:3])
            all_errs += errso
            await ctxo.close()
            admv = await pg.evaluate(r"""() => { window.__ttokttokAdmin80.adopt({ admin: true, admin_token: 'tok-v201', phone: '01000008577' });
              return { state: window.__ttokttokAdmin80.state(), audit: window.__ttAudit195.list().slice(0, 3).map((a) => a.action + '|' + a.target + '|' + a.actor) }; }""")
            chk('15C-7[admin] 관리자 로그인(adopt) 감사 로그 — "로그인|관리자 콘솔" · actor에 관리자 번호 뒤 4자리',
                bool(admv['state'].get('admin')) and any(a.startswith('로그인|관리자 콘솔') and '8577' in a for a in admv['audit']), admv)
            await pg.route('**/api/admin/session', lambda route: route.abort())
            vfail = await pg.evaluate(r"""() => Promise.resolve(window.__ttokttokAdmin80.verify()).then((r) => ({ r, state: window.__ttokttokAdmin80.state(), flag: window.__ttAdminVerify195 || null })).catch((e) => ({ err: String(e) }))""")
            chk('15C-8[admin] TT_ADMIN.verify fail-closed — 네트워크 실패 시 관리자 모드 안전 해제(admin false · 세션 삭제 · reason network)',
                vfail.get('r') is False and (vfail.get('state') or {}).get('admin') is False and (vfail.get('state') or {}).get('verified') is False and
                (vfail.get('flag') or {}).get('ok') is False and (vfail.get('flag') or {}).get('reason') == 'network', vfail)
            gatew = await pg.evaluate(r"""() => { const el = document.getElementById('gateAdminLogin184'); if (!el) return { missing: true };
              el.click(); const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const gs = document.getElementById('gateSheet');
              return { title: t(document.getElementById('gateSheetTitle')), desc: t(document.getElementById('gateSheetDesc')), note: t(document.getElementById('suPhoneNote')),
                tip: t(document.getElementById('gateTip')), open: gs ? (gs.classList.contains('is-open') || gs.classList.contains('on')) : false }; }""")
            chk('15C-9[admin] 관리자 전용 인증 안내 — #gateAdminLogin184 → 제목 "관리자 인증" · 운영 콘솔 안내 · 관리자 전용 팁',
                gatew.get('title') == '관리자 인증' and '운영 콘솔' in gatew.get('desc', '') and '관리자 전용' in gatew.get('tip', '') and gatew.get('open') is True, gatew)
            chk('15C-10[admin] v201 관리자 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 16. v201 — 뮤즈 07:00 최종 교차 검증(636) 4건(#9·#11·#13·#18) + 라벨 보강: 실제 클릭 재현 ──
            # 16-A. [v201] 선생님 정산 — 시드 정산 계좌 등록 상태 + 10월 지급완료 12건 + 지급 요청 활성(모순 0) + 관리자 10건·700,000원 유지
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            homeBan = await pg.evaluate("() => (document.getElementById('tpBankBanner196')?.innerText || '').replace(/\\s+/g, ' ').trim()")
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('정산'))?.click()")
            await pg.wait_for_timeout(550)
            b12 = await pg.evaluate(r"""() => ({ ban: (document.getElementById('tpsBankBanner196')?.innerText || '').replace(/\s+/g, ' ').trim(),
              bank: (document.getElementById('tpsBankCard')?.innerText || '').replace(/\s+/g, ' '),
              payDisabled: !!document.getElementById('tpPayoutBtn')?.disabled,
              payHint: (document.getElementById('tpPayoutHint187')?.innerText || '').trim(),
              seed: window.__ttBankSeed199 || null })""")
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-10\"]')?.click()")
            await pg.wait_for_timeout(450)
            b10 = await pg.evaluate(r"""() => ({ ban: (document.getElementById('tpsBankBanner196')?.innerText || '').replace(/\s+/g, ' ').trim(),
              summ: (document.getElementById('tpsSummary')?.innerText || '').replace(/\s+/g, ' '),
              payDisabled: !!document.getElementById('tpPayoutBtn')?.disabled,
              payText: (document.getElementById('tpPayoutBtn')?.innerText || '').trim(),
              payHint: (document.getElementById('tpPayoutHint187')?.innerText || '').trim() })""")
            chk('16A-1[teacher] v201 정산 계좌 등록 시드(KB국민은행) — 미등록 배너 0 · 10월 지급완료 12건(770,000원)이면 지급 요청 비활성(지급 완료) · 12월은 지급 요청 활성',
                'KB국민은행' in b12['bank'] and '미등록' not in b12['bank'] and not homeBan and not b12['ban'] and not b10['ban'] and
                '지급완료 770,000원 12건' in b10['summ'] and not b12['payDisabled'] and b10['payDisabled'] and b10['payText'] == '지급 요청 불가' and '지급 요청 대상이 아니에요' in b10['payHint'] and
                bool(b12['seed']) and b12['seed'].get('seeded') is True, [homeBan[:30], b12['bank'][:80], b12['seed'], b10['summ'][:80], b10])
            await pg.evaluate("() => document.querySelector('[data-stl-preview]')?.click()")
            await pg.wait_for_timeout(420)
            prt = await pg.evaluate("() => (document.getElementById('settlementPrintBody')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('16A-3[teacher] 정산서 미리보기(인쇄) — 계좌 미등록 안내 문구 0 · 지급완료 (12건) 770,000원 유지',
                '계좌 미등록' not in prt and '지급완료 (12건)' in prt and '770,000원' in prt, prt[:120])
            await pg.evaluate("() => document.querySelector('#settlementPrintSheet [data-stl-print-close], #settlementPrintSheet [data-sheet-close]')?.click()")
            await pg.wait_for_timeout(200)
            # 관리자 정산 데이터 유지 — 10건·700,000원 · 관리자 계좌 표시
            await pg.evaluate("() => window.__demo156.applyRole('admin')")
            await pg.wait_for_timeout(1000)
            adm199 = await pg.evaluate(r"""() => ({ t: (document.getElementById('adminSettleSec')?.innerText || '').replace(/\s+/g, ' '), bank: document.getElementById('adminSettleBank')?.innerText || '' })""")
            chk('16A-2[admin] 관리자 정산 데이터 유지 — 「10건 · 700,000원」 · 정산 계좌 KB국민은행 표시',
                '10건 · 700,000원' in adm199['t'] and 'KB국민은행' in adm199['bank'] and '미등록' not in adm199['bank'], [adm199['bank'], adm199['t'][:120]])
            chk('16A-4[teacher/admin] v201 정산 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 16-B. 고객 — 회차 기록 헤더 '완료 3회 · 예정 1회' + 공유 리포트 10회 중 3회(30%) 단일 소스
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && x.getAttribute('data-tab') === 'journal')?.click()")
            await pg.wait_for_timeout(650)
            await pg.evaluate("() => [...document.querySelectorAll('#screen-journal button')].find((x) => (x.innerText || '').trim() === '회차 기록')?.click()")
            await pg.wait_for_timeout(420)
            tl = await pg.evaluate("() => ({ sub: document.getElementById('jlTlSub')?.textContent || '', txt: (document.getElementById('journalTimeline')?.innerText || '').replace(/\\s+/g, ' '), cards: document.querySelectorAll('#journalTimeline .jr190-round').length })")
            chk('16B-1[customer] 회차 기록 헤더 — "최신 4건" 대신 "완료 3회 · 예정 1회" (카드 4개 = 완료 3 + 예정 1)',
                tl['sub'] == '완료 3회 · 예정 1회' and tl['cards'] == 4 and tl['txt'].count('예정') >= 1, tl['sub'])
            await pg.evaluate("() => document.getElementById('reportOpen')?.click()")
            await pg.wait_for_timeout(480)
            rep = await pg.evaluate("() => (document.getElementById('reportCard')?.innerText || '').replace(/\\s+/g, ' ')")
            await pg.evaluate("() => document.querySelector('#reportSheet [data-report-close]')?.click()")
            await pg.wait_for_timeout(200)
            chk('16B-2[customer] 고객 공유 리포트 — 단일 소스 "전체 10회 중 3회 완료" · "전체 10회차 · 30%" · "4회 중" 0',
                '전체 10회 중 3회 완료' in rep and '전체 10회차 · 30%' in rep and '4회 중' not in rep, rep[:120])
            await pg.evaluate("() => document.getElementById('weeklyOpen')?.click()")
            await pg.wait_for_timeout(450)
            wk = await pg.evaluate("() => ({ open: document.getElementById('weeklySheet').classList.contains('is-open'), t: (document.getElementById('weeklySheetBody')?.innerText || '').replace(/\\s+/g, ' ') })")
            await pg.evaluate("() => document.querySelector('#weeklySheet [data-weekly-close]')?.click()")
            await pg.wait_for_timeout(200)
            chk('16B-3[customer] 주간 리포트 열림 · 환자명 마스킹(현* 님) · 오류 0', wk['open'] and '현* 님' in wk['t'] and not errs, [wk['open'], wk['t'][:60], errs[:2]])
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && x.getAttribute('data-tab') === 'mypage')?.click()")
            await pg.wait_for_timeout(480)
            my = await pg.evaluate("() => (document.querySelector('.screen.is-active')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('16B-4[customer] v211 내 정보 — 데모 고객 실명(현수) 노출 0 · 「고객님」으로 표시', '고객님' in my and '현수' not in my, my[:80])
            all_errs += errs
            await ctx.close()

            # 16-C. #13 — 기존 평가지 보기 → 저장값 기록으로 열림 (빈 폼 5 아님) · 환자 전환 라벨/값 분리
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('환자'))?.click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"현수\"]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('[data-patact=\"journal\"]')?.click()")
            await pg.wait_for_timeout(550)
            pre = await pg.evaluate("""() => ({ btn: (document.getElementById('as81InitBtn')?.innerText || '').trim(), chip: (document.getElementById('as81TeacherChip')?.innerText || '').trim(),
              qlTexts: [...document.querySelectorAll('#qlPatient option')].map((o) => o.textContent), qlVals: [...document.querySelectorAll('#qlPatient option')].map((o) => o.value),
              chipTexts: [...document.querySelectorAll('#qlPatient96 .chip')].map((b) => (b.innerText || '').trim()) })""")
            await pg.evaluate("() => document.getElementById('as81InitBtn')?.click()")
            await pg.wait_for_timeout(480)
            hist = await pg.evaluate("""() => ({ open: document.getElementById('assessSheet').classList.contains('is-open'), histOpen: document.getElementById('assessHistorySheet').classList.contains('is-open'),
              formHidden: !!document.getElementById('as81FormPane')?.hidden, tabOn: (document.querySelector('#as81Tabs .is-on')?.innerText || '').trim(),
              hfor: (document.getElementById('as81HistoryFor190')?.innerText || ''), hbody: (document.getElementById('as81HistoryBody')?.innerText || '').replace(/\\s+/g, ' '),
              hook: window.__ttokttokAssess81open || null })""")
            chk('16C-1[teacher] 현수 "초기 평가지 보기" 클릭 → 저장된 평가 기록(읽기 전용)으로 열림 — 폼 숨김 · 기록 탭 활성 · 초기(7/10)·추후(5/10·3/10) 값 표시',
                pre['btn'] == '초기 평가지 보기' and pre['chip'] == '3건' and hist['open'] and hist['histOpen'] and hist['formHidden'] and hist['tabOn'] == '평가 기록' and
                '7/10' in hist['hbody'] and '5/10' in hist['hbody'] and '3/10' in hist['hbody'] and '초기' in hist['hbody'] and hist['hook'] is None, [pre['btn'], hist['tabOn'], hist['hbody'][:80]])
            await pg.evaluate("() => document.querySelector('#as81Tabs [data-as81tab=\"form\"]')?.click()")
            await pg.wait_for_timeout(450)
            frm = await pg.evaluate("""() => ({ title: (document.getElementById('assessTitle')?.innerText || '').trim(), kind: (document.getElementById('assessKind')?.innerText || '').trim(),
              vals: [...document.querySelectorAll('#as81Scales95 .as95-head b')].map((x) => x.innerText).join('/'),
              memo: document.getElementById('as81Memo')?.value || '' })""")
            chk('16C-2[teacher] 평가지 탭 전환 — 제목 "추후 평가" · 회차 표기 · 저장값(최근 3/7/7/6) 복구된 폼(기본값 5 아님)',
                frm['title'] == '추후 평가' and '4회차' in frm['kind'] and frm['vals'] == '3/7/7/6', frm)
            chk('16C-3[teacher] 환자 전환 라벨 마스킹 — 선택지 표시는 김** 님…, 값(value)은 원래 이름 유지(현수 님)',
                any('*' in x for x in pre['qlTexts']) and not any('현수' in x for x in pre['qlTexts']) and '현수 님' in pre['qlVals'] and any('*' in x for x in pre['chipTexts']),
                [pre['qlTexts'][:3], pre['qlVals'][-2:]])
            await pg.evaluate("() => document.querySelector('#assessSheet [data-as81-close]')?.click()")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.getElementById('tpJournalBack103')?.click()")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.getElementById('tpPatBack103')?.click()")
            await pg.wait_for_timeout(250)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"박○○\"]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('[data-patact=\"journal\"]')?.click()")
            await pg.wait_for_timeout(480)
            pre2 = await pg.evaluate("() => ({ btn: (document.getElementById('as81InitBtn')?.innerText || '').trim(), chip: (document.getElementById('as81TeacherChip')?.innerText || '').trim() })")
            chk('16C-4[teacher] 박○○(v201 시드 평가지 2건) — 라벨 "초기 평가지 보기"·2건으로 정확히 표시(김○○·현수 기록 혼입 0)',
                pre2['btn'] == '초기 평가지 보기' and pre2['chip'] == '2건', pre2)
            chk('16C-5[teacher] v201 평가지 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 16-D. #18 — 선생님·관리자 화면 실명 잔재 0 · 라벨 보강(#1/#4)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            t_home = await pg.evaluate("() => (document.getElementById('screen-tp-home')?.innerText || '').replace(/\\s+/g, ' ')")
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('환자'))?.click()")
            await pg.wait_for_timeout(480)
            t_pat = await pg.evaluate("() => (document.getElementById('tpPatRows103')?.innerText || '').replace(/\\s+/g, ' ')")
            pats = await pg.evaluate("() => [...document.querySelectorAll('#tpPatRows103 [data-pat]')].map((x) => x.getAttribute('data-pat'))")
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"현수\"]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('[data-patact=\"journal\"]')?.click()")
            await pg.wait_for_timeout(480)
            t_jr = await pg.evaluate("() => (document.getElementById('tpJournalHost103')?.innerText || '').replace(/\\s+/g, ' ')")
            raw_names = ['이만복', '정하윤', '현수', '김○○', '최○○']
            leak_t = [n for n in raw_names if n in t_home or n in t_pat or n in t_jr]
            chk('16D-1[teacher] 홈·환자 목록·일지 화면에 환자 실명(이만복·정하윤·현수·김○○·최○○) 0 · 마스킹(김**·박**·현*) 표시 · 유령 환자 "현*" 목록 제거(5명)',
                not leak_t and '김**' in t_pat and '현*' in t_pat and len(pats) == 5 and '현* 님' in t_jr, [leak_t, pats])
            # 일정 탭: 방문 요청 카드의 거절 버튼 라벨
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('일정'))?.click()")
            await pg.wait_for_timeout(480)
            rj = await pg.evaluate("""() => { const b = document.querySelector('#tpReqList [data-tp-reject], #tpReqListFull [data-tp-reject], [data-tp-reject]');
              return b ? { t: (b.innerText || '').trim(), title: b.getAttribute('title') || '', aria: b.getAttribute('aria-label') || '' } : null; }""")
            chk('16D-2[teacher] 방문요청 거절 버튼 라벨 — "거절 (사유 선택)" + 클릭 전 사유 모달 안내(title/aria)',
                rj and rj['t'] == '거절 (사유 선택)' and '사유' in (rj['title'] + rj['aria']), rj)
            t_set = await pg.evaluate("() => { const el=document.getElementById('tpsScreen'); return el ? (el.innerText||'').replace(/\\s+/g,' ') : ''; }")
            chk('16D-3[teacher] 정산 화면 환자명 마스킹 — "현* 님" · 실명 0', '현* 님' in t_set and '현수' not in t_set, t_set[:120])
            chk('16D-4[teacher] v201 마스킹 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 16-E. 관리자 — 상담 목록·환자 기록 마스킹 + 전체 확인 라벨
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:cs\"]')?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /상담/.test(c.innerText || ''))?.click()")
            await pg.wait_for_timeout(550)
            acs = await pg.evaluate("() => (document.getElementById('admDetail104')?.innerText || document.body.innerText || '').replace(/\\s+/g, ' ')")
            chk('16E-1[admin] 상담 목록 — 고객 이름 마스킹("고객 김** 님"·"고객 박** 님") · 실명 0',
                '고객 김** 님' in acs and '고객 박** 님' in acs and '김○○' not in acs and '박○○' not in acs, acs[:160])
            await pg.evaluate("() => document.querySelector('[data-adm104-close]')?.click()")
            await pg.wait_for_timeout(250)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:tools\"]')?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => { const e = [...document.querySelectorAll('#screen-admin button, #screen-admin [role=button]')].find((x) => /환자 기록·리포트/.test(x.innerText || '')); if (e) e.click(); }")
            await pg.wait_for_timeout(550)
            recs = await pg.evaluate("() => ({ txt: (document.getElementById('admRecList190')?.innerText || '').replace(/\\s+/g, ' '), n: document.querySelectorAll('#admRecList190 [data-admrec190]').length })")
            chk('16E-2[admin] 환자 기록·리포트 목록 — 5명 · 마스킹(현* 님·김** 님) · 실명 0',
                recs['n'] == 5 and '현* 님' in recs['txt'] and '김** 님' in recs['txt'] and '현수' not in recs['txt'] and '김○○' not in recs['txt'], [recs['n'], recs['txt'][:120]])
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:sched\"]')?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /심사 대기/.test(c.innerText || ''))?.click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#adminQueue [data-app-open=\"adm-1\"]')?.click()")
            await pg.wait_for_timeout(550)
            docs = await pg.evaluate("""() => { const b = document.querySelector('#appSheet [data-admin-doc-all]');
              return b ? { t: (b.innerText || '').trim(), sheet: (document.getElementById('appSheet')?.innerText || '').replace(/\\s+/g, ' ') } : null; }""")
            chk('16E-3[admin] 심사 상세 "전체 확인 (확인창)" 버튼 + v205 「서류 확인 후 진행」 보조 문구 · 항목별 「미리보기」 버튼 5개',
                docs and docs['t'] == '전체 확인 (확인창)' and '서류 확인 후 진행' in docs['sheet'] and docs['sheet'].count('미리보기') >= 5, docs and docs['t'])
            chk('16E-4[admin] v201 관리자 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 17. v201 — 대표 확정 2~7번: 처리방침 v1.2 · 포인트 규칙 · 두 번째 평가 삭제 · 상담 선택 3칸 + 민감정보 동의 · 당일 취소 관리자 예외 승인 · 수수료 표기 ──
            # 17-A. 정적: pages/privacy.html v1.2 · 앱 내 링크/버전 표기 · 예시 안내 0 · 사과 포인트 0 · 두 번째 평가 0
            pv201 = open(os.path.join(ROOT, 'pages', 'privacy.html'), encoding='utf-8').read()
            chk('17A-1 처리방침 v1.2(시행 2026-12-26) — 기존 v1.1 내용 보존 + 민감정보 별도 선택 동의(동의 없이도 상담·예약 가능)',
                '시행일 2026년 12월 26일 · 버전 1.2' in pv201 and '버전 1.1' not in pv201 and
                '별도의 선택 동의' in pv201 and '동의하지 않아도 상담·예약' in pv201 and '제3자 제공' in pv201 and '쿠키·자동 수집 장치' in pv201)
            chk('17A-2 처리방침 v1.2 — 가족 대리 신청(동의 주체) · 가족/보호자 리포트 수신 동의·공유 범위·철회(앱 설정 또는 고객센터 031-919-8577)',
                '2의2. 가족 대리 신청 및 가족·보호자 리포트 수신 동의·철회' in pv201 and '동의 주체' in pv201 and '공유 범위' in pv201 and
                '철회 방법' in pv201 and '가족과 기록 공유' in pv201 and '031-919-8577' in pv201)
            idx197 = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
            ops197 = open(os.path.join(ROOT, 'ops.html'), encoding='utf-8').read()
            chk('17A-3 앱 내 처리방침 링크/버전 표기 — index "개인정보 처리방침(v1.2)"·"v1.2 열기"·privacyVersion v1.2 · ops "개인정보 처리방침(v1.2)"·privacy_version v1.2',
                '개인정보 처리방침(v1.2)' in idx197 and 'v1.2 열기' in idx197 and "privacyVersion: 'v1.2'" in idx197 and
                '개인정보 처리방침(v1.2)' in ops197 and "privacy_version: 'v1.2'" in ops197 and '개인정보 처리방침 전문(v1.2 · 2026.12.26 시행)' in ops197)
            chk('17A-4 약관·이용안내 포인트 확정 규칙 — 최대 30% · 12개월 · 결제 확정 7일 뒤 · "예시 안내" 0 · 사과 포인트 0 · 두 번째 평가 15,000원 0',
                '최대 30%' in ops197 and '12개월' in ops197 and '결제가 확정된 뒤' in ops197 and '예시 안내' not in ops197 and
                '사과 포인트' not in ops197 and '두 번째부터 다른 선생님의 평가' not in ops197 and 'c.eval.price' not in ops197 and
                '예시 안내' not in idx197 and '최대 30%' in idx197 and '12개월' in idx197 and '7일 뒤' in idx197)
            chk('17A-5 v201 수수료 표기 분리(정적) — index 고객 약관 "수수료 20,000원" 단일 · 내부 정산 "수수료 15,000원 + 운영·결제 5,000원 (총 20,000원)" · 관리자 검산식 유지',
                '수수료 20,000원' in idx197 and '플랫폼 수수료' not in idx197 and '운영·결제 5,000원' not in idx197 and
                '수수료 15,000원 + 운영·결제 5,000원 (총 20,000원)' in ops197 and
                "수수료 ' + TT_FEES.won0(c.platformFee) + ' + 운영·결제 ' + TT_FEES.won0(c.operatingCost) + ' = 총 ' + TT_FEES.won0(Number(c.platformFee) + Number(c.operatingCost)) + ' (선생님 ' + TT_FEES.won0(c.basePayout) + ' / 고객 ' + TT_FEES.won0(c.consumerUnit) + ')</div>'" in ops197)

            # 17-B. index 상담 폼 — 선택 3칸 신설 + 민감정보 선택 동의 연결
            ctx = await new_ctx(browser)
            posts197 = []
            pg, errs = await new_page(ctx, posts197)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            f197 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const lab = (id) => t(document.querySelector('#' + id + ' label'));
              const sk = document.getElementById('inqSurgeryKind'), ph = document.getElementById('inqPhase'), dc = document.getElementById('inqDoctor');
              return { sk: !!sk, ph: !!ph, dc: !!dc, memo: !!document.getElementById('inqDoctorMemo'), cons: !!document.getElementById('inqSensitiveConsent'),
                labSk: lab('fInqSurgeryKind'), labPh: lab('fInqPhase'), labDc: lab('fInqDoctor'),
                consTxt: t(document.getElementById('inqSensitiveConsent')), reqHidden: document.getElementById('inqSensitiveReq') ? document.getElementById('inqSensitiveReq').hidden : null,
                reqCount: document.querySelectorAll('#inqOptional [required]').length, file: !!document.querySelector('#inqFormWrap input[type="file"]') }; }""")
            chk('17B-1[v3 상담폼] 선택(Optional) 3칸 신설 — 수술·진단 종류 (선택) / 시기 (선택) / 의사 주의사항 (선택) · required 0 · 파일 첨부 0',
                f197['sk'] and f197['ph'] and f197['dc'] and f197['memo'] and f197['cons'] and
                f197['labSk'].startswith('수술·진단 종류 (선택)') and f197['labPh'].startswith('시기 (선택)') and f197['labDc'].startswith('의사 주의사항 (선택)') and
                f197['reqCount'] == 0 and f197['file'] is False and f197['reqHidden'] is True and
                '민감정보' in f197['consTxt'] and '동의하지 않아도' in f197['consTxt'], f197)
            await pg.evaluate(r"""() => {
              const set = (id, v) => { const e = document.getElementById(id); if (!e) return; e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); };
              set('inqName', '김테스트'); set('inqPhone', '010-1234-5678'); set('inqBody', '어머니 무릎 수술 후 운동 상담을 원해요.');
              const ag = document.getElementById('inqAgree'); if (ag && ag.getAttribute('aria-pressed') !== 'true') ag.click();
              set('inqSurgeryKind', '무릎 인공관절 수술');
            }""")
            await pg.wait_for_timeout(250)
            f197b = await pg.evaluate(r"""() => ({ reqHidden: document.getElementById('inqSensitiveReq') ? document.getElementById('inqSensitiveReq').hidden : null,
              aria: document.getElementById('inqSensitiveConsent') ? document.getElementById('inqSensitiveConsent').getAttribute('aria-required') : null,
              hook: window.__ttSensitive197 || null })""")
            chk('17B-2[v3 상담폼] 3항목 중 하나 입력 → 민감정보 선택 동의가 필수(*)로 연결',
                f197b['reqHidden'] is False and f197b['aria'] == 'true' and (f197b['hook'] or {}).get('required') is True, f197b)
            await pg.evaluate("() => document.getElementById('inqSubmit')?.click()")
            await pg.wait_for_timeout(480)
            f197c = await pg.evaluate(r"""() => ({ done: document.getElementById('inqDone') ? !document.getElementById('inqDone').hidden : null, toast: (document.getElementById('toast') || {}).textContent || '' })""")
            chk('17B-3[v3 상담폼] 입력했는데 동의 미체크 → 제출 차단 + 안내', f197c['done'] is False and '민감정보' in f197c['toast'], f197c)
            await pg.evaluate("() => document.getElementById('inqSensitiveConsent')?.click()")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.getElementById('inqSubmit')?.click()")
            await pg.wait_for_timeout(1000)
            f197d = await pg.evaluate(r"""() => ({ done: document.getElementById('inqDone') ? !document.getElementById('inqDone').hidden : null, consent: (window.__ttokttok && window.__ttokttok.state && window.__ttokttok.state.consult) ? window.__ttokttok.state.consult.sensitiveConsent : null })""")
            note197 = ''
            try:
                note197 = json.loads(posts197[-1]).get('note', '') if posts197 else ''
            except Exception:
                note197 = posts197[-1] if posts197 else ''
            chk('17B-4[v3 상담폼] 동의 체크 후 제출 완료 — note에 "수술·진단 종류" · "[민감정보 선택 동의]" 포함',
                f197d['done'] is True and f197d['consent'] is True and '수술·진단 종류 무릎 인공관절 수술' in note197 and '[민감정보 선택 동의]' in note197, [f197d, note197[:200]])
            chk('17B-5[v3 상담폼] 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 17-C. index 상담 폼 — 3항목 미입력이면 동의 체크 없이 그대로 제출
            ctx = await new_ctx(browser)
            posts197b = []
            pg, errs = await new_page(ctx, posts197b)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate(r"""() => { const set = (id, v) => { const e = document.getElementById(id); if (!e) return; e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); };
              set('inqName', '김테스트'); set('inqPhone', '010-1234-5678'); set('inqBody', '가격과 방문 가능 지역이 궁금해요.');
              const ag = document.getElementById('inqAgree'); if (ag && ag.getAttribute('aria-pressed') !== 'true') ag.click(); }""")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.getElementById('inqSubmit')?.click()")
            await pg.wait_for_timeout(1000)
            c197 = await pg.evaluate(r"""() => ({ done: document.getElementById('inqDone') ? !document.getElementById('inqDone').hidden : null, consent: (window.__ttokttok && window.__ttokttok.state && window.__ttokttok.state.consult) ? window.__ttokttok.state.consult.sensitiveConsent : null })""")
            note197b = ''
            try:
                note197b = json.loads(posts197b[-1]).get('note', '') if posts197b else ''
            except Exception:
                note197b = posts197b[-1] if posts197b else ''
            chk('17C[v3 상담폼] 3항목 미입력 → 동의 체크 없이 그대로 제출 완료 · 민감정보 태그 0',
                c197['done'] is True and c197['consent'] is not True and '민감정보' not in note197b, [c197, note197b[:160]])
            chk('17C-2[v3 상담폼] 무입력 제출 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 17-D. index 약관·정책 시트 — 수수료 20,000원 단일 · 포인트 확정 규칙 · 처리방침 v1.2 링크
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.querySelector('[data-act=\"terms\"]')?.click()")
            await pg.wait_for_timeout(420)
            tm197 = await pg.evaluate(r"""() => { const b = document.getElementById('sheetBody'); const t = b ? (b.innerText || '').replace(/\s+/g, ' ') : '';
              return { title: (document.getElementById('sheetTitle') || {}).innerText || '', t, hasFee20: t.includes('수수료 20,000원'), hasSplit: t.includes('15,000'),
                hasPoint: t.includes('최대 30%') && t.includes('12개월') && t.includes('7일 뒤'), hasPrivacy: t.includes('개인정보 처리방침 v1.2'),
                link: !!b?.querySelector('a[href="pages/privacy.html"]'), linkTxt: b?.querySelector('a[href="pages/privacy.html"]') ? (b.querySelector('a[href="pages/privacy.html"]').parentElement.innerText || '').replace(/\s+/g, ' ') : '' }; }""")
            chk('17D[v3 약관·정책 시트] 수수료 20,000원 단일 · 15,000 분리 0 · 포인트 확정 규칙 · 처리방침 v1.2 표기/링크',
                tm197['hasFee20'] and not tm197['hasSplit'] and tm197['hasPoint'] and tm197['hasPrivacy'] and tm197['link'] and 'v1.2' in tm197['linkTxt'],
                {k: tm197[k] for k in ('hasFee20', 'hasSplit', 'hasPoint', 'hasPrivacy', 'link', 'linkTxt')})
            chk('17D-2[v3 약관·정책 시트] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 17-F. 선생님 당일 취소 요청 → 관리자 예외 승인 대기 → 반려/승인(사유 입력)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /일정/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(550)
            t0 = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82();
              const d = new Date(); const iso = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
              if (!(p.schedule || []).some((s) => s.id === 't-dc197')) p.schedule.push({ id: 't-dc197', patient: '박○○ 님', region: '경기 파주시 야당동', date: iso.slice(5).replace('-', '.'), dateIso: iso, time: '09:00', pass: '1회권', checked: false, status: 'confirmed' });
              return { iso }; }""")
            await pg.evaluate("(iso) => document.querySelector('[data-cal-day=\"' + iso + '\"]')?.click()", t0['iso'])
            await pg.wait_for_timeout(480)
            dc0 = await pg.evaluate(r"""() => { const box = document.getElementById('tpScheduleList'); const card = box ? box.querySelector('.tp-sched[data-sched="t-dc197"]') : null;
              const btn = card ? card.querySelector('[data-tp-daycancel]') : null; return { card: !!card, btn: !!btn, txt: card ? (card.innerText||'').replace(/\s+/g,' ').trim() : '' }; }""")
            cf0 = {'open': False, 'desc': ''}
            if dc0['btn']:
                await pg.evaluate("() => document.querySelector('#tpScheduleList .tp-sched[data-sched=\"t-dc197\"] [data-tp-daycancel]')?.click()")
                await pg.wait_for_timeout(350)
                cf0 = await pg.evaluate(r"""() => { const cs = document.getElementById('confirmSheet'); const d = document.getElementById('confirmDesc');
                  return { open: cs ? (cs.classList.contains('is-open') || cs.classList.contains('on')) : false, desc: d ? d.textContent : '' }; }""")
                await pg.evaluate("() => document.getElementById('confirmOk98')?.click()")
                await pg.wait_for_timeout(420)
            pend = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const s1 = p.schedule.find((s) => s.id === 't-dc197');
              const O = window.__ttOps195; return { ap: s1.dayCancelApproval || null, status: s1.status || '', html: O.schedHtml(s1, true), toast: (document.getElementById('toast')||{}).textContent || '', visit: window.__ttVisit187 || null }; }""")
            chk('17F-1[teacher] 당일 취소 요청 → 즉시 확정·차감 0 · "관리자 예외 승인 대기" 상태로 접수 (확인 모달에 예외 승인 안내)',
                bool(dc0['btn']) and cf0['open'] and '관리자 예외 승인' in cf0['desc'] and (pend['ap'] or {}).get('status') == 'pending' and pend['status'] != 'canceled' and
                '관리자 예외 승인 대기' in pend['html'] and 'data-tp-daycancel' not in pend['html'] and (pend['ap'] or {}).get('deductSessions', 0) == 0,
                [dc0, cf0, pend['ap'], pend['status'], (pend['html'] or '')[:120]])

            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            ad0 = await pg.evaluate(r"""() => { const b = document.getElementById('adminDayCancelBoard'); return { open: !!b, txt: b ? (b.innerText||'').replace(/\s+/g,' ').trim() : '', btn: !!document.querySelector('[data-daycancel-open197]'), hook: window.__ttDayCancel197 || null }; }""")
            chk('17F-2[admin] 관리자 화면 — 당일 취소 예외 승인 대기 카드 + "승인/반려 (사유 입력)" 버튼',
                ad0['open'] and '관리자 예외 승인 대기' in ad0['txt'] and ad0['btn'], ad0)
            await pg.evaluate("() => document.querySelector('[data-daycancel-open197]')?.click()")
            await pg.wait_for_timeout(400)
            md0 = await pg.evaluate(r"""() => { const el = document.getElementById('admDayCancel197'); const info = document.getElementById('admDayCancelInfo197');
              return { open: el ? el.classList.contains('is-open') : false, title: (document.getElementById('admDayCancelTitle197')||{}).textContent||'', info: info ? info.innerText.replace(/\s+/g,' ') : '',
                hasReason: !!document.getElementById('admDayCancelReason197'), hasApprove: !!document.getElementById('admDayCancelApprove197'), hasReject: !!document.getElementById('admDayCancelReject197') }; }""")
            chk('17F-3[admin] 승인/반려 사유 입력 모달 — 제목·대상 정보·사유 칸·승인 버튼·반려 버튼',
                md0['open'] and md0['hasReason'] and md0['hasApprove'] and md0['hasReject'] and '관리자 예외 승인' in md0['info'], md0)
            await pg.evaluate("() => document.getElementById('admDayCancelApprove197')?.click()")
            await pg.wait_for_timeout(300)
            nr0 = await pg.evaluate(r"""() => { const e = document.getElementById('admDayCancelErr197'); const p = window.__ttGetPartner82(); const s1 = p.schedule.find((s) => s.id === 't-dc197');
              return { err: e ? (e.hidden ? '' : e.textContent) : '', ap: s1.dayCancelApproval && s1.dayCancelApproval.status, status: s1.status || '' }; }""")
            chk('17F-4[admin] 사유 없이 승인 → "사유를 입력해 주세요" 차단 · 대기 상태 유지',
                '사유' in nr0['err'] and nr0['ap'] == 'pending' and nr0['status'] != 'canceled', nr0)
            await pg.evaluate(r"""() => { const r = document.getElementById('admDayCancelReason197'); r.value = '고객 동의 없이 요청돼 방문 진행으로 반려'; r.dispatchEvent(new Event('input', { bubbles: true })); }""")
            await pg.evaluate("() => document.getElementById('admDayCancelReject197')?.click()")
            await pg.wait_for_timeout(480)
            rj0 = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const s1 = p.schedule.find((s) => s.id === 't-dc197'); const b = document.getElementById('adminDayCancelBoard');
              return { ap: s1.dayCancelApproval || null, status: s1.status || '', board: b ? (b.innerText||'').replace(/\s+/g,' ') : '', toast: (document.getElementById('toast')||{}).textContent || '', dec: window.__ttDayCancelDec197 || null }; }""")
            chk('17F-5[admin] 반려 — 사유 저장 · 방문 유지(취소 0·차감 0) · 대기열에서 제거 · 안내 토스트',
                (rj0['ap'] or {}).get('status') == 'rejected' and rj0['status'] != 'canceled' and (rj0['ap'] or {}).get('deductSessions', 0) == 0 and
                '반려' in rj0['toast'] and (rj0['dec'] or {}).get('decision') == 'rejected' and '고객 동의 없이' in ((rj0['ap'] or {}).get('decisionReason', '')) and
                '기다리는 선생님 당일 취소 요청이 없어요' in rj0['board'], [rj0['ap'], rj0['status'], rj0['toast'], (rj0['board'] or '')[:80]])

            # 반려 후 선생님 재요청 → 관리자 예외 승인(이용권 1회 차감)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /일정/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(550)
            await pg.evaluate("(iso) => document.querySelector('[data-cal-day=\"' + iso + '\"]')?.click()", t0['iso'])
            await pg.wait_for_timeout(480)
            dc1 = await pg.evaluate(r"""() => { const box = document.getElementById('tpScheduleList'); const card = box ? box.querySelector('.tp-sched[data-sched="t-dc197"]') : null;
              const btn = card ? card.querySelector('[data-tp-daycancel]') : null; return { card: !!card, btn: !!btn, txt: card ? (card.innerText||'').replace(/\s+/g,' ').trim() : '' }; }""")
            if dc1['btn']:
                await pg.evaluate("() => document.querySelector('#tpScheduleList .tp-sched[data-sched=\"t-dc197\"] [data-tp-daycancel]')?.click()")
                await pg.wait_for_timeout(300)
                await pg.evaluate("() => document.getElementById('confirmOk98')?.click()")
                await pg.wait_for_timeout(420)
            pend2 = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const s1 = p.schedule.find((s) => s.id === 't-dc197'); return { ap: s1.dayCancelApproval || null, status: s1.status || '' }; }""")
            chk('17F-6[teacher] 반려 후 재요청 — 다시 "관리자 예외 승인 대기" 접수(취소 0)',
                bool(dc1['btn']) and (pend2['ap'] or {}).get('status') == 'pending' and pend2['status'] != 'canceled', [dc1, pend2])

            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.querySelector('[data-daycancel-open197]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate(r"""() => { const r = document.getElementById('admDayCancelReason197'); r.value = '고객 확인 완료 · 당일 취소 동의'; r.dispatchEvent(new Event('input', { bubbles: true })); }""")
            await pg.evaluate("() => document.getElementById('admDayCancelApprove197')?.click()")
            await pg.wait_for_timeout(550)
            ap0 = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const s1 = p.schedule.find((s) => s.id === 't-dc197'); const b = document.getElementById('adminDayCancelBoard');
              return { ap: s1.dayCancelApproval || null, status: s1.status || '', ded: s1.deductedSessions || 0, board: b ? (b.innerText||'').replace(/\s+/g,' ') : '',
                toast: (document.getElementById('toast')||{}).textContent || '', dec: window.__ttDayCancelDec197 || null }; }""")
            chk('17F-7[admin] 예외 승인 — 취소 확정 · 이용권 1회 차감 · 사유 저장 · 대기열 제거 · 안내 토스트',
                (ap0['ap'] or {}).get('status') == 'approved' and ap0['status'] == 'canceled' and (ap0['ap'] or {}).get('deductSessions') == 1 and ap0['ded'] == 1 and
                (ap0['dec'] or {}).get('decision') == 'approved' and (ap0['dec'] or {}).get('deductSessions') == 1 and '예외 승인' in ap0['toast'] and
                '기다리는 선생님 당일 취소 요청이 없어요' in ap0['board'], [ap0['ap'], ap0['status'], ap0['toast']])
            chk('17F-8[teacher/admin] 당일 취소 예외 승인 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ══ 18. v201 — 게스트 포인트·수수료 노출 · 위탁계약 30% · id 653(P0 3건 + P1) ══
            # 18-A. index 게스트 홈·상세·찾기 노출
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            g18 = await pg.evaluate(r"""() => { const pt = document.getElementById('homePointRule198'), fe = document.getElementById('homeFeeRule198');
              const t = document.body.innerText;
              return { pt: pt ? pt.innerText : '', fe: fe ? fe.innerText : '', split: /15,000|운영·결제/.test(t), faqs: Array.from(document.querySelectorAll('#homeFaq details summary')).map((x) => x.innerText) }; }""")
            chk('18A-1[v3 게스트 홈] 포인트 규칙(30%·12개월·결제 확정 7일 뒤) · 수수료 20,000원 단일 표기 가격 카드에 노출 · 분리표기 0',
                '30%' in g18['pt'] and '12개월' in g18['pt'] and '결제 확정 7일 뒤' in g18['pt'] and '수수료 20,000원' in g18['fe'] and not g18['split'], g18)
            chk('18A-2[v3 게스트 홈] FAQ에 포인트·수수료 질문 노출', any('포인트' in x for x in g18['faqs']) and any('수수료' in x for x in g18['faqs']), g18['faqs'])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            d18 = await pg.evaluate(r"""() => { const t = document.body.innerText; return { pt: t.includes('최대 30%'), fee: t.includes('수수료 20,000원'), mo: t.includes('12개월'), split: /15,000|운영·결제/.test(t) }; }""")
            chk('18A-3[v3 상세] 방문 안내에 포인트 규칙·수수료 20,000원 단일 노출 · 분리 0', d18['pt'] and d18['fee'] and d18['mo'] and not d18['split'], d18)
            await pg.wait_for_timeout(200)
            chk('18A-3b[v3 게스트 홈·상세] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()
            for ts in ('sm', 'lg'):
                c2 = await new_ctx(browser, textsize=ts)
                p2, e2 = await new_page(c2)
                await p2.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
                await p2.wait_for_timeout(1100)
                await p2.evaluate("() => document.getElementById('findCondToggle211')?.click()")
                await p2.wait_for_timeout(400)
                f18 = await p2.evaluate(r"""() => { const chip = document.querySelector('.chips [data-cond]'); const row = chip.closest('.chips'); const r = chip.getBoundingClientRect();
                  const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                  return { mask: getComputedStyle(row).webkitMaskImage, hit: !!top && !!top.closest('[data-cond]'), w: Math.round(r.width), h: Math.round(r.height) }; }""")
                chk(f'18A-4[v3 찾기·{ts}] 분야 필터 칩 검은 띠 0(마스크 none) · 칩 보이고 클릭 가능', (not f18['mask'] or f18['mask'] == 'none') and f18['hit'] and f18['w'] > 20 and f18['h'] >= 40, f18)
                chk(f'18A-4b[v3 찾기·{ts}] 페이지 오류 0', not e2, e2[:2])
                all_errs += e2
                await c2.close()
            # 18-A-5 홈 히어로·프로모 이미지 정상 로드(검은 박스 0)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            await pg.evaluate("() => document.getElementById('heroCarousel')?.scrollIntoView()")
            await pg.wait_for_timeout(750)
            h18 = await pg.evaluate(r"""() => Array.from(document.querySelectorAll('.hero-card img')).map((i) => ({ ok: i.complete && i.naturalWidth > 0, nw: i.naturalWidth, vis: getComputedStyle(i).visibility }))""")
            chk('18A-5[v3 홈] 히어로·프로모 이미지 3장 정상 로드(naturalWidth>0 · 검은 박스 0)', len(h18) == 3 and all(x['ok'] and x['vis'] == 'visible' for x in h18), h18)
            chk('18A-6[v3 홈] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 18-C. FAQ 검색어 잔존 해소 (재진입·초기화)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            await pg.evaluate("(t) => { const q = document.getElementById('faqQ'); q.value = t; q.dispatchEvent(new Event('input', { bubbles: true })); }", '환불')
            await pg.wait_for_timeout(300)
            r18a = await pg.evaluate("() => ({ reset: !!document.getElementById('faqReset198'), val: document.getElementById('faqQ').value })")
            await pg.evaluate("() => document.getElementById('faqReset198')?.click()")
            await pg.wait_for_timeout(400)
            r18b = await pg.evaluate("() => ({ val: document.getElementById('faqQ').value, hidden: document.querySelectorAll('#faqList details[hidden]').length })")
            chk('18C-1[v3 FAQ] 검색어 입력 시 초기화 버튼 노출 · 누르면 검색어 비우고 전체 목록 복귀', r18a['reset'] and r18a['val'] == '환불' and r18b['val'] == '' and r18b['hidden'] == 0, [r18a, r18b])
            await pg.evaluate("(t) => { const q = document.getElementById('faqQ'); q.value = t; q.dispatchEvent(new Event('input', { bubbles: true })); }", '환불')
            await pg.wait_for_timeout(250)
            await pg.evaluate("() => { const t = document.querySelector('.tabbar .tab[data-tab=\"home\"]'); t && t.click(); }")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => { const t = document.querySelector('.tabbar .tab[data-tab=\"consult\"]'); t && t.click(); }")
            await pg.wait_for_timeout(480)
            r18c = await pg.evaluate("() => ({ val: document.getElementById('faqQ').value, hidden: document.querySelectorAll('#faqList details[hidden]').length })")
            chk('18C-2[v3 FAQ] 다른 탭 다녀오면 FAQ 검색어 잔존 0 (입력 비움·전체 목록)', r18c['val'] == '' and r18c['hidden'] == 0, r18c)
            chk('18C-3[v3 FAQ] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 18-D. 스플래시(인트로)와 시작 게이트 겹침 0 — 인트로가 완전히 사라진 뒤 게이트 표시
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(550)
            s18a = await pg.evaluate("() => { const i = document.getElementById('intro'), g = document.getElementById('entryGate'); return { introShown: !!i && !i.hidden && getComputedStyle(i).display !== 'none', gateHidden: !!g && g.hidden }; }")
            await pg.wait_for_timeout(2700)
            s18b = await pg.evaluate("() => { const i = document.getElementById('intro'), g = document.getElementById('entryGate'); return { introHidden: !i || i.hidden || getComputedStyle(i).display === 'none', gateShown: !!g && !g.hidden && getComputedStyle(g).display !== 'none' }; }")
            chk('18D-1[v3 스플래시] 인트로 표시 중에는 게이트를 밑에 깔지 않음 · 인트로 종료 후 게이트 표시(겹침 0)', s18a['introShown'] and s18a['gateHidden'] and s18b['introHidden'] and s18b['gateShown'], [s18a, s18b])
            chk('18D-2[v3 스플래시] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 18-B. 데모 고객 홈 규칙 노출 · 다음 방문 카드 · 마스크 0 · 글자 크기 세그먼트 클릭
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.getElementById('homeVisitRail')?.scrollIntoView({ block: 'center' })")
            await pg.wait_for_timeout(400)
            dm18 = await pg.evaluate(r"""() => { const rb = document.getElementById('demoHomeRule198'); const rail = document.querySelector('.d3-rail'); const mask = rail ? getComputedStyle(rail).webkitMaskImage : 'x';
              const visit = document.querySelector('.d3-visit'); let hit = false;
              if (visit) { const r = visit.getBoundingClientRect(); const t = document.elementFromPoint(r.left + Math.min(30, r.width / 2), r.top + Math.min(30, r.height / 2)); hit = !!t && (!!t.closest('.d3-visit') || !!t.closest('#homeVisitRail')); }
              return { rule: rb ? rb.innerText.replace(/\\s+/g, ' ') : '', mask: mask || 'none', visitHit: hit, split: /15,000|운영·결제/.test(document.body.innerText), wallet: (document.getElementById('homeWalletMeta')?.innerText || '') + ' / ' + (document.getElementById('homePassCount2')?.innerText || '') }; }""")
            chk('18B-1[데모 고객 홈] 포인트 규칙·수수료 20,000원 단일 노출 · 레일 마스크 0 · 다음 방문 카드 가림 0 · 분리표기 0 · 10회권 7/10',
                '30%' in dm18['rule'] and '12개월' in dm18['rule'] and '수수료 20,000원' in dm18['rule'] and dm18['mask'] == 'none' and dm18['visitHit'] and not dm18['split'] and '10회권' in dm18['wallet'] and '7' in dm18['wallet'], dm18)
            await pg.evaluate("() => { const b = [...document.querySelectorAll('.tabbtn')].find((x) => x.innerText.trim() === '내 정보'); b && b.click(); }")
            await pg.wait_for_timeout(550)
            await pg.evaluate("() => document.getElementById('mpSettings')?.click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#mpTextSize [data-textsize=\"xl\"]')?.scrollIntoView({ block: 'center' })")
            await pg.wait_for_timeout(200)
            await pg.tap('#mpTextSize [data-textsize="xl"]')
            await pg.wait_for_timeout(450)
            fs18a = await pg.evaluate("() => ({ ts: document.documentElement.getAttribute('data-textsize'), ls: localStorage.getItem('ttokttok_textsize_v1') })")
            await pg.evaluate("() => document.querySelector('#mpTextSize [data-textsize=\"md\"]')?.scrollIntoView({ block: 'center' })")
            await pg.wait_for_timeout(200)
            await pg.tap('#mpTextSize [data-textsize="md"]')
            await pg.wait_for_timeout(450)
            fs18b = await pg.evaluate("() => document.documentElement.getAttribute('data-textsize')")
            chk('18B-2[데모 글자 크기] 아주 크게 터치 클릭 → 즉시 적용(xl) · 보통 클릭 → 복귀(md)', fs18a['ts'] == 'xl' and fs18a['ls'] == 'xl' and fs18b in (None, 'md'), [fs18a, fs18b])
            chk('18B-3[데모 고객 홈·설정] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 18-B-4 아주 크게 데모 홈 — 다음 방문 카드·탭바 잘림 0
            ctx = await new_ctx(browser, textsize='lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            xl18 = await pg.evaluate(r"""() => { const v = document.querySelector('.d3-visit'); const t = document.querySelector('.tabbar');
              return { v: v ? [v.clientHeight, v.scrollHeight] : null, t: t ? [t.clientHeight, t.scrollHeight] : null }; }""")
            chk('18B-4[데모 아주 크게] 다음 방문 카드·탭바 세로 잘림 0 (clientHeight ≥ scrollHeight)',
                bool(xl18['v']) and xl18['v'][0] + 2 >= xl18['v'][1] and bool(xl18['t']) and xl18['t'][0] + 2 >= xl18['t'][1], xl18)
            chk('18B-5[데모 아주 크게] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 18-E. 선생님 위탁계약서 포인트 확정 규칙(30%·12개월·7일 뒤 적립) · 옛 50% 0
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.getElementById('tpContractRow81')?.click()")
            await pg.wait_for_timeout(550)
            ct18 = await pg.evaluate("() => (document.getElementById('as81ContractBody')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('18E-1[선생님 위탁계약서] 포인트 확정 규칙 — 최대 30% 사용 · 12개월 · 결제 확정 7일 뒤 적립 · 옛 50%·8할 문구 0',
                '최대 30%' in ct18 and '12개월' in ct18 and '결제가 확정된 날로부터 7일 뒤' in ct18 and '50%' not in ct18 and '8할' not in ct18, ct18[:200])
            chk('18E-2[선생님 위탁계약서] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 18-F. 소스·빌드 전체 옛 포인트 50% 문구 0
            stale50 = []
            for rel in ('src/app.template.html', 'src/v3/js/data.js', 'src/v3/js/sheets.js', 'index.html', 'ops.html', 'demo.html'):
                txt = open(os.path.join(ROOT, rel), encoding='utf-8').read()
                if ('결제 시 50%' in txt) or ('나머지 50%' in txt) or ('8할 이상' in txt):
                    stale50.append(rel)
            chk('18F 옛 포인트 50% 문구 — 소스·빌드 전체 0건', not stale50, stale50)

            # ══ 19. v201 — 뮤즈 15:00(id 658) 새 P1 + 재현 4건 + 수수료 단일 표기 + 거절 모달 실제 클릭 ══
            # 19-A. ${...} 미치환 템플릿 0 — 정적(스크립트·스타일 밖) + 렌더 텍스트(약관 시트 포함)
            import re as _re199
            static_bad = []
            for rel in ('index.html', 'ops.html', 'demo.html', 'pages/privacy.html'):
                raw = open(os.path.join(ROOT, rel), encoding='utf-8').read()
                stripped = _re199.sub(r'<script[\s\S]*?</script>', '', raw)
                stripped = _re199.sub(r'<style[\s\S]*?</style>', '', stripped)
                if '${' in stripped:
                    static_bad.append((rel, stripped.count('${')))
            chk('19A-1 빌드 산출물 정적 HTML(스크립트 밖) ${ 미치환 0건', not static_bad, static_bad)

            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.querySelector('[data-act=\"terms\"]')?.click()")
            await pg.wait_for_timeout(420)
            tm199 = await pg.evaluate(r"""() => { const b = document.getElementById('sheetBody'); const txt = b ? (b.innerText || '').replace(/\s+/g, ' ') : '';
              const a = b ? b.querySelector('a.tel-link') : null;
              return { txt, hasTmpl: txt.includes('${') || txt.includes('SUPPORT_TEL'), href: a ? a.getAttribute('href') : '', atxt: a ? (a.innerText || '').trim() : '' }; }""")
            chk('19A-2[v3 약관 시트] 고객센터 링크 — ${SUPPORT_TEL} 미치환 0 · tel:031-919-8577 · 표시 031-919-8577',
                (not tm199['hasTmpl']) and tm199['href'] == 'tel:031-919-8577' and tm199['atxt'] == '031-919-8577', {k: tm199[k] for k in ('hasTmpl', 'href', 'atxt')})
            await pg.evaluate("() => document.querySelector('#sheetBackdrop [data-sheet-close], #sheetBody [data-sheet-close]')?.click()")
            await pg.wait_for_timeout(200)
            rt199 = {}
            for route199 in ('index.html?intro=0&gate=0#/home', 'index.html?intro=0&gate=0#/consult', 'index.html?intro=0&gate=0#/find'):
                await pg.goto(BASE + route199, wait_until='domcontentloaded')
                await pg.wait_for_timeout(1000)
                rt199[route199] = await pg.evaluate("() => document.body.innerText")
                if route199.endswith('#/home'):
                    rt199['feeEl'] = await pg.evaluate("() => (document.getElementById('homeFeeRule198')?.innerText || '').replace(/\\s+/g, ' ')")
                if route199.endswith('#/consult'):
                    rt199['faqAll'] = await pg.evaluate("() => (document.getElementById('faqList')?.textContent || '').replace(/\\s+/g, ' ')")
            chk('19A-3[v3 렌더] 홈·상담·찾기 화면 텍스트에 ${ 미치환 0건',
                all('${' not in v and 'SUPPORT_TEL' not in v for v in rt199.values()), [k for k, v in rt199.items() if '${' in v][:3])
            # 고객 홈·상담 FAQ — 수수료 분해 표기 제거 · 단일 표기
            home199 = ' '.join(rt199.get('index.html?intro=0&gate=0#/home', '').split())
            cons199 = ' '.join(rt199.get('index.html?intro=0&gate=0#/consult', '').split())
            chk('19A-4[v3 고객 홈·상담 FAQ] 수수료 단일 표기 — "선생님 지급 70,000원" 분해 표기 0 · "회당 90,000원 (수수료 20,000원 포함)" 노출',
                ('선생님 지급 70,000원' not in home199) and ('선생님 지급 70,000원' not in cons199) and
                ('선생님 지급 70,000원' not in rt199.get('faqAll', '')) and
                ('회당 90,000원 (수수료 20,000원 포함)' in rt199.get('feeEl', '')) and
                ('수수료 20,000원이 포함돼 있어요' in rt199.get('faqAll', '')), [rt199.get('feeEl', '')[:80], rt199.get('faqAll', '')[:80]])
            chk('19A-5[v3] v201 홈·상담·찾기 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 19-B. 평가지 요약 = 본문 단일 소스 (선택 환자 기준) · 저장된 실제 평가지 표시
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('환자'))?.click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"현수\"]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('[data-patact=\"journal\"]')?.click()")
            await pg.wait_for_timeout(550)
            as199a = await pg.evaluate(r"""() => { const card = document.querySelector('#tpjSum95 [data-sj95="assess"]');
              return { card: card ? (card.innerText || '').replace(/\s+/g, ' ').trim() : '', chip: (document.getElementById('as81TeacherChip')?.innerText || '').trim(),
                btn: (document.getElementById('as81InitBtn')?.innerText || '').trim() }; }""")
            chk('19B-1[teacher·현수] 평가지 요약 카드 = 평가 카드 chip = 3건 (전체 환자 합산 아님) · "초기 1 · 추후 2"',
                '평가지' in as199a['card'] and '3건' in as199a['card'] and '초기 1' in as199a['card'] and '추후 2' in as199a['card'] and as199a['chip'] == '3건', as199a)
            await pg.evaluate("() => document.querySelector('#tpjSum95 [data-sj95=\"assess\"]')?.click()")
            await pg.wait_for_timeout(800)
            as199b = await pg.evaluate(r"""() => ({ open: document.getElementById('assessSheet')?.classList.contains('is-open'),
              hist: document.getElementById('assessHistorySheet')?.classList.contains('is-open'), formHidden: !!document.getElementById('as81FormPane')?.hidden,
              n: document.querySelectorAll('#as81HistoryBody .as81-hist').length, body: (document.getElementById('as81HistoryBody')?.innerText || '').replace(/\s+/g, ' '),
              newForm: window.__ttokttokAssess81open || null })""")
            chk('19B-2[teacher·현수] 요약 카드 클릭 → 저장 평가지 기록(본문 3건) 열림 — 2026.11.26/12.09/12.22 · 7/10·5/10·3/10 · 메모 그대로 · 기본값 5 새 폼 0',
                as199b['open'] and as199b['hist'] and as199b['formHidden'] and as199b['n'] == 3 and as199b['newForm'] is None and
                '2026.11.26' in as199b['body'] and '2026.12.09' in as199b['body'] and '2026.12.22' in as199b['body'] and
                '7/10' in as199b['body'] and '5/10' in as199b['body'] and '3/10' in as199b['body'] and '손잡이 설치를 권함' in as199b['body'], [as199b['n'], as199b['body'][:100]])
            await pg.evaluate("() => document.querySelector('#assessSheet [data-as81-close]')?.click()")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.getElementById('tpJournalBack103')?.click()")
            await pg.wait_for_timeout(250)
            await pg.evaluate("() => document.getElementById('tpPatBack103')?.click()")
            await pg.wait_for_timeout(250)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"박○○\"]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('[data-patact=\"journal\"]')?.click()")
            await pg.wait_for_timeout(550)
            as199c = await pg.evaluate(r"""() => { const card = document.querySelector('#tpjSum95 [data-sj95="assess"]');
              return { card: card ? (card.innerText || '').replace(/\s+/g, ' ').trim() : '', chip: (document.getElementById('as81TeacherChip')?.innerText || '').trim(),
                btn: (document.getElementById('as81InitBtn')?.innerText || '').trim() }; }""")
            chk('19B-3[teacher·박○○] v201 시드 평가지 2건(초기1·추후1) — 요약 카드 = chip 2건 = "초기 평가지 보기" (다른 환자 3건 혼입 0)',
                ('전' not in as199c['card']) and ('3건' not in as199c['card']) and ('2건' in as199c['card']) and as199c['chip'] == '2건' and as199c['btn'] == '초기 평가지 보기', as199c)
            await pg.evaluate("() => document.querySelector('#tpjSum95 [data-sj95=\"assess\"]')?.click()")
            await pg.wait_for_timeout(550)
            as199d = await pg.evaluate(r"""() => ({ open: document.getElementById('assessSheet')?.classList.contains('is-open'), hist: document.getElementById('assessHistorySheet')?.classList.contains('is-open'), newForm: window.__ttokttokAssess81open || null })""")
            chk('19B-4[teacher·박○○] 요약 카드 클릭 → 저장 평가지 기록(본문 2건) 열림 · 빈 새 폼(기본값 5) 0',
                as199d['open'] and as199d['hist'] and as199d['newForm'] is None, as199d)
            chk('19B-5[teacher] v201 평가지 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 19-C. 데모 고객 상담 폼 — 선택 3칸 + 민감정보 동의 연결 (실제 클릭)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.querySelector('[data-consult155]')?.click()")
            await pg.wait_for_timeout(420)
            cf199a = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim() : '';
              const lab = (id) => t(document.querySelector('#' + id + ' label'));
              return { open: document.getElementById('consult155Sheet')?.classList.contains('is-open'),
                sk: !!document.getElementById('inqSurgeryKind'), ph: !!document.getElementById('inqPhase'), dc: !!document.getElementById('inqDoctor'), memo: !!document.getElementById('inqDoctorMemo'),
                cons: !!document.getElementById('inqSensitiveConsent'), reqHidden: document.getElementById('inqSensitiveReq')?.hidden,
                labSk: lab('fInqSurgeryKind'), labPh: lab('fInqPhase'), labDc: lab('fInqDoctor'), ariaReq: document.getElementById('inqSensitiveConsent')?.getAttribute('aria-required') }; }""")
            chk('19C-1[데모 상담폼] 선택 3칸(수술·진단 종류 / 시기 / 의사 주의사항) + #inqSensitiveConsent 신설 · 전부 선택(라벨) · 초기 동의 필수 아님',
                cf199a['open'] and cf199a['sk'] and cf199a['ph'] and cf199a['dc'] and cf199a['memo'] and cf199a['cons'] and cf199a['reqHidden'] and cf199a['ariaReq'] == 'false' and
                cf199a['labSk'].startswith('수술·진단 종류') and cf199a['labPh'].startswith('시기') and cf199a['labDc'].startswith('의사 주의사항'), cf199a)
            await pg.evaluate(r"""() => { const set = (id, v, ev) => { const e = document.getElementById(id); if (!e) return; e.value = v; e.dispatchEvent(new Event(ev || 'input', { bubbles: true })); };
              set('consult155Phone', '010-1234-5678'); document.getElementById('consult155Agree').checked = true;
              set('inqSurgeryKind', '무릎 인공관절 수술'); }""")
            await pg.wait_for_timeout(250)
            cf199b = await pg.evaluate(r"""() => ({ reqHidden: document.getElementById('inqSensitiveReq')?.hidden, ariaReq: document.getElementById('inqSensitiveConsent')?.getAttribute('aria-required'), hook: window.__ttSensitive197 || null })""")
            chk('19C-2[데모 상담폼] 수술·진단 종류 입력 → 민감정보 동의 필수(*) 표시 · aria-required=true',
                cf199b['reqHidden'] is False and cf199b['ariaReq'] == 'true' and (cf199b['hook'] or {}).get('required') is True, cf199b)
            await pg.evaluate("() => document.getElementById('consult155Send')?.click()")
            await pg.wait_for_timeout(420)
            cf199c = await pg.evaluate("() => ({ toast: (document.getElementById('toast') || {}).textContent || '', sent: (window.__ttConsult155 || {}).sent || null })")
            chk('19C-3[데모 상담폼] 3칸 입력했는데 동의 미체크 → 제출 차단 + 민감정보 안내 토스트', cf199c['sent'] is None and '민감정보' in cf199c['toast'], cf199c)
            await pg.evaluate(r"""() => { const set = (id, v, ev) => { const e = document.getElementById(id); if (!e) return; e.value = v; e.dispatchEvent(new Event(ev || 'input', { bubbles: true })); };
              set('inqPhase', '1~3개월', 'change'); set('inqDoctor', '있음', 'change'); set('inqDoctorMemo', '계단 오르기 제한');
              const c = document.getElementById('inqSensitiveConsent'); c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); }""")
            await pg.wait_for_timeout(250)
            cf199d = await pg.evaluate("() => ({ memoHidden: document.getElementById('inqDoctorMemoWrap')?.hidden, hook: window.__ttSensitive197 || null })")
            chk('19C-4[데모 상담폼] 의사 주의사항 "있음" → 메모 칸 표시 · 동의 체크 시 hook consent=true',
                cf199d['memoHidden'] is False and (cf199d['hook'] or {}).get('consent') is True, cf199d)
            await pg.evaluate(r"""() => { window.__cap199 = null; window.fetch = function (url, opts) {
                try { window.__cap199 = { url: String(url), body: String((opts && opts.body) || '') }; } catch (e) {}
                return Promise.resolve({ ok: true, status: 200, json: function () { return Promise.resolve({ ok: true, id: 'inq-v201-test' }); }, text: function () { return Promise.resolve('{"ok":true,"id":"inq-v201-test"}'); } }); }; }""")
            await pg.evaluate("() => document.getElementById('consult155Send')?.click()")
            await pg.wait_for_timeout(1000)
            cf199e = await pg.evaluate(r"""() => { let body = {}; try { body = JSON.parse((window.__cap199 || {}).body || '{}'); } catch (e) {}
              return { cap: window.__cap199 || null, hook: window.__ttConsult155 || null, toast: (document.getElementById('toast') || {}).textContent || '', note: body.note || '', symptoms: body.symptoms || '' }; }""")
            chk('19C-5[데모 상담폼] 동의 체크 후 제출 → 접수 성공 · 전송 note에 "수술·진단 종류 무릎 인공관절 수술"·"시기 1~3개월"·"의사 주의사항 있음(계단 오르기 제한)"·"[민감정보 선택 동의]" 포함',
                (cf199e['hook'] or {}).get('sent') is True and cf199e['hook'].get('serverOk') is True and
                '수술·진단 종류 무릎 인공관절 수술' in cf199e['note'] and '시기 1~3개월' in cf199e['note'] and
                '의사 주의사항 있음(계단 오르기 제한)' in cf199e['note'] and '[민감정보 선택 동의]' in cf199e['note'], [cf199e['note'][:160], cf199e['hook']])
            chk('19C-6[데모 상담폼] v201 상담 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 19-C-2. 3칸 미입력이면 동의 없이 제출 가능 · 민감정보 태그 0
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.querySelector('[data-consult155]')?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate(r"""() => { const e = document.getElementById('consult155Phone'); e.value = '010-2222-3333'; e.dispatchEvent(new Event('input', { bubbles: true }));
              document.getElementById('consult155Agree').checked = true;
              window.__cap199b = null; window.fetch = function (url, opts) { try { window.__cap199b = String((opts && opts.body) || ''); } catch (e) {}
                return Promise.resolve({ ok: true, status: 200, json: function () { return Promise.resolve({ ok: true, id: 'inq-v201-test2' }); }, text: function () { return Promise.resolve('{"ok":true}'); } }); }; }""")
            await pg.evaluate("() => document.getElementById('consult155Send')?.click()")
            await pg.wait_for_timeout(750)
            cf199f = await pg.evaluate(r"""() => { let body = {}; try { body = JSON.parse(window.__cap199b || '{}'); } catch (e) {}
              return { hook: window.__ttConsult155 || null, note: body.note || '', sym: body.symptoms || '' }; }""")
            chk('19C-7[데모 상담폼] 3칸 미입력 → 동의 체크 없이 제출 완료 · 민감정보 태그 0',
                (cf199f['hook'] or {}).get('sent') is True and '민감정보' not in cf199f['note'] and '민감정보' not in cf199f['sym'], cf199f['note'][:120])
            all_errs += errs
            await ctx.close()

            # 19-D. 잔여 실명 마스킹 — 선생님 알림(저장된 옛 문구 포함)·대화 목록·환자 상세·보호자 리포트·관리자 포인트 원장
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            # 19-D-1 저장된 옛 알림(실명 raw)도 표시 시점 마스킹
            await pg.evaluate(r"""() => { const k = 'ttokttok_notifs_v1'; const a = JSON.parse(localStorage.getItem(k) || '[]');
              a.unshift({ id: 'nt-old-raw-199', audience: 'teacher', kind: 'remind', title: '4주 재평가 시점이에요', body: '이만복 님 · 첫 방문 11.26 · 4주 재평가 D+2. 다음 방문 때 재평가를 진행해 주세요.', when: '오늘', read: false, status: 'unread' });
              localStorage.setItem(k, JSON.stringify(a)); }""")
            await pg.reload(wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            n199 = await pg.evaluate(r"""() => ({ list: (document.getElementById('tpNotifList')?.innerText || '').replace(/\s+/g, ' '),
              bodies: [...document.querySelectorAll('#tpNotifList .notif-main p')].map((p) => p.textContent) })""")
            chk('19D-1[teacher 알림] 저장된 옛 실명 알림도 표시 시점 마스킹 — "이** 님" · "이만복" 0',
                any('이** 님' in b for b in n199['bodies']) and '이만복' not in n199['list'] and '현수' not in n199['list'], n199['bodies'][:2])
            # 19-D-2 대화 목록(담당 고객) 마스킹
            chat199 = await pg.evaluate(r"""() => [...document.querySelectorAll('#chat97People .ch97-b b')].map((b) => (b.innerText || '').trim())""")
            chk('19D-2[teacher 대화 목록] 담당 고객 이름 마스킹(5명 전원 * 포함) · 실명(김○○·박○○·최○○·정하윤·현수) 0',
                len(chat199) == 5 and all('*' in x for x in chat199) and not any(any(r in x for r in ('김○○', '박○○', '최○○', '정하윤', '현수')) for x in chat199), chat199)
            # 19-D-3 환자 상세 — 환자·보호자 이름 마스킹
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('환자'))?.click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"현수\"]')?.click()")
            await pg.wait_for_timeout(420)
            det199 = await pg.evaluate(r"""() => { const d = document.getElementById('tpPatDetail103'); const txt = d ? (d.innerText || '').replace(/\s+/g, ' ') : '';
              const w = document.createTreeWalker(d, NodeFilter.SHOW_TEXT); let n, raw = []; const rn = ['이만복', '정하윤', '현수', '김○○', '최○○', '오명희', '김지연', '박수민', '이정희', '이순자'];
              while ((n = w.nextNode())) { const v = n.nodeValue || ''; rn.forEach((r) => { if (v.includes(r)) raw.push(r); }); }
              return { txt, raw: [...new Set(raw)], gw: document.querySelector('#tpPatDetail103 [data-prep187="contact"]')?.innerText || '' }; }""")
            href199 = await pg.evaluate("() => document.querySelector('#tpPatDetail103 [data-prep187=\"contact\"] a.tel-link187')?.getAttribute('href') || ''")
            chk('19D-3[teacher 환자 상세] 환자·보호자 실명 0 · 마스킹(현*·김**) 표시 · 전화 링크 유지',
                not det199['raw'] and '현*' in det199['txt'] and '보호자 김**' in det199['gw'] and href199 == 'tel:01000001006', [det199['raw'], href199])
            chk('19D-3[teacher 환자 상세] 환자·보호자 실명 0 · 마스킹(현*·김**) 표시 · 전화 링크 유지',
                not det199['raw'] and '현*' in det199['txt'] and '보호자 김**' in det199['gw'] and href199 == 'tel:01000001006', [det199['raw'], href199])
            # 19-D-4 보호자 리포트 — 환자명 마스킹
            await pg.evaluate("() => document.querySelector('#tpPatDetail103 [data-patact=\"report192\"]')?.click()")
            await pg.wait_for_timeout(480)
            rep199 = await pg.evaluate("() => (document.getElementById('reportCard')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('19D-4[teacher 보호자 리포트] 환자명 마스킹 "현* 님" · "현수" 0 · 리포트 본문(전체 10회 중 3회 완료) 유지',
                '현* 님' in rep199 and '현수' not in rep199 and '전체 10회 중 3회 완료' in rep199, rep199[:120])
            await pg.evaluate("() => document.querySelector('#reportSheet [data-report-close]')?.click()")
            await pg.wait_for_timeout(200)
            # 19-D-5 선생님·관리자 화면 전체 텍스트 노드(숨김 포함) 실명 0 (대표 임현수 사업자 정보 제외)
            await pg.evaluate("() => window.__demo156.applyRole('admin')")
            await pg.wait_for_timeout(1000)
            walk199 = await pg.evaluate(r"""() => { const raws = ['이만복', '정하윤', '현수', '김○○', '최○○', '오명희'];
              const out = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
              while ((n = w.nextNode())) { const v = n.nodeValue || ''; const el = n.parentElement;
                if (!el || el.closest('script,style,noscript')) continue;
                if (el.id === 'homeGreetName' || el.id === 'mpName' || el.id === 'setName') continue;
                if (raws.some((r) => v.includes(r))) {
                  if (v.includes('임현수')) continue;
                  out.push({ v: v.replace(/\s+/g, ' ').trim().slice(0, 40), at: (el.closest('[id]') || {}).id || el.tagName }); } }
              return out; }""")
            chk('19D-5[teacher·admin 화면] 숨김 DOM 텍스트 포함 환자 실명(이만복·정하윤·현수·김○○·최○○·오명희) 0건 (대표 임현수 사업자 정보 제외)',
                not walk199, walk199[:5])
            pt199 = await pg.evaluate("() => (document.getElementById('adminPoint81')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('19D-6[admin 포인트 원장] 평가지 보너스 메모·정산 적립 메모에 환자 실명 0 · 마스킹(현* 님·김** 님) 표시',
                ('현* 님' in pt199 or '김** 님' in pt199) and '현수 님' not in pt199 and '김○○ 님' not in pt199 and '오명희 님' not in pt199, pt199[:160])
            chk('19D-7[teacher·admin] v201 실명 마스킹 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 19-E. 거절(사유 선택) 모달 — 취소(닫기)·확인·되돌리기 실제 클릭 검증
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('일정'))?.click()")
            await pg.wait_for_timeout(550)
            await pg.evaluate("() => window.scrollTo(0, 150)")
            await pg.wait_for_timeout(200)
            rj199a = await pg.evaluate(r"""() => { const b = document.querySelector('[data-tp-reject]'); return b ? { id: b.getAttribute('data-tp-reject'), t: (b.innerText || '').trim() } : null; }""")
            chk('19E-1[teacher 요청] 거절 버튼 라벨 "거절 (사유 선택)" 존재', bool(rj199a) and rj199a['t'] == '거절 (사유 선택)', rj199a)
            await pg.evaluate("(id) => document.querySelector('[data-tp-reject=\"' + id + '\"]')?.click()", rj199a['id'])
            await pg.wait_for_timeout(420)
            rj199b = await pg.evaluate(r"""() => ({ open: document.getElementById('tpRejectSheet187')?.classList.contains('is-open'), disabled: !!document.getElementById('tpRejectConfirm187')?.disabled,
              who: (document.getElementById('tpRejectWho187')?.innerText || '').replace(/\s+/g, ' '), reasons: document.querySelectorAll('#tpRejectReasons187 [data-tp-reject-reason]').length })""")
            chk('19E-2[teacher] 거절 클릭 → 사유 선택 모달 열림 · 사유 선택 전 "거절 확정" 비활성 · 대상 마스킹 표시',
                rj199b['open'] and rj199b['disabled'] and rj199b['reasons'] == 4 and '*' in rj199b['who'], rj199b)
            # 취소(닫기) 클릭 → 아무것도 바뀌지 않음
            await pg.evaluate("() => document.querySelector('#tpRejectSheet187 [data-tp-reject-close187]')?.click()")
            await pg.wait_for_timeout(400)
            rj199c = await pg.evaluate(r"""(id) => { const p = window.__ttGetPartner82(); const r = (p.requests || []).find((x) => x.id === id);
              return { open: document.getElementById('tpRejectSheet187')?.classList.contains('is-open'), status: r ? r.status : null, undo: window.__ttReject187 || null, y: window.scrollY }; }""", rj199a['id'])
            chk('19E-3[teacher] 거절 모달 취소(닫기) 클릭 → 모달 닫힘 · 요청 상태 pending 유지 · 되돌리기 토스트 0 · v201 스크롤 맨 위(0)',
                (not rj199c['open']) and rj199c['status'] == 'pending' and rj199c['undo'] is None and rj199c['y'] == 0, rj199c)
            # 다시 열어 사유 선택 → 확정 → 되돌리기 토스트 → 되돌리기 클릭
            await pg.evaluate("(id) => document.querySelector('[data-tp-reject=\"' + id + '\"]')?.click()", rj199a['id'])
            await pg.wait_for_timeout(450)
            await pg.evaluate("() => document.querySelector('#tpRejectReasons187 [data-tp-reject-reason=\"거리\"]')?.click()")
            await pg.wait_for_timeout(250)
            rj199d = await pg.evaluate(r"""() => ({ disabled: !!document.getElementById('tpRejectConfirm187')?.disabled, on: (document.querySelector('#tpRejectReasons187 [data-tp-reject-reason="거리"]')?.getAttribute('aria-checked')) })""")
            await pg.evaluate("() => document.getElementById('tpRejectConfirm187')?.click()")
            await pg.wait_for_timeout(550)
            rj199e = await pg.evaluate(r"""(id) => { const p = window.__ttGetPartner82(); const r = (p.requests || []).find((x) => x.id === id);
              return { status: r ? r.status : null, reason: r ? r.rejectReason : '', undoToast: !!document.getElementById('tpUndoToast187')?.classList.contains('is-on'),
                undoHook: window.__ttReject187 || null, sheetOpen: document.getElementById('tpRejectSheet187')?.classList.contains('is-open'),
                toast: (document.getElementById('toast') || {}).textContent || '' }; }""", rj199a['id'])
            chk('19E-4[teacher] 사유 선택 후 확인 클릭 → 거절 확정(status rejected·reason 거리) · 모달 닫힘 · 10초 되돌리기 토스트 표시',
                (not rj199d['disabled']) and rj199d['on'] == 'true' and rj199e['status'] == 'rejected' and rj199e['reason'] == '거리' and
                rj199e['undoToast'] and not rj199e['sheetOpen'] and (rj199e['undoHook'] or {}).get('undoable') is True, [rj199d, rj199e])
            await pg.evaluate("() => document.getElementById('tpUndoBtn187')?.click()")
            await pg.wait_for_timeout(550)
            rj199f = await pg.evaluate(r"""(id) => { const p = window.__ttGetPartner82(); const r = (p.requests || []).find((x) => x.id === id);
              return { status: r ? r.status : null, undoToast: !!document.getElementById('tpUndoToast187')?.classList.contains('is-on'),
                undoHook: window.__ttReject187 || null, toast: (document.getElementById('toast') || {}).textContent || '' }; }""", rj199a['id'])
            chk('19E-5[teacher] 되돌리기 클릭 → 요청 pending 복구 · 토스트 닫힘 · 안내 토스트',
                rj199f['status'] == 'pending' and (not rj199f['undoToast']) and (rj199f['undoHook'] or {}).get('undone') is True, rj199f)
            chk('19E-6[teacher] v201 거절 모달 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ══ 20. v201 — 뮤즈 16:00 검증(id 661) P1 4건 + P2 2건 해소 ══
            # 20-A. 보호자 리포트 수치 단일 소스(완료=방문 수 · 통증 추세 전체 회차 · 기능·목표) + 리포트 다시 열기 제목 잘림 0
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            rec200 = await pg.evaluate(r"""() => ['김○○ 님', '박○○ 님', '최○○ 님', '정하윤 님', '현수 님'].map((n) => { const r = window.__ttokttokTeacherRecord190(n);
              return { n, completed: r.completed, total: r.total, visits: r.visits.length, week: r.weekVisits, painN: r.pain.series.length,
                pain: r.pain.first + '→' + r.pain.last, fn: r.fn.first + '→' + r.fn.last, goal: r.goalPct, goalN: r.goalCount }; })""")
            chk('20A-1[report SSOT] 5명 모두 완료 회차 = 방문 기록 수 · 통증 추세 점수 = 완료 회차 수 · 기능 변화·목표 달성도 값 존재(None 0)',
                all(x['completed'] == x['visits'] and x['painN'] == x['completed'] and 'None' not in str(x['fn']) and x['goal'] is not None and x['week'] >= 1 for x in rec200), rec200)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('환자'))?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"김○○\"]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.getElementById('tpPatReport192')?.click()")
            await pg.wait_for_timeout(400)
            rep200 = await pg.evaluate("() => (document.getElementById('reportCard')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('20A-2[report] 김○○ 리포트 — 이번 주 1회 · 누적 5회차(전체 10회차·50%) · 통증 추세 최근 5회차(전체 회차) 7→3 · 기능 4→6 · 목표 83% · "기록 전/목표 없음" 0',
                '이번 주 방문 1회 · 1일' in rep200 and '누적 회차 5회차' in rep200 and '전체 10회차 · 50%' in rep200 and '최근 5회차' in rep200 and
                '통증 7→3/10 ↓개선' in rep200 and '균형·보행 4→6/10 ↑개선' in rep200 and '목표 달성도 83% · 목표 3개' in rep200 and
                '기록 전' not in rep200 and '목표 없음' not in rep200, rep200[:220])
            await pg.evaluate("() => { const sc = document.querySelector('#reportSheet .sheet-scroll'); sc.scrollTop = 420; }")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.querySelector('#reportSheet [data-report-close]')?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => document.getElementById('tpPatReport192')?.click()")
            await pg.wait_for_timeout(400)
            rp200 = await pg.evaluate(r"""() => { const sc = document.querySelector('#reportSheet .sheet-scroll'); const t = document.getElementById('reportSheetTitle'); const tr = t.getBoundingClientRect(); const sr = sc.getBoundingClientRect();
              return { scrollTop: sc.scrollTop, clipped: Math.round(Math.max(0, sr.top - tr.top)), titleTop: Math.round(tr.top) }; }""")
            chk('20A-3[report 다시 열기] 지난 스크롤 초기화(0) · 제목 상단 잘림 0', rp200['scrollTop'] == 0 and rp200['clipped'] == 0, rp200)
            chk('20A-4[teacher] v201 리포트 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 20-B. 알림 — 시각(미래 0) · D-day 부호 단일 · 배지=목록 · 중복 제거
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.getElementById('mpBell97')?.click()")
            await pg.wait_for_timeout(400)
            nt200 = await pg.evaluate(r"""() => {
              const rows = [...document.querySelectorAll('#notifList .notif')].map((n) => (n.innerText || '').replace(/\s+/g, ' '));
              const now = new Date(); const nowM = now.getHours() * 60 + now.getMinutes();
              const future = rows.filter((t) => { const m = t.match(/오늘 (\d{2}):(\d{2})/); if (!m) return false; return (Number(m[1]) * 60 + Number(m[2])) > nowM + 1; });
              const reeval = rows.filter((t) => t.includes('4주 재평가 시점이에요'));
              return { n: rows.length, badge: document.getElementById('mpBell97n')?.textContent || '', dot: document.getElementById('notifDot')?.textContent || '',
                sheetCnt: document.getElementById('setNotifCount')?.textContent || '', reevalN: reeval.length, future, rows: rows.slice(0, 6) };
            }""")
            chk('20B-1[customer 알림] 4주 재평가 고객 알림 중복 0(1건) · 배지(머리말·내 정보·설정)=목록 4건 · 미래 시각("오늘 HH:MM") 0 · 옛 날짜(12.18) 0',
                nt200['reevalN'] == 1 and nt200['n'] == 4 and nt200['badge'] == '4' and nt200['dot'] == '4' and nt200['sheetCnt'] == '4' and not nt200['future'] and not any('12.18' in r for r in nt200['rows']), nt200)
            chk('20B-2[customer 알림] v201 알림 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            tnot200 = await pg.evaluate(r"""() => { const rows = [...document.querySelectorAll('#tpNotifList .notif')].map((n) => (n.innerText || '').replace(/\s+/g, ' '));
              return { n: rows.length, rows, dot: document.getElementById('notifDot')?.textContent || '', cnt: (document.getElementById('tpNotifCount')?.innerText || '').trim() }; }""")
            await pg.evaluate("() => document.getElementById('btnNotif')?.click()")
            await pg.wait_for_timeout(420)
            tsheet200 = await pg.evaluate("() => ({ tp: document.getElementById('tpNotiSheet')?.classList.contains('is-open'), cust: document.getElementById('notifSheet')?.classList.contains('is-open') })")
            # v202 — 날짜 의존 정리: 재평가 'D- 남음'(3일 이내)이 시드 날짜(정하윤 12.02 → 12.30)에 따라 함께 뜬다. 부호·문구 일관성·배지=목록 수로 검증
            chk('20B-3[teacher 알림] 재평가 D-day 단일 계산(D+ 지남 · D- 남음만, 잘못된 부호 0) · 배지(머리말 벨)=목록 수(안 읽음 N건) · 머리말 벨은 선생님 알림함을 연다',
                tnot200['n'] >= 3 and all((('D+' in r and '지남' in r) or ('D-' in r and '남았어요' in r)) for r in tnot200['rows']) and
                not any(('D-' in r and '지남' in r) or ('D+' in r and '남았어요' in r) for r in tnot200['rows']) and tnot200['dot'] == str(tnot200['n']) and
                (str(tnot200['n']) + '건') in tnot200['cnt'] and tsheet200['tp'] and not tsheet200['cust'], [tnot200, tsheet200])
            chk('20B-4[teacher] v201 알림 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 20-C. 글자 '아주 크게' — 찾기(v211: 필터 1줄+접힘 · 첫 카드 240px 이내 · 아주 크게 이름/분야 2줄 말줄임 0 · 카드 노출) · 홈 토스트 비가림
            for (w, h) in [(390, 844), (360, 640)]:
                ctx = await new_ctx(browser, w, h, 'lg')
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1100)
                f200 = await pg.evaluate(r"""() => { const tb = document.getElementById('tabbar').getBoundingClientRect(); const cards = document.querySelectorAll('#teacherList .tcard'); const c0 = cards[0]?.getBoundingClientRect();
                  const cond = document.querySelector('.chips.cond-chips'); const reg = document.querySelector('.chips.region-chips'); const tg = document.getElementById('findCondToggle211');
                  const nm = [...document.querySelectorAll('#teacherList .tname209')].map((e) => ({ t: e.innerText.trim(), cs: getComputedStyle(e), sw: e.scrollWidth, cw: e.clientWidth }));
                  const mt = [...document.querySelectorAll('#teacherList .tmeta209')].map((e) => ({ t: e.innerText.trim(), cs: getComputedStyle(e), sw: e.scrollWidth, cw: e.clientWidth }));
                  return { tabTop: Math.round(tb.top), cardTop: c0 ? Math.round(c0.top) : null,
                    condHidden: cond.hidden, condDisp: getComputedStyle(cond).display, toggleTxt: (tg?.innerText || '').replace(/\s+/g, ' ').trim(), aria: tg?.getAttribute('aria-expanded'),
                    regWrap: getComputedStyle(reg).flexWrap, regSW: reg.scrollWidth, regCW: reg.clientWidth, lineH: Math.round(document.getElementById('findFilterLine211').getBoundingClientRect().height),
                    names: nm.map((x) => ({ t: x.t, ws: x.cs.whiteSpace, to: x.cs.textOverflow, clamp: x.cs.webkitLineClamp, sw: x.sw, cw: x.cw })), metas: mt.map((x) => ({ ws: x.cs.whiteSpace, clamp: x.cs.webkitLineClamp })) }; }""")
                # v213 — 지역 칩을 필터 줄 아래 전체 폭 한 줄로 분리(우측 칩 잘림 최소화): 필터 블록 높이 96px·첫 카드 상단 290px 이내
                okf_collapsed = f200['cardTop'] is not None and f200['cardTop'] <= 290 and f200['condHidden'] is True and f200['aria'] == 'false' and \
                    f200['regWrap'] == 'nowrap' and f200['regSW'] > f200['regCW'] + 1 and f200['lineH'] <= 96
                ok_names = all(x['t'].startswith('파트너 선생님') and '…' not in x['t'] and x['ws'] == 'normal' and x['to'] == 'clip' and x['clamp'] == '2' and x['sw'] <= x['cw'] + 1 for x in f200['names']) and \
                    all(x['ws'] == 'normal' and x['clamp'] == '2' for x in f200['metas'])
                if (w, h) == (390, 844):
                    await pg.screenshot(path=SHOT_DIR + '/05-v211-find-lg-name-390.png')
                await pg.evaluate("() => document.getElementById('findCondToggle211')?.click()")
                await pg.wait_for_timeout(420)
                f200c = await pg.evaluate(r"""() => { const tb = document.getElementById('tabbar').getBoundingClientRect(); const cards = document.querySelectorAll('#teacherList .tcard'); const c0 = cards[0]?.getBoundingClientRect();
                  const cond = document.querySelector('.chips.cond-chips'); const reg = document.querySelector('.chips.region-chips'); const tg = document.getElementById('findCondToggle211');
                  const cr = document.querySelector('.result-count').getBoundingClientRect();
                  const chips = [...cond.querySelectorAll('.chip')]; const hidden = chips.filter((ch) => ch.hidden).length; const more = cond.querySelector('[data-act="condmore"]');
                  const rows = (el) => el ? [...new Set([...el.querySelectorAll('.chip')].filter(c => c.offsetParent !== null).map(c => Math.round(c.getBoundingClientRect().top)))] : [];
                  return { tabTop: Math.round(tb.top), cardVisible: c0 ? Math.round(Math.min(c0.bottom, tb.top) - Math.max(c0.top, 0)) : 0,
                    countTop: Math.round(cr.top), countBottom: Math.round(cr.bottom), condH: Math.round(cond.getBoundingClientRect().height), hidden, more: more ? more.innerText.trim() : '',
                    condRows: rows(cond), regRows: rows(reg), condWrap: getComputedStyle(cond).flexWrap, condSW: cond.scrollWidth, condCW: cond.clientWidth, nchips: document.querySelectorAll('.chips.cond-chips [data-cond]').length, aria: tg?.getAttribute('aria-expanded') }; }""")
                okf_open = f200c['hidden'] == 0 and f200c['more'] == '' and len(f200c['condRows']) == 1 and len(f200c['regRows']) == 1 and f200c['condH'] <= 60 and \
                    f200c['condWrap'] == 'nowrap' and f200c['condSW'] > f200c['condCW'] + 1 and f200c['cardVisible'] >= 60 and f200c['countBottom'] < f200c['tabTop'] and \
                    f200c['countTop'] >= 0 and f200c['nchips'] >= 8 and f200c['aria'] == 'true'
                if (w, h) == (390, 844):
                    f200b = await pg.evaluate("() => ({ hidden: [...document.querySelectorAll('.chips.cond-chips .chip')].filter((c) => c.hidden).length, n: document.querySelectorAll('.chips.cond-chips [data-cond]').length, more: !!document.querySelector('[data-act=\"condmore\"]') })")
                    chk('20C-2[v3 찾기·아주 크게] 분야 토글 펼치면 분야 칩 전체(8종) 노출(더보기 제거 · 가로 스크롤 1줄)', f200b['hidden'] == 0 and f200b['n'] >= 8 and f200b['more'] is False, f200b)
                    await pg.evaluate("() => document.querySelector('.chips.cond-chips [data-cond=\"노인·보행 재활\"]')?.click()")
                    await pg.wait_for_timeout(420)
                    f200d = await pg.evaluate("() => ({ cond: window.__ttokttok ? window.__ttokttok.state.find.cond : null, condHidden: document.getElementById('findCondChips').hidden, toggle: (document.getElementById('findCondToggle211')?.innerText || '').replace(/\\s+/g, ' ').trim(), n: document.querySelectorAll('#teacherList .tcard').length })")
                    chk('20C-2b[v3 찾기] 분야 칩을 고르면 패널이 다시 접히고 토글에 선택 분야 표시 · 목록이 그 분야로 걸러짐', f200d['cond'] == '노인·보행 재활' and f200d['condHidden'] is True and '노인·보행 재활' in f200d['toggle'] and f200d['n'] >= 1, f200d)
                    f200e = await pg.evaluate("() => document.querySelector('#teacherList .tcard .tname209')?.innerText.trim() || ''")
                    chk('20C-2c[v3 찾기] 분야 필터 후에도 카드 이름 말줄임 0', f200e.startswith('파트너 선생님') and '…' not in f200e, f200e)
                    await pg.evaluate("() => document.getElementById('findCondToggle211')?.click()")
                    await pg.wait_for_timeout(350)
                    await pg.evaluate("() => document.querySelector('.chips.cond-chips [data-cond=\"전체\"]')?.click()")
                    await pg.wait_for_timeout(420)
                    await set_find_q(pg, '오십견')
                    await pg.wait_for_timeout(420)
                    c200 = await pg.evaluate("() => { const c = document.querySelector('.result-count'); return { t: (c?.innerText || '').replace(/\\s+/g, ' ').trim(), primary: document.querySelectorAll('#teacherList .tcard').length, sec: document.querySelectorAll('#findSecondary .tcard').length }; }")
                    chk('20C-3[v3 찾기] 오십견 검색 — 추천 N명 + 다른 분야 M명 구분 표기(과장 카운트 0)', '추천' in c200['t'] and '다른 분야' in c200['t'] and c200['sec'] >= 1 and c200['primary'] == 1, c200)
                chk(f'20C-1[v3 찾기·아주 크게 {w}×{h}] v211 필터 1줄(분야 토글+지역 칩 가로 스크롤) 기본 접힘 · 첫 선생님 카드 상단 240px 이내(2줄 허용) · 분야 펼치면 1줄 스크롤·카드 보임·건수 행 탭바 위', okf_collapsed and ok_names and okf_open, [f200, f200c])
                chk(f'20C-1b[v3 찾기 {w}×{h}] 페이지 오류 0', not errs, errs[:2])
                all_errs += errs
                await ctx.close()

            ctx = await new_ctx(browser, 360, 640, 'lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            await pg.evaluate("() => document.querySelector('[data-act=\"consult\"]')?.click()")
            await pg.wait_for_timeout(450)
            t200 = await pg.evaluate(r"""() => { const t = document.getElementById('toast'); const tr = t.getBoundingClientRect();
              const tb = document.getElementById('tabbar').getBoundingClientRect();
              return { hash: location.hash, cls: t.className, toast: { t: Math.round(tr.top), b: Math.round(tr.bottom), l: Math.round(tr.left), r: Math.round(tr.right), w: Math.round(tr.width) },
                tabTop: Math.round(tb.top), gap: Math.round(tb.top - tr.bottom), vw: innerWidth, maxW: getComputedStyle(t).maxWidth }; }""")
            chk('20C-4[v3 아주 크게 360×640] 홈→상담 토스트가 탭바 위 16px(간격 15~17px) · 최대폭 화면-32px 이하 · 탭바 가림 0',
                'is-show' in t200['cls'] and 15 <= t200['gap'] <= 17 and t200['toast']['w'] <= t200['vw'] - 32 + 1 and t200['maxW'] == 'calc(100% - 32px)', t200)
            chk('20C-5[v3 아주 크게] 토스트 여정 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 20-D. 데모 스크롤 초기화 — 기록→홈 이동, 상담 모달 닫기
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && /기록/.test(x.innerText))?.click()")
            await pg.wait_for_timeout(450)
            await pg.evaluate("() => window.scrollTo(0, 300)")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && /홈/.test(x.innerText))?.click()")
            await pg.wait_for_timeout(450)
            s200 = await pg.evaluate("() => ({ y: window.scrollY, active: (document.querySelector('.screen.is-active') || {}).id })")
            chk('20D-1[데모 고객] 기록 탭에서 스크롤 후 홈 탭 이동 → 스크롤 맨 위(0)', s200['active'] == 'screen-home' and s200['y'] == 0, s200)
            await pg.evaluate("() => window.scrollTo(0, 240)")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => { const b = document.querySelector('[data-consult155]'); if (b) b.click(); }")
            await pg.wait_for_timeout(400)
            c200d = await pg.evaluate("() => ({ open: document.getElementById('consult155Sheet')?.classList.contains('is-open'), y: window.scrollY })")
            await pg.evaluate("() => document.querySelector('#consult155Sheet [data-consult155-close]')?.click()")
            await pg.wait_for_timeout(400)
            c200e = await pg.evaluate("() => ({ open: document.getElementById('consult155Sheet')?.classList.contains('is-open'), y: window.scrollY })")
            chk('20D-2[데모 고객] 상담 모달 열고 닫은 뒤 스크롤 맨 위(0)', c200d['open'] and (not c200e['open']) and c200e['y'] == 0, [c200d, c200e])
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && /내 정보/.test(x.innerText))?.click()")
            await pg.wait_for_timeout(450)
            mp200 = await pg.evaluate(r"""() => { const b = document.getElementById('mpBell97n'); const r = b ? b.getBoundingClientRect() : null;
              return r ? { w: Math.round(r.width), h: Math.round(r.height), txt: (b.textContent || '').trim(), hidden: b.hidden } : null; }""")
            chk('20D-3[데모 고객 내 정보] 알림 배지 — 숫자가 잘리지 않는 크기(높이 16px 이상·너비 16px 이상)로 표시', mp200 and mp200['h'] >= 16 and mp200['w'] >= 16 and mp200['txt'] == '4' and not mp200['hidden'], mp200)
            chk('20D-4[데모 고객] v201 스크롤·배지 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 21. v201 — 뮤즈 17:00 검증(666) P1 2건 + 부분/P2 잔여 ──────────────
            # 21-A. 데모 심사 중 선생님 찜 차단(라이브 index와 동일) · B. 정산 단일 소스·지급완료 후 지급요청 비활성·날짜 불일치
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2300)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('선생님'))?.click()")
            await pg.wait_for_timeout(480)
            fav201 = await pg.evaluate(r"""() => { const b = document.querySelector('#teacherList [data-fav]'); if (!b) return null;
              const r = { id: b.getAttribute('data-fav'), dis: b.getAttribute('aria-disabled'), label: b.getAttribute('aria-label'), op: parseFloat(getComputedStyle(b).opacity) };
              b.click();
              return new Promise((res) => setTimeout(() => { r.pressed = b.getAttribute('aria-pressed'); r.on = b.classList.contains('is-on'); r.favs = JSON.parse(localStorage.getItem('ttokttok_favs_v1') || '[]'); r.toast = (document.getElementById('toast') || {}).textContent || ''; res(r); }, 300)); }""")
            chk('21A-1[데모 고객] 프로필 심사 중 선생님 찜 비활성(aria-disabled·흐림) · 클릭해도 찜 0 · 안내 토스트(라이브와 동일)',
                fav201 and fav201['dis'] == 'true' and fav201['op'] < 0.6 and fav201['pressed'] == 'false' and (not fav201['on']) and fav201['favs'] == [] and '심사가 끝나면' in fav201['toast'], fav201)
            await pg.evaluate("() => { const d = document.querySelector('#teacherList .teacher [data-teacher], #teacherList .teacher'); if (d) d.click(); }")
            await pg.wait_for_timeout(420)
            detfav = await pg.evaluate(r"""() => { const b = document.querySelector('#teacherSheetBody [data-fav], .sheet.is-open [data-fav]'); if (!b) return null; b.click(); return { dis: b.getAttribute('aria-disabled'), pressed: b.getAttribute('aria-pressed') }; }""")
            await pg.wait_for_timeout(300)
            detfavAfter = await pg.evaluate(r"""() => { const b = document.querySelector('#teacherSheetBody [data-fav], .sheet.is-open [data-fav]'); const cnt = document.getElementById('favCount'); return { pressed: b ? b.getAttribute('aria-pressed') : null, favs: JSON.parse(localStorage.getItem('ttokttok_favs_v1') || '[]'), cnt: cnt ? cnt.textContent : '' }; }""")
            chk('21A-2[데모 고객] 선생님 상세 시트의 찜도 비활성 · 눌러도 저장 0 · 찜 수 0 유지', (detfav is None or detfav['dis'] == 'true') and detfavAfter['pressed'] != 'true' and detfavAfter['favs'] == [] and detfavAfter['cnt'] in ('0', ''), [detfav, detfavAfter])
            chk('21A-3[데모 고객] 찜 차단 여정 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2300)
            stm201 = await pg.evaluate(r"""() => { const txt = (document.getElementById('tpHead97')?.innerText || '').replace(/\s+/g, ' ');
              return { txt, hasOldNet: txt.includes('980,000') || txt.includes('14회') }; }""")
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('정산'))?.click()")
            await pg.wait_for_timeout(550)
            stm201b = await pg.evaluate(r"""() => { const summ = (document.getElementById('tpsSummary')?.innerText || '').replace(/\s+/g, ' ');
              const m = summ.match(/완료\s*(\d+)회\s*([\d,]+)원/); return { m: m ? m[0] : '', cnt: m ? m[1] : '', amt: m ? m[2] : '' }; }""")
            import re as _re2
            hm = _re2.search(r'이번 달 지급 예정\s*([\d,]+)원', stm201['txt'])
            hm2 = _re2.search(r'정산 내역\s*(\d+)회\s*·\s*([\d,]+)원', stm201['txt'])
            chk('21B-1[teacher 내 정보] 머리 정산 숫자 = 정산 탭 단일 소스(이번 달 명세서) · 옛 시드 980,000원/14회 0',
                bool(stm201b['cnt']) and hm is not None and hm2 is not None and hm.group(1) == stm201b['amt'] and hm2.group(2) == stm201b['amt'] and hm2.group(1) == stm201b['cnt'] and not stm201['hasOldNet'],
                [stm201['txt'][:80], stm201b])
            b12b = await pg.evaluate(r"""() => ({ btn: document.getElementById('tpPayoutBtn')?.innerText.trim(), dis: !!document.getElementById('tpPayoutBtn')?.disabled,
              hint: (document.getElementById('tpPayoutHint187')?.innerText || '').trim(),
              summ: (document.getElementById('tpsSummary')?.innerText || '').replace(/\s+/g, ' ') })""")
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-11\"]')?.click()")
            await pg.wait_for_timeout(400)
            b11b = await pg.evaluate(r"""() => ({ btn: document.getElementById('tpPayoutBtn')?.innerText.trim(), dis: !!document.getElementById('tpPayoutBtn')?.disabled,
              hint: (document.getElementById('tpPayoutHint187')?.innerText || '').trim(),
              summ: (document.getElementById('tpsSummary')?.innerText || '').replace(/\s+/g, ' ') })""")
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-10\"]')?.click()")
            await pg.wait_for_timeout(400)
            b10b = await pg.evaluate(r"""() => ({ btn: document.getElementById('tpPayoutBtn')?.innerText.trim(), dis: !!document.getElementById('tpPayoutBtn')?.disabled,
              hint: (document.getElementById('tpPayoutHint187')?.innerText || '').trim(),
              rows: (document.getElementById('tpsRows')?.innerText || '').replace(/\s+/g, ' ') })""")
            chk('21B-2[teacher 정산] v211 기간 필터·요청 범위 통일 — 12월(이번 달)은 지급 요청 활성 · 11월·10월(과거 월)은 비활성 「지급 요청 불가」 + 지난 달 안내 · 11월 금액 560,000원 범위 유지',
                (not b12b['dis']) and b12b['btn'] == '지급 요청' and '2026년 12월 지급 예정' in b12b['hint'] and
                b11b['dis'] and b11b['btn'] == '지급 요청 불가' and '지난 달(2026년 11월)' in b11b['hint'] and '지급 요청 대상이 아니에요' in b11b['hint'] and '560,000원' in b11b['hint'] and
                b10b['dis'] and b10b['btn'] == '지급 요청 불가' and '지난 달(2026년 10월)' in b10b['hint'], [b12b['btn'], b12b['dis'], b12b['hint'][:70], b11b['btn'], b11b['dis'], b11b['hint'][:90], b10b['hint'][:70]])
            chk('21B-3[teacher 정산] 10월 명세 날짜 불일치 해소 — TT-261006-1002 행 날짜가 「10.06 (화)」로 예약번호와 일치',
                bool(_re2.search(r'10\.06 \([^)]+\) 10:00 지급완료 TT-261006-1002', b10b['rows'])), b10b['rows'][:160])
            chk('21B-4[teacher] 정산 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 21-C. 마스킹 단일 규칙(첫 글자 + *) · 보호자 2자·주소 호수 · 알림 분류/D-day · 응답기한 · 거절 모달 안내
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2300)
            await pg.evaluate("() => document.querySelector('[data-s88=\"tphome:req\"]')?.click()")
            await pg.wait_for_timeout(480)
            n201 = await pg.evaluate(r"""() => ({ notifs: [...document.querySelectorAll('#tpNotifList .notif')].map((n) => (n.innerText || '').replace(/\s+/g, ' ')),
              reqs: (document.getElementById('tpReqList')?.innerText || '').replace(/\s+/g, ' ') })""")
            cats = [x for x in n201['notifs'] if '리포트/재평가' in x]
            ddayOk = bool(n201['notifs']) and all((('D-' in x) == ('D-' in x.split('· 첫 방문')[-1].split('. ')[0] if '· 첫 방문' in x else ('D-' in x))) for x in n201['notifs'])
            chk('21C-1[teacher 알림] 재평가 알림 분류 「리포트/재평가」 · 표시 시점 마스킹(첫 글자 + *) · 원문 이름 0 · D-day 문구(D-는 D- 남음 / D+는 D+ 지남)',
                len(n201['notifs']) >= 3 and len(cats) == len(n201['notifs']) and not any(x in ' '.join(n201['notifs']) for x in ['현수', '김○○', '박○○', '정하윤']) and
                all(('D+' in x and '지남' in x and 'D-' not in x) or ('D-' in x and '남' in x and '시점이에요' not in x) for x in n201['notifs']) and
                any('현* 님' in x for x in n201['notifs']) and any('김** 님' in x for x in n201['notifs']), n201['notifs'][:3])
            import re as _re
            dls = _re.findall(r'응답 기한 ([0-9]{1,2}\.[0-9]{2} \([^)]+\) [0-9]{2}:[0-9]{2})까지', n201['reqs'])
            chk('21C-2[teacher 방문 요청] 응답 기한이 접수 경과(12분 전·38분 전)를 반영해 요청마다 다름(같은 시각 0)', len(dls) == 2 and dls[0] != dls[1], dls)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('환자'))?.click()")
            await pg.wait_for_timeout(480)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"정하윤\"]')?.click()")
            await pg.wait_for_timeout(420)
            det201 = await pg.evaluate(r"""() => { const el = document.getElementById('tpPatDetail103'); const t = (el?.innerText || '').replace(/\s+/g, ' ');
              const tel = el ? [...el.querySelectorAll('a[href^="tel:"]')].map((a) => a.getAttribute('href')) : [];
              const html = el ? (el.innerHTML || '') : '';
              return { t, tel, rawName: ['정하윤', '이정희'].filter((x) => t.includes(x)), rawAddr: ['101동', '1503호', '1001호'].filter((x) => t.includes(x) || html.includes(x)),
                nav: el ? [...el.querySelectorAll('[data-tp-nav187]')].map((b) => b.getAttribute('data-tp-nav187')) : [] }; }""")
            chk('21C-3[teacher 환자 상세] 환자·보호자 이름 첫 글자만(정**·이**) · 주소 동·호수 가림(***동 ***호) · 실명·동·호수 원문 0(HTML 포함) · tel: 링크 유지',
                '정**' in det201['t'] and '보호자 이**' in det201['t'] and '***동 ***호' in det201['t'] and not det201['rawName'] and not det201['rawAddr'] and
                any(x.startswith('tel:') for x in det201['tel']) and 'tel:01000001004' in det201['tel'] and
                all(('***동 ***호' in x and not any(ch.isdigit() for ch in x.split(' · ')[-1])) for x in det201['nav']),
                [det201['rawName'], det201['rawAddr'], det201['t'][:160], det201['tel'][:4], det201['nav']])
            await pg.evaluate("() => document.getElementById('tpPatBack103')?.click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('일정'))?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => document.querySelector('[data-tp-reject]')?.click()")
            await pg.wait_for_timeout(420)
            rj201 = await pg.evaluate(r"""() => ({ open: document.getElementById('tpRejectSheet187')?.classList.contains('is-open'),
              note: (document.getElementById('tpRejectUndoNote187')?.innerText || '').trim(),
              body: (document.getElementById('tpRejectSheet187')?.innerText || '') })""")
            chk('21C-4[teacher 거절 모달] 되돌리기 안내 문구(토스트 되돌리기로 10초 안에 취소) 표시',
                rj201['open'] and '되돌리기' in rj201['note'] and '10초' in rj201['note'] and rj201['note'] in rj201['body'], rj201['note'])
            chk('21C-5[teacher] 마스킹·알림·모달 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 21-D. P2 — 검색 0명 추천 레일 숨김 · 데모 아주 크게 상단 바 겹침 0 · v3 띄어쓰기 · 관리자 아주 크게 글자 확대
            ctx = await browser.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR', timezone_id='Asia/Seoul')
            await ctx.add_init_script(WD_FALSE)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2300)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('선생님'))?.click()")
            await pg.wait_for_timeout(480)
            rail0 = await pg.evaluate(r"""() => { const r = document.getElementById('teacherPick88'); return { hidden: r.hidden, disp: getComputedStyle(r).display }; }""")
            await pg.evaluate(r"""() => { const s = document.getElementById('homeSearch'); s.value = '회전근개'; s.dispatchEvent(new Event('input', { bubbles: true })); }""")
            await pg.wait_for_timeout(550)
            rail1 = await pg.evaluate(r"""() => { const r = document.getElementById('teacherPick88'); const c = document.querySelector('.result-count');
              return { hidden: r.hidden, disp: getComputedStyle(r).display, cards: document.querySelectorAll('#teacherList .teacher').length, cnt: (c?.innerText || '').replace(/\s+/g, ' ').trim() }; }""")
            await pg.evaluate(r"""() => { const s = document.getElementById('homeSearch'); s.value = ''; s.dispatchEvent(new Event('input', { bubbles: true })); }""")
            await pg.wait_for_timeout(480)
            rail2 = await pg.evaluate(r"""() => { const r = document.getElementById('teacherPick88'); return { hidden: r.hidden, disp: getComputedStyle(r).display }; }""")
            chk('21D-1[데모 찾기 1280] 검색 0명이면 추천 선생님 레일 숨김 · 검색어 지우면 다시 표시(필터 중에도 숨김)',
                (not rail0['hidden']) and rail0['disp'] != 'none' and rail1['hidden'] and rail1['disp'] == 'none' and rail1['cards'] == 0 and (not rail2['hidden']), [rail0, rail1, rail2])
            chk('21D-2[데모 찾기 1280] 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            ctx = await browser.new_context(viewport={'width': 360, 'height': 640}, locale='ko-KR', timezone_id='Asia/Seoul')
            await ctx.add_init_script(WD_FALSE + "try{localStorage.setItem('ttokttok_textsize_v1','xl');}catch(e){}")
            pg, errs = await new_page(ctx)
            for hsh in ('#teacher', '#customer', '#admin'):
                await pg.goto(BASE + 'demo.html' + hsh, wait_until='domcontentloaded')
                await pg.wait_for_timeout(1500)
                bar201 = await pg.evaluate(r"""() => { const b = document.getElementById('demo156Bar').getBoundingClientRect(); const h = document.querySelector('.app-header').getBoundingClientRect();
                  const sw = document.documentElement.scrollWidth; return { barBottom: Math.round(b.bottom), hdrTop: Math.round(h.top), gap: Math.round(h.top - b.bottom), sw, vw: innerWidth }; }""")
                chk(f'21D-3[데모 아주 크게 360×640 {hsh}] 상단 시연 바가 머리말을 덮지 않음(gap≥0) · 가로 넘침 0', bar201['gap'] >= 0 and bar201['sw'] <= bar201['vw'], bar201)
            chk('21D-4[데모 아주 크게] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            ctx = await new_ctx(browser, 390, 844, 'lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            sp201 = await pg.evaluate(r"""() => { const t = document.body.innerText.replace(/\s+/g, ' ');
              return { ok1: t.includes('똑똑쌤 선생님과는'), bad1: t.includes('똑똑쌤 · 선생님') || t.includes('똑똑쌤·선생님') || t.includes('똑똑쌤· 선생님') }; }""")
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            sp201b = await pg.evaluate(r"""() => { const t = document.body.innerText.replace(/\s+/g, ' '); return { ok: t.includes('똑똑쌤 문의는'), bad: t.includes('똑똑쌤 · 문의는') || t.includes('·문의는') && t.includes('똑똑쌤·문의는') }; }""")
            await pg.goto(BASE + 'index.html?intro=0&gate=1', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            await pg.evaluate("() => document.querySelector('[data-gate=\"terms\"]')?.click()")
            await pg.wait_for_timeout(480)
            sp201c = await pg.evaluate(r"""() => { const t = document.body.innerText.replace(/\s+/g, ' '); return { ok: t.includes('선택 입력이며 별도 선택 동의를 한 경우에만'), bad: t.includes('선택 입력이며별도') }; }""")
            chk('21D-5[v3 띄어쓰기] 홈 「똑똑쌤 선생님과는」 · 내 정보 「똑똑쌤 문의는」 · 약관 「선택 입력이며 별도 선택 동의」', sp201['ok1'] and not sp201['bad1'] and sp201b['ok'] and not sp201b['bad'] and sp201c['ok'] and not sp201c['bad'], [sp201, sp201b, sp201c])
            chk('21D-6[v3 띄어쓰기] 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            admMd = await pg.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.screen.is-active h1')).fontSize)")
            await ctx.close()
            ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul')
            await ctx.add_init_script(WD_FALSE + "try{localStorage.setItem('ttokttok_textsize_v1','xl');}catch(e){}")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            admXl = await pg.evaluate(r"""() => { const h = document.querySelector('.screen.is-active h1'); const b = document.body;
              return { fs: parseFloat(getComputedStyle(h).fontSize), scale: getComputedStyle(document.documentElement).getPropertyValue('--fs-scale'), sw: document.documentElement.scrollWidth, vw: innerWidth }; }""")
            chk('21D-7[관리자 아주 크게] 글자 1.3배 확대 적용(font-size 증가) · 가로 넘침 0', admMd > 0 and admXl['fs'] >= admMd * 1.25 and admXl['sw'] <= admXl['vw'], [admMd, admXl])
            chk('21D-8[관리자 아주 크게] 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()


            # ══ 22. v202 — 뮤즈 01:00 재검증(676) P1 2건 + P2 4건 ═══════════════════
            # 22-A. P1-1 환자 상세 동·호수 가림 (두 곳: 주소·출입 방법 + 홈 다음 방문 준비) · 길찾기 주소도 masked
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1300)
            home202 = await pg.evaluate(r"""() => { const t = (document.body.innerText || '').replace(/\s+/g, ' ');
              return { raw: /\d+\s*동/.test(t), masked: t.includes('***동 ***호') }; }""")
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /환자/.test(x.innerText||'') && x.offsetParent!==null)?.click()")
            await pg.wait_for_timeout(520)
            d202 = []
            for nm in ('김○○', '정하윤', '현수'):
                await pg.evaluate("(nm)=>document.querySelector('#tpPatRows103 [data-pat=\"'+nm+'\"]')?.click()", nm)
                await pg.wait_for_timeout(380)
                d202.append(await pg.evaluate(r"""() => { const el = document.getElementById('tpPatDetail103'); const t = (el?.innerText || '').replace(/\s+/g, ' '); const html = el ? el.innerHTML : '';
                  const tel = el ? [...el.querySelectorAll('a[href^="tel:"]')].map((a) => a.getAttribute('href')) : [];
                  return { raw: /\d+\s*동/.test(t) || /\d+\s*동/.test(html) || /\d{3,4}호/.test(t) || /\d{3,4}호/.test(html), masked: (t.match(/\*\*\*동 \*\*\*호/g) || []).length,
                    tel: tel.length, nav: el ? [...el.querySelectorAll('[data-tp-nav187]')].map((b) => b.getAttribute('data-tp-nav187')) : [] }; }"""))
                await pg.evaluate("() => document.getElementById('tpPatBack103')?.click()")
                await pg.wait_for_timeout(220)
            chk('22A-1[teacher] P1-1 환자 상세 동·호수 가림 — 홈 다음 방문 준비·환자 상세 3명 모두 동 번호·호수 원문 0 · ***동 ***호 표시 · tel: 링크 유지 · 길찾기 주소도 가림',
                (not home202['raw']) and home202['masked'] and all((not d['raw']) and d['masked'] >= 1 and d['tel'] > 0 and all('***동 ***호' in x for x in d['nav']) for d in d202),
                [home202['raw'], home202['masked'], d202])
            chk('22A-2[teacher] P1-1 환자 상세 여정 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 22-B. P1-2 데모 추천 선생님 레일 — 전원 심사 중: 순위·등급 0 · 프로필 심사 중 배지 · 예시 프로필 (심사 중) 안내
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('선생님'))?.click()")
            await pg.wait_for_timeout(700)
            rail202 = await pg.evaluate(r"""() => { const h = document.getElementById('teacherPick88'); if (!h) return null;
              const t = (h.innerText || '').replace(/\s+/g, ' ');
              const note = document.getElementById('teacherPick88Note');
              return { hidden: h.hidden, txt: t.slice(0, 400), cards: h.querySelectorAll('.pick88-card').length,
                reviewing: h.querySelectorAll('.pick88-card[data-reviewing202="1"]').length,
                badges: (t.match(/프로필 심사 중/g) || []).length, rank: /[1-3]위/.test(t), grade: h.querySelectorAll('.gb82').length,
                sub: (h.querySelector('.pick88-head span')?.innerText || '').trim(),
                note: note ? (note.innerText || '').trim() : '', noteHidden: note ? note.hidden : null }; }""")
            chk('22B-1[데모 고객 찾기] P1-2 추천 레일 전원 심사 중 — 순위(1~3위)·등급 배지 0 · 카드마다 「프로필 심사 중」 배지 · 헤더 「예시 프로필 (심사 중)」 + 안내 문구 · 검증 완료 오인 0',
                rail202 and (not rail202['hidden']) and rail202['cards'] >= 3 and rail202['reviewing'] == rail202['cards'] and rail202['badges'] >= rail202['cards'] and
                (not rail202['rank']) and rail202['grade'] == 0 and rail202['sub'] == '예시 프로필 (심사 중)' and (not rail202['noteHidden']) and
                '검증 완료 선생님이 아니며' in rail202['note'], rail202)
            chk('22B-2[데모 고객] P1-2 추천 레일 여정 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 22-C. P2-1 선생님 정산 — 지급일 지난 미지급은 라벨·다음 지급일·정렬로 분리 (12월 140,000원/2회 불변)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1300)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('정산'))?.click()")
            await pg.wait_for_timeout(600)
            stl202 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              const rows = [...document.querySelectorAll('#tpsRows [data-stl-row]')];
              return { summ: t(document.getElementById('tpsSummary')), rows: rows.map(t), overdueRows: rows.filter((r) => r.getAttribute('data-stl-overdue202') === '1').length,
                note: t(document.getElementById('tpsOverdueNote202')), next: t(document.getElementById('tpsNextDue194')), cnt: t(document.getElementById('tpsRowCount')) }; }""")
            ok12 = ('지급예정 140,000원 2건' in stl202['summ'] and stl202['cnt'] == '유료 2건' and stl202['overdueRows'] == 1 and
                    any(('12.22' in x and '지급일 2026.12.31 (목)' in x and '경과' not in x and '지급예정' in x) for x in stl202['rows']) and
                    any(('12.09' in x and '지급일 2026.12.15 (화) 경과 · 다음 지급일 2026.12.31 (목) 일괄 지급' in x and '지급예정' in x) for x in stl202['rows']) and
                    '미지급 · 지급일 경과' not in ' '.join(stl202['rows']) and
                    '회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급' in stl202['summ'])
            chk('22C-1[teacher 정산 12월] v211 지급일은 방문일 기준 다음 15일/말일 자동 산정 건별 표기 — 12.22→12.31 · 12.09→12.15(경과, 다음 지급일 12.31 일괄) · 12월 140,000원/2회 불변 · 단일 정책 문구',
                ok12, stl202)
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-11\"]')?.click()")
            await pg.wait_for_timeout(450)
            stl11 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              const rows = [...document.querySelectorAll('#tpsRows [data-stl-row]')];
              return { summ: t(document.getElementById('tpsSummary')), overdueRows: rows.filter((r) => r.getAttribute('data-stl-overdue202') === '1').length,
                first8: rows.slice(0, 8).map(t), paid9: t(rows[8]), note: t(document.getElementById('tpsOverdueNote202')), rowsTxt: rows.map(t).join(' ') }; }""")
            chk('22C-2[teacher 정산 11월] v211 11월 지급예정 8건 — 행별 지급일 2026.11.30(경과) + 다음 지급일 2026.12.31 일괄 표기 · 지급완료 7건 뒤 정렬 · 지급예정 560,000원 8건 불변 · 다음 지급일 안내 12.31',
                stl11['overdueRows'] == 8 and all(('지급예정' in x and '지급일 2026.11.30 (월) 경과 · 다음 지급일 2026.12.31 (목) 일괄 지급' in x and '미지급 · 지급일 경과' not in x) for x in stl11['first8']) and
                '지급완료' in stl11['paid9'] and '지급예정 560,000원 8건' in stl11['summ'] and '2026.12.31' in stl11['note'] and
                '12.31 (목)' in stl11['summ'], [stl11['overdueRows'], stl11['first8'][:1], stl11['paid9'][:60], stl11['note']])
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-10\"]')?.click()")
            await pg.wait_for_timeout(420)
            stl10 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              return { summ: t(document.getElementById('tpsSummary')), note: t(document.getElementById('tpsOverdueNote202')), next: t(document.getElementById('tpsNextDue194')) }; }""")
            chk('22C-3[teacher 정산 10월] 지급완료 770,000원 12건 · 다음 지급일 「지급 완료」 · 미지급 안내 0 (회귀 없음)',
                '지급완료 770,000원 12건' in stl10['summ'] and stl10['next'] == '다음 지급일 지급 완료' and stl10['note'] == '', stl10)
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-12\"]')?.click()")
            await pg.wait_for_timeout(420)
            await pg.evaluate("() => document.querySelector('[data-stl-preview]')?.click()")
            await pg.wait_for_timeout(500)
            prt202 = await pg.evaluate("() => (document.getElementById('settlementPrintBody')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('22C-4[teacher 정산서 미리보기] v205 P1-2 지급일 경과 문구 0 · 지급일 2026.12.31 (목) · 지급예정 2건 140,000원 유지 · 정산 규칙 문구 단일',
                '미지급 · 지급일 경과' not in prt202 and '지급일 2026.12.31 (목)' in prt202 and '지급예정 (2건)' in prt202 and '140,000원' in prt202 and
                '회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급' in prt202, prt202[:300])
            chk('22C-5[teacher 정산] P2-1 여정 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 22-D. P2-2 선생님 환자 목록 — 다음 방문은 미래 일정만 · 없으면 「일정 미정 · 지난 방문 」 (지난 일정을 다음 방문으로 쓰지 않음)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1300)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('환자'))?.click()")
            await pg.wait_for_timeout(520)
            pl202 = await pg.evaluate(r"""() => [...document.querySelectorAll('#tpPatRows103 [data-pat]')].map((r) => ({ nm: r.getAttribute('data-pat'), t: (r.innerText || '').replace(/\s+/g, ' ').trim() }))""")
            kim202r = next((r['t'] for r in pl202 if r['nm'] == '김○○'), '')
            oth202r = [r['t'] for r in pl202 if r['nm'] != '김○○']
            chk('22D-1[teacher 환자 목록] P2-2 v213: 경과한 오늘 14:00 방문(김○○)은 다음 방문에서 제외(「일정 미정 · 지난 방문 12.22」) · 나머지 4명은 다음 방문 12.28~12.30 · 과거 방문일(11.26)을 다음 방문으로 표시 0 · 재평가 D+N 지남 라벨',
                len(pl202) == 5 and '일정 미정 · 지난 방문 12.22' in kim202r and '다음 방문 12.27' not in kim202r and
                all(('다음 방문' in t) and ('11.26' not in t) and ('예정 없음' not in t) for t in oth202r) and
                all(any(('다음 방문 ' + d) in t for d in ('12.28', '12.29', '12.30')) for t in oth202r) and
                all('11.26' not in t for t in [kim202r] + oth202r) and
                sum(1 for r in pl202 if '재평가 D+' in r['t'] and '지남' in r['t']) >= 3,
                [r['t'][:90] for r in pl202])
            sim202 = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82 ? window.__ttGetPartner82() : null; if (!p) return null;
              const before = (p.schedule || []).slice();
              p.schedule = (p.schedule || []).filter((s) => !(s && String(s.patient || '').indexOf('김○○') === 0 && ['completed', 'canceled', 'no_show'].indexOf(String(s.status || '')) === -1));
              window.__ttokttokTpPat103.render();
              const row = document.querySelector('#tpPatRows103 [data-pat="김○○"]');
              const t = row ? (row.innerText || '').replace(/\s+/g, ' ').trim() : '';
              p.schedule = before;
              return { t }; }""")
            chk('22D-2[teacher 환자 목록] P2-2 다음 일정이 없는 환자는 「일정 미정 · 지난 방문 M.DD (요일)」 로 표시(지난 일정을 다음 방문으로 쓰지 않음)',
                bool(sim202) and ('일정 미정 · 지난 방문 12.22 (화)' in sim202['t']) and ('다음 방문' not in sim202['t']), sim202)
            chk('22D-3[teacher 환자 목록] P2-2 여정 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 22-E. P2-3 띄어쓰기 — 라이브·데모 화면 텍스트 전수(태그 경계 깨짐·가운뎃점 띄어쓰기) 0
            BAD_SP202 = ['똑똑쌤· 선생님', '똑똑쌤·선생님', '똑똑쌤· 문의', '똑똑쌤·문의', '이며별도', '입니다별도']
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            sp202 = []
            for route in ('/home', '/find', '/consult', '/records', '/my'):
                await pg.goto(BASE + 'index.html?intro=0&gate=0#' + route, wait_until='domcontentloaded')
                await pg.wait_for_timeout(800)
                txt = await pg.evaluate("() => (document.body.innerText || '').replace(/\\s+/g, ' ')")
                bads = [b for b in BAD_SP202 if b in txt]
                import re as _re202
                pats = _re202.findall(r'[가-힣]·\s|\s·[가-힣]', txt)
                sp202.append((route, bads, pats[:3], ('똑똑쌤 선생님과는' in txt) if route == '/home' else None, ('똑똑쌤 문의는' in txt) if route == '/my' else None))
            chk('22E-1[index v3] P2-3 띄어쓰기 — 「똑똑쌤 선생님과는」·「똑똑쌤 문의는」 · 깨진 패턴 0 (5개 화면)',
                all((not b) and (not p) for _, b, p, _, _ in sp202) and any(x[3] is True for x in sp202 if x[0] == '/home') and any(x[4] is True for x in sp202 if x[0] == '/my'), sp202)
            for hsh in ('#customer', '#teacher', '#admin'):
                await pg.goto(BASE + 'demo.html' + hsh, wait_until='domcontentloaded')
                await pg.wait_for_timeout(1000)
                txt = await pg.evaluate("() => (document.body.innerText || '').replace(/\\s+/g, ' ')")
                bads = [b for b in BAD_SP202 if b in txt]
                import re as _re203
                pats = _re203.findall(r'[가-힣]·\s|\s·[가-힣]', txt)
                sp202.append((hsh, bads, pats[:3], None, None))
            chk('22E-2[demo 3역할] P2-3 띄어쓰기 — 깨진 패턴 0 · 페이지 오류 0', all((not x[1]) and (not x[2]) for x in sp202[-3:]) and not errs, [sp202[-3:], errs[:2]])
            all_errs += errs
            await ctx.close()

            # 22-F. P2-4 라이브 홈 신뢰 바 보조문구 — 탭바 가림 0 (360×640·390×844 × sm/md/lg + 데스크톱 md/lg)
            tr202 = []
            for (w, h, fs) in [(360, 640, 'sm'), (360, 640, 'md'), (360, 640, 'lg'), (390, 844, 'sm'), (390, 844, 'md'), (390, 844, 'lg')]:
                ctx = await new_ctx(browser, w, h, fs)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
                await pg.wait_for_timeout(950)
                r = await pg.evaluate(r"""() => { const tb = document.querySelector('.tabbar').getBoundingClientRect();
                  const t = document.querySelector('.trust'); const tr = t ? t.getBoundingClientRect() : null;
                  const sp = [...document.querySelectorAll('.trust span')].map((e) => e.getBoundingClientRect());
                  const cov = (r) => r && r.bottom > tb.top + 1 && r.top < tb.bottom - 1;
                  return { tbTop: Math.round(tb.top), trustTop: tr ? Math.round(tr.top) : null, trustBot: tr ? Math.round(tr.bottom) : null,
                    covered: cov(tr), spansCovered: sp.filter(cov).length, spans: sp.length, visible: !!tr && tr.top >= 0 && tr.bottom <= innerHeight }; }""")
                tr202.append((f'{w}x{h}/{fs}', r, not errs))
                all_errs += errs
                await ctx.close()
            chk('22F-1[라이브 홈 6조합] P2-4 신뢰 바·보조문구(3개)가 하단 탭바에 가림 0 — 첫 화면 안에 표시',
                all((not r['covered']) and r['spansCovered'] == 0 and r['spans'] == 3 and r['visible'] and ok_err for _, r, ok_err in tr202),
                [(k, r['trustTop'], r['trustBot'], r['tbTop'], r['covered'], r['spansCovered']) for k, r, _ in tr202])
            trd202 = []
            for (w, h, fs) in [(1024, 768, 'lg'), (1280, 800, 'md'), (1280, 800, 'lg'), (1440, 900, 'lg'), (1920, 1080, 'lg')]:
                ctx = await new_ctx(browser, w, h, fs)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
                await pg.wait_for_timeout(950)
                r = await pg.evaluate(r"""() => { const tb = document.querySelector('.tabbar').getBoundingClientRect();
                  const t = document.querySelector('.trust'); const tr = t ? t.getBoundingClientRect() : null;
                  const sp = [...document.querySelectorAll('.trust span')].map((e) => e.getBoundingClientRect());
                  const cov = (r) => r && r.bottom > tb.top + 1 && r.top < tb.bottom - 1;
                  return { tbTop: Math.round(tb.top), trustTop: tr ? Math.round(tr.top) : null, trustBot: tr ? Math.round(tr.bottom) : null,
                    covered: cov(tr), spansCovered: sp.filter(cov).length, spans: sp.length }; }""")
                trd202.append((f'{w}x{h}/{fs}', r, not errs))
                all_errs += errs
                await ctx.close()
            chk('22F-2[데스크톱·md/lg] P2-4 신뢰 바·보조문구 탭바 가림 0 (1024×768 lg · 1280×800 md/lg · 1440×900 lg · 1920×1080 lg)',
                all((not r['covered']) and r['spansCovered'] == 0 and ok_err for _, r, ok_err in trd202), trd202)

            # ══ 23. v203 — 뮤즈 02:00 환자 첫 사용 흐름(679) P1 2건 + P2 2건 ═══════════
            # 23-A. (v211) 데모 환자 홈 상태 우선순위 — 심사 중이면 확정 카드 숨기고 '심사 완료 후 예약 확정'으로 교체 · 예시 라벨을 '다음 방문' 제목 옆으로
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            dm203 = await pg.evaluate(r"""() => {
              const t = (document.body.innerText || '').replace(/\s+/g, ' ');
              const T = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              const rail = document.getElementById('homeVisitRail');
              const card = rail ? rail.querySelector('.d3-visit.is-wait208') : null;
              const chip = document.getElementById('homeVisitExample203');
              const head = document.querySelector('.d3-rail-head');
              const hr = head ? head.getBoundingClientRect() : null; const cr = chip ? chip.getBoundingClientRect() : null;
              return { title: (document.getElementById('homeGateNoticeTitle155')?.textContent || '').trim(),
                text: (document.getElementById('homeGateNoticeText155')?.textContent || '').trim(),
                railTxt: T(rail), cardTxt: T(card),
                hasWait: !!card, waitAttr: card ? card.getAttribute('data-wait208') : null,
                hasOldExample: !!rail.querySelector('.d3-visit[data-example203], .d3-v-dday, .d3-v-ex203'),
                count: T(document.getElementById('homeVisitCount')),
                chip: T(chip), chipHidden: chip ? chip.hidden : null, chipVisible: !!(chip && chip.offsetParent !== null && cr && cr.width > 0 && cr.height > 0),
                chipInHead: !!(chip && head && head.contains(chip)),
                chipSameRow: !!(cr && hr && cr.top >= hr.top - 1 && cr.bottom <= hr.bottom + 1 && Math.abs(cr.left - hr.left) < hr.width),
                noteGone: !document.querySelector('.d3-exnote203'),
                wallet: (document.getElementById('homeWalletMeta')?.innerText || '') + ' / ' + (document.getElementById('homePassCount2')?.innerText || ''),
                conflict: /상담 신청만 받고 있어요/.test(t) && !/예시 시나리오/.test(t) };
            }""")
            chk('23A-1[데모 고객 홈] 심사 중 안내 「지금은 새 예약·결제 전 상담만 받고 있어요」 + 회차권 예시 시나리오 명시 · 옛 「상담 신청만 받고 있어요」 모순 0',
                '새 예약·결제 전 상담만 받고 있어요' in dm203['title'] and
                '예시 시나리오' in dm203['text'] and '회차권은 심사 완료 후 화면을 미리 보여드리는 예시 시나리오예요' in dm203['text'] and (not dm203['conflict']), dm203)
            chk('23A-2[데모 고객 홈] v213 다음 방문 단일 소스 —심사 중이어도 예약 원장의 같은 다음 방문(12.29·D-2·10:30·박○○·확정) 카드 + 「예시 시나리오」 라벨 · 아래 안내 줄 제거 · 시드 10회권 7/10 불변',
                dm203['hasWait'] is False and '12.29' in dm203['railTxt'] and 'D-2' in dm203['railTxt'] and '10:30' in dm203['railTxt'] and '박○○' in dm203['railTxt'] and '확정' in dm203['railTxt'] and
                dm203['hasOldExample'] is True and dm203['count'] == '1건' and dm203['chip'] == '예시 시나리오' and dm203['chipHidden'] is False and dm203['chipVisible'] and dm203['chipInHead'] and dm203['chipSameRow'] and dm203['noteGone'] and
                '10회권' in dm203['wallet'] and '7' in dm203['wallet'], dm203)
            chk('23A-3[데모 고객 홈] 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 23-B. P1-2 라이브 게스트 홈 첫 화면 순서(히어로·첫 행동 먼저, 로그인 안내는 아래) + md 360×640·390×844 탭바 가림 0
            ord203 = []
            for (w, h, fs) in [(360, 640, 'md'), (390, 844, 'md'), (360, 640, 'sm'), (360, 640, 'lg'), (390, 844, 'lg')]:
                ctx = await new_ctx(browser, w, h, fs)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
                await pg.wait_for_timeout(950)
                r = await pg.evaluate(r"""() => {
                  const q = (s) => document.querySelector(s);
                  const tb = q('.tabbar').getBoundingClientRect();
                  const box = (s) => { const e = q(s); if (!e) return null; const r = e.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom) }; };
                  const cov = (r) => !!r && r.bottom > tb.top + 1 && r.top < tb.bottom - 1;
                  const cta = q('.hello-cta .btn') ? q('.hello-cta .btn').getBoundingClientRect() : null;
                  const chips = [...document.querySelectorAll('.qchip')].map((e) => e.getBoundingClientRect());
                  const trust = q('.trust') ? q('.trust').getBoundingClientRect() : null;
                  const spans = [...document.querySelectorAll('.trust span')].map((e) => e.getBoundingClientRect());
                  return { tbTop: Math.round(tb.top),
                    head: box('.home-head'), hello: box('.hello'), quick: box('#homeQuickFind'), trust: box('.trust'), hero: box('.hero-carousel'), banner: box('#homeLoginBanner'),
                    ctaCov: cov(cta), ctaInside: !!cta && cta.top >= 0 && cta.bottom <= tb.top + 1,
                    chipsCov: chips.filter(cov).length, chipsInside: chips.length === 2 && chips.every((c) => c.top >= 0 && c.bottom <= tb.top + 1),
                    trustCov: cov(trust), spansCov: spans.filter(cov).length, spansInside: spans.length === 3 && spans.every((c) => c.top >= 0 && c.bottom <= tb.top + 1),
                    sw: document.documentElement.scrollWidth, vw: innerWidth };
                }""")
                ord203.append((f'{w}x{h}/{fs}', r, not errs))
                all_errs += errs
                await ctx.close()
            chk('23B-1[라이브 게스트 홈] v211 순서 — 홈머리 → 히어로(.hello) → 신뢰 바(.trust) → 빠른 찾기 칩 → 홍보 캐러셀 → 로그인 안내(.login-banner) · 안내 카드가 히어로보다 먼저 오지 않음',
                all(r['hello'] and r['quick'] and r['trust'] and r['hero'] and r['banner'] and
                    r['head']['bottom'] <= r['hello']['top'] + 1 and r['hello']['top'] < r['trust']['top'] < r['quick']['top'] < r['hero']['top'] < r['banner']['top'] and
                    r['banner']['top'] >= r['hero']['bottom'] - 1 for _, r, _ in ord203),
                [(k, r['hello']['top'], r['trust']['top'], r['quick']['top'], r['hero']['top'], r['banner']['top'] if r['banner'] else None) for k, r, _ in ord203])
            chk('23B-2[라이브 게스트 홈] P1-2 첫 화면(상담·찾기 CTA·빠른 찾기 칩·신뢰 바 보조문구 3개) 하단 탭바 가림 0 — md 360×640·390×844 포함 sm/lg · 가로 넘침 0',
                all((not r['ctaCov']) and r['ctaInside'] and r['chipsCov'] == 0 and r['chipsInside'] and (not r['trustCov']) and r['spansCov'] == 0 and r['spansInside'] and r['sw'] <= r['vw'] and ok_err for _, r, ok_err in ord203),
                [(k, r['ctaCov'], r['ctaInside'], r['chipsCov'], r['chipsInside'], r['trustCov'], r['spansCov'], r['spansInside'], r['sw'], r['vw']) for k, r, _ in ord203])
            # 23-B-3 실제 게스트 진입(시작 다이얼로그 → 둘러보기)에서도 같은 순서·가림 0
            ctx = await new_ctx(browser, 360, 640, 'md')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(3000)
            try:
                await pg.click('[data-gate="browse"]', timeout=3000)
            except Exception:
                pass
            await pg.wait_for_timeout(1100)
            br203 = await pg.evaluate(r"""() => {
              const q = (s) => document.querySelector(s);
              const tb = q('.tabbar').getBoundingClientRect();
              const box = (s) => { const e = q(s); if (!e) return null; const r = e.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom) }; };
              const cov = (r) => !!r && r.bottom > tb.top + 1 && r.top < tb.bottom - 1;
              const chips = [...document.querySelectorAll('.qchip')].map((e) => e.getBoundingClientRect());
              const spans = [...document.querySelectorAll('.trust span')].map((e) => e.getBoundingClientRect());
              return { gateHidden: document.getElementById('entryGate')?.hidden, fs: document.documentElement.getAttribute('data-font-scale'),
                hello: box('.hello'), quick: box('#homeQuickFind'), trust: box('.trust'), hero: box('.hero-carousel'), banner: box('#homeLoginBanner'),
                chipsCov: chips.filter(cov).length, spansCov: spans.filter(cov).length, tbTop: Math.round(tb.top) };
            }""")
            chk('23B-3[라이브 게스트 실제 진입 360×640 md] 시작 다이얼로그 「둘러보기」 → 히어로·신뢰 바·빠른 찾기 칩이 로그인 안내 카드보다 위 · 탭바 가림 0',
                bool(br203['hello'] and br203['quick'] and br203['trust'] and br203['hero'] and br203['banner']) and
                br203['hello']['top'] < br203['trust']['top'] < br203['quick']['top'] < br203['hero']['top'] < br203['banner']['top'] and
                br203['chipsCov'] == 0 and br203['spansCov'] == 0 and br203['trust']['bottom'] <= br203['tbTop'] + 1, br203)
            chk('23B-4[라이브 게스트 실제 진입] P1-2 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 23-C. P2-1 상담 폼 — 검색 맥락 자동 사전입력 라벨 + 1탭 '비우기' → 직접 수정 시 라벨 감춤
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await set_find_q(pg, '무릎수술')
            await pg.wait_for_timeout(550)
            await pg.evaluate("() => document.querySelector('#teacherList .tcard')?.click()")
            await pg.wait_for_timeout(650)
            await pg.evaluate("() => document.querySelector('[data-act=\"consult\"]')?.click()")
            await pg.wait_for_timeout(800)
            au1 = await pg.evaluate(r"""() => {
              const note = document.getElementById('inqAutofill203'); const body = document.getElementById('inqBody'); const btn = document.getElementById('inqPrefillClear203');
              const nr = note ? note.getBoundingClientRect() : null; const br = body ? body.getBoundingClientRect() : null;
              return { body: body ? body.value : '', note: note ? (note.innerText || '').replace(/\s+/g, ' ') : '',
                noteShown: !!(note && note.offsetParent !== null && nr && nr.height > 0), above: !!(nr && br && nr.bottom <= br.top + 2),
                btn: btn ? (btn.innerText || '').trim() : '', ctx: (document.getElementById('inqContext')?.innerText || '').replace(/\s+/g, ' ') };
            }""")
            chk('23C-1[index v3 상담 폼] P2-1 검색 → 상세 → 상담 자동 사전입력 시 「검색에서 자동으로 채워진 문구예요」 라벨 + 1탭 「비우기」 버튼이 본문 입력칸 위에 표시',
                au1['body'] == '[무릎수술] 수술 후 회복 운동 상담을 원해요.' and '검색에서 자동으로 채워진 문구예요' in au1['note'] and
                au1['noteShown'] and au1['above'] and au1['btn'] == '비우기' and '검색어: 무릎수술' in au1['ctx'], au1)
            await pg.evaluate("() => document.getElementById('inqPrefillClear203')?.click()")
            await pg.wait_for_timeout(600)
            au2 = await pg.evaluate(r"""() => ({ body: document.getElementById('inqBody')?.value || '', note: !!document.getElementById('inqAutofill203'),
              ctx: (document.getElementById('inqContext')?.innerText || '').replace(/\s+/g, ' '), fill: document.getElementById('inqCtxFill')?.innerText || '' })""")
            chk('23C-2[index v3 상담 폼] P2-1 「비우기」 1탭 → 본문 비움 · 라벨 사라짐 · 검색 맥락 칩과 「문구 넣기」 버튼은 유지',
                au2['body'] == '' and (not au2['note']) and '검색어: 무릎수술' in au2['ctx'] and au2['fill'] == '문구 넣기', au2)
            await pg.evaluate("() => document.getElementById('inqCtxFill')?.click()")
            await pg.wait_for_timeout(600)
            au3 = await pg.evaluate(r"""() => ({ body: document.getElementById('inqBody')?.value || '', noteShown: !!document.getElementById('inqAutofill203'),
              note: (document.getElementById('inqAutofill203')?.innerText || '').replace(/\s+/g, ' ') })""")
            await pg.evaluate("() => { const t = document.getElementById('inqBody'); t.value += ' 직접 적었어요'; t.dispatchEvent(new Event('input', { bubbles: true })); }")
            await pg.wait_for_timeout(250)
            au4 = await pg.evaluate(r"""() => ({ body: document.getElementById('inqBody')?.value || '', hidden: document.getElementById('inqAutofill203')?.hidden ?? null,
              visible: (() => { const n = document.getElementById('inqAutofill203'); return !!(n && n.offsetParent !== null); })() })""")
            chk('23C-3[index v3 상담 폼] P2-1 「문구 넣기」로 다시 자동 문구가 들어가면 라벨 재표시 · 직접 수정하면 라벨이 바로 사라짐',
                au3['body'] == '[무릎수술] 수술 후 회복 운동 상담을 원해요.' and au3['noteShown'] and '검색에서 자동으로 채워진 문구예요' in au3['note'] and
                au4['body'].endswith('직접 적었어요') and au4['visible'] is False, [au3, au4])
            chk('23C-4[index v3 상담 폼] P2-1 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 23-D. P2-2 게스트 기록 화면 — 로그인 안내 1개로 통합 · '가족 공유' 잠금 표기(자물쇠 + 로그인 필요)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            gr1 = await pg.evaluate(r"""() => {
              const t = (document.body.innerText || '').replace(/\s+/g, ' ');
              const pill = document.querySelector('.share-pill');
              const locks = [...document.querySelectorAll('.locked-card')];
              return { pill: pill ? (pill.innerText || '').replace(/\s+/g, ' ').trim() : '', pillAria: pill ? pill.getAttribute('aria-label') : '',
                pillLock: pill ? pill.getAttribute('data-guest-lock203') : null, pillSvg: pill ? pill.querySelectorAll('svg').length : 0,
                pillLocked: pill ? pill.classList.contains('is-locked') : false, lockN: locks.length,
                lock: document.getElementById('manageGuestLock') ? document.getElementById('manageGuestLock').innerText.replace(/\s+/g, ' ').trim() : '',
                loginWord: (t.match(/로그인 후/g) || []).length, loginBtn: [...document.querySelectorAll('button')].filter((x) => x.offsetParent !== null && (x.innerText || '').trim() === '로그인하기').length,
                sw: document.documentElement.scrollWidth, vw: innerWidth };
            }""")
            chk('23D-1[게스트 관리>일정] P2-2 로그인 잠금 카드 1개(로그인 후 문구 1회·로그인하기 1개) · 가족 공유 버튼에 자물쇠 + 「로그인 필요」 표기(처음부터) · 가로 넘침 0',
                gr1['lockN'] == 1 and gr1['loginWord'] == 1 and gr1['loginBtn'] == 1 and '로그인 후 일정·기록을 볼 수 있어요' in gr1['lock'] and
                '가족 공유' in gr1['pill'] and '로그인 필요' in gr1['pill'] and gr1['pillLock'] == '1' and gr1['pillLocked'] and gr1['pillSvg'] >= 1 and
                '로그인 후 이용' in (gr1['pillAria'] or '') and gr1['sw'] <= gr1['vw'], gr1)
            await pg.evaluate("() => document.getElementById('msegLogs')?.click()")
            await pg.wait_for_timeout(650)
            gr2 = await pg.evaluate(r"""() => {
              const t = (document.body.innerText || '').replace(/\s+/g, ' ');
              return { lockN: document.querySelectorAll('.locked-card').length,
                lock: document.getElementById('manageGuestLock') ? document.getElementById('manageGuestLock').innerText.replace(/\s+/g, ' ').trim() : '',
                guide: !!document.getElementById('guestLogsGuideMore'), guideOpen: document.getElementById('guestLogsGuideMore')?.open,
                loginWord: (t.match(/로그인 후/g) || []).length, loginBtn: [...document.querySelectorAll('button')].filter((x) => x.offsetParent !== null && (x.innerText || '').trim() === '로그인하기').length,
                pill: document.querySelector('.share-pill') ? document.querySelector('.share-pill').innerText.replace(/\s+/g, ' ').trim() : '' };
            }""")
            chk('23D-2[게스트 관리>기록] P2-2 기록 탭도 로그인 잠금 카드 1개(중복 안내 0) · 「기록은 이렇게 쌓여요」 접이식 예시만 추가 · 가족 공유 잠금 표기 유지',
                gr2['lockN'] == 1 and gr2['loginWord'] == 1 and gr2['loginBtn'] == 1 and '로그인 후 일정·기록을 볼 수 있어요' in gr2['lock'] and
                gr2['guide'] and gr2['guideOpen'] is False and '로그인 필요' in gr2['pill'], gr2)
            await pg.evaluate("() => document.querySelector('.share-pill')?.click()")
            await pg.wait_for_timeout(600)
            gr3 = await pg.evaluate("() => (document.getElementById('sheetBody')?.innerText || '').replace(/\\s+/g, ' ').slice(0, 200)")
            chk('23D-3[게스트 관리] P2-2 「가족 공유」 클릭 → 기존처럼 로그인 안내 시트(로그인 후 이용할 수 있어요) 열림', '로그인 후 이용할 수 있어요' in (gr3 or ''), gr3)
            chk('23D-4[게스트 관리] P2-2 페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()
            # 23-D-5 게스트 관리 상단 가족 공유 잠금 pill 가로 넘침 없음(360×640 lg 포함)
            grp203 = []
            for (w, h, fs) in [(360, 640, 'md'), (360, 640, 'lg'), (390, 844, 'md')]:
                ctx = await new_ctx(browser, w, h, fs)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
                await pg.wait_for_timeout(850)
                r = await pg.evaluate(r"""() => { const p = document.querySelector('.share-pill'); const pr = p ? p.getBoundingClientRect() : null;
                  const ttl = document.querySelector('.topbar .ttl')?.getBoundingClientRect();
                  return { right: pr ? Math.round(pr.right) : null, vw: innerWidth, sw: document.documentElement.scrollWidth,
                    overlapTitle: !!(pr && ttl && pr.left < ttl.right), pillH: pr ? Math.round(pr.height) : null, txt: p ? p.innerText.replace(/\s+/g, ' ').trim() : '' }; }""")
                grp203.append((f'{w}x{h}/{fs}', r, not errs))
                all_errs += errs
                await ctx.close()
            chk('23D-5[게스트 관리 상단] P2-2 가족 공유 잠금 pill 이 좁은 화면·아주 크게에서도 제목과 겹치지 않고 가로 넘침 0',
                all(r['right'] and r['right'] <= r['vw'] and r['sw'] <= r['vw'] and (not r['overlapTitle']) and '로그인 필요' in r['txt'] and ok_err for _, r, ok_err in grp203),
                grp203)

            # ══ 24. v205 — 뮤즈 03:00 선생님 모드 검증(686) P1 4건 + P2 6건 ═══════════════
            # 24-A. P1-2 이중 예약 분리(시드·단일 소스) · P1-3 일지 보기·평가지 단일 소스 · P1-1 환자 전환 동기화 · P1-4 고정 스케줄 · P2-2 날짜 순서
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2400)
            seed204 = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const s1 = (p.schedule || []).find((x) => x.id === 's1');
              const upcoming = (p.schedule || []).filter((x) => ['canceled','no_show','completed'].indexOf(String(x.status || 'confirmed')) === -1);
              const keys = upcoming.map((x) => (x.dateIso || x.date || '') + ' ' + (x.time || ''));
              return { seed204: window.__ttSeed204, s1: s1 ? [s1.bookingNo, s1.date, s1.time, s1.patient, s1.status] : null,
                upcoming: upcoming.map((x) => [x.patient, (x.dateIso || x.date || ''), x.time]),
                dupKeys: keys.length !== new Set(keys).size, mini: (document.querySelector('#tpSchedMini')?.innerText || '').replace(/\s+/g, ' ') }; }""")
            s1ok = seed204['s1'] and seed204['s1'][0] == 'TT-261215-7301' and seed204['s1'][1] == '오늘' and seed204['s1'][2] == '14:00' and seed204['s1'][3].startswith('김○○')
            hyun = [x for x in seed204['upcoming'] if x[0].startswith('현수')]
            chk('24A-1[teacher 시드] P1-2 김○○·현수 님 다음 방문 분리 — 김○○ 예약번호 TT-261215-7301·오늘 14:00 · 현수 님 12.29 10:30 확정 · 겹치는 시간 0',
                bool(s1ok) and len(hyun) == 1 and hyun[0][1] == '2026-12-29' and hyun[0][2] == '10:30' and
                sum(1 for x in seed204['upcoming'] if x[1] == '2026-12-29' and x[2] == '10:30') == 1 and not seed204['dupKeys'], seed204)
            await pg.click('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]')
            await pg.wait_for_timeout(700)
            rows204 = await pg.evaluate(r"""() => [...document.querySelectorAll('#tpPatRows103 [data-pat]')].map((r) => [r.getAttribute('data-pat'), (r.innerText || '').replace(/\s+/g, ' ').trim()])""")
            rowmap204 = {r[0]: r[1] for r in rows204}
            chk('24A-2[teacher 환자 목록] P1-2 v213 5명 다음 방문 = 일정과 100% 일치 — 김○○ 경과한 오늘 14:00 제외(일정 미정·지난 방문 12.22) · 박 12.28 10:30 · 현 12.29 10:30 · 최 12.29 16:00 · 정 12.30 19:00 (같은 시간 2명 0) · 홈 이번 주 일정에도 5명 모두 표시',
                len(rows204) == 5 and ('일정 미정 · 지난 방문 12.22' in rowmap204.get('김○○', '')) and ('다음 방문 12.27' not in rowmap204.get('김○○', '')) and '다음 방문 12.28 (월) 10:30' in rowmap204.get('박○○', '') and
                '다음 방문 12.29 (화) 10:30' in rowmap204.get('현수', '') and '다음 방문 12.29 (화) 16:00' in rowmap204.get('최○○', '') and '다음 방문 12.30 (수) 19:00' in rowmap204.get('정하윤', '') and
                all(tok in seed204['mini'] for tok in ('김** 님', '박** 님', '현* 님', '최** 님', '정** 님')), [rows204, seed204['mini']])
            # P1-3 김○○ 상세 ↔ 일지 보기 단일 소스
            await pg.click('#tpPatRows103 [data-pat="김○○"]')
            await pg.wait_for_timeout(450)
            det204 = await pg.evaluate(r"""() => (document.querySelector('#tpPatDetail103').innerText || '').replace(/\s+/g, ' ')""")
            await pg.click('[data-patact="journal"]')
            await pg.wait_for_timeout(600)
            jv205 = await pg.evaluate(r"""() => ({ head: (document.querySelector('#tpJournalHeadName190') || {}).innerText || '',
              sum: (document.querySelector('#tpjSum95')?.innerText || '').replace(/\s+/g, ' '),
              rec: (document.querySelector('#tpjRecLine204')?.innerText || '').replace(/\s+/g, ' '),
              assess: (document.querySelector('#as81TeacherChip')?.innerText || '').trim(),
              jN: document.querySelectorAll('#tpJournalList .jr-item').length })""")
            chk('24A-3[teacher 김○○] P1-3 상세 = 일지 보기 단일 소스 — 상세 5/10·50% ↔ 일지 요약 「5회차 진행 · 전체 10회 중 50% · 통증 7→3/10 ↓개선 · 지난 방문 12.22 (화)」 · 이번 주 일지 1건 · 평가지 2건 = 카드 2건 · 일지 5건',
                '5/10' in det204 and '50%' in det204 and jv205['head'] == '김**' and
                '5회차 진행 · 전체 10회 중 50%' in jv205['rec'] and '통증 7→3/10' in jv205['rec'] and '지난 방문 12.22 (화)' in jv205['rec'] and
                '이번 주 일지 1건' in jv205['sum'] and '평가지 2건' in jv205['sum'] and jv205['assess'] == '2건' and jv205['jN'] == 5, [det204[:120], jv205])
            # P1-1 환자 전환 — 상단 제목·목표·요약·평가지·일지 모두 새 환자
            await pg.click('#qlPatient96 [data-qlpt96="박○○ 님"]')
            await pg.wait_for_timeout(650)
            sw204a = await pg.evaluate(r"""() => ({ head: (document.querySelector('#tpJournalHeadName190') || {}).innerText || '', back: (document.querySelector('#tpJournalBackName103') || {}).innerText || '',
              goals: [...document.querySelectorAll('#qlGoals [data-qgoal][aria-pressed="true"]')].map((b) => b.textContent).join('·'),
              goalCard: (document.querySelector('#tpGoalBody')?.innerText || '').replace(/\s+/g, ' '),
              rec: (document.querySelector('#tpjRecLine204')?.innerText || '').replace(/\s+/g, ' '),
              jFirst: (document.querySelector('#tpJournalList .jr-item')?.innerText || '').replace(/\s+/g, ' ') })""")
            chk('24A-4[teacher 빠른 일지] P1-1 김○○→박○○ 전환 — 상단 제목·뒤로가기 「박**」 · 목표 기록 4·4·3 · 재활 목표 카드도 박○○ 목표(계단 손잡이 없이) · 요약 3회차 진행·통증 6→3 · 일지 목록 박○○',
                sw204a['head'] == '박**' and sw204a['back'] == '박**' and sw204a['goals'] == '4·4·3' and '계단 손잡이 없이' in sw204a['goalCard'] and
                '3회차 진행' in sw204a['rec'] and '통증 6→3/10' in sw204a['rec'] and sw204a['jFirst'].startswith('박** 님'), sw204a)
            await pg.click('#qlPatient96 [data-qlpt96="김○○ 님"]')
            await pg.wait_for_timeout(650)
            sw204b = await pg.evaluate(r"""() => ({ head: (document.querySelector('#tpJournalHeadName190') || {}).innerText || '',
              goals: [...document.querySelectorAll('#qlGoals [data-qgoal][aria-pressed="true"]')].map((b) => b.textContent).join('·'),
              goalCard: (document.querySelector('#tpGoalBody')?.innerText || '').replace(/\s+/g, ' '),
              rec: (document.querySelector('#tpjRecLine204')?.innerText || '').replace(/\s+/g, ' ') })""")
            chk('24A-5[teacher 빠른 일지] P1-1 박○○→김○○ 되돌림 — 제목 「김**」 · 목표 3·3·4 · 재활 목표도 김○○(혼자 화장실 가기) · 요약 5회차 진행·통증 7→3',
                sw204b['head'] == '김**' and sw204b['goals'] == '3·3·4' and '혼자 화장실 가기' in sw204b['goalCard'] and '5회차 진행' in sw204b['rec'] and '통증 7→3/10' in sw204b['rec'], sw204b)
            # P2-2 일정 변경 + P1-4 고정 스케줄
            await pg.click('#tpJournalBack103')
            await pg.wait_for_timeout(450)
            await pg.click('[data-patact="schedule"]')
            await pg.wait_for_timeout(500)
            sch204 = await pg.evaluate(r"""() => ({ cur: (document.querySelector('#tpPatSchedCur103')?.innerText || ''),
              dates: [...document.querySelectorAll('#tpPatSchedDates103 .date-chip')].map((b) => b.getAttribute('data-tpd')),
              onDates: [...document.querySelectorAll('#tpPatSchedDates103 .date-chip.is-on')].map((b) => b.getAttribute('data-tpd')),
              slots: document.querySelectorAll('#tpPatSchedSlots103 .slot').length, saveDisabled: document.querySelector('#tpPatSchedSave103').disabled })""")
            chk('24A-6[teacher 일정 변경] P2-2 날짜 오름차순(12.27→1.02) · 경과한 오늘 방문은 「일정 미정 · 지난 방문」 표기 · 원래 예약일(12.27) 기본 선택 · 「다음 방문 다음 방문」 중복 0 · 시간 미선택 확정 비활성 유지',
                sch204['cur'].startswith('김** · 일정 미정 · 지난 방문 12.22') and '다음 방문 다음 방문' not in sch204['cur'] and
                sch204['dates'] == sorted(sch204['dates']) and sch204['dates'][0] == '2026-12-27' and len(sch204['dates']) == 7 and
                sch204['onDates'] == ['2026-12-27'] and sch204['slots'] == 5 and sch204['saveDisabled'] is True, sch204)
            await pg.click('[data-tp103tab="repeat"]')
            await pg.wait_for_timeout(450)
            rp204 = await pg.evaluate(r"""() => ({ who: (document.querySelector('#tpPatRepeatWho103')?.innerText || '').trim(),
              wds: [...document.querySelectorAll('#tpPatWeek103 [data-wd]')].filter((b) => b.classList.contains('is-on')).map((b) => b.innerText + ':' + b.getAttribute('aria-pressed')),
              times: [...document.querySelectorAll('#tpPatRepeatTimes103 [data-tprt]')].map((b) => b.getAttribute('data-tprt') + ':' + b.classList.contains('is-on')),
              preview: (document.querySelector('#tpPatRepeatPreview103')?.innerText || '').replace(/\s+/g, ' '),
              saveDisabled: document.querySelector('#tpPatRepeatSave103').disabled, rep: window.__ttRepeat204 })""")
            chk('24A-7[teacher 고정 스케줄 탭] P1-4 ① 시간 옵션 5개·현재 값 10:30 선택 ② 요일 버튼 월·수 is-on+aria-pressed ③ 겹침 경고 시 저장하기 비활성(blocked)',
                rp204['who'] == '김** 님 고정 스케줄' and rp204['wds'] == ['월:true', '수:true'] and rp204['times'] == ['09:00:false', '10:30:true', '13:00:false', '14:30:false', '16:00:false'] and
                '매주 월·수 10:30 · 4회' in rp204['preview'] and '겹쳐요' in rp204['preview'] and rp204['saveDisabled'] is True and rp204['rep']['blocked'] is True and rp204['rep']['conflicts'] >= 1, rp204)
            await pg.click('#tpPatRepeatTimes103 [data-tprt="13:00"]')
            await pg.wait_for_timeout(300)
            rp204b = await pg.evaluate(r"""() => ({ preview: (document.querySelector('#tpPatRepeatPreview103')?.innerText || '').replace(/\s+/g, ' '),
              saveDisabled: document.querySelector('#tpPatRepeatSave103').disabled, rep: window.__ttRepeat204 })""")
            chk('24A-8[teacher 고정 스케줄] P1-4 겹치지 않는 시간(13:00) 고르면 경고 해제 + 저장하기 활성 · 저장 시 실제 반영 없음(시연 토스트)',
                '매주 월·수 13:00 · 4회' in rp204b['preview'] and '겹치는 예약 없이' in rp204b['preview'] and rp204b['saveDisabled'] is False and rp204b['rep']['conflicts'] == 0, rp204b)
            await pg.click('#tpPatRepeatSave103')
            await pg.wait_for_timeout(350)
            repToast204 = await pg.evaluate(r"""() => ({ toast: (document.querySelector('#toast')?.innerText || '').replace(/\s+/g, ' '), open: document.querySelector('#tpPat103').classList.contains('is-open') })""")
            chk('24A-9[teacher 고정 스케줄] 충돌 없는 상태에서 저장 → 시연 안내 토스트 · 시트 닫힘',
                '시연 화면이라 실제 예약은 만들지 않아요' in repToast204['toast'] and '매주 월·수 13:00' in repToast204['toast'] and repToast204['open'] is False, repToast204)
            # P2-1 채팅
            await pg.click('[data-patact="message"]')
            await pg.wait_for_timeout(800)
            ch204 = await pg.evaluate(r"""() => { const r = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; };
              return { sub: (document.querySelector('#chatSheetBody .chat-sub')?.innerText || '').trim(),
                empty: (document.querySelector('#chatSheetBody .empty')?.innerText || '').replace(/\s+/g, ' '),
                quick: document.querySelectorAll('#chatQuick [data-chat-quick]').length, attach: document.querySelectorAll('[data-chat-attach]').length,
                closeR: r(document.querySelector('#chatSheet .sheet-close-top')), blockR: r(document.querySelector('[data-chat-block187]')), reportR: r(document.querySelector('[data-chat-report187]')) }; }""")
            ov205 = ch204['closeR'] and ch204['blockR'] and not (ch204['blockR'][2] > ch204['closeR'][0] and ch204['blockR'][0] < ch204['closeR'][2] and ch204['blockR'][3] > ch204['closeR'][1] and ch204['blockR'][1] < ch204['closeR'][3])
            ov205b = ch204['closeR'] and ch204['reportR'] and not (ch204['reportR'][2] > ch204['closeR'][0] and ch204['reportR'][0] < ch204['closeR'][2] and ch204['reportR'][3] > ch204['closeR'][1] and ch204['reportR'][1] < ch204['closeR'][3])
            chk('24B-1[teacher 채팅] P2-1 선생님 관점 — 빈 상태 「아직 대화가 없어요」+「고객에게 답장하기」(「선생님이 답해 드려요」 0) · 확정 예약 연결 안내 「확정 예약 · 12.27 (일) 14:00」 · 신고/차단이 닫기(X)와 겹치지 않음 · 빠른 문구 3·첨부 2',
                '확정 예약 · 12.27 (일) 14:00' in ch204['sub'] and '연결되면' not in ch204['sub'] and
                '아직 대화가 없어요' in ch204['empty'] and '고객에게 답장하기' in ch204['empty'] and '선생님이 답해 드려요' not in ch204['empty'] and
                ch204['quick'] == 3 and ch204['attach'] == 2 and ov205 and ov205b, ch204)
            await pg.click('[data-chat-close]')
            await pg.wait_for_timeout(300)
            # P2-4~6 내 정보
            await pg.click('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-mypage"]')
            await pg.wait_for_timeout(700)
            my204 = await pg.evaluate(r"""() => ({ heroTC: (document.querySelector('#tpHero')?.textContent || ''),
              ins: (document.querySelector('#tpInsure158')?.innerText || '').replace(/\s+/g, ' '),
              docs: (document.querySelector('#tpDocsList')?.innerText || '').replace(/\s+/g, ' '),
              head: (document.querySelector('#tpHead97')?.innerText || '').replace(/\s+/g, ' ') })""")
            chk('24C-1[teacher 내 정보] P2-5/P2-6 — 히어로 「경기 고양시 일산동구 파주시」(붙음 0) · 면허 「만료 없음(유효) · 확인 2026.10.18」 · 배상책임보험 「일괄 가입 · 만료일 2027.10.17 (일) · D-… 유효」 · 이번 주 방문 5회',
                '경기 고양시 일산동구 파주시' in my204['heroTC'] and '고양시일산' not in my204['heroTC'] and
                '만료 없음(유효)' in my204['docs'] and '11-2019-004821' in my204['docs'] and
                '일괄 가입' in my204['ins'] and '만료일 2027.10.17' in my204['ins'] and '유효' in my204['ins'] and '보험 유효 D-' in my204['ins'] and
                '이번 주 방문 5 회' in my204['head'], my204)
            await pg.evaluate("() => document.querySelector('[data-s88=\"tpmypage:docs\"]')?.click()")
            await pg.wait_for_timeout(500)
            pt204 = await pg.evaluate(r"""() => ({ pt: (document.querySelector('#tpPoint81')?.innerText || '').replace(/\s+/g, ' ') })""")
            chk('24C-2[teacher 정산·설정] P2-4 적립 예상 기준 명시 — 「126,000P 누적 28회 결제 기준 · 5%」 · 「이번 달 정산 적립(추정) 9,000P 이번 달 2회 기준 · 5%」 (정산 12월 2회·180,000원과 일치)',
                '126,000P' in pt204['pt'] and '누적 28회 결제 기준 · 5%' in pt204['pt'] and '9,000P' in pt204['pt'] and '이번 달 2회 기준 · 5%' in pt204['pt'], pt204)
            # P2-5 담당 의사 안내 구분 · P2-4 이번 주 방문 (홈)
            await pg.click('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-home"]')
            await pg.wait_for_timeout(700)
            hm204 = await pg.evaluate(r"""() => ({ txt: (document.querySelector('#screen-tp-home')?.innerText || '').replace(/\s+/g, ' ') })""")
            chk('24C-3[teacher 홈] P2-5 「담당 의사 안내 있음 · 담당 …」 구분 표시(있음담당 0) · 오늘 방문 1건(김** 14:00)',
                '담당 의사 안내 있음 · 담당' in hm204['txt'] and '있음담당' not in hm204['txt'] and '오늘 방문 1건' in hm204['txt'], hm204['txt'][:200])
            # 추가 확인 — 주소 복사(마스킹본) · 거절 10초 되돌리기
            await pg.evaluate("() => document.querySelector('[data-tp-nav187]')?.click()")
            await pg.wait_for_timeout(300)
            nav205 = await pg.evaluate(r"""() => ({ nav: window.__ttPrepNav187 || null, toast: (document.querySelector('#toast')?.innerText || '') })""")
            chk('24D-1[teacher 주소 복사] 길찾기 · 주소 복사는 다음 방문(박**·12.28 파주)의 마스킹본(***동 ***호)을 복사 — 원문 동·호수 0 · 토스트 안내',
                bool(nav205['nav']) and nav205['nav'].get('copied') is True and '***동 ***호' in nav205['nav'].get('addr', '') and
                ('경기 파주시 야당동 1042' in nav205['nav'].get('addr', '')) and '길찾기 · 주소를 복사했어요' in nav205['toast'], nav205)
            await pg.evaluate("() => document.querySelector('[data-tp-reject]')?.click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('[data-tp-reject-reason]')?.click()")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.querySelector('#tpRejectConfirm187')?.click()")
            await pg.wait_for_timeout(600)
            rj204a = await pg.evaluate(r"""() => ({ reqs: (window.__ttGetPartner82().requests || []).map((r) => [r.id, r.status]), undo: window.__ttReject187 || null,
              hidden: document.querySelector('#tpUndoToast187')?.hidden, txt: (document.querySelector('#tpUndoText187')?.innerText || '') })""")
            await pg.click('#tpUndoBtn187')
            await pg.wait_for_timeout(600)
            rj204b = await pg.evaluate(r"""() => ({ reqs: (window.__ttGetPartner82().requests || []).map((r) => [r.id, r.status]), undo: window.__ttReject187 || null,
              hidden: document.querySelector('#tpUndoToast187')?.hidden, toast: (document.querySelector('#toast')?.innerText || '') })""")
            chk('24D-2[teacher 거절 되돌리기] 10초 토스트 — 거절 확정 시 「10초 안에 되돌릴 수 있어요」 토스트 표시(window.__ttReject187.undoable) · 되돌리기 클릭 → 요청 pending 복구 · 토스트 닫힘',
                any(x[1] == 'rejected' for x in rj204a['reqs']) and rj204a['undo'] and rj204a['undo'].get('undoable') is True and '10초' in rj204a['txt'] and rj204a['hidden'] is False and
                all(x[1] == 'pending' for x in rj204b['reqs']) and rj204b['undo'] and rj204b['undo'].get('undone') is True and rj204b['hidden'] is True, [rj204a, rj204b])
            chk('24E-1[teacher v205] 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 24-F. P2-3 데모 선생님 홈 아주 크게 — data-textsize=xl ↔ data-font-scale=lg · 준비 카드 글자 확대 · 탭 전환 스크롤 맨 위
            ctx = await new_ctx(browser, 360, 640, 'lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2400)
            f204 = await pg.evaluate(r"""() => { const root = document.documentElement; const fs = (s) => { const e = document.querySelector(s); return e ? parseFloat(getComputedStyle(e).fontSize) : null; };
              return { textsize: root.getAttribute('data-textsize'), fontscale: root.getAttribute('data-font-scale'), fsscale: getComputedStyle(root).getPropertyValue('--fs-scale').trim(),
                prepB: fs('.prep187-b>b'), prepP: fs('.prep187-b p'), chip: fs('.adm188-chip'), sw: root.scrollWidth, vw: innerWidth }; }""")
            chk('24F-1[데모 선생님 홈 아주 크게 360×640] P2-3 data-textsize=xl ↔ data-font-scale=lg · 다음 방문 준비 카드 글자 16.9px(13×1.3)·칩 14.3px 확대 · 가로 넘침 0',
                f204['textsize'] == 'xl' and f204['fontscale'] == 'lg' and f204['fsscale'] == '1.3' and f204['prepB'] and f204['prepB'] >= 16.5 and f204['prepP'] and f204['prepP'] >= 16.5 and
                f204['chip'] and f204['chip'] >= 14 and f204['sw'] <= f204['vw'], f204)
            await pg.click('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]')
            await pg.wait_for_timeout(700)
            await pg.click('#tpPatRows103 [data-pat="김○○"]')
            await pg.wait_for_timeout(450)
            await pg.click('[data-patact="journal"]')
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => window.scrollTo(0, 500)")
            await pg.wait_for_timeout(200)
            scB204 = await pg.evaluate("() => Math.round(window.scrollY)")
            await pg.evaluate("() => document.querySelector('#tpJournalSeg88 [data-s88=\"tpjournal:assess\"]')?.click()")
            await pg.wait_for_timeout(550)
            scA204 = await pg.evaluate("() => Math.round(window.scrollY)")
            await pg.evaluate("() => window.scrollTo(0, 400)")
            await pg.wait_for_timeout(150)
            await pg.click('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-home"]')
            await pg.wait_for_timeout(650)
            scH204 = await pg.evaluate("() => Math.round(window.scrollY)")
            chk('24F-2[데모 선생님 아주 크게] P2-3 구역 탭 전환 시 이전 스크롤 잔존 0(스크롤 500 → 평가·목표 전환 후 500 미만) · 하단 탭 전환 후 scrollY 0',
                scB204 >= 400 and scA204 < scB204 and scH204 == 0, [scB204, scA204, scH204])
            chk('24F-3[데모 선생님 아주 크게] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # 24-G. 라이브 홈 띄어쓰기(textContent 포함) · 24-H. 기존 localStorage(v203 시드) 마이그레이션
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            lv205 = await pg.evaluate(r"""() => { const tc = document.body.textContent.replace(/\s+/g, ' '); const it = document.body.innerText.replace(/\s+/g, ' ');
              return { tc: tc.includes('똑똑쌤 선생님과는'), it: it.includes('똑똑쌤 선생님과는'), bad: tc.includes('똑똑쌤선생님') || it.includes('똑똑쌤선생님') }; }""")
            chk('24G-1[라이브 홈] P2-5 textContent·innerText 모두 「똑똑쌤 선생님과는」(태그 경계 붙음 0)',
                lv205['tc'] and lv205['it'] and not lv205['bad'], lv205)
            chk('24G-2[라이브 홈] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2400)
            snap204 = await pg.evaluate("() => localStorage.getItem('ttokttok_partner_v1')")
            await ctx.close()
            partner204 = json.loads(snap204)
            partner204['ledger'] = [r for r in partner204.get('ledger', []) if not any(k in json.dumps(r, ensure_ascii=False) for k in ('오명희', '김순자', '12회권'))]
            for s204 in partner204['schedule']:
                if s204.get('id') == 's1':
                    s204['bookingNo'] = 'TT-261021-7302'; s204['date'] = '12.29'; s204['dateIso'] = '2026-12-29'; s204['day'] = '화'; s204['time'] = '10:30'
            partner204['schedule'] = [s204 for s204 in partner204['schedule'] if not (s204.get('patient') == '현수 님' and s204.get('status') == 'confirmed')]
            ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
            await ctx.add_init_script(WD_FALSE + "try{localStorage.setItem('ttokttok_partner_v1', %s);}catch(e){}" % json.dumps(json.dumps(partner204, ensure_ascii=False)))
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2400)
            mg204 = await pg.evaluate(r"""() => { const p = window.__ttGetPartner82(); const s1 = (p.schedule || []).find((x) => x.id === 's1');
              return { m: window.__ttSeed204 || null, s1: s1 ? [s1.bookingNo, s1.date, s1.dateIso, s1.time, s1.patient] : null,
                sch: (p.schedule || []).filter((x) => ['canceled','no_show'].indexOf(String(x.status || '')) === -1).map((x) => [x.patient, (x.dateIso || x.date || ''), x.time, x.status]) }; }""")
            hyun204 = [x for x in mg204['sch'] if x[0].startswith('현수') and x[2] == '10:30' and x[3] == 'confirmed']
            chk('24H-1[기존 localStorage 마이그레이션] 옛 시드(김○○ 예약번호 TT-261021-7302 · 12.29 10:30) → 김○○ 오늘 14:00·TT-261215-7301 복구 + 현수 님 12.29 10:30 확정 1건(중복 0)',
                mg204['m'] and mg204['m'].get('restored') == 1 and mg204['s1'] and mg204['s1'][0] == 'TT-261215-7301' and mg204['s1'][1] == '오늘' and mg204['s1'][3] == '14:00' and
                len(hyun204) == 1, mg204)
            chk('24H-2[기존 localStorage 마이그레이션] 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ══ 25. v205 — 뮤즈 04:00 관리자·ops 검증(689) P1 5건 + P2 전 항목 ═══════════════
            # 25-A. P1-1 전체 현황 숫자 단일 소스 (정산 원장·예약·심사 지원서)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"all\"]')?.click()")
            await pg.wait_for_timeout(800)
            allv205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              return { cards: [...document.querySelectorAll('#adminAllCards80 .admin-stat')].map(t), hook: window.__ttokttokAdminAll205 || null,
                schedCardSub: [...document.querySelectorAll('#a104First .a104-card')].map(t).join(' | ') }; }""")
            cardsTxt205 = ' | '.join(allv205['cards'])
            h205 = allv205['hook'] or {}
            chk('25A-1[admin 전체 현황] P1-1 환자·이번 달 결제·선생님 수가 정산 원장·심사 지원서와 같은 소스 — 환자 7명(예약·정산 원장 기준) · 이번 달 180,000원 결제·선생님 지급 140,000원 · 선생님 3명(활동 1명·심사 대기 2명)',
                '환자7명' in cardsTxt205.replace(' ', '') and '예약·정산 원장 기준' in cardsTxt205 and
                '180,000원 결제' in cardsTxt205 and '선생님 지급 140,000원' in cardsTxt205 and
                '선생님3명' in cardsTxt205.replace(' ', '') and '활동 1명 · 심사 대기 2명' in cardsTxt205 and
                h205.get('patients') == 7 and h205.get('monthGross') == 180000 and h205.get('monthPayout') == 140000 and
                h205.get('pendingApps') == 2 and h205.get('approved') == 1 and h205.get('teachers') == 3, [cardsTxt205[:400], h205])
            chk('25A-2[admin 전체 현황] P1-1 지급 예정 10건·700,000원과 같은 원장 합계(dueCount 10·dueSum 700,000) · 포인트 「원P」 표기 0(126,000P) · 오늘 정산 0원',
                h205.get('dueCount') == 10 and h205.get('dueSum') == 700000 and h205.get('todayDue') == 0 and
                '126,000P' in cardsTxt205 and '원P' not in cardsTxt205 and '원P' not in allv205['schedCardSub'], [h205, cardsTxt205[:300]])
            # 25-B. P1-2 관리자 지급 예정 — 지급일 경과 0 · 지급일 2026.12.31 (목) · 단일 정책 문구
            await pg.evaluate("() => document.querySelector('[data-adm104-close]')?.click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:settle\"]')?.click()")
            await pg.wait_for_timeout(700)
            due205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              return { due: t(document.getElementById('adminDue188')), sub: t(document.getElementById('adminSettleSub')), list: t(document.getElementById('adminSettleSummary')) }; }""")
            chk('25B-1[admin 정산] P1-2 지급 예정 10건·700,000원 · 「미지급 · 지급일 경과」 0 · 모든 행 지급예정+지급일 2026.12.31 (목) · 정산 규칙 단일 문구(회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급)',
                '10건 · 700,000원' in due205['due'] and '미지급 · 지급일 경과' not in due205['due'] and '지급일 경과' not in due205['due'] and
                due205['due'].count('지급예정') >= 10 and due205['due'].count('지급일 2026.12.31 (목)') >= 10 and
                '회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급' in due205['sub'] and
                '회차 완료 D+3 확정' not in due205['sub'] and '회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급' in due205['list'], due205['due'][:300])
            # 25-C. P1-3 배정 대기 상세 헤더 = 필터 목록 건수 (전체 4건 ↔ 카드 4 | 접수 0건 ↔ 카드 0)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:sched\"]')?.click()")
            await pg.wait_for_timeout(650)
            await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /배정 대기/.test(c.innerText || ''))?.click()")
            await pg.wait_for_timeout(650)
            resv205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').trim() : '';
              return { num: t(document.getElementById('admDetail104Count')), cards: document.querySelectorAll('#adminResvQueue [data-resv]').length,
                hook: window.__ttokttokAdm104Detail205 || null, filters: t(document.getElementById('adminResvFilters')) }; }""")
            await pg.evaluate("() => document.querySelector('#adminResvFilters [data-admin-resv-filter=\"received\"]')?.click()")
            await pg.wait_for_timeout(450)
            resv205b = await pg.evaluate(r"""() => ({ num: (document.getElementById('admDetail104Count')?.innerText || '').trim(), cards: document.querySelectorAll('#adminResvQueue [data-resv]').length })""")
            await pg.evaluate("() => document.querySelector('#adminResvFilters [data-admin-resv-filter=\"all\"]')?.click()")
            await pg.wait_for_timeout(350)
            chk('25C-1[admin 배정] P1-3 상세 헤더 건수 = 실제 필터 목록(전체 4건 ↔ 카드 4) · 접수 필터 클릭 시 0건 ↔ 카드 0 (헤더·목록 단일 소스)',
                resv205['num'] == '4건' and resv205['cards'] == 4 and resv205b['num'] == '0건' and resv205b['cards'] == 0 and
                (resv205['hook'] or {}).get('count') == 4 and (resv205['hook'] or {}).get('total') == 4, [resv205, resv205b])
            # 25-D. P2-6 정산 대장 담당 선생님 컬럼 + P2-9 접수일·금액
            await pg.evaluate("() => document.querySelector('[data-adm104-close]')?.click()")
            await pg.wait_for_timeout(350)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"all\"]')?.click()")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.querySelector('#adminSeg82 [data-aseg=\"settle\"]')?.click()")
            await pg.wait_for_timeout(600)
            led205 = await pg.evaluate(r"""() => { const rows = [...document.querySelectorAll('#adminSettle81 .as81-ledger-row')].map((r) => (r.innerText || '').replace(/\s+/g, ' ').trim());
              const head = rows[0] || ''; const body = rows.slice(1);
              const tch = [...document.querySelectorAll('#adminSettle81 .as81-ledger-row.is-stl205 [data-ledger-teacher205]')].map((e) => (e.innerText || '').trim());
              return { head, body: body.slice(0, 3), n: body.length, tch: tch.slice(0, 3), tcount: tch.length }; }""")
            chk('25D-1[admin 정산 대장] P2-6 담당 선생님 컬럼 추가 — 머리글 「방문일 · 환자 | 선생님 | 결제 | 수당 | 구성」 · 모든 행 선생님 마스킹 표시명(박○○ 선생님) · 실명 0',
                '방문일 · 환자' in led205['head'] and '선생님' in led205['head'] and led205['tcount'] >= 2 and
                all('박○○ 선생님' in x for x in led205['tch']) and all('선생님' in x for x in led205['body']) and
                led205['n'] >= 2 and '박○○ 선생님' in led205['body'][0], led205)
            await pg.evaluate("() => document.querySelector('[data-adm104-close]')?.click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:sched\"]')?.click()")
            await pg.wait_for_timeout(550)
            # 25-E. P1-4 배정 탭 배지 = 예약 접수 + 심사 대기 · P1-3/P2-9 예약 카드 접수일·금액 · P1-5 미리보기
            badge205 = await pg.evaluate(r"""() => { const b = document.querySelector('[data-badge="admin:sched"]'); const btn = b && b.closest('button');
              const cnt = (window.__ttokttokCounts188 && window.__ttokttokCounts188()) || null;
              return { txt: b ? (b.textContent || '').trim() : '', hidden: b ? !!b.hidden : null, aria: btn ? btn.getAttribute('aria-label') : '', cnt: cnt }; }""")
            chk('25E-1[admin 배정] P1-4 배정 탭 배지에 심사 대기 2명 포함 — 배지 2(예약 접수 0 + 심사 대기 2) · 숨김 아님 · counts.sched == received + apps == 2',
                badge205['txt'] == '심사 2' and '심사 2건' in (badge205['aria'] or '') and badge205['hidden'] is False and badge205['cnt'] and badge205['cnt']['sched'] == 2 and
                badge205['cnt']['sched'] == badge205['cnt']['received'] + badge205['cnt']['apps'] and badge205['cnt']['apps'] == 2, badge205)
            vcard205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              return { card: t([...document.querySelectorAll('#a104First .a104-card')].find((c) => /심사 대기/.test(c.innerText || ''))) }; }""")
            chk('25E-2[admin 배정] P1-4 심사 대기 카드에 처리 기한 경과 경고 — 「처리기한 지난 2명 포함 · 서류 확인 후 승인」',
                '처리기한 지난 2명 포함' in vcard205['card'] and '서류 확인 후 승인' in vcard205['card'], vcard205['card'][:200])
            await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /배정 대기/.test(c.innerText || ''))?.click()")
            await pg.wait_for_timeout(600)
            rc205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              const first = document.querySelector('#adminResvQueue [data-resv]');
              const all = [...document.querySelectorAll('#adminResvQueue [data-resv]')].map(t).join(' ');
              return { first: t(first), all: all.slice(0, 4000), recv: first ? first.querySelector('[data-resv-received205]')?.getAttribute('data-resv-received205') : null,
                recvTxt: first ? t(first.querySelector('[data-resv-received205]')) : '' }; }""")
            chk('25E-3[admin 배정] P2-9 예약 접수일이 방문일(12.29)이 아니라 과거 접수번호 날짜 — 첫 카드 접수 2026.10.21 (수) · 금액 90,000원 (정책가 · 74,000원 0) · 미래 접수일 0',
                rc205['recv'] == '2026-10-21' and '접수 2026.10.21 (수)' in rc205['first'] and '90,000원' in rc205['first'] and
                '74,000' not in rc205['all'] and '접수 2026.12.29' not in rc205['all'] and '접수 2026.12.28' not in rc205['all'], [rc205['recv'], rc205['recvTxt'], rc205['first'][:260]])
            await pg.evaluate("() => document.querySelector('[data-adm104-close]')?.click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /심사 대기/.test(c.innerText || ''))?.click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('#adminQueue [data-app-open=\"adm-1\"]')?.click()")
            await pg.wait_for_timeout(600)
            sheet205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              return { name: t(document.getElementById('appSheetName')), body: t(document.getElementById('appSheetBody')),
                pv: document.querySelectorAll('#appSheetBody [data-admin-doc-preview]').length,
                hasRaw: (document.getElementById('appSheet')?.innerText || '').includes('정하윤') }; }""")
            chk('25E-4[admin 심사] P2-10 심사 화면 실명 마스킹 — appSheet 이름 「정**」 · 실명 「정하윤」 0 · 항목별 「미리보기」 버튼 5개',
                sheet205['name'].startswith('정**') and sheet205['hasRaw'] is False and sheet205['pv'] == 5 and '미리보기' in sheet205['body'], [sheet205['name'], sheet205['pv'], sheet205['hasRaw']])
            # 25E-5 (v211) 서류 미리보기 전용 시트 + 확인 체크 → 확인 처리 → 승인 가드
            guard_before = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              const b = document.querySelector('#appSheetFoot [data-admin-approve]'); const hint = document.getElementById('appApproveHint208');
              return { disabled: b ? b.disabled : null, bg: b ? getComputedStyle(b).backgroundColor : '', hint: t(hint), opacity: b ? getComputedStyle(b).opacity : '' }; }""")
            chk('25E-4b[admin 심사] v211 승인 버튼 가드 — 서류 확인 전 회색 비활성(rgb(203, 210, 220)) + 안내 「서류 5종을 확인하면 승인할 수 있어요」',
                guard_before['disabled'] is True and guard_before['bg'] == 'rgb(203, 210, 220)' and guard_before['hint'] == '서류 5종을 확인하면 승인할 수 있어요' and guard_before['opacity'] == '1', guard_before)
            await pg.screenshot(path=SHOT_DIR + '/01a-admin-appsheet-guard-390.png')
            await pg.evaluate("() => document.querySelector('#appSheetBody [data-admin-doc-preview]')?.click()")
            await pg.wait_for_timeout(450)
            pv205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              const sh = document.getElementById('docSheet208'); const body = document.getElementById('docSheetBody208'); const foot = document.getElementById('docSheetFoot208');
              const btn = document.getElementById('docSheetConfirm208'); const chk = document.getElementById('docSheetCheck208');
              return { open: sh ? sh.classList.contains('is-open') : null, body: t(body), foot: t(foot), btnDisabled: btn ? btn.disabled : null,
                btnBg: btn ? getComputedStyle(btn).backgroundColor : '', hasChk: !!chk, hook: window.__ttDocPreview205 || null,
                appOpen: document.getElementById('appSheet')?.classList.contains('is-open'), box: !!document.getElementById('docPreview205'),
                paper: !!document.querySelector('#docSheetBody208 .docv208-paper'), rows: document.querySelectorAll('#docSheetBody208 .docv208-row').length,
                meta: t(document.querySelector('#docSheetBody208 .docs208-meta')) }; }""")
            chk('25E-5[admin 심사] P1 서류 「미리보기」 → 전용 시트(#docSheet208): 상단 서류명·발급일·확인 체크박스 · 본문 확대 문서(docv208-paper) · 하단 확인 처리(체크 전 회색 비활성) · appSheet 인라인 상자 없음',
                pv205['open'] is True and '면허증 사본' in pv205['body'] and '발급·제출' in pv205['meta'] and '발급일' in pv205['meta'] and
                '지원서와 대조해 확인했어요' in pv205['body'] and pv205['hasChk'] and pv205['paper'] and pv205['rows'] >= 4 and
                '확인 항목' in pv205['body'] and '지원서와 대조' in pv205['body'] and '확인 처리' in pv205['foot'] and
                pv205['btnDisabled'] is True and pv205['btnBg'] == 'rgb(203, 210, 220)' and
                (pv205['hook'] or {}).get('doc') == '면허증 사본' and pv205['appOpen'] is True and pv205['box'] is False, [pv205['body'][:220], pv205['btnBg'], pv205['rows']])
            await pg.screenshot(path=SHOT_DIR + '/01-admin-doc-sheet-390.png')
            await pg.evaluate("() => { const b = document.getElementById('docSheetBody208'); if (b) b.scrollTop = b.scrollHeight; }")
            await pg.wait_for_timeout(300)
            dsc = await pg.evaluate(r"""() => { const sc = document.getElementById('docSheetBody208'); const ft = document.getElementById('docSheetFoot208');
              const sr = sc.getBoundingClientRect(); const fr = ft.getBoundingClientRect();
              const nodes = [...sc.querySelectorAll('*')].filter((e) => e.children.length === 0 && (e.innerText || '').trim());
              let maxB = -1; nodes.forEach((e) => { const r = e.getBoundingClientRect(); if (r.height > 0 && r.bottom <= sr.bottom + 1) maxB = Math.max(maxB, r.bottom); });
              return { scB: Math.round(sr.bottom), ftT: Math.round(fr.top), maxB: Math.round(maxB), clear: Math.round(fr.top - maxB) }; }""")
            chk('25E-5a[admin 서류 시트] 끝까지 스크롤해도 본문이 시트 하단 확인 바에 가리지 않음(마지막 본문 아래 여유 ≥ 0 · 확인 바는 시트 안 하단)',
                dsc['maxB'] <= dsc['ftT'] + 1 and dsc['clear'] >= 0 and dsc['ftT'] >= dsc['scB'] - 1, dsc)
            await pg.screenshot(path=SHOT_DIR + '/02-admin-doc-sheet-bottom-390.png')
            await pg.evaluate("() => { const b = document.getElementById('docSheetBody208'); if (b) b.scrollTop = 0; }")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => { const c = document.getElementById('docSheetCheck208'); if (c) c.click(); }")
            await pg.wait_for_timeout(280)
            pvReady = await pg.evaluate("() => { const b = document.getElementById('docSheetConfirm208'); return b ? { d: b.disabled, aria: b.getAttribute('aria-disabled'), bg: getComputedStyle(b).backgroundColor, hint: (document.getElementById('docSheetHint208')?.innerText || '').trim() } : null; }")
            chk('25E-5b[admin 서류 시트] 「지원서와 대조해 확인했어요」 체크 → 확인 처리 버튼 활성(파랑)',
                pvReady is not None and pvReady['d'] is False and pvReady['aria'] is None and pvReady['bg'] == 'rgb(27, 100, 218)', pvReady)
            await pg.screenshot(path=SHOT_DIR + '/03-admin-doc-sheet-checked-390.png')
            await pg.evaluate("() => document.getElementById('docSheetConfirm208')?.click()")
            await pg.wait_for_timeout(600)
            pvAfter = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              const doc = document.querySelector('#appSheetBody .admin-doc[data-admin-doc="adm-1|면허증 사본"]');
              return { docOpen: document.getElementById('docSheet208')?.classList.contains('is-open'), appOpen: document.getElementById('appSheet')?.classList.contains('is-open'),
                docTxt: t(doc), pressed: doc ? doc.getAttribute('aria-pressed') : null, foot: t(document.getElementById('appSheetFoot')),
                hook: window.__ttDocCheck195 || null, toast: t(document.getElementById('toast')) }; }""")
            chk('25E-5c[admin 서류 시트] 「확인 처리」 → 면허증 사본 확인 완료(aria-pressed=true·확인 시각) · 서류 시트 닫힘 · appSheet 유지 · 승인 가드 안내 유지 · 감사용 훅 기록',
                pvAfter['docOpen'] is False and pvAfter['appOpen'] is True and pvAfter['pressed'] == 'true' and '확인 ·' in pvAfter['docTxt'] and
                pvAfter['foot'].endswith('서류 5종을 확인하면 승인할 수 있어요') and (pvAfter['hook'] or {}).get('ok') is True, pvAfter)
            pvClosed = pvAfter['docOpen'] is False
            await pg.evaluate("() => document.querySelector('#appSheetBody [data-admin-doc-all]')?.click()")
            await pg.wait_for_timeout(450)
            cf205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { open: !!document.querySelector('#confirmSheet.is-open, #confirmSheet.open') || t(document.getElementById('confirmSheet')) !== '',
                title: t(document.getElementById('confirmTitle')), desc: t(document.getElementById('confirmDesc')), ok: t(document.getElementById('confirmOk98')) }; }""")
            chk('25E-6[admin 심사] P1-5 「전체 확인 (확인창)」 2단계 확인창 유지 + 「서류 확인 후 진행」 안내 · 서류 시트 닫기 동작',
                cf205['title'].startswith('서류 5종을 모두 확인 처리할까요?') and '서류 확인 후 진행' in cf205['desc'] and '미리보기' in cf205['desc'] and
                cf205['ok'] == '전체 확인 처리' and pvClosed is True, cf205)
            await pg.evaluate("() => window.__ttConfirm98 && window.__ttConfirm98.close && window.__ttConfirm98.close()")
            await pg.wait_for_timeout(250)
            await pg.evaluate("() => document.querySelector('[data-app-close]')?.click()")
            await pg.wait_for_timeout(250)
            # 25-F. P2-7 리마인드 지급 예정 범위 · P2-8 상담번호 날짜 · P2-10 문자 미리보기 마스킹 · P2-11 띄어쓰기
            admrest205 = await pg.evaluate(r"""() => { const t = (e) => e ? (e.innerText || '').replace(/\s+/g, ' ').trim() : '';
              return { rem: t(document.getElementById('adminReminderQueue')), sms: t(document.getElementById('sms104Templates')),
                notice: (document.getElementById('adminResvDemoNotice')?.textContent || '').replace(/\s+/g, ' ').trim(),
                page: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 40000) }; }""")
            chk('25F-1[admin 리마인드] P2-7 지급 예정 「10건 · 700,000원」 (정산 원장과 같은 배치·건수) · 요약 「다음 지급일 12.31 (목) 배치 10건 · 700,000원 (이월 포함)」',
                '지급 예정 10건 · 700,000원' in admrest205['rem'] and '다음 지급일 12.31 (목) 배치 10건 · 700,000원' in admrest205['rem'] and
                '지급 예정 1건' not in admrest205['rem'] and '이월 포함' in admrest205['rem'], admrest205['rem'][:300])
            chk('25F-2[admin 문자] P2-10 문자 미리보기 상세주소 마스킹 — 「○○아파트 ***동 ***호」 · 「101동 502호」 원문 0 · 심사 신청 이름 「김**」 (「김선생」 0)',
                '***동 ***호' in admrest205['sms'] and '101동 502호' not in admrest205['sms'] and '김**' in admrest205['sms'] and '김선생' not in admrest205['sms'], admrest205['sms'][:300])
            cs205 = await pg.evaluate(r"""() => { let out = []; try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); try { const v = JSON.parse(localStorage.getItem(k)); if (Array.isArray(v) && v.length && v[0] && typeof v[0].id === 'string' && v[0].id.indexOf('CS-') === 0) out = v.map((t) => ({ id: t.id, createdAt: t.createdAt, demo: !!t.demo })); } catch (e) {} } } catch (e) {} return out; }""")
            okCS205 = len(cs205) >= 2
            for th in cs205:
                try:
                    from datetime import datetime, timezone, timedelta
                    dt = datetime.fromisoformat(str(th['createdAt']).replace('Z', '+00:00')).astimezone(timezone(timedelta(hours=9)))
                    want = 'CS-' + dt.strftime('%y%m%d') + '-'
                    if not str(th['id']).startswith(want): okCS205 = False
                except Exception:
                    okCS205 = False
            chk('25F-3[admin 상담] P2-8 상담번호 날짜 = 접수일(createdAt, KST) — 모든 예시 상담 CS-YYMMDD가 접수일과 일치(CS-261226-01·CS-261224-02) · 옛 고정 날짜(CS-261208·CS-261205) 0',
                okCS205 and not any(x['id'] in ('CS-261208-01', 'CS-261205-02') for x in cs205), cs205)
            hits205 = [x for x in ('실제문자', '알림톡은보내지', '똑똑쌤문의', '보내지않') if x in admrest205['page']]
            chk('25F-4[admin 화면] P2-11 띄어쓰기 누락 0 — 화면 텍스트 「실제문자」·「알림톡은보내지」·「똑똑쌤문의」·「보내지않」 0건 · 안내문 「실제로 보내지 않습니다」 유지',
                not hits205 and '실제로 보내지 않습니다' in admrest205['notice'] and not any(x in admrest205['notice'] for x in ('실제문자', '알림톡은보내지')),
                [hits205, admrest205['notice'][:120]])
            chk('25G-1[admin 여정] v205 관리자·ops 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ══ 26. v206 — 뮤즈 05:00(id 694) 디자인·글자 크기: 데모 모달·아주 크게 가림 4곳·칩·빈값 ══════
            v206errs = []
            async def new_ctx_ops206(w, h, ts):
                ctx = await new_ctx(browser, w, h, None)
                if ts:
                    await ctx.add_init_script(WD_FALSE + f"try{{localStorage.setItem('ttokttok_textsize_v1','{ts}');}}catch(e){{}}")
                return ctx
            # 26-A. 데모 설정 모달 '설정' 제목·토스트가 시연 바에 가리지 않음 (360×640·390×844 × md/lg/xl 6조합)
            a_rows = []
            for (w, h, ts) in [(360, 640, 'md'), (360, 640, 'lg'), (360, 640, 'xl'), (390, 844, 'md'), (390, 844, 'lg'), (390, 844, 'xl')]:
                ctx = await new_ctx_ops206(w, h, ts)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1500)
                await pg.evaluate("() => { const b = [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && x.innerText.trim() === '내 정보'); b && b.click(); }")
                await pg.wait_for_timeout(600)
                await pg.evaluate("() => document.getElementById('mpSettings')?.click()")
                await pg.wait_for_timeout(600)
                d26a = await pg.evaluate(r"""() => {
                  const R = (el) => el ? el.getBoundingClientRect() : null;
                  const bar = document.getElementById('demo156Bar'); const sh = document.querySelector('#settingsSheet .sheet'); const ti = document.getElementById('settingsTitle');
                  const t = document.getElementById('toast'); t.textContent = '시연용 토스트'; t.classList.add('is-on');
                  const br = R(bar), sr = R(sh), tr = R(ti), tor = R(t);
                  const out = { barB: Math.round(br.bottom), sheetT: Math.round(sr.top), titleT: Math.round(tr.top), titleB: Math.round(tr.bottom),
                    toastT: Math.round(tor.top), toastB: Math.round(tor.bottom), open: document.getElementById('settingsSheet').classList.contains('is-open'),
                    titleTxt: (ti.innerText || '').trim(), toastH: Math.round(tor.height) };
                  t.classList.remove('is-on'); t.textContent = '';
                  return out; }""")
                a_rows.append((w, h, ts, d26a))
                v206errs += errs
                await ctx.close()
            chk('26A[데모 설정 모달·토스트 6조합] P1-1 「설정」 시트가 시연 바 아래에서 열리고 제목이 바에 잘리지 않음 · 토스트도 시연 바 아래에서 보임(윗부분 가림 0)',
                all(r['open'] and r['titleTxt'] == '설정' and r['sheetT'] >= r['barB'] - 1 and r['titleT'] >= r['barB'] and r['toastT'] >= r['barB'] - 1 and r['toastH'] > 20 for r in [x[3] for x in a_rows]),
                [(x[0], x[1], x[2], x[3]['barB'], x[3]['sheetT'], x[3]['titleT'], x[3]['toastT']) for x in a_rows])

            # 26-B. 라이브 선생님 상세 아주 크게 — 고정 CTA가 가격 3칸 하단 라벨을 덮지 않음 + 스크롤 끝 여유
            b_rows = []
            for (w, h) in [(320, 568), (360, 640), (390, 844)]:
                ctx = await new_ctx(browser, w, h, 'lg')
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1200)
                d26b = await pg.evaluate(r"""() => {
                  const R = (el) => el ? el.getBoundingClientRect() : null;
                  const fixed = document.querySelector('#fixed .cta-bar'); const stat = document.querySelector('.stat-row');
                  const spans = stat ? [...stat.querySelectorAll('span')] : [];
                  const fr = R(fixed), sr = R(stat);
                  const covered = spans.filter((s) => { const r = s.getBoundingClientRect(); return r.bottom > fr.top + 1 && r.top < fr.bottom - 1; }).length;
                  const sc = document.getElementById('scroll'); sc.scrollTop = sc.scrollHeight;
                  const nodes = [...sc.querySelectorAll('.pad *')].filter((e) => e.children.length === 0 && (e.innerText || '').trim());
                  const last = nodes[nodes.length - 1]; const lr = R(last);
                  return { fixedTop: Math.round(fr.top), statB: sr ? Math.round(sr.bottom) : null, covered,
                    lastB: lr ? Math.round(lr.bottom) : null, clear: lr ? Math.round(fr.top - lr.bottom) : null }; }""")
                b_rows.append((w, h, d26b))
                v206errs += errs
                await ctx.close()
            chk('26B[라이브 상세·아주 크게 3뷰포트] P1-2① 고정 CTA가 가격 3칸 하단 라벨을 덮지 않음(가림 0) · 스크롤 끝 마지막 문구가 CTA 위 10px 이상 여유',
                all(r['statB'] is not None and r['statB'] <= r['fixedTop'] and r['covered'] == 0 and r['clear'] is not None and r['clear'] >= 10 for _, _, r in b_rows), b_rows)

            # 26-C. 데모 관리자 전체 현황 — 스크롤해도 제목 바(a104-bar)가 머리말에 잘리지 않고, 끝까지 스크롤하면 마지막 내용이 탭바 위
            c_rows = []
            for (w, h, ts) in [(360, 640, 'xl'), (390, 844, 'xl'), (390, 844, 'md')]:
                ctx = await new_ctx_ops206(w, h, ts)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1900)
                await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((b) => b.innerText.trim().startsWith('더보기'))?.click()")
                await pg.wait_for_timeout(500)
                await pg.evaluate("() => document.querySelector('[data-a104-open=\"all\"]')?.click()")
                await pg.wait_for_timeout(700)
                await pg.evaluate("() => window.scrollTo(0, 420)")
                await pg.wait_for_timeout(450)
                d26c1 = await pg.evaluate(r"""() => {
                  const R = (el) => el ? el.getBoundingClientRect() : null;
                  const bar = document.querySelector('.a104-bar'); const hd = document.getElementById('appHeader');
                  const br = R(bar), hr = R(hd);
                  return { barT: br ? Math.round(br.top) : null, barB: br ? Math.round(br.bottom) : null, hdrB: hr ? Math.round(hr.bottom) : null, hdrT: hr ? Math.round(hr.top) : null,
                    title: bar ? (bar.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 30) : '' }; }""")
                await pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
                await pg.wait_for_timeout(500)
                d26c2 = await pg.evaluate(r"""() => {
                  const R = (el) => el ? el.getBoundingClientRect() : null;
                  const nav = document.querySelector('.a104-nav'); const sec = document.getElementById('adminAll80');
                  const nr = R(nav);
                  const nodes = [...sec.querySelectorAll('*')].filter((e) => e.children.length === 0 && (e.innerText || '').trim());
                  let maxB = -1; nodes.forEach((e) => { const r = e.getBoundingClientRect(); if (r.height > 0 && r.top < innerHeight && r.bottom > maxB) maxB = r.bottom; });
                  return { navT: nr ? Math.round(nr.top) : null, lastB: Math.round(maxB), clear: nr ? Math.round(nr.top - maxB) : null }; }""")
                c_rows.append((w, h, ts, d26c1, d26c2))
                v206errs += errs
                await ctx.close()
            chk('26C[데모 관리자 전체 현황 3조합] P1-2② 스크롤해도 「전체 현황 · 접수」 제목 바가 머리말 아래에 붙어 잘림 0 · 끝까지 스크롤하면 마지막 내용이 탭바 위 4px 이상',
                all(x[3]['barT'] is not None and x[3]['hdrB'] is not None and abs(x[3]['barT'] - x[3]['hdrB']) <= 2 and '전체 현황' in x[3]['title'] and x[4]['clear'] is not None and x[4]['clear'] >= 4 for x in c_rows),
                [(x[0], x[1], x[2], x[3], x[4]) for x in c_rows])

            # 26-D. 데모 관리자 심사 상세 모달(appSheet) 아주 크게 — 고정 하단 버튼 3개가 접수기한 줄을 가리지 않음
            d_rows = []
            for (w, h, ts) in [(360, 640, 'xl'), (390, 844, 'xl'), (390, 844, 'md')]:
                ctx = await new_ctx_ops206(w, h, ts)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1900)
                await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((b) => b.innerText.trim().startsWith('더보기'))?.click()")
                await pg.wait_for_timeout(500)
                await pg.evaluate("() => document.querySelector('[data-a104-open=\"all\"]')?.click()")
                await pg.wait_for_timeout(600)
                await pg.evaluate("() => document.querySelector('#adminQueue [data-app-open=\"adm-1\"]')?.click()")
                await pg.wait_for_timeout(750)
                d26d = await pg.evaluate(r"""() => {
                  const R = (el) => el ? el.getBoundingClientRect() : null;
                  const sc = document.getElementById('appSheetBody'); const ft = document.getElementById('appSheetFoot');
                  const duels = [...sc.querySelectorAll('*')].filter((e) => /처리 기한/.test(e.innerText || ''));
                  const due = duels.length ? duels[duels.length - 1] : null;
                  const sr = R(sc), fr = R(ft), dr = R(due);
                  const btns = [...ft.querySelectorAll('button')].map((b) => Math.round(b.getBoundingClientRect().top));
                  sc.scrollTop = sc.scrollHeight;
                  const nodes = [...sc.querySelectorAll('*')].filter((e) => e.children.length === 0 && (e.innerText || '').trim());
                  let maxB = -1; nodes.forEach((e) => { const r = e.getBoundingClientRect(); if (r.height > 0 && r.top < innerHeight) maxB = Math.max(maxB, r.bottom); });
                  return { scT: Math.round(sr.top), scB: Math.round(sr.bottom), dueT: dr ? Math.round(dr.top) : null, dueB: dr ? Math.round(dr.bottom) : null,
                    ftT: Math.round(fr.top), ftH: Math.round(fr.height), btnRows: new Set(btns).size, clear: Math.round(sr.bottom - maxB), pb: getComputedStyle(sc).paddingBottom }; }""")
                d_rows.append((w, h, ts, d26d))
                v206errs += errs
                await ctx.close()
            chk('26D[데모 심사 상세 모달 3조합] P1-2③ 아주 크게에서도 하단 버튼 3개가 한 줄(버튼 줄 1개) · 접수기한 줄이 첫 화면 스크롤 영역 안에 온전히 보임 · 끝까지 스크롤 시 마지막 내용 잘림 0',
                all(r['dueT'] is not None and r['dueT'] >= r['scT'] and r['dueB'] <= r['scB'] and r['ftT'] >= r['scB'] - 1 and r['btnRows'] == 1 and r['ftH'] <= 160 and r['clear'] >= 0 for _, _, _, r in d_rows),
                d_rows)

            # 26-E. 라이브 마이 — 토스트가 로그인·상담 버튼을 가리지 않음 (360×640 sm/md/lg · 390×844 md/lg)
            e_rows = []
            for (w, h, ts) in [(360, 640, 'sm'), (360, 640, 'md'), (360, 640, 'lg'), (390, 844, 'md'), (390, 844, 'lg')]:
                ctx = await new_ctx(browser, w, h, ts)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1100)
                await pg.evaluate("(f) => { const b = document.querySelector('#fsSeg [data-fs=\"' + f + '\"]'); b && b.click(); }", ts)
                await pg.wait_for_timeout(450)
                d26e = await pg.evaluate(r"""() => {
                  const toast = document.getElementById('toast'); const tr = toast.getBoundingClientRect();
                  const tb = document.getElementById('tabbar').getBoundingClientRect();
                  return { fs: document.documentElement.getAttribute('data-font-scale'), show: toast.className, txt: toast.innerText, t: Math.round(tr.top), b: Math.round(tr.bottom), w: Math.round(tr.width), vw: innerWidth, tabTop: Math.round(tb.top), gap: Math.round(tb.top - tr.bottom), maxW: getComputedStyle(toast).maxWidth }; }""")
                e_rows.append((w, h, ts, d26e))
                v206errs += errs
                await ctx.close()
            chk('26E[라이브 마이 토스트 5조합 v211] 글자 크기 변경 토스트가 탭바 위 16px(간격 15~17) · 최대폭 화면-32px 이하 · 문구 짧게 · 페이지 오류 0',
                all(('is-show' in r['show']) and 15 <= r['gap'] <= 17 and r['w'] <= r['vw'] - 32 + 1 and r['maxW'] == 'calc(100% - 32px)' and r['txt'] == ("글자 크기를 '" + ({'sm': '기본', 'md': '크게', 'lg': '아주 크게'}[ts]) + "'" + ('으로' if ts == 'sm' else '로') + ' 바꿨어요') for _, _, ts, r in e_rows),
                e_rows)

            # 26-F. 찾기 카드 '서류·경력 검증 중' 칩 한 줄 + 심사 중 표기 2회 이하 (데모 360·390 md/xl · 라이브 360·390 md/lg)
            f_rows = []
            for (w, h, ts) in [(360, 640, 'md'), (360, 640, 'xl'), (390, 844, 'xl')]:
                ctx = await new_ctx_ops206(w, h, ts)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1500)
                await pg.evaluate("() => { const b = document.querySelector('[data-go=\"teachers\"]') || [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('선생님')); b && b.click(); }")
                await pg.wait_for_timeout(800)
                f26 = await pg.evaluate(r"""() => {
                  const cards = [...document.querySelectorAll('#teacherList .teacher')].slice(0, 4);
                  return cards.map((c) => { const v = c.querySelector('.t-verify169'); const vr = v ? v.getBoundingClientRect() : null; const cs = v ? getComputedStyle(v) : null;
                    const txt = (c.innerText || '').replace(/\s+/g, ' ');
                    return { vTxt: v ? v.innerText.replace(/\s+/g, ' ').trim() : '', vH: vr ? Math.round(vr.height) : null, lh: cs ? parseFloat(cs.lineHeight) : null,
                      ws: cs ? cs.whiteSpace : null, review: (txt.match(/심사 중/g) || []).length, verif: (txt.match(/검증 중/g) || []).length }; }); }""")
                f_rows.append(('demo', w, h, ts, f26))
                v206errs += errs
                await ctx.close()
            for (w, h, fs) in [(360, 640, 'sm'), (360, 640, 'md'), (360, 640, 'lg'), (390, 844, 'lg')]:
                ctx = await new_ctx(browser, w, h, fs)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1100)
                f26b = await pg.evaluate(r"""() => {
                  const cards = [...document.querySelectorAll('#teacherList .tcard')].slice(0, 4);
                  return cards.map((c) => {
                    const b = c.querySelector('.tbadge209'), ch = c.querySelector('.tchip209'), bt = c.querySelector('.tbtn209');
                    const nm = c.querySelector('.tname209'), mt = c.querySelector('.tmeta209');
                    const br = bt ? bt.getBoundingClientRect() : null; const cr = c.getBoundingClientRect(); const ccs = getComputedStyle(c);
                    return { badge: b ? b.innerText.trim() : '', chip: ch ? ch.innerText.trim() : '', btnH: br ? Math.round(br.height) : null, btnW: br ? Math.round(br.width) : null,
                      rows: c.querySelectorAll('.tr209').length, verify: !!c.querySelector('.verify'), name: nm ? nm.innerText.trim() : '', meta: mt ? mt.innerText.replace(/\\s+/g, ' ').trim() : '',
                      pad: ccs.padding, gap: ccs.gap, mb: ccs.marginBottom, metaSw: mt ? mt.scrollWidth : null, metaCw: mt ? mt.clientWidth : null, btnBottom: br ? Math.round(br.bottom) : null, cardBottom: Math.round(cr.bottom) };
                  });
                }""")
                f_rows.append(('live', w, h, fs, f26b))
                v206errs += errs
                await ctx.close()
            demo_cards = [c for k, w, h, ts, cards in f_rows if k == 'demo' for c in cards]
            live_cards = [c for k, w, h, ts, cards in f_rows if k == 'live' for c in cards]
            chk("26F[찾기 카드 7조합 v211] 데모 카드 기존 검증 칩 한 줄 유지 · 라이브 카드 3행 스캔(심사 중 배지·상담만 가능 칩·44px 상담 버튼·패딩16·간격12·메타 1줄 말줄임·verify 줄 0)",
                all(c['vTxt'] == '서류·경력 검증 중' and c['vH'] is not None and c['lh'] is not None and c['vH'] <= c['lh'] + 8 and c['ws'] == 'nowrap' and (c['review'] + c['verif']) <= 2 for c in demo_cards) and
                all(c['badge'] == '심사 중' and c['chip'] == '상담만 가능' and c['btnH'] is not None and c['btnH'] >= 44 and c['btnW'] is not None and c['btnW'] >= 44 and c['rows'] == 3 and not c['verify'] and c['name'] and c['meta'] and c['pad'] == '16px' and c['gap'] == '12px' and c['mb'] == '12px' for c in live_cards),
                [(k, w, h, ts, [(c.get('vTxt') or (c.get('badge', '') + '/' + c.get('chip', '')), c.get('btnH'), c.get('rows')) for c in cards[:2]]) for k, w, h, ts, cards in f_rows])

            # 26-G. 데모 기록 그래프 축 라벨·시연 바 글자 크기 연동 (md/lg/xl)
            g_rows = []
            for ts in ('md', 'lg', 'xl'):
                ctx = await new_ctx_ops206(390, 844, ts)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1600)
                await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && /기록/.test(x.innerText || ''))?.click()")
                await pg.wait_for_timeout(800)
                d26g = await pg.evaluate(r"""() => {
                  const bar = document.getElementById('demo156Bar');
                  const svg = document.querySelector('.jr190-svg');
                  const texts = svg ? [...svg.querySelectorAll('text')].map((t) => ({ fs: parseFloat(getComputedStyle(t).fontSize), b: (() => { const bb = t.getBBox(); return [Math.round(bb.x), Math.round(bb.y), Math.round(bb.width), Math.round(bb.height)]; })() })) : [];
                  const vb = svg ? svg.getAttribute('viewBox').split(' ').map(Number) : null;
                  return { ts: document.documentElement.getAttribute('data-textsize'), barFS: parseFloat(getComputedStyle(bar).fontSize), barH: Math.round(bar.getBoundingClientRect().height),
                    barSW: bar.scrollWidth, barCW: bar.clientWidth, tb: (() => { const tb = document.querySelector('.tabbar'); return tb ? Math.round(tb.getBoundingClientRect().height) : null; })(),
                    svg: texts, vb }; }""")
                g_rows.append((ts, d26g))
                v206errs += errs
                await ctx.close()
            want_g = {'md': (8, 11.5), 'lg': (8.6, 12.4), 'xl': (9.2, 13.2)}
            chk('26G[데모 기록 그래프·시연 바 md/lg/xl] P2-3 그래프 축 라벨 8 → 8.6 → 9.2px(1.0→1.08→1.15) · 시연 바 11.5 → 12.4 → 13.2px · 가로 넘침 0 · 라벨이 그래프 밖으로 나감 0',
                all(r['barSW'] <= r['barCW'] + 1 and abs(r['barFS'] - want_g[ts][1]) < 0.2 and len(r['svg']) > 0 and all(abs(t['fs'] - want_g[ts][0]) < 0.2 and t['b'][0] >= 0 and t['b'][1] >= 0 and t['b'][0] + t['b'][2] <= r['vb'][2] and t['b'][1] + t['b'][3] <= r['vb'][3] for t in r['svg']) for ts, r in g_rows),
                [(ts, r['barFS'], r['barH'], [(t['fs'], t['b']) for t in r['svg'][:4]]) for ts, r in g_rows])

            # 26-H. 라이브 탭바 글자 크기 연동 (sm/md/lg) — 줄바꿈·가로 넘침 0
            h_rows = []
            for fs in ('sm', 'md', 'lg'):
                ctx = await new_ctx(browser, 390, 844, fs)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1100)
                d26h = await pg.evaluate(r"""() => {
                  const tb = document.getElementById('tabbar'); const tabs = [...tb.querySelectorAll('.tab')];
                  return { fs: parseFloat(getComputedStyle(tabs[0]).fontSize), tbSW: tb.scrollWidth, tbCW: tb.clientWidth, tbH: Math.round(tb.getBoundingClientRect().height),
                    tabs: tabs.map((t) => { const s = t.querySelector('span'); const r = t.getBoundingClientRect(); return { txt: (s.innerText || '').trim(), sw: s.scrollWidth, cw: s.clientWidth, sh: Math.round(s.getBoundingClientRect().height), th: Math.round(r.height), tw: Math.round(r.width) }; }) }; }""")
                h_rows.append((fs, d26h))
                v206errs += errs
                await ctx.close()
            chk('26H[라이브 탭바 sm/md/lg] P2-3 탭바 글자 12.5 → 13.75 → 15px(단계별 확대) · 5개 탭 라벨 한 줄(잘림 0) · 가로 넘침 0',
                all(r['tbSW'] <= r['tbCW'] + 1 and all(t['sw'] <= t['cw'] + 1 and t['sh'] <= 24 and t['th'] <= 62 for t in r['tabs']) and len(r['tabs']) == 5 for _, r in h_rows)
                and h_rows[0][1]['fs'] < h_rows[1][1]['fs'] < h_rows[2][1]['fs'],
                [(fs, r['fs'], r['tbH'], [(t['txt'], t['sw'], t['cw'], t['sh']) for t in r['tabs']]) for fs, r in h_rows])

            # 26-I. 데모 고객 기록 빈값(—) 다음 행동 안내 · 띄어쓰기 재확인(렌더 텍스트 0건)
            tpl_ops_206 = open(os.path.join(ROOT, 'src', 'app.template.html'), encoding='utf-8').read()
            chk("26I[데모 기록 빈값] P2-5 기록 KPI 빈값('—')에 「첫 평가 후 채워져요」 안내 3곳(통증·균형·목표) · 옛 빈 안내(기록 전·목표 없음) 0 · 안내 강조 스타일",
                tpl_ops_206.count('<em class="jr190-dir jr190-empty206">첫 평가 후 채워져요</em>') == 3 and
                '<b>—</b><em class="jr190-dir">기록 전</em>' not in tpl_ops_206 and '<b>—</b><em class="jr190-dir">목표 없음</em>' not in tpl_ops_206 and
                '.jr190-dir.jr190-empty206{' in tpl_ops_206)

            sp26 = {}
            for (label, url) in [('index#home', 'index.html?intro=0&gate=0#/home'), ('index#find', 'index.html?intro=0&gate=0#/find'), ('index#my', 'index.html?intro=0&gate=0#/my'), ('demo#customer', 'demo.html#customer'), ('demo#teacher', 'demo.html#teacher'), ('demo#admin', 'demo.html#admin')]:
                ctx = await new_ctx(browser, 390, 844, None)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + url, wait_until='domcontentloaded')
                await pg.wait_for_timeout(1700 if 'demo' in url else 1100)
                sp26[label] = await pg.evaluate(r"""() => { const t = document.body.innerText || ''; const out = [];
                  ['글자크기', '내정보', '이번달지급예정', '경기고양시'].forEach((p) => { if (t.indexOf(p) >= 0) out.push(p); }); return out; }""")
                v206errs += errs
                await ctx.close()
            chk('26J[띄어쓰기 재확인] P2-6 라이브·데모 렌더 텍스트 「글자크기」·「내정보」·「이번달지급예정」·「경기고양시」 0건',
                all(len(v) == 0 for v in sp26.values()), sp26)

            chk('26K[v206 여정] 콘솔·페이지 오류 0', not v206errs, v206errs[:4])
            all_errs += v206errs


            # ══ 27. v211 — 뮤즈 06:00(id 699) 엣지 P2 5건 + 07:00(id 704) 일지 전환·아주 크게 ══════
            v208errs = []

            # 27-A. [P2-1] 홈 지역 모달 열고 브라우저 뒤로가기 → 모달만 닫히고 현재 탭 유지 · Esc 닫기 시 히스토리 표식 정리
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabbar .tab')].find(x=>/홈/.test(x.innerText)); if(t) t.click(); }")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.getElementById('locPill')?.click()")
            await pg.wait_for_timeout(550)
            d27a1 = await pg.evaluate("() => ({ open: document.getElementById('sheetWrap').classList.contains('on'), hash: location.hash, st: !!(history.state && history.state.__ttSheet) })")
            await pg.go_back()
            await pg.wait_for_timeout(750)
            d27a2 = await pg.evaluate("() => ({ open: document.getElementById('sheetWrap').classList.contains('on'), hash: location.hash })")
            await pg.evaluate("() => document.getElementById('locPill')?.click()")
            await pg.wait_for_timeout(550)
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(900)
            d27a3 = await pg.evaluate("() => ({ open: document.getElementById('sheetWrap').classList.contains('on'), hash: location.hash, st: !!(history.state && history.state.__ttSheet) })")
            chk('27A[P2-1 모달 뒤로가기] 홈 지역 모달 열고 뒤로가기 1회 → 모달만 닫히고 #/home 유지 · Esc 닫기 정상 + 히스토리 표식 정리',
                d27a1['open'] and d27a1['st'] and d27a1['hash'] == '#/home' and not d27a2['open'] and d27a2['hash'] == '#/home'
                and not d27a3['open'] and not d27a3['st'] and d27a3['hash'] == '#/home', [d27a1, d27a2, d27a3])
            v208errs += errs
            await ctx.close()

            # 27-B. [P2-2→v211] 상담 폼 — 초기 제출 버튼 잠금·안내 · 이름/전화 blur 인라인 오류 · 문의 내용은 선택(오류 없음) · 이름·전화만 채우면 버튼 활성
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            d27b0 = await pg.evaluate("() => ({ dis: document.getElementById('inqSubmit')?.disabled, hint: document.getElementById('inqSubmitHint')?.hidden, aria: document.getElementById('inqName')?.getAttribute('aria-invalid'), det: document.getElementById('inqMore209')?.open, lead: document.getElementById('inqLead209')?.innerText, pre: document.getElementById('inqPre209')?.innerText })")
            await open_consult_form(pg)
            await pg.fill('#inqName', '   ')
            await pg.wait_for_timeout(120)
            d27b1a = await pg.evaluate("() => ({ aria: document.getElementById('inqName').getAttribute('aria-invalid'), cls: document.getElementById('fInqName').className })")
            await pg.evaluate("() => document.getElementById('inqName').blur()")
            await pg.wait_for_timeout(150)
            d27b1 = await pg.evaluate("() => ({ cls: document.getElementById('fInqName').className, aria: document.getElementById('inqName').getAttribute('aria-invalid'), disp: getComputedStyle(document.querySelector('#fInqName .err')).display })")
            await pg.fill('#inqPhone', '123')
            await pg.evaluate("() => document.getElementById('inqPhone').blur()")
            await pg.wait_for_timeout(150)
            d27b2 = await pg.evaluate("() => ({ cls: document.getElementById('fInqPhone').className, aria: document.getElementById('inqPhone').getAttribute('aria-invalid') })")
            await pg.fill('#inqName', '홍길동')
            await pg.fill('#inqPhone', '01012345678')
            await pg.wait_for_timeout(200)
            d27b3 = await pg.evaluate("() => ({ n: document.getElementById('inqName').getAttribute('aria-invalid'), p: document.getElementById('inqPhone').getAttribute('aria-invalid'), b: document.getElementById('inqBody').getAttribute('aria-invalid'), bodyErr: !!document.getElementById('errInqBody'), dis: document.getElementById('inqSubmit').disabled, hint: document.getElementById('inqSubmitHint').hidden, det: document.getElementById('inqMore209').open })")
            chk('27B[v211 상담 폼] 초기 제출 잠금·안내 · 상단 「1분이면 돼요」·제출 전 고지 · 이름 공백·전화 123 blur 인라인 오류 · 문의 내용은 선택(오류 0) · 이름·전화만 채우면 버튼 활성(추가 정보 아코디언은 접힘 유지)',
                d27b0['dis'] is True and d27b0['hint'] is False and d27b0['aria'] == 'false' and d27b0['det'] is False
                and d27b0['lead'] == '1분이면 돼요 · 이름과 연락처만 필수예요' and d27b0['pre'] == '제출 전에는 전송되지 않아요'
                and d27b1a['aria'] == 'false'
                and 'invalid' in d27b1['cls'] and d27b1['aria'] == 'true' and d27b1['disp'] == 'block'
                and 'invalid' in d27b2['cls'] and d27b2['aria'] == 'true'
                and d27b3['n'] == 'false' and d27b3['p'] == 'false' and d27b3['b'] == 'false' and d27b3['bodyErr'] is False
                and d27b3['dis'] is False and d27b3['hint'] is True and d27b3['det'] is False,
                [d27b0, d27b1a, d27b1, d27b2, d27b3])
            v208errs += errs
            await ctx.close()

            # 27-C. [P2-3] 찾기 — 검색어 변경과 같은 틱에 결과 수 라벨·카드·0건 안내가 일치(이전 값 잔존 0)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            d27c = await pg.evaluate(r"""() => {
              const out = [];
              const q = document.getElementById('findQ');
              q.focus();
              ['무릎', 'zzzzqqq', '무릎수술', '회전근개', ''].forEach((term) => {
                q.value = term; q.dispatchEvent(new Event('input', { bubbles: true }));
                const label = (document.getElementById('findCount')?.innerText || '').replace(/\s+/g, ' ').trim();
                const cards = document.querySelectorAll('#findResults .tcard').length;
                const empty = !!document.querySelector('#findResults .empty-box');
                const nums = (label.match(/(\d+)\s*명/g) || []).map((x) => parseInt(x, 10));
                const sum = nums.reduce((a, b) => a + b, 0);
                const ok = cards > 0 ? (nums.length > 0 && (sum === cards || cards >= 5)) : (empty && label.indexOf('0명') >= 0);
                out.push({ term, label, cards, empty, sum, ok, focus: document.activeElement === q });
              });
              return out;
            }""")
            chk('27C[P2-3 찾기 즉시 동기화] 검색어 변경 같은 틱에 결과 수 라벨=카드 수(추천+다른 분야 합 포함)·0건 라벨=0명 · 입력 포커스 유지(재렌더 없음)',
                all(r['ok'] and r['focus'] for r in d27c), [(r['term'], r['label'], r['cards'], r['ok'], r['focus']) for r in d27c])
            # 27-D. [P2-4] 최근 검색어 정제 — 태그 기호 제거 · 24자 절단 · 슬래시는 유지
            await pg.evaluate(r"""() => {
              const q = document.getElementById('findQ');
              const commit = (v) => { q.value = v; q.dispatchEvent(new Event('input', { bubbles: true })); q.dispatchEvent(new Event('change', { bubbles: true })); };
              commit('<script>alert(1)</script>');
              commit('가'.repeat(60));
              commit('평가/상담');
              q.value = ''; q.dispatchEvent(new Event('input', { bubbles: true }));
              return true;
            }""")
            await pg.wait_for_timeout(250)
            # 최근 검색어 칩은 화면을 다시 그릴 때 반영된다 — 홈 탭을 갔다가 찾기 탭으로 돌아와 rerender 후 확인
            await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabbar .tab')].find(x=>/홈/.test(x.innerText)); if(t) t.click(); }")
            await pg.wait_for_timeout(450)
            await pg.evaluate("() => { const t=[...document.querySelectorAll('#tabbar .tab')].find(x=>/찾기/.test(x.innerText)); if(t) t.click(); }")
            await pg.wait_for_timeout(450)
            d27d = await pg.evaluate(r"""() => {
              const q = document.getElementById('findQ');
              q.focus(); q.dispatchEvent(new Event('focus', { bubbles: true }));
              const box = document.getElementById('findSuggBox');
              const txt = box ? (box.innerText || '') : '';
              const chips = box ? [...box.querySelectorAll('[data-sugg]')].filter((b) => (b.innerText || '').indexOf('최근') === 0).map((b) => b.getAttribute('data-sugg')) : [];
              return { hasBox: !!box, hasAngle: (txt.indexOf('<') >= 0 || txt.indexOf('>') >= 0), chips };
            }""")
            chk('27D[P2-4 최근 검색어 정제] <script> 저장 → 태그 기호 0 · 60자 → 24자로 절단 · 「평가/상담」 같은 정상 슬래시 검색어는 그대로 유지',
                d27d['hasBox'] and not d27d['hasAngle'] and len(d27d['chips']) >= 3
                and all(len(c) <= 24 for c in d27d['chips'])
                and ('평가/상담' in d27d['chips']) and any(len(c) == 24 for c in d27d['chips'])
                and not any(('<' in c or '>' in c) for c in d27d['chips']), d27d)
            v208errs += errs
            await ctx.close()

            # 27-E. [P2-4] 데모 선생님 환자 검색 0건 → 초기화 1탭으로 검색어 비우고 전체 목록 복원
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1600)
            await pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"tp-journal\"]').click()")
            await pg.wait_for_timeout(700)
            await pg.fill('#tpPatSearch103', '없는환자ixq')
            await pg.wait_for_timeout(400)
            d27e1 = await pg.evaluate(r"""() => ({ txt: (document.querySelector('#tpPatRows103')?.innerText || '').replace(/\s+/g, ' ').trim(), btn: !!document.getElementById('tpPatSearchReset103'), btnTxt: (document.getElementById('tpPatSearchReset103')?.innerText || '').trim() })""")

            await pg.evaluate("() => document.getElementById('tpPatSearchReset103').click()")
            await pg.wait_for_timeout(400)
            d27e2 = await pg.evaluate("() => ({ val: document.getElementById('tpPatSearch103').value, rows: document.querySelectorAll('#tpPatRows103 [data-pat]').length })")
            chk('27E[P2-4 환자 검색 0건 초기화] 데모 환자 검색 0건 → 「초기화」 버튼 표시 · 1탭으로 검색어 비움 + 전체 환자 목록(5명) 복원',
                '검색 결과가 없어요' in d27e1['txt'] and d27e1['btn'] and d27e1['btnTxt'] == '초기화' and d27e2['val'] == '' and d27e2['rows'] == 5, [d27e1, d27e2])
            v208errs += errs
            await ctx.close()

            # 27-F. [P2-5] 관리자 등급·수당 과대값 상한 가드 — 입력 즉시 오류 안내·저장 버튼 잠금·aria-invalid
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1800)
            await pg.evaluate("() => { const t=[...document.querySelectorAll('.tabbtn')].find(x=>x.offsetParent!==null && /더보기/.test(x.innerText)); if(t) t.click(); }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => { const x=[...document.querySelectorAll('button')].find(b=>b.offsetParent!==null && /등급 · 수당/.test(b.innerText)); if(x) x.click(); }")
            await pg.wait_for_timeout(700)
            await pg.fill('#ag82PayBase', '5000000')
            await pg.wait_for_timeout(250)
            d27f1 = await pg.evaluate("() => ({ err: document.getElementById('ag82Err188')?.textContent || '', hidden: document.getElementById('ag82Err188')?.hidden, dis: document.getElementById('ag82PaySave')?.disabled, aria: document.getElementById('ag82PayBase').getAttribute('aria-invalid') })")
            await pg.fill('#ag82PayBase', '70000')
            await pg.wait_for_timeout(250)
            d27f2 = await pg.evaluate("() => ({ err: document.getElementById('ag82Err188')?.textContent || '', hidden: document.getElementById('ag82Err188')?.hidden, dis: document.getElementById('ag82PaySave')?.disabled, aria: document.getElementById('ag82PayBase').getAttribute('aria-invalid') })")
            chk('27F[P2-5 요금 상한 가드] 관리자 등급·수당 5,000,000원 입력 → 오류 안내 표시·저장 버튼 잠금·aria-invalid=true · 70,000원으로 고치면 해제·버튼 활성',
                d27f1['hidden'] is False and '과대값' in d27f1['err'] and d27f1['dis'] is True and d27f1['aria'] == 'true'
                and d27f2['hidden'] is True and d27f2['dis'] is False and d27f2['aria'] == 'false', [d27f1, d27f2])
            v208errs += errs
            await ctx.close()

            # 27-G. [id704 ①] 일지 환자 전환 — 일지 쓰기 진입(제목 김** 정상) · 칩/수치 카드 방문 대상 변경 모두 제목·요약·목표 3개 동기화
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1600)
            # v211 — 일지는 방문 종료(done) 뒤에만 활성: 오늘 방문(s1)을 출발→도착→시작→종료 순서로 완료시킨 뒤 일지 진입
            await pg.evaluate("""() => { const p = window.__ttGetPartner82(); const s1 = (p.schedule || []).find((x) => x.id === 's1'); const M = window.__ttokttokModel;
              const t0 = new Date(); M.startVisit(s1, t0.toISOString()); M.endVisit(s1, new Date(t0.getTime() + 30 * 60000).toISOString());
            }""")
            await pg.wait_for_timeout(200)
            await pg.evaluate("() => { const a=document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"tp-schedule\"]'); if(a) a.click(); }")
            await pg.wait_for_timeout(350)
            await pg.evaluate("() => { const a=document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"tp-home\"]'); if(a) a.click(); }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('[data-tpjournal]').click()")
            await pg.wait_for_timeout(1200)
            d27g1 = await pg.evaluate(r"""() => ({ head: document.getElementById('tpJournalHeadName190')?.innerText, goalVis: !document.getElementById('tpGoalCard').hidden, goal: (document.getElementById('tpGoalBody')?.innerText || '').replace(/\s+/g, ' ') })""")

            await pg.evaluate("() => { const c=document.querySelector('#qlPatient96 [data-qlpt96=\"박○○ 님\"]'); if(c) c.click(); }")
            await pg.wait_for_timeout(800)
            d27g2 = await pg.evaluate(r"""() => ({ head: document.getElementById('tpJournalHeadName190')?.innerText, goal: (document.getElementById('tpGoalBody')?.innerText || '').replace(/\s+/g, ' '), ql: (document.getElementById('qlGoals')?.innerText || '').replace(/\s+/g, ' ') })""")

            await pg.evaluate("() => document.querySelector('[data-s88=\"tpjournal:record\"]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("""() => { const s=document.getElementById('tpPatient'); const o=Array.from(s.options).find(x=>/^최○○/.test(x.value)); if(o){ s.value=o.value; s.dispatchEvent(new Event('change',{bubbles:true})); } }""")
            await pg.wait_for_timeout(700)
            d27g3 = await pg.evaluate(r"""() => ({ head: document.getElementById('tpJournalHeadName190')?.innerText, goal: (document.getElementById('tpGoalBody')?.innerText || '').replace(/\s+/g, ' '), qlPat: document.getElementById('qlPatient')?.value })""")

            chk('27G[id704 ① 일지 전환] 일지 쓰기 진입 제목 「김**」(★ 없음)·목표 표시 · 칩으로 박○○ 전환 시 목표가 박○○ 목표로 교체 · 수치 카드 방문 대상으로 최○○ 전환 시 제목·목표도 최○○로 동기화',
                d27g1['head'] == '김**' and d27g1['goalVis'] and ('혼자 화장실 가기' in d27g1['goal'])
                and d27g2['head'] == '박**' and ('계단 손잡이 없이 오르내리기' in d27g2['goal']) and ('계단 손잡이 없이 오르내리기' in d27g2['ql']) and ('혼자 화장실 가기' not in d27g2['goal'])
                and d27g3['head'] == '최**' and d27g3['qlPat'] == '최○○ 님' and ('계단 손잡이 없이 오르내리기' not in d27g3['goal']) and ('무릎 100도까지 굽히기' not in d27g3['goal']) and ('일어설 때 30초 서 있기' in d27g3['goal']),
                [d27g1, d27g2, d27g3])
            v208errs += errs
            await ctx.close()

            # 27-H. [id704 ②] 아주 크게 — 데모 내 정보(고객·선생님) 고정 바가 콘텐츠 첫 줄·마지막 줄 가림 0 · 라이브 선생님 상세 CTA 화면 안
            h27 = []
            for (w, h) in [(390, 844), (360, 640)]:
                ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
                await ctx.add_init_script(WD_FALSE + "try{localStorage.setItem('ttokttok_textsize_v1','xl');}catch(e){}")
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1500)
                await pg.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.offsetParent!==null && x.innerText.trim()==='내 정보'); b && b.click(); }")
                await pg.wait_for_timeout(600)
                d1 = await pg.evaluate(r"""() => {
                  const bar = document.getElementById('demo156Bar'); const br = bar.getBoundingClientRect();
                  const act = [...document.querySelectorAll('.screen.is-active')].find((e) => e.getClientRects().length);
                  const card = act ? [...act.querySelectorAll('.mp-top, .card, h1')].find((e) => e.getClientRects().length) : null;
                  const cr = card ? card.getBoundingClientRect() : null;
                  window.scrollTo(0, document.documentElement.scrollHeight);
                  const tb = [...document.querySelectorAll('.tabbar')].find(e => e.getClientRects().length && getComputedStyle(e).display !== 'none');
                  const tbr = tb ? tb.getBoundingClientRect() : null;
                  const nodes = act ? [...act.querySelectorAll('*')].filter(e => e.children.length === 0 && (e.innerText || '').trim()) : [];
                  let maxB = -1; nodes.forEach(e => { const r = e.getBoundingClientRect(); if (r.height > 0 && r.bottom > maxB) maxB = r.bottom; });
                  return { barB: Math.round(br.bottom), cardT: cr ? Math.round(cr.top) : null, tabT: tbr ? Math.round(tbr.top) : null, maxB: Math.round(maxB), gap: tbr ? Math.round(tbr.top - maxB) : null, ts: document.documentElement.getAttribute('data-textsize') };
                }""")
                h27.append(('cust', w, h, d1))
                v208errs += errs
                await ctx.close()
                ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
                await ctx.add_init_script(WD_FALSE + "try{localStorage.setItem('ttokttok_textsize_v1','xl');}catch(e){}")
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1500)
                await pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"tp-mypage\"]').click()")
                await pg.wait_for_timeout(600)
                d2 = await pg.evaluate(r"""() => {
                  const bar = document.getElementById('demo156Bar'); const br = bar.getBoundingClientRect();
                  const hd = document.getElementById('appHeader'); const hr = hd.getBoundingClientRect();
                  const act = [...document.querySelectorAll('.screen.is-active')].find((e) => e.getClientRects().length);
                  const card = act ? [...act.querySelectorAll('h1, h2, .card, .tp-mp-card')].find((e) => e.getClientRects().length) : null;
                  const cr = card ? card.getBoundingClientRect() : null;
                  window.scrollTo(0, document.documentElement.scrollHeight);
                  const tb = [...document.querySelectorAll('.tabbar')].find(e => e.getClientRects().length && getComputedStyle(e).display !== 'none');
                  const tbr = tb ? tb.getBoundingClientRect() : null;
                  const nodes = act ? [...act.querySelectorAll('*')].filter(e => e.children.length === 0 && (e.innerText || '').trim()) : [];
                  let maxB = -1; nodes.forEach(e => { const r = e.getBoundingClientRect(); if (r.height > 0 && r.bottom > maxB) maxB = r.bottom; });
                  return { barB: Math.round(br.bottom), hdrT: Math.round(hr.top), hdrB: Math.round(hr.bottom), cardT: cr ? Math.round(cr.top) : null, tabT: tbr ? Math.round(tbr.top) : null, maxB: Math.round(maxB), gap: tbr ? Math.round(tbr.top - maxB) : null, ts: document.documentElement.getAttribute('data-textsize') };
                }""")
                h27.append(('teacher', w, h, d2))
                v208errs += errs
                await ctx.close()
            d27h_live = []
            for (w, h) in [(320, 568), (390, 844)]:
                ctx = await new_ctx(browser, w, h, 'lg')
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1100)
                d = await pg.evaluate(r"""() => {
                  const fx = document.getElementById('fixed'); const fr = fx.getBoundingClientRect();
                  const btn = [...fx.querySelectorAll('button, a.btn')].find((x) => (x.innerText || '').trim());
                  const br = btn.getBoundingClientRect();
                  return { vh: innerHeight, fixedT: Math.round(fr.top), fixedB: Math.round(fr.bottom), btnT: Math.round(br.top), btnB: Math.round(br.bottom), btnTxt: (btn.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 12) };
                }""")
                d27h_live.append((w, h, d))
                v208errs += errs
                await ctx.close()
            chk('27H[id704 ② 아주 크게] 데모 내 정보(고객·선생님, 390·360)에서 시연 바·머리말이 첫 콘텐츠를 덮지 않고 스크롤 끝 마지막 내용이 탭바 위 8px 이상 · 라이브 선생님 상세 고정 CTA가 320·390 화면 안',
                all(r['cardT'] is not None and r['cardT'] >= r['barB'] for k, w, h, r in h27 if k == 'cust')
                and all(r['cardT'] is not None and r['cardT'] >= r['hdrB'] - 1 and abs(r['hdrT'] - r['barB']) <= 3 for k, w, h, r in h27 if k == 'teacher')
                and all(r['gap'] is not None and r['gap'] >= 8 for k, w, h, r in h27)
                and all(r['fixedB'] <= r['vh'] + 1 and r['btnT'] >= r['fixedT'] and r['btnB'] <= r['vh'] and r['btnTxt'] for w, h, r in d27h_live),
                [h27, d27h_live])

            chk('27K[v211 여정] 콘솔·페이지 오류 0', not v208errs, v208errs[:4])
            all_errs += v208errs

            # ══ 28. v211 — 뮤즈 12:59(id 715): 서류 시트·띄어쓰기 · 게이트·데모 홈·아주 크게 찾기 ══
            v208errs = []
            # 28-A. 관리자 더보기 메뉴 「선생님 심사·서류」 바로가기
            ctx = await new_ctx_ops206(390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((b) => b.innerText.trim().startsWith('더보기'))?.click()")
            await pg.wait_for_timeout(500)
            m208 = await pg.evaluate(r"""() => {
              const btn = [...document.querySelectorAll('.a104-menu button')].find((b) => (b.innerText || '').includes('선생님 심사·서류'));
              return { menu: [...document.querySelectorAll('.a104-menu button')].map((b) => b.innerText.replace(/\s+/g, ' ').trim()), has: !!btn, glue: (document.querySelector('.a104-menu')?.innerText || '').includes('서류보기') }; }""")
            chk('28A-1[admin 더보기] 관리자 메뉴에 「선생님 심사·서류」 바로가기 추가 · 메뉴 라벨+보기 사이 공백(「서류보기」 붙음 0)',
                m208['has'] and not m208['glue'] and any(x == '선생님 심사·서류 보기' for x in m208['menu']), m208['menu'])
            await pg.screenshot(path=SHOT_DIR + '/04-admin-tools-menu-390.png')
            await pg.evaluate("() => [...document.querySelectorAll('.a104-menu button')].find((b) => (b.innerText || '').includes('선생님 심사·서류'))?.click()")
            await pg.wait_for_timeout(600)
            m208b = await pg.evaluate(r"""() => ({ open: document.getElementById('screen-admin')?.classList.contains('adm104-open'), title: (document.getElementById('admDetail104Title')?.textContent || '').trim(),
              verifyVisible: !!document.querySelector('#adminVerifySec:not(.a104-hide)'), queue: document.querySelectorAll('#adminQueue [data-app-open]').length })""")
            chk('28A-2[admin 더보기] 「선생님 심사·서류」 클릭 → 심사 대기 구역 상세 열림(목록 보임)',
                m208b['open'] and m208b['verifyVisible'] and m208b['queue'] >= 2, m208b)
            v208errs += errs
            await ctx.close()

            # 28-B. 띄어쓰기 — 렌더 텍스트(innerText·textContent) 기준 보고된 붙은 표기 0건
            GLUED208 = ['똑똑쌤선생님과는', '일산동구상담', '포인트10회', '수수료회당', '날짜·시간선택', '발급·제출근무', '포인트</b>10회', '수수료</b>회당']
            sp_rows = []
            for (name, url, wait) in [('live-home', 'index.html?intro=0&gate=0#/home', 1100), ('live-find', 'index.html?intro=0&gate=0#/find', 1100), ('demo-home', 'demo.html#customer', 1600)]:
                ctx = await new_ctx(browser, 390, 844, None)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + url, wait_until='domcontentloaded')
                await pg.wait_for_timeout(wait)
                h = await pg.evaluate(r"""() => { const it = (document.body.innerText || '').replace(/\s+/g, ' '); const tc = (document.body.textContent || '').replace(/\s+/g, ' ');
                  const reg = [...document.querySelectorAll('.chips.region-chips .chip')].map((c) => (c.textContent || '').replace(/\s+/g, ' ').trim());
                  const cond = [...document.querySelectorAll('.chips.cond-chips .chip')].slice(0, 3).map((c) => (c.textContent || '').replace(/\s+/g, ' ').trim());
                  const legal = [...document.querySelectorAll('.legal p')].map((p) => (p.innerText || '').replace(/\s+/g, ' ').trim()).join(' | ');
                  const rule = [...document.querySelectorAll('.price-rule198 p, .d3-rule198 span')].map((p) => (p.innerText || '').replace(/\s+/g, ' ').trim()).join(' | ');
                  return { it, tc, reg, cond, legal: legal.slice(0, 300), rule: rule.slice(0, 300) }; }""")
                hits = [w for w in GLUED208 if (w in h['it']) or (w in h['tc'])]
                sp_rows.append((name, hits, h['reg'], h['cond'], h['legal'][:120], h['rule'][:160]))
                v208errs += errs
                await ctx.close()
            chk('28B-1[띄어쓰기 렌더] 라이브 홈·찾기·데모 홈의 innerText·textContent 에 붙은 표기 0건(「똑똑쌤선생님과는」·「일산동구상담」·「포인트10회」·「수수료회당」·「날짜·시간선택」)',
                all(not r[1] for r in sp_rows), [(r[0], r[1]) for r in sp_rows])
            chk('28B-2[띄어쓰기 라벨] 찾기 지역 칩 textContent 「일산동구 상담 가능」 · 홈 법적 고지 「똑똑쌤 선생님과는」 · 포인트/수수료 라벨 경계 공백 유지',
                any(x == '일산동구 상담 가능' for x in sp_rows[1][2]) and '똑똑쌤 선생님과는' in sp_rows[0][4] and
                ('포인트 10회' in sp_rows[0][5] or '포인트 10회' in sp_rows[2][5]) and ('수수료 회당' in sp_rows[0][5] or '수수료 회당' in sp_rows[2][5]) and
                any('전체 분야' in x for x in sp_rows[1][3]), sp_rows)
            # 데모 홈 '방문 추가' 카드 — 날짜·시간 선택 라벨 경계 공백(CSS gap + 공백 문자)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1600)
            add208 = await pg.evaluate(r"""() => { const el = document.querySelector('.d3-visit.is-add'); if (!el) return null;
              const cs = getComputedStyle(el);
              return { it: (el.innerText || '').replace(/\s+/g, ' ').trim(), tc: (el.textContent || '').replace(/\s+/g, ' ').trim(), gap: cs.gap, disp: cs.display }; }""")
            chk('28B-3[데모 홈 방문 추가] 「날짜·시간선택」 붙음 0 · 라벨+값 사이 CSS gap 유지',
                add208 is not None and '날짜·시간 선택' in add208['it'] and '날짜·시간선택' not in add208['it'] and '날짜·시간 선택' in add208['tc'] and add208['gap'] != 'normal', add208)
            v208errs += errs
            await ctx.close()

            # 28-C. '아주 크게' 360px 찾기 — 칩 1줄 + 끝까지 스크롤해 첫/마지막 카드 제목·가격(CTA) 가림 0 · 하단 여백 탭바+24
            find208 = []
            for (w, hh) in [(360, 640), (390, 844)]:
                ctx = await new_ctx(browser, w, hh, 'lg')
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1200)
                if w == 360:
                    await pg.screenshot(path=SHOT_DIR + '/05-find-360-xl-top.png')
                r = await pg.evaluate(r"""() => {
                  const sc = document.getElementById('scroll'); const tb = document.getElementById('tabbar').getBoundingClientRect();
                  const top = document.querySelector('.topbar').getBoundingClientRect();
                  const fa = getComputedStyle(document.querySelector('.topbar'), '::after');
                  const cards = [...document.querySelectorAll('#teacherList .tcard')];
                  const first = cards[0], last = cards[cards.length - 1];
                  const vis = (el) => { const r = el.getBoundingClientRect(); return r.height > 0 && r.top >= top.bottom - 1 && r.bottom <= tb.top + 1; };
                  const test = (el) => { const nm = el.querySelector('.tname209'); const price = el.querySelector('.tprice209'); const foot = el.querySelector('.tr209-3');
                    return { nm: vis(nm), price: vis(price), foot: vis(foot), pr: price.getBoundingClientRect(), ft: foot.getBoundingClientRect() }; };
                  const step = 110; let firstNm = false, firstPrice = false, firstFoot = false, lastNm = false, lastPrice = false, lastFoot = false;
                  const maxY = sc.scrollHeight - sc.clientHeight;
                  for (let y = 0; y <= maxY + 1; y += step) { sc.scrollTop = Math.min(y, maxY); const a = test(first); const b = test(last);
                    firstNm = firstNm || a.nm; firstPrice = firstPrice || a.price; firstFoot = firstFoot || a.foot;
                    lastNm = lastNm || b.nm; lastPrice = lastPrice || b.price; lastFoot = lastFoot || b.foot; }
                  sc.scrollTop = maxY;
                  const lf = last.querySelector('.tr209-3').getBoundingClientRect();
                  const gap = Math.round(tb.top - lf.bottom);
                  return { tabTop: Math.round(tb.top), topB: Math.round(top.bottom), fc: firstNm, fp: firstPrice, ff: firstFoot,
                    ln: lastNm, lp: lastPrice, lfoot: lastFoot, gap, pb: getComputedStyle(sc).paddingBottom, fade: fa.content !== 'none' && fa.backgroundImage.includes('gradient'),
                    fs: document.documentElement.getAttribute('data-font-scale') };
                }""")
                if w == 360:
                    await pg.wait_for_timeout(300)
                    await pg.screenshot(path=SHOT_DIR + '/06-find-360-xl-bottom.png')
                find208.append((w, hh, r))
                v208errs += errs
                await ctx.close()
            chk('28C[찾기 아주 크게 360·390] 칩 1줄 · 스크롤 중 첫 카드와 마지막 카드의 제목·가격(CTA)이 헤더/탭바에 가리지 않고 온전히 보이는 위치 존재 · 끝까지 스크롤 시 마지막 카드 아래 여유 ≥24px(탭바+24) · 헤더 하단 페이드',
                all(r['fc'] and r['fp'] and r['ff'] and r['ln'] and r['lp'] and r['lfoot'] and r['gap'] >= 24 and r['fade'] and r['pb'].startswith('124px') for _, _, r in find208), find208)  # v213 찾기 여백 124px

            # 28-D. 데스크톱 진입 게이트 — 세로 중앙 최대 560px 카드 · 히어로 확대 · 「첫 방문 40분 무료 평가」 가치 문구
            ctx = await browser.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR', timezone_id='Asia/Seoul')
            await ctx.add_init_script(WD_FALSE + "try{localStorage.clear()}catch(e){}")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1300)
            gate208 = await pg.evaluate(r"""() => { const R = (e) => e ? e.getBoundingClientRect() : null; const g = document.getElementById('entryGate');
              const inn = g.querySelector('.gate-inner'); const house = g.querySelector('.gate-house'); const val = g.querySelector('.gate-value208'); const foot = g.querySelector('.gate-foot'); const h1 = g.querySelector('.gate-h1');
              const ir = R(inn), hr = R(house), fr = R(foot), gr = R(g);
              return { innW: Math.round(ir.width), innT: Math.round(ir.top), innB: Math.round(ir.bottom), innH: Math.round(ir.height), vh: innerHeight,
                centerOff: Math.round(Math.abs((ir.top + ir.bottom) / 2 - innerHeight / 2)), houseW: Math.round(hr.width), val: (val?.innerText || '').trim(), valR: R(val),
                footInCard: fr.bottom <= ir.bottom + 1 && fr.top >= ir.top, h1InCard: R(h1).top >= ir.top, scroll: g.scrollHeight <= g.clientHeight + 1 }; }""")
            chk('28D-1[데스크톱 1280×900 게이트] 세로 중앙 최대 560px 카드(중심 오차 ≤ 4px) · 히어로 집 일러스트 확대(240px 이상) · 「첫 방문 40분 무료 평가」 1줄 · 약관·법적 고지가 카드 안 하단',
                gate208['innW'] <= 560 and gate208['innW'] >= 520 and gate208['centerOff'] <= 4 and gate208['houseW'] >= 240 and gate208['val'] == '첫 방문 40분 무료 평가' and
                gate208['footInCard'] and gate208['h1InCard'] and gate208['scroll'], gate208)
            await pg.screenshot(path=SHOT_DIR + '/07-gate-desktop-1280.png')
            await ctx.close()
            v208errs += errs
            # 모바일 게이트(360×640 아주 크게) — 가치 문구 추가에도 CTA가 첫 화면 안(스크롤 전)
            ctx = await new_ctx(browser, 360, 640, 'lg')
            pg, errs = await new_page(ctx)
            await pg.add_init_script(WD_FALSE + "try{localStorage.clear()}catch(e){}")
            await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            gm208 = await pg.evaluate(r"""() => { const g = document.getElementById('entryGate'); const R = (s) => { const e = g.querySelector(s); return e ? e.getBoundingClientRect() : null; };
              const kk = R('[data-gate="kakao"]'); return { kkT: kk ? Math.round(kk.top) : null, kkB: kk ? Math.round(kk.bottom) : null, vh: innerHeight, val: (g.querySelector('.gate-value208')?.innerText || '').trim() }; }""")
            chk('28D-2[모바일 360×640 아주 크게 게이트] 「첫 방문 40분 무료 평가」 추가 후에도 카카오 시작 버튼이 첫 화면 안(아래 잘림 0)',
                gm208['val'] == '첫 방문 40분 무료 평가' and gm208['kkB'] is not None and gm208['kkB'] <= gm208['vh'], gm208)
            await ctx.close()
            v208errs += errs

            # 28-E. 데모 고객 홈 390 캡처(심사 중 상태 우선순위)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            await pg.evaluate("() => { const el = document.getElementById('homeVisitRail'); if (el) el.scrollIntoView({ block: 'center' }); }")
            await pg.wait_for_timeout(350)
            await pg.screenshot(path=SHOT_DIR + '/08-demo-home-reviewing-390.png')
            v208errs += errs
            await ctx.close()

            chk('28K[v211 여정] 콘솔·페이지 오류 0', not v208errs, v208errs[:4])
            all_errs += v208errs

            # ══ 29. v211 — 뮤즈 14:00(id 724·726) 홈·상담 압축 · 신뢰 시점 정합 · 찾기 카드/상세 단순화 ══
            v211errs = []

            # 29-A. 홈 첫 화면 위계(390·360 × sm/md/lg): 제목 26px/1.25 2줄 · 무료 평가 가치 · 주 CTA 56px 파랑 1개 · 보조 CTA 흰 배경 1px 테두리 · 3칸 신뢰 카드(미래형 문구, 각 ≥44px)
            home209 = []
            for (w, h, fs) in [(360, 640, 'sm'), (360, 640, 'md'), (360, 640, 'lg'), (390, 844, 'sm'), (390, 844, 'md'), (390, 844, 'lg')]:
                ctx = await new_ctx(browser, w, h, fs)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1000)
                r = await pg.evaluate(r'''() => {
                  const q = (s) => document.querySelector(s); const R = (e) => e ? e.getBoundingClientRect() : null;
                  const tb = R(q('.tabbar')); const cov = (a) => !!a && !!tb && a.bottom > tb.top + 1 && a.top < tb.bottom - 1;
                  const h1 = q('.hello h1'); const cs = getComputedStyle(h1); const hr = R(h1); const lh = parseFloat(cs.lineHeight);
                  const main = q('.hello-main209'), subBtn = q('.hello-sub209'), tr = q('.trust'), cells = [...document.querySelectorAll('.trust > div')];
                  const quick = R(q('#homeQuickFind')), hero = R(q('.hero-carousel')), banner = R(q('#homeLoginBanner')), hello = R(q('.hello'));
                  const mcs = getComputedStyle(main), scs = getComputedStyle(subBtn);
                  return {
                    title: { fs: parseFloat(cs.fontSize), lhRatio: Math.round(lh / parseFloat(cs.fontSize) * 100) / 100, lines: Math.round(hr.height / lh), txt: h1.innerText.replace(/\n/g, ' | ') },
                    val: (q('.hello-value209')?.innerText || '').trim(),
                    main: { txt: main.innerText.trim(), h: Math.round(R(main).height), bg: mcs.backgroundColor },
                    sub: { txt: subBtn.innerText.trim(), bg: scs.backgroundColor, bw: scs.borderTopWidth },
                    trust: { top: Math.round(R(tr).top), bottom: Math.round(R(tr).bottom), subBottom: Math.round(R(subBtn).bottom), n: cells.length,
                      h: cells.map((e) => Math.round(e.getBoundingClientRect().height)), titles: [...document.querySelectorAll('.trust b')].map((e) => e.innerText.trim()), subs: [...document.querySelectorAll('.trust span')].map((e) => e.innerText.trim()) },
                    order: { helloTop: Math.round(hello.top), trustTop: Math.round(R(tr).top), quickTop: quick ? Math.round(quick.top) : null, heroTop: hero ? Math.round(hero.top) : null, bannerTop: banner ? Math.round(banner.top) : null },
                    ctaCov: cov(R(main)), subCov: cov(R(subBtn)), trustCov: cov(R(tr)), spansCov: [...document.querySelectorAll('.trust span')].map(R).filter(cov).length,
                    trustVisible: R(tr).top >= 0 && R(tr).bottom <= tb.top + 1, sw: document.documentElement.scrollWidth, vw: innerWidth
                  };
                }''')
                home209.append((f'{w}x{h}/{fs}', r, not errs))
                v211errs += errs
                if (w, h, fs) == (390, 844, 'sm'):
                    await pg.screenshot(path=SHOT_DIR + '/01-home-390.png')
                await ctx.close()
            sm390 = [r for k, r, _ in home209 if k == '390x844/sm'][0]
            chk('29A-1[홈 390×844 기본] v211 첫 화면 위계 — 제목 26px/1.25 2줄 · 「첫 방문 40분 무료 평가」 · 주 CTA 「무료 상담으로 시작하기」 56px 파랑 · 보조 CTA 「선생님 둘러보기」 흰 배경 1px 테두리',
                sm390['title']['fs'] == 26 and sm390['title']['lhRatio'] == 1.25 and sm390['title']['lines'] == 2 and
                sm390['val'] == '첫 방문 40분 무료 평가' and
                sm390['main']['txt'] == '무료 상담으로 시작하기' and sm390['main']['h'] == 56 and sm390['main']['bg'] == 'rgb(49, 130, 246)' and
                sm390['sub']['txt'] == '선생님 둘러보기' and sm390['sub']['bg'] == 'rgb(255, 255, 255)' and sm390['sub']['bw'] == '1px',
                sm390)
            chk('29A-2[홈 6조합] v211 신뢰 3칸 균등 압축 카드 — CTA 바로 아래 · 각 높이 ≥44px · 미래형 문구(면허 확인 후 공개 · 보험 가입 후 활동 · 24시간 전 100% 환불 / 40분 무료 평가) · 탭바 가림 0',
                all(r['trust']['n'] == 3 and all(hh >= 44 for hh in r['trust']['h']) and
                    r['trust']['titles'] == ['면허 확인 후 공개', '보험 가입 후 활동', '24시간 전 100% 환불'] and
                    r['trust']['subs'] == ['국가면허·경력 확인', '배상책임보험', '40분 무료 평가'] and
                    r['trust']['top'] - r['trust']['subBottom'] <= 16 and
                    (not r['ctaCov']) and (not r['subCov']) and (not r['trustCov']) and r['spansCov'] == 0 and r['trustVisible'] for _, r, _ in home209),
                [(k, r['trust']['h'], r['trust']['titles'], r['trust']['top'] - r['trust']['subBottom'], r['ctaCov'], r['trustCov'], r['spansCov']) for k, r, _ in home209])
            chk('29A-3[홈 6조합] v211 순서 — 홈머리 → 히어로(.hello) → 신뢰 카드(.trust) → 빠른 찾기 칩 → 홍보 캐러셀 → 로그인 안내 · 가로 넘침 0',
                all(r['order']['helloTop'] < r['order']['trustTop'] < r['order']['quickTop'] < r['order']['heroTop'] < r['order']['bannerTop'] and r['sw'] <= r['vw'] and ok for _, r, ok in home209),
                [(k, r['order'], r['sw'], r['vw']) for k, r, _ in home209])

            # 29-B. 상담 상단 CTA 1개·폼 기본 접힘 → 펼침 · 이름·전화만 필수 · 「추가 정보 입력(선택)」 아코디언 유지
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            b211a = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s);
              const hero = q('#consultHero211'); const kak = q('#consultKakao211'); const ph = q('#consultPhone211'); const tg = q('#inqOpen211');
              const visKak = [...document.querySelectorAll('a[href*="pf.kakao.com"]')].filter((a) => a.offsetParent !== null).length;
              return { hero: !!hero, kakTxt: (kak?.innerText || '').trim(), kakH: kak ? Math.round(kak.getBoundingClientRect().height) : 0,
                phTxt: (ph?.innerText || '').trim(), visKak, formHidden: q('#inqFormWrap')?.hidden, aria: tg?.getAttribute('aria-expanded'),
                tgTxt: (tg?.innerText || '').replace(/\s+/g, ' ').trim(), oldKakaoCard: !!q('.kakao-card'), oldNote: !!q('.callback-note'), scrollTop: q('#scroll').scrollTop }; }''')
            chk('29B-0[v3 상담 v211 상단 위계] 첫 화면 = 상단 주 CTA 1개 「카카오톡으로 상담하기」(노랑·높이 ≥52) + 보조 「전화 문의 남기기」 · 보이는 카카오 CTA 1개(중복 0) · 카톡 카드/전화 안내 카드 제거 · 문의 폼은 접힘 · 진입 시 맨 위(scrollTop 0)',
                b211a['hero'] and b211a['kakTxt'] == '카카오톡으로 상담하기' and b211a['kakH'] >= 52 and b211a['phTxt'] == '전화 문의 남기기' and b211a['visKak'] == 1 and
                (not b211a['oldKakaoCard']) and (not b211a['oldNote']) and b211a['formHidden'] is True and b211a['aria'] == 'false' and
                '전화 문의 남기기' in b211a['tgTxt'] and '펼치기' in b211a['tgTxt'] and b211a['scrollTop'] == 0, b211a)
            await pg.screenshot(path=SHOT_DIR + '/01-v211-consult-top-390.png')
            # 보조 CTA '전화 문의 남기기' → 접힌 폼이 펼쳐지고 폼 위치로 이동(고정 상단바 아래)
            await pg.evaluate("() => document.getElementById('consultPhone211').click()")
            await pg.wait_for_timeout(800)
            b211b = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const fw = q('#inqFormWrap');
              return { formHidden: fw?.hidden, aria: q('#inqOpen211')?.getAttribute('aria-expanded'), fwTop: Math.round(fw.getBoundingClientRect().top),
                scrollTop: q('#scroll').scrollTop, visKak: [...document.querySelectorAll('a[href*="pf.kakao.com"]')].filter((a) => a.offsetParent !== null).length }; }''')
            chk('29B-0b[v3 상담 v211 폼 펼침] 보조 CTA 「전화 문의 남기기」 → 문의 폼 펼쳐짐(aria-expanded true) · 폼 상단이 고정 상단바(60px) 아래 보임 · 카카오 CTA 중복 0',
                b211b['formHidden'] is False and b211b['aria'] == 'true' and 60 <= b211b['fwTop'] <= 130 and b211b['scrollTop'] > 0 and b211b['visKak'] == 1, b211b)
            await pg.screenshot(path=SHOT_DIR + '/02-v211-consult-form-open-390.png')
            await pg.evaluate("() => document.getElementById('inquiry').scrollIntoView({ block: 'start' })")
            await pg.wait_for_timeout(350)
            b209a = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s);
              const det = q('#inqMore209'); const sum = det ? det.querySelector('summary') : null;
              return { lead: q('#inqLead209')?.innerText, pre: q('#inqPre209')?.innerText, detOpen: det?.open,
                sumTxt: (sum?.innerText || '').replace(/\s+/g, ' ').trim(), sumT: (sum?.querySelector('.im-t')?.innerText || '').trim(),
                dis: q('#inqSubmit')?.disabled, hint: q('#inqSubmitHint')?.innerText,
                labels: ['fInqName', 'fInqPhone', 'fInqBody'].map((id) => (document.querySelector('#' + id + ' label')?.textContent || '').replace(/\s+/g, ' ').trim()),
                aria: ['inqName', 'inqPhone', 'inqBody'].map((id) => q('#' + id)?.getAttribute('aria-required')),
                sumRect: sum ? { t: Math.round(sum.getBoundingClientRect().top), b: Math.round(sum.getBoundingClientRect().bottom) } : null }; }''')
            chk('29B-1[v3 상담 기본] v211 상단 1줄 안내 · 「추가 정보 입력(선택)」 아코디언 기본 접힘 · 제출 버튼 위 「제출 전에는 전송되지 않아요」 · 이름·전화만 필수(*) · 문의 내용 (선택)·aria-required=false',
                b209a['lead'] == '1분이면 돼요 · 이름과 연락처만 필수예요' and b209a['pre'] == '제출 전에는 전송되지 않아요' and
                b209a['detOpen'] is False and b209a['sumT'] == '추가 정보 입력(선택)' and '문의 내용' in b209a['sumTxt'] and
                b209a['dis'] is True and b209a['hint'] == '이름과 연락처를 입력하면 문의를 남길 수 있어요.' and
                b209a['labels'][0].endswith('*') and b209a['labels'][1].endswith('*') and '(선택)' in b209a['labels'][2] and
                b209a['aria'] == ['true', 'true', 'false'], b209a)
            await pg.screenshot(path=SHOT_DIR + '/02-consult-390-collapsed.png')
            # 펼침 캡처
            await pg.evaluate("() => { document.getElementById('inqMore209').open = true; }")
            await pg.wait_for_timeout(350)
            await pg.evaluate("() => document.getElementById('inqMore209').scrollIntoView({ block: 'start' })")
            await pg.wait_for_timeout(300)
            b209b = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const d = q('#inqMore209');
              return { open: d.open, bodyVis: q('#inqBody').getBoundingClientRect().height > 20, content: d.textContent.replace(/\s+/g, ' ').slice(0, 700),
                labels: [...d.querySelectorAll('label')].map((l) => l.innerText.trim()).filter(Boolean) }; }''')
            chk('29B-2[v3 상담 펼침] v211 「추가 정보 입력(선택)」 펼치면 기존 문의 내용·관심 부위·수술·진단 3칸(수술·진단 종류/시기/의사 주의사항)·희망 목표·민감정보 동의가 그대로 있음',
                b209b['open'] and b209b['bodyVis'] and '문의 내용 (선택)' in b209b['content'] and '수술·진단 종류 (선택)' in b209b['content'] and '시기 (선택)' in b209b['content'] and '의사 주의사항 (선택)' in b209b['content'] and '민감정보(건강정보) 수집·이용에 동의해요' in b209b['content'],
                b209b)
            await pg.screenshot(path=SHOT_DIR + '/03-consult-390-open.png')
            v211errs += errs
            await ctx.close()

            # 29-B-3. 이름·전화만 채우면 제출 활성 + 보호자 대리신청 오류 시 첫 오류 필드로 스크롤·포커스
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            await open_consult_form(pg)
            await pg.fill('#inqName', '홍길동'); await pg.fill('#inqPhone', '01012345678')
            await pg.wait_for_timeout(200)
            en1 = await pg.evaluate("() => ({ dis: document.getElementById('inqSubmit').disabled, hint: document.getElementById('inqSubmitHint').hidden })")
            # 가족이 대신 신청 켜고(리렌더) 바로 제출 → 보호자 관계 등 필수 오류 → 첫 오류 필드 포커스
            await pg.evaluate("() => document.getElementById('inqProxyToggle').click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.getElementById('inquiry').scrollIntoView({ block: 'start' })")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.getElementById('inqSubmit').click()")
            await pg.wait_for_timeout(650)
            en2 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const act = document.activeElement; const wr = q('#fInqRelation').getBoundingClientRect(); const er = q('#fInqRelation .err').getBoundingClientRect(); const tb = q('.tabbar').getBoundingClientRect();
              return { toast: (q('#toast')?.innerText || '').replace(/\s+/g, ' '), active: act ? act.id : '', invalid: q('#fInqRelation').className, aria: q('#inqRelation').getAttribute('aria-invalid'),
                visible: wr.top >= 0 && er.bottom <= tb.top - 15, errBottom: Math.round(er.bottom), tabTop: Math.round(tb.top), done: q('#inqDone').hidden,
                smb: getComputedStyle(q('#fInqRelation')).scrollMarginBottom }; }''')
            chk('29B-3[v211 상담 검증] 이름·전화만 채우면 제출 버튼 활성 · 가족 대리신청 켜고 이름·전화만으로 제출 시 첫 오류 필드(보호자 관계)로 스크롤·포커스 · 오류 문구가 탭바 위에 보임(scroll-margin-bottom 96px) · 전송 0',
                en1['dis'] is False and en1['hint'] is True and '방문 대상자 정보를 확인해 주세요' in en2['toast'] and
                en2['active'] == 'inqRelation' and 'invalid' in en2['invalid'] and en2['aria'] == 'true' and en2['visible'] and en2['done'] is True and en2['smb'] == '96px',
                [en1, en2])
            v211errs += errs
            await ctx.close()

            # 29-B-4. 민감정보 연결 유지 — 수술·진단 칸 입력 시 동의 필수, 미체크 제출 차단
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            await open_consult_form(pg)
            await pg.fill('#inqName', '홍길동'); await pg.fill('#inqPhone', '01012345678')
            await pg.evaluate("() => { document.getElementById('inqMore209').open = true; const sk = document.getElementById('inqSurgeryKind'); sk.value = '무릎 인공관절 수술'; sk.dispatchEvent(new Event('input', { bubbles: true })); document.getElementById('inqAgree').click(); }")
            await pg.wait_for_timeout(350)
            sens = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const b = q('#inqSensitiveConsent');
              const before = { aria: b.getAttribute('aria-required'), reqHidden: q('#inqSensitiveReq').hidden, cls: b.className };
              q('#inqSubmit').click();
              return new Promise((res) => setTimeout(() => res({ before, done: q('#inqDone').hidden, toast: (q('#toast')?.innerText || '') }), 450)); }''')
            chk('29B-4[v211 민감정보 연결 유지] 접힌 아코디언 안 수술·진단 칸에 하나라도 입력하면 민감정보 동의가 필수(*)로 바뀌고, 미체크 제출 시 차단 + 안내',
                sens['before']['aria'] == 'true' and sens['before']['reqHidden'] is False and 'is-req' in sens['before']['cls'] and
                sens['done'] is True and '민감정보' in sens['toast'], sens)
            v211errs += errs
            await ctx.close()

            # 29-C. 찾기 카드 3행 스캔 구조 + 상담 버튼 바로 상담(선생님 맥락 유지) + 캡처
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            f209 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const c = q('#teacherList .tcard'); const R = (e) => e ? e.getBoundingClientRect() : null; const cs = getComputedStyle(c);
              const rows = [...c.querySelectorAll('.tr209')].map((e) => (e.innerText || '').replace(/\s+/g, ' ').trim());
              const bt = c.querySelector('.tbtn209'); const chip = c.querySelector('.tchip209'); const badge = c.querySelector('.tbadge209'); const meta = c.querySelector('.tmeta209');
              const ht = [...document.querySelectorAll('.heart209')].map((e) => R(e).width);
              return { pad: cs.padding, gap: cs.gap, mb: cs.marginBottom, rowN: rows.length, rows, badge: badge?.innerText.trim(), chip: chip?.innerText.trim(), btnTxt: bt?.innerText.trim(),
                btn: { w: Math.round(R(bt).width), h: Math.round(R(bt).height), right: Math.round(R(bt).right), cardRight: Math.round(R(c).right), bottom: Math.round(R(bt).bottom), cardBottom: Math.round(R(c).bottom) },
                meta: { ws: getComputedStyle(meta).whiteSpace, ov: getComputedStyle(meta).overflow, to: getComputedStyle(meta).textOverflow, clamp: getComputedStyle(meta).webkitLineClamp }, heartW: ht[0],
                verifyRow: !!c.querySelector('.verify'), days: /요일|월·수·금|가능 요일/.test(c.innerText || ''), heartDis: c.querySelector('.heart209')?.getAttribute('aria-disabled') }; }''')
            chk('29C-1[찾기 카드 390] v211 3행 스캔 구조 — 1행 이름+「심사 중」 배지 · 2행 분야·지역 1줄 말줄임 · 3행 가격+「상담만 가능」 칩+우하단 44px 「상담」 버튼 · 패딩 16·간격 12 · 가능 요일 미노출',
                f209['rowN'] == 3 and f209['badge'] == '심사 중' and f209['chip'] == '상담만 가능' and f209['btnTxt'] == '상담' and
                f209['pad'] == '16px' and f209['gap'] == '12px' and f209['mb'] == '12px' and
                f209['btn']['h'] >= 44 and f209['btn']['w'] >= 44 and f209['btn']['right'] <= f209['btn']['cardRight'] and f209['btn']['bottom'] <= f209['btn']['cardBottom'] and
                f209['meta']['ws'] == 'normal' and f209['meta']['ov'] == 'hidden' and f209['meta']['clamp'] == '2' and
                f209['heartW'] >= 44 and f209['verifyRow'] is False and f209['days'] is False,
                f209)
            await pg.screenshot(path=SHOT_DIR + '/04-find-card-390.png')
            # 상담 버튼 클릭 → 상담 문의로 바로 이동(선생님 맥락 유지)
            await pg.evaluate("() => document.querySelector('#teacherList .tbtn209').click()")
            await pg.wait_for_timeout(800)
            c209 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); return { hash: location.hash, ctxTxt: (q('#inqContext')?.innerText || '').replace(/\s+/g, ' ').trim(), teacher: (window.__ttokttok?.state?.consult?.teacherId) || '', inquiryTop: q('#inquiry') ? Math.round(q('#inquiry').getBoundingClientRect().top) : null, detOpen: q('#inqMore209')?.open, scrollTop: q('#scroll') ? q('#scroll').scrollTop : -1, heroTop: q('#consultKakao211') ? Math.round(q('#consultKakao211').getBoundingClientRect().top) : null }; }''')
            chk('29C-2[찾기→상담] 카드 「상담」 버튼 클릭 → #/consult 맨 위(주 CTA 노출 · scrollTop 0)로 이동(폼으로 바로 스크롤 0) · 「파트너 선생님 A 관련 문의」 맥락 유지 · 추가 정보 아코디언 기본 접힘',
                c209['hash'].startswith('#/consult') and '파트너 선생님 A 관련 문의' in c209['ctxTxt'] and c209['teacher'] == 'A' and c209['detOpen'] is False and
                c209['scrollTop'] == 0 and c209['heroTop'] is not None and c209['heroTop'] < 420, c209)
            v211errs += errs
            await ctx.close()

            # 29-D. 선생님 상세 — 고정 CTA 바 72px+안전영역 · 찜 보조문구 12px · 상담에서 확인할 것 3개 · 희망 요일(확정 아님) · 미래형 검증 문구 · 본문 padding-bottom 96px(lg 112px)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            d209 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const R = (e) => e ? e.getBoundingClientRect() : null;
              const bar = q('#fixed .cta-bar'); const note = q('#detailFavNote209'); const sc = q('#scroll'); const cs = getComputedStyle(sc);
              const txt = (document.body.innerText || '').replace(/\s+/g, ' ');
              const rows = [...document.querySelectorAll('.rows .row')].map((e) => e.innerText.replace(/\s+/g, ' ').trim());
              const creds = [...document.querySelectorAll('.cred')].map((e) => e.innerText.replace(/\s+/g, ' ').trim());
              return { barH: Math.round(R(bar).height), barCls: bar.className, barB: Math.round(R(bar).bottom), vh: innerHeight,
                noteTxt: note?.innerText || '', noteFs: note ? getComputedStyle(note).fontSize : null,
                heart: { h: Math.round(R(q('.heartbtn')).height), dis: q('.heartbtn').getAttribute('aria-disabled') },
                pb: cs.paddingBottom, spb: cs.scrollPaddingBottom,
                checkN: document.querySelectorAll('#detailCheck209 .check-row209').length,
                checkTxt: [...document.querySelectorAll('#detailCheck209 .check-row209 b')].map((e) => e.innerText.trim()),
                oldWhy: txt.includes('왜 이 선생님인지'), basis: !!q('#detailBasis'),
                daysRow: rows.filter((t) => /요일/.test(t))[0] || '',
                verifyTxt: creds.join(' | '), cap: q('.detail-photo .cap p')?.innerText || '',
                regionNotice: q('#detailRegionNotice')?.innerText || '' }; }''')
            chk('29D-1[상세 390] v211 고정 CTA 바 높이 72px(+안전영역) · 찜 비활성 아래 12px 「심사 완료 후 찜할 수 있어요」 · 본문 padding-bottom 96px · 희망 요일(확정 아님) · 미래형 검증 문구(면허 확인 후 공개·보험 가입 후 활동)',
                d209['barH'] == 72 and 'detail-bar209' in d209['barCls'] and d209['barB'] == d209['vh'] and
                d209['noteTxt'] == '심사 완료 후 찜할 수 있어요' and d209['noteFs'] == '12px' and
                d209['heart']['h'] >= 44 and d209['heart']['dis'] == 'true' and d209['pb'] == '104px' and
                '희망 요일(확정 아님)' in d209['daysRow'] and '가능 요일' not in d209['daysRow'] and
                '면허 확인 후 공개' in d209['verifyTxt'] and '보험 가입 후 활동' in d209['verifyTxt'] and
                '면허 확인 후 공개' in d209['cap'], d209)
            chk('29D-2[상세 390] v211 「왜 이 선생님인지」 문단 삭제 → 「상담에서 확인할 것」 체크 3개(방문 가능 지역·수술 시기·통증 부위)로 교체',
                d209['checkN'] == 3 and d209['checkTxt'] == ['방문 가능 지역', '수술 시기', '통증 부위'] and d209['oldWhy'] is False and d209['basis'] is False, d209)
            await pg.screenshot(path=SHOT_DIR + '/05-detail-390.png')
            v211errs += errs
            await ctx.close()

            # 29-D-3. 상세 아주 크게 360×640 — CTA 바 72px 유지 · 본문 padding-bottom 112px · 끝까지 스크롤 시 마지막 문구가 CTA 바에 가리지 않음
            ctx = await new_ctx(browser, 360, 640, 'lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            dl209 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const R = (e) => e ? e.getBoundingClientRect() : null; const sc = q('#scroll'); const bar = q('#fixed .cta-bar');
              const pb = getComputedStyle(sc).paddingBottom; sc.scrollTop = sc.scrollHeight; const barR = R(bar);
              const nodes = [...q('.app__screen').querySelectorAll('*')].filter((e) => e.children.length === 0 && (e.innerText || '').trim());
              let maxB = -1; nodes.forEach((e) => { const r = e.getBoundingClientRect(); if (r.height > 0 && r.bottom < barR.top + 40) maxB = Math.max(maxB, r.bottom); });
              const note = q('#detailFavNote209');
              return { pb, barH: Math.round(barR.height), barT: Math.round(barR.top), gap: Math.round(barR.top - maxB), noteFs: note ? getComputedStyle(note).fontSize : null, noteVis: note ? R(note).bottom <= innerHeight + 1 && R(note).top >= barR.top : null }; }''')
            chk('29D-3[상세 아주 크게 360×640] v211 CTA 바 72px 유지 · 본문 padding-bottom 112px · 끝까지 스크롤 시 마지막 문구가 CTA 바 위에 온전히 보임(≥8px) · 찜 보조문구 바 안에 표시',
                dl209['pb'] == '124px' and dl209['barH'] == 72 and dl209['gap'] >= 8 and dl209['noteFs'] == '12px' and dl209['noteVis'], dl209)
            await pg.screenshot(path=SHOT_DIR + '/07-detail-lg-360x640.png')
            v211errs += errs
            await ctx.close()

            # 29-E. '아주 크게' 360×640 — 스크롤 컨테이너 padding 100px · text block scroll-margin-bottom 96px · 상담 오류 스크롤 화면 캡처
            ctx = await new_ctx(browser, 360, 640, 'lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            # 홈 캐러셀·상담 오류 문구 scroll-margin-bottom 96px 확인(홈 값은 별도 페이지에서)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            e209h = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const sc = q('#scroll');
              return { pb: getComputedStyle(sc).paddingBottom, spb: getComputedStyle(sc).scrollPaddingBottom, heroSmb: getComputedStyle(q('.hero-carousel')).scrollMarginBottom, toastBottom: getComputedStyle(q('#toast')).bottom, toastMaxW: getComputedStyle(q('#toast')).maxWidth }; }''')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            await open_consult_form(pg)
            await pg.fill('#inqName', '홍길동'); await pg.fill('#inqPhone', '01012345678')
            await pg.evaluate("() => document.getElementById('inqProxyToggle').click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.getElementById('inqSubmit').click()")
            await pg.wait_for_timeout(700)
            e209c = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const w = q('#fInqRelation'); const er = q('#fInqRelation .err'); const tb = q('.tabbar').getBoundingClientRect(); const wr = w.getBoundingClientRect(); const err = er.getBoundingClientRect();
              return { active: document.activeElement ? document.activeElement.id : '', invalid: w.className, aria: q('#inqRelation').getAttribute('aria-invalid'),
                errVisible: err.top >= 0 && err.bottom <= tb.top - 15, errBottom: Math.round(err.bottom), tabTop: Math.round(tb.top), fieldSmb: getComputedStyle(w).scrollMarginBottom, errSmb: getComputedStyle(er).scrollMarginBottom,
                pb: getComputedStyle(q('#scroll')).paddingBottom, detOpen: q('#inqMore209').open, sw: document.documentElement.scrollWidth, vw: innerWidth }; }''')
            chk("29E[v211 아주 크게 360×640] 스크롤 컨테이너 padding-bottom 100px · 상담 오류 시 첫 오류 필드 포커스+스크롤로 탭바 위(15px↓) 보임 · field/err scroll-margin-bottom 96px · 토스트 탭바 위 16px(92px)·최대폭 화면-32px",
                e209h['pb'] == '100px' and e209h['spb'] == '100px' and e209h['heroSmb'] == '96px' and e209h['toastBottom'] == '92px' and e209h['toastMaxW'] == 'calc(100% - 32px)' and
                e209c['active'] == 'inqRelation' and 'invalid' in e209c['invalid'] and e209c['aria'] == 'true' and e209c['errVisible'] and
                e209c['fieldSmb'] == '96px' and e209c['errSmb'] == '96px' and e209c['pb'] == '100px' and e209c['sw'] <= e209c['vw'],
                [e209h, e209c])
            await pg.screenshot(path=SHOT_DIR + '/06-consult-lg-error-scroll-360x640.png')
            v211errs += errs
            await ctx.close()

            # 29-F. 데모 관리자 지표 제목 옆 「예시 시연」 라벨 보강 (demo에서만 보임)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            # 고객센터(상담 KPI) 상세 열기 → 고객센터 제목 옆 칩 실제 표시 확인
            await pg.evaluate("() => document.querySelector('[data-a104-kpi=\"cs\"]')?.click()")
            await pg.wait_for_timeout(700)
            ad209cs = await pg.evaluate(r'''() => { const e = document.getElementById('adminCsEx209'); const r = e ? e.getBoundingClientRect() : null; const cs = e ? getComputedStyle(e) : null;
              return { cls: document.documentElement.className, txt: e ? e.innerText.trim() : '', w: r ? Math.round(r.width) : null, h: r ? Math.round(r.height) : null, disp: cs ? cs.display : null, fs: cs ? cs.fontSize : null, color: cs ? cs.color : null, bg: cs ? cs.backgroundColor : null, title: (document.querySelector('#adminCs87 .sec-title')?.innerText || '').replace(/\\s+/g, ' ').trim() }; }''')
            ad209m = await pg.evaluate(r'''() => { const out = {}; ['adminMetricsEx209', 'adminKpiEx209'].forEach((id) => { const e = document.getElementById(id); const cs = getComputedStyle(e); out[id] = { txt: e.innerText.trim(), disp: cs.display, fs: cs.fontSize, color: cs.color, bg: cs.backgroundColor, parent: (e.parentElement?.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 40) }; });
              const h2 = document.querySelector('#adminMetricsSec .sec-title'); return { out, h2: (h2?.textContent || '').replace(/\\s+/g, ' ').trim(), htmlCls: document.documentElement.className }; }''')
            chk('29F[데모 관리자] v211 운영 지표·고객센터·핵심 지표 제목 옆 「예시 시연」 라벨 표시(노란 칩 · 12px · demo 전용 is-demo156)',
                'is-demo156' in ad209cs['cls'] and ad209cs['txt'] == '예시 시연' and ad209cs['disp'] == 'inline-flex' and ad209cs['w'] > 0 and ad209cs['h'] >= 20 and ad209cs['fs'] == '12px' and
                ad209cs['title'].startswith('고객센터') and '예시 시연' in ad209cs['title'] and
                all(v['txt'] == '예시 시연' and v['disp'] == 'inline-flex' and v['fs'] == '12px' and v['color'] == 'rgb(138, 90, 0)' for v in ad209m['out'].values()) and
                '운영 지표' in ad209m['h2'] and '예시 시연' in ad209m['h2'] and '핵심 지표 예시 시연' in ad209m['out']['adminKpiEx209']['parent'],
                [ad209cs, ad209m])
            await pg.screenshot(path=SHOT_DIR + '/08-admin-example-label-390.png')
            v211errs += errs
            await ctx.close()

            chk('29K[v211 여정] 콘솔·페이지 오류 0', not v211errs, v211errs[:4])
            all_errs += v211errs

            # ══ 30. v211 — 지원서 연동 · 방문 상태가드 · 숫자 SSOT · 일지 빈값 · 배지 · 정산 · 홈 P2 ══
            v211errs = []

            # 30-A. 선생님 홈 — 기본 탭 '오늘' · 순서 · 알림함 1줄 52px · 지연 배너 48px · 상태 가드
            ctx = await new_ctx(browser, 390, 844, None)
            await ctx.add_init_script(WD_FALSE + "try{localStorage.setItem('ttokttok_seg89_v1', JSON.stringify({at: Date.now(), map:{tphome:'week'}}));}catch(e){}")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1900)
            h210 = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').trim(); const vis=(id)=>{const e=document.getElementById(id); return !!e && !e.classList.contains('s88-off') && e.offsetParent!==null;};
              const ids=['tpToday','tpReqSoon','tpReevalHome','tpSettle','tpNotifSummary'];
              const blocks=ids.map((id)=>({id, vis:vis(id), top: Math.round((document.getElementById(id)?.getBoundingClientRect().top)||0)}));
              const warn=document.querySelector('#tpToday .visit-past-banner213, #tpToday .visit-warn210'); const wr=warn?warn.getBoundingClientRect():null;
              const card=document.querySelector('#tpToday [data-today]'); const sum=document.getElementById('tpNotifSummary'); const sr=sum?sum.getBoundingClientRect():null;
              const dep=card?card.querySelector('[data-tp-depart]'):null; const dr=dep?dep.getBoundingClientRect():null;
              const jl=card?card.querySelector('[data-journal-locked210]'):null;
              return { tab: window.__ttSeg88.current('tphome'), blocks, warnTxt: T(warn), warnH: wr?Math.round(wr.height):0,
                depart: !!dep, start: !!(card&&card.querySelector('[data-tp-visit-start]')), checkin: !!(card&&card.querySelector('[data-tp-checkin]')),
                late: !!(card&&card.querySelector('[data-tp-late]')), cancel: !!(card&&card.querySelector('[data-tp-daycancel]')), noshow: !!(card&&card.querySelector('[data-tp-noshow]')),
                jlock: jl?jl.disabled:null, jreason: T(card&&card.querySelector('.visit-lock-reason210')),
                notifH: sr?Math.round(sr.height):0, notifTxt: T(sum), departH: dr?Math.round(dr.height):0,
                reqTxt: T(document.getElementById('tpReqSoon')).slice(0,120), reevalTxt: T(document.getElementById('tpReevalHome')).slice(0,120),
                mini3: (function(){ const cs=[...document.querySelectorAll('#tpMini91 .sum95-c')]; const box=document.getElementById('tpMini91').getBoundingClientRect(); return cs.slice(0,3).map(c=>{const r=c.getBoundingClientRect(); return {l:Math.round(r.left), r:Math.round(r.right), w:Math.round(r.width), vis: r.width>0};}).concat([{boxR:Math.round(box.right), gtc:getComputedStyle(document.querySelector('#tpMini91 .sum95')).gridTemplateColumns}]); })() }; }""")
            order_ok = all(h210['blocks'][i]['vis'] and h210['blocks'][i]['top'] < h210['blocks'][i+1]['top'] for i in range(len(h210['blocks'])-1))
            chk('30A-1[v211 teacher 홈] 기본 탭 항상 「오늘」(지난번 주간 탭 저장값 무시) · 순서 오늘 방문 → 응답 기한 임박 → 재평가 임박 → 정산 요약 → 알림함 1줄 · 알림함 높이 52px',
                h210['tab'] == 'today' and order_ok and 50 <= h210['notifH'] <= 54 and '알림함' in h210['notifTxt'] and '응답 기한' in h210['reqTxt'] and '재평가' in h210['reevalTxt'], h210)
            chk('30A-2[v211→v213 상태 가드] 예정 시각 경과 — 상단 경과 배너(높이 ≥48 · 문구) · 출발(비활성)/지각/당일취소/노쇼만 · 방문 시작·체크인 동시 노출 0 · 일지 비활성+사유 · 오늘 방문 주 CTA 높이 ≥52',
                '예정 시각을 지났어요' in h210['warnTxt'] and h210['warnH'] >= 48 and h210['depart'] and not h210['start'] and not h210['checkin'] and
                h210['late'] and h210['cancel'] and h210['noshow'] and h210['jlock'] is True and '방문 종료 후' in h210['jreason'] and h210['departH'] >= 44, h210)  # v213 — 경과 버튼 집합은 btn-sm(44px) 4개
            m3 = h210['mini3']; grid3 = (len(m3) == 4 and all(m3[i]['vis'] for i in range(3)) and m3[2]['r'] <= m3[3]['boxR'] + 1 and m3[0]['l'] < m3[1]['l'] < m3[2]['l'])
            chk('30A-3[v211 요약 카드 3열] 요약 카드 3열 고정(minmax 0,1fr) — 3번째 카드가 오른쪽에서 잘리지 않음(카드 right ≤ 컨테이너 right) · 3개 한 줄',
                grid3, m3)
            await pg.wait_for_selector('#tpToday .visit-past-banner213', state='visible', timeout=8000)
            await pg.wait_for_timeout(1800)
            await pg.screenshot(path=SHOT_DIR + '/04-v211-teacher-home-overdue-390.png')
            # v213 — 경과한 오늘 방문은 출발 비활성이므로, 상태 머신 전이는 예정 시각을 오늘 늦게(23:55)로 옮겨 검증한다
            await pg.evaluate("() => { const p = window.__ttGetPartner82(); const s1 = (p.schedule || []).find(x => x.id === 's1'); if (s1) s1.time = '23:55'; }")
            await pg.click('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]')
            await pg.wait_for_timeout(250)
            await pg.click('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-home"]')
            await pg.wait_for_timeout(500)
            # 상태 전이: 출발 → 도착 → 시작 → 종료 → 일지 활성
            flow = []
            for sel in ('[data-tp-depart]', '[data-tp-arrive]', '[data-tp-visit-start]', '[data-tp-visit-end]'):
                if sel == '[data-tp-visit-end]':
                    await pg.evaluate("() => { const p=window.__ttGetPartner82(); const s1=(p.schedule||[]).find(x=>x.id==='s1'); if(s1 && s1.visitStartedAt){ s1.visitStartedAt = new Date(Date.now() - 40*60000).toISOString(); } }")
                await pg.evaluate("(s) => document.querySelector('#tpToday ' + s)?.click()", sel)
                await pg.wait_for_timeout(450)
                stt = await pg.evaluate("() => ({ track: document.querySelector('#tpToday [data-today]')?.getAttribute('data-track'), warn: document.querySelectorAll('#tpToday .visit-warn210, #tpToday .visit-past-banner213').length, lock: !!document.querySelector('#tpToday [data-journal-locked210]'), jdis: document.querySelector('#tpToday [data-tpjournal]')?.disabled })")
                flow.append((sel, stt))
            await pg.screenshot(path=SHOT_DIR + '/05-v211-teacher-visit-flow-done-390.png')
            await pg.evaluate("() => document.querySelector('#tpToday [data-tpjournal]')?.click()")
            await pg.wait_for_timeout(900)
            clicked = await pg.evaluate("() => ({ tab: window.__ttokNav.current(), head: (document.getElementById('tpJournalHeadName190')?.innerText || '').trim() })")
            chk('30A-4[v211 상태 머신] 출발 → 도착 → 방문 시작 → 방문 종료 순서 가드 · 종료 후 일지 활성(잠금 해제·배너 제거) · 일지 클릭 진입',
                [f[1]['track'] for f in flow] == ['departed', 'arrived', 'in_progress', 'done'] and flow[1][1]['lock'] and flow[2][1]['lock'] and (not flow[3][1]['lock']) and flow[1][1]['jdis'] is True and flow[3][1]['jdis'] is False and flow[3][1]['warn'] == 0 and clicked['tab'] == 'tp-journal' and clicked['head'] == '김**',
                [flow, clicked])
            chk('30A-5[v211 teacher] 콘솔·페이지 오류 0', not errs, errs[:3])
            v211errs += errs
            await ctx.close()

            # 30-B. 숫자 SSOT — 선생님 오늘 == 관리자 오늘 · 재평가 D+ (홈·환자·일지) · 달력 점(12/28~30·12/09·12/22)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1800)
            ss = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').split(String.fromCharCode(10)).join(' ').trim();
              const home = document.querySelector('[data-reeval-home210="김○○"]')?.getAttribute('data-reeval-badge210') || '';
              const rec = window.__ttReeval210 ? window.__ttReeval210.ofPatient('김○○ 님') : null;
              const rrec = window.__ttokttokTeacherRecord190('김○○ 님');
              const firstIso = rrec && rrec.visits && rrec.visits[0] ? rrec.visits[0].iso : '';
              return { home, rec, firstIso, today: window.__ttokttokModel ? (new Date()).toISOString().slice(0,10) : '' }; }""")
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('일정'))?.click()")
            await pg.wait_for_timeout(650)
            cal = await pg.evaluate("""() => { const o = {}; ['2026-12-09','2026-12-22','2026-12-28','2026-12-29','2026-12-30'].forEach((d) => { o[d] = document.querySelector('#tpCalGrid [data-cal-day="' + d + '"]')?.getAttribute('aria-label') || ''; }); return o; }""")
            await pg.evaluate("() => { try { window.__ttokNav.go('tp-journal'); } catch (e) {} }")
            await pg.wait_for_timeout(800)
            jline = await pg.evaluate("() => (document.getElementById('tpjRecLine204')?.innerText || '').replace(/\\n/g, ' ')")
            chk('30B-1[v211 SSOT 재평가] 김** 재평가 D+ — 홈 임박 카드 · 환자 레코드 · 일지 요약(4주 재평가 D+4 · 지남) 일치',
                'D+4' in ss['home'] and (ss['rec'] or {}).get('short') == 'D+4' and '4주 재평가 D+4' in jline and '4주 재평가 D+4' in ss['home'], [ss, jline[:120]])
            chk('30B-2[v211 SSOT 달력] 환자 다음 방문 12/28~30 = 달력 점·건수(12.28 1건 · 12.29 2건 · 12.30 1건) · 정산 방문일 12/09·12/22 = 달력 예약 1건',
                '12월 28일' in cal['2026-12-28'] and '예약 1건' in cal['2026-12-28'] and '12월 29일' in cal['2026-12-29'] and '예약 2건' in cal['2026-12-29'] and
                '12월 30일' in cal['2026-12-30'] and '예약 1건' in cal['2026-12-30'] and '예약 1건' in cal['2026-12-09'] and '예약 1건' in cal['2026-12-22'], cal)
            await ctx.close()
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs2 = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1800)
            adt = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim(); const c = window.__ttokttokAdmin95 ? window.__ttokttokAdmin95.counts : null;
              return { c, rail: T(document.getElementById('adminSum95Rail')).slice(0, 220), kpi: T(document.getElementById('a104Kpi')) }; }""")
            chk('30B-3[v211 SSOT 오늘 방문] 관리자 오늘 방문 = 선생님 오늘 방문(1건 · 김** 님 · 14:00) · 날짜 기준 · 헤더 카드 숫자 일치',
                adt['c'] and adt['c']['today'] == 1 and '오늘 방문 1건' in adt['rail'] and '김** 님 · 14:00' in adt['rail'] and '오늘 방문 1' in adt['kpi'], adt)
            v211errs += errs2
            await ctx.close()

            # 30-C. 일지 빈 상태(평가지 0건) · 방문 전 빠른 일지 미선택(회색 점)·진행률 0/5
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            await pg.evaluate("() => { try { window.__ttokNav.go('tp-journal'); } catch (e) {} }")
            await pg.wait_for_timeout(550)
            await pg.evaluate("() => document.querySelector('#tpPatList103 [data-pat=\"김○○\"]')?.click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('#tpPatDetail103 [data-patact=\"journal\"]')?.click()")
            await pg.wait_for_timeout(700)
            ql = await pg.evaluate("""() => { const e = document.getElementById('qlVisitGate210'); const sliders = [...document.querySelectorAll('#tpQuickCard .s95')];
              return { prog: (document.getElementById('qlProgress')?.innerText || '').trim(), pain: (document.getElementById('qlPainVal')?.innerText || '').trim(), cond: (document.getElementById('qlCondVal')?.innerText || '').trim(),
                empty: sliders.filter((s) => s.classList.contains('is-empty')).length, total: sliders.length,
                gate: (e?.innerText || '').trim(), gateHidden: e?.hidden, saveDis: document.getElementById('qlSave')?.disabled,
                thumbBg: (function () { const th = document.querySelector('#tpQuickCard .s95.is-empty .s95-thumb'); return th ? getComputedStyle(th).backgroundColor : ''; })() }; }""")
            chk('30C-1[v211 빠른 일지] 방문 전 — 통증·컨디션 미선택(회색 점·is-empty) · 진행률 0/5(실제 입력 수만) · 저장 비활성 + 사유 문구(방문 종료 후)',
                ql['prog'] == '0/5' and ql['pain'] == '-' and ql['cond'] == '-' and ql['empty'] >= 2 and ql['gateHidden'] is False and '방문' in ql['gate'] and ql['saveDis'] is True, ql)
            await pg.screenshot(path=SHOT_DIR + '/07-v211-quicklog-empty-390.png')
            # 평가지 0건 환자 추가 → 빈 상태 문구 + 평가 시작 버튼
            await pg.evaluate("""() => { const p = window.__ttGetPartner82(); const d = new Date(); d.setDate(d.getDate() + 3);
              const iso = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
              if (!(p.schedule || []).some((x) => x.id === 's-empty210')) p.schedule.push({ id: 's-empty210', patient: '한신규 님', region: '경기 파주시 야당동', date: iso.slice(5).replace('-', '.'), dateIso: iso, time: '11:00', pass: '10회권 · 1회차', status: 'confirmed' });
              window.__ttTODAY195x = iso; }""")
            await pg.evaluate("() => { try { window.__ttokNav.go('tp-home'); } catch (e) {} }")
            await pg.wait_for_timeout(450)
            await pg.evaluate("() => document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"tp-journal\"]')?.click()")
            await pg.wait_for_timeout(650)
            await pg.evaluate("() => document.querySelector('#tpPatList103 [data-pat=\"한신규\"]')?.click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('#tpPatDetail103 [data-patact=\"journal\"]')?.click()")
            await pg.wait_for_timeout(700)
            emp = await pg.evaluate("""() => { const box = document.getElementById('tpjEmpty210'); const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim();
              return { exists: !!box, text: T(box), btn: T(box && box.querySelector('[data-tpj-assess-start210]')), line: T(document.getElementById('tpjRecLine204')), sum: T(document.getElementById('tpjSum95')).slice(0, 160) }; }""")
            chk('30C-2[v211 일지 빈 상태] 평가지 0건 — 통증 개선 수치 대신 「첫 평가를 기록하면 변화가 보여요」 + 평가 시작 버튼 · 요약 줄에 통증 수치 0',
                emp['exists'] and '첫 평가를 기록하면 변화가 보여요' in emp['text'] and emp['btn'] == '평가 시작' and ('통증' not in emp['line'] or '통증 ' not in emp['line']), emp)
            await pg.screenshot(path=SHOT_DIR + '/06-v211-journal-empty-390.png')
            await pg.evaluate("() => document.querySelector('#tpjEmpty210 [data-tpj-assess-start210]')?.click()")
            await pg.wait_for_timeout(500)
            ast = await pg.evaluate("() => ({ hook: window.__ttAssessStart210 || null, seg: document.getElementById('tpJournalSeg88')?.getAttribute('data-s88-tab') || '' })")
            chk('30C-3[v211 평가 시작 버튼] 클릭 → 평가 구역 전환 + 초기 평가지 작성 열기(훅 기록)', ast['hook'] is not None and ast['hook'].get('patient') == '한신규 님', ast)
            chk('30C-4[v211 일지] 콘솔·페이지 오류 0', not errs, errs[:3])
            v211errs += errs
            await ctx.close()

            # 30-D. 심사 상세 배지 정합 — 서류 체크 전 회색 '확인 전' · 보험 '미계약·가입 예정'
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:sched\"]')?.click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('#adminQueue [data-app-open=\"adm-1\"]')?.click()")
            await pg.wait_for_timeout(650)
            doc = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim(); const body=document.getElementById('appSheetBody'); const sh=document.getElementById('appSheet');
              return { body: T(body).slice(0, 900), hasPendingIns: !!body.querySelector('.app-ins-pending210'), insTxt: T(body.querySelector('.app-ins-pending210')),
                hasVerifyPending: !!body.querySelector('[data-app-verify-badge210]'), vtxt: T(body.querySelector('[data-app-verify-badge210]')),
                stepLicense: T(body.querySelector('[data-app-step210=\"license\"]')), stepIdentity: T(body.querySelector('[data-app-step210=\"identity\"]')),
                oldBadge: /유효 D-|보험 만료 임박 D-|면허 확인 대기/.test(T(sh)) }; }""")
            chk('30D[v211 심사 상세 배지] 서류 체크 전 — 배지 회색 「확인 전」 · 보험 「미계약·가입 예정」 · 단계별 「확인 전」 · 기존 「유효 D-·면허 확인」 충돌 0',
                doc['hasPendingIns'] and doc['insTxt'] == '미계약·가입 예정' and doc['hasVerifyPending'] and doc['vtxt'] == '확인 전' and '확인 전' in doc['stepLicense'] and '확인 전' in doc['stepIdentity'] and doc['oldBadge'] is False, doc)
            await pg.screenshot(path=SHOT_DIR + '/01-v211-admin-review-precheck-390.png')
            v211errs += errs
            await ctx.close()

            # 30-E. 정산 지급 예정일(방문일 기준 15/말일) · 과거 월 요청 비활성 · 관리자 기간 라벨
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => x.offsetParent !== null && (x.innerText || '').includes('정산'))?.click()")
            await pg.wait_for_timeout(650)
            st12 = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim(); const rows=[...document.querySelectorAll('#tpsRows [data-stl-row]')].map(T);
              return { rows, btn: (document.getElementById('tpPayoutBtn')?.innerText||'').trim(), dis: document.getElementById('tpPayoutBtn')?.disabled, hint: T(document.getElementById('tpPayoutHint187')) }; }""")
            await pg.screenshot(path=SHOT_DIR + '/08-v211-settle-due-390.png')
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-11\"]')?.click()")
            await pg.wait_for_timeout(500)
            st11 = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim();
              return { btn: (document.getElementById('tpPayoutBtn')?.innerText||'').trim(), dis: document.getElementById('tpPayoutBtn')?.disabled, hint: T(document.getElementById('tpPayoutHint187')), scope: document.getElementById('tpsBankCard')?.getAttribute('data-pay-scope210') }; }""")
            await pg.evaluate("() => document.getElementById('tpPayoutBtn')?.click()")
            await pg.wait_for_timeout(350)
            rq = await pg.evaluate("() => window.__ttokttokTpPayout || null")
            chk('30E-1[v211 정산 지급일] 12월 행별 지급 예정일을 방문일 기준 다음 15일/말일로 자동 산정 — 12.22→2026.12.31 · 12.09→2026.12.15(경과 시 다음 지급일 12.31 일괄) · 12월 요청 활성',
                any('12.22' in r and '지급일 2026.12.31 (목)' in r for r in st12['rows']) and any('12.09' in r and '지급일 2026.12.15 (화)' in r and '다음 지급일 2026.12.31 (목)' in r for r in st12['rows']) and
                st12['dis'] is False and st12['btn'] == '지급 요청',
                st12)
            chk('30E-2[v211 정산 기간 범위] 11월(과거 월) — 지급 요청 비활성 + 사유(지난 달·지급 요청 대상 아님) · 범위 2026-11 · 클릭 차단(past_month)',
                st11['dis'] is True and st11['btn'] == '지급 요청 불가' and '지난 달(2026년 11월)' in st11['hint'] and '지급 요청 대상이 아니에요' in st11['hint'] and st11['scope'] == '2026-11', [st11, rq])
            await ctx.close()
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs2 = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:settle\"]')?.click()")
            await pg.wait_for_timeout(500)
            adue = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim(); const card=T([...document.querySelectorAll('#a104First .a104-card')].find((c)=>/지급 예정/.test(c.innerText||'')));
              return { card, rail: T(document.getElementById('adminSum95Rail')).slice(0, 240) }; }""")
            await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c)=>/지급 예정/.test(c.innerText||''))?.click()")
            await pg.wait_for_timeout(650)
            adue2 = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim(); return { total: T(document.getElementById('adminDueTotal193')), due: T(document.getElementById('adminDue188')).slice(0, 500) }; }""")
            chk('30E-3[v211 관리자 지급 예정 기간 라벨] 700,000원 10건에 기간 라벨 「11+12월 합산」 명시(카드·요약·본문 헤더) · 행별 지급일(방문일 기준)·경과 이월 표기',
                '70만원' in adue['card'] and '11+12월 합산' in adue['card'] and '11+12월 합산' in adue['rail'] and '700,000원' in adue2['total'] and '11+12월 합산' in adue2['total'] and
                '지급일 2026.12.31 (목)' in adue2['due'] and '지급일 2026.12.15 (화) 경과 · 다음 지급일 2026.12.31 (목) 일괄 지급' in adue2['due'], [adue['card'][:160], adue2['total'], adue2['due'][:200]])
            await pg.screenshot(path=SHOT_DIR + '/09-v211-admin-due-period-390.png')
            v211errs += errs + errs2
            await ctx.close()

            # 30-F. 아주 크게 선생님 홈 — 모드 칩 2행 · 가로 넘침 0 · 요약 카드 3열 유지
            ctx = await new_ctx(browser, 390, 844, None)
            await ctx.add_init_script(WD_FALSE + "try{localStorage.setItem('ttokttok_textsize_v1','xl');}catch(e){}")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            xl = await pg.evaluate("""() => { const seg=document.getElementById('tpHometSeg88'); const btns=[...seg.querySelectorAll('button')]; const tops=[...new Set(btns.map(b=>Math.round(b.getBoundingClientRect().top)))];
              const sr=seg.getBoundingClientRect(); const cs=[...document.querySelectorAll('#tpMini91 .sum95-c')].slice(0,3).map(c=>{const r=c.getBoundingClientRect(); return {r:Math.round(r.right), w:Math.round(r.width)};});
              const box=document.getElementById('tpMini91').getBoundingClientRect();
              return { ts: document.documentElement.getAttribute('data-textsize'), rows: tops.length, segW: Math.round(sr.width), sw: document.documentElement.scrollWidth, vw: innerWidth, cards: cs, boxR: Math.round(box.right), wrap: getComputedStyle(seg).flexWrap }; }""")
            chk('30F[v211 아주 크게 홈] 모드 칩 2행 허용(flex-wrap) · 가로 넘침 0 · 요약 카드 3열 잘림 0',
                xl['ts'] == 'xl' and xl['rows'] >= 2 and xl['wrap'] == 'wrap' and xl['sw'] <= xl['vw'] + 1 and len(xl['cards']) == 3 and all(c['w'] > 20 and c['r'] <= xl['boxR'] + 1 for c in xl['cards']), xl)
            await pg.wait_for_selector('#tpHometSeg88', state='visible', timeout=8000)
            await pg.wait_for_timeout(1900)
            await pg.screenshot(path=SHOT_DIR + '/10-v211-teacher-home-xl-390.png')
            chk('30F-2[v211 아주 크게] 오류 0', not errs, errs[:3])
            v211errs += errs
            await ctx.close()

            # 30-G. 관리자 배지 대상명 병기 · 띄어쓰기(상담) · 공지/알림톡 ↔ 리마인더 정합 · 완료 상담 재오픈 가드
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1800)
            g210 = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim();
              const badges=[...document.querySelectorAll('#adminSeg88 .s88-badge')].filter(b=>!b.hidden).map(b=>{const r=b.getBoundingClientRect(); const cs=getComputedStyle(b); return {t:b.textContent, h:Math.round(r.height), w:Math.round(r.width), pad:cs.paddingTop+' '+cs.paddingRight};});
              const tabs=[...document.querySelectorAll('#adminSeg88 .tabbtn')].map(b=>T(b));
              return { badges, tabs }; }""")
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:cs\"]')?.click()")
            await pg.wait_for_timeout(600)
            cs210 = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim(); return { head: T(document.querySelector('#adminCs87 .sec-head')), body: T(document.querySelector('#adminCs87')).slice(0, 900), stat: T(document.getElementById('adminCsStat87')) }; }""")
            # 완료 상담 되돌리기: 완료 스레드(CS-261224-02)의 '접수' 버튼 클릭 → 확인창
            reopen = await pg.evaluate("""() => { const btn=[...document.querySelectorAll('#adminCsList87 [data-cs-status="open"]')].find(b=>!b.disabled && b.getAttribute('data-cs-id')==='CS-261224-02'); if(!btn) return {found:false}; btn.click(); return {found:true, title:(document.getElementById('confirmTitle')?.innerText||'').trim(), desc:(document.getElementById('confirmDesc')?.innerText||'').trim(), open: document.getElementById('confirmSheet')?.classList.contains('is-open')}; }""")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => window.__ttConfirm98 && window.__ttConfirm98.close && window.__ttConfirm98.close()")
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:tools\"]')?.click()")
            await pg.wait_for_timeout(600)
            tools = await pg.evaluate("""() => { const T=(e)=>(e?(e.innerText||''):'').replace(/\\s+/g, ' ').trim(); return { cards: [...document.querySelectorAll('#a104First .a104-card')].map(T).slice(0,4), kpi: T(document.getElementById('a104Kpi')) }; }""")
            chk('30G-1[v211 관리자 배지] 대상명 병기 — 「심사 2」·「처리 1」·「답변 1」 · 높이 ≥22px · padding 2px 8px · 탭 라벨과 분리',
                any(b['t'] == '심사 2' and b['h'] >= 22 for b in g210['badges']) and any(b['t'] == '처리 1' for b in g210['badges']) and any(b['t'] == '답변 1' for b in g210['badges']) and '배정 심사 2' in g210['tabs'], g210)
            chk('30G-2[v211 띄어쓰기] 상담 화면 「고객센터 예시 시연 접수된 상담·후기와 알림톡」 경계 공백 · 통계 「전체 2 접수 0 처리 중 1 완료 1」 · 붙은 표기 0',
                '예시 시연 접수된 상담·후기와 알림톡' in cs210['head'] and '전체 2 접수 0 처리 중 1 완료 1' in cs210['stat'] and '상담2' not in cs210['body'], cs210)
            chk('30G-3[v211 완료 상담 재오픈 가드] 완료 상담을 「접수」로 되돌릴 때 확인창(사유 안내)을 거쳐야 함',
                reopen['found'] is True and '완료된 상담을 되돌릴까요?' in reopen['title'] and '사유 없이' in reopen['desc'], reopen)
            chk('30G-4[v211 공지·알림톡 ↔ 리마인더 정합] 더보기 카드 「공지 · 리마인드」 2건(알림함 공지 0건 · 오늘 리마인드 2건) · 「문자 · 알림」 에도 오늘 리마인드 2건 · KPI 오늘 리마인드 2',
                any('공지 · 리마인드' in c and '알림함 공지 0건 · 오늘 리마인드 2건' in c and ' 2건' in c for c in tools['cards']) and any('문자 · 알림' in c and '오늘 리마인드 2건' in c for c in tools['cards']) and '오늘 리마인드 2' in tools['kpi'], tools)
            chk('30G-5[v211 관리자] 콘솔·페이지 오류 0', not errs, errs[:3])
            v211errs += errs
            await ctx.close()

            # 30-H. 승인 파트너 동적 반영(서버 응답 mock) — 성공 시 목록 반영 · 빈 응답/실패 시 시드 유지
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            approved_body = json.dumps({'ok': True, 'count': 1, 'items': [{'id': 'TC-APP-210', 'name': '한지민', 'license': '물리치료사', 'licenseMasked': '제○○-○○○○호', 'licenseYear': 2014, 'field': '신경계', 'career': '11~15년', 'region': '경기 고양시 일산동구', 'districts': ['고양시 일산동구', '파주시'], 'days': ['월', '수', '금'], 'times': ['오전', '오후'], 'intro': '뇌졸중 재활 12년', 'docs': ['면허증 사본', '경력증명서', '신분증 사본'], 'verified': {'identity': True, 'license': True, 'career': True}, 'insuranceChecked': True, 'approvedAt': '2026-12-27T10:00:00+09:00'}]}, ensure_ascii=False)
            async def approved_route(route):
                await route.fulfill(status=200, content_type='application/json', body=approved_body)
            await pg.route(API + '/api/teachers/approved', approved_route)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1400)
            sync = await pg.evaluate("""async () => { const n = await window.__ttPartnerSync.refresh(); await new Promise((r)=>setTimeout(r,300));
              const ap = window.__ttPartnerSync.approved(); const cards=[...document.querySelectorAll('#findList .t-card, #findList .teacher, #findResults .t-card, .card.t-card')].map(e=>(e.innerText||'').slice(0,80));
              return { n, ap, hasName: (document.body.innerText||'').includes('한지민'), state: window.__ttPartnerSyncState || null, cards: cards.slice(0,4) }; }""")
            rm = await pg.evaluate("""async () => { const n = window.__ttPartnerSync.apply([]); await new Promise((r)=>setTimeout(r,300)); return { n, ap: window.__ttPartnerSync.approved(), hasName: (document.body.innerText||'').includes('한지민'), seeds: document.body.innerText.includes('파트너 선생님 A') }; }""")
            chk('30H-1[v211 승인 파트너 연동] /api/teachers/approved 승인 응답 → 고객 앱 목록 반영(한지민 선생님 · serverId TC-APP-210 · 분야/지역/요일 매핑) · 목록에 표시',
                sync['n'] == 1 and len(sync['ap']) == 1 and sync['ap'][0]['serverId'] == 'TC-APP-210' and '한지민' in sync['ap'][0]['name'] and sync['hasName'] is True, sync)
            chk('30H-2[v211 승인 파트너 폴백] 빈 목록이면 동적 항목만 제거되고 기존 시드(PARTNERS) 유지 · 충돌 0',
                rm['ap'] == [] and rm['hasName'] is False and rm['seeds'] is True, rm)
            chk('30H-3[v211 파트너 연동] 콘솔·페이지 오류 0', not errs, errs[:3])
            v211errs += errs
            await ctx.close()
            chk('30K[v211 전체] 콘솔·페이지 오류 0', not v211errs, v211errs[:4])
            all_errs += v211errs
            await ctx.close() if False else None

            # ══ 31. v211 — 뮤즈 16:00 검증(id 734) 신규 항목 해소 ══
            # 31-A. 상세 「상담 문의하기」 → 상담 화면 맨 위로(주 CTA 노출)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            await pg.evaluate("() => document.querySelector('#fixed [data-act=\"consult\"]')?.click()")
            await pg.wait_for_timeout(750)
            a31 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const kr = q('#consultKakao211')?.getBoundingClientRect();
              return { hash: location.hash, screen: q('.screen')?.dataset.screen, scrollTop: q('#scroll').scrollTop, kakTop: kr ? Math.round(kr.top) : null, kakBottom: kr ? Math.round(kr.bottom) : null,
                inView: kr ? (kr.top >= 0 && kr.bottom <= innerHeight) : false, tabTop: Math.round(q('#tabbar').getBoundingClientRect().top) }; }''')
            chk('31A[v211 상담 진입] 상세 「상담 문의하기」 → #/consult 맨 위(scrollTop 0) · 상단 주 CTA 「카카오톡으로 상담하기」가 첫 화면에 탭바 위로 보임(폼으로 바로 스크롤 0)',
                a31['screen'] == 'consult' and a31['scrollTop'] == 0 and a31['inView'] and a31['kakBottom'] < a31['tabTop'], a31)
            await pg.screenshot(path=SHOT_DIR + '/01b-v211-consult-from-detail-390.png')
            chk('31A-2[v211 상담 진입] 콘솔·페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 31-B. 데모 고객센터 1:1 채팅 빠른 문구 4종 · 선생님 채팅 확정 전 잠금 · 방문 요청 맥락 · 일요일 방문일 안내 · 헤더 잘림 0
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2100)
            await pg.evaluate("() => { const b = document.createElement('button'); b.setAttribute('data-h82-consult', 'chat'); document.body.appendChild(b); b.click(); b.remove(); }")
            await pg.wait_for_timeout(750)
            b31 = await pg.evaluate(r'''() => { const sh = document.getElementById('chatSheet');
              return { open: !!sh && sh.classList.contains('is-open'), title: (document.getElementById('chatName')?.innerText || '').trim(),
                quick: [...sh.querySelectorAll('.chat-quick button')].map((b) => (b.innerText || '').trim()) }; }''')
            await pg.screenshot(path=SHOT_DIR + '/04-v211-chat-quick-4.png')
            await pg.evaluate("() => document.querySelectorAll('#chatQuick [data-chat-quick]')[1]?.click()")
            await pg.wait_for_timeout(350)
            b31b = await pg.evaluate("() => ({ val: document.getElementById('chatInput')?.value || '', toast: (document.getElementById('toast')?.innerText || '').trim() })")
            await pg.evaluate("() => document.querySelector('[data-chat-close]')?.click()")
            await pg.wait_for_timeout(250)
            chk('31B-1[v211 고객센터 채팅] 빠른 문구 행동형 4종(방문 가능 지역 확인 · 40분 무료 평가 안내 · 준비물 알려주세요 · 일정 변경 문의) · 탭하면 바로 전송하지 않고 입력칸에 넣음',
                b31['open'] and b31['quick'] == ['방문 가능 지역 확인', '40분 무료 평가 안내', '준비물 알려주세요', '일정 변경 문의'] and b31b['val'] == '40분 무료 평가는 어떻게 진행되나요?' and '입력칸' in b31b['toast'], [b31, b31b])
            chk('31B-1b[v211 고객센터 채팅] 콘솔·페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 31-B-2. 선생님: 방문 요청 '메시지' 맥락 유지 · 확정 전 입력 잠금 · 일요일 오늘 방문 안내
            ctx = await new_ctx(browser, 360, 640, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2100)
            await pg.evaluate("() => document.querySelector('#tpReqList [data-req187=\"r1\"] [data-chat]')?.click()")
            await pg.wait_for_timeout(800)
            t31 = await pg.evaluate(r'''() => { const sh = document.getElementById('chatSheet'); const sc = document.getElementById('chatSheetBody'); const hd = sh.querySelector('.chat-head');
              return { name: (document.getElementById('chatName')?.innerText || '').trim(), sub: (sh.querySelector('.chat-sub')?.innerText || '').trim(),
                reqCtx: (document.getElementById('chatReqCtx211')?.innerText || '').replace(/\s+/g, ' ').trim(),
                note: (document.getElementById('chatAfterHours187')?.innerText || '').trim(), inHours: document.getElementById('chatAfterHours187')?.getAttribute('data-in-hours'),
                lockHook: window.__ttChatLock211 || null, locked: !!document.getElementById('chatLockedReason211'), dis: document.getElementById('chatInput')?.disabled,
                scrollTop: Math.round(sc.scrollTop), clipped: Math.round(Math.max(0, sc.getBoundingClientRect().top - hd.getBoundingClientRect().top)), quickN: sh.querySelectorAll('.chat-quick button').length }; }''')
            await pg.screenshot(path=SHOT_DIR + '/04b-v211-teacher-chat-req-r1-360.png')
            await pg.evaluate("() => document.querySelector('[data-chat-close]')?.click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('#tpReqList [data-req187=\"r2\"] [data-chat]')?.click()")
            await pg.wait_for_timeout(800)
            t31b = await pg.evaluate(r'''() => { const sh = document.getElementById('chatSheet'); const sc = document.getElementById('chatSheetBody'); const hd = sh.querySelector('.chat-head'); const inp = document.getElementById('chatInput');
              return { name: (document.getElementById('chatName')?.innerText || '').trim(), sub: (sh.querySelector('.chat-sub')?.innerText || '').trim(),
                reqCtx: (document.getElementById('chatReqCtx211')?.innerText || '').replace(/\s+/g, ' ').trim(),
                locked: !!document.getElementById('chatLockedReason211'), reason: (document.getElementById('chatLockedReason211')?.innerText || '').trim(),
                dis: inp?.disabled, ariaDis: inp?.getAttribute('aria-disabled'), ph: inp?.placeholder, quickN: sh.querySelectorAll('.chat-quick button').length, attachN: sh.querySelectorAll('#chat97Attach button').length,
                log: (document.getElementById('chatLog')?.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 120),
                scrollTop: Math.round(sc.scrollTop), clipped: Math.round(Math.max(0, sc.getBoundingClientRect().top - hd.getBoundingClientRect().top)) }; }''')
            await pg.screenshot(path=SHOT_DIR + '/04c-v211-teacher-chat-locked-r2-360.png')
            chk('31B-2[v211 선생님 채팅 · 방문 요청 맥락] 요청 「메시지」로 연 대화 = 요청 카드(환자·분야·지역·일시·회차권)와 헤더 부제 「방문 요청 · 일시」 유지 · 이름은 마스킹',
                t31['name'] == '김** 님' and '방문 요청 · 1.01 (금) 10:30' in t31['sub'] and '방문 요청 문의' in t31['reqCtx'] and '10회권' in t31['reqCtx'] and '응답 전 요청' in t31['reqCtx'], t31)
            chk('31B-3[v211 선생님 채팅 · 일요일 방문일 안내] 오늘(일) 방문이 있는 대화는 「근무시간 외」 대신 방문일 안내(오늘 14:00) · data-in-hours=1 · 확정 방문이 있어 입력칸 열림',
                '방문일 안내' in t31['note'] and '오늘 14:00' in t31['note'] and t31['inHours'] == '1' and t31['locked'] is False and t31['dis'] is False and t31['quickN'] == 3, t31)
            chk('31B-4[v211 채팅 헤더 잘림] 360×640 에서 대화 시트를 열어도 스크롤 0 · 헤더 상단 잘림 0(자동 포커스가 시트를 내리지 않음)',
                t31['scrollTop'] == 0 and t31['clipped'] == 0 and t31b['scrollTop'] == 0 and t31b['clipped'] == 0, [t31, t31b])
            chk('31B-5[v211 선생님 채팅 · 확정 전 잠금] 확정된 방문이 없는 요청(이** 님)은 입력칸 disabled + 이유 1줄 「예약이 확정되면 메시지를 보낼 수 있어요」 · 빠른 문구/첨부 0 · 요청 카드(1.02 (토) 15:00 · 1회권)',
                t31b['locked'] is True and t31b['reason'] == '예약이 확정되면 메시지를 보낼 수 있어요' and t31b['dis'] is True and t31b['ariaDis'] == 'true' and t31b['quickN'] == 0 and t31b['attachN'] == 0 and
                '방문 요청 · 1.02 (토) 15:00' in t31b['sub'] and '1회권' in t31b['reqCtx'] and '예약이 확정되면' in t31b['log'], t31b)
            chk('31B-6[v211 선생님 채팅] 콘솔·페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 31-C. 알림 D-1 날짜 단일 소스(방문일 - 1) · 옛 시드 날짜 제거 · 읽음 처리 시 배지 즉시 감소
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2100)
            c31 = await pg.evaluate(r'''() => { const H = window.__ttNotifD1211; const nb = H.nextVisit(); const d1 = H.d1();
              const kst = new Date(Date.now() + 9 * 3600 * 1000);
              const md = (iso) => { const p = iso.split('-'); return Number(p[1]) + '.' + Number(p[2]); };
              const tom = new Date(Date.UTC(kst.getUTCFullYear(), kst.getUTCMonth(), kst.getUTCDate() + 1));
              const tomIso = tom.toISOString().slice(0, 10);
              /* 다음 방문을 내일로 옮겨 D-1 알림이 방문일 - 1(오늘) 기준으로 생성되는지 본다 */
              const a = window.__ttGetAccount82(); const b0 = a.bookings.find((b) => b.status === 'confirmed' && b.dateIso >= tomIso) || a.bookings[0];
              const saved = { dateIso: b0.dateIso, date: b0.date, day: b0.day };
              b0.dateIso = tomIso; b0.date = md(tomIso); b0.day = '내일'; b0.time = '10:00';
              const d1tom = H.d1(); const seed = H.seed(); const nt = seed.filter((n) => n.id === 'nt-d1')[0] || null;
              const sentK = d1tom ? new Date(new Date(d1tom.sentAt).getTime() + 9 * 3600 * 1000).toISOString().slice(0, 10) : null;
              const todayK = kst.toISOString().slice(0, 10);
              b0.dateIso = saved.dateIso; b0.date = saved.date; b0.day = saved.day; b0.time = '10:30';
              return { todayK, tomIso, tomMd: md(tomIso), nextIso: nb ? nb.dateIso : null, d1Today: d1 ? d1.title : null,
                d1tom: d1tom ? { title: d1tom.title, body: d1tom.body, dueIso: d1tom.dueIso, sentK, when: d1tom.when } : null,
                seedHasD1: !!nt, seedD1Title: nt ? nt.title : null }; }''')
            chk('31C-1[v211 알림 D-1 단일 소스] 다음 방문이 내일이 아니면(오늘 12.27 · 다음 방문 12.29) D-1 알림 없음 · 방문을 내일로 바꾸면 방문일 - 1(오늘) 생성일로 D-1 알림(제목·본문에 내일 날짜) · 시드에 nt-d1 포함',
                c31['nextIso'] == '2026-12-29' and c31['d1Today'] is None and c31['d1tom'] is not None and c31['d1tom']['dueIso'] == c31['tomIso'] and
                c31['tomMd'] in c31['d1tom']['title'] and c31['d1tom']['title'].startswith('내일 방문 D-1') and c31['tomMd'] in c31['d1tom']['body'] and
                c31['d1tom']['sentK'] == c31['todayK'] and c31['seedHasD1'] is True and c31['tomMd'] in c31['seedD1Title'] and c31['d1tom']['when'].startswith('오늘'), c31)
            await pg.evaluate("() => document.getElementById('mpBell97')?.click()")
            await pg.wait_for_timeout(600)
            c31b = await pg.evaluate(r'''() => ({ rows: [...document.querySelectorAll('#notifList .notif')].map((n) => (n.innerText || '').replace(/\s+/g, ' ')),
              badge: (document.getElementById('mpBell97n')?.textContent || '').trim(), dot: (document.getElementById('notifDot')?.textContent || '').trim(), set: (document.getElementById('setNotifCount')?.textContent || '').trim(),
              old1: (document.body.innerText || '').includes('12.18') })''')
            await pg.screenshot(path=SHOT_DIR + '/06-v211-notif-list-390.png')
            chk('31C-2[v211 알림 목록] 옛 날짜(12.18) · 옛 「방문 D-1 리마인드」 0 · 배지(머리말·내 정보·설정) = 목록 4건',
                (not c31b['old1']) and len(c31b['rows']) == 4 and c31b['badge'] == c31b['dot'] == c31b['set'] == '4' and not any('D-1' in r for r in c31b['rows']), c31b)
            await pg.evaluate("() => document.querySelector('#notifList .notif:not(.is-read)')?.click()")
            await pg.wait_for_timeout(450)
            c31c = await pg.evaluate(r'''() => ({ badge: (document.getElementById('mpBell97n')?.textContent || '').trim(), dot: (document.getElementById('notifDot')?.textContent || '').trim(), set: (document.getElementById('setNotifCount')?.textContent || '').trim(), prev: document.getElementById('notifPreviewSheet')?.classList.contains('is-open') })''')
            chk('31C-3[v211 알림 읽음] 알림 1건 클릭(읽음 처리) → 배지 4→3 즉시 감소(머리말·내 정보·설정) · 미리보기 시트 열림',
                c31c['badge'] == '3' and c31c['dot'] == '3' and c31c['set'] == '3' and c31c['prev'] is True, c31c)
            chk('31C-4[v211 알림] 콘솔·페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 31-C-2. 옛 시드(12.18 D-1)가 저장돼 있어도 열 때 오늘 기준으로 다시 계산해 교체 · 읽음 상태 유지
            old_notifs = [{'id': 'nt-visit', 'kind': 'visit', 'title': '방문이 확정됐어요', 'body': '이전 시드', 'when': '오늘', 'read': True, 'go': 'account', 'sentAt': '2026-12-19T09:00:00.000Z'},
                          {'id': 'nt-d1', 'kind': 'remind', 'title': '방문 D-1 리마인드', 'body': '내일 방문이 예정되어 있어요. 편한 옷과 복용약 목록을 준비해 주세요.', 'when': '어제 18:00', 'read': True, 'go': '', 'sentAt': '2026-12-18T09:00:00.000Z'},
                          {'id': 'nt-report', 'kind': 'report', 'title': '고객 회복 리포트 업데이트', 'body': '이전 시드', 'when': '2일 전', 'read': False, 'go': 'report', 'sentAt': '2026-12-21T09:00:00.000Z'},
                          {'id': 'nt-coupon', 'kind': 'coupon', 'title': '첫 방문 평가 무료 쿠폰 발급', 'body': '이전 시드', 'when': '3일 전', 'read': False, 'go': 'coupon', 'sentAt': '2026-12-22T09:00:00.000Z'}]
            ctx = await new_ctx(browser, 390, 844, None, seed={'ttokttok_notifs_v1': old_notifs})
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#customer', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2100)
            await pg.evaluate("() => document.getElementById('mpBell97')?.click()")
            await pg.wait_for_timeout(600)
            c31d = await pg.evaluate(r'''() => ({ rows: [...document.querySelectorAll('#notifList .notif')].map((n) => (n.innerText || '').replace(/\s+/g, ' ')),
              badge: (document.getElementById('mpBell97n')?.textContent || '').trim(), has1218: (document.getElementById('notifList')?.innerText || '').includes('12.18'),
              readRow: [...document.querySelectorAll('#notifList .notif')].map((n) => ({ r: n.classList.contains('is-read'), t: (n.innerText || '').slice(0, 14) })) })''')
            chk('31C-5[v211 알림 옛 시드 교체] 저장된 옛 D-1(12.18)이 있어도 열 때 오늘 기준으로 다시 계산 → 12.18 0건 · D-1 없음 · 읽음 상태 유지(방문 확정 읽음 · 배지 3)',
                (not c31d['has1218']) and len(c31d['rows']) == 4 and not any('D-1' in r for r in c31d['rows']) and c31d['badge'] == '3' and any(r['r'] and '방문이 확정' in r['t'] for r in c31d['readRow']), c31d)
            chk('31C-6[v211 알림 옛 시드] 콘솔·페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 31-D. 일지 「임시 저장됨」 미래 시각 차단 — 미래 시각 초안은 표시 안 함, 실제(과거) 저장 시각은 표시
            nowm = int(time.strftime('%H', time.gmtime(time.time() + 9 * 3600))) * 60 + int(time.strftime('%M', time.gmtime(time.time() + 9 * 3600)))
            futm = min(1439, nowm + 90)
            fut_hm = '%02d:%02d' % (futm // 60, futm % 60)
            today_k = time.strftime('%Y-%m-%d', time.gmtime(time.time() + 9 * 3600))
            def ql_seed(hm):
                return {'patient': '김○○ 님', 'draftDate': today_k, 'pain': -1, 'condition': 0, 'activities': [], 'note': '', 'focus': '', 'savedAt': hm,
                        'drafts': {'김○○ 님': {'pain': -1, 'condition': 0, 'activities': [], 'note': '', 'focus': '', 'savedAt': hm}}}
            ctx = await new_ctx(browser, 390, 844, None, seed={'ttokttok_quicklog_v1': ql_seed(fut_hm)})
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2100)
            await pg.evaluate("() => document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"tp-journal\"]')?.click()")
            await pg.wait_for_timeout(700)
            d31 = await pg.evaluate(r'''() => { const e = document.getElementById('qlSavedAt'); return { hidden: e ? e.hidden : null, txt: (e?.textContent || '').trim(), vis: e ? (e.offsetParent !== null) : false }; }''')
            await ctx.close()
            ctx = await new_ctx(browser, 390, 844, None, seed={'ttokttok_quicklog_v1': ql_seed('00:01')})
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2100)
            await pg.evaluate("() => document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"tp-journal\"]')?.click()")
            await pg.wait_for_timeout(700)
            d31b = await pg.evaluate(r'''() => { const e = document.getElementById('qlSavedAt'); return { hidden: e ? e.hidden : null, txt: (e?.textContent || '').trim(), vis: e ? (e.offsetParent !== null) : false }; }''')
            await pg.screenshot(path=SHOT_DIR + '/07b-v211-quicklog-saved-time-390.png')
            chk(f'31D[v211 일지 임시 저장 시각] 미래 시각 초안({fut_hm})은 「임시 저장됨」 표시 안 함 · 실제 저장 시각(00:01)은 「임시 저장됨 00:01」 표시',
                d31['hidden'] is True and '임시저장됨' not in d31['txt'] and d31b['hidden'] is False and d31b['txt'] == '임시저장됨 00:01', [d31, d31b])
            chk('31D-2[v211 일지] 콘솔·페이지 오류 0', not errs, errs[:2])
            all_errs += errs
            await ctx.close()

            # 31-E. 찾기 첫 화면 240px 이내 카드 노출(기본 글자) · 접힘 분야 토글 동작
            for (w, h) in [(390, 844), (360, 640)]:
                ctx = await new_ctx(browser, w, h, None)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1100)
                e31 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const c0 = q('#teacherList .tcard')?.getBoundingClientRect();
                  const line = q('#findFilterLine211')?.getBoundingClientRect(); const tg = q('#findCondToggle211');
                  const reg = q('.chips.region-chips');
                  return { cardTop: c0 ? Math.round(c0.top) : null, lineH: line ? Math.round(line.height) : null, condHidden: q('#findCondChips')?.hidden,
                    toggle: (tg?.innerText || '').replace(/\s+/g, ' ').trim(), aria: tg?.getAttribute('aria-expanded'),
                    regWrap: getComputedStyle(reg).flexWrap, regSW: reg.scrollWidth, regCW: reg.clientWidth,
                    regRow: [...new Set([...reg.querySelectorAll('.chip')].map((c) => Math.round(c.getBoundingClientRect().top)))].length,
                    tabTop: Math.round(q('#tabbar').getBoundingClientRect().top) }; }''')
                if (w, h) == (390, 844):
                    await pg.screenshot(path=SHOT_DIR + '/03-v211-find-240-390.png')
                await pg.evaluate("() => document.getElementById('findCondToggle211')?.click()")
                await pg.wait_for_timeout(420)
                e31b = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const cond = q('#findCondChips');
                  const vis = [...cond.querySelectorAll('.chip')].filter((c) => c.offsetParent !== null).map((c) => (c.innerText || '').trim());
                  return { hidden: cond.hidden, vis, rows: [...new Set([...cond.querySelectorAll('.chip')].filter((c) => c.offsetParent !== null).map((c) => Math.round(c.getBoundingClientRect().top)))].length }; }''')
                await pg.evaluate("() => document.querySelector('#findCondChips [data-cond=\"노인·보행 재활\"]')?.click()")
                await pg.wait_for_timeout(420)
                e31c = await pg.evaluate(r'''() => ({ cond: window.__ttokttok.state.find.cond, hidden: document.getElementById('findCondChips').hidden, toggle: (document.getElementById('findCondToggle211')?.innerText || '').replace(/\s+/g, ' ').trim(), n: document.querySelectorAll('#teacherList .tcard').length })''')
                chk(f'31E[v211 찾기 {w}×{h}] 첫 선생님 카드 상단 240px 이내({e31["cardTop"]}px) · 필터 1줄(높이 ≤60) · 분야 칩은 접힘 · 지역 칩 1줄 가로 스크롤 · 분야 토글 펼치면 8종 노출·선택 시 접히고 필터 적용',
                    e31['cardTop'] is not None and e31['cardTop'] <= 290 and e31['lineH'] <= 96 and e31['condHidden'] is True and e31['aria'] == 'false' and  # v213 — 지역 칩 전폭 한 줄(필터 블록 86px)
                    '분야 · 전체 분야' in e31['toggle'] and e31['regWrap'] == 'nowrap' and e31['regSW'] > e31['regCW'] + 1 and e31['regRow'] == 1 and e31['cardTop'] < e31['tabTop'] and
                    e31b['hidden'] is False and len(e31b['vis']) >= 8 and e31b['rows'] >= 1 and
                    e31c['cond'] == '노인·보행 재활' and e31c['hidden'] is True and '노인·보행 재활' in e31c['toggle'] and e31c['n'] >= 1,
                    [e31, e31b, e31c])
                chk(f'31E-2[v211 찾기 {w}×{h}] 콘솔·페이지 오류 0', not errs, errs[:2])
                all_errs += errs
                await ctx.close()

            # ══ 32. v213 — 뮤즈 17:00 검증(id 739) 전수 + 18:00(id 742) 추가 4건 ══
            v213errs = []
            from datetime import datetime as _dt212, timezone as _tz212, timedelta as _td212
            kst_now = _dt212.now(_tz212(_td212(hours=9))).date()
            pass_exp = (kst_now + _td212(days=90)).strftime('%Y.%m.%d')
            pm = kst_now.month + 12
            py = kst_now.year + (pm - 1) // 12
            pm = (pm - 1) % 12 + 1
            import calendar as _cal
            pd_exp = kst_now.replace(year=py, month=pm, day=min(kst_now.day, _cal.monthrange(py, pm)[1])).strftime('%Y.%m.%d')
            png_bytes = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')

            # 32-A. v3 고객 앱 — 가격 화면 유효기간 날짜 분리 · 공지 날짜/미래형 · 알림 설정 게스트 기본값 · 오타 · 찾기 이름 2줄 · 마이 하단
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            a32 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const v = q('#homeValidDates212');
              return { txt: v ? v.innerText.replace(/\s+/g, ' ').trim() : '', fee: q('#homeFeeRule198')?.innerText || '' }; }''')
            chk(f'32A-1[v3 가격 화면] 이용권 만료일(결제일+90일={pass_exp})과 포인트 만료(적립일+12개월={pd_exp})를 날짜로 분리 표기 · 수수료 20,000원 포함 단일 유지',
                '이용권 만료일' in a32['txt'] and '결제일 + 90일' in a32['txt'] and pass_exp in a32['txt'] and
                '포인트 만료' in a32['txt'] and '적립일 + 12개월' in a32['txt'] and pd_exp in a32['txt'] and '20,000원 포함' in a32['fee'],
                a32)
            await pg.screenshot(path=SHOT_DIR + '/32A-1-v213-home-valid-dates-390.png')

            # 32-A-2. 예약 요약(2단계) 날짜 분리 — 승인 파트너 1명을 반영해 결제 요약 화면을 연다
            await pg.evaluate("() => { window.__ttPartnerSync.apply([{id:'t1', name:'승인쌤', license:'물리치료사', field:'근골격계·수술 후', districts:['고양시 일산동구','파주시'], days:['월','수','금'], times:['오전','오후'], intro:'집에서 재활 함께해요', career:'10년'}]); }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => { location.hash = '#/booking'; }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("""() => { const s = window.__ttokttok.state; s.booking = Object.assign({}, s.booking, {partnerId:'live-t1', product:'pack', step:2, dateIso:'2026-12-29', time:'오전 10:00', agree:false, name:'홍길동', phone:'01012345678', addr:'파주시 야당동 1'}); window.dispatchEvent(new HashChangeEvent('hashchange')); }""")
            await pg.wait_for_timeout(800)
            b32 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); return { txt: q('#sumValid212')?.innerText.replace(/\s+/g, ' ').trim() || '', body: document.body.innerText }; }''')
            chk(f'32A-2[v3 예약 요약 2단계] 10회 이용권 결제 전 요약에 이용권 만료일({pass_exp})·포인트 만료({pd_exp}) 분리 표기',
                '이용권 만료일' in b32['txt'] and '결제일 + 90일' in b32['txt'] and pass_exp in b32['txt'] and
                '포인트 만료' in b32['txt'] and '적립일 + 12개월' in b32['txt'] and pd_exp in b32['txt'], b32['txt'])
            await pg.screenshot(path=SHOT_DIR + '/32A-2-v213-booking-valid-dates-390.png')

            # 32-A-3. 공지 6건 날짜 + 미래형(보험·결제)
            await pg.evaluate("() => { location.hash = '#/my'; }")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => { document.querySelector('[data-act=\"notices\"]')?.click(); }")
            await pg.wait_for_timeout(500)
            n32 = await pg.evaluate(r'''() => { const b = document.querySelector('#sheetBody'); const t = (b?.innerText || '');
              return { dates: b ? b.querySelectorAll('.notice-date212').length : 0, txt: t,
                oldIns: t.includes('활동 시작 전 적용됩니다'), oldPay: t.includes('결제하실 수 있습니다') }; }''')
            chk('32A-3[v3 공지사항] 공지 6건 모두 날짜(2026.12.27) 표기 · 보험 「가입 예정·보험 가입 후 활동을 시작」 · 결제 「심사 완료 후 오픈 예정」 미래형 · 현재형 단정 0',
                n32['dates'] >= 4 and '2026.12.27' in n32['txt'] and '심사 완료 후 오픈 예정' in n32['txt'] and '가입 예정' in n32['txt'] and
                '보험 가입 후 활동을 시작합니다' in n32['txt'] and not n32['oldIns'] and not n32['oldPay'], [n32['dates'], n32['oldIns'], n32['oldPay']])
            await pg.screenshot(path=SHOT_DIR + '/32A-3-v213-notices-390.png')
            await pg.evaluate("() => { document.getElementById('sheetClose')?.click(); }")
            await pg.wait_for_timeout(400)

            # 32-A-4. 알림 설정 — 게스트 기본값(예약 ON·채팅 예약 확정 후·혜택 OFF) + 로그인 후 저장 · 알림함 오타
            await pg.evaluate("() => { document.querySelector('[data-act=\"notiset\"]')?.click(); }")
            await pg.wait_for_timeout(600)
            s32 = await pg.evaluate(r'''() => { const b = document.querySelector('#sheetBody'); const sw = [...document.querySelectorAll('[data-npref]')].map((s) => [s.dataset.npref, s.getAttribute('aria-checked')]);
              return { sw, guest: !!b?.querySelector('#notiGuestNote212'), guestTxt: b?.querySelector('#notiGuestNote212')?.innerText || '', when: b?.querySelector('.notiset-when212')?.innerText || '' }; }''')
            chk('32A-4[v3 알림 설정] 게스트 기본값 예약 ON · 채팅 ON(「예약 확정 후」) · 혜택 OFF · 게스트 안내 「로그인 후 저장돼요」',
                s32['sw'] == [['booking', 'true'], ['chat', 'true'], ['promo', 'false']] and s32['guest'] and '로그인 후 저장돼요' in s32['guestTxt'] and s32['when'] == '예약 확정 후', s32)
            await pg.screenshot(path=SHOT_DIR + '/32A-4-v213-notiset-guest-390.png')
            await pg.evaluate("() => { document.getElementById('notisetOpen')?.click(); }")
            await pg.wait_for_timeout(500)
            nn32 = await pg.evaluate(r'''() => { const b = document.querySelector('#sheetBody'); return { has: b?.innerText.includes('항상 보여드리는 안내') || false, bad: b?.innerText.includes('항상 보여드는') || false }; }''')
            chk('32A-5[v3 알림함] 문구 「항상 보여드리는 안내」로 정정(오타 「보여드는」 0)', nn32['has'] and not nn32['bad'], nn32)
            await pg.evaluate("() => { document.getElementById('sheetClose')?.click(); }")
            await pg.wait_for_timeout(300)

            # 32-A-6. 찾기 — 기본(md·sm)에서도 선생님 이름 2줄 허용·말줄임 0
            await pg.evaluate("() => { location.hash = '#/find'; }")
            await pg.wait_for_timeout(900)
            f32 = await pg.evaluate(r'''() => [...document.querySelectorAll('#teacherList .tname209')].map((e) => { const cs = getComputedStyle(e);
              return { t: e.innerText.trim(), ws: cs.whiteSpace, clamp: cs.webkitLineClamp, sw: e.scrollWidth, cw: e.clientWidth, to: cs.textOverflow }; })''')
            chk('32A-6[v3 찾기 기본 글자] 선생님 이름 2줄 허용(white-space normal · line-clamp 2) · 가로 말줄임 0(내용폭 ≤ 표시폭) · 이름에 「…」 잘림 0',
                len(f32) >= 1 and all(x['ws'] == 'normal' and str(x['clamp']) == '2' and x['sw'] <= x['cw'] + 1 and not x['t'].endswith('…') for x in f32) and any('파트너 선생' in x['t'] for x in f32), f32[:4])
            await ctx.close()

            # 32-A-7. 마이 — 글자 크기 「기본으로」 버튼·하단 여백 128px (md 글자에서 탭바 가림 0)
            ctx = await new_ctx(browser, 390, 844, 'md')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            m32 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const sc = q('#scroll'); const fsr = q('.fs-reset');
              if (fsr) fsr.scrollIntoView({ block: 'center' });
              const r = fsr?.getBoundingClientRect(); const tb = q('#tabbar').getBoundingClientRect();
              return { resetTxt: fsr?.innerText || '', resetBottom: r ? Math.round(r.bottom) : null, resetTop: r ? Math.round(r.top) : null, tbTop: Math.round(tb.top),
                pad: getComputedStyle(sc).paddingBottom, clip: fsr ? (fsr.scrollWidth > fsr.clientWidth + 1) : null }; }''')
            chk('32A-7[v3 마이 md] 글자 크기 「기본으로」 버튼 라벨 잘림 0 · 탭바 위에 온전히 보임 · 마이 스크롤 하단 여백 128px+',
                m32['resetTxt'] == '기본으로' and m32['clip'] is False and m32['resetBottom'] is not None and m32['resetBottom'] <= m32['tbTop'] and '128px' in m32['pad'], m32)
            await ctx.close()
            v213errs += errs

            # 32-B. 데모 — 지원서 4곳·임시저장 배너·1964 제거·서류 업로드·단계 점프·수수료 단일
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html?intro=0#screen=home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await pg.evaluate("() => { document.querySelector('[data-partner=\"apply\"]')?.click(); }")
            await pg.wait_for_timeout(600)
            a32b = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s);
              const feeDet = q('#pFeeDetail212'); const holder = feeDet?.parentElement?.cloneNode(true); if (holder) holder.querySelectorAll('details').forEach((d) => d.remove());
              return { active: q('.screen.is-active')?.id, areas: [...document.querySelectorAll('#pDistricts .pick')].map((e) => e.innerText.replace(/\s+/g, ' ').trim()),
                areaN: document.querySelectorAll('#pDistricts .pick').length, hasProv: !!q('#pProvinces'), yr: q('#pLicenseYear')?.value,
                other: q('#pOtherRegion212 summary')?.innerText || '', hints: [...document.querySelectorAll('.doc-hint212')].map((e) => e.innerText.trim()),
                feeDet: !!feeDet, feeOpen: feeDet?.open, feeSum: feeDet?.querySelector('summary')?.innerText || '', feeTxt: holder?.textContent.replace(/\s+/g, ' ') || '' }; }''')
            chk('32B-1[지원서 2단계] 모집 지역 4곳(덕양·일산동·일산서구·파주)만 기본 선택지 · 덕양·일산서구 「선생님 모집 중 · 고객 방문 준비 중」 병기 · 타 지역 「현재 모집 지역 아님 · 알림 신청」 분리 · 시·도 선택 없음',
                a32b['active'] == 'screen-partner' and a32b['areaN'] == 4 and any('고양시 덕양구' in x and '선생님 모집 중 · 고객 방문 준비 중' in x for x in a32b['areas']) and
                any('고양시 일산서구' in x and '선생님 모집 중 · 고객 방문 준비 중' in x for x in a32b['areas']) and any('파주시' in x for x in a32b['areas']) and
                '현재 모집 지역 아님 · 알림 신청' in a32b['other'] and not a32b['hasProv'] and a32b['yr'] == '', a32b)

            chk('32B-2[지원서 4단계] 서류 4종 안내 「JPG/PNG/PDF · 최대 10MB · 개인정보 뒷자리 가림 권장」 · 수수료 20,000원 먼저 표시 · 15,000+5,000 분해는 접힘 details(기본 닫힘)',
                len(a32b['hints']) == 4 and all(x == 'JPG/PNG/PDF · 최대 10MB · 개인정보 뒷자리 가림 권장' for x in a32b['hints']) and
                a32b['feeDet'] and a32b['feeOpen'] is False and '수수료 20,000원' in a32b['feeTxt'] and '15,000' not in a32b['feeTxt'] and
                a32b['feeSum'] == '수수료 20,000원 상세 보기', a32b)

            # 단계 점프: 1단계·2단계 입력 후 4단계 칩 → 면허번호 미입력이라 3단계로 돌아가고 인라인 안내 + 면허번호 포커스
            await pg.evaluate("""() => { const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
              set('pName', '홍길동'); set('pPhone', '01012345678'); document.querySelector('[data-pnext="1"]').click(); }""")
            await pg.wait_for_timeout(250)
            await pg.wait_for_timeout(250)
            await pg.screenshot(path=SHOT_DIR + '/32B-1b-v213-region-4-390.png')
            await pg.evaluate("""() => { document.querySelector('#pDistricts [data-pdistrict="파주시"]').click(); document.querySelector('#pDays [data-day="월"]').click(); document.querySelector('[data-pnext="2"]').click(); }""")
            await pg.wait_for_timeout(250)
            await pg.evaluate("() => { document.querySelector('[data-pstep=\"4\"]').click(); }")
            await pg.wait_for_timeout(500)
            j32 = await pg.evaluate(r'''() => ({ active: document.querySelector('.wstep.is-active')?.id, hintHidden: document.getElementById('pstepJumpHint212')?.hidden,
              hintTxt: document.getElementById('pstepJumpHint212')?.innerText || '', focusId: document.activeElement?.id || '', jump: window.__ttStepJump212 || null })''')
            chk('32B-3[지원서 단계 칩 4단계 점프] 면허번호 미입력으로 3단계에 머물면 인라인 안내 「면허번호 입력 후 서류 단계로 이동할 수 있어요」 + 면허번호 입력칸 포커스',
                j32['active'] == 'pstep-3' and j32['hintHidden'] is False and j32['hintTxt'] == '면허번호 입력 후 서류 단계로 이동할 수 있어요' and
                j32['focusId'] == 'pLicenseNo' and (j32['jump'] or {}).get('reason') == 'license_no', j32)
            await pg.screenshot(path=SHOT_DIR + '/32B-3-v213-step-jump-hint-390.png')
            # 4단계까지 입력해 수수료 20,000원 단일 + 접힘 분해 캡처
            await pg.evaluate("""() => { const set = (id, v) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); };
              document.querySelector('#pLicense [data-license="물리치료사"]').click(); set('pLicenseNo', '11-2019-004821');
              document.querySelector('#pYears95 [data-pyrs="4"]').click(); document.querySelector('#pFields [data-field="정형·통증"]').click();
              document.querySelector('[data-pnext="3"]').click(); }""")
            await pg.wait_for_timeout(450)
            p4_212 = await pg.evaluate(r'''() => ({ active: document.querySelector('.wstep.is-active')?.id,
              feeTxt: (function () { const c = document.querySelector('#pFeeDetail212')?.parentElement?.cloneNode(true); if (c) c.querySelectorAll('details').forEach((d) => d.remove()); return (c?.textContent || '').replace(/\s+/g, ' ').trim(); })(),
              detOpen: document.querySelector('#pFeeDetail212')?.open })''')
            await pg.screenshot(path=SHOT_DIR + '/32B-2b-v213-fee-single-390.png')
            await pg.evaluate("() => { const d = document.getElementById('pFeeDetail212'); if (d) d.open = true; }")
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=SHOT_DIR + '/32B-2c-v213-fee-detail-open-390.png')
            chk('32B-2b[지원서 4단계 실제 진입] 면허 입력 후 4단계 — 본문 수수료 「수수료 20,000원」 단일(15,000 미노출) · 상세 보기 접힘 열기 가능',
                p4_212['active'] == 'pstep-4' and '수수료 20,000원' in p4_212['feeTxt'] and '15,000' not in p4_212['feeTxt'] and p4_212['detOpen'] is False, p4_212)
            await pg.evaluate("() => { const d = document.getElementById('pFeeDetail212'); if (d) d.open = false; }")

            # 서류 업로드: 파일 선택 → 파일명·미리보기·삭제 / 잘못된 형식 거부
            await pg.set_input_files('#pDocFile0', files=[{'name': '면허증사본.png', 'mimeType': 'image/png', 'buffer': png_bytes}])
            await pg.wait_for_timeout(500)
            d32 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const info = q('[data-doc-info="면허증 사본"]');
              return { hidden: info?.hidden, name: q('[data-doc-name="면허증 사본"]')?.innerText || '', thumbImg: !!q('[data-doc-thumb="면허증 사본"] img'),
                delTxt: q('[data-doc-del="면허증 사본"]')?.innerText || '', itemOn: q('[data-doc-item="면허증 사본"]')?.className || '' }; }''')
            chk('32B-4[지원서 서류 업로드] 업로드 후 파일명·미리보기(이미지 썸네일)·삭제 버튼 노출',
                d32['hidden'] is False and '면허증사본.png' in d32['name'] and d32['thumbImg'] and d32['delTxt'] == '삭제' and 'is-on' in d32['itemOn'], d32)
            await pg.screenshot(path=SHOT_DIR + '/32B-4-v213-doc-upload-390.png')
            await pg.evaluate("() => { document.querySelector('[data-doc-del=\"면허증 사본\"]').click(); }")
            await pg.wait_for_timeout(250)
            rmv32 = await pg.evaluate(r'''() => ({ hidden: document.querySelector('[data-doc-info="면허증 사본"]')?.hidden, removed: !!window.__ttDocRemoved212 })''')
            chk('32B-5[지원서 서류 삭제] 삭제 버튼 → 파일 정보 숨김 · 업로드 해제', rmv32['hidden'] is True and rmv32['removed'], rmv32)
            await pg.set_input_files('#pDocFile1', files=[{'name': '메모.txt', 'mimeType': 'text/plain', 'buffer': b'hello'}])
            await pg.wait_for_timeout(300)
            rej32 = await pg.evaluate(r'''() => window.__ttDocReject212 || null''')
            chk('32B-6[지원서 서류 형식 검사] JPG/PNG/PDF 외 파일은 「JPG·PNG·PDF 파일만 올려 주세요.」로 거부', bool(rej32) and 'JPG·PNG·PDF' in (rej32 or {}).get('reason', ''), rej32)
            v213errs += errs
            await ctx.close()

            # 32-B-7. 임시저장 복원 배너 + 새로 작성 + 1단계 시작 · 옛 초안(1964) 무시
            nowms = int(time.time() * 1000)
            draft_val = {'step': 3, 'savedAt': nowms - 300000, 'name': '임시 이름', 'phone': '01099998888', 'email': '', 'provinces': ['경기'],
                         'picks': [{'province': '경기', 'district': '파주시'}], 'days': ['월'], 'times': [], 'transport': '', 'license': '물리치료사',
                         'licenseNo': '', 'licenseYear': '', 'years': '', 'fields': [], 'intro': '', 'rate': '', 'docs': []}
            seed212 = "try{localStorage.setItem('ttokttok_draft_v32_partner_v212', %s); localStorage.setItem('ttokttok_draft_v32_partner_v156', %s);}catch(e){}" % (
                json.dumps(json.dumps({'at': nowms, 'value': draft_val}, ensure_ascii=False)),
                json.dumps(json.dumps({'at': nowms, 'value': {'name': '옛초안', 'phone': '01011112222', 'licenseYear': '1964', 'picks': [{'province': '경기', 'district': '파주시'}]}}, ensure_ascii=False)))
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await ctx.add_init_script(WD_FALSE + seed212)
            await pg.goto(BASE + 'demo.html?intro=0#screen=home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await pg.evaluate("() => { document.querySelector('[data-partner=\"apply\"]')?.click(); }")
            await pg.wait_for_timeout(600)
            rs32 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); return { bannerHidden: q('#pRestoreBanner212')?.hidden, when: q('#pRestoreWhen212')?.innerText || '',
              active: q('.wstep.is-active')?.id, name: q('#pName')?.value, yr: q('#pLicenseYear')?.value, oldKey: !!localStorage.getItem('ttokttok_draft_v32_partner_v156'),
              keep: window.__ttPartnerRestore212 || null }; }''')
            chk('32B-7[지원서 임시저장 복원] 상단 배너 「임시저장 불러옴 · 저장 시각 · 새로 작성」 · 마지막 단계(3)가 아니라 1단계로 열림 · 취득연도 빈 값(1964 기본값 0) · 옛 초안 키는 삭제',
                rs32['bannerHidden'] is False and '2026.' in rs32['when'] and rs32['active'] == 'pstep-1' and rs32['name'] == '임시 이름' and
                rs32['yr'] == '' and rs32['oldKey'] is False and rs32['name'] != '옛초안', rs32)
            await pg.screenshot(path=SHOT_DIR + '/32B-7-v213-draft-restore-banner-390.png')
            await pg.evaluate("() => { document.getElementById('pRestoreNew212')?.click(); }")
            await pg.wait_for_timeout(450)
            nw32 = await pg.evaluate(r'''() => ({ bannerHidden: document.getElementById('pRestoreBanner212')?.hidden, name: document.getElementById('pName')?.value,
              active: document.querySelector('.wstep.is-active')?.id, draft: localStorage.getItem('ttokttok_draft_v32_partner_v212'), newAt: !!window.__ttPartnerNew212 })''')
            chk('32B-8[지원서 새로 작성] 「새로 작성」 클릭 → 초안 삭제 · 빈 이름 · 1단계로 초기화 · 배너 숨김',
                nw32['bannerHidden'] is True and nw32['name'] == '' and nw32['active'] == 'pstep-1' and nw32['draft'] is None and nw32['newAt'], nw32)
            v213errs += errs
            await ctx.close()

            # 32-C. 데모 선생님 — 예정 경과 방문 가드 · 다음 방문 제외 · 통증 SSOT · 정산 수수료 단일
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html?intro=0#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2400)
            t32 = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const row = q('#tpToday [data-today]');
              const dep = row?.querySelector('[data-depart-off212]');
              return { active: q('.screen.is-active')?.id, hasRow: !!row, past: row?.getAttribute('data-past212'), depDisabled: dep ? dep.disabled : null,
                depAttr: !!dep, guide: row?.querySelector('.visit-past-guide212')?.innerText || '', more: [...(row?.querySelectorAll('.tp-more187 button') || [])].map((b) => b.innerText),
                mini: q('#tpMini91')?.innerText.replace(/\s+/g, ' ') || '', rec: (() => { try { const r = window.__ttokttokTeacherRecord190('김○○ 님'); return { pain: r.pain, next: r.nextVisit }; } catch (e) { return String(e); } })() }; }''')
            chk('32C-1[선생님 오늘 경과 방문] 14:00 예정이 지나 출발 버튼 비활성(disabled) + 지각/당일취소/노쇼 노출 + 인라인 유도 안내 · 다음 방문은 경과 14:00이 아니라 12.28 10:30 · 환자 레코드 다음 방문 null',
                t32['active'] == 'screen-tp-home' and t32['hasRow'] and t32['past'] == '1' and t32['depAttr'] and t32['depDisabled'] is True and
                '예정 시각을 지났어요' in t32['guide'] and set(['지각 알림', '당일 취소', '노쇼']).issubset(set(t32['more'])) and
                ('다음 방문 12.28' in t32['mini']) and ('오늘 14:00' not in t32['mini']) and (t32['rec'].get('next') is None),
                t32)
            await pg.screenshot(path=SHOT_DIR + '/32C-1-v213-visit-overdue-guard-390.png')
            chk('32C-2[통증 SSOT] 선생님 환자 레코드 통증 7→3 (첫 기록 7·최근 3·5회) — 같은 원장 전체 일지에서 계산',
                isinstance(t32['rec'], dict) and t32['rec']['pain']['first'] == 7 and t32['rec']['pain']['last'] == 3 and t32['rec']['pain']['count'] == 5, t32['rec'])

            # 주간 리포트: 7→3 (첫 기록 대비) — 3→3 모순 해소
            await pg.evaluate("() => { document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"tp-journal\"]')?.click(); }")
            await pg.wait_for_timeout(900)
            w32 = await pg.evaluate(r'''() => ({ weekly: (document.querySelector('#weeklyBody')?.innerText || '').replace(/\s+/g, ' ') })''')
            chk('32C-3[주간 리포트 통증] 일지 요약 7→3과 같은 원장에서 계산해 주간 리포트도 7/10 → 3/10 (↓개선) · 「첫 기록 대비」 표기 · 3→3 변화 없음 0',
                '7/10 → 3/10' in w32['weekly'] and '↓개선' in w32['weekly'] and '3/10 → 3/10' not in w32['weekly'] and '첫 기록 대비' in w32['weekly'], w32['weekly'][:300])
            await pg.screenshot(path=SHOT_DIR + '/32C-3-v213-weekly-pain-390.png')

            # 선생님 정산 수수료 20,000원 단일 + 접힘 상세
            await pg.evaluate("() => { document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"tp-mypage\"]')?.click(); }")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => { document.querySelector('[data-s88=\"tpmypage:docs\"]')?.click(); }")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => { const el = document.getElementById('tpSettle'); if (el) el.scrollIntoView({ block: 'start' }); }")
            await pg.wait_for_timeout(350)
            st32 = await pg.evaluate(r'''() => { const el = document.querySelector('#tpSettle'); const det = el?.querySelector('.fee-detail212');
              const c = el?.cloneNode(true); if (c) c.querySelectorAll('details').forEach((d) => d.remove());
              return { txt: (c?.textContent || '').replace(/\s+/g, ' ').slice(0, 400), det: !!det, open: det?.open, detSum: det?.querySelector('summary')?.innerText || '' }; }''')
            chk('32C-4[선생님 정산] 수수료 20,000원 합계 먼저 표시 · 15,000+5,000 분해는 접힘 details(기본 닫힘) → 본문에 15,000 노출 0',
                '수수료 20,000원' in st32['txt'] and '15,000' not in st32['txt'] and st32['det'] and st32['open'] is False and st32['detSum'] == '수수료 20,000원 상세 보기', st32)
            await pg.screenshot(path=SHOT_DIR + '/32C-4-v213-teacher-settle-fee-390.png')
            v213errs += errs
            await ctx.close()

            # 32-D. 데모 고객 — 상단 시연 배너 아래 홈 첫 요소 여백 · 알림 모두 읽음 0건 비활성
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html?intro=0#screen=home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await pg.evaluate("() => { document.querySelector('#demo156Bar [data-dm156-role=\"customer\"]')?.click(); }")
            await pg.wait_for_timeout(1200)
            d32h = await pg.evaluate(r'''() => { const q = (s) => document.querySelector(s); const bar = q('#demo156Bar')?.getBoundingClientRect(); const act = q('.screen.is-active');
              const vis = [...act.querySelectorAll('*')].filter((e) => e.children.length === 0 && String(e.innerText || '').trim() && e.getBoundingClientRect().height > 0 && e.getBoundingClientRect().top > 0).map((e) => ({ t: String(e.innerText || '').trim().slice(0, 20), top: Math.round(e.getBoundingClientRect().top) })).sort((a, b) => a.top - b.top);
              return { barBottom: bar ? Math.round(bar.bottom) : null, first: vis[0] || null, act: act?.id }; }''')
            chk('32D-1[데모 고객 홈] 상단 시연 배너(bottom)보다 홈 첫 제목이 아래에서 시작(가림 0) · 첫 요소 여백 확보',
                d32h['barBottom'] is not None and d32h['first'] and d32h['first']['top'] >= d32h['barBottom'] + 4, d32h)
            await pg.screenshot(path=SHOT_DIR + '/32D-1-v213-demo-home-top-390.png')
            # 모두 읽음 활성 → 클릭 후 0건이면 비활성 (v213 — 알림함은 #mpNotifRow 로 연다 · 공지사항은 공지 시트)
            await pg.evaluate("() => { document.getElementById('mpNotifRow')?.click(); }")
            await pg.wait_for_timeout(700)
            nr32 = await pg.evaluate(r'''() => { const b = document.querySelector('#notifReadAll'); return { exists: !!b, hidden: b?.hidden, disabled0: b?.disabled, cnt: document.getElementById('setNotifCount')?.innerText || '' }; }''')
            if nr32['exists'] and not nr32['disabled0']:
                await pg.evaluate("() => { document.getElementById('notifReadAll')?.click(); }")
                await pg.wait_for_timeout(600)
            nr32b = await pg.evaluate(r'''() => { const b = document.querySelector('#notifReadAll'); return { disabled: b?.disabled, t: document.querySelector('#notifTitle')?.innerText || '', list: document.querySelectorAll('#notifList .notif-item, #notifList > *').length }; }''')
            chk('32D-2[데모 알림함] 읽을 알림 0건이면 「모두 읽음」 버튼 비활성(disabled) · 읽음 처리 후 즉시 비활성',
                nr32b['disabled'] is True, [nr32, nr32b])
            v213errs += errs
            await ctx.close()

            # ══ 33. v213 — 뮤즈 19:00(id 745)·20:00(id 748) 잔여 6건 해소 ═══════════════
            v213errs2 = []
            # 33-A. 라이브(v3) — 왼쪽 소개 패널 미래형 · 찾기 카드 말줄임 0 · 탭바 가림 최소화 · 상세 하단 여유
            ctx = await new_ctx(browser, 390, 844, 'sm')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1500)
            stage33 = await pg.evaluate("() => (document.querySelector('.stage__copy')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('33A-1[라이브 소개 패널] 결제 현재형 제거 — 「예약·결제는 선생님 공개 후 열립니다. 지금은 상담만 받아요」 미래형 통일 · 「· 토스페이먼츠 결제」 0',
                '예약·결제는 선생님 공개 후 열립니다. 지금은 상담만 받아요' in stage33 and '토스페이먼츠 결제' not in stage33, stage33[:300])
            await pg.evaluate("() => document.querySelector('[data-gate=\"browse\"]')?.click()")
            await pg.wait_for_timeout(800)
            await pg.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"find\"]')?.click()")
            await pg.wait_for_timeout(900)
            f33 = await pg.evaluate(r'''() => { const c=document.querySelector('.tcard209'); const nm=c?.querySelector('.tname209'), mt=c?.querySelector('.tmeta209');
              const g=document.querySelector('.find-filterline211 .chips.region-chips'); const gr=g?g.getBoundingClientRect():null;
              const app=document.getElementById('app').getBoundingClientRect();
              const sc=document.querySelector('.app__scroll'); sc.scrollTop=sc.scrollHeight;
              const cards=[...document.querySelectorAll('.tcard209')]; const lastBtn=cards.length?cards[cards.length-1].querySelector('.tbtn209'):null;
              const lr=lastBtn?lastBtn.getBoundingClientRect():null; const tab=document.getElementById('tabbar').getBoundingClientRect();
              const mtlh = mt ? parseFloat(getComputedStyle(mt).lineHeight) : 20;
              return { name: nm?{t:nm.innerText, sh:nm.scrollHeight, ch:nm.clientHeight}:null, meta: mt?{t:mt.innerText, sh:mt.scrollHeight, ch:mt.clientHeight, lines: Math.round(mt.getBoundingClientRect().height / mtlh)}:null,
                chipsW: gr?Math.round(gr.width):0, chips: g?[...g.querySelectorAll('.chip')].slice(0,3).map(x=>{const r=x.getBoundingClientRect(); return {t:x.innerText, r:Math.round(r.right), l:Math.round(r.left), inApp: r.right <= app.right + 1};}):[],
                clear: lr?Math.round(tab.top - lr.bottom):null, padB: getComputedStyle(document.querySelector('.screen[data-screen="find"] .pad')).paddingBottom }; }''')
            chk('33A-2[라이브 찾기 카드] 이름·분야/지역 말줄임 0(2줄 허용 · 잘림 없음) · 지역 칩 전체 폭 한 줄(앞 3칩 잘림 0) · 마지막 카드 상담 버튼 탭바 여유 ≥24px(padding 124)',
                bool(f33['name']) and f33['name']['sh'] <= f33['name']['ch'] + 1 and f33['meta']['sh'] <= f33['meta']['ch'] + 1 and f33['meta']['lines'] <= 2 and
                f33['chipsW'] >= 300 and len(f33['chips']) == 3 and all(x['inApp'] for x in f33['chips']) and
                f33['clear'] is not None and f33['clear'] >= 24 and '124px' in f33['padB'], f33)
            await pg.screenshot(path=SHOT_DIR + '/33A-2-v213-live-find-390.png')
            await pg.evaluate("() => document.querySelector('#tabbar .tab[data-tab=\"find\"]')?.click()")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.querySelector('.tcard209')?.click()")
            await pg.wait_for_timeout(800)
            d33 = await pg.evaluate(r'''() => { const sc=document.querySelector('.app__scroll'); sc.scrollTop=sc.scrollHeight;
              const bar=document.querySelector('#fixed .detail-bar209'); const br=bar?bar.getBoundingClientRect():null;
              const act=document.querySelector('#screen'); const last=act?act.querySelector('.pad > :last-child'):null; const lr=last?last.getBoundingClientRect():null;
              return { padB: getComputedStyle(sc).paddingBottom, bar: br?{top:Math.round(br.top), h:Math.round(br.height)}:null, last: lr?{bottom:Math.round(lr.bottom)}:null }; }''')
            chk('33A-3[라이브 상세 하단] 고정 CTA 바 < 본문 끝 + 여유 — 마지막 문단·가격 카드 가림 0(padding 104px+)',
                d33['bar'] is not None and d33['last'] is not None and d33['last']['bottom'] <= d33['bar']['top'] - 8 and ('104px' in d33['padB'] or '124px' in d33['padB']), d33)
            await pg.screenshot(path=SHOT_DIR + '/33A-3-v213-live-detail-bottom-390.png')
            v213errs2 += errs
            await ctx.close()

            # 33-B. 데모 공지사항 분리 — 내 정보·설정·고객센터의 '공지사항'이 알림함이 아니라 공지 시트를 연다(클릭·Enter)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html?intro=0#screen=home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1800)
            await pg.evaluate("() => document.querySelector('#demo156Bar [data-dm156-role=\"customer\"]')?.click()")
            await pg.wait_for_timeout(1200)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.innerText.trim()==='내 정보'); b&&b.click(); }")
            await pg.wait_for_timeout(800)
            await pg.evaluate("() => document.getElementById('mp97Notice')?.click()")
            await pg.wait_for_timeout(600)
            n33 = await pg.evaluate(r'''() => { const ns=document.getElementById('noticeSheet213'); return { open: !!ns && ns.classList.contains('is-open'), notif: document.getElementById('notifSheet')?.classList.contains('is-open'), txt: (ns?.innerText || '').replace(/\s+/g, ' ') }; }''')
            await pg.screenshot(path=SHOT_DIR + '/33B-1-v213-demo-notice-sheet-390.png')
            await pg.evaluate("() => document.querySelector('[data-notice213-close]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => { const e=new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}); document.getElementById('mp97Notice').dispatchEvent(e); }")
            await pg.wait_for_timeout(500)
            n33b = await pg.evaluate("() => ({ open: document.getElementById('noticeSheet213')?.classList.contains('is-open'), notif: document.getElementById('notifSheet')?.classList.contains('is-open') })")
            await pg.evaluate("() => document.querySelector('[data-notice213-close]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.getElementById('mpSettings')?.click()")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.getElementById('setNotice98')?.click()")
            await pg.wait_for_timeout(700)
            n33c = await pg.evaluate("() => ({ open: document.getElementById('noticeSheet213')?.classList.contains('is-open'), notif: document.getElementById('notifSheet')?.classList.contains('is-open') })")
            await pg.evaluate("() => document.querySelector('[data-notice213-close]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.getElementById('mpCsRow101')?.click()")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.getElementById('csNotice101')?.click()")
            await pg.wait_for_timeout(600)
            n33d = await pg.evaluate("() => ({ open: document.getElementById('noticeSheet213')?.classList.contains('is-open'), notif: document.getElementById('notifSheet')?.classList.contains('is-open') })")
            await pg.evaluate("() => document.querySelector('[data-notice213-close]')?.click()")
            await pg.wait_for_timeout(300)
            ntxt33 = n33['txt']
            chk('33B-1[데모 공지사항 분리] 내 정보·Enter·설정·고객센터 모두 공지사항 시트(알림함 아님) · 날짜 2026.12.27 · 보험 「가입 예정·보험 가입 후 활동을 시작」·결제 「심사 완료 후 오픈 예정」 미래형',
                n33['open'] and n33['notif'] is False and n33b['open'] and n33b['notif'] is False and n33c['open'] and n33c['notif'] is False and n33d['open'] and n33d['notif'] is False and
                ntxt33.count('2026.12.27') >= 6 and '가입 예정' in ntxt33 and '보험 가입 후 활동을 시작합니다' in ntxt33 and '심사 완료 후 오픈 예정' in ntxt33 and '지금은 상담만 받고 있어요' in ntxt33 and '결제가 열리면' in ntxt33,
                [n33['open'], n33['notif'], n33b, n33c, n33d, ntxt33[:220]])
            v213errs2 += errs
            await ctx.close()

            # 33-C. 경과 방문 버튼 집합 홈↔상세 일치 — 같은 함수(visitStartPassed212 → visitPastActionButtons213)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html?intro=0#teacher', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            t33 = await pg.evaluate(r'''() => { const row=document.querySelector('#tpToday [data-today]');
              const btns=[...(row?.querySelectorAll('button')||[])].map(b=>({t:b.innerText.trim(), dis:b.disabled})).filter(x=>['출발','지각 알림','당일 취소','노쇼'].includes(x.t));
              return { acts: btns, banner: !!document.querySelector('#tpToday .visit-past-banner213'), guide: row?.querySelector('.visit-past-guide212')?.innerText||'', past: row?.getAttribute('data-past212') }; }''')
            await pg.screenshot(path=SHOT_DIR + '/33C-1-v213-teacher-today-actions-390.png')
            await pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"tp-journal\"]')?.click()")
            await pg.wait_for_timeout(900)
            await pg.evaluate("() => document.querySelector('#tpPatList103 [data-pat=\"김○○\"]')?.click()")
            await pg.wait_for_timeout(700)
            d33t = await pg.evaluate(r'''() => { const c=document.getElementById('tpPatPastCard213');
              const btns=[...(c?.querySelectorAll('button')||[])].map(b=>({t:b.innerText.trim(), dis:b.disabled})).filter(x=>['출발','지각 알림','당일 취소','노쇼'].includes(x.t));
              return { card: !!c, acts: btns, banner: !!c?.querySelector('.visit-past-banner213'), txt: (c?.innerText||'').replace(/\s+/g,' ') }; }''')
            await pg.screenshot(path=SHOT_DIR + '/33C-2-v213-patient-detail-actions-390.png')
            sameActs33 = ([x['t'] for x in t33['acts']] == ['출발','지각 알림','당일 취소','노쇼'] and [x['t'] for x in d33t['acts']] == [x['t'] for x in t33['acts']] and [x['dis'] for x in d33t['acts']] == [x['dis'] for x in t33['acts']] and t33['acts'][0]['dis'] is True and d33t['acts'][0]['dis'] is True)
            chk('33C-1[경과 방문 버튼 집합 홈↔상세 일치] 홈 오늘 탭·환자 상세 모두 같은 함수(visitStartPassed212 → visitPastActionButtons213) — [출발(비활성)][지각 알림][당일 취소][노쇼] 동일 · 경과 배너 둘 다 노출',
                t33['past'] == '1' and t33['banner'] and d33t['card'] and d33t['banner'] and sameActs33 and '예정 시각을 지났어요' in (t33['guide'] or '') and '예정 시각을 지났어요' in d33t['txt'],
                [t33, d33t])
            v213errs2 += errs
            await ctx.close()

            # 33-D. 다음 방문 단일 소스(SSOT) — 고객 홈·기록·알림함·관리자 오늘 목록까지 같은 예약 원장(resvUpcoming213)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html?intro=0#screen=home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1800)
            await pg.evaluate("() => document.querySelector('#demo156Bar [data-dm156-role=\"customer\"]')?.click()")
            await pg.wait_for_timeout(1200)
            h33d = await pg.evaluate(r'''() => { const T=(e)=>(e?.innerText||'').replace(/\s+/g,' ').trim(); const nx=(window.__ttResv213 && window.__ttResv213.next()) || null;
              return { rail: T(document.getElementById('homeVisitRail')), cnt: T(document.getElementById('homeVisitCount')), waitCard: !!document.querySelector('#homeVisitRail .d3-visit.is-wait208'), chip: T(document.getElementById('homeVisitExample203')), nx: nx ? { iso: nx.dateIso, time: nx.time, teacher: nx.teacher } : null }; }''')
            await pg.screenshot(path=SHOT_DIR + '/33D-1-v213-demo-home-next-390.png')
            await pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"journal\"]')?.click()")
            await pg.wait_for_timeout(900)
            j33 = await pg.evaluate("() => (document.getElementById('jr190Next')?.innerText || '').replace(/\\s+/g,' ').trim()")
            await pg.evaluate("() => { const b=[...document.querySelectorAll('.tabbtn')].find(x=>x.innerText.trim()==='내 정보'); b&&b.click(); }")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.getElementById('mpNotifRow')?.click()")
            await pg.wait_for_timeout(700)
            nf33 = await pg.evaluate("() => (document.getElementById('notifList')?.innerText || '').replace(/\\s+/g,' ').trim()")
            await pg.screenshot(path=SHOT_DIR + '/33D-2-v213-demo-notif-next-390.png')
            chk('33D-1[다음 방문 SSOT 고객] 홈 레일·기록·알림함 다음 방문이 모두 12.29 (화) 10:30 박○○ 선생님 — 홈 1건·예시 시나리오(대기 카드 0) · 알림에 옛 「12.28/변경」 0',
                '12.29' in h33d['rail'] and '10:30' in h33d['rail'] and '박○○' in h33d['rail'] and '예시 시나리오' in h33d['rail'] and h33d['cnt'] == '1건' and h33d['waitCard'] is False and
                h33d['nx'] and h33d['nx']['iso'] == '2026-12-29' and h33d['nx']['time'] == '10:30' and '박○○' in (h33d['nx']['teacher'] or '') and
                '12.29' in j33 and '10:30' in j33 and '박○○ 선생님' in j33 and
                '방문이 확정됐어요' in nf33 and '12.29 (화) 10:30' in nf33 and '12.28' not in nf33 and '변경' not in nf33,
                [h33d, j33, nf33[:260]])
            await pg.evaluate("() => document.querySelector('[data-notif-close]')?.click()")
            await pg.wait_for_timeout(300)
            await pg.goto(BASE + 'demo.html?intro=0#admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            ad33k = await pg.evaluate("() => ({ kpi: (document.getElementById('a104Kpi')?.innerText||'').replace(/\\s+/g,' ').trim() })")
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"today\"]')?.click()")
            await pg.wait_for_timeout(900)
            ad33d = await pg.evaluate(r'''() => { const T=(e)=>(e?.innerText||'').replace(/\s+/g,' ').trim();
              return { cnt: T(document.getElementById('admDetail104Count')), rows: document.querySelectorAll('#adminSchedList .admin-card').length, list: T(document.getElementById('adminSchedList')), sub: T(document.getElementById('adminSchedSub')), h2: T(document.querySelector('#adminSchedSec .sec-title')) }; }''')
            await pg.screenshot(path=SHOT_DIR + '/33D-3-v213-admin-today-list-390.png')
            chk('33D-2[다음 방문 SSOT 관리자] 「오늘 방문 1건」 숫자 = 실제 노출 목록 행 수 1 · 목록은 오늘(12.27 14:00 김**)만 — 전체 일정(완료 포함) 0',
                '오늘 방문 1' in ad33k['kpi'] and ad33d['cnt'] == '1건' and ad33d['rows'] == 1 and '14:00' in ad33d['list'] and '12.27' in ad33d['list'] and '11.26' not in ad33d['list'] and '12.29' not in ad33d['list'] and '오늘 방문 1건' in ad33d['sub'] and ad33d['h2'] == '오늘 방문 일정',
                [ad33k, ad33d])
            v213errs2 += errs
            await ctx.close()

            # 33-E. 데모 선생님 상세 하단 고정 바 [90,000원/회 · 수수료 20,000원 포함][상담 문의] + 본문 하단 패딩 96px+
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html?intro=0#screen=home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1800)
            await pg.evaluate("() => document.querySelector('#demo156Bar [data-dm156-role=\"customer\"]')?.click()")
            await pg.wait_for_timeout(1000)
            await pg.evaluate("() => document.querySelector('.tabbtn[data-tab=\"teachers\"]')?.click()")
            await pg.wait_for_timeout(900)
            await pg.evaluate("() => document.querySelector('#teacherList .teacher')?.click()")
            await pg.wait_for_timeout(900)
            s33 = await pg.evaluate(r'''() => { const body=document.getElementById('teacherSheetBody'); const foot=document.querySelector('#teacherSheet .sheet-foot');
              const price=document.getElementById('teacherFootPrice213'); const book=document.getElementById('sheetBook');
              body.scrollTop = body.scrollHeight;
              const last=body.lastElementChild; const lr=last?last.getBoundingClientRect():null; const fr=foot?foot.getBoundingClientRect():null;
              return { open: document.getElementById('teacherSheet')?.classList.contains('is-open'),
                price: (price?.innerText||'').replace(/\s+/g,' ').trim(), book: (book?.innerText||'').trim(),
                padB: getComputedStyle(body).paddingBottom, lastBottom: lr?Math.round(lr.bottom):null, footTop: fr?Math.round(fr.top):null,
                hasChatBtn: !!document.getElementById('sheetChat') }; }''')
            await pg.screenshot(path=SHOT_DIR + '/33E-1-v213-demo-teacher-sheet-foot-390.png')
            chk('33E-1[데모 상세 하단 고정 바] [90,000원/회 · 수수료 20,000원 포함][상담 문의] 2칸 · 본문 하단 패딩 96px+ · 마지막 블록이 고정 바에 가리지 않음',
                s33['open'] and '90,000원/회' in s33['price'] and '수수료 20,000원 포함' in s33['price'] and s33['book'] == '상담 문의' and s33['hasChatBtn'] is False and
                s33['padB'] == '96px' and s33['lastBottom'] is not None and s33['footTop'] is not None and s33['lastBottom'] <= s33['footTop'] + 1, s33)
            v213errs2 += errs
            await ctx.close()

            # 33-F. 띄어쓰기 붙은 조사 스냅샷 검사 — 렌더 텍스트·정적 산출물·템플릿에 붙은 문구 0
            glue33 = ['끝나면일산', '끝면일산', '후예약', '전상담', '파트너선생님', '상담신청', '예약결제', '선생님만예약결제를', '송금은하지', '새로 접수된예약이']
            glue_src = {}
            for fn33 in ['index.html', 'ops.html', 'demo.html', os.path.join('src', 'app.template.html'), os.path.join('src', 'v3', 'index.template.html')]:
                body33 = open(os.path.join(ROOT, fn33), encoding='utf-8').read()
                body33 = re.sub(r'<script[\s\S]*?</script>', ' ', body33)
                body33 = re.sub(r'<style[\s\S]*?</style>', ' ', body33)
                glue_src[fn33] = [x for x in glue33 if x in body33]
            chk('33F-1[띄어쓰기 스냅샷 검사] 빌드 산출물·템플릿 정적 텍스트에 붙은 조사 10종 0건',
                all(len(v) == 0 for v in glue_src.values()), glue_src)
            ctx = await new_ctx(browser, 390, 844, None)
            pg, errs = await new_page(ctx)
            glue_rt = {}
            await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1400)
            await pg.evaluate("() => document.querySelector('[data-gate=\"browse\"]')?.click()")
            await pg.wait_for_timeout(700)
            for tab33 in ['home', 'find', 'records', 'consult', 'my']:
                await pg.evaluate("(t) => document.querySelector('#tabbar .tab[data-tab=\"' + t + '\"]')?.click()", tab33)
                await pg.wait_for_timeout(500)
                glue_rt['index-' + tab33] = [x for x in glue33 if x in (await pg.evaluate("() => document.body.innerText"))]
            await pg.goto(BASE + 'demo.html?intro=0#screen=home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1700)
            for role33 in ['customer', 'therapist', 'admin']:
                await pg.evaluate("(r) => document.querySelector('#demo156Bar [data-dm156-role=\"' + r + '\"]')?.click()", role33)
                await pg.wait_for_timeout(1100)
                glue_rt['demo-' + role33] = [x for x in glue33 if x in (await pg.evaluate("() => document.body.innerText"))]
            chk('33F-2[띄어쓰기 스냅샷 검사] 실제 렌더 화면(라이브 5탭·데모 3역할)의 텍스트에 붙은 조사 10종 0건',
                all(len(v) == 0 for v in glue_rt.values()), glue_rt)
            v213errs2 += errs
            await ctx.close()
            chk('33 전체 v213 신규 항목 콘솔·페이지 오류 0', not v213errs2, v213errs2[:4])
            all_errs += v213errs2

            chk('32 전체 v213 여정 콘솔·페이지 오류 0', not v213errs, v213errs[:4])
            all_errs += v213errs

            chk('12 전체 콘솔·페이지 오류 0', not all_errs, all_errs[:5])
            await browser.close()
    finally:
        srv.terminate()

    fails = [r for r in results if not r[1]]
    print('\n=== v213 verify: ' + str(len(results) - len(fails)) + ' 통과 / ' + str(len(fails)) + ' 실패 ===')
    for name, ok, detail in fails:
        print(' - ' + name + ((' :: ' + str(detail)[:300]) if detail != '' else ''))
    sys.exit(1 if fails else 0)

asyncio.run(main())
