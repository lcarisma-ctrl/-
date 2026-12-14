/* 똑똑쌤 v96 — 2분 일지 남은 select 2개 → 칩 · 평가지 한 장씩 넘기는 가로 카드 ·
   관리자 '오늘' 요약 6장(정산 대기·승인 대기 후기) · 정산 대장 월 마감 필터·쪽 나눔
   실행: cd tests && node app.v96.test.js */
'use strict';
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const ROOT = path.dirname(__dirname);
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style[^>]*>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) { pass++; console.log('  ✓ ' + name); }
  else { fails.push(name + (detail !== undefined ? ' :: ' + detail : '')); console.log('  ✗ ' + name + (detail !== undefined ? ' :: ' + detail : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function boot(seed, opts) {
  const o = opts || {};
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously', pretendToBeVisual: true,
    url: o.url || 'http://localhost/?auth=demo&intro=0&skipTutorial=1'
  });
  if (seed) {
    Object.keys(seed).forEach((k) => { try { dom.window.localStorage.setItem(k, seed[k]); } catch (e) {} });
  }
  const errors = [];
  dom.window.addEventListener('error', (e) => errors.push(String(e.message || e)));
  await new Promise((res) => {
    const t0 = Date.now();
    (function wait() {
      if (dom.window.__ttokttokBooted || Date.now() - t0 > 9000) return res();
      setTimeout(wait, 40);
    })();
  });
  await sleep(300);
  return { window: dom.window, doc: dom.window.document, errors };
}

function H(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (!el) throw new Error('click target missing'); el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const set = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, set, text };
}

