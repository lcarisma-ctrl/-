/* 똑똑쌤 v105 — 관리자 5탭(오늘·배정·상담·정산·더보기) · 얕은 카드→상세 · 문자(SMS) 실서비스 1단계
   실행: cd tests && node app.v105.test.js */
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

async function boot(opts) {
  const o = opts || {};
  const dom = new JSDOM(HTML, {
    beforeParse(window) { window.__TT_DEVTOOLS__ = true; },
    runScripts: 'dangerously', pretendToBeVisual: true,
    url: o.url || 'http://localhost/?auth=demo&intro=0&skipTutorial=1'
  });
  const errors = [];
  dom.window.addEventListener('error', (e) => errors.push(String(e.message || e)));
  await new Promise((res) => {
    const t0 = Date.now();
    (function wait() {
      if (dom.window.__ttokttokBooted || Date.now() - t0 > 9000) return res();
      setTimeout(wait, 40);
    })();
  });
  await sleep(320);
  return { window: dom.window, doc: dom.window.document, errors };
}
function H(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (!el) throw new Error('click target missing'); el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, text };
}

(async () => {
  ok('V104-01 meta v110', /<meta name="app-version" content="v157">/.test(HTML));

  /* ── 1) 관리자 하단 5탭 — 이름·순서·캡슐 탭바 ─────────────── */
  const nav = HTML.slice(HTML.indexOf('id="adminSeg88"') - 300, HTML.indexOf('id="adminSeg88"') + 2600);
  ok('V104-02 관리자 하단 5탭(오늘·배정·상담·정산·더보기)',
    /nav class="tabbar[^"]*a104-nav" id="adminSeg88"/.test(nav) &&
    ['today', 'sched', 'cs', 'settle', 'tools'].every((k) => new RegExp('data-s88="admin:' + k + '"').test(nav)) &&
    /오늘/.test(nav) && /배정/.test(nav) && /상담/.test(nav) && /정산/.test(nav) && /더보기/.test(nav));
  ok('V104-03 탭은 화면 안에 있고 data-s88host를 유지한다(배지·기억·테스트 훅 호환)',
    nav.indexOf('data-s88host="admin"') !== -1 && nav.indexOf('data-mode="admin"') !== -1);
  ok('V104-04 5탭은 관리자 모드에서만 보인다', /body\.mode-admin nav\.tabbar\.a104-nav\{display:grid\}/.test(STYLE) &&
    /nav\.tabbar\.a104-nav\{display:none\}/.test(STYLE));
  ok('V104-05 캡슐 탭바 규격(높이 62px·흰 면·그림자) 그대로 쓴다',
    /\.tabbar\{[\s\S]*?height:62px/.test(STYLE) && /a104-nav/.test(STYLE));

  /* ── 2) 첫 화면 = KPI 1줄 + 카드 3장 ─────────────────────── */
  ok('V104-06 첫 화면 그릇(#a104First)과 상세 화면(#admDetail104)',
    /id="a104First"/.test(HTML) && /id="admDetail104"/.test(HTML) && /data-adm104-close/.test(HTML));
  ok('V104-07 상단 처리 KPI 칩은 카드가 대신한다(화면에서만 감춤)',
    /#screen-admin #adminStats\{display:none\}/.test(STYLE) && /id="adminStats"/.test(HTML));
  ok('V104-08 상세가 열리면 요약은 숨고 상세만 남는다',
    /#screen-admin\.adm104-open \.a104-first/.test(STYLE) && /#screen-admin\.adm104-open \.a104-detail\{display:block\}/.test(STYLE));
  ok('V104-09 카드 한 장은 제목·설명·건수·화살표를 가진다',
    /a104-card-ico/.test(STYLE) && /a104-card-t/.test(STYLE) && /a104-card-n/.test(STYLE));
  ok('V104-10 1280px은 카드 2열 그리드', /@media\(min-width:900px\)\{[\s\S]*?\.a104-cards\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)\}/.test(STYLE));
  ok('V104-11 생략 구역은 a104-hide로 접힌다(겹침·이중 노출 0)', /\.a104-hide\{display:none!important\}/.test(STYLE));

  const A = await boot();
  const a = H(A.window, A.doc);
  a.click(a.$('[data-login="admin"]'));
  await sleep(260);
  ok('V104-12 관리자 화면 진입·탭 첫 화면 렌더', a.$('#screen-admin').classList.contains('is-active') &&
    a.$$('#a104First .a104-card').length === 3 && /오늘 방문/.test(a.text('#a104First')));
  ok('V104-13 KPI 1줄(탭마다 다른 수치)', !!a.$('#a104Kpi') && /처리할 일/.test(a.text('#a104Kpi')));
  const api = A.window.__ttokttokAdm104Api;
  ok('V104-14 관리자 5탭 API 노출', !!api && typeof api.open === 'function' && typeof api.close === 'function');

  api.tab('sched');
  await sleep(120);
  ok('V104-15 배정 탭 카드 = 심사·배정·콜백', /심사 대기/.test(a.text('#a104First')) &&
    /배정 대기/.test(a.text('#a104First')) && /전화 예약 콜백/.test(a.text('#a104First')));

  /* 카드 → 상세: 고른 구역만 남고 나머지는 접힌다 */
  const r = api.open('verify');
  await sleep(150);
  ok('V104-16 카드 → 상세 열림', r && r.ok === true && a.$('#screen-admin').classList.contains('adm104-open'));
  ok('V104-17 상세 제목·구역 표시', /심사 대기/.test(a.text('#admDetail104Title')) && /배정/.test(a.text('#admDetail104Kind')));
  ok('V104-18 고른 구역만 보이고 다른 구역은 숨김', !a.$('#adminVerifySec').classList.contains('a104-hide') &&
    a.$('#adminOpsSec').classList.contains('a104-hide') && a.$('#adminCs87').classList.contains('a104-hide'));
  api.close();
  await sleep(120);
  ok('V104-19 상세 닫으면 요약으로 복귀·원래 탭 유지', !a.$('#screen-admin').classList.contains('adm104-open') &&
    a.$('#adminSeg88').getAttribute('data-s88-tab') === 'sched' &&
    a.$$('#a104First .a104-card').length === 3);

  /* ── 3) 문자(SMS) 1단계 — 실발송 금지 게이트 ───────────────── */
  const sms = A.window.__ttokttokSms104;
  ok('V104-20 문자 엔진 노출·9+ 문구 종', !!sms && Object.keys(sms.templates).length >= 9,
    sms && Object.keys(sms.templates).length);
  ok('V104-21 기본은 시연·점검 모드(live 아님)', sms.mode() !== 'live', sms.mode());
  const before = typeof A.window.fetch === 'function';
  let calls = 0;
  const of = A.window.fetch;
  A.window.fetch = function () { calls++; return Promise.resolve({ ok: true, json: () => Promise.resolve({ ok: true }) }); };
  const ev = sms.event('book.confirmed', { to: '010-1234-5678', date: '12.20 (토)', time: '10:30', teacher: '이하늘' });
  const st = sms.state();
  A.window.fetch = of;
  ok('V104-22 시연·점검 모드에서 전송 호출 0', calls === 0, calls);
  ok('V104-23 큐에는 blocked로 남고 번호는 가린다', ev && st.log[0] && st.log[0].status === 'blocked' &&
    /\*\*\*\*/.test(String(st.log[0].to)), st.log[0]);
  ok('V104-24 live는 코드·저장값으로 켜지지 않는다(운영 전환은 대표님 확인)', /__TTSMS_LIVE === true/.test(HTML) &&
    !/__TTSMS_LIVE\s*=\s*true/.test(HTML));
  ok('V104-25 문자 키·비밀값은 앱에 없다(서버에만)',
    !/NCS[A-Z0-9]{10,}/.test(HTML.replace(/data:image\/[a-z]+;base64,[^"')\s]+/g, '')) &&
    !/api[_-]?(key|secret)\s*[:=]\s*['"][A-Za-z0-9]{16,}/i.test(HTML));
  const ping1 = sms.chatPing({ thread: 't1', to: '010-1111-2222', from: '이하늘 선생님' });
  const ping2 = sms.chatPing({ thread: 't1', to: '010-1111-2222', from: '이하늘 선생님' });
  ok('V104-26 채팅 알림은 5~10분 쿨다운으로 묶인다', ping1 && ping1.bundled === false && ping2 && ping2.bundled === true &&
    ping2.pending === 1, JSON.stringify([ping1, ping2]));
  ok('V104-27 예약 접수·배정·확정·변경·취소·관리자 알림 문구가 있다',
    ['book.received', 'book.assigned', 'book.confirmed', 'book.changed', 'book.canceled', 'admin.new', 'admin.teacher', 'admin.cancel']
      .every((k) => !!sms.templates[k]));
  ok('V104-28 관리자 즉시 알림 번호는 대표님 번호로만', sms.adminPhone === '010-9218-8577');
  ok('V104-29 관리자 화면에 문자 상태·문구·기록 UI', /id="sms104State"/.test(HTML) && /id="sms104Templates"/.test(HTML) &&
    /id="sms104Log"/.test(HTML) && /id="sms104Health"/.test(HTML));
  api.tab('tools');
  await sleep(120);
  api.open('talk-alert');
  await sleep(150);
  ok('V104-30 더보기 → 문자 알림 상세(발송 안 함 고지)', /문자 알림/.test(a.text('#admDetail104Title')) &&
    /실제 발송 안 함|시연 모드|점검 모드/.test(a.text('#adminSms104')) &&
    !a.$('#adminSms104').classList.contains('a104-hide'));

  ok('V104-31 콘솔 오류 0', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));

  console.log('\nRESULT: %d passed, %d failed', pass, fails.length);
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(2); });
