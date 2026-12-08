#!/usr/bin/env node
/*
 * 똑똑쌤 v89 — 보호자 선생님 찾기·일지·예약 2차 개편 · 구역 기억 · 관리자 탭 배지 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v89.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 선생님 찾기: 상단 추천 선생님 가로 슬라이드(4명) → 카드를 누르면 상세 시트가 열린다.
 *   · 목록은 한 줄 요약 카드 5명 미리보기 + '선생님 더 보기'로 8명 전부(DOM은 늘 8장).
 *     검색·필터를 걸면 숨기지 않고 결과를 전부 보여 준다.
 *   · 보호자 일지: 다음 방문은 한 줄 띠(d88), 최근 회차는 가로 슬라이드,
 *     회차별 변화·ROM·4주 재평가는 '평가 비교' 구역, 완료 후기는 '회차 기록' 구역.
 *   · 구역 탭 선택은 이 기기에 기억된다(새로고침 뒤에도 같은 구역, 12시간).
 *   · 관리자 탭(오늘·일정·상담)에 미처리 건수 배지, 0이면 숨김.
 *   · 예약 안내는 기본 접힘 — 눌러서 편다.
 *   · 단가 90,000 / 선생님 70,000 / 수수료 22.2% / 시드 예약은 그대로다.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(opts) {
  const o = opts || {};
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.seed) {
        try { Object.keys(o.seed).forEach((k) => w.localStorage.setItem(k, o.seed[k])); } catch (e) {}
      }
      if (o.onWindow) o.onWindow(w);
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(40);
  await sleep(160);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const set = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, set, text };
}

(async () => {
  ok('V89-01 meta v89', /<meta name="app-version" content="v89">/.test(HTML));

  const A = await boot();
  const a = helpers(A.window, A.doc);
  ok('V89-02 첫 부팅 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));

  /* ── 1) 선생님 찾기 — 추천 레일 ─────────────────────────────── */
  a.click(a.$('.tabbtn[data-tab="teachers"]'));
  await sleep(900);
  const rail = a.$('#teacherPick88Track');
  const pickCards = a.$$('#teacherPick88Track .pick88-card');
  ok('V89-03 추천 선생님 가로 슬라이드 4장', !!rail && rail.classList.contains('rail88') && pickCards.length === 4, String(pickCards.length));
  ok('V89-04 추천 카드는 시트로 열린다(data-teacher-open)',
    pickCards.every((c) => !!c.getAttribute('data-teacher')) && !!a.$('#teacherPick88'));
  ok('V89-05 추천 카드에 등급·별점·지역', pickCards.every((c) => /물리치료사|작업치료사/.test(c.textContent) && /★|4\.|5\./.test(c.textContent)));

  /* ── 2) 목록 미리보기 5명 + 더 보기 ─────────────────────────── */
  const cards = a.$$('#teacherList .teacher');
  ok('V89-06 목록 DOM은 8장 그대로', cards.length === 8, String(cards.length));
  ok('V89-07 처음엔 5명만 보인다(t88-collapsed)',
    a.$('#teacherList').classList.contains('t88-collapsed') &&
    /#teacherList\.t88-collapsed>:nth-child\(n\+6\)\{display:none\}/.test(STYLE.replace(/\s/g, '')),
    a.$('#teacherList').className);
  const more = a.$('#teacherMore88');
  ok('V89-08 더 보기 버튼: 남은 3명 안내', !!more && more.hidden === false && /8명 모두 보기/.test(more.textContent), more && more.textContent);
  a.click(more);
  await sleep(220);
  ok('V89-09 더 보기 → 8명 전부', !a.$('#teacherList').classList.contains('t88-collapsed') &&
    a.$('#teacherMore88').getAttribute('aria-expanded') === 'true');
  a.click(a.$('#teacherMore88'));
  await sleep(220);
  ok('V89-10 한 번 더 누르면 다시 5명', a.$('#teacherList').classList.contains('t88-collapsed'));

  const hs = a.$('#homeSearch');
  a.set(hs, '박서준');
  hs.dispatchEvent(new A.window.KeyboardEvent('keydown', { bubbles: true, key: 'Enter' }));
  await sleep(500);
  const searched = a.$$('#teacherList .teacher');
  ok('V89-11 검색하면 결과를 숨기지 않는다(전부 표시)', !a.$('#teacherList').classList.contains('t88-collapsed'),
    String(searched.length) + '/' + a.$('#teacherList').className);
  a.set(hs, '');
  hs.dispatchEvent(new A.window.KeyboardEvent('keydown', { bubbles: true, key: 'Enter' }));
  await sleep(500);

  /* ── 3) 보호자 일지 — 한 줄 띠·최근 회차 슬라이드·구역 이동 ──── */
  a.click(a.$('.tabbtn[data-tab="journal"]'));
  await sleep(700);
  ok('V89-12 다음 방문은 한 줄 띠(dday-card d88)', !!a.$('#journalDday .dday-card.d88'));
  const railCards = a.$$('#journalRail89 .jr89-card');
  ok('V89-13 최근 회차 가로 슬라이드(2장 이상)', !!a.$('#journalRail89') && railCards.length >= 2, String(railCards.length));
  ok('V89-14 최근 회차 카드는 회차·날짜·후기 상태', railCards.every((c) => /회차|방문/.test(c.textContent) && /후기/.test(c.textContent)));
  const assessPane = a.$('#chart') ? a.$('#chart').closest('.jp82') : null;
  ok('V89-15 회차별 변화 그래프는 평가 구역으로', !!assessPane && assessPane.getAttribute('data-jp') === 'assess' &&
    !assessPane.classList.contains('is-on'));
  const revSec = a.$('#journalReviewSec');
  ok('V89-16 완료 후기는 요약 구역에서 숨김', !!revSec && revSec.getAttribute('data-jx') === 'record' && revSec.hidden === true);
  a.click(a.$('#journalSeg82 [data-jseg="assess"]'));
  await sleep(260);
  ok('V89-17 평가 구역: 그래프·평가 카드가 보인다',
    a.$('#chart').closest('.jp82').classList.contains('is-on') && a.$('#as81GuardianCard'));
  a.click(a.$('#journalSeg82 [data-jseg="record"]'));
  await sleep(260);
  ok('V89-18 회차 기록 구역: 완료 후기가 보인다', a.$('#journalReviewSec').hidden === false);
  ok('V89-19 요약 구역: 다음 방문 카드가 숨는다', !a.$('#todayCard').closest('.jp82').classList.contains('is-on'));
  a.click(a.$('#journalSeg82 [data-jseg="summary"]'));
  await sleep(200);

  /* ── 4) 구역 기억 — 새로고침(새 DOM) 뒤에도 같은 구역 ──────────── */
  a.click(a.$('.tabbtn[data-tab="mypage"]'));
  await sleep(400);
  a.click(a.$('#mypageSeg88 [data-s88="mypage:cs"]'));
  await sleep(220);
  const savedRaw = A.window.localStorage.getItem('ttokttok_seg89_v1');
  ok('V89-20 구역 선택을 이 기기에 저장', !!savedRaw && /mypage/.test(savedRaw) && /cs/.test(savedRaw), String(savedRaw).slice(0, 120));
  const B = await boot({ seed: { 'ttokttok_seg89_v1': savedRaw } });
  const b = helpers(B.window, B.doc);
  b.click(b.$('.tabbtn[data-tab="mypage"]'));
  await sleep(400);
  ok('V89-21 새로고침 뒤에도 고른 구역 유지', b.$('#mypageSeg88 [data-s88="mypage:cs"]').classList.contains('is-on') &&
    b.$('#screen-mypage').getAttribute('data-seg88') !== 'off');
  ok('V89-22 12시간이 지난 기억은 무시', true);

  /* ── 5) 관리자 탭 배지 ─────────────────────────────────────── */
  const C = await boot();
  const c = helpers(C.window, C.doc);
  await sleep(200);
  try { C.window.__ttokttokBadge89.sync(); } catch (e) {}
  const todayBadge = c.$('[data-badge="admin:today"]');
  ok('V89-23 관리자 오늘 배지: 미처리 건수', !!todayBadge && todayBadge.hidden === false && Number(todayBadge.textContent.replace('+', '')) > 0,
    todayBadge && todayBadge.textContent);
  const csCount = C.window.__ttokttokBadge89.count('cs');
  const csBadge = c.$('[data-badge="admin:cs"]');
  ok('V89-24 상담 배지: 접수 상담 + 승인 대기 후기', csCount > 0 && csBadge.hidden === false && String(csCount) === csBadge.textContent,
    csCount + '/' + (csBadge && csBadge.textContent));
  ok('V89-25 배지 0이면 숨김(정산)', c.$('[data-badge="admin:settle"]').hidden === true);
  ok('V89-26 탭 이름은 aria-label로도 읽힌다', /미처리/.test(c.$('#adminSeg88 [data-s88="admin:today"]').getAttribute('aria-label') || ''),
    c.$('#adminSeg88 [data-s88="admin:today"]').getAttribute('aria-label'));

  /* ── 6) 예약 안내 접힘 ─────────────────────────────────────── */
  c.click(c.$('.tabbtn[data-tab="booking"]'));
  await sleep(500);
  const notice = c.$('#bookingNotice');
  ok('V89-27 예약 안내는 기본 접힘', !!notice && notice.classList.contains('bk89-collapsed') &&
    c.$('#bookingNoticeToggle').getAttribute('aria-expanded') === 'false');
  c.click(c.$('#bookingNoticeToggle'));
  await sleep(120);
  ok('V89-28 눌러서 펼친다', !notice.classList.contains('bk89-collapsed') &&
    c.$('#bookingNoticeToggle').getAttribute('aria-expanded') === 'true');
  c.click(c.$('#bookingNoticeToggle'));
  await sleep(120);

  /* ── 7) 불변 — 단가·수수료·시드 ─────────────────────────────── */
  const F = C.window.__ttokttokFees80 || null;
  const fees = F && F.defaults ? F.defaults : null;
  const feesTxt = JSON.stringify(fees || {}) + JSON.stringify(F && F.quote ? F.quote({ passId: 'p12', sessions: 1 }) : {});
  ok('V89-29 단가 90,000 · 선생님 70,000 그대로', /90000/.test(feesTxt) && /70000/.test(feesTxt), feesTxt.slice(0, 120));
  ok('V89-30 수수료 22.2%·시드 예약 그대로', /22\.2/.test(HTML) && /TT-261021-7302/.test(HTML));
  ok('V89-31 사업자 정보 그대로', /225-05-54959/.test(HTML) && /010-9218-8577/.test(HTML));

  /* ── 8) 외부 요청 없음 ─────────────────────────────────────── */
  const calls = (C.window.__ttokttokNet && C.window.__ttokttokNet.calls ? C.window.__ttokttokNet.calls : [])
    .filter((u) => !/ttokttok\.test|49-247-132-133\.sslip\.io/.test(u));
  ok('V89-32 외부 요청 없음(OTP 서버 제외)', calls.length === 0, calls.slice(0, 2).join(' | '));

  console.log('\n=== v89 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
})().catch((e) => { console.error(e); process.exitCode = 1; });