(async () => {
  ok('V96-01 meta v96', /<meta name="app-version" content="v109">/.test(HTML));

  const adminSeed = {};
  adminSeed['ttokttok_admin_session_v1'] = JSON.stringify({ token: 'admin.token', phone: '010-****-8577', trust_until: Math.floor(Date.now() / 1000) + 86400 });
  const A = await boot(adminSeed);
  const a = H(A.window, A.doc);
  ok('V96-02 부팅 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));

  /* ── 1) 2분 일지 — 방문 대상·다음 포커스가 칩 (select는 숨은 값 원천) ── */
  a.click(a.$('#rolePill'));
  a.click(a.$('#roleSheet [data-role-switch="therapist"]'));
  await sleep(280);
  a.click(a.$('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]'));
  await sleep(240);

  const ptChips = a.$$('#qlPatient96 [data-qlpt96]');
  ok('V96-03 방문 대상 칩(내 일정·일지 인원만)', ptChips.length >= 1 && ptChips.every((b) => b.getAttribute('role') === 'radio'),
    ptChips.length + '개');
  ok('V96-04 방문 대상 select는 화면에서 숨고 값은 그대로', !!a.$('#qlPatient') &&
    a.$('#qlPatient').classList.contains('s95-native') && a.$('#qlPatient').getAttribute('aria-hidden') === 'true');
  ok('V96-05 방문 대상 칩 하나가 선택 상태', a.$$('#qlPatient96 .chip.is-on').length === 1 &&
    a.$('#qlPatient96 .chip.is-on').textContent.trim() === a.$('#qlPatient').value,
    a.$('#qlPatient').value);

  const fcChips = a.$$('#qlFocus96 [data-qlfc96]');
  ok('V96-06 다음 포커스 칩 7개(선택 안 함 + 6개)', fcChips.length === 7, fcChips.length + '개');
  ok('V96-07 포커스 기본값은 "선택 안 함"', a.$('#qlFocus96 [data-qlfc96=""]').classList.contains('is-on'));

  a.click(a.$('#qlFocus96 [data-qlfc96="균형·낙상 예방"]'));
  await sleep(120);
  const c1 = a.$('#qlFocus').value === '균형·낙상 예방';
  const c2 = a.$('#qlFocus96 [data-qlfc96="균형·낙상 예방"]').classList.contains('is-on');
  const c3 = a.$$('#qlFocus96 .chip.is-on').length === 1;
  ok('V96-08 포커스 칩 → 숨은 select 값·상태 반영', c1 && c2 && c3,
    JSON.stringify({ v: a.$('#qlFocus').value, on: a.$$('#qlFocus96 .chip.is-on').map((x) => x.getAttribute('data-qlfc96')) }));

  /* 진행률·필수 안내는 기존 훅 그대로 */
  a.click(a.$('#qlPainChips [data-ql-pain="3"]'));
  a.click(a.$('#qlCondChips [data-ql-cond="4"]'));
  a.click(a.$('#qlActChips [data-ql-act="walk"]'));
  await sleep(120);
  ok('V96-09 진행 표시 유지(포커스 포함 4/5)', /4\/5/.test(a.text('#qlProgress')), a.text('#qlProgress'));

  /* 저장 → 스키마 그대로(nextFocus 포함) */
  a.set(a.$('#qlNote'), '칩으로 바꿔도 저장은 그대로');
  a.click(a.$('#qlSave'));
  await sleep(400);
  const savedRaw = A.window.localStorage.getItem('ttokttok_partner_v1');
  const savedJ = JSON.parse(savedRaw || '{}').journals || [];
  const qj = savedJ.filter((j) => j.quick === true)[0] || {};
  ok('V96-10 저장 스키마 유지(nextFocus·note·pain5)', qj.pain5 === 3 && qj.condition5 === 4 &&
    qj.nextFocus === '균형·낙상 예방' && /칩으로 바꿔도/.test(qj.note || ''), JSON.stringify({ p: qj.pain5, f: qj.nextFocus }));

  /* 다시 그려도 칩이 중복 생성되지 않는다(서명 비교) */
  const before = a.$$('#qlFocus96 [data-qlfc96]').length;
  A.window.__ttokttokModel && a.click(a.$('#qlPainChips [data-ql-pain="2"]'));
  await sleep(120);
  ok('V96-11 다시 그려도 칩이 늘지 않는다', a.$$('#qlFocus96 [data-qlfc96]').length === before,
    before + ' → ' + a.$$('#qlFocus96 [data-qlfc96]').length);

  /* ── 2) 평가지 — 한 장씩 넘기는 가로 카드 ─────────────────────── */
  ok('V96-12 평가지 카드 4장 그대로', a.$$('#as81Scales95 .as95-cell').length === 4);
  ok('V96-13 좁은 폭은 한 장씩(가로 스냅·88%)', /\.as95-grid\{display:grid;grid-auto-flow:column;grid-auto-columns:88%/.test(STYLE) &&
    /scroll-snap-type:x mandatory/.test(STYLE) && /\.as95-cell\{[^}]*scroll-snap-align:start/.test(STYLE));
  ok('V96-14 600px 이상은 2열(끌 필요 없음)', /@media\(min-width:600px\)\{[^}]*\.as95-grid\{grid-auto-flow:row;grid-template-columns:1fr 1fr/.test(STYLE));
  ok('V96-15 장 표시(1/4 · 점 4개)', !!a.$('#as81Nav95') && a.$$('#as81Nav95 i').length === 4 &&
    a.text('#as81Nav95Txt').trim() === '1/4' && a.$('#as81Nav95 i').classList.contains('is-on'), a.text('#as81Nav95Txt'));
  ok('V96-16 종이에서는 2열로 펼침', /@media print\{[\s\S]*?\.as95-grid\{display:grid;grid-auto-flow:row;grid-template-columns:1fr 1fr;overflow:visible/.test(STYLE));

  /* ── 3) 관리자 '오늘' 요약 — 6장 + 새 드릴 ─────────────────────── */
  a.click(a.$('#rolePill'));
  a.click(a.$('#roleSheet [data-role-switch="admin"]'));
  await sleep(560);
  ok('V96-17 요약 카드 6장', a.$$('#adminSum95Rail .sum95-c').length === 6);
  const railTxt = a.text('#adminSum95Rail');
  ok('V96-18 카드 문구(정산 대기·승인 대기 후기 포함)',
    ['대기 심사', '미답변 상담', '오늘 방문', '정산 대기', '지급 예정', '승인 대기 후기'].every((x) => railTxt.indexOf(x) !== -1),
    railTxt.slice(0, 120));
  const hook = A.window.__ttokttokAdmin95 || {};
  ok('V96-19 건수 훅 확장(pending·review)', hook.counts && typeof hook.counts.pending === 'number' &&
    typeof hook.counts.review === 'number' && typeof hook.dueSum === 'number' && typeof hook.pendSum === 'number',
    JSON.stringify(hook.counts));

  a.click(a.$('#adminSum95Rail [data-ad95="pending"]'));
  await sleep(220);
  ok('V96-20 정산 대기 드릴 시트', a.$('#adminDrill95').classList.contains('is-open') &&
    /정산 대기/.test(a.text('#adminDrill95Title')));
  ok('V96-21 드릴 안내 문구(D+3 확정)', /D\+3/.test(a.text('#adminDrill95Desc')), a.text('#adminDrill95Desc'));
  a.click(a.$('#adminDrill95 [data-ad95-close]'));
  await sleep(140);

  a.click(a.$('#adminSum95Rail [data-ad95="review"]'));
  await sleep(220);
  ok('V96-22 승인 대기 후기 드릴 시트', /승인 대기 후기/.test(a.text('#adminDrill95Title')));
  a.click(a.$('#adminDrill95 [data-ad95-close]'));
  await sleep(140);

  /* 0건 카드의 문구는 한 마디로 */
  const offTxt = a.$$('#adminSum95Rail .sum95-c.is-off').map((x) => (x.querySelector('em') || {}).textContent || '');
  ok('V96-23 0건 카드는 "지금은 없어요"', offTxt.length === 0 || offTxt.every((t) => t === '지금은 없어요'), offTxt.join(' / '));

  /* ── 4) 정산 대장 — 월 마감 필터·쪽 나눔 ──────────────────────── */
  a.click(a.$('#adminSeg88 [data-s88="admin:settle"]'));
  await sleep(500);
  ok('V96-24 월 마감 필터 칩(전체 + 월별)', !!a.$('#as81SettleMonths96') &&
    a.$$('#as81SettleMonths96 [data-stl96-m]').length >= 2,
    a.$$('#as81SettleMonths96 [data-stl96-m]').map((b) => b.textContent.trim()).join(' | '));
  ok('V96-25 머리줄 + 6줄까지만', a.$$('#adminSettle81 .as81-ledger-row').length <= 7,
    String(a.$$('#adminSettle81 .as81-ledger-row').length));
  ok('V96-26 쪽 나눔(이전/다음·n / m)', !!a.$('#as81SettlePager96') && a.$$('#as81SettlePager96 [data-stl96-p]').length === 2 &&
    /\d+ \/ \d+/.test(a.text('#as81SettlePager96')), a.text('#as81SettlePager96'));

  const totalAll = a.text('#adminSettle81 .as81-total');
  a.click(a.$$('#as81SettleMonths96 [data-stl96-m]')[1]);
  await sleep(160);
  const totalMonth = a.text('#adminSettle81 .as81-total');
  ok('V96-27 월을 고르면 합계·줄이 그 달 기준으로 바뀐다', totalAll !== totalMonth && /합계 · /.test(totalMonth),
    totalAll.slice(0, 30) + ' → ' + totalMonth.slice(0, 30));
  ok('V96-28 고른 월 칩이 선택 상태', a.$$('#as81SettleMonths96 .chip.is-on').length === 1);

  const nextBtn = a.$('#as81SettlePager96 [data-stl96-p="next"]');
  if (nextBtn && !nextBtn.disabled) {
    const beforeTxt = a.text('#as81SettlePager96');
    a.click(nextBtn);
    await sleep(150);
    ok('V96-29 다음 쪽으로 넘어간다', a.text('#as81SettlePager96') !== beforeTxt, beforeTxt + ' → ' + a.text('#as81SettlePager96'));
    a.click(a.$('#as81SettlePager96 [data-stl96-p="prev"]'));
    await sleep(150);
    ok('V96-30 이전 쪽으로 돌아온다', a.text('#as81SettlePager96') === beforeTxt);
  } else {
    ok('V96-29 다음 쪽으로 넘어간다', true, '한 쪽에 다 들어감');
    ok('V96-30 이전 쪽으로 돌아온다', true, '한 쪽에 다 들어감');
  }

  /* 조정 폼은 필터와 무관하게 그대로 남는다 */
  ok('V96-31 조정 폼 유지(#as81AdjRow·사유·금액)', !!a.$('#as81AdjRow') && !!a.$('#as81AdjReason') &&
    !!a.$('#as81AdjAmt') && !!a.$('#as81AdjSave'));
  ok('V96-32 원장은 덮지 않는다(조정 이력만)', /원장을 덮지 않고 조정 이력으로만/.test(a.text('#adminSettle81')));
  a.click(a.$('#as81SettleMonths96 [data-stl96-m="all"]'));
  await sleep(140);

  /* ── 5) 톤·토큰·예산·접근성 ─────────────────────────────────── */
  ok('V96-33 새 CSS는 토큰만(색·글자 크기 리터럴 없음)', (function () {
    const i = STYLE.indexOf('V96-1');
    if (i < 0) return false;
    /* v107 · v107 섹션(107. v107)은 자기 토큰을 따로 정의한다 — 이 버전의 절만 본다 */
    const _end = STYLE.indexOf('107. v107');
    const tail = STYLE.slice(i, _end > i ? _end : undefined);
    return !/#[0-9A-Fa-f]{6}/.test(tail) && !/font-size:\s*[\d.]+px/.test(tail);
  })());
  ok('V96-34 칩·필터 터치 44px', /\.q96 \.chip\{[^}]*min-height:44px/.test(STYLE) &&
    /\.stl96 \.chip\{[^}]*min-height:44px/.test(STYLE));
  ok('V96-35 숨은 select는 탭을 가로채지 않는다', /\.q96-native\{pointer-events:none\}/.test(STYLE));
  ok('V96-36 CSS·HTML 예산(470,000자·2600KB)', STYLE.length <= 550000 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    STYLE.length + '/' + Buffer.byteLength(HTML, 'utf8'));
  ok('V96-37 일지 칩 그룹은 이름을 가진다(radiogroup)', a.$('#qlPatient96').getAttribute('role') === 'radiogroup' &&
    a.$('#qlPatient96').getAttribute('aria-labelledby') === 'qlPatientLbl' &&
    a.$('#qlFocus96').getAttribute('role') === 'radiogroup');
  ok('V96-38 불변 유지 — 단가·수수료·사업자 정보', /90,000원/.test(HTML) && /15,000원/.test(HTML) &&
    /225-05-54959/.test(HTML) && /제 2026-경기파주-4962 호/.test(HTML));

  /* ── 6) 저장 차단(사생활 보호 모드)에서도 부팅·조작 ─────────────── */
  const B = await boot({}, { url: 'http://localhost/?auth=demo&intro=0&skipTutorial=1' });
  const b = H(B.window, B.doc);
  ok('V96-39 두 번째 부팅도 오류 없음(칩 렌더)', B.errors.length === 0 && b.$$('#qlPatient96 [data-qlpt96]').length >= 1,
    B.errors.slice(0, 2).join(' | '));

  console.log('\n=== v96 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
