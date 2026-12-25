#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v194 검증 — 뮤즈 05:00 재검증(626) 잔여 3건 + 제미나이(627) + v193 회귀.

v194 수용 기준(신규 + 옛 localStorage v188·v192 3시나리오)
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
import asyncio, json, os, subprocess, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8913
BASE = f'http://127.0.0.1:{PORT}/'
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


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── 0. 빌드 산출물 HTTP 200 · content="v194" ───────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=10) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'0 HTTP 200 · {f} · meta v194', r.status == 200 and '<meta name="app-version" content="v194">' in body, r.status)
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ── 1. index.html(v3 환자 앱) v194 부팅 · 오류 0 ───────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1400)
            v = await pg.evaluate("() => (window.__ttokttok && window.__ttokttok.version) || ''")
            chk('1 index.html 부팅 · version v194 · 페이지 오류 0', v == 'v194' and not errs, [v, errs[:2]])
            all_errs += errs
            await ctx.close()

            # ── 2. v191 회귀 — 검색어 46개 전수 + 0건 화면 ────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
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
            await pg.wait_for_timeout(1200)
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
            await pg.wait_for_timeout(1200)
            CUSTOM = '어머니가 무릎 수술을 하셨는데 집에서 운동을 도와드리고 싶어요. 방문 가능 지역과 시간을 알고 싶습니다.'
            await pg.evaluate("(t) => { const b = document.getElementById('inqBody'); b.value = t; b.dispatchEvent(new Event('input', { bubbles: true })); }", CUSTOM)
            await pg.evaluate("() => { location.hash = '#/find'; }")
            await pg.wait_for_timeout(700)
            await set_find_q(pg, '전방십자인대')
            await pg.wait_for_timeout(350)
            await pg.evaluate("() => document.querySelector('#teacherList .tcard').click()")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.querySelector('#fixed [data-act=\"consult\"]').click()")
            await pg.wait_for_timeout(700)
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
            await pg.wait_for_timeout(500)
            keep = await pg.evaluate("() => document.getElementById('inqBody').value")
            chk('4d 그대로 두기 — 기존 본문 유지', keep == CUSTOM, keep[:60])
            # 보존한 본문 그대로 제출 — 전송 note에 본문 + [검색어 맥락]
            await pg.evaluate("""() => {
              const n = document.getElementById('inqName'); n.value = '김테스트'; n.dispatchEvent(new Event('input', { bubbles: true }));
              const ph = document.getElementById('inqPhone'); ph.value = '010-1234-5678'; ph.dispatchEvent(new Event('input', { bubbles: true }));
              document.getElementById('inqAgree').click();
              document.getElementById('inqSubmit').click();
            }""")
            await pg.wait_for_timeout(700)
            note1 = (json.loads(posts[-1]) if posts else {}).get('note') or ''
            chk('4e 본문 보존 후 제출 — note에 기존 본문 + [검색어 맥락: 전방십자인대]', CUSTOM in note1 and '[검색어 맥락: 전방십자인대]' in note1, note1[:160])
            # 문구로 바꾸기
            await pg.evaluate("() => document.querySelector('[data-act=\"inqAgain\"]').click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.getElementById('inqCtxFill').click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.getElementById('inqCtxReplace').click()")
            await pg.wait_for_timeout(500)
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
            await pg.wait_for_timeout(1200)
            off = await pg.evaluate("""() => ({ fields: !!document.getElementById('inqProxyFields'), checked: document.getElementById('inqProxyToggle')?.getAttribute('aria-checked'),
              label: (document.querySelector('#fInqName label')?.innerText || '').replace(/\\s+/g, ' '), consent: !!document.getElementById('inqProxyConsent') })""")
            chk('5a 기본(OFF) — 토글 OFF · 분리 필드 0 · 기존 이름/연락처 필드 그대로', off['fields'] is False and off['checked'] == 'false' and off['label'].startswith('이름') and not off['consent'], off)
            await pg.evaluate("() => document.getElementById('inqProxyToggle').click()")
            await pg.wait_for_timeout(500)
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
            await pg.wait_for_timeout(1400)
            await pg.evaluate("() => document.querySelector('[data-act=\"share\"]')?.click()")
            await pg.wait_for_timeout(500)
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
            await pg.wait_for_timeout(2600)
            await pg.evaluate("""() => { const b = [...document.querySelectorAll('.tabbtn')].find((x) => /환자|일지/.test(x.textContent)); if (b) b.click(); }""")
            await pg.wait_for_timeout(700)
            await pg.evaluate("""() => { const r = document.querySelector('#tpPatRows103 [data-pat]'); if (r) r.click(); }""")
            await pg.wait_for_timeout(600)
            ct = await pg.evaluate("""() => {
              const c = document.querySelector('#tpPatPrep103 [data-prep187="contact"]');
              const links = [...(c ? c.querySelectorAll('a[href^="tel:"]') : [])].map((a) => a.getAttribute('href'));
              const g = c ? c.querySelector('[data-tp-call187-row="guardian"]') : null;
              return { txt: (c?.innerText || '').replace(/\\s+/g, ' '), links,
                gTxt: (g?.innerText || '').replace(/\\s+/g, ' '), gLinks: g ? [...g.querySelectorAll('a[href^="tel:"]')].map((a) => a.getAttribute('href')) : [] };
            }""")
            chk('7a 데모 선생님 환자 상세 — 보호자 관계·예시 번호 + 1탭 전화(tel:) 링크 (방문 전 확인 문구만 0)',
                '보호자 김지연(자녀) · 010-0000-2001' in ct['gTxt'] and 'tel:01000002001' in ct['gLinks'] and '전화하기' in ct['gTxt'] and
                'tel:01000001001' in ct['links'] and '방문 전 확인' not in ct['txt'], ct)
            await pg.evaluate("() => document.getElementById('tpPatReport192').click()")
            await pg.wait_for_timeout(700)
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
            await pg.wait_for_timeout(2600)
            await pg.evaluate("() => { try { window.__ttokttokAdminRecords190.detail('김○○ 님'); } catch (e) {} }")
            await pg.wait_for_timeout(500)
            has_btn = await pg.evaluate("() => !!document.getElementById('admRecReportBtn192')")
            await pg.evaluate("() => document.getElementById('admRecReportBtn192')?.click()")
            await pg.wait_for_timeout(600)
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
                await pg.wait_for_timeout(1200)
                # 상담 화면 카카오 버튼(채팅 잠금 카드의 카카오톡 채널 상담) — 첫 화면에서 탭바에 가리지 않음
                c = await pg.evaluate("""() => {
                  const tb = document.getElementById('tabbar').getBoundingClientRect();
                  const kk = document.querySelector('.locked-card .btn');
                  const r = kk ? kk.getBoundingClientRect() : null;
                  return { tabTop: Math.round(tb.top), top: r ? Math.round(r.top) : null, bot: r ? Math.round(r.bottom) : null,
                    covered: r ? (r.bottom > tb.top && r.top < tb.bottom) : true }; }""")
                # 찾기 지역 칩 — 줄바꿈으로 전부 보임(가로 잘림 0)
                await pg.evaluate("() => { location.hash = '#/find'; }")
                await pg.wait_for_timeout(700)
                f = await pg.evaluate("""() => {
                  const g = document.querySelector('.chips.region-chips'); const app = document.getElementById('app').getBoundingClientRect();
                  const items = [...g.querySelectorAll('.chip')].map((e) => { const r = e.getBoundingClientRect(); return { t: e.innerText.replace(/\\s+/g, ' ').trim(), l: Math.round(r.left), r: Math.round(r.right), b: Math.round(r.bottom) }; });
                  return { wrap: getComputedStyle(g).flexWrap, sh: g.scrollWidth, cw: g.clientWidth, appL: Math.round(app.left), appR: Math.round(app.right), items }; }""")
                clipped = [i['t'] for i in f['items'] if i['l'] < f['appL'] - 1 or i['r'] > f['appR'] + 1]
                # 알림 설정 시트 '완료' 버튼 하단 잘림 0 (끝까지 스크롤했을 때 아래 여백 96px 이상)
                await pg.evaluate("() => { location.hash = '#/my'; }")
                await pg.wait_for_timeout(700)
                await pg.evaluate("() => document.querySelector('[data-act=\"notiset\"]')?.click()")
                await pg.wait_for_timeout(500)
                n = await pg.evaluate("""() => {
                  const bb = document.getElementById('sheetBody'); bb.scrollTop = bb.scrollHeight;
                  const done = document.getElementById('notisetDone'); const bbr = bb.getBoundingClientRect(); const dr = done.getBoundingClientRect();
                  return { clear: Math.round(bbr.bottom - dr.bottom), vis: Math.round(Math.min(dr.bottom, bbr.bottom) - Math.max(dr.top, bbr.top)), h: Math.round(dr.height) }; }""")
                okrow = (not c['covered']) and f['wrap'] == 'wrap' and f['sh'] <= f['cw'] + 1 and len(clipped) == 0 and n['vis'] == n['h'] and n['clear'] >= 90
                lay_ok = lay_ok and okrow and not errs
                lay_detail.append(f"{w}x{h}/{ts}: kakao bot={c['bot']} tabTop={c['tabTop']} covered={c['covered']} | chips sh={f['sh']}/cw={f['cw']} clip={len(clipped)} | done clear={n['clear']} vis={n['vis']}/{n['h']}")
                all_errs += errs
                await ctx.close()
            chk('9 접근성 6조합(360×640·390×844 × 기본/크게/아주 크게) — 알림 설정 완료 버튼·찾기 지역 칩·상담 카카오 버튼 가림/잘림 0', lay_ok, ' | '.join(lay_detail))

            # ── 10. 필수 표시(*) · 119 tel: · 고객센터 031-919-8577 tel: ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            req = await pg.evaluate("""() => ({
              labels: ['fInqName', 'fInqPhone', 'fInqBody'].map((id) => (document.querySelector('#' + id + ' label')?.innerText || '').replace(/\\s+/g, ' ')),
              aria: ['inqName', 'inqPhone', 'inqBody'].map((id) => document.getElementById(id)?.getAttribute('aria-required')),
              optional: [...document.querySelectorAll('#inqOptional label')].map((l) => l.innerText.replace(/\\s+/g, ' ').trim()),
              tel: [...document.querySelectorAll('a[href^="tel:"]')].map((a) => a.getAttribute('href')),
              support: [...document.querySelectorAll('a[href="tel:031-919-8577"]')].map((a) => a.innerText.trim()) })""")
            chk('10a 상담 폼 필수 * 표시 + aria-required=true · 선택 항목은 (선택) 표기',
                all(x.rstrip().endswith('*') for x in req['labels']) and all(x == 'true' for x in req['aria']) and
                len(req['optional']) >= 4 and all('(선택)' in x for x in req['optional']), req['labels'])
            chk('10b 상담 화면 고객센터 031-919-8577 tel: 링크', 'tel:031-919-8577' in req['tel'] and '031-919-8577' in req['support'], req['tel'])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            mytel = await pg.evaluate("() => [...document.querySelectorAll('a[href]')].filter((a) => a.getAttribute('href') === 'tel:031-919-8577').map((a) => a.innerText.trim())")
            await pg.evaluate("() => document.querySelector('[data-act=\"safety\"]').click()")
            await pg.wait_for_timeout(500)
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
                chk(f'11a {f} — v194 마커 · 정책 3종 문구 · "배상책임보험 확인서" 0건(회사 일괄 가입)',
                    '<meta name="app-version" content="v194">' in body and '이용권 1회 차감' in body and '예약 확정 후 30일' in body and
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
            await pg.wait_for_timeout(1300)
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
            await pg.wait_for_timeout(2600)
            home_txt = await pg.evaluate("() => (document.getElementById('screen-home')?.innerText || '').replace(/\\s+/g, ' ')")
            chk('13c 데모 고객 홈 예시 주소 — "서울 강남구" 0 · 서비스 권역(일산동구·파주) 예시로 통일',
                '서울 강남구' not in home_txt and ('일산동구' in home_txt or '파주' in home_txt), home_txt[:200])
            # 요금·이용 규칙 시트
            await pg.evaluate("() => document.querySelector('#screen-home [data-open-rules], [data-open-rules]')?.click()")
            await pg.wait_for_timeout(600)
            ru = await pg.evaluate("""() => {
              const b = document.getElementById('rulesBody');
              const t = b ? (b.innerText || '').replace(/\\s+/g, ' ') : '';
              const lis = b ? [...b.querySelectorAll('li,p')].map((x) => (x.innerText || '').replace(/\\s+/g, ' ')) : [];
              const has = (needle) => lis.some((x) => x.includes(needle) && x.includes('예시 안내'));
              return { foot: (b?.querySelector('.rules-foot')?.innerText || '').replace(/\\s+/g, ' '), txt: t,
                v188: /v188/.test(t), v193: /요금·이용 규칙 v194/.test(t),
                cancel: t.includes('24시간 전 100% 환불') && t.includes('24시간 이내 1회 차감'),
                exN: (t.match(/예시 안내/g) || []).length,
                exUse: has('최대 30%'), exExp: has('12개월'), exDelay: has('결제 확정 7일'), exApology: has('10,000P'), exEval: has('15,000원') };
            }""")
            chk('13b 데모 요금·이용 규칙 — "v188" 0 · "요금·이용 규칙 v194" · 24시간 전 100% 환불 / 24시간 이내 1회 차감 조항',
                ru['v193'] and not ru['v188'] and ru['cancel'] and 'v194' in ru['foot'], ru['foot'])
            chk('13b2 포인트·평가 세부 기준에 "예시 안내" 배지 — 최대 30%·12개월·결제 확정 7일·10,000P·두 번째 평가 15,000원',
                ru['exN'] >= 6 and ru['exUse'] and ru['exExp'] and ru['exDelay'] and ru['exApology'] and ru['exEval'],
                {k: ru[k] for k in ('exN', 'exUse', 'exExp', 'exDelay', 'exApology', 'exEval')})
            await pg.evaluate("() => document.querySelector('#rulesClose')?.click()")
            await pg.wait_for_timeout(300)
            # 내 정보
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /내 정보|마이/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(800)
            mp = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { left: Number(t(document.getElementById('mpPassLeft'))), book: Number(t(document.getElementById('mpBookCount'))),
                mp193: window.__ttokttokMp193 || null, bell: t(document.getElementById('mpBell97n')), coupon: t(document.getElementById('mpCouponCount')) }; }""")
            chk('13d 데모 고객 내 정보 — 보유 5 + 이용 3 = 8회권 총 회차(분모 초과 0)',
                mp['left'] == 5 and mp['book'] == 3 and (mp['left'] + mp['book']) == 8 and mp['mp193'] and mp['mp193']['total'] == 8, mp)
            # 포인트 0P 버튼
            await pg.evaluate("() => document.getElementById('mpPoint97').click()")
            await pg.wait_for_timeout(500)
            pt = await pg.evaluate("() => ({ toast: document.getElementById('toast').textContent, hook: window.__ttokttokPoint97 || null })")
            chk('13e 데모 고객 포인트 버튼 — 무반응 해소(시연용 포인트 안내 토스트)', '시연용 포인트 안내' in pt['toast'] and pt['hook'] and pt['hook'].get('ok') is True, pt)
            # 알림·쿠폰 배지 == 실제 리스트 길이
            await pg.evaluate("() => document.getElementById('mpBell97').click()")
            await pg.wait_for_timeout(700)
            nb = await pg.evaluate("() => ({ open: document.getElementById('notifSheet').classList.contains('is-open'), screen: window.__ttokttokNotifScreen || null })")
            await pg.evaluate("() => document.querySelector('#notifSheet [data-notif-close]')?.click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.getElementById('mpCouponRow').click()")
            await pg.wait_for_timeout(600)
            cp = await pg.evaluate("() => ({ n: document.querySelectorAll('#couponSheet .coupon-card').length, usable: (document.getElementById('couponUsable')?.innerText || '') })")
            await pg.evaluate("() => document.querySelector('#couponSheet [data-coupon-close]')?.click()")
            await pg.wait_for_timeout(300)
            chk('13f 알림·쿠폰 배지 = 실제 리스트 길이 — 알림 7 = 알림함 전체 7건 · 쿠폰 2 = 쿠폰 카드 2장',
                nb['open'] and nb['screen'] and int(mp['bell']) == nb['screen']['total'] == nb['screen']['rows'] == 7 and
                int(mp['coupon']) == cp['n'] == 2 and '2장' in cp['usable'], [mp['bell'], nb['screen'] and nb['screen']['total'], mp['coupon'], cp])
            # 찾기 신뢰 바
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /선생님/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(900)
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
            await pg.wait_for_timeout(900)
            cal = await pg.evaluate("""() => {
              const g = document.getElementById('bookCalGrid101');
              const dec25 = g ? g.querySelector('[data-bcal-holiday][data-bcal-past="2026-12-25"], [data-bcal-holiday][data-bcal-day="2026-12-25"]') : null;
              const sun = g ? g.querySelector('[data-bcal-day="2026-12-27"]') : null;
              return { title: (document.getElementById('bookCalTitle101')?.innerText || ''), h25: dec25 ? dec25.getAttribute('data-bcal-holiday') : null,
                h25txt: dec25 ? (dec25.innerText || '').replace(/\\s+/g, ' ') : '', sunSel: sun ? (sun.getAttribute('aria-disabled') || 'ok') : null,
                grid: (g?.innerText || '').replace(/\\s+/g, ' ').slice(0, 200) };
            }""")
            await pg.evaluate("() => document.getElementById('bookCalNext101')?.click()")
            await pg.wait_for_timeout(500)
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
            await pg.wait_for_timeout(2600)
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
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-10\"]')?.click()")
            await pg.wait_for_timeout(500)
            st10 = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { badge: t(document.getElementById('tpsRoundBadge193')), count: t(document.getElementById('tpsRowCount')) }; }""")
            chk('13j 데모 선생님 10월 정산 — "유료 11회 · 무료 평가 1건 별도" (원장 10월 유료 11 + 무료 평가 1건 별도와 일치)',
                st10['badge'] == '유료 11회 · 무료 평가 1건 별도' and '무료 평가 1건 별도' in st10['count'], st10)
            await pg.evaluate("() => document.querySelector('[data-stl-month=\"2026-11\"]')?.click()")
            await pg.wait_for_timeout(500)
            st11 = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { badge: t(document.getElementById('tpsRoundBadge193')), count: t(document.getElementById('tpsRowCount')),
                rows: t(document.getElementById('tpsRows')), body: t(document.getElementById('tpsScreen')).slice(0, 600) }; }""")
            chk('13k 데모 선생님 11월 정산 — 유료 15회(원장 11월 유료 15와 일치) · 지급일이 지난 지급 예정은 다음 지급일(2026.12.31)로 정합(11.30 지급 예정 0)',
                st11['badge'] == '완료 15회' and '유료 15건' in st11['count'] and '2026.12.31' in st11['rows'] and '2026.11.30' not in st11['rows'],
                [st11['badge'], st11['count'], st11['rows'][:120]])
            # 홈으로 돌아가 '이번 달 정산' 확인 (월 선택 저장값 2026-10에 끌려가지 않아야)
            await pg.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /홈/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
            await pg.wait_for_timeout(700)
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
            await pg.wait_for_timeout(2600)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:settle\"]')?.click()")
            await pg.wait_for_timeout(700)
            hd = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              const d = window.__ttokttokAdm104Api.data();
              return { kpi: t(document.getElementById('a104Kpi')), due: d.due, dueSum: d.dueSum,
                card: t([...document.querySelectorAll('#a104First .a104-card')].find((c) => /지급 예정/.test(c.innerText || ''))) }; }""")
            await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /지급 예정/.test(c.innerText || ''))?.click()")
            await pg.wait_for_timeout(900)
            bd = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { total: t(document.getElementById('adminDueTotal193')), due: t(document.getElementById('adminDue188')).slice(0, 300),
                dueHook: window.__ttokttokDue193 || null, count: t(document.getElementById('admDetail104Count')),
                ledger: t(document.getElementById('adminSettle81')).slice(0, 320) }; }""")
            exp_total = f"{hd['due']}건 · {hd['dueSum']:,}원"
            chk('13l 데모 관리자 지급 예정 — 헤더(건수·금액) === 펼친 본문(같은 adminSum95Data().due 집계) 100% 일치',
                bd['total'] == exp_total and bd['dueHook'] and bd['dueHook']['n'] == hd['due'] and bd['dueHook']['sum'] == hd['dueSum'] and
                f"{hd['due']}" in hd['kpi'] and bd['count'] == f"{round(hd['dueSum'] / 10000)}만원",
                [hd['kpi'], hd['due'], hd['dueSum'], bd['total'], bd['count']])
            chk('13l2 데모 관리자 지급 예정 본문 — 월별 내역(12월 2건 140,000원 · 11월 8건 560,000원) · 지급일 2026.12.31 정합',
                '12월 2건 140,000원' in bd['due'] and '11월 8건 560,000원' in bd['due'], bd['due'][:160])
            chk('13m 데모 관리자 정산 대장 원장 월 라벨 — 전체 유료 28 (+무료 평가 1건 별도) · 12월 유료 2 · 11월 유료 15 · 10월 유료 11 (무료 평가 1건 별도)',
                '전체 유료 28 (+무료 평가 1건 별도)' in bd['ledger'] and '12월 마감 · 유료 2' in bd['ledger'] and
                '11월 마감 · 유료 15' in bd['ledger'] and '10월 마감 · 유료 11 (무료 평가 1건 별도)' in bd['ledger'], bd['ledger'][:240])
            # 요금 파라미터
            await pg.evaluate("() => document.querySelector('[data-adm104-close]')?.click()")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:tools\"]')?.click()")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"fee\"]')?.click()")
            await pg.wait_for_timeout(900)
            fee = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
              return { eq: t(document.getElementById('afEq188')), cancel: t(document.getElementById('afCancel188')) }; }""")
            chk('13n 관리자 요금 파라미터 검산 — 수수료 15,000원 + 운영·결제 5,000원 = 총 20,000원 (선생님 70,000원 / 고객 90,000원) · 취소 정책 한 줄',
                fee['eq'] == '수수료 15,000원 + 운영·결제 5,000원 = 총 20,000원 (선생님 70,000원 / 고객 90,000원)' and
                '24시간 전 100% 환불' in fee['cancel'] and '24시간 이내 1회 차감' in fee['cancel'], fee)
            chk('13l3 데모 관리자 여정 페이지 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()


            # ── 14. v194 — 뮤즈 05:00 재검증(626) 잔여 3건: 신규 + 옛 localStorage(v188·v192) 3시나리오 ──
            for tag in ('fresh', 'v188', 'v192'):
                fseed = None
                if tag != 'fresh':
                    fseed = json.load(open(os.path.join(ROOT, 'tests', 'fixtures', 'old_seed_%s.json' % tag), encoding='utf-8'))
                ctx = await new_ctx(browser, seed=fseed)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html#admin', wait_until='domcontentloaded')
                await pg.wait_for_timeout(2600)
                await pg.evaluate("() => document.querySelector('[data-s88=\"admin:settle\"]')?.click()")
                await pg.wait_for_timeout(800)
                hd = await pg.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
                  const d = window.__ttokttokAdm104Api ? window.__ttokttokAdm104Api.data() : {};
                  return { kpi: t(document.getElementById('a104Kpi')), due: d.due, dueSum: d.dueSum,
                    card: t([...document.querySelectorAll('#a104First .a104-card')].find((c) => /지급 예정/.test(c.innerText || ''))),
                    seed194: window.__ttSeed194 || null, seed186: window.__ttSeed186 || null, addr: window.__ttAddrMigr194 || null }; }""")
                await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].find((c) => /지급 예정/.test(c.innerText || ''))?.click()")
                await pg.wait_for_timeout(900)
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
                    bd['total'] == '10건 · 700,000원' and bd['detailCount'] == '70만원' and '지급 예정' in bd['detailTitle'] and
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
                await pg2.wait_for_timeout(2600)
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
                await pg3.wait_for_timeout(2600)
                home_txt = await pg3.evaluate("() => (document.getElementById('screen-home')?.innerText || '').replace(/\\s+/g, ' ')")
                await pg3.evaluate("() => document.querySelector('[data-summary=\"pass\"]')?.click()")
                await pg3.wait_for_timeout(700)
                sheet_txt = await pg3.evaluate("""() => { const t = (e) => e ? (e.innerText || '').replace(/\\s+/g, ' ').trim() : '';
                  const open = [...document.querySelectorAll('.sheet-backdrop.on, .sheet-backdrop.is-on, .sheet-backdrop.is-open')].map(t).join(' | ');
                  return open || t(document.getElementById('walletList')) + ' ' + t(document.getElementById('bookingList')); }""")
                await pg3.evaluate("() => document.querySelector('[data-account-close]')?.click()")
                await pg3.wait_for_timeout(350)
                await pg3.evaluate("() => [...document.querySelectorAll('.tabbtn')].find((x) => /내 정보|마이/.test(x.innerText || '') && x.offsetParent !== null)?.click()")
                await pg3.wait_for_timeout(700)
                my_txt = await pg3.evaluate("() => (document.querySelector('.screen.is-active')?.innerText || '').replace(/\\s+/g, ' ')")
                all3 = home_txt + ' ' + sheet_txt + ' ' + my_txt
                chk(f'14f[{tag}] 고객 홈·회차권 상세·내 정보 — 「서울 강남구 대치동」 0건 · 일산동구 장항동/파주시 야당동 예시로 통일',
                    ('강남구' not in all3) and ('대치동' not in all3) and ('일산동구 장항동' in all3) and ('파주시 야당동' in all3) and not bd['bodyGang'],
                    [home_txt[:140], sheet_txt[:140], my_txt[:140]])
                chk(f'14g[{tag}] v194 시나리오 콘솔·페이지 오류 0', not (errs + errs2 + errs3), (errs + errs2 + errs3)[:3])
                all_errs += errs + errs2 + errs3
                await ctx.close()

            chk('12 전체 콘솔·페이지 오류 0', not all_errs, all_errs[:5])
            await browser.close()
    finally:
        srv.terminate()

    fails = [r for r in results if not r[1]]
    print('\n=== v194 verify: ' + str(len(results) - len(fails)) + ' 통과 / ' + str(len(fails)) + ' 실패 ===')
    for name, ok, detail in fails:
        print(' - ' + name + ((' :: ' + str(detail)[:300]) if detail != '' else ''))
    sys.exit(1 if fails else 0)

asyncio.run(main())
