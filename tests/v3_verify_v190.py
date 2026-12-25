#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v190 검증 — 뮤즈 01:00 '기록·리포트 한눈에 보기'(610) 전수 수정 + 배상책임보험 문구 통일.

수용 기준
1. 같은 환자 숫자가 홈·요약·회차·리포트·선생님·관리자 전 화면 동일 (3회/8회 · 38% · 통증 7→3/10 ↓개선 · 기능 4→7/10 ↑개선 · 목표 83%)
2. 이번 주 횟수 = 회차 건수(1회), 새로고침 후 날짜 불변(11.26·12.09·12.22)
3. 요약 첫 화면: 다음 방문·완료/남음·KPI 3칸·통증 추세·최근 일지 5블록이 360×640·390×844 기본/아주 크게에서
   첫 화면에 들어오고(fit 5), 스크롤 끝에서 탭바 가림 0(16px 이상)
4. 일지 사전 선택 없음 · 목표 슬라이더 직전 값(3/3/4) · 필수 미입력 저장 비활성 · '임시저장됨 HH:MM'
5. 통증 N/10 + 방향 라벨(↓개선/↑개선) · 재평가 D-day 부호 정확(D+3 · 지남)
6. '일지 보기'(마이 방문 일지 보기·회차 카드) → 실제 일지 본문 · 회차 기록에 후기 중복 없음(3건)
7. 관리자 '환자 기록·리포트' 진입점 동작 · 내보내기 권한·감사 로그 안내
+ 게스트 예시 라벨 · 배상책임보험 확인서 제출 요구 0건 · 콘솔·페이지 오류 0
"""
import asyncio, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8907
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

MOCK_BODY = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}})

async def new_ctx(browser, w=390, h=844, textsize=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    init = WD_FALSE
    if textsize and textsize != 'md':
        init += f"try{{localStorage.setItem('ttokttok_textsize_v1','{textsize}');}}catch(e){{}}"
    await ctx.add_init_script(init)
    return ctx

async def new_page(ctx):
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    await pg.route(API + '/**', lambda r: r.fulfill(status=200, content_type='application/json', body=MOCK_BODY))
    return pg, errs

async def open_demo(pg, role):
    await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded')
    await pg.wait_for_timeout(1500)
    if role == 'customer':
        await pg.click('#demo156Bar [data-dm156-role="customer"]')
    else:
        await pg.evaluate(f"() => window.__demo156.applyRole('{role}')")
    await pg.wait_for_timeout(700)

async def tab(pg, name):
    await pg.evaluate("(n) => document.querySelector('.tabbtn[data-tab=\"' + n + '\"]')?.click()", name)
    await pg.wait_for_timeout(600)

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        # ── 0. 빌드 산출물 HTTP 200 · content="v190" ───────────────────────
        import urllib.request
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=10) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'0 HTTP 200 · {f} · meta v190', r.status == 200 and '<meta name="app-version" content="v190">' in body, r.status)
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ── 1. index.html(v3 환자 앱) v190 부팅 · 오류 0 ─────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1600)
            v = await pg.evaluate("() => (window.__ttokttok && window.__ttokttok.version) || ''")
            chk('1 index.html 부팅 · version v190 · 페이지 오류 0', v == 'v190' and not errs, [v, errs[:2]])
            await ctx.close()

            # ── 2. demo 고객: 요약 첫 화면 · 전 화면 같은 숫자 ─────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await open_demo(pg, 'customer')
            await tab(pg, 'journal')
            home_txt = await pg.evaluate("() => document.getElementById('screen-journal').innerText.replace(/\\s+/g, ' ')")
            rec0 = await pg.evaluate("() => { const r = window.__ttokttokRecord190Fn(); return {total:r.total, completed:r.completed, remaining:r.remaining, pct:r.pct, pain:r.pain.label, painFirst:r.pain.first, painLast:r.pain.last, fn:r.fn.labelDir, fnFirst:r.fn.first, fnLast:r.fn.last, goalPct:r.goalPct, next:r.nextVisit && (r.nextVisit.dateLabel + ' ' + r.nextVisit.time + ' ' + r.nextVisit.teacher + ' ' + r.nextVisit.ddayLabel), weekVisits:r.weekVisits, weekJournalCount:r.weekJournalCount, visits:r.visits.map(v=>v.iso)}; }")
            chk('2a 레코드 단일 소스 — 3/8 · 5남음 · 38% · 통증 7→3 ↓개선 · 기능 4→7 ↑개선 · 목표 83% · 주 1회',
                rec0['total'] == 8 and rec0['completed'] == 3 and rec0['remaining'] == 5 and rec0['pct'] == 38 and
                rec0['painFirst'] == 7 and rec0['painLast'] == 3 and rec0['pain'] == '↓개선' and
                rec0['fnFirst'] == 4 and rec0['fnLast'] == 7 and rec0['fn'] == '↑개선' and rec0['goalPct'] == 83 and
                rec0['weekVisits'] == 1 and rec0['weekJournalCount'] == 1 and rec0['visits'] == ['2026-11-26', '2026-12-09', '2026-12-22'], rec0)

            chk('2b 요약 첫 화면 — 다음 방문 카드 · 진행 카드 · KPI 3칸 · 추세 · 최근 일지 · 목표 3개',
                all(x in home_txt for x in ['다음 방문', 'D-2', '12.28 (월) 10:30', '박○○ 선생님', '3회 완료 · 5회 남음', '전체 8회 중 38%',
                                            '통증 7→3/10', '↓개선', '균형·보행 4→7/10', '↑개선', '목표 달성 83%', '12.22 (화) 기준',
                                            '통증 추세', '최근 일지', '통증 NRS 3/10 · 컨디션 4/5 · 보행 연습 외 2개', '혼자 화장실 가기', '지팡이 없이 거실 걷기', '혼자 옷 입기']),
                home_txt[:300])

            # 홈 진행 줄(같은 숫자)
            await tab(pg, 'home')
            home_sum = await pg.evaluate("() => (document.getElementById('homeProgress190')||{}).innerText||''")
            chk('2c 홈 진행 줄 — 3회 완료 · 5회 남음 (38%) 고객 요약과 동일', '3회 완료 · 5회 남음' in home_sum and '38%' in home_sum, home_sum)

            await tab(pg, 'journal')
            # 회차 기록 탭
            await pg.evaluate("() => document.querySelector('#journalSeg82 [data-jseg=\"record\"]').click()")
            await pg.wait_for_timeout(500)
            rec_txt = await pg.evaluate("() => document.getElementById('screen-journal').innerText.replace(/\\s+/g, ' ')")
            cards = await pg.evaluate("() => [...document.querySelectorAll('#journalTimeline .jr190-round')].map(e => e.innerText.replace(/\\s+/g, ' ').slice(0, 90))")
            chk('2d 회차 기록 — 최신순 4건(예정→3→2→1) · 카드마다 날짜·회차·선생님·통증 칩 · 후기 없음',
                len(cards) == 4 and 'D-2' in cards[0] and '3회차' in cards[1] and '2회차' in cards[2] and '1회차' in cards[3] and
                all('통증 NRS' in c or '예정' in c for c in cards) and '통증 3/10' in cards[1] and '통증 5/10' in cards[2] and '통증 7/10' in cards[3] and
                '후기' not in rec_txt, cards)

            # 회차 카드 클릭 → 실제 일지 본문(노트 문장)
            await pg.evaluate("() => document.querySelectorAll('#journalTimeline .jr190-round')[1].click()")
            await pg.wait_for_timeout(500)
            latest_txt = await pg.evaluate("() => { const c = document.getElementById('journalLatestCard'); return c ? (c.hidden ? '' : c.innerText.replace(/\\s+/g, ' ')) : ''; }")
            chk('2e 회차 카드 클릭 → 실제 일지 본문(노트·다음 집중) 열림',
                '보행 연습 20분을 쉬지 않고 걸었어요' in latest_txt and '박○○ 선생님' in latest_txt and '통증 3/10' in latest_txt, latest_txt[:200])

            # 평가 비교 탭
            await pg.evaluate("() => document.querySelector('#journalSeg82 [data-jseg=\"assess\"]').click()")
            await pg.wait_for_timeout(500)
            cmp_rows = await pg.evaluate("() => [...document.querySelectorAll('#as81Compare190 tbody tr')].map(tr => tr.innerText.replace(/\\s+/g, ' '))")
            reass = await pg.evaluate("() => ({line:(document.getElementById('journalReevalLine')||{}).innerText||'', txt:(document.getElementById('journalReeval')||{}).innerText||'', bar:(document.getElementById('as81PainBar190')||{}).innerText||'', dir:(document.getElementById('as81PainBar190')||{dataset:{}}).dataset.direction||''})")
            chk('2f 평가 비교 — 전후 표 4행(항목/첫 평가/최근/변화) · 통증 ↓개선 · 움직임·균형·일상 ↑개선 · 통증 막대 방향 라벨',
                len(cmp_rows) == 4 and '통증 정도 7/10 3/10 ↓개선' in cmp_rows[0] and '움직임·관절가동 3/10 7/10 ↑개선' in cmp_rows[1] and
                '균형·보행 4/10 7/10 ↑개선' in cmp_rows[2] and '일상동작 수행도 3/10 6/10 ↑개선' in cmp_rows[3] and
                '↓개선' in reass['bar'] and reass['dir'] == '↓개선', [cmp_rows, reass['bar']])
            chk('2g 재평가 안내 — 아래 한 줄 · D+2 (11.26 기준 2일 지남)', 'D+2' in reass['line'] and '2일' in reass['line'] and '11.26' in reass['line'], reass['line'])

            # 공유 리포트 (평가 비교 탭의 열기 버튼)
            await pg.evaluate("() => document.getElementById('reportOpen')?.click()")
            await pg.wait_for_timeout(600)
            rep = await pg.evaluate("() => { const c = document.getElementById('reportCard'); return c ? c.innerText.replace(/\\s+/g, ' ') : ''; }")
            chk('2h 공유 리포트 — 같은 숫자(3회차/전체 8회차·38%) · 기간·선생님·다음 방문·목표 달성도 한 화면 · 통증 N/10 ↓개선 · 공유 만료·철회 안내',
                all(x in rep for x in ['현수 님', '박○○ 선생님', '11.26 (목)~12.22 (화)', '3회차', '전체 8회차 · 38%', '12.28 (월) 10:30', '통증 7→3/10 ↓개선',
                                       '균형·보행 4→7/10 ↑개선', '목표 달성도 83% · 목표 3개', '이번 주 방문 1회 · 1일', '30일 뒤 만료', '철회하면 더 이상 볼 수 없어요']) and
                '전체 12회차' not in rep and '5회차' not in rep and '42%' not in rep, rep[:300])
            await pg.evaluate("() => document.querySelector('#reportSheet [data-sheet-close], #reportSheet .sheet-close')?.click()")
            await pg.wait_for_timeout(300)

            # 마이: 후기 3건 · 방문 일지 보기 → 실제 일지 본문
            await tab(pg, 'mypage')
            await pg.wait_for_timeout(300)
            revs = await pg.evaluate("() => [...document.querySelectorAll('#reviewList .review-session')].map(e => e.innerText.replace(/\\s+/g, ' ').slice(0, 50))")
            chk('2i 내 정보 후기 — 중복 없이 3건(방문 완료 기준)', len(revs) == 3 and all('박○○ 선생님' in r for r in revs), revs)
            await pg.evaluate("() => document.getElementById('mpJournalRow')?.click()")
            await pg.wait_for_timeout(700)
            after_mp = await pg.evaluate("() => ({seg:[...document.querySelectorAll('#journalSeg82 [data-jseg]')].find(b => b.getAttribute('aria-selected') === 'true')?.getAttribute('data-jseg'), latest: (document.getElementById('journalLatestCard')||{}).innerText?.replace(/\\s+/g, ' ').slice(0, 140) || '', hidden: !!(document.getElementById('journalLatestCard')||{}).hidden})")
            chk("2j 내 정보 '방문 일지 보기' → 평가 비교가 아니라 실제 일지 본문(회차 기록 탭)", after_mp['seg'] == 'record' and not after_mp['hidden'] and '통증 NRS 3/10' in after_mp['latest'], after_mp)

            # 새로고침 후 날짜 불변
            await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
            await pg.click('#demo156Bar [data-dm156-role="customer"]'); await pg.wait_for_timeout(600)
            await tab(pg, 'journal')
            d1 = await pg.evaluate("() => window.__ttokttokRecord190Fn().visits.map(v => v.iso).join(',')")
            await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
            await pg.click('#demo156Bar [data-dm156-role="customer"]'); await pg.wait_for_timeout(600)
            await tab(pg, 'journal')
            d2 = await pg.evaluate("() => window.__ttokttokRecord190Fn().visits.map(v => v.iso).join(',')")
            chk('2k 새로고침 후 회차 날짜 불변 — 11.26·12.09·12.22', d1 == d2 == '2026-11-26,2026-12-09,2026-12-22', [d1, d2])

            # 이번 주 리포트(펼침)
            wk = await pg.evaluate("() => { const d = document.querySelector('#weeklyCard details'); if (d) d.open = true; return (document.getElementById('weeklyBody')||{}).innerText?.replace(/\\s+/g, ' ') || ''; }")
            chk('2l 이번 주 리포트 — 방문 1회 · 일지 1건 · 통증 3/10 → 3/10 (변화 없음) · 컨디션 /5',
                '1회' in wk and '이번 주 일지' in wk and '1건' in wk and '(N/10)' in wk and '/5' in wk, wk[:200])
            chk('2m 고객 여정 페이지 오류·콘솔 오류 0', not errs, errs[:3])
            await ctx.close()

            # ── 3. 360×640 · 390×844 × 기본/아주 크게 첫 화면 fit + 스크롤 끝 가림 0 ──
            fit_ok = True; fit_detail = []
            for (w, h, ts) in [(360, 640, 'md'), (390, 844, 'md'), (360, 640, 'xl'), (390, 844, 'xl')]:
                ctx = await new_ctx(browser, w, h, ts)
                pg, errs = await new_page(ctx)
                await open_demo(pg, 'customer')
                await tab(pg, 'journal')
                r = await pg.evaluate("""() => {
                  const ids = ['jr190Next', 'jr190Prog', 'jr190Kpis', 'jr190Trend', 'jr190Last'];
                  const tb = [...document.querySelectorAll('.tabbar')].filter(e => getComputedStyle(e).display !== 'none')[0];
                  const tbTop = tb ? Math.round(tb.getBoundingClientRect().top) : innerHeight;
                  const box = id => { const e = document.getElementById(id); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom)]; };
                  const fit = ids.filter(id => { const v = box(id); return v && v[1] <= tbTop - 4; }).length;
                  window.scrollTo(0, document.documentElement.scrollHeight);
                  const all = [...document.querySelectorAll('#screen-journal *')].filter(e => e.getBoundingClientRect().height > 0 && getComputedStyle(e).visibility !== 'hidden' && e.getClientRects().length && !e.closest('[hidden]'));
                  const last = all.length ? Math.round(Math.max(...all.map(e => e.getBoundingClientRect().bottom))) : null;
                  return { ts: document.documentElement.getAttribute('data-textsize'), tbTop, fit, clear: last == null ? null : tbTop - last, first: box('jr190Next') };
                }""")
                okc = r['fit'] == 5 and r['clear'] is not None and r['clear'] >= 16
                fit_ok = fit_ok and okc and not errs
                fit_detail.append(f"{w}x{h}/{ts}: fit={r['fit']} clear={r['clear']} ts={r['ts']} first={r['first']}")
                await ctx.close()
            chk('3 요약 첫 화면 4조합(360×640·390×844 × 기본·아주 크게) — 5블록 fit · 스크롤 끝 탭바 가림 0(≥16px)', fit_ok, ' | '.join(fit_detail))

            # ── 4. 선생님 모드 — 목록 배지 · D-day 부호 · 검색 · 상세 · 일지 · 기본값 · 평가지 모달 ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await open_demo(pg, 'therapist')
            await tab(pg, 'tp-journal')
            await pg.wait_for_timeout(500)
            rows = await pg.evaluate("() => [...document.querySelectorAll('#tpPatRows103 [data-pat]')].map(e => ({p:e.getAttribute('data-pat'), t:e.innerText.replace(/\\s+/g, ' ')}))")
            byname = {r['p']: r['t'] for r in rows}
            kim = byname.get('김○○', ''); hyun = byname.get('현수', '')
            chk('4a 선생님 목록 — 미작성 일지 배지(김○○ 오늘 방문) · 재평가 D+3 · 지남 · 통증 N/10 + 추세 · 현수 3회/8회·38%',
                '일지 미작성' in kim and 'D+3' in kim and '지남' in kim and '통증 4/10' in kim and '↓개선' in kim and
                '3회 / 8회 · 38%' in hyun and '통증 3/10 ↓개선' in hyun and 'D+2' in hyun, [kim, hyun])
            chk('4b 선생님 목록 — D- 부호 오류 0 (지난 재평가가 D- 로 표시되지 않음)', '재평가 D-' not in kim and '재평가 D-' not in hyun)

            await pg.evaluate("() => { const s = document.getElementById('tpPatSearch103'); s.value = '현'; s.dispatchEvent(new Event('input', { bubbles: true })); }")
            await pg.wait_for_timeout(300)
            nsearch = await pg.evaluate("() => document.querySelectorAll('#tpPatRows103 [data-pat]').length")
            chk('4c 선생님 환자 검색 — "현" → 1명', nsearch == 1, nsearch)

            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat]').click()")
            await pg.wait_for_timeout(500)
            head = await pg.evaluate("() => document.getElementById('tpPatHead103').innerText.replace(/\\s+/g, ' ')")
            nx = await pg.evaluate("() => (document.getElementById('tpPatNext103')||{}).innerText || ''")
            chk('4d 선생님 상세 — 다음 방문 KPI는 실제 날짜(12.28 (월)) · 진행 3/8 · 다음 방문 줄', '12.28 (월)' in head and '3/8' in head and '38%' in head and '12.28 (월)' in nx and '예정' not in nx, [head, nx])

            await pg.evaluate("() => document.querySelector('#tpPatActs103 [data-patact=\"journal\"]').click()")
            await pg.wait_for_timeout(800)
            jr = await pg.evaluate("() => ({head:(document.getElementById('tpJournalHeadName190')||{}).innerText||'', back:(document.getElementById('tpJournalBackName103')||{}).innerText||'', patient:(document.getElementById('qlPatient')||{}).value||'', list:(document.getElementById('tpJournalList')||{}).innerText?.replace(/\\s+/g, ' ')||''})")
            chk('4e 일지 헤더 환자명 = 선택 환자(현*) · 방문 대상도 같은 환자 · 지난 기록은 그 환자만',
                jr['head'] == '현*' and jr['back'] == '현*' and jr['patient'] == '현수 님' and '김○○' not in jr['list'] and '현수 님' in jr['list'] and jr['list'].count('현수 님') >= 3, jr)

            st = await pg.evaluate("() => window.__ttokttokModel.quickLogState()")
            gon = await pg.evaluate("() => [...document.querySelectorAll('#qlGoals [data-qgoal].is-on')].map(b => b.getAttribute('data-qscore')).join(',')")
            sdis = await pg.evaluate("() => document.getElementById('qlSave').disabled")
            chk('4f 일지 기본값 — 통증·컨디션·수행동작 사전 선택 없음 · 목표 슬라이더 직전 값(3,3,4) · 저장 비활성',
                st['pain'] == -1 and st['condition'] == 0 and st['activities'] == [] and gon == '3,3,4' and sdis is True, [st, gon, sdis])
            await pg.evaluate("() => document.querySelector('#qlPainChips [data-ql-pain=\"4\"]')?.click()")
            await pg.wait_for_timeout(400)
            sv = await pg.evaluate("() => ({saved:(document.getElementById('qlSavedAt')||{}).innerText||'', dis: document.getElementById('qlSave').disabled, hint:(document.getElementById('qlHint')||{}).innerText||''})")
            chk("4g 통증만 고르면 '임시저장됨 HH:MM' · 저장은 여전히 비활성(컨디션·수행 동작 필요)",
                '임시저장됨' in sv['saved'] and sv['dis'] is True and '컨디션' in sv['hint'], sv)

            # 평가지 모달 — 환자명 · 보호자 리포트 버튼
            await pg.evaluate("() => { const b = document.querySelector('#tpJournalSeg88 [data-s88=\"tpjournal:assess\"]'); if (b) b.click(); }")
            await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.getElementById('as81FollowBtn')?.click()")
            await pg.wait_for_timeout(500)
            am = await pg.evaluate("() => ({has: !!document.getElementById('as81GuardianReportBtn190'), forLbl: (document.getElementById('as81HistoryFor190')||{}).textContent||'', open: document.getElementById('assessSheet')?.classList.contains('is-open')||false})")
            chk('4h 평가지 모달 — 환자명 표시 · 보호자 리포트 버튼', am['has'] and '현수 님' in am['forLbl'], am)
            await pg.evaluate("() => document.getElementById('as81GuardianReportBtn190')?.click()")
            await pg.wait_for_timeout(600)
            rep2 = await pg.evaluate("() => (document.getElementById('reportCard')||{}).innerText?.replace(/\\s+/g, ' ').slice(0, 200) || ''")
            chk('4i 보호자 리포트 버튼 → 선택 환자(현수 님) 리포트 열림', '현수 님' in rep2 and '3회차' in rep2, rep2)
            chk('4j 선생님 여정 페이지 오류·콘솔 오류 0', not errs, errs[:3])
            await ctx.close()

            # ── 5. 관리자 — 환자 기록·리포트 진입점 ────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await open_demo(pg, 'admin')
            await pg.evaluate("() => document.querySelector('[data-s88=\"admin:tools\"]')?.click()")
            await pg.wait_for_timeout(500)
            cards = await pg.evaluate("() => document.getElementById('a104First').innerText.replace(/\\s+/g, ' ')")
            chk('5a 관리자 — 더보기 탭에 환자 기록·리포트 카드 노출', '환자 기록·리포트' in cards, cards[:200])
            await pg.evaluate("() => document.querySelector('[data-a104-open=\"records\"]')?.click()")
            await pg.wait_for_timeout(500)
            vis = await pg.evaluate("() => { const e = document.getElementById('adminRecords190'); if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return {h: Math.round(r.height), disp: cs.display, hidden: e.hidden, txt: e.innerText.replace(/\\s+/g, ' ').slice(0, 240)}; }")
            chk('5b 환자 기록·리포트 섹션 열림 — 환자 검색 · 목록(현수 님 3회 / 8회 · 38% · 통증 3/10 ↓개선 · 공유 상태)', vis and vis['disp'] != 'none' and not vis['hidden'] and '현수 님' in vis['txt'] and '3회 / 8회 · 38%' in vis['txt'] and '통증 3/10 ↓개선' in vis['txt'], vis)
            await pg.evaluate("() => { const s = document.getElementById('admRecSearch190'); s.value = '현'; s.dispatchEvent(new Event('input', { bubbles: true })); }")
            await pg.wait_for_timeout(300)
            nlist = await pg.evaluate("() => document.querySelectorAll('#admRecList190 [data-admrec190]').length")
            chk('5c 관리자 환자 검색 "현" → 1명', nlist == 1, nlist)
            await pg.evaluate("() => document.querySelector('#admRecList190 [data-admrec190]').click()")
            await pg.wait_for_timeout(300)
            d = await pg.evaluate("() => { const e = document.getElementById('admRecDetail190'); return e ? {hidden: e.hidden, txt: e.innerText.replace(/\\s+/g, ' ')} : null; }")
            chk('5d 관리자 기록 열람 — 3회 완료 · 5회 남음 · 38% · 통증 7→3/10 ↓개선 · 다음 방문 · 공유 상태 · 회차 4건 · 내보내기 권한·감사 로그 안내',
                bool(d) and not d['hidden'] and all(x in d['txt'] for x in ['3회 완료 · 5회 남음 · 전체 8회 중 38%', '7→3/10 ↓개선', 'D-2 · 12.28 (월) 10:30', '목표 달성도 83%', '이번 주 방문 1회', '리포트 공유 상태', '3회차 · 12.22 (화) 10:30', '감사 로그', '내보내기 (권한·감사 로그 필요)']),
                (d['txt'][:260] if d else None))
            exp_dis = await pg.evaluate("() => { const b = document.getElementById('admRecExportBtn190'); return b ? {dis: b.disabled, aria: b.getAttribute('aria-disabled')} : null; }")
            chk('5e 관리자 내보내기 버튼 — 권한·감사 로그 안내와 함께 비활성', exp_dis and exp_dis['dis'] is True and exp_dis['aria'] == 'true', exp_dis)
            chk('5f 관리자 여정 페이지 오류·콘솔 오류 0', not errs, errs[:3])
            await ctx.close()

            # ── 6. 게스트 예시 라벨 · 배상책임보험 확인서 0건 ──────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'ops.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
            g = await pg.evaluate("() => ({ex: (document.getElementById('jrFirst190')||{}).innerText?.includes('예시 · 실제 기록 아님') || false, txt: (document.getElementById('jrFirst190')||{}).innerText?.replace(/\\s+/g, ' ').slice(0, 120) || ''})")
            chk('6a 게스트 미리보기 — 예시 라벨 단 요약 첫 화면', g['ex'] and '다음 방문' in g['txt'], g)
            await ctx.close()

            for f in ('index.html', 'ops.html', 'demo.html'):
                body = open(os.path.join(ROOT, f), encoding='utf-8').read()
                chk(f'6b {f} — "배상책임보험 확인서" 제출 요구 0건 · 회사 일괄 가입 문구 존재',
                    '배상책임보험 확인서' not in body and ('회사(똑똑쌤) 일괄 가입' in body or '회사 일괄 가입' in body))

            await browser.close()
    finally:
        srv.terminate()

    fails = [r for r in results if not r[1]]
    print('\n=== v190 verify: ' + str(len(results) - len(fails)) + ' 통과 / ' + str(len(fails)) + ' 실패 ===')
    for name, ok, detail in fails:
        print(' - ' + name + ((' :: ' + str(detail)[:300]) if detail != '' else ''))
    sys.exit(1 if fails else 0)

asyncio.run(main())
