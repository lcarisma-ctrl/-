/* 똑똑쌤 v97 — 쏘카식 마이페이지 · 홈 안심 레일 · 10회권 구매(45,000P) · 선생님 찾기 랭킹 ·
   1:1 대화방(담당 선생님/고객) · 전 화면 공통 토큰
   실행: cd tests && node app.v97.test.js */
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
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      /* v147 · v97 은 10회권 로컬 즉시 적립(테스트 계약) 스위트 — test 모드 주입으로 유지한다. */
      try {
        Object.defineProperty(window, '__ttokttokPay141', {
          configurable: true,
          get() { return undefined; },
          set(v) { try { if (v && v.config) v.config.mode = 'test'; } catch (e) {} Object.defineProperty(window, '__ttokttokPay141', { value: v, writable: true, configurable: true }); }
        });
      } catch (e) {}
    },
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
  await sleep(320);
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
  ok('V97-01 meta v97', /<meta name="app-version" content="v148">/.test(HTML));

  const A = await boot();
  const a = H(A.window, A.doc);
  ok('V97-02 부팅 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  ok('V97-03 검사 훅 노출', !!(A.window.__ttokttokV97 && typeof A.window.__ttokttokV97.buy === 'function'));

  /* ── 1) 홈 상단 안심·회차권 레일 ─────────────────────────────── */
  const cards = a.$$('#hs97Track .hs97-card');
  ok('V97-04 홈 맨 위 카드 3장', cards.length === 3, String(cards.length));
  ok('V97-05 점 인디케이터 3개 + 첫 장 선택', a.$$('#hs97Dots [data-hs97-dot]').length === 3 &&
    a.$('#hs97Dots .hs97-dot').classList.contains('is-on'));
  const railText = a.text('#hs97Track');
  ok('V97-06 카드 내용 — 안심·면허 확인·보유 회차권', /안심하고 받으세요/.test(railText) &&
    /면허 확인/.test(railText) && /보유 회차권/.test(railText) && /회 남음/.test(railText), railText.replace(/\s+/g, ' ').slice(0, 90));
  ok('V97-07 카드에 아이콘 + 한 줄 설명', cards[0].querySelector('.hs97-ico svg') &&
    (cards[0].querySelector('.hs97-d') || {}).textContent.length > 5);
  ok('V97-08 자동 넘김 없음(타이머 없음)', !/data-autoplay|setInterval/.test(HTML.slice(HTML.indexOf('hs97Track') - 400, HTML.indexOf('hs97Track') + 400)));
  a.click(a.$('#hs97Dots [data-hs97-dot="2"]'));
  await sleep(60);
  ok('V97-09 점을 누르면 그 장으로 이동', a.$$('#hs97Dots .hs97-dot')[2].classList.contains('is-on') &&
    !a.$$('#hs97Dots .hs97-dot')[0].classList.contains('is-on'));
  /* v99 · 배너 아래 큰 버튼 하나 + 보조 카드 두 장(방문 재활 예약하기 / 선생님 찾기 · 내 예약·10회권) */
  /* v101 · 찾기는 하단 탭으로 옮겨 홈 바로가기는 한 장만 */
  ok('V97-10 카드 아래에 예약 CTA와 보조 카드 한 장', !!a.$('#homeSimple81 .hs97-cta') &&
    /방문 재활 예약하기/.test(a.text('#homeSimple81 .hs97-cta')) &&
    a.$$('#homeSimple81 .h81-quick .h81-q').length === 1 &&
    a.$('#homeSimple81 .hs97-cta').compareDocumentPosition(a.$('#homeSimple81 .h81-quick')) & 4 /* cta precedes quick */);

  /* ── 2) 10회권 상품 · 구매 ────────────────────────────────── */
  ok('V97-11 상품 페이지에 10회권 900,000원 · 45,000P', /10회권/.test(a.text('#p97Pass')) &&
    /900,000원/.test(a.text('#p97Pass')) && /45,000P/.test(a.text('#p97Pass')));
  ok('V97-12 회당 90,000원 정가 · 할인 없음 표기', /회당 금액/.test(a.text('#p97Pass')) && /90,000원/.test(a.text('#p97Pass')) &&
    /할인 없음/.test(a.text('#p97Pass')));
  /* v99 · 홈의 큰 구매 버튼은 없앴다 — 회차권 카드·마이페이지·상품 페이지에서 산다 */
  ok('V97-13 10회권은 상품 페이지에서 산다(홈 큰 버튼 없음)', !a.$('#hs97Buy') && !!a.$('#p97Buy') && !!a.$('#p97BuyBottom'));
  a.click(a.$('#p97Buy'));
  await sleep(80);
  ok('V97-14 구매 시트가 열리고 토스 심사 중 안내', a.$('#pass97Sheet').classList.contains('is-open') &&
    /토스페이먼츠 심사/.test(a.text('#pass97Body')), a.text('#pass97Body').slice(0, 60));
  ok('V97-15 계좌이체·상담 후 결제 두 갈래', a.$$('#pass97Body [data-ps97-method]').length === 2);
  a.click(a.$('#pass97Body [data-ps97-method="consult"]'));
  await sleep(40);
  ok('V97-16 결제 방법 선택이 바뀐다', a.$('#pass97Body [data-ps97-method="consult"]').classList.contains('is-on'));
  const before = a.text('#mpPassLeft');
  a.click(a.$('#ps97Buy'));
  await sleep(160);
  ok('V97-17 구매 완료 문구 + 45,000P', !!a.$('.ps97-done') && /45,000P/.test(a.text('.ps97-done')));
  ok('V97-18 마이페이지 회차권 5→15회', Number(a.text('#mpPassLeft')) === Number(before) + 10, before + '→' + a.text('#mpPassLeft'));
  ok('V97-19 마이페이지 적립 포인트 45,000P', a.text('#mpPoint97v') === '45,000', a.text('#mpPoint97v'));
  const saved = JSON.parse(A.window.localStorage.getItem('ttokttok_account_v3') || '{}');
  const p10 = (saved.passes || []).filter((p) => p.passId === 'p10')[0];
  ok('V97-20 회차권 레코드(10회·잔여 10·90일)', !!p10 && p10.total === 10 && p10.remaining === 10 && !!p10.expire);
  ok('V97-21 영수증 900,000원', (saved.receipts || [])[0].amount === 900000 && /10회권/.test(saved.receipts[0].item));
  const pts = JSON.parse(A.window.localStorage.getItem('ttokttok_points97_v1') || '{}');
  ok('V97-22 포인트 원장에 적립 1건', pts.balance === 45000 && (pts.ledger || [])[0].points === 45000);
  a.click(a.$('#ps97GoMypage'));
  await sleep(120);
  ok('V97-23 완료 후 마이페이지로 이동', a.$('#screen-mypage').classList.contains('is-active'));

  const B = await boot(Object.assign({}, (function () {
    const seed = {};
    ['ttokttok_account_v3', 'ttokttok_points97_v1'].forEach((k) => { seed[k] = A.window.localStorage.getItem(k); });
    return seed;
  })()));
  const b = H(B.window, B.doc);
  ok('V97-24 새로 열어도 회차권·포인트 유지', b.text('#mpPassLeft') === '15' && b.text('#mpPoint97v') === '45,000',
    b.text('#mpPassLeft') + '/' + b.text('#mpPoint97v'));

  /* ── 3) 마이페이지 위계 ────────────────────────────────────── */
  ok('V97-25 헤더 아이콘 3개(프로필·알림·설정) 한 줄', a.$$('#screen-mypage .mp97-icons > button').length === 3 &&
    !!a.$('#mpProfile97') && !!a.$('#mpBell97') && !!a.$('#mpSettings'));
  ok('V97-26 2열 요약(회차권·포인트)', a.$$('#screen-mypage .mp97-sum .mp97-cell').length === 2 &&
    /보유 회차권/.test(a.text('#mpPassLink')) && /적립 포인트/.test(a.text('#mpPoint97')));
  ok('V97-27 이용내역 한 줄 바', !!a.$('#mpBookLink') && /이용내역/.test(a.text('#mpBookLink')) && /회/.test(a.text('#mpBookLink')));
  ok('V97-28 내 장소·주소 관리 카드', !!a.$('#mpRegionRow') && /주소 관리/.test(a.text('#mpRegionRow')));
  ok('V97-29 하단 공지사항·이용 가이드·자주 묻는 질문·약관 한 줄(v147)', !!a.$('#mp97Notice') && !a.$('#mp97Cs') && !!a.$('#mpGuideLink') &&
    !!a.$('#mpFaqRow') && !!a.$('#mp97Terms') && a.$('.mp100-links').querySelectorAll('span[aria-hidden]').length === 3);
  A.window.__ttokNav.go('mypage');
  await sleep(160);
  /* v101 · 구역 탭을 없애고 고객센터는 별도 화면(#screen-cs101)으로 옮겼다 */
  ok('V97-30 내 정보에는 구역 탭이 없다(고객센터는 별도 화면)', !a.$('#mypageSeg88') && !!a.$('#screen-cs101'));
  a.click(a.$('#mpCsRow101'));
  await sleep(120);
  ok('V97-31 고객센터 화면에서 상담 카드가 보인다', a.$('#screen-cs101').classList.contains('is-active') &&
    !!a.$('#screen-cs101 #mpInquiry'));
  a.click(a.$('#csBack101'));
  await sleep(80);

  /* ── 4) 선생님 찾기 — 랭킹·조건·카드 예약 ─────────────────── */
  A.window.__ttokNav.go('teachers');
  await sleep(560);
  const picks = a.$$('#teacherPick88Track .pick88-card');
  ok('V97-32 추천 선생님 가로 랭킹 3명 이상', picks.length >= 3, String(picks.length));
  ok('V97-33 1·2·3위 배지', a.$$('#teacherPick88Track .pk97-rank').length === 3 &&
    /1위/.test(a.text('#teacherPick88Track .pk97-rank')) && /3위/.test(a.text(a.$$('#teacherPick88Track .pk97-rank')[2])));
  /* v99 · 조건이 없으면 줄을 비운다 — 첫 화면에는 검색·칩·카드만 */
  ok('V97-34 조건 줄은 조건이 있을 때만', !!a.$('#cond97') && a.text('#cond97').trim() === '');
  a.click(a.$('#teacherFilters [data-cat="stroke"]'));
  await sleep(140);
  ok('V97-34b 분야를 고르면 조건 줄에 보인다', /뇌졸중/.test(a.text('#cond97')));
  a.click(a.$('#teacherFilters [data-cat="all"]'));
  await sleep(120);
  const tcard = a.$('#teacherList .teacher');
  ok('V97-35 카드 왼쪽 큰 사진 + PT/OT 자격 배지', !!tcard.querySelector('.t97-avwrap .t97-lic') &&
    /^(PT|OT|RN)$/.test(a.text(tcard.querySelector('.t97-lic'))), a.text(tcard.querySelector('.t97-lic')));
  ok('V97-36 카드 안 바로 예약 버튼', a.$$('#teacherList [data-tbook97]').length >= 1);
  const firstTid = tcard.getAttribute('data-teacher');
  a.click(a.$('#teacherList [data-tbook97]'));
  await sleep(200);
  ok('V97-37 예약 버튼 → 예약 화면(선생님 채워짐)', a.$('#screen-booking').classList.contains('is-active') &&
    !a.$('#bookingWizard').hidden, a.$('#screen-booking').className);

  /* ── 5) 1:1 대화방 ───────────────────────────────────────── */
  A.window.__ttokNav.go('chat');
  await sleep(200);
  const rows = a.$$('#chat97People .ch97-row');
  ok('V97-38 채팅 탭에 내 담당 선생님 목록', rows.length >= 1 && /선생님/.test(a.text('#chat97People')), String(rows.length));
  ok('V97-39 목록에 마지막 방문·최근 메시지', /방문/.test(a.text(rows[0])) || !!rows[0].querySelector('.ch97-b small'));
  a.click(rows[0]);
  await sleep(160);
  ok('V97-40 담당 선생님을 누르면 1:1 대화방', a.$('#chatSheet').classList.contains('is-open') && !!a.$('#chatInput'));
  ok('V97-41 대화방에 예약 카드·안내 카드 첨부', a.$$('#chat97Attach [data-chat-attach]').length === 2);
  const msgCount = a.$$('#chatLog .bubble').length;
  a.click(a.$('#chat97Attach [data-chat-attach="booking"]'));
  await sleep(120);
  ok('V97-42 예약 카드를 보내면 대화에 남는다', a.$$('#chatLog .bubble').length > msgCount &&
    /예약 카드/.test(a.text('#chatLog')));
  const input = a.$('#chatInput');
  input.value = '다음 방문 때 계단 연습도 해 주세요.';
  a.$('#chatForm').dispatchEvent(new A.window.Event('submit', { bubbles: true, cancelable: true }));
  await sleep(140);
  ok('V97-43 메시지 전송·저장', /계단 연습/.test(a.text('#chatLog')) &&
    /계단 연습/.test(A.window.localStorage.getItem('ttokttok_chat_v1') || ''));
  a.click(a.$('[data-chat-close]'));
  await sleep(80);

  /* 선생님 모드 — 담당 고객 목록 */
  const C = await boot({ ttokttok_signup_v1: JSON.stringify({ phone: '01012345678', role: 'therapist', at: '2026-11-30T00:00:00Z', name: '박서준', terms: true }) });
  const c = H(C.window, C.doc);
  try { C.window.__ttokNav.go('chat'); } catch (e) {}
  await sleep(400);
  const chk = c.$$('#chat97People .ch97-row');
  ok('V97-44 선생님 모드에서는 담당 고객 목록', chk.length >= 1 && /고객/.test(c.text('#chat97People')), String(chk.length));
  ok('V97-45 고객를 누르면 고객별 1:1 대화방', !!chk[0] && chk[0].getAttribute('data-chat-as') === 'teacher');
  C.window.__ttokNav.go('tp-mypage');
  await sleep(320);
  ok('V97-46 선생님 마이페이지도 같은 위계(2열 요약)', c.$$('#tpHead97 .mp97-cell').length === 2 &&
    c.$$('#tpHead97 .mp97-icons > button').length === 3);
  ok('V97-47 선생님 마이페이지 하단 링크', c.$$('#screen-tp-mypage .mp97-links button').length >= 3);

  /* ── 6) 공통 토큰·불변 ───────────────────────────────────── */
  const v97css = STYLE.slice(STYLE.indexOf('v97 · 쏘카식'), STYLE.indexOf('107. v107') > 0 ? STYLE.indexOf('107. v107') : undefined);
  ok('V97-48 v97 CSS는 토큰만(색·글자 리터럴 없음)', v97css.length > 1000 &&
    !/#[0-9A-Fa-f]{6}/.test(v97css) && !/font-size:\s*[\d.]+px/.test(v97css));
  ok('V97-49 CSS·HTML 예산', STYLE.length <= 557500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    STYLE.length + '/' + Buffer.byteLength(HTML, 'utf8'));
  ok('V97-50 불변 — 90,000/70,000·사업자 정보', /90,000/.test(HTML) && /70,000/.test(HTML) &&
    /225-05-54959/.test(HTML) && /제 2026-경기파주-4962 호/.test(HTML) && /15,000/.test(HTML));
  ok('V97-51 수케어 표기 0건', (HTML.match(/수케어/g) || []).length === 0);
  ok('V97-52 실결제·실발송 없음', !/실제로 결제되었습니다|발송했습니다/.test(HTML));

  /* Escape로 구매 시트 닫기 */
  const D = await boot();
  const d = H(D.window, D.doc);
  d.click(d.$('#p97Buy'));
  await sleep(80);
  const opened = d.$('#pass97Sheet').classList.contains('is-open');
  D.doc.dispatchEvent(new D.window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  await sleep(80);
  ok('V97-53 구매 시트는 Escape로 닫힌다', opened && !d.$('#pass97Sheet').classList.contains('is-open'));

  console.log('\n=== v97 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); }
  process.exit(fails.length ? 1 : 0);
})();
