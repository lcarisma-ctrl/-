#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v191 검증 — 뮤즈 02:00 젊은 정형외과·검색 동의어(614) + 제미나이 안전·정책 경계(615).

수용 기준
1. 검색어 46개(동의어 7그룹 40 + 기존 추천 6) 전부 결과 1건 이상 — 기존 0건 16개(회전근개·오십견·허리디스크·디스크·목디스크·
   족저근막염·발목염좌·골절·스포츠재활·도수치료·거북목·테니스엘보·골프엘보·손목터널·척추측만·고관절) 해소
2. 0건 화면 — 추천 동의어 제안 칩 3개 + 검색어 초기화 버튼이 항상 뜬다
3. 자세교정 — 근골격계·정형외과 선생님 1순위, 보행·신경계 선생님은 보조 그룹(다른 분야 선생님도 함께 볼 수 있어요)으로 분리
4. 검색 입력란 — 360·390px(기본/아주 크게)에서 '전방십자인대' 글자 잘림·축약 없음(텍스트 폭 + 여백 ≤ 입력란 폭, 16px 이상)
5. 홈 칩 2종(어깨·무릎·허리 통증 / 스포츠·수술 후 복귀) · 찾기 '근골격계·정형외과' 칩 · 플레이스홀더 교체 · 배너 클릭은 찾기 결과로
6. 상세 '수술 후 운동·회복 일반 안내' 블록(단계·권장 빈도·주의/중단·준비물) + 비의료 고지 문구
7. 검색 → 상세 → 상담 — 검색어 프리필 문구 · 선택(Optional) 항목만(필수 검증 없이 제출 가능) · 파일 첨부·진단명/수술일 필수 입력 0
8. v190 회귀 — 정책 3종 문구 · 배상책임보험 회사 일괄 가입 문구('배상책임보험 확인서' 0건) · 콘솔·페이지 오류 0
"""
import asyncio, json, os, subprocess, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8910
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

MOCK_BODY = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}, 'id': 'inq-v191-test'})

SYN_TERMS = ['회전근개', '오십견', '유착성관절낭염', '어깨충돌', '석회성건염',
             '허리디스크', '목디스크', '디스크', '협착', '척추측만', '측만증', '허리통증', '목통증',
             '무릎수술', '인공관절', '전방십자인대', 'ACL', '십자인대', '반월상연골', '후방십자인대', 'PCL',
             '족저근막염', '발목염좌', '발목', '아킬레스', '아킬레스건',
             '테니스엘보', '골프엘보', '엘보', '손목터널', '손목',
             '고관절', '골절', '고관절수술',
             '스포츠재활', '도수치료', '거북목', '자세교정', '체형교정', '재활운동']
OLD_ZERO16 = ['회전근개', '오십견', '허리디스크', '디스크', '목디스크', '족저근막염', '발목염좌', '골절',
              '스포츠재활', '도수치료', '거북목', '테니스엘보', '골프엘보', '손목터널', '척추측만', '고관절']
OLD_SUGGEST6 = ['회전근개', '무릎수술', '허리디스크', '어깨', '무릎', '뇌졸중', '보행']

async def new_ctx(browser, w=390, h=844, textsize=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    init = WD_FALSE
    if textsize and textsize != 'md':
        init += f"try{{localStorage.setItem('ttokttok.fontScale','{textsize}');}}catch(e){{}}"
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
        # ── 0. 빌드 산출물 HTTP 200 · content="v191" ───────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=10) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'0 HTTP 200 · {f} · meta v191', r.status == 200 and '<meta name="app-version" content="v191">' in body, r.status)
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ── 1. index.html(v3 환자 앱) v191 부팅 · 오류 0 ─────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1400)
            v = await pg.evaluate("() => (window.__ttokttok && window.__ttokttok.version) || ''")
            chk('1 index.html 부팅 · version v191 · 페이지 오류 0', v == 'v191' and not errs, [v, errs[:2]])
            all_errs += errs
            await ctx.close()

            # ── 2. 검색 46개 전수 + 0건 화면 + 자세교정 보조 그룹 ───────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            ph = await pg.evaluate("() => document.getElementById('findQ')?.placeholder || ''")
            cond_chips = await pg.evaluate("() => [...document.querySelectorAll('[data-cond]')].map(e => e.innerText.trim())")
            chk('2a 찾기 — 플레이스홀더 "회전근개, 무릎수술, 허리디스크 등" · 근골격계·정형외과 칩', ph == '회전근개, 무릎수술, 허리디스크 등' and '근골격계·정형외과' in cond_chips, [ph, cond_chips[:4]])
            chk('2b 찾기 — 근골격계·정형외과 칩이 전체 분야 바로 다음(1순위 진입)', cond_chips[:2] == ['전체 분야', '근골격계·정형외과'], cond_chips[:3])

            terms = SYN_TERMS + OLD_SUGGEST6
            term_res = {}
            for t in terms:
                await set_find_q(pg, t)
                await pg.wait_for_timeout(250)
                r = await pg.evaluate("""() => {
                  const l = document.getElementById('teacherList');
                  return { n: l ? l.querySelectorAll('.tcard').length : 0,
                    z: document.querySelectorAll('#findZeroSugg [data-sugg]').length,
                    clear: !!document.querySelector('[data-act="clearq"]'),
                    first: l ? (l.querySelector('.tcard .field b')?.textContent || '') : '' };
                }""")
                term_res[t] = r
            miss = [t for t in terms if not (term_res[t]['n'] >= 1 or (term_res[t]['z'] == 3 and term_res[t]['clear']))]
            zero = [t for t in terms if term_res[t]['n'] == 0]
            chk('2c 검색어 46개(동의어 7그룹 40 + 기존 추천 6) 전수 — 전부 결과 1건 이상(또는 0건 제안 칩 3+검색어 초기화)', len(miss) == 0, [(t, term_res[t]) for t in miss[:5]])
            chk('2d 기존 0건 16개 전부 해소 — ' + '·'.join(OLD_ZERO16), all(term_res[t]['n'] >= 1 for t in OLD_ZERO16), {t: term_res[t]['n'] for t in OLD_ZERO16 if term_res[t]['n'] == 0})
            chk('2e 검색 결과가 있으면 1순위는 근골격계·정형외과(근골격계·수술 후) 선생님 — 화면 순서', all(term_res[t]['first'] == '근골격계·수술 후' for t in SYN_TERMS if t != '자세교정'), {t: term_res[t]['first'] for t in SYN_TERMS if t != '자세교정' and term_res[t]['first'] != '근골격계·수술 후'})

            # 자세교정 — 1순위 + 보조 그룹 분리
            await set_find_q(pg, '자세교정')
            await pg.wait_for_timeout(300)
            jj = await pg.evaluate("""() => {
              const sec = document.getElementById('findSecondary');
              return { first: document.querySelector('#teacherList .tcard .field b')?.textContent || '',
                n: document.querySelectorAll('#teacherList .tcard').length,
                sec: !!sec, h: sec ? (sec.querySelector('.sec-head h3')?.textContent || '') : '',
                st: sec ? sec.innerText.replace(/\\s+/g, ' ') : '' };
            }""")
            chk('3a 자세교정 — 근골격계 선생님 1순위 · 노인·보행 선생님은 하단 보조 그룹 분리',
                jj['first'] == '근골격계·수술 후' and jj['sec'] and jj['h'] == '다른 분야 선생님도 함께 볼 수 있어요' and '노인·보행 재활' in jj['st'],
                jj)
            await set_find_q(pg, '회전근개')
            await pg.wait_for_timeout(300)
            hj = await pg.evaluate("""() => {
              const sec = document.getElementById('findSecondary');
              return { first: document.querySelector('#teacherList .tcard .field b')?.textContent || '',
                sec: !!sec, st: sec ? sec.innerText.replace(/\\s+/g, ' ') : '' };
            }""")
            chk('3b 회전근개 — 근골격계 1순위 · 작업치료 선생님은 보조 그룹(과잉 매칭 해소)',
                hj['first'] == '근골격계·수술 후' and hj['sec'] and '작업치료·일상생활' in hj['st'], hj)

            # 0건 화면 — 제안 칩 3개 + 검색어 초기화
            await set_find_q(pg, '없는검색어zzz')
            await pg.wait_for_timeout(300)
            zr = await pg.evaluate("""() => ({
              chips: [...document.querySelectorAll('#findZeroSugg [data-sugg]')].map(e => e.innerText.trim()),
              clear: !!document.querySelector('[data-act="clearq"]'),
              head: document.querySelector('.empty-box h3')?.innerText || '',
              msg: document.querySelector('.empty-box p')?.innerText || '' })""")
            chk('4a 0건 화면 — 추천 동의어 제안 칩 3개 + 검색어 초기화 버튼 항상 표시',
                len(zr['chips']) == 3 and zr['clear'] and '검색 결과가 없어요' in zr['head'], zr)
            await pg.evaluate("() => document.querySelector('#findZeroSugg [data-sugg]').click()")
            await pg.wait_for_timeout(350)
            after_chip = await pg.evaluate("() => ({ q: (document.getElementById('findQ')||{}).value || '', n: document.querySelectorAll('#teacherList .tcard').length })")
            chk('4b 0건 제안 칩 클릭 → 그 검색어로 결과 표시', after_chip['q'] == zr['chips'][0] and after_chip['n'] >= 1, after_chip)
            await set_find_q(pg, '없는검색어zzz')
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('[data-act=\"clearq\"]').click()")
            await pg.wait_for_timeout(300)
            after_clear = await pg.evaluate("() => ({ q: (document.getElementById('findQ')||{}).value || '', n: document.querySelectorAll('#teacherList .tcard').length, cond: window.__ttokttok.state.find.cond })")
            chk('4c 검색어 초기화 → 검색어만 비우고 결과 복귀', after_clear['q'] == '' and after_clear['n'] >= 1, after_clear)
            chk('4d 찾기 여정 페이지 오류·콘솔 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 5. 검색 입력란 축약 없음 — 360·390 × 기본/아주 크게 ─────────
            clip_ok = True; clip_detail = []
            for (w, h, ts) in [(360, 640, 'md'), (360, 640, 'xl'), (390, 844, 'md'), (390, 844, 'xl')]:
                ctx = await new_ctx(browser, w, h, ts)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1000)
                await set_find_q(pg, '전방십자인대')
                await pg.wait_for_timeout(350)
                r = await pg.evaluate("""() => {
                  const q = document.getElementById('findQ');
                  const cs = getComputedStyle(q);
                  const c = document.createElement('canvas').getContext('2d');
                  c.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
                  const tw = c.measureText('전방십자인대').width;
                  const content = q.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
                  return { font: parseFloat(cs.fontSize), tw: Math.round(tw), content: Math.round(content),
                    scrollW: q.scrollWidth, clientW: q.clientWidth, val: q.value,
                    hidden: Array.from(document.querySelectorAll('style')).some(s => s.textContent.includes('#findQ::-webkit-search-cancel-button')) };
                }""")
                okc = (r['val'] == '전방십자인대' and r['font'] >= 16 and r['tw'] + 8 <= r['content']
                       and r['scrollW'] <= r['clientW'] + 1 and r['hidden'] and not errs)
                clip_ok = clip_ok and okc
                clip_detail.append(f"{w}x{h}/{ts}: font={r['font']} tw={r['tw']} content={r['content']} scroll={r['scrollW']}/{r['clientW']}")
                await ctx.close()
            chk('5 전방십자인대 입력란 축약·잘림 없음 — 360×640·390×844 × 기본/아주 크게(텍스트+여백 ≤ 입력란, 16px 이상, 기본 지우기/화살표 숨김)', clip_ok, ' | '.join(clip_detail))

            # ── 6. 홈 칩 · 배너 → 찾기 결과 직행 ────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            home_ui = await pg.evaluate("""() => ({
              chips: [...document.querySelectorAll('#homeQuickFind .qchip')].map(e => e.innerText.trim()),
              hero: [...document.querySelectorAll('.hero-card')].map(e => [e.dataset.act, e.dataset.fq || '', e.dataset.fcond || '']) })""")
            chk('6a 홈 빠른 칩 2종 — 어깨·무릎·허리 통증 / 스포츠·수술 후 복귀 · 홍보 배너 2·3은 quickfind(찾기)로',
                home_ui['chips'] == ['어깨·무릎·허리 통증', '스포츠·수술 후 복귀'] and
                home_ui['hero'][1][0] == 'quickfind' and home_ui['hero'][2][0] == 'quickfind' and
                home_ui['hero'][2][1] == '무릎수술' and all(h[2] == '근골격계·정형외과' for h in home_ui['hero'][1:]), home_ui)

            await pg.evaluate("() => document.querySelector('#homeQuickFind .qchip').click()")
            await pg.wait_for_timeout(500)
            c1 = await pg.evaluate("""() => ({ hash: location.hash,
              cond: window.__ttokttok.state.find.cond, q: window.__ttokttok.state.find.q,
              n: document.querySelectorAll('#teacherList .tcard').length,
              pressed: document.querySelector('[data-cond="근골격계·정형외과"]')?.getAttribute('aria-pressed'),
              first: document.querySelector('#teacherList .tcard .field b')?.textContent || '' })""")
            chk('6b 홈 "어깨·무릎·허리 통증" 칩 → 찾기 결과 직행(근골격계·정형외과 · 결과 ≥1 · 상담 아님)',
                c1['hash'] == '#/find' and c1['cond'] == '근골격계·정형외과' and c1['q'] == '' and c1['n'] >= 1 and c1['pressed'] == 'true' and c1['first'] == '근골격계·수술 후', c1)

            await pg.evaluate("() => { location.hash = '#/home'; }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelectorAll('#homeQuickFind .qchip')[1].click()")
            await pg.wait_for_timeout(500)
            c2 = await pg.evaluate("""() => ({ hash: location.hash,
              cond: window.__ttokttok.state.find.cond, q: window.__ttokttok.state.find.q,
              n: document.querySelectorAll('#teacherList .tcard').length,
              first: document.querySelector('#teacherList .tcard .field b')?.textContent || '',
              qval: (document.getElementById('findQ')||{}).value || '' })""")
            chk('6c 홈 "스포츠·수술 후 복귀" 칩 → 찾기 결과 직행(검색어 스포츠재활 · 근골격계 결과 ≥1)', c2['hash'] == '#/find' and c2['cond'] == '근골격계·정형외과' and c2['q'] == '스포츠재활' and c2['qval'] == '스포츠재활' and c2['n'] >= 1 and c2['first'] == '근골격계·수술 후', c2)

            await pg.evaluate("() => { location.hash = '#/home'; }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('.hero-card[data-slide=\"2\"]').click()")
            await pg.wait_for_timeout(500)
            b2 = await pg.evaluate("() => ({ hash: location.hash, cond: window.__ttokttok.state.find.cond, n: document.querySelectorAll('#teacherList .tcard').length })")
            chk('6d 홈 배너 2(어깨·허리 통증) → 상담이 아니라 찾기 결과로 연결', b2['hash'] == '#/find' and b2['cond'] == '근골격계·정형외과' and b2['n'] >= 1, b2)
            await pg.evaluate("() => { location.hash = '#/home'; }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('.hero-card[data-slide=\"3\"]').click()")
            await pg.wait_for_timeout(500)
            b3 = await pg.evaluate("() => ({ hash: location.hash, cond: window.__ttokttok.state.find.cond, q: window.__ttokttok.state.find.q, n: document.querySelectorAll('#teacherList .tcard').length })")
            chk('6e 홈 배너 3(수술 후 재활) → 찾기 결과로 연결(검색어 무릎수술)', b3['hash'] == '#/find' and b3['cond'] == '근골격계·정형외과' and b3['q'] == '무릎수술' and b3['n'] >= 1, b3)
            chk('6f 홈 여정 페이지 오류·콘솔 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 7. 상세 회복 안내 · 검색 → 상세 → 상담 (프리필 + 선택 항목) ──
            ctx = await new_ctx(browser)
            posts = []
            pg, errs = await new_page(ctx, posts)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            await set_find_q(pg, '전방십자인대')
            await pg.wait_for_timeout(350)
            await pg.evaluate("() => document.querySelector('#teacherList .tcard').click()")
            await pg.wait_for_timeout(600)
            det = await pg.evaluate("""() => {
              const d = document.getElementById('detailRecoveryGuide');
              if (d) d.open = true;
              return { hash: location.hash, has: !!d,
                sum: d ? (d.querySelector('summary')?.innerText || '') : '',
                txt: d ? d.textContent.replace(/\\s+/g, ' ') : '',
                files: document.querySelectorAll('input[type=file]').length,
                page: document.getElementById('screen').textContent.replace(/\\s+/g, ' ') };
            }""")
            chk('7a 선생님 상세 — 접이식 "수술 후 운동·회복 일반 안내" 블록 존재',
                det['has'] and det['sum'] == '수술 후 운동·회복 일반 안내' and det['hash'] == '#/detail/B', [det['hash'], det['sum']])
            need = ['초기 안정기', '가동·기초 근력', '일상·스포츠 복귀', '주 1~2회', '개인 상태에 따라 조정',
                    '담당 의사가 정한 제한 사항', '체중부하·보조기 착용 여부', '통증이 심해지거나 부종·어지럼', '중단',
                    '지금 착용 중인 보조기', '담당 의사 안내 메모', '편한 운동복',
                    '의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.']
            chk('7b 회복 안내 내용 — 단계 예시·권장 방문 빈도·주의/중단 기준·첫 방문 준비물·비의료 고지 문구',
                all(x in det['txt'] for x in need) and det['files'] == 0, [x for x in need if x not in det['txt']])
            chk('7c 상세 — 비의료 고지 반복(화면 본문에도) · 진단·처방·치료 효과 보증 표현 없음',
                '의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.' in det['page'] and '치료 효과' not in det['page'])

            await pg.evaluate("() => document.querySelector('#fixed [data-act=\"consult\"]').click()")
            await pg.wait_for_timeout(700)
            co = await pg.evaluate("""() => ({
              hash: location.hash, body: document.getElementById('inqBody')?.value || '',
              ctx: document.getElementById('inqContext')?.innerText.replace(/\\s+/g, ' ') || '',
              parts: [...document.querySelectorAll('[data-inq-part]')].map(e => e.innerText.trim()),
              goals: [...document.querySelectorAll('[data-inq-goal]')].map(e => e.innerText.trim()),
              phase: [...(document.getElementById('inqPhase')?.options || [])].map(o => o.textContent),
              doctor: [...(document.getElementById('inqDoctor')?.options || [])].map(o => o.textContent),
              files: document.querySelectorAll('#inqFormWrap input[type=file]').length,
              req: document.querySelectorAll('#inqOptional [required]').length,
              memoHidden: document.getElementById('inqDoctorMemoWrap')?.hidden })""")
            chk('7d 검색 → 상세 → 상담 — 검색어 프리필 문구 "[전방십자인대] 수술 후 회복 운동 상담을 원해요." · 맥락 표시',
                co['hash'] == '#/consult' and co['body'] == '[전방십자인대] 수술 후 회복 운동 상담을 원해요.' and "검색어 '전방십자인대'" in co['ctx'], [co['body'], co['ctx'][:80]])
            chk('7e 상담 선택(Optional) 항목 — 부위 7칩(어깨·무릎·허리·목·발목·팔·기타) · 목표 4칩 · 경과 5택 · 의사 안내 3택 · 파일 첨부 0 · 필수 0',
                co['parts'] == ['어깨', '무릎', '허리', '목', '발목', '팔', '기타'] and co['goals'] == ['통증 관리', '움직임 개선', '일상 복귀', '스포츠 복귀'] and
                co['phase'] == ['선택 안 함', '1개월 미만', '1~3개월', '3개월 이상', '수술 없음'] and
                co['doctor'] == ['선택 안 함', '있음 · 메모로 간단히 공유', '없음'] and co['files'] == 0 and co['req'] == 0 and co['memoHidden'] is True, co)

            # 선택 항목 없이 바로 제출
            await pg.evaluate("""() => {
              const n = document.getElementById('inqName'); n.value = '김테스트'; n.dispatchEvent(new Event('input', { bubbles: true }));
              const ph = document.getElementById('inqPhone'); ph.value = '010-1234-5678'; ph.dispatchEvent(new Event('input', { bubbles: true }));
              document.getElementById('inqAgree').click();
              document.getElementById('inqSubmit').click();
            }""")
            await pg.wait_for_timeout(600)
            d1 = await pg.evaluate("() => ({ hidden: document.getElementById('inqDone')?.hidden, txt: document.getElementById('inqDone')?.innerText.replace(/\\s+/g, ' ').slice(0, 100) || '' })")
            post1 = json.loads(posts[-1]) if posts else {}
            chk('7f 선택 항목을 하나도 고르지 않고 바로 문의 제출 — 완료 화면 + 전송 내용에 프리필 본문 포함',
                d1['hidden'] is False and '문의를 남겼어요' in d1['txt'] and '[전방십자인대] 수술 후 회복 운동 상담을 원해요.' in (post1.get('note') or '') and '관심 부위' not in (post1.get('note') or ''),
                [d1, (post1.get('note') or '')[:120]])

            # 선택 항목을 고르면 참고로 덧붙는다
            await pg.evaluate("() => document.querySelector('[data-act=\"inqAgain\"]').click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("""() => {
              document.querySelector('[data-inq-part="무릎"]').click();
              document.querySelector('[data-inq-goal="스포츠 복귀"]').click();
              const ps = document.getElementById('inqPhase'); ps.value = '1~3개월'; ps.dispatchEvent(new Event('change', { bubbles: true }));
              const ds = document.getElementById('inqDoctor'); ds.value = '있음'; ds.dispatchEvent(new Event('change', { bubbles: true }));
            }""")
            await pg.wait_for_timeout(200)
            memo_vis = await pg.evaluate("() => ({ hidden: document.getElementById('inqDoctorMemoWrap').hidden, pressed: [...document.querySelectorAll('[data-inq-part]')].filter(e => e.getAttribute('aria-pressed') === 'true').map(e => e.innerText.trim()) })")
            chk('7g 선택 칩(부위·목표)과 경과·의사 안내 선택 → 선택 상태 반영 · 의사 안내 메모 입력칸 열림(비필수)',
                memo_vis['hidden'] is False and memo_vis['pressed'] == ['무릎'], memo_vis)
            await pg.evaluate("""() => {
              const m = document.getElementById('inqDoctorMemo'); m.value = '계단 오르기 제한'; m.dispatchEvent(new Event('input', { bubbles: true }));
              document.getElementById('inqSubmit').click();
            }""")
            await pg.wait_for_timeout(600)
            post2 = json.loads(posts[-1]) if posts else {}
            note2 = post2.get('note') or ''
            chk('7h 선택 항목 고른 경우 — 참고로만 덧붙임(관심 부위 무릎 · 경과 시기 1~3개월 · 담당 의사 안내 있음(계단 오르기 제한) · 희망 목표 스포츠 복귀)',
                all(x in note2 for x in ['관심 부위 무릎', '경과 시기 1~3개월', '담당 의사 안내 있음(계단 오르기 제한)', '희망 목표 스포츠 복귀']), note2[:200])

            await pg.evaluate("() => document.querySelector('[data-act=\"inqAgain\"]').click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('[data-act=\"clear-teacher\"]').click()")
            await pg.wait_for_timeout(300)
            cl = await pg.evaluate("() => ({ ctx: !!document.getElementById('inqContext'), body: document.getElementById('inqBody')?.value || '' })")
            chk('7i 맥락 해제 — 검색어 맥락·프리필 본문 함께 비움', cl['ctx'] is False and cl['body'] == '', cl)
            chk('7j 상세·상담 여정 페이지 오류·콘솔 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 8. v190 회귀 — 정책 문구 · 배상책임보험 일괄 가입 ──────────
            for f in ('index.html', 'ops.html', 'demo.html'):
                body = open(os.path.join(ROOT, f), encoding='utf-8').read()
                chk(f'8a {f} — v191 마커 · 정책 3종 문구 · "배상책임보험 확인서" 0건(회사 일괄 가입)',
                    '<meta name="app-version" content="v191">' in body and '이용권 1회 차감' in body and '예약 확정 후 30일' in body and
                    '배상책임보험 확인서' not in body and ('회사(똑똑쌤) 일괄 가입' in body or '회사 일괄 가입' in body))
            body_idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
            chk('8b index.html — 상세 회복 안내 고지 문구 · 선택 입력 문구 · 파일 첨부 입력 0건',
                '수술 후 운동·회복 일반 안내' in body_idx and
                '의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.' in body_idx and
                '선택 입력' in body_idx and 'type="file"' not in body_idx)

            chk('9 전체 콘솔·페이지 오류 0', not all_errs, all_errs[:5])
            await browser.close()
    finally:
        srv.terminate()

    fails = [r for r in results if not r[1]]
    print('\n=== v191 verify: ' + str(len(results) - len(fails)) + ' 통과 / ' + str(len(fails)) + ' 실패 ===')
    for name, ok, detail in fails:
        print(' - ' + name + ((' :: ' + str(detail)[:300]) if detail != '' else ''))
    sys.exit(1 if fails else 0)

asyncio.run(main())
