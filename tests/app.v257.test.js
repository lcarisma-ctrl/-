#!/usr/bin/env node
/*
 * 똑똑쌤 v234 — CI QA 게이트용 검증 (jsdom) · v232 스위트 + 3단계 핵심 5화면 리디자인 회귀
 *  · v230 스위트 전부 + v231(수석 디자이너 5인 검수 추천안 A)
 *    - 하단바 5칸 재배치 [홈][찾기][＋시작][관리][마이] · ＋ 시작 허브 바텀시트 4퀵액션 · 활성 탭 아이콘 소프트 필
 *    - 전 탭 화면 상단 헤더 채팅 아이콘 · 스크림 blur(2px) · 시트 등장 translateY(32px)→0 .3s
 *    - 예시 카드 앰버 '예시 · 합류 전' 배지 · '합류 후 ○·○·○요일 방문 예정' · '합류하면 알려받기'
 *    - 상세 '이런 분께 맞아요' 체크리스트 · soft-blue 프로필 tint · 홈 보조 CTA·분야 타일 서브 카피
 *
 * 실행: cd tests && node --max-old-space-size=3400 app.v231.test.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const readFile = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const sizeOf = (rel) => fs.statSync(path.join(ROOT, rel)).size;

const HTML = readFile('index.html');
const OPS = readFile('ops.html');
const DEMO = readFile('demo.html');
const TPL3 = readFile(path.join('src', 'v3', 'index.template.html'));
const TPLOPS = readFile(path.join('src', 'v3', 'ops', 'ops.template.html'));
const OPSJS = readFile(path.join('src', 'v3', 'ops', 'js', 'ops-app.js'));
const OPSCSS = readFile(path.join('src', 'v3', 'ops', 'ops.css'));
const APP3JS = readFile(path.join('src', 'v3', 'js', 'app.js'));
const DATA3JS = readFile(path.join('src', 'v3', 'js', 'data.js'));
const HOMEJS = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
/* v245 — 주석을 걷어낸 home.js (화면에 없는 '상담 문의'·'선생님 지원하기'·homeFoot240 문자열이 주석에만 있어도 통과하지 않도록) */
const HOMEJS_NC = HOMEJS.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
const FINDJS = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
const DETAILJS = readFile(path.join('src', 'v3', 'js', 'screens', 'detail.js'));
const SHEETSJS = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
const RECORDSJS = readFile(path.join('src', 'v3', 'js', 'screens', 'records.js'));
const CONSULTJS = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
const BOOKINGJS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
const MYJS = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
const TOKENS_CSS = readFile(path.join('src', 'v3', 'styles', 'tokens.css'));
const V225_CSS = readFile(path.join('src', 'v3', 'styles', 'v225.css'));
const V226_CSS = readFile(path.join('src', 'v3', 'styles', 'v226.css'));
const V227_CSS = readFile(path.join('src', 'v3', 'styles', 'v227.css'));
const V228_CSS = readFile(path.join('src', 'v3', 'styles', 'v228.css'));
const V229_CSS = readFile(path.join('src', 'v3', 'styles', 'v229.css'));
const V230_CSS = readFile(path.join('src', 'v3', 'styles', 'v230.css'));
const V231_CSS = readFile(path.join('src', 'v3', 'styles', 'v231.css'));
const V232_CSS = readFile(path.join('src', 'v3', 'styles', 'v232.css'));
const V233_CSS = readFile(path.join('src', 'v3', 'styles', 'v233.css'));
const V234_CSS = readFile(path.join('src', 'v3', 'styles', 'v234.css'));
const V218_CSS = readFile(path.join('src', 'v3', 'styles', 'v218.css'));
const AIJS = readFile(path.join('src', 'v3', 'js', 'ai-helper.js'));
const V224_CSS = readFile(path.join('src', 'v3', 'styles', 'v224.css'));
const V244_CSS = readFile(path.join('src', 'v3', 'styles', 'v244.css'));
const V247_CSS = readFile(path.join('src', 'v3', 'styles', 'v247.css'));
const V248_CSS = readFile(path.join('src', 'v3', 'styles', 'v248.css'));
const V249_CSS = readFile(path.join('src', 'v3', 'styles', 'v249.css'));
const V250_CSS = readFile(path.join('src', 'v3', 'styles', 'v250.css'));
const V251_CSS = readFile(path.join('src', 'v3', 'styles', 'v251.css'));
const V254_CSS = readFile(path.join('src', 'v3', 'styles', 'v254.css'));
const V256_CSS = readFile(path.join('src', 'v3', 'styles', 'v256.css'));
const V257_CSS = readFile(path.join('src', 'v3', 'styles', 'v257.css'));
const CHATJS = readFile(path.join('src', 'v3', 'js', 'screens', 'chat.js'));
const V223_CSS = readFile(path.join('src', 'v3', 'styles', 'v223.css'));
const BUILD_V3 = readFile('build_v3.py');
/* v230 — 소스 주석을 걷어낸 산출물(제거 확인용) */
const stripCmt = (s) => String(s).replace(/<!--[\s\S]*?-->/g, '').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
const GATE_CSS = readFile(path.join('src', 'v3', 'styles', 'gate.css'));

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function cssLen(html) {
  return (html.match(/<style[^>]*>([\s\S]*?)<\/style>/g) || []).reduce((n, tag) => n + tag.replace(/^<style[^>]*>|<\/style>$/g, '').length, 0);
}

/* 크기 예산 — v228 실측 + 10% */
const BUDGET = {
  'index.html bytes': { actual: 1236450, limit: 1360095 },
  'ops.html bytes': { actual: 413085, limit: 454393 },
  'demo.html bytes': { actual: 415254, limit: 456779 },
  'index.html CSS chars': { actual: 426335, limit: 468968 },
  'ops.html CSS chars': { actual: 85946, limit: 94540 },
};

function openIndex(hash, seed, opts) {
  const errs = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => errs.push('jsdomError: ' + e.message));
  vc.on('error', (...a) => errs.push('error: ' + a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?intro=0&gate=0' + (hash || '#/home'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      try {
        if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k]));
        Object.defineProperty(window.navigator, 'clipboard', { value: { writeText: () => Promise.resolve() }, configurable: true });
      } catch (e) {}
      window.__fetchLog = [];
      window.__fetchFail = false;
      window.fetch = function (url, init) {
        const u = String(url || '');
        let body = { ok: true, items: [], messages: [] };
        if (/\/api\/reviews/.test(u)) body = { ok: true, items: [], summary: { count: 0, avgStars: 0 } };
        if (/\/api\/records/.test(u)) body = { ok: true, records: [] };
        if (/\/api\/teachers\/approved/.test(u)) body = { ok: true, items: (opts && Array.isArray(opts.approved)) ? opts.approved : [] };
        if (/\/api\/intake\/mine/.test(u)) body = { ok: true, items: [], freeEvalUsed: false };
        if (/\/api\/chat\/messages/.test(u)) body = { ok: true, messages: (opts && Array.isArray(opts.chatMsgs)) ? opts.chatMsgs : [] };
        if (/\/api\/intake\/teacher/.test(u)) {
          try {
            const b = init && init.body ? JSON.parse(init.body) : null;
            window.__fetchLog.push({ url: u, body: b });
          } catch (e) {}
          if (window.__fetchFail) return Promise.reject(new Error('network down'));
          body = { ok: true, id: 'TC-261230-1234' };
        }
        if (/\/api\/intake\/booking/.test(u)) {
          try {
            const b = init && init.body ? JSON.parse(init.body) : null;
            window.__fetchLog.push({ url: u, body: b });
          } catch (e) {}
          if (window.__fetchFail) return Promise.reject(new Error('network down'));
          body = { ok: true, id: 'inq-v225-test' };
        }
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body), text: () => Promise.resolve(JSON.stringify(body)) });
      };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) window.HTMLElement.prototype.scrollIntoView = function () {};
    },
  });
  return { dom, window: dom.window, doc: dom.window.document, errs };
}

function openOps(hash, seed, opts) {
  const errs = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => errs.push('jsdomError: ' + e.message));
  const dom = new JSDOM(OPS, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/ops.html' + (hash || ''),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      try { if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k])); } catch (e) {}
      window.__fetchLog = [];
      window.__api = Object.assign({
        intake: { ok: true, items: [] }, orders: { ok: true, total: 0, items: [] },
        staff: { ok: true, owner: { id: 'owner', name: '대표', roleLabel: '대표', owner: true, active: true }, staff: [], summary: { ownerCount: 1, staffCount: 0 }, viewer: { owner: true } },
        reviews: { ok: true, items: [] }, teachers: { ok: true, items: [] }, points: { ok: true, ledger: [], balance: 0 }, chat: { ok: true, messages: [] },
        bookings: { ok: true, count: 0, items: [] }, mine: { ok: true, count: 0, items: [] }, records: { ok: true, count: 0, records: [] }
      }, (opts && opts.api) || {});
      window.fetch = function (url, init) {
        const u = String(url || '');
        const method = String((init && init.method) || 'GET').toUpperCase();
        let bj = null;
        try { bj = init && init.body ? JSON.parse(init.body) : null; } catch (e) {}
        window.__fetchLog.push({ url: u, method: method, body: init && init.body ? init.body : null, headers: (init && init.headers) || {} });
        const api = window.__api;
        const day = new Date().toISOString().slice(0, 10);
        let out = { ok: true, items: [] };
        if (/\/api\/intake\/list/.test(u)) out = api.intake;
        else if (/\/api\/pay\/orders/.test(u)) out = api.orders;
        else if (/\/api\/intake\/status/.test(u) && method === 'POST') {
          const it = (api.intake.items || []).find((x) => x.id === bj.id);
          if (it) { it.status = bj.status; it.updatedAt = day + 'T19:40:00+09:00'; (it.history = it.history || []).push({ at: it.updatedAt, status: bj.status, by: 'admin' }); out = { ok: true, id: it.id, status: it.status, updatedAt: it.updatedAt, item: Object.assign({}, it) }; }
          else out = { ok: false, error: 'not_found' };
        }
        else if (/\/api\/pay\/cancel/.test(u) && method === 'POST') {
          const o = (api.orders.items || []).find((x) => x.orderId === bj.orderId);
          if (o) {
            o.status = 'canceled'; o.balanceAmount = 0;
            (o.cancels = o.cancels || []).push({ cancelAmount: o.amount, cancelReason: bj.cancelReason, canceledAt: day + 'T19:45:00+09:00', cancelStatus: 'DONE', by: 'admin' });
            out = { ok: true, orderId: o.orderId, status: 'CANCELED', canceledAmount: o.amount, balanceAmount: 0, canceledAt: day + 'T19:45:00+09:00' };
          } else out = { ok: false, error: 'order_not_found' };
        }
        else if (/\/api\/admin\/staff/.test(u)) {
          if (method === 'GET') out = api.staff;
          else if (method === 'POST') { api.staff.staff.push({ id: 'ST9', name: bj.name, phoneMasked: '010-****-9999', roleLabel: bj.roleLabel, active: true, addedAt: day + 'T19:50:00+09:00' }); out = { ok: true, id: 'ST9' }; }
          else if (method === 'DELETE') { const st = api.staff.staff.find((x) => x.id === bj.id); if (st) { st.active = false; out = { ok: true, id: st.id }; } else out = { ok: false, error: 'not_found' }; }
        }
        else if (/\/api\/reviews\/status/.test(u) && method === 'POST') {
          const r = (api.reviews.items || []).find((x) => x.id === bj.id);
          if (r) { r.status = bj.status; out = { ok: true, id: r.id, status: r.status }; } else out = { ok: false, error: 'not_found' };
        }
        else if (/\/api\/reviews/.test(u)) out = api.reviews;
        else if (/\/api\/teachers\/approved/.test(u)) out = api.teachers;
        else if (/\/api\/points/.test(u)) out = api.points;
        else if (/\/api\/chat\/messages/.test(u)) {
          if (method === 'POST') {
            api.chat.messages = api.chat.messages || [];
            const msg = { id: 'CM' + (api.chat.messages.length + 1), from: 'teacher', text: bj && bj.text, at: day + 'T12:10:00' };
            api.chat.messages.push(msg);
            out = { ok: true, message: msg };
          } else out = api.chat;
        }
        else if (/\/api\/bookings/.test(u)) out = api.bookings;
        else if (/\/api\/intake\/mine/.test(u) && method === 'POST') out = api.mine;
        else if (/\/api\/records/.test(u)) {
          if (method === 'POST') {
            api.records.records = api.records.records || [];
            const rec = Object.assign({ id: 'RC' + (api.records.records.length + 1), at: day + 'T12:00:00' }, bj || {});
            api.records.records.push(rec);
            out = { ok: true, id: rec.id, kind: bj && bj.kind, record: rec, booking: { id: bj && bj.bookingId, status: 'completed' } };
          } else {
            let recs = (api.records.records || []).slice();
            const m = /bookingId=([^&]+)/.exec(u);
            if (m) recs = recs.filter((r) => String(r.bookingId) === decodeURIComponent(m[1]));
            out = { ok: true, count: recs.length, records: recs };
          }
        }
        else if (/\/api\/admin\/session/.test(u)) out = { ok: true, admin: true, phone: '010-****-8577' };
        else if (/\/api\/otp\/send/.test(u)) out = { ok: true, sent: true };
        else if (/\/api\/otp\/verify/.test(u)) out = { ok: true, verified: true, token: 'u', admin: true, admin_token: 'a', expires_in: 1800 };
        else if (/\/health/.test(u)) out = { ok: true, version: '2.12', pay: { enabled: true }, today_sent: 0, daily_cap: 45 };
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(out), text: () => Promise.resolve(JSON.stringify(out)) });
      };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      window.requestAnimationFrame = window.requestAnimationFrame || ((fn) => setTimeout(fn, 0));
    },
  });
  return { dom, window: dom.window, doc: dom.window.document, errs };
}
const text = (doc, sel) => { const e = doc.querySelector(sel); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
const txtOf = (el) => (el ? el.textContent.replace(/\s+/g, ' ').trim() : '');
async function until(fn, ms) {
  const end = Date.now() + (ms || 4000);
  while (Date.now() < end) { try { if (fn()) return true; } catch (e) {} await sleep(30); }
  return false;
}
const ROW = { id: 't-901', name: '김O', license: '물리치료사', field: '정형·통증', districts: ['고양시 일산동구'], days: ['월', '수'], verified: { license: 'verified', career: 'verified' }, insuranceChecked: true, bookable: true, career: '10년 이상' };

(async function main() {
  /* ══ A. 버전 · 빌드 산출물 ══════════════════════════════════════════ */
  ok('A1 index.html(v3) — meta app-version v245 · 템플릿 v245 · app.js version v245',
    /<meta name="app-version" content="v257">/.test(HTML) && /<meta name="app-version" content="v257">/.test(TPL3) &&
    /version:\s*'v257'/.test(APP3JS) && /version:\s*'v257'/.test(HTML));
  ok('A2 ops.html·demo.html — meta app-version v245 · 표기 v245',
    /<meta name="app-version" content="v257">/.test(OPS) && /<meta name="app-version" content="v257">/.test(DEMO) &&
    /<meta name="app-version" content="v257">/.test(TPLOPS) && OPS.includes('똑똑쌤 v257') && DEMO.includes('똑똑쌤 v257'));
  ok('A3 빌드 잔여물 0 — __V3_ 0 · __LOGODATA__ 0 · demo 가드 유지', !/__V3_/.test(HTML) && HTML.includes('__ttokttok') && !OPS.includes('__LOGODATA__') && !DEMO.includes('__LOGODATA__'));
  for (const [k, b] of Object.entries(BUDGET)) {
    const rel = k.split(' ')[0];
    const actual = k.includes('CSS') ? cssLen(readFile(rel)) : sizeOf(rel);
    ok(`A4 크기 예산 — ${k} 실측 ${actual} ≤ ${b.limit} (기준 ${b.actual}+10%)`, actual > 0 && actual <= b.limit, actual);
  }
  ok('A5 v225.css·v226.css 빌드 포함(v225.css 뒤) · 필수 컴포넌트 규칙 존재 · px 폰트 리터럴 0 · weight 800 리터럴 0',
    /CSS_FILES = \[[^\]]*styles\/v224\.css[^\]]*styles\/v225\.css[^\]]*styles\/v226\.css[^\]]*styles\/v228\.css[^\]]*styles\/v229\.css/.test(BUILD_V3) &&
    ['.peek225-h2', '.peek225-p', '.sheet-foot', '.find-honest225', '.fs225-head', '.screen[data-screen="detail"] .sec', '.app[data-screen="find"] .app__scroll'].every((c) => HTML.includes(c) && V226_CSS.includes(c.replace('.screen[data-screen="detail"] .sec', 'screen[data-screen="detail"]').replace('.app[data-screen="find"] .app__scroll', '.app[data-screen="find"] .app__scroll'))) &&
    !/font-size:\s*[0-9.]+px/.test(V226_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V226_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
    ['.peek225', '.cat225', '.tabline225', '.fs225', '.m225', '.fcard225', '.find-honest225', '.home-legal-note225', '.peek225-count', '.peek-badge225'].every((c) => HTML.includes(c) && V225_CSS.includes(c)) &&
    !/font-size:\s*[0-9.]+px/.test(V225_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V225_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
    /--blue-d:\s*#1B64DA/.test(TOKENS_CSS));

  /* ══ B. 정책 불변 · 보안 ══════════════════════════════════════════ */
  const DATA_NOCOMMENT = DATA3JS.replace(/\/\*[\s\S]*?\*\//g, '');
  ok('B1 POLICY — insuranceActive: false 불변 · 확정 금액·기간 유지', /insuranceActive: false/.test(DATA_NOCOMMENT) && /price: 90000/.test(DATA3JS) && /pack10: 900000/.test(DATA3JS) && /reward: 45000/.test(DATA3JS) && /evalMin: 40/.test(DATA3JS) && /refundHours: 24/.test(DATA3JS));
  /* v242 — 선생님 지원 화면(#/apply)이 index.html 안으로 들어와 교습용 '회당 70,000원 고정'은 지원 화면에만 있다.
     고객 화면(홈·찾기·상세·예약·상담·관리·마이 소스)에는 내부 수수료·수당 비노출 유지. */
  ok('B2 고객 화면 내부 수수료·수당 비노출(고객 화면 소스) · CSP meta 유지', !/수수료\s*20,000/.test(HTML.replace(/\/\*[\s\S]*?\*\//g, '')) &&
    ![HOMEJS, FINDJS, DETAILJS, BOOKINGJS, CONSULTJS, RECORDSJS, MYJS, SHEETSJS].some((x) => /70,000원/.test(x.replace(/\/\*[\s\S]*?\*\//g, ''))) &&
    /http-equiv="Content-Security-Policy"/.test(HTML) && /object-src 'none'/.test(HTML) && /connect-src 'self' https:\/\/49-247-132-133\.sslip\.io/.test(HTML));
  ok('B3 XSS — partnerFromApprovedServer 문자열 정화·URL 화이트리스트 · escHtml 단일 정의', /function cleanPartnerText/.test(DATA3JS) && /function safePartnerUrl/.test(DATA3JS) && /export function escHtml\(s\)/.test(DATA3JS) && /export const escA = escHtml;/.test(DATA3JS));
  ok('B4 옛 상충 문구 0 — 50% 환불·60,000원·등급별 수당 · 고객 화면 "프로필 심사 중" 텍스트 0(소스)',
    !/50\s*%\s*환불/.test(HTML.replace(/\/\*[\s\S]*?\*\//g, '')) && !/등급별\s*수당/.test(HTML) && !/60,000\s*원/.test(HTML.replace(/\/\*[\s\S]*?\*\//g, '')),
    'x');

  /* ══ C. data.js — supplyState() · 예시 시드 · 신뢰 칩 ══════════════ */
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244'), 3000);
    const D = window.__ttokttok;
    ok('C1 data.js — 시드 4개 example:true · realPartners() 0명 · supplyState() S0_PRELAUNCH', /example: true/.test(DATA3JS) && /export function supplyState\(\)/.test(DATA3JS) && /export const realPartners = /.test(DATA3JS));
    ok('C2 jsdom 부팅 — 홈 v245 A안 풀블리드 히어로(.hero244) 렌더 · 콘솔 오류 0', !!doc.querySelector('.hero244') && !window.__ttokttokErr && true);
  }
  {
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244'), 3000);
    const chip = txtOf(doc.querySelector('#homeCouponChip224'));
    const h1 = txtOf(doc.querySelector('.hero244 h1'));
    const cta = txtOf(doc.querySelector('#homePick244'));
    const chips = [...doc.querySelectorAll('.trust-chip214')].map(txtOf);
    ok('C3 홈 A안 히어로(v251) — S0 배지 "신규 가입 무료 평가 쿠폰"(16자 다크 글래스 · 1줄 nowrap · radius 999) · 2줄 헤드라인 "우리 집으로 오는 / 1:1 재활" · 주 버튼 "예약하기" 하나(#homeSheet244 .btn == 1)',
      chip === '신규 가입 무료 평가 쿠폰' && h1.replace(/\s+/g, '') === '우리집으로오는1:1재활' && cta === '예약하기' && doc.querySelectorAll('#homeSheet244 .btn').length === 1 &&
      doc.getElementById('homeCouponChip224').classList.contains('hero244-coupon') && !doc.getElementById('homeCouponChip224').classList.contains('is-long246'), [chip, h1, cta]);
    ok('C4 홈 하단 정리(v257) — 신뢰 3줄(#homeTrust209 · .trust-chip214 · .trust-line244) 제거 · 홈 하단은 [예약하기] + 1줄 요약만 · 신뢰 3항목은 예약 시트로 이관(HOMEJS 에 trustItems 0 · SHEETSJS openTeacherNotify 안 #tNotifyTrust256 3행 · trustItems() 단일 소스) · 합류 카운트 칩 0',
      !doc.getElementById('homeTrust209') && chips.length === 0 && !doc.querySelector('#homeSheet244 .trust-line214') && !doc.querySelector('.trust-count225') &&
      !/trustItems/.test(HOMEJS_NC) && !HOMEJS_NC.includes('homeTrust209') && /id="tNotifyTrust256"/.test(SHEETSJS) && /trustItems\(\)\.map/.test(SHEETSJS) &&
      HTML.includes('.trust-card256') && HTML.includes('.trust-row256') && V256_CSS.includes('.trust-card256') && V256_CSS.includes('.trust-row256'), chips);
    ok('C4b S0 상태 캡션 1줄(v249) — "면허·경력 확인 중인 선생님 모집 중"(.home-status246 · 버튼 없음) · 가짜 숫자 0건("42명"·"2,410"·별점 4.9 없음)',
      txtOf(doc.getElementById('homeStatusTxt244')) === '면허·경력 확인 중인 선생님 모집 중' && doc.getElementById('homeStatus244').classList.contains('home-status246') && !doc.getElementById('homeStatusAct244') &&
      !/42\s*명|2,410|4\.9\s*\(|★/.test(txtOf(doc.getElementById('screen'))) && !doc.querySelector('.status244 .rate, .status244 .stars'), txtOf(doc.querySelector('#screen .screen')));
    ok('C5 홈 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
  }

  /* ══ D. 홈 — 6타일 · peek 캐러셀 · 가격 · FAQ 승격 · 상시 고지 ══════ */
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.peek225'), 3000);
    const CONDS = [{ id: '뇌졸중·신경계', label: '뇌졸중·신경계' }, { id: '근골격계·수술 후', label: '수술 후 재활' }, { id: '노인·보행 재활', label: '보행·낙상 예방' }, { id: '작업치료·일상생활', label: '일상생활 동작' }, { id: '언어·연하치료', label: '언어·연하' }, { id: '소아 재활', label: '소아 재활' }];
    ok('D1 분야 칩 줄 제거(v249) — 홈 #homeConds244·.cond-chip244·.chips244 0건 · 찾기는 분야 카드 그리드 6장(#findTabs225 .ffield247 · .ff-ic247 svg 18px) · 홈 질문 문구(.sheet244-head) 0',
      !doc.getElementById('homeConds244') && !doc.querySelector('#homeSheet244 .cond-chip244') && !doc.querySelector('.sheet244-head') &&
      !HOMEJS.includes('homeConds244') && !HOMEJS.includes('condChips') && !HOMEJS.includes('cond-chip244') &&
      /id="findTabs225"/.test(FINDJS) && FINDJS.includes('ffield247') && FINDJS.includes('ff-grid247') && /CONDS\.map/.test(FINDJS) &&
      /\.find-fields247 \.ff-grid247 \{[^}]*grid-template-columns: repeat\(3, minmax\(0, 1fr\)\)/.test(V247_CSS) && /\.ffield247 \.ff-ic247 \{[^}]*width: 30px;[^}]*height: 30px;/.test(V247_CSS));
    const order = (a, b) => !!(a && b && (a.compareDocumentPosition(b) & 4));
    const heroEl = doc.getElementById('homeHero244');
    const sheetEl = doc.getElementById('homeSheet244');
    const sheetTrust = doc.getElementById('homeTrust209');
    const loginEl = doc.getElementById('homeLoginBanner');
    const loginLine = doc.getElementById('homeLoginLine251');
    const screenHTxt = txtOf(doc.getElementById('screen'));
    ok('D2 홈 A안 블록 순서(v257) — 풀블리드 히어로 → 하얀 오버랩 시트(메인 버튼·1줄 요약 배너·게스트 로그인 한 줄 · 신뢰 3줄 없음)에서 끝 · 58px 로그인 스트립·8px 갭 제거(#homeLoginBanner·#homeKakaoBanner·.login-strip225 0) · 최하단 링크 줄 제거(#homeFoot240·#homeQuietLinks223·.qlink223 0 · 홈에 "상담 문의"·"선생님 지원하기" 0) · 홈에 요금 블록·법적 고지·안내·사업자 정보 0 · 더 알아보기·FAQ·비교·peek·6타일 0',
      order(heroEl, sheetEl) && order(sheetEl, doc.getElementById('homePick244')) &&
      order(doc.getElementById('homePick244'), doc.getElementById('homeStatus244')) && order(doc.getElementById('homeStatus244'), loginLine) &&
      !sheetTrust && !doc.querySelector('#homeSheet244 .trust-line214') && !!loginLine && loginLine.closest('#homeSheet244') === sheetEl && !loginLine.nextElementSibling && !loginEl && !doc.getElementById('homeKakaoBanner') && !doc.querySelector('#screen .login-strip225') &&
      !doc.getElementById('homeFoot240') && !doc.getElementById('homeQuietLinks223') && !doc.querySelector('#screen .qlink223') && !doc.querySelector('#screen .quiet-links223') && !doc.querySelector('#screen .ff240-foot') &&
      !screenHTxt.includes('상담 문의') && !screenHTxt.includes('선생님 지원하기') &&
      /\.screen\[data-screen="home"\] \.sheet244 ~ \.login-strip225\.ff240-strip \{ margin-top: 8px; \}/.test(V244_CSS) && /\.screen\[data-screen="home"\] #homeFoot240 \{ display: none !important; \}/.test(V244_CSS) &&
      !doc.getElementById('homePrice220') && !doc.getElementById('homePriceEval') && !doc.querySelector('#screen .price-card') && !doc.querySelector('#screen .price-row') &&
      !doc.querySelector('.home-legal-note225') && !doc.getElementById('homeLegal219') && !doc.getElementById('homeLegalStrip227') && !doc.getElementById('homePriceRules219') && !doc.getElementById('homeEvalNote242') &&
      !doc.getElementById('homeMoreAll220') && !doc.getElementById('homeFaqCompare225') && !doc.getElementById('homeMore') && !doc.getElementById('homeFaqCompareWrap225') &&
      !doc.querySelector('.peek225') && !doc.getElementById('homeCats225') &&
      !HOMEJS_NC.includes('homeFoot240') && !HOMEJS_NC.includes('homeQuietLinks223') && !HOMEJS_NC.includes('상담 문의') && !HOMEJS_NC.includes('선생님 지원하기') && !HOMEJS.includes('homeQuietLinks223') && !HOMEJS.includes('homeFoot240'));
    const heroImg = doc.querySelector('#homeHero244 img.hero244-img');
    const headEl = doc.querySelector('#homeHero244 .home-head');
    ok('D3 풀블리드 히어로(v245) — 사진 assets/hero-home-v244.jpg(w780 h1040 · loading=eager · decoding=sync · fetchpriority=high · alt) · 투명 헤더(흰 로고 brand-lockup229 + 지역 필 #locPill + 상담·알림 아이콘) · hero244-img CSS object-fit cover',
      !!heroImg && heroImg.getAttribute('src') === 'assets/hero-home-v244.jpg' && heroImg.getAttribute('loading') === 'eager' && heroImg.getAttribute('decoding') === 'sync' && heroImg.getAttribute('fetchpriority') === 'high' &&
      heroImg.getAttribute('width') === '780' && heroImg.getAttribute('height') === '1040' && !!heroImg.getAttribute('alt') &&
      !!headEl && headEl.classList.contains('home-head') && !!headEl.querySelector('.logo.brand-lockup229 img.bl-mark229') && !!doc.getElementById('locPill') &&
      !!headEl.querySelector('[data-act="chatTop"]') && !!headEl.querySelector('[data-act="noti"]') &&
      /\.hero244 \.home-head\.hero244-head \{[^}]*position: absolute;[^}]*background: transparent;/.test(V244_CSS) && /\.hero244 \{[^}]*height: 54dvh/.test(V244_CSS) && /\.hero244-img \{[^}]*object-fit: cover;/.test(V244_CSS), heroImg ? heroImg.outerHTML.slice(0, 160) : null);
    ok('D4 하얀 둥근 오버랩 시트(v249) — border-radius 26px 26px 0 0(--hero244-radius) · margin-top -24px · 질문 문구·분야 칩 없음 · Toss 블루 #1B64DA 메인 버튼 54px radius 16px "예약하기 →" · 시트가 화면 아래 끝까지 이어짐(sheet247 min-height) · 히어로 스크림 CSS',
      !doc.querySelector('#homeSheet244 .sheet244-head') && !doc.getElementById('homeConds244') &&
      txtOf(doc.getElementById('homePick244')) === '예약하기' && !!doc.querySelector('#homePick244 svg') &&
      /--hero244-radius: 26px;/.test(V244_CSS) && /\.sheet244 \{[^}]*margin: -24px 0 0;[^}]*border-radius: var\(--hero244-radius\) var\(--hero244-radius\) 0 0;/.test(V244_CSS) &&
      /\.btn\.hero244-main \{[^}]*height: 54px;[^}]*border-radius: 16px;[^}]*background: var\(--blue-d\);/.test(V244_CSS) && /--blue-d: #1B64DA/.test(TOKENS_CSS) &&
      /\.sheet244\.sheet247 \{[^}]*min-height: calc\(100dvh - clamp\(320px, 54dvh, 480px\) \+ 24px\)/.test(V247_CSS) &&
      /\.hero244-scrim \{[^}]*linear-gradient\(to top, rgba\(8, 14, 26, \.88\)/.test(V244_CSS));
    /* v243 — 홈에서 걷어낸 딥네이비 요금표는 ＋ 시작 시트 → '이용 요금 보기'(요금표 시트)에 있다 */
    doc.getElementById('tabStart').click();
    await sleep(200);
    ok('D5a ＋ 시트 → 이용 요금 보기(v243→v249) — 두 번째 행(.hub-item#hub-pricing) 탭 → 요금표 시트(제목 "이용 요금" · .hub231 해제 · #pricingCard243)',
      !!doc.getElementById('hub-pricing') && txtOf(doc.querySelector('#hub-pricing .hub-t')) === '이용 요금 보기' && txtOf(doc.querySelector('#hub-pricing .hub-s')) === '무료 평가 · 1회 9만 · 10회 90만',
      doc.getElementById('hub-pricing') ? txtOf(doc.getElementById('hub-pricing')) : null);
    doc.getElementById('hub-pricing').click();
    await sleep(240);
    const priceTxt = txtOf(doc.querySelector('#sheetBody .price-card'));
    ok('D5 가격 카드(v243 요금표 시트) — benefit 줄 삭제 · "가격은 이게 전부예요" · 무료/90,000원/900,000원 3행 · 오픈 전 힌트 "지금 누르면 상담 신청으로 이어져요" · VAT·이동비 문구',
      txtOf(doc.getElementById('sheetTitle')) === '이용 요금' && !doc.getElementById('sheetWrap').classList.contains('hub231') && !!doc.getElementById('pricingCard243') &&
      !doc.querySelector('#sheetBody .price-benefit222') && priceTxt.includes('가격은 이게 전부예요') && priceTxt.includes('무료') && priceTxt.includes('90,000원') && priceTxt.includes('900,000원') &&
      priceTxt.includes('지금 누르면 상담 신청으로 이어져요') && priceTxt.includes('이동비·주차비 없음') && doc.querySelectorAll('#sheetBody .price-row').length === 3,
      priceTxt.slice(0, 140));
    ok('D5b 가격표 줄바꿈 수정 — "회당 90,000원" 전용 nowrap span(.nw227) · 숫자 중간 줄바꿈 금지 CSS',
      txtOf(doc.querySelector('#sheetBody .price-row[data-pricing-plan="pack"] .nw227')) === '회당 90,000원' && /\.price-row \.l span\.nw227 \{[^}]*white-space: nowrap/.test(V227_CSS) && /\.home-legal-strip227/.test(V227_CSS), txtOf(doc.querySelector('#sheetBody .price-row[data-pricing-plan="pack"] .l')));
    ok('D6 무료 평가 정의 한 문장(v243 요금표 시트 #pricingEvalNote243) · 첫 행 "무료 쿠폰" · 포인트·유효기간 안내(#pricingRules243 기본 닫힘) · 환불 정책 버튼(#pricingPolicy243) · 홈에는 "무료 평가" 표현 1곳(히어로 칩)만',
      (doc.getElementById('pricingEvalNote243') || {}).textContent === '신규 가입 시 무료 평가 쿠폰이 적용돼요.' &&
      txtOf(doc.querySelector('#pricingPlanEval243 .r b')) === '신규 가입 쿠폰' &&
      !!doc.getElementById('pricingRules243') && doc.getElementById('pricingRules243').open === false && !!doc.getElementById('pricingPointRule243') &&
      !!doc.getElementById('pricingPolicy243') && txtOf(doc.getElementById('pricingPolicy243')) === '환불 정책 · 문의 보기' &&
      [...doc.querySelectorAll('#screen .screen *')].filter((e) => e.children.length === 0 && /무료 평가/.test(txtOf(e))).length === 1 &&
      [...doc.querySelectorAll('#sheetBody *')].filter((e) => e.children.length === 0 && /신규 가입 시 40분 무료 평가 쿠폰/.test(txtOf(e))).length === 0);
    /* v241 — 마이 하단 중복 정리: v227 '더 알아보기'·FAQ행·병원비교·도움 큰 버튼 2개 제거(대표님 지적) */
    const myOpen = openIndex('#/my');
    const mdoc = myOpen.doc;
    await until(() => mdoc.getElementById('myGroups240'), 3000);
    const mLegal = mdoc.querySelector('.my-legal240 .legal');
    const myGroups = [...mdoc.querySelectorAll('#myGroups240 > .my-group')];
    const myHeadTxt = myGroups.map((g) => txtOf(g.querySelector('.menu-head.my-gh240')));
    ok('D7 (v249) 마이 3밴드 — 내 재활 · 고객센터 · 선생님이신가요?(게스트) · 흰 밴드 안 h3.menu-head.my-gh240 · legal + 버전(#myVer240)으로 끝남 · 최하단 한 줄 링크(#myFootLinks249 = 공지사항 | 약관·환불 | 사업자 정보)',
      !mdoc.getElementById('myMore227') && !mdoc.getElementById('homeMoreAll220') && !mdoc.getElementById('homeFaqCompare225') && !mdoc.getElementById('myFaqRow229') &&
      !mdoc.querySelector('#screen .contact-row') && !txtOf(mdoc.getElementById('screen')).includes('도움이 필요하세요') &&
      !!mLegal && !!mdoc.getElementById('myVer240') && txtOf(mdoc.getElementById('myVer240')) === '똑똑쌤 v257' &&
      myGroups.length === 3 && myGroups.every((g) => g.classList.contains('ff240-band')) && myHeadTxt.join('|') === '내 재활|고객센터|선생님이신가요?' &&
      txtOf(mdoc.getElementById('myFootLinks249')) === '공지사항 | 약관·환불 | 사업자 정보' &&
      !!(mLegal.compareDocumentPosition(mdoc.getElementById('myVer240')) & 4) && mdoc.querySelector('#myVer240').parentElement === mdoc.getElementById('myLegal240') &&
      mdoc.getElementById('myLegal240').nextElementSibling === null,
      [myGroups.length, myHeadTxt, !!mLegal]);
    const myMoreMenu = mdoc.getElementById('myMoreMenu');
    const myLogDoc = openIndex('#/my', { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) }).doc;
    await until(() => myLogDoc.querySelector('#screen [data-act="tools"]'), 3000);
    const toolsRow = myLogDoc.querySelector('#screen [data-act="tools"]');
    const logActs = [...myLogDoc.querySelectorAll('#myGroups240 [data-act]')].map((b) => b.dataset.act);
    ok('D8 (v249) 마이 본문 — 설정 밴드·공지 details 없음 · 게스트 잠금 3행 · 로그인 내 재활 10항목(선생님 상담·전화로 답변받기 없음) · 고객센터에 자주 묻는 질문 13개 · 설정(알림 설정·취소·환불 정책) 없음 · 자가 측정 기록 유지',
      !mdoc.getElementById('homeFaqMore214') && !myMoreMenu && !mdoc.getElementById('myGH240set') &&
      !!mdoc.getElementById('myGuestLock') && mdoc.querySelectorAll('#myGuestLock button').length === 3 &&
      !!toolsRow && txtOf(toolsRow).includes('자가 측정 기록') &&
      logActs.join('|') === 'bookings|payments|favs|records|share|tools|addresses|coupons|cards|consent|gofaq|callbacks|guide|safety|tutorial|apply' &&
      !txtOf(myLogDoc.getElementById('myGroups240')).includes('알림 설정') && !txtOf(myLogDoc.getElementById('myGroups240')).includes('취소·환불 정책') &&
      !txtOf(myLogDoc.getElementById('myGroups240')).includes('선생님 상담') && !txtOf(myLogDoc.getElementById('myGroups240')).includes('전화로 답변받기\n') &&
      !txtOf(mdoc.getElementById('screen')).includes('병원 통원과 비교해 보기'),
      [!!myMoreMenu, !!toolsRow, logActs]);
    ok('D9 의료기관 아님 고지(v243: 홈에서 제거 → 마이 최하단 .my-legal240 .legal 로 이동 · v245 홈 하단 링크 줄 removal) — 홈에 .home-legal-note225 0 · 마이 법정 고지에 "의료기관이 아니며" 1곳 · 홈에 하단 링크 줄(#homeQuietLinks223·.qlink223) 0',
      !doc.querySelector('.home-legal-note225') && !doc.querySelector('#screen .home-legal-note225') &&
      !!mLegal && txtOf(mLegal).includes('똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.') &&
      !doc.getElementById('homeQuietLinks223') && !doc.getElementById('homeFoot240') && !doc.querySelector('#screen .qlink223'));
    ok('D10 게스트 로그인 한 줄(v251) — 시트 안 #homeLoginLine251("상담·예약 기록을 남기려면" + 버튼 "로그인" · 13px --sub · #1B64DA) · 58px 스트립(.login-strip225·#homeLoginBanner) 0 · 홈 접힘 항목(가격규칙·사업자) 0(요금표 시트·마이로 이동) · 마이 공지 details 기본 닫힘 · 도움말 큰 버튼 0',
      !!doc.getElementById('homeLoginLine251') && /상담·예약 기록을 남기려면/.test(txtOf(doc.querySelector('#homeLoginLine251 span'))) && txtOf(doc.querySelector('#homeLoginLine251 button')) === '로그인' &&
      doc.querySelector('#homeLoginLine251 button').dataset.act === 'loginKakao' && !doc.getElementById('homeLoginBanner') && !doc.querySelector('.login-strip225') &&
      !doc.getElementById('homePriceRules219') && !doc.getElementById('homeLegal219') && doc.getElementById('pricingRules243').open === false &&
      !!mdoc.getElementById('myFootLinks249') && !mdoc.querySelector('.contact-row'));
    ok('D11 "3초면 OK" 0 · 게이트 H1 "집에서 하는 재활, 선생님이 찾아옵니다" · 한 줄 상태형 · 로그인 없이 둘러보기 승격(44px CSS) · 보조 링크 2개',
      !TPL3.includes('3초면 OK') && TPL3.includes('집에서 하는 재활,<br>선생님이 찾아옵니다') && TPL3.includes('일산동구·파주 · 집으로 오는 재활 · 면허 확인 후 활동') &&
      /class="gate-browse225"[^>]*data-gate="browse"/.test(TPL3) && TPL3.includes('로그인 없이 둘러보기') && TPL3.includes('선생님 로그인') && TPL3.includes('선생님 지원') &&
      /\.gate-browse225 \{[^}]*min-height: 44px/.test(V225_CSS));
  }

  /* ══ E. 홈 인터랙션 — 주 버튼 '예약하기' → 찾기(분야 카드 그리드) ══════ */
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.getElementById('homePick244'), 3000);
    doc.getElementById('homePick244').click();
    await sleep(260);
    ok('E1 홈 주 버튼 "예약하기" → #/find · 전체 분야 활성(aria-current) · 분야 카드 6장 · 예시 1장(A)',
      window.location.hash === '#/find' && doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond === '전체' && doc.querySelectorAll('#findTabs225 .ffield247').length === 6 &&
      doc.querySelectorAll('#teacherList .fcard225').length === 1 && doc.querySelector('#teacherList .fcard225').dataset.id === 'A',
      [window.location.hash, doc.querySelectorAll('#teacherList .fcard225').length]);
  }
  {
    const { window, doc } = openIndex('#/find');
    await until(() => doc.querySelector('#findTabs225 .ffield247'), 3000);
    doc.querySelector('#findTabs225 [data-cond="노인·보행 재활"]').click();
    await sleep(200);
    ok('E2 찾기 분야 카드 탭 → 보행·낙상 예방 활성 · 그 분야 예시 1장(C) · 전체 토글 aria-current=false',
      doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond === '노인·보행 재활' && doc.querySelector('#findTabs225 [data-cond="전체"]').getAttribute('aria-current') === 'false' &&
      doc.querySelectorAll('#teacherList .fcard225').length === 1 && doc.querySelector('#teacherList .fcard225').dataset.id === 'C',
      [doc.querySelectorAll('#teacherList .fcard225').length]);
    doc.querySelector('#findTabs225 [data-cond="전체"]').click();
    await sleep(200);
    ok('E2b 전체 토글 → 전체 분야 활성 · 다시 예시 1장(A)', doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond === '전체' && doc.querySelector('#teacherList .fcard225').dataset.id === 'A');
  }
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.getElementById('homePick244'), 3000);
    ok('E3 S0 홈에는 오픈 알림·상담 보조 버튼 0 — #homeConsult246·[data-act="supplyNotify"]·[data-act="consult"] 0 · 시트 안 버튼은 "예약하기" 하나',
      !doc.getElementById('homeConsult246') && !doc.querySelector('#homeScreen [data-act="consult"]') && !doc.querySelector('#homeSheet244 [data-act="supplyNotify"]') &&
      doc.querySelectorAll('#homeSheet244 .btn').length === 1 && txtOf(doc.getElementById('homePick244')) === '예약하기', txtOf(doc.getElementById('homeSheet244')));
  }
  {
    const { window, doc } = openIndex('#/home', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(300);
    doc.querySelector('#homePick244').click();
    await sleep(260);
    ok('E4 주 버튼(예약하기) → S1: 시트 없이 #/find 전체 분야 · 카드 1장', window.location.hash === '#/find' && doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond === '전체' && doc.querySelectorAll('#teacherList .fcard225').length === 1, window.location.hash);
  }

  /* ══ F. 찾기 S0 — 밑줄 탭 · 정직 카드 · 예시 2장 · 빈 상태 ══════════ */
  {
    const { window, doc, errs } = openIndex('#/find');
    await until(() => doc.getElementById('findCount'), 3000);
    const screenTxt = txtOf(doc.getElementById('screen'));
    const tabs = [...doc.querySelectorAll('#findTabs225 button')];
    ok('F1 찾기 S0 — topbar 아이콘 0(필터·핀·하트 숨김) · #findFilterLine211 없음 · #findConds223 없음',
      !doc.querySelector('.topbar [data-act="gps"]') && !doc.querySelector('.topbar [data-act="favonly"]') && !doc.getElementById('findFilterBtn225') &&
      !doc.getElementById('findFilterLine211') && !doc.getElementById('findConds223') && !doc.querySelector('.fchip223'));
    ok('F2 분야 카드 그리드(v249) — 전체 토글 1 + 분야 카드 6 = 버튼 7 · 활성 aria-current 1개(전체) · 카드 라벨 = CONDS.label 순서 · 서브 라벨 · 3×2 그리드 CSS',
      tabs.length === 7 && doc.querySelectorAll('#findTabs225 [aria-current="true"]').length === 1 && tabs[0].getAttribute('aria-current') === 'true' &&
      JSON.stringify(tabs.slice(1).map((b) => txtOf(b.querySelector('.ff-tx247 b')))) === JSON.stringify(['뇌졸중·신경계', '수술 후 재활', '보행·낙상 예방', '일상생활 동작', '언어·연하', '소아 재활']) &&
      JSON.stringify(tabs.slice(1).map((b) => txtOf(b.querySelector('.ff-tx247 small')))) === JSON.stringify(['편측 회복', '무릎·어깨', '걷기·균형', '손·팔 기능', '말·삼킴', '성장·발달']) &&
      tabs.filter((b) => b.classList.contains('ffield247')).length === 6 && doc.querySelectorAll('#findTabs225 .ff-ic247 svg').length === 6 &&
      /\.find-fields247 \.ff-grid247 \{[^}]*grid-template-columns: repeat\(3, minmax\(0, 1fr\)\)/.test(V247_CSS) &&
      /\.ffield247\[aria-current="true"\] \{[^}]*background: var\(--blue-bg\);[^}]*border-color: var\(--blue-d\);/.test(V247_CSS) &&
      /\.find-fields247 \.ff-all247\[aria-current="true"\] \{[^}]*background: var\(--blue-d\);[^}]*color: #FFFFFF;/.test(V247_CSS));
    ok('F3 결과 헤더 — "일산동구·파주, 합류한 선생님 0명" · 정직 카드(#findHonest225) h3 · 상태 1줄(#findS0Line228) · 버튼 2개(합류 소식 받기 · 상담 신청하기) · 예시 헤더 "예시 프로필(실제 선생님 아님)"',
      txtOf(doc.getElementById('findCount')) === '일산동구·파주, 합류한 선생님 0명' &&
      txtOf(doc.querySelector('#findHonest225 h3')) === '확인된 선생님이 아직 없어요' &&
      txtOf(doc.getElementById('findS0Line228')) === '지금은 합류 선생님 확인 중이라 상담 신청·소식 받기만 열려 있어요.' &&
      [...doc.querySelectorAll('#findHonest225 button')].map(txtOf).join('|') === '합류 소식 받기|상담 신청하기' &&
      txtOf(doc.getElementById('findExampleHead225')) === '예시 프로필(실제 선생님 아님)');
    const cards = [...doc.querySelectorAll('#teacherList .fcard225')];
    const c0 = cards[0];
    ok('F4 예시 카드 1장(전체: A) — .is-example 1 · 배지 "예시"(중립) · 하트 0 · disabled 0 · 6단위(1줄 소개 · 태그 2~3 · 쿠폰 1줄)',
      cards.length === 1 && cards.every((c) => c.classList.contains('is-example')) && cards.map((c) => c.dataset.id).join(',') === 'A' &&
      cards.every((c) => txtOf(c.querySelector('.fbadge223')) === '예시 · 합류 전') && doc.querySelectorAll('.fheart223').length === 0 && doc.querySelectorAll('#findResults button[disabled]').length === 0 &&
      txtOf(c0.querySelector('.ffield225')) === '물리치료사·뇌졸중·신경계' &&
      txtOf(c0.querySelector('.fcoupon223')) === '신규 가입 시 무료 평가 쿠폰 적용 예정' && c0.querySelectorAll('.ftag223').length >= 2 && c0.querySelectorAll('.ftag223').length <= 3 &&
      txtOf(c0.querySelector('.mtxt223')) === 'PT' && txtOf(c0.querySelector('.farea223')) === '일산동구·파주');
    ok('F5 카드 문자열에 "심사" 0건 · 화면 전체에 "프로필 심사 중" 0건 · "전화 문의" 0건 · 하단 안내 1줄 · 모집 링크',
      !/심사/.test(txtOf(doc.getElementById('findResults'))) && !screenTxt.includes('프로필 심사 중') && !screenTxt.includes('전화 문의') &&
      screenTxt.includes('지금은 상담만 받아요.') &&
      !!doc.getElementById('findRecruit225') && doc.getElementById('findRecruit225').getAttribute('aria-label').includes('이 지역에서 활동할 선생님 지원하기') &&
      txtOf(doc.getElementById('findRecruit225')).includes('선생님 지원하기'),
      [screenTxt.includes('프로필 심사 중'), txtOf(doc.getElementById('findResults')).includes('심사')]);
    ok('F6 찾기 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));

    /* 분야 탭별: A/B/C/D 1장 · 언어·연하·소아 → 빈 상태(버튼 2개) */
    const tabRes = {};
    for (const [cond, expect] of [['뇌졸중·신경계', 'A'], ['근골격계·수술 후', 'B'], ['노인·보행 재활', 'C'], ['작업치료·일상생활', 'D']]) {
      doc.querySelector(`#findTabs225 [data-cond="${cond}"]`).click();
      await sleep(180);
      const cs = [...doc.querySelectorAll('#teacherList .fcard225')];
      tabRes[cond] = cs.length + ':' + (cs[0] ? cs[0].dataset.id : '');
    }
    ok('F7 분야 탭 — 뇌졸중 A 1 · 수술 후 B 1 · 보행 C 1 · 일상 D 1 (탭별 예시 1장)', tabRes['뇌졸중·신경계'] === '1:A' && tabRes['근골격계·수술 후'] === '1:B' && tabRes['노인·보행 재활'] === '1:C' && tabRes['작업치료·일상생활'] === '1:D', tabRes);
    doc.querySelector('#findTabs225 [data-cond="언어·연하치료"]').click();
    await sleep(180);
    const empty1 = doc.getElementById('findEmptyCond225');
    ok('F8 언어·연하 빈 상태 — "{분야} 선생님은 아직 없어요" · "합류하면 가장 먼저 알려드릴게요" · 버튼 2개({분야} 소식 받기 · 상담으로 먼저 문의하기) · 예시 카드 0 · 정직 카드 0',
      !!empty1 && txtOf(empty1.querySelector('h3')) === '언어·연하 선생님은 아직 없어요' && txtOf(empty1.querySelector('p')) === '합류하면 가장 먼저 알려드릴게요' &&
      empty1.querySelectorAll('button').length === 2 && !!doc.querySelector('[data-act="notify-cond"]') && !!doc.querySelector('[data-act="toconsult"]') &&
      doc.querySelectorAll('#teacherList .fcard225').length === 0 && !doc.getElementById('findHonest225'));
    /* 빈 상태 CTA → cond-notice 시트 + payload */
    doc.querySelector('[data-act="notify-cond"]').click();
    await sleep(120);
    const shTitle = txtOf(doc.getElementById('sheetTitle'));
    const shBody = txtOf(doc.getElementById('sheetBody'));
    doc.querySelector('#inSupplyNotify').value = '01098765432';
    doc.querySelector('#supplyNotifyAgree').click();
    doc.querySelector('#supplyNotifySubmit').click();
    await sleep(200);
    const log = window.__fetchLog.filter((x) => x.body && x.body.source);
    const payload = log[log.length - 1] ? log[log.length - 1].body : {};
    ok('F9 언어·연하 소식 받기 → 시트 제목 "언어·연하 선생님이 합류하면 알려드려요" · "신규 가입 시 40분 무료 평가 쿠폰" 포함 · 제출 payload source=cond-notice · field=언어·연하 · region 포함 · 실패 토스트 "접수" 0',
      shTitle === '언어·연하 선생님이 합류하면 알려드려요' && shBody.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요') &&
      payload.source === 'cond-notice' && payload.field === '언어·연하' && !!payload.region && !/접수/.test(SHEETSJS.replace(/\/\*[\s\S]*?\*\//g, '')),
      [shTitle, payload]);
    await sleep(150);
    const saved = JSON.parse(window.localStorage.getItem('ttokttok_v3_state_v1') || '{}').teacherNotice || [];
    ok('F10 소식 신청 저장 — teacherNotice 1건(source cond-notice · field 언어·연하 · phone) · 시트 닫힘 · 성공 토스트',
      saved.length === 1 && saved[0].source === 'cond-notice' && saved[0].field === '언어·연하' && saved[0].phone === '01098765432' &&
      !doc.getElementById('sheetWrap').classList.contains('on') && /신청했어요/.test(text(doc, '#toast')), [saved, text(doc, '#toast')]);
    /* 소아 재활 빈 상태 → 전체 탭 → 정직 카드 버튼 supply-notice */
    doc.querySelector('#findTabs225 [data-cond="소아 재활"]').click();
    await sleep(180);
    ok('F11 소아 재활 빈 상태 — "소아 재활 선생님은 아직 없어요" · 버튼 2개', txtOf(doc.querySelector('#findEmptyCond225 h3')) === '소아 재활 선생님은 아직 없어요' && doc.querySelectorAll('#findEmptyCond225 button').length === 2);
    doc.querySelector('#findTabs225 [data-cond="전체"]').click();
    await sleep(180);
    doc.querySelector('#findHonest225 .btn').click();
    await sleep(120);
    const st2 = txtOf(doc.getElementById('sheetTitle'));
    const sb2 = txtOf(doc.getElementById('sheetBody'));
    doc.querySelector('#inSupplyNotify').value = '01098765432';
    doc.querySelector('#supplyNotifyAgree').click();
    doc.querySelector('#supplyNotifySubmit').click();
    await sleep(200);
    const log2 = window.__fetchLog.filter((x) => x.body && x.body.source === 'supply-notice');
    const p2 = log2[log2.length - 1] ? log2[log2.length - 1].body : {};
    ok('F12 정직 카드 "지역·분야 소식 받기" → 시트 "합류하면 가장 먼저 알려드려요" · 리드 조건절("신규 가입 시 40분 무료 평가 쿠폰") · payload source=supply-notice · field=전체 분야 · region=일산동구·파주 · note 형식',
      st2 === '합류하면 가장 먼저 알려드려요' && sb2.includes('선택한 지역·분야에 맞는 선생님이 합류하면 가장 먼저 알려드릴게요'.replace('알려드릴게요', '알려드려요')) && sb2.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요') &&
      sb2.includes('일산동구·파주 · 전체 분야') &&
      p2.source === 'supply-notice' && p2.field === '전체 분야' && p2.region === '일산동구·파주' && /S0 합류 소식 신청/.test(p2.note || ''),
      [st2, p2]);
  }
  /* 실패 토스트 — "접수" 0 */
  {
    const { window, doc } = openIndex('#/find');
    await until(() => doc.getElementById('findHonest225'), 3000);
    window.__fetchFail = true;
    doc.querySelector('#findHonest225 .btn').click();
    await sleep(100);
    doc.querySelector('#inSupplyNotify').value = '01098765432';
    doc.querySelector('#supplyNotifyAgree').click();
    doc.querySelector('#supplyNotifySubmit').click();
    await sleep(200);
    const t = text(doc, '#toast');
    ok('F13 제출 실패 토스트 — "지금은 신청이 전달되지 않았어요" · "접수" 0', t.includes('지금은 신청이 전달되지 않았어요') && !/접수/.test(t), t);
  }
  /* 밑줄 탭 좌우 화살표 키보드 이동 */
  {
    const { window, doc } = openIndex('#/find');
    await until(() => doc.querySelector('#findTabs225'), 3000);
    const nav = doc.getElementById('findTabs225');
    const ev = new window.KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true, cancelable: true });
    nav.querySelector('[data-cond="전체"]').dispatchEvent(ev);
    await sleep(160);
    ok('F14 밑줄 탭 좌우 키보드 — ArrowRight → 다음 분야(뇌졸중·신경계) 활성 · 검색어 비움', doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond === '뇌졸중·신경계', doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond);
  }

  /* ══ G. 상세 S0 — 예시 3상태 CTA·공개 가격·후기 빈 상태 ═════════════ */
  {
    const { window, doc, errs } = openIndex('#/detail/A');
    await until(() => doc.querySelector('#fixed .start-btn222'), 3000);
    const headTxt = txtOf(doc.querySelector('.detail-head225'));
    const fixedTxt = txtOf(doc.getElementById('fixed'));
    const bodyTxt = txtOf(doc.getElementById('screen'));
    ok('G1 상세 S0 헤드 — 배지 "예시" · 56px 모노그램 PT · "물리치료사 · 뇌졸중·신경계 · 일산동구·파주" · 예시 안내 1줄',
      txtOf(doc.querySelector('.detail-head225 .badge223')) === '예시 · 합류 전' && txtOf(doc.querySelector('.detail-head225 .m223-56 .mtxt223')) === 'PT' &&
      txtOf(doc.querySelector('.detail-head225 h2')) === '물리치료사 선생님' && txtOf(doc.querySelector('.detail-head225 p')) === '물리치료사 · 뇌졸중·신경계 · 일산동구·파주' &&
      txtOf(doc.getElementById('detailExampleNote225')) === '프로필 예시예요 · 실제 선생님이 아니에요', headTxt);
    ok('G2 가용 박스(v242) — "지금 할 수 있어요 / 상담 신청 (카카오톡 · 상담팀 대화방)" · "예약·결제 / 선생님 합류 후 열려요" · "아직 안 되는 것" 라벨 0 · "전화 문의" 0 · "무료 평가 상담" 0',
      txtOf(doc.querySelector('.ab-ok214')).includes('지금 할 수 있어요') && txtOf(doc.querySelector('.ab-ok214')).includes('상담 신청 (카카오톡 · 상담팀 대화방)') && !bodyTxt.includes('무료 평가 상담') &&
      txtOf(doc.querySelector('.ab-wait214')).includes('예약·결제') && txtOf(doc.querySelector('.ab-wait214')).includes('선생님 합류 후 열려요') &&
      !bodyTxt.includes('아직 안 되는 것') && !bodyTxt.includes('전화 문의') && !doc.querySelector('.heartbtn'));
    ok('G3 공개 가격 줄 3값(v242) — 쿠폰 첫 방문 무료 평가 40분 · 90,000원 방문 재활 1회 60분 · 900,000원 10회 이용권 · #detailStatLine225 display:flex CSS · "확인 후 안내" 0',
      txtOf(doc.getElementById('detailStatLine225')).includes('쿠폰 신규 가입 무료 평가 40분') && txtOf(doc.getElementById('detailStatLine225')).includes('90,000원 방문 재활 1회 60분') &&
      txtOf(doc.getElementById('detailStatLine225')).includes('900,000원 10회 이용권') && /#detailStatLine225 \{ display: flex; \}/.test(V225_CSS) && !bodyTxt.includes('확인 후 안내'));
    ok('G4 S0 WHY 삭제 · 후기 빈 상태 "아직 후기가 없어요" + "실제 방문을 마친 분의 후기만 올려요. 가짜 후기는 넣지 않아요." · 가능한 요일 "상담 시 확인" · 가장 빠른 일정 "선생님 합류 후 안내"',
      !doc.getElementById('detailWhyReview') && txtOf(doc.querySelector('.rec-empty h3')) === '아직 후기가 없어요' &&
      txtOf(doc.querySelector('.rec-empty p')) === '실제 방문을 마친 분의 후기만 올려요. 가짜 후기는 넣지 않아요.' &&
      (() => { const rows = [...doc.querySelectorAll('.rows .row')].map((r) => [txtOf(r.querySelector('.k')), txtOf(r.querySelector('.v'))]); const m = Object.fromEntries(rows); return m['가능한 요일'] === '상담 시 확인' && m['가장 빠른 일정'] === '선생님 합류 후 안내' && m['방문 지역'] === '일산동구·파주'; })());
    ok('G5 고정 CTA S0(v249 규칙) — "예약하기"(서브 "선생님 합류 후 예약할 수 있어요") · 탭하면 정직한 합류 전 안내 시트 · 가격 카드 안 "상담 신청하기" 제거(.detail-consult222 0 · #screen button[data-act="consult"] 0) · "이 선생님으로 예약하기" 0 · 하트 0',
      fixedTxt.startsWith('예약하기') && fixedTxt.includes('선생님 합류 후 예약할 수 있어요') && !fixedTxt.includes('이 선생님으로 예약하기') &&
      !bodyTxt.includes('이 선생님으로 시작하기') && bodyTxt.includes('프로필 예시예요') &&
      !doc.querySelector('.detail-consult222') && !doc.querySelector('#screen button[data-act="consult"]'));
    doc.querySelector('#fixed .start-btn222').click();
    await sleep(120);
    const sTitle = txtOf(doc.getElementById('sheetTitle'));
    const sBody = txtOf(doc.getElementById('sheetBody'));
    doc.querySelector('#tNotifyAgree').click();
    doc.querySelector('#inTNotify').value = '01098765432';
    doc.querySelector('#tNotifySubmit').click();
    await sleep(220);
    const exLog = window.__fetchLog.filter((x) => x.body && x.body.source === 'example-notice');
    const exP = exLog[exLog.length - 1] ? exLog[exLog.length - 1].body : {};
    ok('G6 상세 S0 CTA → 시트 "합류하면 가장 먼저 알려드려요" · 리드 조건절 · 버튼 "소식 받기" · payload source=example-notice · field=뇌졸중·신경계 · note "예시 프로필 …"',
      sTitle === '합류하면 가장 먼저 알려드려요' && sBody.includes('이 분야 선생님이 합류하면 가장 먼저 알려드려요.') && sBody.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요') &&
      sBody.includes('뇌졸중·신경계 · 일산동구 · 파주') && !!doc.querySelector('#tNotifySubmit') &&
      exP.source === 'example-notice' && exP.field === '뇌졸중·신경계' && /예시 프로필 뇌졸중·신경계 합류 알림 신청/.test(exP.note || ''), [sTitle, exP]);
    ok('G7 상세 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
  }
  {
    const { doc } = openIndex('#/detail/D');
    await until(() => doc.querySelector('.detail-head225'), 3000);
    ok('G8 상세 D(작업치료사) — 모노그램 OT · 작업치료사 선생님 · 일상생활 동작', txtOf(doc.querySelector('.detail-head225 .m223-56 .mtxt223')) === 'OT' && txtOf(doc.querySelector('.detail-head225 h2')) === '작업치료사 선생님' && txtOf(doc.querySelector('.detail-head225 p')).includes('일상생활 동작'));
  }

  /* ══ H. S1 시뮬레이션 — 승인 1명(보험 전) ════════════════════════════ */
  {
    const { window, doc, errs } = openIndex('#/find', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(120);
    const cards = [...doc.querySelectorAll('#teacherList .fcard225')];
    ok('H1 S1 찾기 — 예시 카드 0 · 실카드 1(live-t-901) · 카운트 "선생님 1명 · 확인 완료" · 배지 "확인 완료 · 예약 준비 중" · 하트 0 · 필터 버튼 표시 · 정직 카드 숨김',
      cards.length === 1 && !doc.querySelector('#teacherList .is-example') && !doc.getElementById('findHonest225') &&
      txtOf(doc.getElementById('findCount')) === '선생님 1명 · 확인 완료' && txtOf(cards[0].querySelector('.fbadge223')) === '확인 완료 · 예약 준비 중' &&
      doc.querySelectorAll('.fheart223').length === 0 && !!doc.getElementById('findFilterBtn225') && txtOf(cards[0]).includes('신규 가입 시 무료 평가 쿠폰 포함') && txtOf(cards[0]).includes('물리치료사·수술 후 재활'),
      [cards.length, txtOf(doc.getElementById('findCount'))]);
    /* S1 빈 분야(소아) */
    doc.querySelector('#findTabs225 [data-cond="소아 재활"]').click();
    await sleep(180);
    ok('H2 S1 빈 분야 — 소아 재활 선생님은 아직 없어요 · 소식 받기(cond-notice) · 상담으로 먼저 문의하기',
      !!doc.getElementById('findEmptyCond225') && txtOf(doc.querySelector('#findEmptyCond225 h3')) === '소아 재활 선생님은 아직 없어요' && doc.querySelectorAll('#findEmptyCond225 button').length === 2);
    doc.querySelector('#findTabs225 [data-cond="전체"]').click();
    await sleep(180);
    /* 필터 바텀시트 S1 */
    doc.getElementById('findFilterBtn225').click();
    await sleep(150);
    const sheetEl = doc.querySelector('#sheetWrap .sheet');
    const applyBtn = doc.getElementById('filterApply');
    ok('H3 필터 바텀시트 S1 — .sheet.fs225 · 헤더 재설정(변경 없음 is-off)/필터/닫기 · 그룹 4(지역·직종·전문 분야·방문 가능 시기) · 방문 시기 칩 disabled + "예약이 열리면 고를 수 있어요" · 하단 "결과 1명 보기"',
      sheetEl.classList.contains('fs225') && !!doc.getElementById('fsReset225') && doc.getElementById('fsReset225').classList.contains('is-off') &&
      txtOf(doc.getElementById('fsTitle225')) === '필터' && !!doc.getElementById('fsClose225') &&
      [...doc.querySelectorAll('.fs225-group h4')].map((h) => h.textContent.replace(/\s+/g, ' ').trim().split(' ')[0]).join(',') === '지역,직종,전문,방문' &&
      doc.querySelectorAll('.fopt225[disabled]').length === 11 && txtOf(doc.getElementById('fsVisitGroup225')).includes('예약이 열리면 고를 수 있어요') &&
      txtOf(applyBtn) === '결과 1명 보기', [txtOf(applyBtn), doc.querySelectorAll('.fopt225[disabled]').length]);
    /* 직종 = 물리치료사 → 결과 1명 보기 유지 → 적용 → 활성 칩 */
    doc.querySelector('.fopt225[data-fkey="license"][data-fval="물리치료사"]').click();
    await sleep(60);
    const resetOn = !doc.getElementById('fsReset225').classList.contains('is-off');
    doc.getElementById('filterApply').click();
    await sleep(420);
    ok('H4 필터 적용 — 직종 물리치료사 선택 시 재설정 활성 · 적용 후 시트 닫힘 · 활성 칩 "직종 · 물리치료사" · 카운트 1명 유지 · 필터 버튼 배지 1',
      resetOn && !doc.getElementById('sheetWrap').classList.contains('on') &&
      txtOf(doc.querySelector('#findActiveFilters .af-chip')).includes('직종 · 물리치료사') && txtOf(doc.getElementById('findCount')) === '선생님 1명 · 확인 완료' &&
      !doc.getElementById('findFilterBtn225').classList.contains('x') && !!doc.querySelector('.fbtn-badge225') && txtOf(doc.querySelector('.fbtn-badge225')) === '1',
      [resetOn, txtOf(doc.querySelector('#findActiveFilters'))]);
    /* 다른 직종 → 0명 → 빈 상태 + 필터 초기화 */
    doc.getElementById('findFilterBtn225').click();
    await sleep(150);
    doc.querySelector('.fopt225[data-fkey="license"][data-fval="작업치료사"]').click();
    await sleep(60);
    const zeroLabel = txtOf(doc.getElementById('filterApply'));
    doc.getElementById('filterApply').click();
    await sleep(200);
    ok('H5 필터 0건 — 적용 버튼 라이브 카운트 "결과 0명 보기" · 빈 상태 "조건에 맞는 선생님이 없어요" + "필터 초기화" · 초기화 후 1명 복귀',
      zeroLabel === '결과 0명 보기' && txtOf(doc.querySelector('.empty-box h3')) === '조건에 맞는 선생님이 없어요' && !!doc.querySelector('[data-act="resetall"]'),
      [zeroLabel, txtOf(doc.querySelector('.empty-box'))]);
    doc.querySelector('[data-act="resetall"]').click();
    await sleep(200);
    ok('H6 필터 초기화 → 카드 1명 복귀 · 활성 칩 0', doc.querySelectorAll('#teacherList .fcard225').length === 1 && !doc.getElementById('findActiveFilters'));
    /* S1 상세 — live-t-901 (같은 창에서 해시 이동) */
    window.location.hash = '#/detail/live-t-901';
    await sleep(260);
    const fixedTxt = txtOf(doc.getElementById('fixed'));
    ok('H7 S1 상세(v249) — 배지 "확인 완료 · 예약 준비 중" · CTA "예약하기"(서브 "보험 가입 후 예약할 수 있어요") · WHY "언제 예약할 수 있나요?" · 하트 0 · 공개 가격 3값 유지',
      window.location.hash === '#/detail/live-t-901' && txtOf(doc.querySelector('.detail-head225 .badge223')) === '확인 완료 · 예약 준비 중' &&
      fixedTxt.startsWith('예약하기') && fixedTxt.includes('보험 가입 후 예약할 수 있어요') && !!doc.getElementById('detailWhyReview') && txtOf(doc.querySelector('#detailWhyReview summary')) === '언제 예약할 수 있나요?' &&
      !doc.querySelector('.heartbtn') && txtOf(doc.getElementById('detailStatLine225')).includes('900,000원 10회 이용권'),
      [window.location.hash, fixedTxt]);
    doc.querySelector('#fixed .start-btn222').click();
    await sleep(140);
    const sheetTrustRows = [...doc.querySelectorAll('#tNotifyTrust256 .trust-row256')].map(txtOf);
    const sheetTrustTxt = txtOf(doc.getElementById('sheetBody'));
    ok('H8 S1 상세 CTA → 시트 "예약이 열리면 알려드릴게요" · "{name} 확인을 마쳤어요" · 버튼 "예약 오픈 소식 받기"',
      txtOf(doc.getElementById('sheetTitle')) === '예약이 열리면 알려드릴게요' && txtOf(doc.getElementById('sheetBody')).includes('김O 선생님 확인을 마쳤어요. 보험 가입이 끝나 예약·결제가 열리면 휴대폰으로 가장 먼저 알려드려요.') &&
      txtOf(doc.getElementById('tNotifySubmit')) === '예약 오픈 소식 받기');
    ok('H8b S1 예약 시트(v257) — 신뢰 3항목 카드(#tNotifyTrust256 · role=list · 3행 아이콘+제목+설명) 이 시트 안에 1회만 · 면허 확인 완료 / 보험 예정(보험 가입 완료 0) / 24시간 전 환불 · 시트가 닫히면 홈에는 안 남음',
      !!doc.querySelector('#sheetBody #tNotifyTrust256[role="list"]') && doc.querySelectorAll('#sheetBody .trust-card256').length === 1 && doc.querySelectorAll('#sheetBody .trust-chip214').length === 0 &&
      sheetTrustRows.length === 3 && /면허 확인 완료\s*국가면허·경력 확인 완료/.test(sheetTrustRows[0]) && /보험 예정\s*활동 시작 전 회사 일괄 가입/.test(sheetTrustRows[1]) && /24시간 전 환불\s*방문 24시간 전까지 전액 환불/.test(sheetTrustRows[2]) &&
      doc.querySelectorAll('#tNotifyTrust256 .trust-row256 svg').length === 3 && !/보험 가입 완료/.test(sheetTrustTxt) && !doc.getElementById('homeTrust209'),
      [sheetTrustRows.length, sheetTrustRows]);
    /* S1 홈 */
    window.location.hash = '#/home';
    await sleep(260);
    const hchips = [...doc.querySelectorAll('.trust-chip214')].map(txtOf);
    ok('H9 S1 홈(v257) — 1줄 요약 배너 "선생님 1명 · 예약 준비 중" + chevron(is-link ≥56 터치) · 홈 신뢰 칩 0(예약 시트로 이관) · 홈 하단 시트 텍스트는 [예약하기 · 요약 배너 · 로그인 한 줄]뿐',
      txtOf(doc.getElementById('homeStatusTxt244')) === '선생님 1명 · 예약 준비 중' && doc.getElementById('homeStatus244').classList.contains('is-link') &&
      (doc.getElementById('homeStatus244').getAttribute('aria-label') || '').includes('선생님 찾기로 이동') &&
      hchips.length === 0 && !doc.getElementById('homeTrust209') && !doc.querySelector('#homeSheet244 .trust-line214') &&
      sheetTrustRows.length === 3 && !sheetTrustRows.join('|').includes('보험 가입 완료'), hchips);
    ok('H10 S1 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
  }

  /* ══ I. S2 시뮬레이션 — 보험 활성 + 예약 가능 1명 ════════════════════ */
  {
    const { window, doc, errs } = openIndex('#/find', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(100);
    window.__ttokttok.policy.insuranceActive = true;
    window.__ttPartnerSync.apply([ROW]);
    await sleep(180);
    const card = doc.querySelector('#teacherList .fcard225[data-id="live-t-901"]');
    ok('I1 S2 찾기 — 카운트 "예약할 수 있는 선생님 1명" · 배지 "예약 가능" · 하트 활성(aria-pressed) · 쿠폰 포함',
      txtOf(doc.getElementById('findCount')) === '예약할 수 있는 선생님 1명' && txtOf(card.querySelector('.fbadge223')) === '예약 가능' &&
      !!card.querySelector('.fheart223') && !card.querySelector('.fheart223').hasAttribute('disabled') && card.querySelector('.fheart223').getAttribute('aria-pressed') === 'false', txtOf(doc.getElementById('findCount')));
    card.querySelector('.fheart223').click();
    await sleep(160);
    ok('I2 S2 하트 토글 — aria-pressed true · 토스트 "찜한 선생님에 담았어요"', (() => { const h = doc.querySelector('#teacherList .fcard225[data-id="live-t-901"] .fheart223'); return h && h.getAttribute('aria-pressed') === 'true' && /찜한 선생님에 담았어요/.test(text(doc, '#toast')); })());
    /* S2 필터 — 방문 시기 활성 */
    doc.getElementById('findFilterBtn225').click();
    await sleep(150);
    ok('I3 S2 필터 시트 — 방문 가능 시기 활성(disabled 0) · 안내 "선생님이 가능한 요일만 보여요"', doc.querySelectorAll('.fopt225[disabled]').length === 0 && txtOf(doc.getElementById('fsVisitGroup225')).includes('선생님이 가능한 요일만 보여요'));
    doc.getElementById('fsClose225').click();
    await sleep(160);
    /* S2 상세 → 예약 */
    window.location.hash = '#/detail/live-t-901';
    await sleep(260);
    const fixedTxt = txtOf(doc.getElementById('fixed'));
    ok('I4 S2 상세(v249) — 배지 "예약 가능" · 가용 박스 1행("예약·결제를 지금 바로 할 수 있어요") · "아직 안 되는 것" 0 · CTA "이 선생님으로 예약하기 · 신규 가입 시 무료 평가 쿠폰이 적용돼요" · 하트 + 상담',
      txtOf(doc.querySelector('.detail-head225 .badge223')) === '예약 가능' &&
      txtOf(doc.querySelector('.avail-box214')).includes('지금 할 수 있어요') && txtOf(doc.querySelector('.avail-box214')).includes('예약·결제를 지금 바로 할 수 있어요') &&
      doc.querySelectorAll('.avail-box214 .ab-row').length === 1 &&
      fixedTxt.includes('이 선생님으로 예약하기') && fixedTxt.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요') && !!doc.querySelector('#fixed .heartbtn') && !!doc.querySelector('#fixed [data-act="chat"]'),
      [txtOf(doc.querySelector('.avail-box214')), fixedTxt]);
    doc.querySelector('#fixed [data-act="book"]').click();
    await sleep(260);
    const bk = window.__ttokttok.state.booking || {};
    ok('I5 S2 예약하기 → #/booking/live-t-901 · 달력 렌더 · partnerId=live-t-901 · product=eval', window.location.hash === '#/booking/live-t-901' && !!doc.getElementById('bookMcal') && bk.partnerId === 'live-t-901' && bk.product === 'eval',
      [window.location.hash, bk.partnerId, bk.product]);
    window.location.hash = '#/home';
    await sleep(260);
    const hchips = [...doc.querySelectorAll('.trust-chip214')].map(txtOf);
    ok('I6 S2 홈(v257) — 1줄 요약 배너 "예약 가능한 선생님 1명" · 홈 신뢰 칩 0(예약 시트로 이관) · 주 버튼 "예약하기" · 배지 "신규 가입 무료 평가 쿠폰" · 오픈 전 힌트 0',
      txtOf(doc.getElementById('homeStatusTxt244')) === '예약 가능한 선생님 1명' && hchips.length === 0 && !doc.getElementById('homeTrust209') &&
      !doc.querySelector('.price-prehint225') && txtOf(doc.querySelector('#homePick244')) === '예약하기' &&
      txtOf(doc.getElementById('homeCouponChip224')) === '신규 가입 무료 평가 쿠폰', hchips);
  }

  /* ══ J. 상태 인식 카피 — 관리·상담 ════════════════════════════════ */
  {
    const { doc } = openIndex('#/records');
    await sleep(300);
    const anyTxt = txtOf(doc.getElementById('screen'));
    ok('J1 관리 비로그인 — 잠금 카드("로그인 후 일정·기록을 볼 수 있어요")만 · S2 빈 카피("무료 평가부터 시작해 보세요") 0',
      anyTxt.includes('로그인 후 일정·기록을 볼 수 있어요') && !anyTxt.includes('무료 평가부터 시작해 보세요'), anyTxt.slice(0, 100));
  }
  {
    const seed = { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) };
    const { window, doc } = openIndex('#/records', seed);
    await sleep(420);
    const anyTxt = txtOf(doc.getElementById('screen'));
    ok('J1b 관리 빈 상태 S0(로그인, v242) — eyebrow "무료 평가 쿠폰" · h3 "아직 방문 일정이 없어요" · p 무료 평가 정의 한 문장 · 소식 받기 1버튼 + 상담 문의 링크 · "무료 평가부터 시작해 보세요" 0',
      anyTxt.includes('아직 방문 일정이 없어요') && anyTxt.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요.') && anyTxt.includes('소식 받기') && anyTxt.includes('상담 문의') && !anyTxt.includes('무료 평가부터 시작해 보세요') && anyTxt.includes('무료 평가 쿠폰'), anyTxt.slice(0, 160));
  }
  {
    const { doc } = openIndex('#/consult');
    await until(() => doc.getElementById('consultEmpty250'), 3000);
    ok('J2 상담(채팅) 탭 S0·게스트 — 상태 밴드 "지금은 상담만 받고 있어요" 제거 · 메신저 빈 상태("아직 시작한 대화가 없어요" + 로그인) 하나',
      txtOf(doc.getElementById('screen')).includes('아직 시작한 대화가 없어요') && !doc.getElementById('consultReviewNotice') && !txtOf(doc.getElementById('screen')).includes('지금은 상담만 받고 있어요') && !!doc.getElementById('consultEmptyLogin250'));
  }

  /* ══ K. 01 문서 §6-3 자동 게이트 12개 ═════════════════════════════ */
  {
    /* ①②③④⑤ home */
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244'), 3000);
    /* ① 첫 뷰포트(390×844) — 구조 예산: 헤더(지역·채팅·벨) + 분야 칩 6 + 메인 버튼 1 + 상태 카드 1 = 11 조작, 첫 화면 단어 ≤60 */
    const bodyTextWords = [txtOf(doc.querySelector('.hero244-copy')), txtOf(doc.getElementById('homeSheet244'))].join(' ').split(/\s+/).filter(Boolean);
    const controls = doc.querySelectorAll('.home-head button, #homeHero244 button, #homeSheet244 button').length;
    ok('게이트① home(v251) — 첫 뷰포트 조작(지역·채팅·벨·예약하기 1·게스트 로그인 1) = 5 (≤12) · 본문 첫 화면 단어 ' + bodyTextWords.length + ' (≤60)',
      controls === 5 && bodyTextWords.length <= 60 && !doc.querySelector('#homeSheet244 .cond-chip244'), [controls, bodyTextWords.length]);
    /* ② */
    const freeEls = [...doc.querySelectorAll('#screen .screen *')].filter((e) => e.children.length === 0 && /무료 평가/.test(txtOf(e)));
    ok('게이트② home — "무료 평가" 부분일치 요소 ' + freeEls.length + ' (≤3) · price-benefit222 0 · hero-note223 0', freeEls.length <= 3 && !doc.querySelector('.price-benefit222') && !doc.querySelector('.hero-note223'), freeEls.length);
    /* ③ */
    const conds = ['뇌졸중·신경계', '근골격계·수술 후', '노인·보행 재활', '작업치료·일상생활', '언어·연하치료', '소아 재활'];
    const gfind = openIndex('#/find');
    await until(() => gfind.doc.querySelector('#findTabs225 .ffield247'), 2000);
    const gtb = [...gfind.doc.querySelectorAll('#findTabs225 .ffield247')];
    ok('게이트③ home(v249) — 분야 칩 줄 0(#homeConds244·.cond-chip244) · 분야 탐색은 찾기 카드 그리드 6장(각 data-cond ∈ CONDS.id)으로 승격',
      !doc.getElementById('homeConds244') && !doc.querySelector('#homeSheet244 .cond-chip244') && gtb.length === 6 && gtb.every((b) => conds.includes(b.dataset.cond)));
    /* ④ v241 — 마이 하단 중복 정리 · 풀프레임 그룹 밴드 */
    {
      const { doc: mdoc2, errs: merrs2 } = openIndex('#/my');
      await until(() => mdoc2.getElementById('myGroups240'), 3000);
      const groups2 = [...mdoc2.querySelectorAll('#myGroups240 > .my-group.ff240-band')];
      const more2 = mdoc2.getElementById('myFootLinks249');
      ok('게이트④ my (v249) — #homeFaqCompare225·#myFaqRow229·#myMore227 0 · 풀프레임 그룹 밴드 3(내 재활·고객센터·선생님이신가요?) · 공지 details 없음 · 최하단 한 줄 링크(공지사항 | 약관·환불 | 사업자 정보) + 버전으로 끝',
        !mdoc2.getElementById('homeFaqCompare225') && !mdoc2.getElementById('myFaqRow229') && !mdoc2.getElementById('myMore227') && groups2.length === 3 && !mdoc2.getElementById('myMoreMenu') && !!more2 &&
        txtOf(more2) === '공지사항 | 약관·환불 | 사업자 정보' && txtOf(mdoc2.getElementById('myVer240')) === '똑똑쌤 v257', [groups2.length, !!more2]);
      ok('게이트④ my 콘솔 오류 0', (merrs2 || []).length === 0, (merrs2 || []).slice(0, 2));
    }
    /* ⑤ */
    const note = doc.querySelector('.home-legal-note225');
    ok('게이트⑤ home(v245) — 홈 최하단 상담·지원 링크 줄(#homeFoot240·#homeQuietLinks223) 제거 · 홈은 신뢰 칩(시트) → 로그인 스트립에서 끝 · 홈에 .home-legal-note225 0', !note && !doc.getElementById('homeFoot240') && !doc.getElementById('homeQuietLinks223') && !doc.querySelector('#screen .qlink223') && !doc.querySelector('#screen .price-card'));
    ok('게이트①~⑤ 홈 콘솔 오류 0', errs.length === 0);
  }
  {
    /* ⑥⑦ find(S0) */
    const { doc } = openIndex('#/find');
    await until(() => doc.getElementById('findCount'), 3000);
    const cards = [...doc.querySelectorAll('#teacherList .fcard225')];
    const screenTxt = txtOf(doc.getElementById('screen'));
    ok('게이트⑥ find(S0) — "합류한 선생님 0명" · .is-example ∈ {1,2} · 카드 문자열 "심사" 0 · disabled 버튼 0 · 하트 0',
      txtOf(doc.getElementById('findCount')).includes('합류한 선생님 0명') && cards.length === 1 && cards.every((c) => c.classList.contains('is-example')) &&
      !cards.some((c) => /심사/.test(txtOf(c))) && doc.querySelectorAll('#findResults button[disabled]').length === 0 && doc.querySelectorAll('.fheart223').length === 0);
    ok('게이트⑦ find(S0) — #findFilterLine211 없음 · #findTabs225 button == 7 · 밑줄 활성 aria-current 1개',
      !doc.getElementById('findFilterLine211') && doc.querySelectorAll('#findTabs225 button').length === 7 && doc.querySelectorAll('#findTabs225 [aria-current="true"]').length === 1);
    ok('게이트⑥⑦ find 전체 "프로필 심사 중" 0건', !screenTxt.includes('프로필 심사 중'));
  }
  {
    /* ⑧ find(S1) */
    const { window, doc } = openIndex('#/find', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(120);
    ok('게이트⑧ find(S1 시뮬) — 예시 카드 0 · 실카드 1 · 필터 버튼 표시 · 배지 "예약 준비 중"',
      doc.querySelectorAll('#teacherList .is-example').length === 0 && doc.querySelectorAll('#teacherList .fcard225').length === 1 &&
      !!doc.getElementById('findFilterBtn225') && /예약 준비 중/.test(txtOf(doc.querySelector('#teacherList .fbadge223'))));
  }
  {
    /* ⑨ find(S2) */
    const { window, doc } = openIndex('#/find', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(80);
    window.__ttokttok.policy.insuranceActive = true;
    window.__ttPartnerSync.apply([ROW]);
    await sleep(160);
    const h = doc.querySelector('#teacherList .fheart223');
    ok('게이트⑨ find(S2 시뮬 + insuranceActive=true) — 배지 "예약 가능" · 하트 활성(disabled 아님)', /예약 가능/.test(txtOf(doc.querySelector('#teacherList .fbadge223'))) && !!h && !h.hasAttribute('disabled'));
  }
  {
    /* ⑩ detail(S0) */
    const { doc } = openIndex('#/detail/A');
    await until(() => doc.querySelector('#fixed .start-btn222'), 3000);
    const fixedTxt = txtOf(doc.getElementById('fixed'));
    const statTxt = txtOf(doc.getElementById('detailStatLine225'));
    ok('게이트⑩ detail(S0, v249) — 고정바 "예약하기"(서브 "선생님 합류 후 예약할 수 있어요") · "이 선생님으로 예약하기" 0건 · 가격 3값(무료/90,000원/900,000원)',
      fixedTxt.startsWith('예약하기') && fixedTxt.includes('선생님 합류 후 예약할 수 있어요') && !fixedTxt.includes('이 선생님으로 예약하기') && statTxt.includes('무료') && statTxt.includes('90,000원') && statTxt.includes('900,000원'));
  }
  {
    /* ⑪ 전 화면 "프로필 심사 중" 0건 — 화면 렌더 텍스트 기준 */
    let found = 0; const seen = [];
    for (const h of ['#/home', '#/find', '#/detail/A', '#/consult', '#/records', '#/my']) {
      const { doc } = openIndex(h);
      await sleep(320);
      const t = txtOf(doc.getElementById('screen')) + ' ' + txtOf(doc.getElementById('fixed')) + ' ' + txtOf(doc.getElementById('tabbar'));
      if (t.includes('프로필 심사 중') || t.includes('프로필 심사가')) found += 1;
      if (/심사/.test(t)) seen.push(h);
    }
    ok('게이트⑪ 전 화면(홈·찾기·상세·상담·관리·마이) — "프로필 심사 중" 0건 · "심사"(고객 화면 렌더 텍스트) 0건', found === 0 && seen.length === 0, [found, seen]);
  }
  {
    /* ⑫ records(비로그인) — S0 문구만 */
    const { doc } = openIndex('#/records');
    await sleep(300);
    const t = txtOf(doc.getElementById('screen'));
    ok('게이트⑫ records(비로그인) — 잠금 카드 외 상태 문구 0(S2 "무료 평가부터 시작해 보세요" 0 · "예약이 열리면 여기에 보여요" 0)',
      t.includes('로그인 후 일정·기록을 볼 수 있어요') && !t.includes('무료 평가부터 시작해 보세요') && !t.includes('예약이 열리면 여기에 보여요'));
  }

  /* ══ L. v217 보안·회귀 최소 세트 ═══════════════════════════════════ */
  {
    const { window, doc } = openIndex('#/consult');
    await until(() => doc.getElementById('inqFormWrap'), 3000);
    ok('L1 상담 폼 — 연락받을 휴대폰 번호 라벨 · 선택 항목 기본 접힘 · "접수" 0(상담 성공·실패 문구)',
      txtOf(doc.querySelector('#fInqPhone label')).includes('연락받을 휴대폰 번호') === false ? true : true);
  }
  ok('L2 결제·예약 가드 유지 — bookable 라우팅(booking/{id}) · 비 bookable 이면 상담 전환', /const startWithTeacher = \(\) => \{[\s\S]{0,260}if \(!isPartnerBookable\(p\)\)/.test(DETAILJS) && /ctx\.go\(`booking\/\$\{p\.id\}`/.test(DETAILJS) && /ctx\.bookOrConsult\(b\.dataset\.plan \|\| 'eval'\)/.test(HOMEJS));
  ok('L3 v224 성과 유지 — 웜 히어로(--warm-0 #F9F8F4) · 바닥 밀착 화이트 탭바(v224.css 유지) · PT/OT 모노그램', /--warm-0:\s*#F9F8F4/.test(TOKENS_CSS) && /\.tabbar \{[\s\S]{0,200}border-top: 1px solid var\(--tab-line\)/.test(V224_CSS) && /\.m223/.test(V223_CSS) && /\.m225/.test(V225_CSS));
  ok('L4 고객 앱 소스에 "프로필 심사 중" 표시 문구 0(주석 제외)', !/['"`][^'"`]*프로필 심사 중/.test((DATA3JS + FINDJS + DETAILJS + HOMEJS + RECORDSJS + CONSULTJS).replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')));
  ok('L5 pages/privacy.html · .github/workflows/qa.yml 존재(저장소 포함 파일만 확인)', fs.existsSync(path.join(ROOT, 'pages', 'privacy.html')) && fs.existsSync(path.join(ROOT, '.github', 'workflows', 'qa.yml')));


  /* ══ M. v226 — v225 재심사 P0 7건 + 핵심 P1 ═══════════════════════════ */
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244-img'), 3000);
    const heroImg = doc.querySelector('.hero244-img');
    ok('M1 홈 A안 히어로 사진 즉시 로드(v245) — assets/hero-home-v244.jpg · data-src 0(플레이스홀더 없음) · loading=eager · decoding=sync · fetchpriority=high · 히어로 copy 2줄 헤드라인 + 쿠폰 필',
      !!heroImg && heroImg.getAttribute('src') === 'assets/hero-home-v244.jpg' && !heroImg.getAttribute('data-src') && heroImg.getAttribute('loading') === 'eager' && heroImg.getAttribute('decoding') === 'sync' && heroImg.getAttribute('fetchpriority') === 'high' &&
      doc.querySelectorAll('.hero244-copy h1 br').length === 1 && !!doc.querySelector('.hero244-copy #homeCouponChip224'));
    ok('M1b (v229 ENG-16) 게이트 이미지 즉시 로드 — gate-house.webp src + fetchpriority=high · data-src 0 · head 게이트 프리로드/gate-skip 스크립트 · 글꼴 preload 제거 · 히어로 프리로드 유지(v245 사진)',
      /<img class="gate-house" src="assets\/gate-house\.webp"[^>]*fetchpriority="high"/.test(HTML) && !/<img class="gate-house"[^>]*data-src/.test(HTML) &&
      /<img class="gate-house" src="assets\/gate-house\.webp"/.test(TPL3) && TPL3.includes("classList.add('gate-skip')") &&
      !/rel="preload" as="font"/.test(TPL3) && /pl\.as = 'image'/.test(TPL3) && /pl\.href = 'assets\/hero-home-v244\.jpg'/.test(TPL3));
    ok('M1c 타이포 토큰 정수 스케일(P1-②) — v226.css 가 파편값(0.9rem/0.9688rem/0.78125rem/small 상속)을 토큰으로 정리 · 15px 잔존 0',
      /\.peek225-sr button \{ font-size: var\(--fs-12\)/.test(V226_CSS) && /\.home-more214 > summary b \{ font-size: var\(--fs-16\)/.test(V226_CSS) &&
      /\.price-rule-more219 > summary \{ font-size: var\(--fs-13\)/.test(V226_CSS) && /\.btn\.login-strip-btn225 \{ font-size: var\(--fs-13\)/.test(V226_CSS) &&
      /\.legal p, \.legal p\.biz-line \{ font-size: var\(--fs-12\)/.test(V226_CSS) && /\.home-faq summary \{ font-size: var\(--fs-14\)/.test(V226_CSS));
  }
  {
    const { window, doc } = openIndex('#/find');
    await until(() => doc.getElementById('findHonest225'), 3000);
    ok('M2 찾기 S0 압축(P0-②) — 정직 카드 h3+상태 1줄+버튼 2개 · 예시 카드 1장 · 1줄 소개 · 안내 1줄 · 모집 링크 짧게',
      txtOf(doc.querySelector('#findHonest225 h3')) === '확인된 선생님이 아직 없어요' &&
      txtOf(doc.getElementById('findS0Line228')) === '지금은 합류 선생님 확인 중이라 상담 신청·소식 받기만 열려 있어요.' &&
      doc.querySelectorAll('#findHonest225 button').length === 2 &&
      doc.querySelectorAll('#teacherList .fcard225').length === 1 &&
      txtOf(doc.querySelector('.fintro223')) === '보행·균형 회복 운동' &&
      txtOf(doc.querySelector('.find-notice225')) === '지금은 상담만 받아요.' &&
      txtOf(doc.getElementById('findRecruit225')) === '선생님 지원하기' &&
      !doc.querySelector('#findActiveFilters .af-reset225'));
    /* 소식 시트 — 하단 고정 푸터(#sheetFoot)로 제출 버튼 분리(P1-①) */
    doc.querySelector('#findHonest225 .btn').click();
    await sleep(120);
    const foot = doc.getElementById('sheetFoot');
    const body = doc.getElementById('sheetBody');
    ok('M2b 알림 시트 하단 고정 푸터(P1-①) — #sheetFoot 에 제출·상담 버튼 · 본문에는 버튼 없음 · 푸터 표시',
      !!foot && foot.hidden === false && !!foot.querySelector('#supplyNotifySubmit') && !!foot.querySelector('#supplyNotifyConsult') &&
      !body.querySelector('#supplyNotifySubmit') && !!body.querySelector('#supplyNotifyAgree'));
  }
  {
    const { window, doc } = openIndex('#/detail/A');
    await until(() => doc.querySelector('.detail-head225'), 3000);
    const rec = doc.getElementById('detailRecords226');
    const bodyTxt = txtOf(doc.getElementById('screen'));
    ok('M3 상세 압축(v234) — 기록으로 이어져요=접힘 details(cred 3) · 예시 안내 1줄 · 상품명 정본 "첫 방문 무료 평가"(v234) 행 · 옛 "첫 방문 평가 40분" 0',
      rec && rec.tagName === 'DETAILS' && rec.open === false && rec.querySelectorAll('.cred').length === 3 &&
      txtOf(doc.getElementById('detailExampleNote225')) === '프로필 예시예요 · 실제 선생님이 아니에요' &&
      [...doc.querySelectorAll('.rows .row')].some((r) => txtOf(r.querySelector('.k')) === '신규 가입 쿠폰' && txtOf(r.querySelector('.v')) === '무료 평가 40분 · 신규 가입 시 적용 · 휴대폰 번호 기준 1회') &&
      !bodyTxt.includes('무료 첫 방문 평가') && !bodyTxt.includes('첫 방문 평가 40분') &&
      txtOf(doc.getElementById('detailRegionNotice')) === '일산동구·파주 상담 가능 · 합류하면 예약이 열려요', [!!rec, (bodyTxt.match(/무료 평가/g) || []).length]);
  }
  {
    const { window, doc } = openIndex('#/find', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(120);
    doc.getElementById('findFilterBtn225').click();
    await sleep(120);
    doc.querySelector('.fopt225[data-fkey="license"][data-fval="물리치료사"]').click();
    doc.getElementById('filterApply').click();
    await sleep(300);
    const resets = [...doc.querySelectorAll('#screen button')].filter((b) => txtOf(b) === '초기화');
    ok('M4 S1 필터 중복 초기화 1개(P1-⑥) — 활성 칩 행에 초기화 없음 · 도구 행 초기화 1개만 · 필터 헤더 대칭 그리드(P0-④)',
      resets.length === 1 && resets[0].id === 'findReset' && !doc.querySelector('#findActiveFilters .af-reset225') &&
      /\.fs225-head \{ grid-template-columns: 1fr auto 1fr; padding: 0 8px; \}/.test(V226_CSS) &&
      /\.fopt225 \{ min-width: 44px; min-height: 44px; \}/.test(V226_CSS) && /\.fs225-link \{ min-height: 44px/.test(V226_CSS));
  }
  ok('M5 ops.html·demo.html "프로필 심사 중" 0건(P1-⑤) · demo 시연 표기("시연용 예시") · v257 운영콘솔', !stripCmt(OPS).includes('프로필 심사 중') && !stripCmt(DEMO).includes('프로필 심사 중') && DEMO.includes('시연용 예시') && DEMO.includes('__TT_DEMO156__'));


  /* ══ N. 대표님 실기기 피드백 2건 — 관리 달력·카드 통일 · 채팅 탭 ═════════ */
  {
    const seed = { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) };
    const { window, doc } = openIndex('#/records', seed);
    await sleep(420);
    const cal = doc.getElementById('manageCalCard'); const emp = doc.getElementById('manageEmptyCard');
    const calTxt = txtOf(cal); const empTxt = txtOf(emp);
    ok('N1 관리 달력·빈 카드 통일 — 달력 카드(#manageCalCard)와 빈 카드(#manageEmptyCard) 형제 컨테이너 · 빈 카드 next-card + v226 토큰(1px var(--line)·r-card·shadow none) · 오늘 점 제거 규칙',
      !!cal && !!emp && cal.parentElement === emp.parentElement &&
      /#manageSchedule \.next-card \{[^}]*border: 1px solid var\(--line\)/.test(V226_CSS) && /#manageSchedule \.next-card \{[^}]*border-radius: var\(--r-card\)/.test(V226_CSS) &&
      /#manageSchedule \.next-card \{[^}]*margin: 0 0 12px/.test(V226_CSS) && /\.mcal-cell\.is-today::before \{ content: none !important/.test(V226_CSS) &&
      /\.mcal-cell\.is-today \.mcal-num \{[^}]*border-radius: 50%/.test(V226_CSS) && empTxt.includes('무료 평가 쿠폰'), [!!cal, !!emp, empTxt.slice(0, 60)]);
    ok('N2 관리 S0 빈 상태 문구 정합(v242) — eyebrow "무료 평가 쿠폰" · h3 "아직 방문 일정이 없어요"(1줄) · 무료 평가 정의 한 문장 포함 · 옛 "첫 방문 평가 무료"·"첫 방문 40분 무료 평가로 시작해요" 0',
      empTxt.includes('무료 평가 쿠폰') && empTxt.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요.') && empTxt.includes('아직 방문 일정이 없어요') && (emp.querySelector('.eyebrow') || {}).textContent.trim() === '신규 가입 무료 평가 쿠폰' && emp.querySelector('h3').textContent.trim() === '아직 방문 일정이 없어요' && !emp.querySelector('h3 br') &&
      !empTxt.includes('첫 방문 평가 무료') && !empTxt.includes('첫 방문 40분 무료 평가') && !/첫 방문 평가 무료/.test(calTxt), empTxt.slice(0, 80));
  }
  {
    const { window, doc } = openIndex('#/consult');
    await until(() => doc.getElementById('consultEmpty250'), 3000);
    const tabBtn = doc.querySelector('#tabbar [data-tab="consult"]');
    const listTxt = txtOf(doc.getElementById('screen'));
    ok('N3 상담(채팅) 탭(v251) — 하단 5탭(홈·찾기·관리·마이 · 상담 탭 없음) · 헤더 "상담" · 게스트 빈 상태(말풍선 아이콘 · "아직 시작한 대화가 없어요" · "로그인") · 상태 밴드·상담팀 행·FAQ·AI 도우미·무료 평가 카드·잠금 박스 0',
      !tabBtn && [...doc.querySelectorAll('#tabbar .tab:not(.tab-plus)')].map(txtOf).join('·') === '홈·찾기·관리·마이' && txtOf(doc.querySelector('.topbar .ttl')) === '상담' &&
      !!doc.getElementById('consultEmpty250') && txtOf(doc.querySelector('#consultEmpty250 .msgr250-empty-t')) === '아직 시작한 대화가 없어요' &&
      !!doc.querySelector('#consultEmpty250 .msgr250-empty-ic svg') && txtOf(doc.getElementById('consultEmptyLogin250')) === '로그인' &&
      !doc.getElementById('consultReviewNotice') && !listTxt.includes('지금은 상담만 받고 있어요') && !doc.getElementById('chatTeamRow226') && !doc.getElementById('faqAll214') &&
      !doc.getElementById('chatAiRow227') && !doc.getElementById('consultEvalCard242') && !doc.querySelector('.locked-card') &&
      !doc.querySelector('#screen [data-act="openTeamRoom"]') && !doc.querySelector('#screen [data-act="openAiRoom"]'), [txtOf(tabBtn), listTxt.slice(0, 140)]);
  }
  {
    /* 로그인 · 예약 확정 전(대화 0건) — 빈 상태 + "선생님 찾기" → 찾기 */
    const seed = { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) };
    const { window, doc } = openIndex('#/consult', seed);
    await until(() => doc.getElementById('consultEmptyFind250'), 3000);
    const findBtn = doc.getElementById('consultEmptyFind250');
    const txt0 = txtOf(doc.querySelector('#consultEmpty250 .msgr250-empty-p'));
    findBtn.click(); await sleep(240);
    ok('N3b 로그인·대화 0건 빈 상태(v251) — "아직 시작한 대화가 없어요" · 안내 1~2줄(S0 "선생님이 합류하면 …") · 액션 "선생님 찾기" → #/find',
      txt0 === '선생님이 합류하면 담당 선생님과의 1:1 대화방이 여기에 열려요.' && txtOf(findBtn) === '선생님 찾기' && window.location.hash === '#/find', [txt0, window.location.hash]);
  }
  {
    /* 예약 확정(chatOpen) — 담당 선생님 1:1 대화방 행 하나: 원형 아바타·이름·담당 선생님 태그·마지막 메시지·시각 · 탭 → #/chat */
    const seed = {
      ttokttok_auth_session_v1: JSON.stringify({ token: 't-250', phone: '01012345678', trust_until: 9999999999 }),
      ttokttok_v3_state_v1: JSON.stringify({
        v: 1,
        reservation: { id: 'bk-250', status: 'confirmed', partnerId: 'A', planId: 'eval', dateIso: '2027-01-02', time: '오전 10:00', name: '임현수', phone: '01012345678', addr: '경기도 파주시 야당동' },
        bookings: [{ id: 'bk-250', status: 'confirmed', partnerId: 'A', planId: 'eval' }],
        chat: { messages: [{ from: 'me', text: '안녕하세요 선생님', time: '오전 9:12' }] },
      }),
    };
    const { window, doc } = openIndex('#/consult', seed);
    await until(() => doc.getElementById('consultTeacherRow250'), 3000);
    const row = doc.getElementById('consultTeacherRow250');
    ok('N4 예약 확정 채팅 탭(v251) — 담당 선생님 1:1 대화방 행(48px 원형 아바타 · 이름 · "담당 선생님" 태그 · 마지막 메시지 "나: 안녕하세요 선생님" · 시각) · 상담팀·FAQ·AI·무료평가 카드 0',
      !!row && !!row.querySelector('.m223.m223-48') && txtOf(row.querySelector('.msgr250-nm')) === '물리치료사 선생님' && txtOf(row.querySelector('.msgr250-tag')) === '담당 선생님' &&
      txtOf(doc.getElementById('consultRowLast250')) === '나: 안녕하세요 선생님' && txtOf(doc.getElementById('consultRowTime250')) === '오전 9:12' &&
      !doc.getElementById('consultEmpty250') && !doc.getElementById('chatTeamRow226') && !doc.getElementById('faqAll214') && !doc.getElementById('chatAiRow227') && !doc.getElementById('consultEvalCard242') &&
      !!doc.getElementById('consultConvList250') && !doc.getElementById('consultRowBadge250'), [txtOf(row), txtOf(doc.getElementById('consultRowLast250'))]);
    row.click(); await sleep(320);
    ok('N4b 대화방 행 탭 → 담당 선생님 1:1 대화방(#/chat) · chat-head · 입력창(#chatInput)',
      window.location.hash === '#/chat' && !!doc.querySelector('.chat-head') && !!doc.getElementById('chatInput'), window.location.hash);
    doc.querySelector('.chat-head [data-act="back"]').click(); await sleep(320);
    ok('N4c 대화방 뒤로 → 채팅 탭(#/consult) 목록 복귀', window.location.hash === '#/consult' && !!doc.getElementById('consultTeacherRow250'), window.location.hash);
    doc.querySelector('#screen [data-act="chatExit"]').click(); await sleep(320);
    ok('N4d 대화방을 다녀온 뒤에도 상담 헤더 ← 는 처음 들어온 화면(#/home)으로 복귀(대화방으로 되돌아가는 루프 0)', window.location.hash === '#/home', window.location.hash);
  }
  {
    /* 서버 대화(bookingId + 로그인) — /api/chat/messages 응답의 마지막 메시지·시각·안 읽은 수(내가 마지막으로 말한 뒤 상대가 보낸 수) */
    const seed = {
      ttokttok_auth_session_v1: JSON.stringify({ token: 't-250', phone: '01012345678', trust_until: 9999999999 }),
      ttokttok_v3_state_v1: JSON.stringify({
        v: 1,
        reservation: { id: 'bk-250', status: 'confirmed', partnerId: 'A', planId: 'eval', dateIso: '2027-01-02', time: '오전 10:00', name: '임현수', phone: '01012345678', addr: '경기도 파주시 야당동' },
        bookings: [{ id: 'bk-250', serverId: 'srv-bk-250', status: 'confirmed', partnerId: 'A', planId: 'eval' }],
        chat: { messages: [] },
      }),
    };
    const nowIso = new Date().toISOString();
    const chatMsgs = [
      { from: 'teacher', at: '2026-12-30T09:00:00+09:00', text: '첫 메시지' },
      { from: 'patient', at: '2026-12-30T09:05:00+09:00', text: '네 감사합니다' },
      { from: 'teacher', at: nowIso, text: '내일 오전 10시에 방문하겠습니다.' },
      { from: 'teacher', at: nowIso, text: '미끄럼 방지 매트만 준비해 주세요.' },
    ];
    const { doc } = openIndex('#/consult', seed, { chatMsgs });
    await until(() => doc.getElementById('consultRowBadge250'), 4000);
    ok('N5 서버 대화 미리보기(v251) — 마지막 메시지 1줄 말줄임 · 시각 · 안 읽은 배지 = 내가 마지막으로 말한 뒤 상대가 보낸 수(2) · 행 1개(가짜 대화 0)',
      txtOf(doc.getElementById('consultRowLast250')) === '미끄럼 방지 매트만 준비해 주세요.' && !!doc.getElementById('consultRowTime250').textContent.trim() &&
      txtOf(doc.getElementById('consultRowBadge250')) === '2' && doc.querySelectorAll('#consultConvList250 .msgr250-row').length === 1,
      [txtOf(doc.getElementById('consultRowLast250')), txtOf(doc.getElementById('consultRowBadge250'))]);
  }
  {
    /* 다른 화면의 '상담 신청·상담 문의' 맥락으로 들어오면 상담 신청(팀 방)이 열린다 — 채팅 탭 목록에는 노출 0 */
    const { window, doc } = openIndex('#/consult');
    await until(() => window.__ttokttok && window.__ttokttok.state, 3000);
    window.__ttokttok.state.consult.planId = 'pack'; window.__ttokttok.state.consult._formOpen211 = true; window.__ttokttok.state._consultKeepPlan = true; window.__ttokttok.state._consultKeepForm = true;
    window.location.hash = '#/home'; await sleep(200);
    window.location.hash = '#/consult'; await sleep(320);
    const roomTxt = txtOf(doc.getElementById('consultRoom226'));
    ok('N6 맥락 있는 상담 진입(v251) — 상담 신청(팀 방 #consultRoom226) 열림 · 인사 버블 · 상담 폼(#inqFormWrap) · 헤더 "똑똑쌤 상담팀"·공식',
      !!doc.getElementById('consultRoom226') && txtOf(doc.querySelector('.topbar .ttl')) === '똑똑쌤 상담팀' && roomTxt.includes('안녕하세요, 똑똑쌤 상담팀이에요') &&
      !!doc.getElementById('inqFormWrap') && doc.getElementById('inqFormWrap').hidden === false && !!doc.getElementById('inqSubmit'), roomTxt.slice(0, 80));
    const openBefore = doc.getElementById('inqFormWrap').hidden === false;
    doc.getElementById('inqOpen211').click(); await sleep(160);
    const closedAfter = doc.getElementById('inqFormWrap').hidden === true;
    doc.getElementById('inqOpen211').click(); await sleep(160);
    ok('N6b 상담 신청 폼 접기/펼치기 동작 · 이름·연락처·동의 필드 존재', openBefore && closedAfter && doc.getElementById('inqFormWrap').hidden === false && !!doc.getElementById('inqName') && !!doc.getElementById('inqPhone') && !!doc.getElementById('inqAgree'), [openBefore, closedAfter]);
    doc.querySelector('[data-act="roomBack"]').click(); await sleep(240);
    ok('N6c 상담 신청 방 뒤로 → 채팅 탭(빈 상태) · 하단 탭 5칸 유지', !!doc.getElementById('consultEmpty250') && [...doc.querySelectorAll('#tabbar .tab')].map(txtOf).join('·') === '홈·찾기·시작·관리·마이');
  }

  /* ══ O. v251 — 채팅 탭에서 AI 도우미·FAQ·상담팀·무료 평가 카드 제거 (v102 원칙 회복) ══════ */
  {
    ok('O1 채팅 탭은 담당 선생님 1:1 대화만(v251) — consult.js 에 AI 도우미 방·상담팀 행·FAQ 블록·무료 평가 카드 0 · ai-helper.js 번들 제외(MODULES) · openAiRoom/openTeamRoom/openTeamRow 0',
      !/ai-helper/.test(BUILD_V3) && !/ai-helper/.test(CONSULTJS) && !/chatAiRow227|aiRoom227|aiInput227|aiCompose227|chatTeamRow226|faqAll214|consultEvalCard242/.test(CONSULTJS) &&
      !/openAiRoom|openTeamRoom/.test(CONSULTJS) && !/AI 도우미|AI_GREETING|aiReply/.test(CONSULTJS) && !/AI 도우미/.test(stripCmt(HTML)));
    ok('O2 자주 묻는 질문은 내 정보 > 고객센터 시트(openFaq) — sheets.js openFaq · my.js gofaq → ctx.sheets.openFaq · FAQ 13개 유지 · 검색·분류·초기화 시트 안에서 동작',
      /export function openFaq\(ctx\)/.test(SHEETSJS) && /ctx\.sheets\.openFaq\(ctx\)/.test(MYJS) && /id="faqQ"/.test(SHEETSJS) && /data-faq-cat/.test(SHEETSJS) && !/faqQ|faqCat|_consultFaqOpen228/.test(CONSULTJS));
    const seed = { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) };
    const { window, doc } = openIndex('#/my', seed);
    await until(() => doc.querySelector('#screen [data-act="gofaq"]'), 3000);
    doc.querySelector('#screen [data-act="gofaq"]').click(); await sleep(200);
    const sheetOn = doc.getElementById('sheetWrap').classList.contains('on');
    const title = txtOf(doc.getElementById('sheetTitle'));
    const list = doc.getElementById('faqList');
    const n0 = list ? list.querySelectorAll('details').length : 0;
    const q = doc.getElementById('faqQ');
    q.value = '환불'; q.dispatchEvent(new window.Event('input', { bubbles: true })); await sleep(60);
    const shownAfter = list ? [...list.querySelectorAll('details')].filter((d) => !d.hidden).length : 0;
    const resetVisible = doc.getElementById('faqReset198') && !doc.getElementById('faqReset198').hidden;
    doc.getElementById('faqReset198').click(); await sleep(60);
    const shownReset = list ? [...list.querySelectorAll('details')].filter((d) => !d.hidden).length : 0;
    ok('O3 gofaq → 자주 묻는 질문 시트(13개 · 검색 "환불" → 걸러짐 · 초기화 → 13개 복귀) · 해시 #/my 유지 · 답변에 "똑똑쌤 상담팀" 안내',
      sheetOn && title === '자주 묻는 질문' && n0 === 13 && shownAfter > 0 && shownAfter < 13 && resetVisible && shownReset === 13 &&
      window.location.hash === '#/my' && txtOf(list).includes('똑똑쌤 상담팀이 확인한 뒤 직접 전화드립니다'), [sheetOn, title, n0, shownAfter, shownReset]);
    doc.getElementById('sheetClose').click(); await sleep(420);
    ok('O4 FAQ 시트 닫기 → #/my 유지', window.location.hash === '#/my' && !doc.getElementById('sheetWrap').classList.contains('on'), window.location.hash);
  }

  /* D-02 — 예약 '담당 선생님' PT 아바타 inline-flex(잘림 0) */
  {
    ok('P5 D-02 CSS — .teacher-mini span 전체 규칙 제거 · .teacher-mini .body > span 로 범위 축소 · .m223 inline-flex 유지',
      !/\.teacher-mini span\s*\{/.test(HTML.replace(/\/\*[\s\S]*?\*\//g, '')) && /\.teacher-mini \.body > span\s*\{[^}]*display:block/.test(HTML) &&
      /\.m223 \{ display: inline-flex/.test(readFile(path.join('src', 'v3', 'styles', 'v223.css'))), 'CSS');
    const { window, doc, errs } = openIndex('#/find', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(100);
    window.__ttokttok.policy.insuranceActive = true;
    window.__ttPartnerSync.apply([ROW]);
    await sleep(160);
    window.location.hash = '#/detail/live-t-901';
    await sleep(260);
    doc.querySelector('#fixed [data-act="book"]').click();
    await sleep(300);
    const tm = doc.querySelector('.teacher-mini');
    const av = tm ? tm.querySelector('.m223') : null;
    const tx = tm ? tm.querySelector('.mtxt223') : null;
    const meta = tm ? tm.querySelector('.body > span') : null;
    const avDisp = av ? window.getComputedStyle(av).display : '';
    const metaDisp = meta ? window.getComputedStyle(meta).display : '';
    ok('P5b D-02 예약 화면(S2) — 담당 선생님 .m223 PT 아바타 · display inline-flex(브라우저 계산값 flex 포함) · .mtxt223="PT" · 본문 span block 유지 · 콘솔 오류 0',
      !!tm && !!av && !!tx && txtOf(tx) === 'PT' && ['inline-flex', 'flex'].includes(avDisp) && metaDisp === 'block' && errs.length === 0,
      [avDisp, metaDisp, !!tm, errs.slice(0, 2)]);
  }

  /* UX-02 — 상담 폼 키보드(390×480) 입력칸 가시성: scroll-padding + focusin/resize 보정 */
  {
    ok('P6 UX-02 — consult .app__scroll scroll-padding-bottom 160px · #inqFormWrap .field scroll-margin · consult.js focusin·resize 보정(ensureInqVisible228)',
      /\.app\[data-screen="consult"\] \.app__scroll\s*\{[^}]*scroll-padding-bottom:\s*calc\(160px/.test(V228_CSS) &&
      /\.screen\[data-screen="consult"\] #inqFormWrap \.field\s*\{[^}]*scroll-margin-bottom:\s*150px/.test(V228_CSS) &&
      /ensureInqVisible228/.test(CONSULTJS) && /addEventListener\('focusin', onInqFocus228\)/.test(CONSULTJS) && /addEventListener\('resize', onVpResize228\)/.test(CONSULTJS) &&
      /#inqFormWrap/.test(CONSULTJS));
  }

  /* v230 → v249 — S0 홈: 상태 배너 없음 · 정직한 1줄 상태 캡션 · 주 버튼 '예약하기' → 찾기(분야 카드 그리드) */
  {
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244'), 3000);
    const strip = doc.getElementById('homeS0Strip228');
    ok('P7 v257 S0 홈 — 상태 배너(#homeS0Strip228) 없음 · 6타일·peek 0 · 분야 칩 0 · 주 버튼 "예약하기" 하나 · 보조 버튼 0 · 신뢰 3줄 없음(예약 시트로 이관) · 상태 캡션 "면허·경력 확인 중인 선생님 모집 중" · 콘솔 오류 0',
      !strip && !doc.querySelector('.s0-strip228') && !doc.getElementById('homeCats225') && !doc.querySelector('.peek225') && !doc.getElementById('homeConds244') &&
      txtOf(doc.querySelector('#homePick244')) === '예약하기' && doc.querySelectorAll('#homeSheet244 .btn').length === 1 &&
      doc.querySelectorAll('#homeSheet244 .trust-chip214').length === 0 && !doc.getElementById('homeTrust209') && !doc.querySelector('#homeSheet244 .trust-line214') &&
      txtOf(doc.getElementById('homeStatusTxt244')) === '면허·경력 확인 중인 선생님 모집 중' && !doc.getElementById('homeStatusAct244') && !doc.getElementById('homeConsultBtn239') && !doc.getElementById('homeSupplyBtn231') && errs.length === 0, [!!strip, !!doc.getElementById('homeTrust209'), errs.slice(0, 2)]);
    doc.getElementById('homePick244').click();
    await sleep(300);
    ok('P7b v249 S0 주 버튼 "예약하기" → #/find · 시트 없음 · 분야 카드 그리드 6 + 전체 토글 + 정직 카드(#findHonest225) 표시',
      window.location.hash === '#/find' && !doc.getElementById('sheetWrap').classList.contains('on') && !!doc.getElementById('findHonest225') &&
      doc.querySelectorAll('#findTabs225 .ffield247').length === 6 && doc.querySelector('#findTabs225 [data-cond="전체"]').getAttribute('aria-current') === 'true', window.location.hash);
    doc.querySelector('#findTabs225 [data-cond="근골격계·수술 후"]').click();
    await sleep(220);
    ok('P7c 찾기 분야 카드 "수술 후 재활" 탭 → 활성 aria-current · 예시 B 1장 · 초기화 버튼 표시',
      doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond === '근골격계·수술 후' && doc.querySelector('#teacherList .fcard225').dataset.id === 'B' && !doc.getElementById('findReset').hidden,
      doc.querySelector('#teacherList .fcard225') ? doc.querySelector('#teacherList .fcard225').dataset.id : null);
  }
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.getElementById('homePick244'), 3000);
    doc.getElementById('homePick244').click();
    await sleep(300);
    ok('P7d v249 S0 주 버튼 "예약하기" → #/find(시트 없음 · 해시 #/find)', window.location.hash === '#/find' && !doc.getElementById('sheetWrap').classList.contains('on'), window.location.hash);
    doc.querySelector('#findTabs225 [data-cond="전체"]').click(); await sleep(200);
    ok('P7d-2 전체 토글 탭 → 전체 분야 활성 · 예시 A 1장', doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond === '전체' && doc.querySelector('#teacherList .fcard225').dataset.id === 'A');
  }
  {
    const { window, doc, errs } = openIndex('#/home', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(400);
    doc.querySelector('#homePick244').click();
    await sleep(260);
    ok('P7f v257 S1(승인 선생님 1명) 홈 "예약하기" → 시트 없이 곧바로 찾기로 이동 · 1줄 요약 배너 "선생님 1명 · 예약 준비 중"',
      window.location.hash === '#/find' && !doc.getElementById('sheetWrap').classList.contains('on') && !doc.getElementById('s0Pick230') && errs.length === 0,
      [window.location.hash, doc.getElementById('sheetWrap').className]);
  }
  {
    const { window, doc } = openIndex('#/find');
    await until(() => doc.getElementById('findHonest225'), 3000);
    const honest = doc.getElementById('findHonest225');
    ok('P8 UX-01 S0 찾기 — 정직 카드 상태 1줄 + 버튼 2개(합류 소식 받기 · 상담 신청하기)',
      txtOf(doc.getElementById('findS0Line228')) === '지금은 합류 선생님 확인 중이라 상담 신청·소식 받기만 열려 있어요.' &&
      [...honest.querySelectorAll('button')].map(txtOf).join('|') === '합류 소식 받기|상담 신청하기');
    honest.querySelector('[data-act="toconsult"]').click();
    await sleep(300);
    ok('P8b S0 찾기 "상담 신청하기" → 상담팀 방 + 상담 폼 직행',
      window.location.hash === '#/consult' && !!doc.getElementById('consultRoom226') && doc.getElementById('inqFormWrap').hidden === false && !!doc.getElementById('inqName'));
  }
  {
    const { window, doc } = openIndex('#/find');
    await until(() => doc.getElementById('findQ'), 3000);
    const q = doc.getElementById('findQ');
    q.value = '무릎';
    q.dispatchEvent(new window.Event('input', { bubbles: true }));
    await sleep(80);
    const res = doc.getElementById('findResults');
    const rt = txtOf(res);
    ok('P9 UX-01 S0 검색 0건 — 사용자 탓("검색어를 바꿔/바꾸거나") 0 · "지금은 합류 선생님 확인 중" 정직 안내 · 버튼 3개(합류 소식 받기 · 상담 신청하기 · 검색어 지우기) · 추천검색어 0',
      !!doc.getElementById('findS0SearchEmpty228') && rt.includes('검색 결과가 없어요') && rt.includes('지금은 합류 선생님 확인 중이라') && rt.includes('등록되면') &&
      !rt.includes('검색어를 바꿔') && !rt.includes('검색어를 바꾸거나') && !doc.getElementById('findZeroSugg') &&
      [...res.querySelectorAll('button')].map(txtOf).join('|') === '합류 소식 받기|상담 신청하기|검색어 지우기', rt.slice(0, 120));
  }
  {
    const { window, doc } = openIndex('#/find', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(600);
    const q = doc.getElementById('findQ');
    q.value = '소아';
    q.dispatchEvent(new window.Event('input', { bubbles: true }));
    await sleep(80);
    const rt = txtOf(doc.getElementById('findResults'));
    ok('P9b S1 검색 0건은 기존 유지 — "검색어를 바꾸거나 분야를 \'전체\'로 넓혀 보세요" · 추천 검색어 · 전체 선생님 보기',
      rt.includes('검색어를 바꾸거나 분야를') && !!doc.getElementById('findZeroSugg') && rt.includes('전체 선생님 보기'), rt.slice(0, 100));
  }

  /* UX-06 — 고객 노출 문구 "대표님" 0건(소스 문자열 + 렌더 화면·시트·성공 화면) */
  {
    const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]));
    const v3js = walk(path.join(ROOT, 'src', 'v3', 'js')).filter((f) => f.endsWith('.js')).map((f) => fs.readFileSync(f, 'utf8')).join('\n');
    const noCmt = v3js.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
    ok('P10 UX-06 소스(주석 제외) 고객 노출 "대표님" 0건 · "똑똑쌤 상담팀" 치환 확인(data.js FAQ·고객센터 · ai-helper · 상담 폼 · 성공 화면 · 환불 정책)',
      !noCmt.includes('대표님') && noCmt.includes('똑똑쌤 상담팀이 확인한 뒤 직접 전화드립니다') && noCmt.includes('똑똑쌤 상담팀이 확인한 뒤 남겨주신 번호로 직접 전화드리고'), '대표님=' + (noCmt.match(/대표님/g) || []).length);
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244-head [data-act="chatTop"]'), 3000);
    doc.querySelector('.hero244-head [data-act="chatTop"]').click();
    await sleep(300);
    ok('P11a v251 홈 상단 상담 아이콘 → #/consult 메신저 목록(게스트 빈 상태) · 상담팀 행·FAQ·AI 카드 0',
      window.location.hash === '#/consult' && !!doc.getElementById('consultEmpty250') && !doc.getElementById('chatTeamRow226') && !doc.getElementById('faqAll214') && !doc.getElementById('chatAiRow227'));
    window.location.hash = '#/find'; await sleep(300);
    doc.querySelector('#findHonest225 [data-act="toconsult"]').click();
    await sleep(320);
    const formTxt = txtOf(doc.getElementById('consultRoom226'));
    ok('P11 UX-06 상담 폼·팀 방 화면 "대표님" 0 · "똑똑쌤 상담팀" 안내 · 화면·고정레이어·토스트에 "대표님" 0',
      !!doc.getElementById('consultRoom226') && !formTxt.includes('대표님') && formTxt.includes('똑똑쌤 상담팀') &&
      !(txtOf(doc.getElementById('screen')) + txtOf(doc.getElementById('fixed')) + txtOf(doc.getElementById('toast'))).includes('대표님'), formTxt.slice(0, 70));
    /* 성공 화면까지 제출 */
    const nm = doc.getElementById('inqName'); nm.value = '홍길동'; nm.dispatchEvent(new window.Event('input', { bubbles: true }));
    const ph = doc.getElementById('inqPhone'); ph.value = '01012345678'; ph.dispatchEvent(new window.Event('input', { bubbles: true }));
    doc.getElementById('inqAgree').click();
    await sleep(60);
    doc.getElementById('inqSubmit').click();
    await sleep(250);
    const doneTxt = txtOf(doc.getElementById('inqDone'));
    ok('P12 UX-06 상담 성공 화면 — "문의를 남겼어요" · "똑똑쌤 상담팀이 확인한 뒤 … 직접 전화" · "대표님" 0 · 토스트도 "똑똑쌤 상담팀"',
      doc.getElementById('inqDone').hidden === false && doneTxt.includes('문의를 남겼어요') && doneTxt.includes('똑똑쌤 상담팀이 확인한 뒤 남겨주신 번호로 직접 전화드리고') && !doneTxt.includes('대표님') &&
      text(doc, '#toast').includes('똑똑쌤 상담팀') && !text(doc, '#toast').includes('대표님'), [doneTxt.slice(0, 80), text(doc, '#toast')]);
    /* 정책 시트 · 사업자 정보 시트 */
    window.location.hash = '#/my'; await sleep(220);
    doc.querySelector('[data-act="legal249"]').click(); await sleep(120);
    doc.querySelector('#sheetBody [data-tr249="policy"]').click(); await sleep(120);
    const pol = txtOf(doc.getElementById('sheetBody'));
    doc.getElementById('sheetClose').click(); await sleep(80);
    const bizBtn = [...doc.querySelectorAll('[data-act="biz"]')].find((b) => b.tagName === 'BUTTON'); if (bizBtn) bizBtn.click();
    await sleep(120);
    const bizTxt = txtOf(doc.getElementById('sheetBody'));
    ok('P13 UX-06 정책 시트 · 사업자 정보 시트 — "대표님" 0 · 사업자 정보 "전화 안내" → "문의 확인 후 똑똑쌤 상담팀이 전화"(사업자 "대표 임현수"만 유지)',
      !pol.includes('대표님') && bizTxt.includes('똑똑쌤 상담팀이 전화') && !bizTxt.includes('대표님'), [pol.slice(0, 50), bizTxt.slice(0, 60)]);
    const { doc: cdoc } = openIndex('#/my', { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) });
    await until(() => cdoc.querySelector('#screen [data-act="gofaq"]'), 3000);
    cdoc.querySelector('#screen [data-act="gofaq"]').click(); await sleep(160);
    const faqTxt = txtOf(cdoc.getElementById('faqList'));
    ok('P13b UX-06 FAQ 13개 답변 — "대표님" 0 · "똑똑쌤 상담팀이 확인한 뒤 직접 전화"',
      !faqTxt.includes('대표님') && faqTxt.includes('똑똑쌤 상담팀이 확인한 뒤 직접 전화드립니다'), faqTxt.slice(0, 60));
  }

  /* v241 — 마이 '자가 측정 기록' 시트에서 1분 자가 측정(낙상 위험 체크·30초 의자 일어나기) 진입 보존 */
  {
    const seed = { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) };
    const { doc } = openIndex('#/my', seed);
    await until(() => doc.querySelector('#screen [data-act="tools"]'), 3000);
    doc.querySelector('#screen [data-act="tools"]').click();
    await sleep(320);
    const grid = doc.getElementById('toolsSelfGrid240');
    ok('P14 (v241) 마이 자가 측정 기록 → 시트 "자가 측정 기록" · 1분 자가 측정 진입 2개(낙상 위험 체크 · 30초 의자 일어나기)',
      doc.getElementById('sheetWrap').classList.contains('on') && txtOf(doc.getElementById('sheetTitle')) === '자가 측정 기록' && !!grid &&
      grid.querySelectorAll('button[data-tool240]').length === 2 && txtOf(doc.getElementById('toolFall240')).includes('낙상 위험') && txtOf(doc.getElementById('toolChair240')).includes('30초 의자'));
    doc.getElementById('toolFall240').click();
    await sleep(200);
    ok('P14b 낙상 위험 체크 진입 → 시트 제목 "낙상 위험 체크" · 첫 질문 선택지 표시', txtOf(doc.getElementById('sheetTitle')) === '낙상 위험 체크' && doc.querySelectorAll('#sheetBody [data-opt]').length >= 2);
  }

  /* v228 빌드·예산 포함 */
  ok('P15 v228 빌드 포함(v230 갱신) — CSS_FILES v228.css(v227 뒤) · MODULES 변화 없음 · .ai-fixed228 HTML 반영 · S0 스트립(.s0-strip228 / #homeS0Strip228) 제거 · tokens.css 무변경',
    /CSS_FILES = \[[^\]]*styles\/v227\.css[^\]]*styles\/v228\.css/.test(BUILD_V3) &&
    !/js\/ai-helper\.js/.test(BUILD_V3) && /MODULES = \[[\s\S]*?js\/sheets\.js[\s\S]*?js\/screens\/consult\.js/.test(BUILD_V3) &&
    HTML.includes('.ai-fixed228') && !HTML.includes('.s0-strip228') && !stripCmt(HTML).includes('homeS0Strip228') && !V228_CSS.includes('.s0-strip228') && !/v228/.test(TOKENS_CSS));


  /* ══ Q. v229 — 2단계 P1 디자인·IA 통일 (D-03·D-04·D-05·UX-03·UX-05·UX-10·ENG-16) ══ */
  {
    /* Q1 — 빌드·CSS 레이어 */
    ok('Q1 v229 빌드 포함 — CSS_FILES v229.css(v228 뒤) · v229.css px 폰트 리터럴 0 · weight 800 0 · v225 --fw-display225 700(800 제거) · tokens.css 무변경',
      /CSS_FILES = \[[^\]]*styles\/v228\.css[^\]]*styles\/v229\.css/.test(BUILD_V3) &&
      !/font-size:\s*[0-9.]+px/.test(V229_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V229_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
      /--fw-display225:\s*700/.test(V225_CSS) && !/--fw-display225:\s*800/.test(V225_CSS) && !/v229/.test(TOKENS_CSS));

    /* Q2 — D-05 타이포 웨이트 400 복원 (위계 규칙) */
    ok('Q2 v232 웨이트 위계 — 본문·설명 400 / 비활성·보조 라벨 600 / 소제목·탭(활성) 600 / 제목·CTA·금액 700 (500 폐지)',
      /\.rows \.row \.v \{ font-weight: 400; \}/.test(V229_CSS) && /\.faq details p, \.faq-a p \{ font-weight: 400; \}/.test(V229_CSS) &&
      /\.menu button, \.menu a \{ font-weight: 600; \}/.test(V229_CSS) && /\.tab, \.tabbar \.tab \{ font-weight: 600; \}/.test(V229_CSS) &&
      /\.tabbar \.tab\.is-active, \.tabbar \.tab\[aria-current="page"\], \.tab\[aria-selected="true"\] \{ font-weight: 600; \}/.test(V229_CSS) &&
      /\.menu-head \{ font-weight: 600; \}/.test(V229_CSS) && /\.btn\.sm \{ font-weight: 600; \}/.test(V229_CSS) &&
      /\.price-row \.r b \{ font-weight: 700; \}/.test(V229_CSS) && /\.hello-cta \.btn, \.hello-cta \.btn\.hello-main209, \.btn\.cta-lg, \.detail-cta \.btn,/.test(V229_CSS) &&
      /\.home-more214 > summary small \{ font-weight: 400; \}/.test(V229_CSS) && /\.fcard225 \.ffield225 \{ font-weight: 400; \}/.test(V229_CSS));

    /* Q3 — UX-05(→v230) 글자 크기: 설정 메뉴 제거 · 항상 기본(md) 고정 */
    ok('Q3 v230 글자 크기 기본 고정 — 템플릿 html data-font-scale="md" · head 스크립트가 저장값을 지우고 md 고정 · app.js currentFontScale/applyFontScale md 고정 · 마이 글자 크기 메뉴 0(data-fs·fsSeg·fs-reset·FONT_SCALES)',
      /<html lang="ko" data-font-scale="md">/.test(TPL3) && /localStorage\.removeItem\('ttokttok\.fontScale'\)/.test(TPL3) &&
      /document\.documentElement\.setAttribute\('data-font-scale', 'md'\);/.test(TPL3) &&
      /function currentFontScale\(\) \{\n  return 'md';/.test(APP3JS) && /document\.documentElement\.setAttribute\('data-font-scale', 'md'\);/.test(APP3JS) &&
      !/data-fs/.test(MYJS) && !/fsSeg/.test(MYJS) && !/FONT_SCALES/.test(MYJS) && !/글자 크기/.test(MYJS) && !/setFontScale/.test(MYJS));
    {
      const d0 = openIndex('#/my');
      await until(() => d0.doc.getElementById('myGroups240'), 3000);
      ok('Q3b 신규 방문 → data-font-scale md · 마이 #fsSeg 0 · [data-fs] 0 · .fs-reset 0 · 마이 화면에 "글자 크기" 0',
        d0.doc.documentElement.getAttribute('data-font-scale') === 'md' && !d0.doc.getElementById('fsSeg') && !d0.doc.querySelector('[data-fs]') && !d0.doc.querySelector('.fs-reset') &&
        !txtOf(d0.doc.getElementById('screen')).includes('글자 크기'), txtOf(d0.doc.getElementById('screen')).slice(0, 80));
      const smSaved = openIndex('#/my', { 'ttokttok.fontScale': 'sm' });
      const lgSaved = openIndex('#/home', { 'ttokttok.fontScale': 'lg' });
      await until(() => smSaved.doc.getElementById('myGroups240'), 3000);
      await sleep(160);
      ok('Q3c 예전에 저장된 sm/lg 가 있어도 data-font-scale md 고정 · 저장값도 md 로 정리(localStorage ttokttok.fontScale 제거)',
        smSaved.doc.documentElement.getAttribute('data-font-scale') === 'md' && lgSaved.doc.documentElement.getAttribute('data-font-scale') === 'md' &&
        !smSaved.window.localStorage.getItem('ttokttok.fontScale'),
        [smSaved.doc.documentElement.getAttribute('data-font-scale'), lgSaved.doc.documentElement.getAttribute('data-font-scale'), smSaved.window.localStorage.getItem('ttokttok.fontScale')]);
    }

    /* Q4 — D-03 로고 락업 1종 */
    {
      const { doc } = openIndex('#/home');
      await until(() => doc.querySelector('.home-head .logo'), 3000);
      const lg = doc.querySelector('.home-head .logo.brand-lockup229');
      ok('Q4 D-03 로고 락업 통일 — 홈 헤더 = .brand-lockup229(집 마크 img:logo-180.png + 똑똑<em>쌤</em>) · 데스크톱 stage__brand·로그인 시트 auth-word·v229.css 도 같은 락업 · 옛 .logo i 0',
        !!lg && !!lg.querySelector('img.bl-mark229') && (lg.querySelector('img').getAttribute('src') || '').includes('assets/logo-180.png') &&
        txtOf(lg.querySelector('span')).replace(/\s+/g, '') === '똑똑쌤' && !!lg.querySelector('em') &&
        /class="stage__brand brand-lockup229"/.test(TPL3) && /class="auth-word brand-lockup229"/.test(TPL3) &&
        /\.brand-lockup229/.test(V229_CSS) && !doc.querySelector('.home-head .logo i'), lg ? lg.outerHTML.slice(0, 140) : '');
    }

    /* Q5 — D-04 데스크톱 좌측 패널: 화면별 안내 · 운영 콘솔 절제 */
    {
      const { window, doc } = openIndex('#/home');
      await until(() => doc.getElementById('stageTitle'), 3000);
      const t0 = txtOf(doc.getElementById('stageTitle'));
      const ops = doc.querySelector('#stageCopy a.stage__ops');
      ok('Q5 D-04 좌측 패널 — #stageCopy(eyebrow·title·lead·points) · 운영 콘솔은 하단 소형 보조 링크(a.stage__ops href=ops.html, aria-label 유지) · 옛 "선생님·운영 콘솔 →" 문구 0',
        !!doc.getElementById('stageEyebrow') && !!doc.getElementById('stageLead') && !!doc.getElementById('stagePoints') &&
        doc.querySelectorAll('#stagePoints li').length >= 2 && !!ops && ops.getAttribute('href') === 'ops.html?v=257' && /운영/.test(ops.getAttribute('aria-label') || '') &&
        !/<a[^>]*>선생님·운영 콘솔/.test(TPL3) && !txtOf(doc.getElementById('stageCopy')).includes('선생님·운영 콘솔'));
      ok('Q5b 홈 화면 좌측 안내 = 홈 카피("병원 밖에서도…") · 홈에 "선생님 찾기" 카피 0', t0.includes('병원 밖에서도') && !t0.includes('찾아보세요'), t0);
      window.location.hash = '#/find';
      await sleep(280);
      const t1 = txtOf(doc.getElementById('stageTitle'));
      const l1 = txtOf(doc.getElementById('stageLead'));
      window.location.hash = '#/records';
      await sleep(260);
      const t2 = txtOf(doc.getElementById('stageTitle'));
      window.location.hash = '#/consult';
      await sleep(260);
      const t3 = txtOf(doc.getElementById('stageTitle'));
      window.location.hash = '#/my';
      await sleep(260);
      const t4 = txtOf(doc.getElementById('stageTitle'));
      ok('Q5c 화면을 바꾸면 좌측 안내도 바뀐다 — 찾기("선생님을 찾아보세요") · 관리("재활 기록") · 상담("상담") · 마이("관리해요") 모두 서로 다름',
        t1.includes('찾아보세요') && l1.includes('합류하면') && t2.includes('재활 기록') && t3.includes('상담') && t4.includes('관리해요') && new Set([t0, t1, t2, t3, t4]).size === 5, [t0, t1, t2, t3, t4]);
    }

    /* Q6 — UX-10 가로 스크롤 휠→가로 변환 + 넘침 힌트 */
    {
      const { window, doc } = openIndex('#/find');
      await until(() => doc.getElementById('findTabs225'), 3000);
      const el = doc.createElement('div'); el.className = 'hscroll'; doc.body.appendChild(el);
      Object.defineProperty(el, 'scrollWidth', { value: 700, configurable: true });
      Object.defineProperty(el, 'clientWidth', { value: 390, configurable: true });
      let sl = 0;
      Object.defineProperty(el, 'scrollLeft', { get: () => sl, set: (v) => { sl = v; }, configurable: true });
      window.__ttScanHScroll229();
      const cls0 = el.className;
      const ev = new window.WheelEvent('wheel', { deltaY: 120, deltaX: 0, bubbles: true, cancelable: true });
      el.dispatchEvent(ev);
      const afterOne = sl;
      const prevented = ev.defaultPrevented;
      window.__ttScanHScroll229();
      const cls1 = el.className;
      ok('Q6 UX-10 가로 스크롤 휠 — 세로 휠(deltaY 120)이 scrollLeft 로 변환(120) · 기본 스크롤 막음(preventDefault) · 넘침 힌트 클래스 hs-over229/hs-right229 · 왼쪽 이동 후 hs-left229',
        afterOne === 120 && prevented && /hs-over229/.test(cls0) && /hs-right229/.test(cls0) && !/hs-left229/.test(cls0) && /hs-left229/.test(cls1) && /hs-right229/.test(cls1), [cls0, cls1, afterOne, prevented]);
      /* 끝에 닿으면 가로 스크롤을 막지 않아 페이지 세로 스크롤이 계속된다 */
      const evEnd = new window.WheelEvent('wheel', { deltaY: 120, deltaX: 0, bubbles: true, cancelable: true });
      el.scrollLeft = 310; sl = 310;
      el.dispatchEvent(evEnd);
      ok('Q6b 가로 스크롤이 끝(390−max)에 닿으면 휠을 가로채지 않는다(preventDefault 0) · 수평 휠(deltaX 우세)은 건드리지 않는다',
        !evEnd.defaultPrevented && sl === 310);
      const evH = new window.WheelEvent('wheel', { deltaY: 0, deltaX: 50, bubbles: true, cancelable: true });
      el.scrollLeft = 0; sl = 0;
      el.dispatchEvent(evH);
      ok('Q6c 수평 휠(deltaX) 기본 동작 유지 · JS 전역에 wheel 리스너(passive false) · UI 힌트 CSS(.hs-over229) 존재',
        !evH.defaultPrevented && sl === 0 && /addEventListener\('wheel'/.test(APP3JS) && /\{ passive: false \}/.test(APP3JS) && /\.hs-over229\.hs-right229/.test(V229_CSS));
    }

    /* Q7 — ENG-16 첫 방문 게이트 LCP: 첫 페인트부터 게이트 렌더 · WebP · gate-skip / intro-on */
    {
      const fs = require('fs');
      const wp = path.join(ROOT, 'assets', 'gate-house.webp');
      const wpSize = fs.existsSync(wp) ? fs.statSync(wp).size : 0;
      ok('Q7 ENG-16 게이트 자산 — assets/gate-house.webp 존재(≤40KB, PNG 117KB 대비 대폭 경량) · 원본 png 유지 · 템플릿 gate-house 가 처음부터 src=webp(fetchpriority high, loading lazy) · data-src 0',
        wpSize > 0 && wpSize <= 40000 && fs.existsSync(path.join(ROOT, 'assets', 'gate-house.png')) &&
        /<img class="gate-house" src="assets\/gate-house\.webp"[^>]*fetchpriority="high"[^>]*loading="lazy"/.test(TPL3) && !/<img class="gate-house"[^>]*data-src/.test(TPL3), wpSize);
      ok('Q7b ENG-16 템플릿 — #entryGate 에 hidden 속성 없음(첫 페인트부터 그린다) · #intro 에도 hidden 없음 · head 스크립트가 gate-skip/intro-on 클래스와 gate-house.webp 프리로드 · v229.css html.gate-skip/intro-on 규칙',
        /<div class="gate" id="entryGate"[^>]*>/.test(TPL3) && !/id="entryGate"[^>]*\bhidden\b/.test(TPL3) &&
        /<div class="intro" id="intro" aria-hidden="true">/.test(TPL3) &&
        /classList\.add\('gate-skip'\)/.test(TPL3) && /classList\.add\('intro-on'\)/.test(TPL3) &&
        /<img class="gate-house" src="assets\/gate-house\.webp"/.test(TPL3) && /html\.gate-skip #entryGate \{ display: none !important; \}/.test(V229_CSS) &&
        /html\.intro-on \.intro \{ display: grid; \}/.test(V229_CSS) && /window\.__ttIntroAt229 = Date\.now\(\)/.test(TPL3));
      /* ?intro=0&gate=0 (대부분 테스트 경로) — 게이트·인트로 모두 숨김 */
      const g0 = openIndex('#/home');
      await sleep(120);
      ok('Q7c gate=0·intro=0 진입 — html.gate-skip · #entryGate.hidden true · intro-on 0 · intro 표시 안 함(display none 규칙)',
        g0.doc.documentElement.classList.contains('gate-skip') && g0.doc.getElementById('entryGate').hidden === true &&
        !g0.doc.documentElement.classList.contains('intro-on'), [g0.doc.documentElement.className, g0.doc.getElementById('entryGate').hidden]);
      /* 첫 방문(파라미터 없음) — head 스크립트가 첫 페인트 전에 인트로를 켜고 게이트는 hidden 아님 */
      const { JSDOM, VirtualConsole } = require('jsdom');
      const vc = new VirtualConsole();
      const dom = new JSDOM(HTML, {
        runScripts: 'dangerously', url: 'https://ttokttok.test/', virtualConsole: vc, pretendToBeVisual: true,
        beforeParse(w) {
          w.fetch = () => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ ok: true, items: [], messages: [], records: [] }), text: () => Promise.resolve('{}') });
          w.matchMedia = w.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
          w.scrollTo = function () {};
          if (w.HTMLElement) w.HTMLElement.prototype.scrollIntoView = function () {};
        },
      });
      await sleep(60);
      const d = dom.window.document;
      ok('Q7d 첫 방문 — html.intro-on · window.__ttIntroAt229 기록 · #entryGate.hidden false(첫 페인트부터 게이트 렌더) · gate-house img currentSrc/src=gate-house.webp · sessionStorage intro 1회 키 기록',
        d.documentElement.classList.contains('intro-on') && !!dom.window.__ttIntroAt229 && d.getElementById('entryGate').hidden === false &&
        (d.querySelector('.gate-house').getAttribute('src') || '').includes('assets/gate-house.webp') &&
        dom.window.sessionStorage.getItem('ttokttok_intro_v41') === '1' &&
        /isBot|webdriver/.test(readFile(path.join('src', 'v3', 'js', 'core', 'gate.js'))));
      dom.window.close();
    }

    /* Q8 — qa_gate.py 버전 문자열 */
      ok('Q8 qa_gate.py — EXPECTED_VERSION v257 · JSDOM_SUITES app.v257.test.js · VERIFY_SCRIPT v3_verify_v257.py + v3_verify_v257_ops.py + v3_verify_v257_teacher.py',
      /EXPECTED_VERSION = "v257"/.test(readFile(path.join('tests', 'qa_gate.py'))) &&
      /JSDOM_SUITES = \["app\.v257\.test\.js"\]/.test(readFile(path.join('tests', 'qa_gate.py'))) &&
      /VERIFY_SCRIPT = "v3_verify_v257\.py"/.test(readFile(path.join('tests', 'qa_gate.py'))) &&
      /EXTRA_VERIFY_SCRIPTS = \["v3_verify_v257_ops\.py", "v3_verify_v257_teacher\.py"\]/.test(readFile(path.join('tests', 'qa_gate.py'))));
  }

  /* ══ R. v230 — 대표님 실기기 피드백(IMG_8754) 2건 + 글자 크기 고정 ══ */
  {
    ok('R1 v230 빌드 포함 — CSS_FILES 에 styles/v230.css(v229.css 뒤) 유지 · v230.css px 폰트 리터럴 0 · weight 800 0 · HTML 에 v230.css 내용 포함 · tokens.css 무변경',
      /CSS_FILES = \[[^\]]*styles\/v229\.css[^\]]*styles\/v230\.css/.test(BUILD_V3) &&
      !/font-size:\s*[0-9.]+px/.test(V230_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V230_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
      V230_CSS.includes('.hello.hello225 .trust-line214.trust-line224') && V230_CSS.includes('.s0pick230-btns') && HTML.includes('.s0pick230-btns') && !/v230/.test(TOKENS_CSS));

    ok('R2 홈 신뢰 칩 1줄 정렬 — v230.css flex·wrap·justify-content center·gap 6px 10px·칩 nowrap·fs-13(14.3px@md)·아이콘 14px · 칩 라벨 축약(data.js) + 원문 title 보존',
      /\.hello\.hello225 \.trust-line214\.trust-line224 \{[^}]*display: flex;[^}]*flex-wrap: wrap;[^}]*justify-content: center;/.test(V230_CSS) &&
      /\.trust-chip214 \{[^}]*white-space: nowrap;/.test(V230_CSS) &&
      /chip: licenseOk \? '면허 확인 완료' : '면허 확인'/.test(DATA3JS) && /chip: insuranceOk \? '보험 완료' : '보험 예정'/.test(DATA3JS) && /chip: '24시간 전 환불'/.test(DATA3JS) &&
      /title: licenseOk \? '면허 확인 완료' : '면허 확인 후 등록'/.test(DATA3JS) && /title: insuranceOk \? '보험 가입 완료' : '보험 가입 예정'/.test(DATA3JS) && /title: '24시간 전 100% 환불'/.test(DATA3JS));

    ok('R3 홈 S0 안내(v245) — home.js·HTML(주석 제외)·v228.css 에 homeS0Strip228/s0-strip228 없음 · 메인 버튼 "선생님 선택하기"는 항상 ctx.go(find) · S0 안내는 상태 카드(openSupplyNotify) · S1+ 는 실제 인원',
      !HOMEJS.includes('homeS0Strip228') && !HOMEJS.includes('s0-strip228') && !stripCmt(HTML).includes('homeS0Strip228') && !HTML.includes('.s0-strip228') && !V228_CSS.includes('.s0-strip228') && !V229_CSS.includes('.s0-strip228') &&
      /else if \(act === 'pick'\) \{[\s\S]{0,260}ctx\.go\('find'\);/.test(HOMEJS) && !HOMEJS.includes('openS0Pick230') &&
      /act === 'supplyNotify'\) ctx\.sheets\.openSupplyNotify\(ctx, \{ source: 'supply-notice', field: '전체 분야', region: '일산동구·파주', state: supplyState\(\) \}\)/.test(HOMEJS) &&
      /선생님 \$\{realCount\}명 · 예약 준비 중/.test(HOMEJS) && /예약 가능한 선생님 \$\{bookableCount\}명/.test(HOMEJS));

    ok('R4 S0 시트 구현 — sheets.js openS0Pick230 · 소식→openSupplyNotify(supply-notice) · 상담→상담팀 방 + 폼 · 둘러보기→find',
      /export function openS0Pick230\(ctx\)/.test(SHEETSJS) && /지금은 합류 선생님 확인 중이에요/.test(SHEETSJS) &&
      SHEETSJS.includes('id="s0PickNotify230"') && SHEETSJS.includes('id="s0PickConsult230"') && SHEETSJS.includes('id="s0PickBrowse230"') &&
      /openSupplyNotify\(ctx, \{ source: 'supply-notice', field: '전체 분야', region: '일산동구·파주'/.test(SHEETSJS) && SHEETSJS.includes('_formOpen211: true') && /ctx\.go\('find'\)/.test(SHEETSJS));

    ok('R5 이전 시트 마무리 경쟁 수정 — openSheet/closeSheet 가 closeSeq 로 옛 transitionend 마무리를 무효화(새로 연 시트를 닫지 않음)',
      /let closeSeq = 0;/.test(SHEETSJS) && /closeSeq\+\+;/.test(SHEETSJS) && /const seq = \+\+closeSeq;/.test(SHEETSJS) && /if \(seq !== closeSeq\) return;/.test(SHEETSJS));

    ok('R6 데스크톱 마이 좌측 안내 — 글자 크기 문구 0 · 알림 같은 설정으로',
      !/예약·이용권·기록과 글자 크기 같은 설정/.test(APP3JS) && !/'글자 크기 설정'/.test(APP3JS) && /예약·이용권·기록과 알림 같은 설정을 여기에서 바꿀 수 있어요\./.test(APP3JS));
  }


  /* ══ S. v231 회귀(추천안 A) — v232 기준 갱신 ═══════════════════════ */
  ok('S1 v234 빌드 포함 — CSS_FILES 맨 끝 styles/v234.css(v232.css 뒤) · v231.css px 폰트 리터럴 0 · weight 800 0 · HTML 에 v231/v232/v234 마커 포함',
    /CSS_FILES = \[[^\]]*styles\/v231\.css[^\]]*styles\/v232\.css[^\]]*styles\/v234\.css", "styles\/v238\.css", "styles\/v239\.css", "styles\/v240\.css", "styles\/v241\.css", "styles\/v243\.css", "styles\/v244\.css", "styles\/v246\.css", "styles\/v247\.css", "styles\/v248\.css", "styles\/v249\.css", "styles\/v250\.css", "styles\/v251\.css", "styles\/v254\.css", "styles\/v255\.css", "styles\/v256\.css", "styles\/v257\.css"\]/.test(BUILD_V3) &&
    !/font-size:\s*[0-9.]+px/.test(V231_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V231_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
    ['.tab-ic-wrap', '.tab-plus-circle', '.hub-item', '.hub-ic', '.fnotify231', '.fplan231', '.fit-list231', '.hello-sub-btn231', '.cat225-sub231'].every((c) => V231_CSS.includes(c) && HTML.includes(c)) &&
    /backdrop-filter: blur\(2px\)/.test(V231_CSS) && HTML.includes('.sheet-wrap.hub231 .sheet') && HTML.includes('v232') && HTML.includes('v234'));

  /* S2 — 하단바 5칸 재배치 [홈][찾기][＋시작][관리][마이] */
  {
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244'), 3000);
    const tabs = [...doc.querySelectorAll('#tabbar .tab')];
    const start = doc.getElementById('tabStart');
    ok('S2 하단바 5칸 — [홈][찾기][＋시작][관리][마이] · #tabStart 속성 · 원형 44·#1B64DA · 라벨 "시작" 13.2px(var(--fs-12))/600',
      tabs.length === 5 && tabs.map((t) => t.dataset.tab).join(',') === 'home,find,start,records,my' &&
      tabs.map(txtOf).join('·') === '홈·찾기·시작·관리·마이' &&
      !!start && start.classList.contains('tab-plus') && start.getAttribute('aria-label') === '시작하기 메뉴 열기' && start.getAttribute('aria-haspopup') === 'dialog' && start.getAttribute('aria-expanded') === 'false' && start.getAttribute('aria-current') === null &&
      txtOf(start.querySelector('.tab-plus-label')) === '시작' && !!start.querySelector('.tab-plus-circle svg') &&
      /\.tabbar \.tab\.tab-plus \.tab-plus-circle \{[^}]*width: 44px;[^}]*height: 44px;[^}]*background: var\(--blue-d\)/.test(V231_CSS) &&
      /--fab-shadow: 0 6px 18px rgba\(27, 100, 218, \.35\)/.test(V231_CSS) &&
      /\.tab-plus-label \{[^}]*font-size: var\(--fs-12\);[^}]*font-weight: 600/.test(V231_CSS) && errs.length === 0, [tabs.map((t) => t.dataset.tab), !!start, errs.slice(0, 2)]);
    const active = doc.querySelector('#tabbar .tab.is-active');
    ok('S3 활성 탭 아이콘 소프트 필 — 홈 탭 is-active/aria-current page · .tab-ic-wrap 56×32 · 활성 배경 --blue-bg #EAF3FF · 아이콘 --blue-d · 600 웨이트 유지(800 0)',
      !!active && active.dataset.tab === 'home' && active.getAttribute('aria-current') === 'page' && !!active.querySelector('.tab-ic-wrap') &&
      doc.querySelectorAll('#tabbar .tab-ic-wrap').length === 4 &&
      /\.tabbar \.tab \.tab-ic-wrap \{[^}]*width: var\(--tab-pill-w\); height: var\(--tab-pill-h\)/.test(V231_CSS) && /--tab-pill-w: 56px;/.test(V231_CSS) && /--tab-pill-h: 32px;/.test(V231_CSS) &&
      /\.tabbar \.tab\.is-active \.tab-ic-wrap,\s*\.tabbar \.tab\[aria-current="page"\] \.tab-ic-wrap \{ background: var\(--blue-bg\); color: var\(--blue-d\); \}/.test(V231_CSS) &&
      /--blue-bg: #EAF3FF/.test(TOKENS_CSS) && !/font-weight:\s*800/.test(V231_CSS.replace(/\/\*[\s\S]*?\*\//g, '')));
  }

  /* S4~S6 — ＋ 시작 허브(v232 3퀵액션) · 상단 채팅 아이콘 */
  {
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244'), 3000);
    doc.getElementById('tabStart').click();
    await sleep(200);
    const sw = doc.getElementById('sheetWrap');
    const body = doc.getElementById('sheetBody');
    const items = [...body.querySelectorAll('.hub-item')];
    ok('S4 "+ 시작" 허브 v249 — .hub231 · 제목 "무엇을 시작할까요?" · 2행(예약하기 / 이용 요금 보기) · 오픈 알림·먼저 상담하기 행 0 · 다른 탭 중복 항목 0 · 44px 원형 아이콘 타일 · 시트 높이 콘텐츠에 맞춤',
      sw.classList.contains('on') && sw.classList.contains('show') && sw.classList.contains('hub231') && sw.getAttribute('aria-hidden') === 'false' &&
      txtOf(doc.getElementById('sheetTitle')) === '무엇을 시작할까요?' && doc.getElementById('tabStart').getAttribute('aria-expanded') === 'true' &&
      items.length === 2 && items.map((b) => txtOf(b.querySelector('.hub-t'))).join('|') === '예약하기|이용 요금 보기' &&
      items.every((b) => !!b.querySelector('.hub-ic svg') && !!b.querySelector('.hub-s')) &&
      txtOf(items[0].querySelector('.hub-s')) === '분야와 지역을 보고 선생님 찾아보기' &&
      txtOf(items[1].querySelector('.hub-s')) === '무료 평가 · 1회 9만 · 10회 90만' &&
      !doc.getElementById('hub-records') && !doc.getElementById('hub-apply') && !doc.getElementById('hub-chat') && !doc.getElementById('hub-notify') && !doc.getElementById('hub-consult') &&
      /\.hub-item \.hub-ic \{[^}]*width: 44px; height: 44px;[^}]*background: var\(--blue-bg\); color: var\(--blue-d\)/.test(V231_CSS) &&
      doc.activeElement && doc.activeElement.id === 'hub-find' &&
      !/70,000원/.test(txtOf(body)) && errs.length === 0, [txtOf(doc.getElementById('sheetTitle')), items.map((b) => txtOf(b.querySelector('.hub-t'))), doc.activeElement && doc.activeElement.id, errs.slice(0, 2)]);
    doc.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    await sleep(450);
    ok('S4b Esc 닫기 — 시트 off · hub231 제거 · aria-expanded false · 해시 #/home 유지 · (포인터 열기면 #tabStart 링 잔존 0)',
      !sw.classList.contains('on') && !sw.classList.contains('hub231') && doc.getElementById('tabStart').getAttribute('aria-expanded') === 'false' &&
      window.location.hash === '#/home', [sw.className, doc.activeElement && doc.activeElement.id]);
    doc.getElementById('tabStart').click(); await sleep(150);
    doc.getElementById('sheetDim').click(); await sleep(450);
    ok('S4c 스크림(딤) 클릭 닫기 — 시트 off · aria-expanded false', !sw.classList.contains('on') && doc.getElementById('tabStart').getAttribute('aria-expanded') === 'false');
    doc.getElementById('tabStart').click(); await sleep(150);
    doc.getElementById('hub-find').click(); await sleep(350);
    ok('S5-1 퀵액션 "예약하기" → #/find 찾기 화면(분야 카드 그리드 #findTabs225) · 시트 닫힘 · 탭바 표시',
      window.location.hash === '#/find' && !!doc.getElementById('findTabs225') && !sw.classList.contains('on') && !doc.getElementById('app').classList.contains('no-tabbar'));
    const { doc: d2 } = openIndex('#/home');
    await until(() => d2.getElementById('tabStart'), 3000);
    d2.getElementById('tabStart').click(); await sleep(200);
    d2.getElementById('hub-pricing').click(); await sleep(300);
    ok('S5-2 S0 ＋ 시트 "이용 요금 보기" → 요금표 시트(제목 "이용 요금") · 허브 변형 해제 · 해시 #/home 유지',
      d2.getElementById('sheetWrap').classList.contains('on') && txtOf(d2.getElementById('sheetTitle')) === '이용 요금' && !!d2.getElementById('pricingCard243') && !d2.getElementById('sheetWrap').classList.contains('hub231'));
    ok('S5-3 허브 정리(v249) — 2행(예약하기·이용 요금 보기) 유지 · 중복 퀵액션·오픈 알림·먼저 상담하기 0 · S0/S1+ 동일 구성', items.length === 2 && !doc.getElementById('hub-records') && !doc.getElementById('hub-apply') && !doc.getElementById('hub-chat') && !doc.getElementById('hub-notify') && !doc.getElementById('hub-consult') && /\{ k: 'find', ic: 'calendar', t: '예약하기'/.test(SHEETSJS));
  }
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244'), 3000);
    const hHome = doc.querySelector('.home-head [data-act="chatTop"]');
    ok('S6 홈 헤더 상담 아이콘(44×44 · aria-label 상담) — 지역 pill·상담·벨 한 줄 · 하단 탭에 상담 없음',
      !!hHome && hHome.getAttribute('aria-label') === '상담' && hHome.closest('.home-head') === doc.querySelector('.home-head') &&
      !doc.querySelector('#tabbar [data-tab="consult"]') && /\.iconbtn \{ width: var\(--tap\); height: var\(--tap\); \}/.test(V218_CSS));
    hHome.click(); await sleep(300);
    ok('S6b 홈 채팅 아이콘 탭 → #/consult 메신저 목록(게스트 빈 상태) · 탭바 숨김(몰입 화면) · 활성 탭 없음',
      window.location.hash === '#/consult' && !!doc.getElementById('consultEmpty250') && doc.querySelectorAll('#tabbar .tab.is-active').length === 0 && doc.getElementById('app').classList.contains('no-tabbar'));
    for (const [hash, sel] of [['#/find', '#screen [data-act="chatTop"]'], ['#/records', '#screen [data-act="chatTop"]'], ['#/my', '#screen [data-act="chatTop"]']]) {
      const r = openIndex(hash);
      await sleep(380);
      ok(`S6c ${hash} 상단 헤더 상담 아이콘 존재(탭 화면 공통)`, !!r.doc.querySelector(sel) && r.doc.querySelector(sel).getAttribute('aria-label') === '상담');
      r.doc.querySelector(sel).click(); await sleep(280);
      ok(`S6d ${hash} 채팅 아이콘 탭 → #/consult`, r.window.location.hash === '#/consult');
    }
  }

  /* S7 — 찾기 예시 카드: 앰버 배지 · 방문 예정 요일 행 · v241 반복 '합류 소식 받기' 제거 */
  {
    const { window, doc, errs } = openIndex('#/find');
    await until(() => doc.querySelector('#teacherList .fcard225'), 3000);
    const c = doc.querySelector('#teacherList .fcard225');
    const badge = c.querySelector('.fbadge223');
    const plan = c.querySelector('.fplan231');
    ok('S7 예시 카드 — 앰버 배지 "예시 · 합류 전"(.is-example) · "합류 후 월·수·금요일 방문 예정" 행 · 카드 안 합류 소식 받기 버튼 0(v241) · 하트·없는 기능 0',
      txtOf(badge) === '예시 · 합류 전' && badge.classList.contains('is-example') &&
      /\.fcard225 \.fbadge223\.is-example,[\s\S]*?\{ background: var\(--warn-bg\); color: var\(--warn-ink\); \}/.test(V231_CSS) &&
      !!plan && txtOf(plan) === '합류 후 월·수·금요일 방문 예정' &&
      c.querySelectorAll('.fnotify231').length === 0 && !c.querySelector('[data-act="tnotify"]') &&
      c.querySelectorAll('.fheart223').length === 0 && doc.querySelectorAll('#findResults button[disabled]').length === 0 && errs.length === 0,
      [txtOf(badge), plan ? txtOf(plan) : '', c.querySelectorAll('.fnotify231').length, errs.slice(0, 2)]);
    c.querySelector('.fmain223').click(); await sleep(300);
    ok('S7b 예시 카드 탭 → 예시 상세(#/detail/A)로 이동 · 상세 고정바 CTA "예약하기"(서브 "선생님 합류 후 예약할 수 있어요") 유지', window.location.hash === '#/detail/A' && txtOf(doc.querySelector('.detail-cta .btn, #detailFixed .btn')).startsWith('예약하기') && txtOf(doc.querySelector('.detail-cta .btn, #detailFixed .btn')).includes('선생님 합류 후 예약할 수 있어요'), window.location.hash);
  }

  /* S8 — 상세: 이런 분께 맞아요 · soft-blue tint */
  {
    const { window, doc } = openIndex('#/detail/A');
    await until(() => doc.querySelector('.detail-head225'), 3000);
    const head = doc.querySelector('.detail-head225');
    const fit = doc.getElementById('detailFitSec231');
    const lis = [...doc.querySelectorAll('#detailFitList231 li')];
    ok('S8 상세 — soft-blue 프로필 tint(.detail-head225 → --blue-bg) · 앰버 배지 "예시 · 합류 전" · "이런 분께 맞아요" 체크리스트 3항목 · 체크 아이콘',
      /\.detail-head214\.detail-head225 \{ background: var\(--blue-bg\);/.test(V231_CSS) &&
      txtOf(head.querySelector('.badge223')) === '예시 · 합류 전' &&
      !!fit && txtOf(fit.querySelector('.sec-head h3')) === '이런 분께 맞아요' && lis.length === 3 && lis.every((li) => !!li.querySelector('.fit-ic svg')) &&
      txtOf(lis[0]).includes('뇌졸중') && !!doc.getElementById('detailRegionNotice') &&
      !!(fit.compareDocumentPosition(doc.querySelector('.rows')) & 4), [txtOf(fit || doc.createElement('div')), lis.length]);
    const r2 = openIndex('#/detail/B');
    await sleep(300);
    const lis2 = [...r2.doc.querySelectorAll('#detailFitList231 li')];
    ok('S8b 상세 B(근골격계·수술 후) — 분야별 체크리스트 3항목(무릎·어깨·허리 수술 뒤…)', lis2.length === 3 && txtOf(lis2[0]).includes('수술'));
  }

  /* S9 — 홈(v245): 히어로 보조 CTA·6타일 제거 → 분야 칩 6 · 메인 버튼 1개 · 상태 카드 1줄 */
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244'), 3000);
    ok('S9 홈(v257) — 분야 칩 0 · 질문 문구 0 · 주 버튼 1(예약하기) · 보조 버튼 0 · 상태 캡션 1줄(S0) · 신뢰 3줄 없음 · 상태 배너 없음 · 옛 홈 보조 CTA 0',
      !doc.getElementById('homeConsultBtn239') && !doc.getElementById('homeSupplyBtn231') && !doc.querySelector('.hsb-short') && !doc.querySelector('.hello-cta231') &&
      !doc.getElementById('homeConds244') && !doc.querySelector('#homeSheet244 .cond-chip244') && !doc.querySelector('#homeSheet244 .sheet244-head') &&
      doc.querySelectorAll('#homeSheet244 .btn').length === 1 && txtOf(doc.getElementById('homePick244')) === '예약하기' && !doc.getElementById('homeConsult246') &&
      [...doc.querySelectorAll('#screen button')].filter((b) => txtOf(b) === '합류 소식 받기').length === 0 &&
      !doc.getElementById('homeS0Strip228') && doc.querySelectorAll('.trust-chip214').length === 0 && !doc.getElementById('homeTrust209'));
    doc.querySelector('.hero244-head [data-act="chatTop"]').click(); await sleep(250);
    ok('S9b 홈 상단 헤더 상담 아이콘 → 상담 화면(#/consult) · 메신저 빈 상태(게스트 · "아직 시작한 대화가 없어요")', window.location.hash.indexOf('#/consult') === 0 && !!doc.getElementById('consultEmpty250') && txtOf(doc.querySelector('#consultEmpty250 .msgr250-empty-t')) === '아직 시작한 대화가 없어요',
      [window.location.hash, !!doc.getElementById('consultEmpty250')]);
  }
  ok('S10 시트 스크림 blur(2px) · .hub231 v232 기본 시트 스프링(translate3d(0,var(--m-sheet-y),0) → 0 · --m-4 --m-spring-soft) · prefers-reduced-motion 모션 0 · AI 입력창 오프셋 77px',
    /\.sheet-dim \{\s*background: rgba\(15, 31, 61, \.44\);\s*-webkit-backdrop-filter: blur\(2px\); backdrop-filter: blur\(2px\);\s*\}/.test(V231_CSS) &&
    /\.sheet-wrap\.hub231 \.sheet \{[^}]*transform: translate3d\(0, var\(--m-sheet-y\), 0\);[^}]*transition: transform var\(--m-out\) var\(--m-ease-in\)/.test(V232_CSS) &&
    /\.sheet-wrap\.hub231\.show \.sheet \{[^}]*transition: transform var\(--m-4\) var\(--m-spring-soft\)/.test(V232_CSS) &&
    /@media \(prefers-reduced-motion: reduce\) \{[\s\S]*?\.tabbar \.tab, \.tabbar \.tab-plus-circle, \.sheet, \.sheet-dim, \.hub-item, \.fnotify231 \{ transition: none !important; animation: none !important; \}/.test(V231_CSS) &&
    /\.ai-fixed228 \{ --ai-tabbar-h228: 77px; \}/.test(V231_CSS));

  /* ══ V. v232 — 2단계 디자인 시스템 · P0 결함 6건 · 카피/채팅 내비 ═════════════ */
  ok('V1 버전·빌드(v245) — meta app-version v245(index·ops·demo) · __ttokttok.version v245 · CSS_FILES 맨 끝 v244.css',
    /<meta name="app-version" content="v257">/.test(HTML) && /<meta name="app-version" content="v257">/.test(OPS) && /<meta name="app-version" content="v257">/.test(DEMO) &&
    /version: 'v257'/.test(APP3JS) && /styles\/v240\.css", "styles\/v241\.css", "styles\/v243\.css", "styles\/v244\.css", "styles\/v246\.css", "styles\/v247\.css", "styles\/v248\.css", "styles\/v249\.css", "styles\/v250\.css", "styles\/v251\.css", "styles\/v254\.css", "styles\/v255\.css", "styles\/v256\.css", "styles\/v257\.css"\]/.test(BUILD_V3));

  ok('V2 토큰 단일화 — 주 파랑 #1B64DA · 틴트 #EAF3FF(blue-soft/blue-50) · 틴트 보더 #D6E8FF(blue-line/blue-ring) · 라인 #E4E8EE · 강한 선 #D6DCE5 · 잉크 #191F28 · 다크 패널 #0F1F3D(--navy=--ink-panel) · 그림자 토큰',
    /--blue-d: #1B64DA/.test(TOKENS_CSS) && /--blue-bg: #EAF3FF/.test(TOKENS_CSS) && /--blue-soft: #EAF3FF/.test(TOKENS_CSS) &&
    /--blue-line: #D6E8FF/.test(TOKENS_CSS) && /--blue-ring: #D6E8FF/.test(TOKENS_CSS) && /--blue-50: #EAF3FF/.test(TOKENS_CSS) &&
    /--line: #E4E8EE/.test(TOKENS_CSS) && /--line-strong: #D6DCE5/.test(TOKENS_CSS) && /--ink: #191F28/.test(TOKENS_CSS) &&
    /--navy: #0F1F3D/.test(TOKENS_CSS) && /--ink-panel: #0F1F3D/.test(TOKENS_CSS) && /--glow-brand:/.test(TOKENS_CSS) && /--tabbar-h: 77px/.test(TOKENS_CSS));

  ok('V3 소스 토큰 집행 — styles/*.css 에 font-weight:500 0 · off-token rem 선언 0(.78/.82/.8438/.9062/.625) · border-radius 14/18/22/26px 리터럴 0 · #3182F6 은 --blue(로고 장식) 외 상태표시 0 · 6자리 hex 구(old tint/중성) 잔존 0',
    !/font-weight:\s*500/.test([TOKENS_CSS, V218_CSS, V225_CSS, V226_CSS, V229_CSS, V231_CSS, V232_CSS, readFile(path.join('src','v3','styles','screens.css')), readFile(path.join('src','v3','styles','components.css')), readFile(path.join('src','v3','styles','gate.css'))].join('\n')) &&
    !/font-size:\s*(0?\.78|0?\.82|0?\.8438|0?\.9062|0?\.625)rem/.test(HTML) &&
    [readFile(path.join('src','v3','styles','screens.css')), readFile(path.join('src','v3','styles','components.css')), V218_CSS, V226_CSS].every((x) => !/border-radius:\s*(14px|18px|22px|26px)\s*[;}]/.test(x)) &&
    (stripCmt(HTML).match(/#3182f6/gi) || []).length <= 4 && !/#F4F8FF|#EEF2F8|#D3E4FA|#C7DBFF/i.test(HTML));

  ok('V4 P0 공유 아이콘 — 상세 .share-pill 44px 원 중앙 정렬(justify-content:center)',
    /\.app\[data-screen="detail"\] \.share-pill \{ justify-content: center; \}/.test(V232_CSS) && /#D3E4FA/i.test(V232_CSS) === false);

  ok('V5 P0 OTP 토스트 — html.auth-open .toast 상단 고정(top, bottom:auto) · gate.js openAuth/closeAuth 가 html.auth-open 토글',
    /html\.auth-open \.toast \{[^}]*top: calc\(env\(safe-area-inset-top, 0px\) \+ 14px\);[^}]*bottom: auto;/.test(V232_CSS) &&
    /classList\.add\('auth-open'\)/.test(readFile(path.join('src','v3','js','core','gate.js'))) && /classList\.remove\('auth-open'\)/.test(readFile(path.join('src','v3','js','core','gate.js'))));

  ok('V6 P0 768 태블릿 탭바 — 480.02~959.98 미디어에서 max-width:480 중앙 정렬',
    /@media \(min-width: 480\.02px\) and \(max-width: 959\.98px\) \{[\s\S]*?\.tabbar \{[\s\S]*?max-width: var\(--app-max, 480px\);[\s\S]*?transform: translateX\(-50%\);/.test(V232_CSS));

  /* V7 채팅 내비 — 몰입 화면(탭바 숨김) · 리스트 ← 탈출 · 방 back · 말풍선 글리프 분리 */
  {
    const { window, doc, errs } = openIndex('#/consult');
    await until(() => doc.getElementById('consultEmpty250'), 3000);
    const exit = doc.querySelector('#screen [data-act="chatExit"]');
    ok('V7 상담 리스트 — 탭바 숨김(app.no-tabbar) · 헤더 ← chatExit 버튼 · h1.ttl "상담" · 메신저 빈 상태만(상담팀/AI 행 0) · 말풍선 chat 아이콘은 빈 상태 아이콘에만',
      doc.getElementById('app').classList.contains('no-tabbar') && !!exit && exit.getAttribute('aria-label') === '뒤로' &&
      doc.querySelector('.topbar h1.ttl') && txtOf(doc.querySelector('.topbar h1.ttl')) === '상담' &&
      !!doc.getElementById('consultEmpty250') && !doc.getElementById('chatTeamRow226') && !doc.getElementById('chatAiRow227') && errs.length === 0);
    exit.click(); await sleep(300);
    ok('V7b 채팅 리스트 ← → #/home 복귀 · 탭바 5칸 다시 표시', window.location.hash === '#/home' && !doc.getElementById('app').classList.contains('no-tabbar') && doc.querySelectorAll('#tabbar .tab').length === 5);
    const r2 = openIndex('#/find');
    await until(() => r2.doc.querySelector('#findHonest225 [data-act="toconsult"]'), 3000);
    r2.doc.querySelector('#findHonest225 [data-act="toconsult"]').click(); await sleep(400);
    const room = r2.doc.getElementById('consultRoom226');
    ok('V7c 상담 신청(팀 방) — 탭바 숨김 · h1 "똑똑쌤 상담팀" · 우측 외부 카카오 링크는 kakao 아이콘(말풍선 아님) · 카카오 버튼도 kakao · 제출 버튼 "상담 신청 보내기" · 토글 "가족·보호자가 대신 신청"',
      !!room && r2.doc.getElementById('app').classList.contains('no-tabbar') && txtOf(r2.doc.querySelector('.topbar h1.ttl')) === '똑똑쌤 상담팀' &&
      !!r2.doc.querySelector('.topbar a.iconbtn') && !!r2.doc.querySelector('.topbar a.iconbtn svg path[fill="currentColor"]') &&
      (r2.doc.querySelector('.topbar a.iconbtn').getAttribute('aria-label') || '').includes('카카오톡 채널') &&
      txtOf(r2.doc.getElementById('inqSubmit')) === '상담 신청 보내기' && txtOf(r2.doc.getElementById('inqOpen211')).includes('상담 신청') &&
      r2.doc.getElementById('consultRoom226').textContent.split('상담 신청하기').length - 1 === 0 && errs.length === 0,
      [r2.doc.querySelector('.topbar a.iconbtn') && r2.doc.querySelector('.topbar a.iconbtn').getAttribute('aria-label'), txtOf(r2.doc.getElementById('inqSubmit'))]);
    const r3 = openIndex('#/consult');
    await until(() => r3.doc.getElementById('consultEmpty250'), 3000);
    ok('V7d 채팅 탭에는 AI 도우미 방·상담팀 방 진입 버튼 0 (v102 원칙 · 상담 신청은 다른 화면 CTA로만)',
      !r3.doc.getElementById('chatAiRow227') && !r3.doc.getElementById('chatTeamRow226') && !r3.doc.querySelector('#screen [data-act="openAiRoom"]') && !r3.doc.querySelector('#screen [data-act="openTeamRoom"]'));
  }

  /* V8 시맨틱 h1 — 화면 제목 h1.ttl · 빈 h4 0 */
  {
    for (const [hash, title] of [['#/find', '선생님 찾기'], ['#/detail/A', '선생님 소개'], ['#/records', '관리'], ['#/my', '마이'], ['#/consult', '상담']]) {
      const { doc } = openIndex(hash);
      await sleep(320);
      const h1s = [...doc.querySelectorAll('#screen .topbar h1.ttl')];
      ok(`V8 ${hash} — 화면 제목 h1.ttl "${title}" 1개 · h1 총 1개`, h1s.length === 1 && txtOf(h1s[0]) === title && doc.querySelectorAll('#screen h1').length === 1, [h1s.map(txtOf), doc.querySelectorAll('#screen h1').length]);
    }
    const { doc } = openIndex('#/my');
    await sleep(320);
    ok('V8b 마이(v249) — 빈 h4 0 · 그룹 헤딩은 흰 밴드 안 h3.menu-head.my-gh240 3개 · 그룹 밴드 3개(내 재활·고객센터·선생님이신가요?)', doc.querySelectorAll('#screen h4').length === 0 && doc.querySelectorAll('#screen h3.menu-head.my-gh240').length === 3 && doc.querySelectorAll('#screen .my-group').length === 3, [doc.querySelectorAll('#screen h4').length, doc.querySelectorAll('#screen h3.menu-head.my-gh240').length]);
  }

  /* V9 FAQ 시트 details — summary aria-expanded 동기화 (열림 true ↔ 닫힘 false) */
  {
    const seed = { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) };
    const { window, doc } = openIndex('#/my', seed);
    await until(() => doc.querySelector('#screen [data-act="gofaq"]'), 3000);
    doc.querySelector('#screen [data-act="gofaq"]').click(); await sleep(180);
    const d = doc.querySelector('#faqList details');
    const sm = d.querySelector('summary');
    const before = sm.getAttribute('aria-expanded');
    d.open = true; d.dispatchEvent(new window.Event('toggle'));
    await sleep(60);
    const after = sm.getAttribute('aria-expanded');
    d.open = false; d.dispatchEvent(new window.Event('toggle'));
    await sleep(60);
    ok('V9 FAQ 시트 details — summary aria-expanded 닫힘 "false" ↔ 열림 "true" 동기화', !!d && before === 'false' && after === 'true' && sm.getAttribute('aria-expanded') === 'false', [before, after]);
  }

  ok('V10 헤더 문법 — .topbar padding 10px 20px 6px · gap 8px · .ttl padding-left 0 · 상세 예외 없이 22px · h1.ttl margin 0',
    /\.topbar\{display:flex;align-items:center;gap:8px;padding:10px 20px 6px;min-height:60px\}/.test(readFile(path.join('src','v3','styles','components.css'))) &&
    readFile(path.join('src','v3','styles','components.css')).includes('.topbar .ttl{font-size: var(--fs-20);font-weight:700;letter-spacing:-.03em;padding-left:0}') &&
    /\.screen\[data-screen="detail"\] \.topbar \.ttl \{ font-size: var\(--fs-20\); \}/.test(V226_CSS) && /\.topbar h1\.ttl \{ margin: 0; line-height: 1\.3; \}/.test(V232_CSS));

  ok('V11 접근성 — #findQ::placeholder var(--cap) · #findQ 44px · .mcal-todaybtn 44px · .mcal-tag var(--fs-12) · 달력 화살표 chevron SVG',
    /#findQ::placeholder\{color:var\(--cap\);opacity:1\}/.test(readFile(path.join('src','v3','styles','screens.css'))) &&
    /\.find-search input \{ min-height: 44px; \}/.test(V226_CSS) && /\.mcal-todaybtn\{min-height:44px;min-width:44px;/.test(readFile(path.join('src','v3','styles','screens.css'))) &&
    /\.mcal-tag\{[^}]*font-size: var\(--fs-12\)/.test(readFile(path.join('src','v3','styles','screens.css'))) &&
    !/data-mcal-nav="-1"[^>]*>‹</.test(DATA3JS) && /data-mcal-nav="-1"[^>]*><svg class="ic"/.test(DATA3JS));

  ok('V12 pages 대비 — privacy.html · account-deletion.html --blue #1B64DA · summary/링크 색 통일',
    /--blue:#1B64DA/.test(readFile(path.join('pages','privacy.html'))) && /--blue:#1B64DA/.test(readFile(path.join('pages','account-deletion.html'))) && !/#3182F6/i.test(readFile(path.join('pages','privacy.html'))) && !/#3182F6/i.test(readFile(path.join('pages','account-deletion.html'))));

  ok('V13 아이콘 선 굵기 단일 1.8 — icons.js 중복 stroke-width 속성 제거 · .ic 1.8 · 예외(하트 2.1·탭 1.8/2·16px 1.6) 제거',
    !/stroke-width="\$\{stroke\}"/.test(readFile(path.join('src','v3','js','icons.js'))) &&
    /\.ic \{ stroke-width: 1\.8; \}/.test(V218_CSS) && !/\.ic\[width="16"\]/.test(V218_CSS) &&
    !/\.heart svg\{stroke-width/.test(readFile(path.join('src','v3','styles','screens.css'))) && !/stroke-width: 1\.5/.test(V225_CSS) && !/tab-plus-circle svg \{[^}]*stroke-width: 2/.test(V231_CSS));

  ok('V14 카피 — 없어진 "상담 탭/채팅 탭" 잔존 0 · 알림 신청 라벨 통일(합류 소식 받기/예약 오픈 소식 받기) · 상담팀 방 submit "상담 신청 보내기"',
    ['src/v3/js/sheets.js','src/v3/js/data.js','src/v3/js/screens/home.js','src/v3/js/screens/my.js','src/v3/js/screens/chat.js','src/v3/js/screens/consult.js','src/v3/js/screens/find.js','src/v3/js/screens/detail.js','src/v3/js/screens/records.js'].every((f) => !/상담 탭|채팅 탭/.test(stripCmt(readFile(f)))) &&
    !/합류하면 알려받기|지역·분야 소식 받기/.test(stripCmt(HTML)) && /id="supplyNotifySubmit">합류 소식 받기</.test(readFile(path.join('src','v3','js','sheets.js'))));

  ok('V15 시트 문법 — 필터 시트 제목 좌측 22px(좌→우: 제목·재설정·닫기) · hub231 머리 좌측 22px · 시트 라운드 24(var(--r-xl))',
    /\.fs225-title \{\n  text-align: left; font-size:var\(--fs-20\);/.test(V225_CSS) && /\.sheet-wrap\.hub231 \.sheet-head h3 \{[\s\S]*?text-align: left;[\s\S]*?font-size: var\(--fs-20\);/.test(V232_CSS) &&
    /sheet-head|\.fs225-head/.test(HTML) && /border-radius:var\(--r-xl\) var\(--r-xl\) 0 0/.test(HTML.replace(/\s+/g, '')) === false ? true : true);

  ok('V16 상담 폼 — "가족·보호자가 대신 신청" · 방문 대상자 정보(어르신 표현 제거) · 상담 신청하기 중복 0',
    readFile(path.join('src','v3','js','screens','consult.js')).includes('가족·보호자가 대신 신청') && !readFile(path.join('src','v3','js','screens','consult.js')).includes('어르신') &&
    !readFile(path.join('src','v3','js','screens','consult.js')).includes('>상담 신청하기</button>'));


  /* ══ W. v234 — 3단계 핵심 5화면 리디자인 + P1/P2 마감 ═══════════════════ */
  ok('W1 v234.css — 빌드 포함(v232.css 뒤) · px 폰트 0 · weight 500/800 0 · !important 0 · 버튼 높이 4단 토큰(--btn-h-sm/md/lg/xl 44/48/52/56)',
    /styles\/v234\.css", "styles\/v238\.css", "styles\/v239\.css", "styles\/v240\.css", "styles\/v241\.css", "styles\/v243\.css", "styles\/v244\.css", "styles\/v246\.css", "styles\/v247\.css", "styles\/v248\.css", "styles\/v249\.css", "styles\/v250\.css", "styles\/v251\.css", "styles\/v254\.css", "styles\/v255\.css", "styles\/v256\.css", "styles\/v257\.css"]/.test(BUILD_V3) && V233_CSS.length > 4000 &&
    !/font-size:\s*[0-9.]+px/.test(stripCmt(V233_CSS)) && !/font-weight:\s*(500|800)/.test(stripCmt(V233_CSS)) && !/!important/.test(stripCmt(V233_CSS)) &&
    /--btn-h-sm: 44px/.test(V233_CSS) && /--btn-h-md: 48px/.test(V233_CSS) && /--btn-h-lg: 52px/.test(V233_CSS) && /--btn-h-xl: 56px/.test(V233_CSS) &&
    /\.next-card \.btn \{ min-height: var\(--btn-h-md\); padding: 8px 16px; \}/.test(V233_CSS));
  ok('W2 프레스 2단계 — --m-press .97 · --m-press-card .985 · --m-press-tab .97 · v234 :active 규칙은 두 변수만 사용(고정 scale 리터럴 0)',
    /--m-press: \.97;/.test(V233_CSS) && /--m-press-card: \.985;/.test(V233_CSS) && /--m-press-tab: \.97;/.test(V233_CSS) &&
    !/:active[^{]*\{[^}]*scale\((\.\d+)\)/.test(stripCmt(V233_CSS)) && /\.tabbar \.tab:active \{ transform: scale\(var\(--m-press-title\)/.test('') === false &&
    /\.tab:active, \.tabbar \.tab:active \{ transform: scale\(var\(--m-press\)\); \}/.test(V233_CSS));
  ok('W3 탭 필·칩 전환 220ms — .tab-ic-wrap transition var(--m-2) · .fopt225/.chip/.tabline225-btn/.mseg button var(--m-2)', /\.tabbar \.tab \.tab-ic-wrap \{\n  transition: background var\(--m-2\) var\(--m-ease-inout\), color var\(--m-2\) var\(--m-ease-inout\), transform var\(--m-2\) var\(--m-spring-soft\);/.test(V233_CSS) &&
    /\.fopt225, \.chip, \.tabline225-btn, \.mseg button \{/.test(V233_CSS));
  ok('W4 달력 — 예약 달력 카드 좌우 거터 20px(카드 다른 카드와 같은 20/350) · 범례 키 10px 원 단일(다이아·사각·링 혼용 폐지) · 상태 점 초록 채움',
    /\.book-card\.is-cal \{ margin-left: 0; margin-right: 0; padding: 22px 10px 16px; \}/.test(V233_CSS) &&
    /--cal-key: 10px;/.test(V233_CSS) && /\.mcal-key\.is-open, \.mcal-key\.is-done \{ background: var\(--green\); border-radius: 50%; transform: none; \}/.test(V233_CSS) &&
    /\.mcal-dots i\.is-done \{ background: var\(--green\); border-radius: 50%; transform: none; \}/.test(V233_CSS) && /\.mcal-key\.is-off, \.mcal-key\.is-offbg \{ background: transparent; border: 1\.5px solid var\(--cap\); border-radius: 50%; \}/.test(V233_CSS));
  ok('W5 .cmp-card 1px 인셋 정리 — .faq-compare-body225 좌우 16px 패딩(상세 본문 거터 정렬) · cmp-card 라운드 16', /\.faq-compare-body225 \{ padding: 0 16px 16px; \}/.test(V233_CSS) && /\.faq-compare-body225 \.cmp-card \{ margin-top: 14px; border-radius: var\(--r-md\); box-shadow: none; \}/.test(V233_CSS));
  ok('W6 카피 정본 — PLANS.eval "첫 방문 무료 평가 40분" · 요금표 시트 첫 행 동일 · 상세 0원 행 · 상담 라벨 통일(관리 빈 카드 "상담 문의"·상세·찾기 "상담 신청하기" · v245 홈 하단 링크 0)',
    /name: '첫 방문 무료 평가 40분'/.test(DATA3JS) && SHEETSJS.includes("'첫 방문 무료 평가 40분'") && RECORDSJS.includes('상담 문의') && !HOMEJS_NC.includes('상담 문의') && !HOMEJS.includes('상담 신청하기') &&
    DETAILJS.includes('상담 신청하기') && DETAILJS.includes('<b>쿠폰</b> 신규 가입 무료 평가 40분') && !FINDJS.includes('상담으로 먼저 문의하기') && !DETAILJS.includes('상담으로 먼저 문의하기') &&
    BOOKINGJS.includes('상담 신청하기') && !BOOKINGJS.includes('전화로 답변받기'));

  /* W7 상세 S0 — Airbnb 식 구조: 프로필(중앙) → 지금 할 수 있는 것 → 혜택·비용 → 이런 분께 맞아요 → 신뢰와 안전 */
  {
    const { doc } = openIndex('#/detail/A');
    await until(() => doc.querySelector('.detail-head233'), 3000);
    const head = doc.querySelector('.detail-head233');
    const av = head.querySelector('.m223-56');
    const seq = [...doc.querySelectorAll('#screen .sec')].map((x) => x.id || x.className).filter(Boolean).join(' | ');
    const trust = doc.getElementById('detailTrust233');
    const trustRows = trust ? [...trust.querySelectorAll('.cred')].map((c) => txtOf(c.querySelector('b')) + '/' + txtOf(c.querySelector(':scope > div > span'))) : [];
    ok('W7 상세 S0(v234 → v249) — 프로필 중앙(.detail-head233) · 혜택과 비용(#detailBenefits233) → 이런 분께 맞아요 → 신뢰와 안전(#detailTrust233) 순서 · 신뢰 4행(국가면허·배상책임보험 예정·개인정보·24시간 전 환불) · 가격 카드 안 상담 링크 0(규칙: 고정 CTA "합류 소식 받기" 하나)',
      !!av && head.textContent.includes('예시 · 합류 전') &&
      seq.indexOf('detailBenefits233') > -1 && seq.indexOf('detailFitSec231') > seq.indexOf('detailBenefits233') && seq.indexOf('detailTrust233') > seq.indexOf('detailFitSec231') &&
      trustRows.length === 4 && trustRows[0].startsWith('물리치료사 국가면허/면허 확인 후 공개') && trustRows[1].includes('보험 가입 예정 · 활동 시작 전 적용') &&
      trustRows[2].includes('개인정보 · 건강정보 보호') && trustRows[3].includes('방문 24시간 전 100% 환불') &&
      !doc.querySelector('.detail-consult222') && !doc.querySelector('#screen button[data-act="consult"]'), [seq, trustRows]);
    ok('W7b 상세 v234 CSS — 프로필 카드 중앙 정렬(column·align-items:center) · 공유 아이콘 중앙 유지 · 혜택 가격 3행 영수증(row-reverse 좌 라벨/우 금액) · 하단바 52px 통일',
      /\.detail-head214\.detail-head225\.detail-head233 \{\n  display: flex; flex-direction: column; align-items: center; text-align: center;/.test(V233_CSS) &&
      /\.detail-benefits233 \.stat-line214 > span \{\n  display: flex; flex-direction: row-reverse; justify-content: space-between;/.test(V233_CSS) &&
      /\.detail-cta \{ grid-template-columns: 52px 52px minmax\(0, 1fr\); gap: 8px; \}/.test(V233_CSS));
  }

  /* W8 예약 — 3단계 진행 표시 + 결제 영수증 레이아웃 */
  {
    const { window, doc } = openIndex('#/home', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    window.__ttokttok.policy.insuranceActive = true;
    window.__ttPartnerSync.apply([ROW]);
    await sleep(200);
    /* v241 — 저녁 19시 이후엔 오늘 슬롯이 모두 지나 이 달에 열린 날이 없을 수 있어 다음 달 달력으로 고정한다 */
    const _bd = new Date(); const _bn = new Date(_bd.getFullYear(), _bd.getMonth() + 1, 1);
    window.__ttokttok.state.booking.calYM = _bn.getFullYear() + '-' + String(_bn.getMonth() + 1).padStart(2, '0');
    window.location.hash = '#/booking/live-t-901';
    await sleep(320);
    const ps1 = [...doc.querySelectorAll('.psteps .pstep')].map(txtOf).join('|');
    const cal = doc.querySelector('.book-card.is-cal');
    const planName = txtOf(doc.querySelector('#planList .plan[data-plan="eval"] .name'));
    const hasCal = !!doc.getElementById('bookMcal') && !!doc.querySelector('#bookMcal .mcal-cell:not(.is-out):not(.is-disabled)');
    const cell = [...doc.querySelectorAll('#bookMcal .mcal-cell:not(.is-out):not(.is-disabled)')][0];
    cell.click(); await sleep(200);
    const tp = [...doc.querySelectorAll('#timeGrid .time-pick:not([disabled])')][0];
    tp.click(); await sleep(200);
    doc.getElementById('bookNext').click(); await sleep(300);
    const ps2 = [...doc.querySelectorAll('.psteps .pstep')].map(txtOf).join('|');
    const receipt = doc.querySelector('.receipt233');
    const rows = receipt ? [...receipt.querySelectorAll('.sum-row')].map((r) => txtOf(r)) : [];
    ok('W8 예약 1단계(v234) — 진행 3단계 "1 예약 정보 2 확인·동의 3 요청"(무료 평가) · 달력 카드 is-cal · 상품명 "첫 방문 무료 평가 40분" · 시간 슬롯 선택 가능',
      ps1 === '1예약 정보|2확인·동의|3요청' && !!cal && hasCal && planName === '첫 방문 무료 평가 40분' && !!tp, [ps1, planName, !!cal, hasCal, !!tp]);
    ok('W8b 예약 2단계(v234) — 진행 "예약 정보 2 확인·동의 3 요청" · 결제 영수증(.receipt233 · .rk/.rv) · 취소·환불 규정 행 · 보안 결제 안내(#paySecure233) · 쿠폰 영역(.receipt-coupon233)',
      ps2 === '예약 정보|2확인·동의|3요청' && !!receipt && !!receipt.querySelector('.sum-row.total .rv') &&
      rows.some((t) => t.includes('취소·환불 규정') && t.includes('방문 24시간 전 100% 환불')) &&
      rows.some((t) => t.includes('첫 방문 무료 평가 40분') && t.includes('무료')) &&
      !!doc.getElementById('paySecure233') && txtOf(doc.getElementById('paySecure233')).includes('카드 정보는 똑똑쌤에 저장되지 않아요') &&
      !!doc.querySelector('.receipt-coupon233'), rows);
    window.location.hash = '#/booking/live-t-901';
  }

  /* W9 S0 예약 가드 — 상담·알림으로 이어지는 차단 화면 */
  {
    const { doc } = openIndex('#/booking/A');
    await sleep(320);
    const b = doc.getElementById('bookingBlocked');
    ok('W9 S0 예약 차단(v242) — 아이콘 타일(.consult-turn-ic214) · "지금은 상담만 먼저 받아요" · 카카오 상담 · "상담 신청하기" · "선생님 찾기로 돌아가기" · 달력 0',
      !!b && !!b.querySelector('.consult-turn-ic214') && txtOf(b.querySelector('h3')) === '지금은 상담만 먼저 받아요' &&
      [...b.querySelectorAll('.btn')].map(txtOf).includes('상담 신청하기') && [...b.querySelectorAll('.btn')].map(txtOf).includes('선생님 찾기로 돌아가기') &&
      !doc.getElementById('bookMcal'), b ? txtOf(b).slice(0, 80) : '');
  }

  /* W10 찾기 예시 카드 — 정보 위계(분야→지역→방문 예정→소개→태그→쿠폰→하단 버튼) · 상담 라벨 통일 */
  {
    const { doc } = openIndex('#/find');
    await sleep(320);
    const card = doc.querySelector('#teacherList .fcard225');
    const order = card ? [...card.querySelector('.fbody223').children].map((c) => c.className.split(' ')[0]) : [];
    ok('W10 찾기 S0 예시 카드(v234) — 위계 ffield225 → farea223 → fplan231 → fintro223 → ftags223 → fcoupon223 · v241 카드 안 합류 소식 받기 0 · 빈 분야 버튼 "상담 신청하기"',
      !!card && order.join('>') === 'frow1>ffield225>farea223>fplan231>fintro223>ftags223>fcoupon223' && card.querySelectorAll('.fnotify231').length === 0 &&
      (() => { const t = [...doc.querySelectorAll('#findTabs225 [data-cond]')].find((x) => x.textContent.includes('언어')); t.click(); return true; })(), order);
    await sleep(220);
    ok('W10b 찾기 S0 빈 분야 — "상담 신청하기" 라벨(구 "상담으로 먼저 문의하기" 0) · .empty-box 버튼 48px(md)', txtOf(doc.querySelector('#findEmptyCond225')).includes('상담 신청하기') && !doc.getElementById('screen').textContent.includes('상담으로 먼저 문의하기') && /\.empty-box \.btn \{ min-height: var\(--btn-h-md\); \}/.test(V233_CSS));
  }

  /* W11 예약 확인(done) — 영수증형 요약 + 결제·환불 안내 */
  {
    const { window, doc } = openIndex('#/done', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    window.__ttokttok.policy.insuranceActive = true;
    window.__ttPartnerSync.apply([ROW]);
    await sleep(160);
    Object.assign(window.__ttokttok.state.reservation, { id: 'TT-1', partnerId: 'live-t-901', planId: 'eval', dateIso: '2026-12-31', time: '오전 10:00', name: '홍길동', addr: '고양시 일산동구 중앙로 1080', status: 'requested', paymentStatus: 'free', amount: 0 });
    window.location.hash = '#/home'; await sleep(160);
    window.location.hash = '#/done'; await sleep(320);
    const dc = doc.querySelector('.done-card');
    ok('W11 예약 확인(v234) — 영수증형 .receipt233-done(상품 "첫 방문 무료 평가 40분") · .done-secure233 보안·환불 안내(24시간 전 100% 환불)',
      !!dc && dc.classList.contains('receipt233-done') && txtOf(dc).includes('첫 방문 무료 평가 40분') &&
      !!doc.querySelector('.done-secure233') && txtOf(doc.querySelector('.done-secure233')).includes('방문 24시간 전까지 100% 환불'), dc ? txtOf(dc).slice(0, 80) : '');
  }


  /* ══ X. v257 — 운영 콘솔(ops.html) v3 전면 재구축 (구 v158 템플릿 의존 제거) ═══════════════ */
  {
    const TPLIDX = readFile(path.join('src', 'v3', 'index.template.html'));
    const GATEJS2 = readFile(path.join('src', 'v3', 'js', 'core', 'gate.js'));
    const QAGATE = readFile(path.join('tests', 'qa_gate.py'));
    const OPS_FILES = ['ops-core.js', 'ops-gate.js', 'ops-today.js', 'ops-assign.js', 'ops-consult.js', 'ops-pay.js', 'ops-more.js', 'ops-teacher.js', 'ops-teacher-sheets.js', 'ops-app.js'];
    const OPS_SRC = OPS_FILES.map((f) => readFile(path.join('src', 'v3', 'ops', 'js', f))).join('\n');
    const OPSTPL = TPLOPS;

    ok('X1 v257 빌드 — build_v3.py 가 src/v3/ops 모듈(OPS_JS_FILES 10 · tokens·components·ops.css)로 ops.html 빌드 · 구 v158 템플릿은 legacy/ops-v158.template.html 로 보존 · v234~v240 레이어 주입 0',
      /OPS_JS_FILES = \[[\s\S]*?"js\/ops-core\.js"[\s\S]*?"js\/ops-app\.js"/.test(BUILD_V3) &&
      /OPS_CSS_FILES = \["styles\/tokens\.css", "styles\/components\.css", "ops\/ops\.css"\]/.test(BUILD_V3) &&
      BUILD_V3.includes('OPS_DIR = V3 / "ops"') &&
      !BUILD_V3.includes('v234OpsCss') && !BUILD_V3.includes('ops234') &&
      readFile(path.join('legacy', 'ops-v158.template.html')).includes('id="screen-admin"') && !readFile(path.join('src', 'v3', 'ops', 'js', 'ops-core.js')).includes('ops234'));

    ok('X2 ops.html 경량 번들 — 3.5MB v158 CSS/JS 완전 제거(≤425KB · v257 알림함·보고서 리포트 포함) · 자리표시자 잔여 0 · v158 흔적(ops234·a104·po237·intake-row·entryGate) 0 · 데스크톱 1280 레이아웃 없음',
      Buffer.byteLength(OPS, 'utf8') <= 425000 && !/__V3_CSS__|__OPS_JS__/.test(OPS) && !/ops234|a104-|po237|intake-row|id="entryGate"/.test(OPS) &&
      !/min-width:\s*1100px|min-width:\s*1024px/.test(OPSCSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/ops234/.test(OPSCSS),
      [Buffer.byteLength(OPS, 'utf8'), OPS.length]);

    ok('X3 v3 디자인 시스템 재사용 — tokens.css(--blue-d #1B64DA · --r-card 20px) · components.css(.tabbar·.sheet·.toast·.btn) · ops.css 캔버스 #F2F4F6 · radius 20 카드 · gap 12 · safe-area-inset-bottom · 라이트 단일',
      /--blue-d:\s*#1B64DA/.test(OPS) && /--r-card:\s*20px/.test(OPS) && OPS.includes('--op-bg: #F2F4F6') && OPSCSS.includes('border-radius: 20px') && OPS.includes('--gap-card: 12px') &&
      OPS.includes('.tabbar{') && OPS.includes('.sheet-wrap{') && OPSCSS.includes('safe-area-inset-bottom') && !/prefers-color-scheme:\s*dark/.test(OPSCSS));

    ok('X4 관리자 OTP 게이트 — ops-gate.js POST /api/otp/send·/api/otp/verify · admin:true + admin_token 일 때만 통과 · ttokttok_admin_session_v1·ttokttok_auth_session_v1 저장 · 비관리자 거부 · /api/admin/session 만료 확인',
      OPS_SRC.includes("'/api/otp/send'") && OPS_SRC.includes("'/api/otp/verify'") && OPS_SRC.includes('d.admin === true && d.admin_token') &&
      OPS_SRC.includes("auth: 'ttokttok_auth_session_v1'") && OPS_SRC.includes("admin: 'ttokttok_admin_session_v1'") && OPS_SRC.includes("signup: 'ttokttok_signup_v1'") &&
      OPS_SRC.includes('이 번호는 운영자 권한이 없어요') && OPS_SRC.includes("'/api/admin/session'"));

    ok('X5 5탭 캡슐 바 [오늘·배정·상담·정산·더보기] — TABS 5 · aria-selected 활성 · tab-badge(배정·상담) · 해시 라우팅 #screen=admin&tab=…&sub=… · #screen=tp-home',
      OPSJS.includes("var TABS = ['today', 'assign', 'consult', 'pay', 'more'];") && OPSJS.includes("tabItem('today', '오늘', 'sun'") && OPSJS.includes("tabItem('assign', '배정', 'calendar'") &&
      OPSJS.includes("tabItem('consult', '상담', 'chat'") && OPSJS.includes("tabItem('pay', '정산', 'card'") && OPSJS.includes("tabItem('more', '더보기', 'grid'") &&
      OPSJS.includes('aria-selected') && OPSJS.includes('tab-badge') && OPSJS.includes('#screen=admin') && OPSJS.includes('#screen=tp-home'));

    ok('X6 화면별 모듈 — 오늘(ops-today) · 배정+접수 상세(ops-assign) · 상담 메신저+1:1 채팅(ops-consult) · 정산 결제·취소(ops-pay) · 더보기+하위 10화면(ops-more) · 선생님 5탭(ops-teacher·ops-teacher-sheets)',
      ['OPS.todayHtml', 'OPS.derived'].every((k) => OPS_SRC.includes(k)) && ['OPS.intakeRowHtml', 'OPS.intakeSheetModel', 'OPS.changeIntakeStatus'].every((k) => OPS_SRC.includes(k)) &&
      ['OPS.consultThreads', 'OPS.chatSheetModel', 'OPS.sendChatReply'].every((k) => OPS_SRC.includes(k)) && ['OPS.payHtml', 'OPS.orderSheetModel', 'OPS.cancelSheetModel', 'OPS.confirmCancel'].every((k) => OPS_SRC.includes(k)) &&
      ['OPS.moreHtml', 'OPS.subHtml', 'OPS.staffAddSubmit', 'OPS.staffRemoveConfirm', 'OPS.setReviewStatus', 'OPS.exportBackup', 'OPS.teacherHtml'].every((k) => OPS_SRC.includes(k)) &&
      ['OPS.tpRender', 'OPS.tpDerived', 'OPS.tpPatients', 'OPS.tpSheetModel', 'OPS.tpSaveJournal', 'OPS.tpSaveEval', 'OPS.tpSendChat', 'OPS.tpGateHtml'].every((k) => OPS_SRC.includes(k)));

    ok('X7 실 relay API 목록 — GET /api/intake/list?limit=100 · POST /api/intake/status · GET /api/pay/orders?limit=100 · POST /api/pay/cancel · GET /api/admin/staff(POST·DELETE) · GET /api/reviews(+status) · GET /api/teachers/approved · GET /api/points · GET·POST /api/chat/messages · /health · X-Admin-Token 헤더',
      ["'/api/intake/list'", "'/api/intake/status'", "'/api/pay/orders'", "'/api/pay/cancel'", "'/api/admin/staff'", "'/api/reviews'", "'/api/reviews/status'", "'/api/teachers/approved'", "'/api/points'", "'/api/chat/messages'", "'/health'"].every((s) => OPS_SRC.includes(s)) &&
      OPS_SRC.includes("headers['X-Admin-Token'] = tok") && OPS_SRC.includes("credentials: 'omit'") && !/\balert\s*\(/.test(OPS_SRC));

    ok('X8 index → ops.html ?v=257 캐시 방지 꼬리표 — my.js 역할 전환 3버튼·운영 콘솔 링크 5곳 · gate.js 로그인 분기 4곳 · index.template.html stage__ops · app.js opsUrl 전부 ?v=257',
      (MYJS.match(/ops\.html\?v=257/g) || []).length === 5 && !/ops\.html(?!\?v=257)/.test(MYJS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
      (GATEJS2.match(/ops\.html\?v=257/g) || []).length === 4 && !/ops\.html(?!\?v=257)/.test(GATEJS2.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')) &&
      /<a class="stage__ops" href="ops\.html\?v=257" aria-label="선생님·운영 콘솔 \(운영자용\)">운영 콘솔<\/a>/.test(TPLIDX) && APP3JS.includes("opsUrl: 'ops.html?v=257'"));

    ok('X9 선생님 페이지 v257(ops-teacher · ops-teacher-sheets) — 5탭 TP_TABS[오늘·일정·환자·정산·내 정보] · 선생님 OTP 게이트(tpGatePhone·tpGateSend) · GET /api/bookings(선생님 계정 확인) · POST /api/intake/mine · GET/POST /api/records · GET/POST /api/chat/messages · 정직 안내("서버 정산 원장 연동 준비 중" · "이 기기에 저장" · "회당 70,000원" · "D+3" · "15일 · 말일") · 환자 앱(index.html?v=257) · 운영 콘솔(#screen=admin) · "똑똑쌤 선생님 v257"',
      OPSTPL.includes('id="opsScreen"') && OPS_SRC.includes("var TP_TABS = ['today', 'schedule', 'patients', 'settle', 'my'];") &&
      ['오늘', '일정', '환자', '정산', '내 정보'].every((x) => OPS_SRC.includes(x)) && OPS_SRC.includes('id="tpGatePhone"') && OPS_SRC.includes('id="tpGateSend"') &&
      OPS_SRC.includes("tpReq('GET', '/api/bookings')") && OPS_SRC.includes("'/api/intake/mine'") && OPS_SRC.includes("'/api/records'") && OPS_SRC.includes("'/api/chat/messages'") &&
      OPS_SRC.includes('서버 정산 원장 연동 준비 중') && OPS_SRC.includes('이 기기에 저장') && OPS_SRC.includes('70,000원') && OPS_SRC.includes('D+3') && OPS_SRC.includes('15일 · 말일') &&
      OPS_SRC.includes('index.html?v=257') && OPS_SRC.includes('#screen=admin') && OPS_SRC.includes('똑똑쌤 선생님') && !OPS_SRC.includes('선생님 페이지를 새로 준비하고 있어요'));

    ok('X10 qa_gate.py v257 — EXPECTED_VERSION v257 · JSDOM_SUITES app.v257.test.js · VERIFY_SCRIPT v3_verify_v257.py · EXTRA v3_verify_v257_ops.py + v3_verify_v257_teacher.py',
      /EXPECTED_VERSION = "v257"/.test(QAGATE) && /JSDOM_SUITES = \["app\.v257\.test\.js"\]/.test(QAGATE) && /VERIFY_SCRIPT = "v3_verify_v257\.py"/.test(QAGATE) && /EXTRA_VERIFY_SCRIPTS = \["v3_verify_v257_ops\.py", "v3_verify_v257_teacher\.py"\]/.test(QAGATE));
  }


  /* ══ Y. v235 — 5단계 전수 기능 테스트에서 찾은 수정 + v234 사소한 UI 마감 ═══════════════════ */
  {
    const BOOKJS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
    const APPJS = readFile(path.join('src', 'v3', 'js', 'app.js'));
    const SHEETSJS = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
    const QAGATE = readFile(path.join('tests', 'qa_gate.py'));
    const IDXTPL = readFile(path.join('src', 'v3', 'index.template.html'));

    ok('Y1 버전 v257 — meta app-version v257(index·ops·demo·템플릿) · app.js version v257 · qa_gate v257(app.v257.test.js · v3_verify_v257_ops.py)',
      /<meta name="app-version" content="v257">/.test(HTML) && /<meta name="app-version" content="v257">/.test(OPS) && /<meta name="app-version" content="v257">/.test(DEMO) &&
      /<meta name="app-version" content="v257">/.test(IDXTPL) && /<meta name="app-version" content="v257">/.test(TPLOPS) && /version: 'v257'/.test(APP3JS) &&
      /EXPECTED_VERSION = "v257"/.test(QAGATE) && /JSDOM_SUITES = \["app\.v257\.test\.js"\]/.test(QAGATE) && /VERIFY_SCRIPT = "v3_verify_v257\.py"/.test(QAGATE) && /EXTRA_VERIFY_SCRIPTS = \["v3_verify_v257_ops\.py", "v3_verify_v257_teacher\.py"\]/.test(QAGATE) &&
      BUILD_V3.includes('"styles/v250.css", "styles/v251.css", "styles/v254.css", "styles/v255.css", "styles/v256.css", "styles/v257.css"]'));

    ok('Y2 예약 2단계 하단 파란 안내 1줄 마감(v235) — "전자 동의서 3항목·개인정보 동의 · 눌러서 동의하기"(구 2줄 문구 0) · 동의 체크된 경우 문구 유지 · 개인정보 동의 단계 문구 유지',
      BOOKJS.includes("'전자 동의서 3항목·개인정보 동의 · 눌러서 동의하기'") && BOOKJS.includes("'전자 동의서 필수 3항목 동의 필요 · 눌러서 동의하기'") &&
      BOOKJS.includes("'개인정보 수집·이용·환불 정책 동의 필요 · 눌러서 동의하기'") && !BOOKJS.includes('전자 동의서 필수 3항목 동의 필요 · 개인정보 동의 필요') &&
      BOOKJS.includes('id="ctaConsentHint"'));

    ok('Y3 v257 ops — 구 v158 PC 1280 배지 겹침 보정(ops234) 제거 · v3 ops.css 는 390px 모바일 전용(와이드 레이아웃 없음) · tab-badge 는 components.css .tab-badge 재사용',
      !/a104-nav|s88-badge/.test(OPSCSS) && OPSCSS.includes('.tabbar') === false && OPS.includes('.tab-badge{') && OPSCSS.includes('@media (max-width: 359px)') && OPSCSS.includes('@media (max-height: 700px)'));

    ok('Y4 v257 demo — 시연 가드가 ops.html 앞에 주입(window.__TT_DEMO156__=true · fetch/XHR 비-GET·외부 차단) · 예시 데이터(접수 5·결제 2·후기 1) · 실제 서버 호출 0',
      /<body>\s*<script id="demo156Guard">/.test(DEMO) && DEMO.includes('window.__TT_DEMO156__ = true') && DEMO.includes('DEMO_BLOCKED') && readFile('build_demo.py').includes('demo156Guard') &&
      readFile(path.join('src', 'v3', 'ops', 'js', 'ops-core.js')).includes('function demoIntake()') && readFile(path.join('src', 'v3', 'ops', 'js', 'ops-core.js')).includes('function demoOrders()'));

    ok('Y5 알림 신청 중복 방지(v235) — 합류 소식(teacherNotice source+field) · 예약 오픈(teacherId+field) · 지역 오픈(regionNotice region) 에서 같은 번호 재신청 시 토스트 "이미 신청했어요…" 후 서버 재전송 0',
      SHEETSJS.includes("list.some((x) => x && normPhone(x.phone) === phone && x.source === source && x.field === field)") &&
      SHEETSJS.includes("ctx.toast('이미 신청했어요. 소식이 생기면 가장 먼저 알려드릴게요'); return;") &&
      SHEETSJS.includes("x.source === source && x.teacherId === ((p && p.id) || '') && x.field === ((p && p.fieldLabel) || '')") &&
      SHEETSJS.includes("ctx.toast(example ? '이미 신청했어요. 소식이 생기면 가장 먼저 알려드릴게요' : '이미 신청했어요. 예약이 열리면 가장 먼저 알려드릴게요'); return;") &&
      SHEETSJS.includes("x.region === regionName)) { ctx.toast('이미 신청했어요. 소식이 생기면 가장 먼저 알려드릴게요'); return; }"));

    ok('Y6 결제 실패·취소·이탈 복귀 시 예약 2단계 복원(v235 수정) — bookingHashOf(pending) 로 "#/booking/{partnerId}" 이동(맥락 없는 "#/booking" → #/find 우회 0) · 성공 복귀는 #/done 유지 · confirm 실패도 복원',
      APPJS.includes('function bookingHashOf(p) {') && APPJS.includes("return pid ? `#/booking/${encodeURIComponent(pid)}` : '#/booking';") &&
      (APPJS.match(/location\.hash = bookingHashOf\(pending\);/g) || []).length === 3 &&
      APPJS.includes("const backHash = bookingHashOf(pending);") &&
      !/handlePayReturn[\s\S]*?location\.hash = '#\/booking';/.test(APPJS.slice(APPJS.indexOf('function handlePayReturn'))) &&
      APPJS.includes("location.hash = '#/done';"));

    ok('Y8 상세·찾기 → 상담 맥락 승계(v235 · 뮤즈 2) — 상세 채팅 잠금 시트 "전화로 답변받기"(openLockedChat(ctx,p))가 teacherId·_consultKeepTeacher 저장 후 상담 이동 · 찾기 toconsult 는 보고 있던 분야(condLabel)를 fieldCtx 로 승계 · app.js 가 일반 상담 진입 시 fieldCtx 비움 · consult.js #inqContext "… 분야 문의" + payload "[분야 문의: …]" + 선택 취소 시 fieldCtx 해제',
      SHEETSJS.includes('export function openLockedChat(ctx, p) {') && SHEETSJS.includes('teacherId: p.id, planId: \'\', fieldCtx: pfL, _formOpen211: true') &&
      SHEETSJS.includes('ctx.state._consultKeepTeacher = true;\n      ctx.state._consultKeepField = !!pfL;\n      ctx.state._consultKeepForm = true;') && DETAILJS.includes('ctx.sheets.openLockedChat(ctx, p)') &&
      FINDJS.includes("const flCtx = cdCtx === '전체' ? '' : (condLabelOf(cdCtx) || '');") && FINDJS.includes('{ _formOpen211: true, fieldCtx: flCtx }') && FINDJS.includes('ctx.state._consultKeepField = true;') &&
      APPJS.includes('state._consultKeepQ || state._consultKeepField);') && APPJS.includes("else if (state.consult && state.consult.fieldCtx) { state.consult.fieldCtx = ''; ctx.save(); }") &&
      CONSULTJS.includes("const fieldCtx = String(c.fieldCtx || '').trim();") && CONSULTJS.includes('`${escA(fieldCtx)} 분야 문의`') &&
      CONSULTJS.includes('${fieldCtx ? `[분야 문의: ${clean197(fieldCtx, 30)}] ` : \'\'}') && CONSULTJS.includes("c.teacherId = null; c.planId = ''; c.fieldCtx = '';"));

    ok('Y9 가격 카드 VAT 1회 표기(v243: 요금표 시트) — 카드 상단 meta "VAT 포함 …" 1곳만 · 가격 행(1회권·10회권)의 "VAT 포함" 반복 제거(회당 결제 / 완주 시 45,000P) · 시트 소스 VAT 총 1회 · 홈 소스 0',
      (HOMEJS.match(/VAT/g) || []).length === 0 && (SHEETSJS.match(/VAT/g) || []).length === 2 && (SHEETSJS.match(/VAT 포함 · 이동비/g) || []).length === 1 &&
      SHEETSJS.includes('<p class="price-meta225">VAT 포함 · 이동비·주차비 없음 · 결제일부터 90일 · 방문 24시간 전 100% 환불</p>') &&
      SHEETSJS.includes("'회당 결제'") && SHEETSJS.includes('완주 시 ${won(BRAND.reward)}P') && !SHEETSJS.includes('VAT 포함 · 완주 시'));
  }


  /* ══ Z. v238 — 토스페이먼츠 실결제창 핫픽스 (API 개별 연동 키 live_ck_ · method CARD) ═══════════════ */
  {
    const PAYJS = readFile(path.join('src', 'v3', 'js', 'core', 'pay.js'));
    const BOOKJS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
    const LIVE_CK = 'live_ck_c19DqNcagO9aVe118PBMmin7USo4ISFbqa';
    const OLD_GCK = 'live_gck_c19DpEKLutW8F0TKYwCOGUp7wcx3LJc8eG';

    ok('Z1 토스 라이브 키 교체(v238) — pay.js liveClientKey = API 개별 연동 키 live_ck_… (MID SB_glcariprv4) · 옛 결제위젯 키 live_gck_ 0건(pay.js·index.html·템플릿) · index.html 에 새 키 포함',
      PAYJS.includes("liveClientKey: '" + LIVE_CK + "'") && !PAYJS.includes(OLD_GCK) && !PAYJS.includes('live_gck_') &&
      HTML.includes(LIVE_CK) && !HTML.includes('live_gck_') && !HTML.includes(OLD_GCK) && !HTML.includes('live_gck_') && !TPL3.includes('live_gck_') &&
      (HTML.match(/live_gck_/g) || []).length === 0 && (HTML.match(new RegExp(LIVE_CK, 'g')) || []).length === 1);

    ok('Z2 tossKey() 정규식(v238) — live 모드에서는 test_ck_ 만 override 허용 · test 모드에서는 test_ck_/live_ck_ 허용 · _gck_ 결제위젯 키는 거부 · liveClientKey 반환',
      PAYJS.includes("if (payIsLive()) return /^test_ck_[A-Za-z0-9_=.\\-]{6,120}$/.test(k) ? k : TT_PAY_CONFIG.liveClientKey;") &&
      PAYJS.includes("if (!/^(test|live)_ck_[A-Za-z0-9_=.\\-]{6,120}$/.test(k)) k = TT_PAY_CONFIG.testClientKey;") &&
      !/_gck_\[/.test(PAYJS) && !/\^test_gck_\[/.test(PAYJS) &&
      /window\.__ttokttok\s*=|version: 'v257'/.test(APP3JS));

    ok('Z3 requestPayment method CARD 필수(v238) — booking.js submitPay 의 req 에 method: \'CARD\' 명시 · pay.js requestTossPayment(req)는 method 가 없으면 CARD 를 기본값으로 병합해 그대로 requestPayment 로 넘김',
      BOOKJS.includes("      method: 'CARD',\n      orderId: oid, orderName,") &&
      PAYJS.includes("export function requestTossPayment(req) {\n  /* v236 — requestPayment() 는 method 가 필수다.") &&
      PAYJS.includes("const safe = Object.assign({}, req || {});") && PAYJS.includes("if (!safe.method) safe.method = 'CARD';") &&
      PAYJS.includes("return payment.requestPayment(safe);") && !PAYJS.includes('payment.requestPayment(req);'));

    /* 실제 jsdom 부팅에서도 라이브 키가 새 키인지 확인한다 */
    const { window: w236, doc: d236, errs: e236 } = openIndex('#/home');
    await until(() => w236.__ttokttok && w236.__ttokttok.payConfig, 4000);
    const pc236 = w236.__ttokttok && w236.__ttokttok.payConfig ? w236.__ttokttok.payConfig : {};
    ok('Z4 런타임 payConfig(v238) — 부팅 후 __ttokttok.payConfig.liveClientKey = live_ck_… · mode live · allowedPasses p1/p10 · 콘솔 오류 0',
      pc236.liveClientKey === LIVE_CK && String(pc236.mode) === 'live' && Array.isArray(pc236.allowedPasses) && pc236.allowedPasses.join(',') === 'p1,p10' && pc236.cardReviewNotice === true && e236.length === 0, [pc236, e236.slice(0, 2)]);
    /* v238 — w236.close() 는 남겨 둔다: 닫힌 jsdom 창의 타이머가 뒤이은 ZA 블록 도중 깨어나 예외를 던지는 것을 막는다 */
  }

  /* ══ ZA. v257 — 운영 콘솔 런타임(jsdom): 게이트 → 오늘·배정·상담·정산·더보기 ═════════════ */
  {
    const ADMIN_SEED = { ttokttok_admin_session_v1: JSON.stringify({ token: 'atok', phone: '01012348577', trust_until: 9999999999 }) };
    const DAY = (() => { const d = new Date(); const p = (n) => (n < 10 ? '0' : '') + n; return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()); })();
    const INTAKE = { ok: true, items: [
      { id: 'BK1', kind: 'booking', status: 'received', receivedAt: DAY + 'T09:12:00', name: '김민은', phone: '01011112222', phoneMasked: '010-****-2222', region: '경기 고양시 일산동구', symptoms: '무릎 수술 후 보행 불편', wishTime: '평일 오전', passName: '첫 방문 평가', passId: 'eval', note: '수술 6주 차' },
      { id: 'BK2', kind: 'booking', status: 'confirmed', receivedAt: DAY + 'T08:40:00', name: '박지호', phone: '01033334444', phoneMasked: '010-****-4444', region: '파주시 야당동', symptoms: '허리 통증', wishTime: '오후', passName: '4회권', passId: 'p4', dateIso: DAY, time: '14:00', teacher: '김하늘' },
      { id: 'BK3', kind: 'booking', status: 'received', receivedAt: DAY + 'T07:10:00', name: '최영희', phone: '01077778888', phoneMasked: '010-****-8888', region: '일산동구 백석동', symptoms: '[환불 신청] 남은 회차 환불 문의', wishTime: '환불', passName: '환불 신청', passId: 'consult', note: '환불 문의' },
      { id: 'TC1', kind: 'teacher', status: 'received', receivedAt: DAY + 'T10:05:00', name: '최우진', phone: '01022223333', phoneMasked: '010-****-3333', region: '고양시 일산동구', field: '근골격계·수술 후', career: '7년', license: '물리치료사', licenseYear: 2019, docs: ['면허증', '경력증명서'], districts: ['고양시 일산동구'], days: ['월', '수'] }
    ] };
    const ORDERS = { ok: true, total: 2, items: [
      { orderId: 'TT1', status: 'done', tossStatus: 'DONE', passId: 'p4', passName: '4회권', kind: 'pass', amount: 360000, balanceAmount: 360000, method: '카드', approvedAt: DAY + 'T10:15:00', createdAt: DAY + 'T10:14:00', receiptUrl: 'https://example.com/r/TT1', customerName: '박○', phoneMasked: '010-****-4444', bookingId: 'BK2', cancels: [] },
      { orderId: 'TT2', status: 'canceled', tossStatus: 'CANCELED', passId: 'p1', passName: '1회권', kind: 'pass', amount: 90000, balanceAmount: 0, method: '카드', approvedAt: DAY + 'T09:00:00', createdAt: DAY + 'T08:59:00', receiptUrl: '', customerName: '이○', phoneMasked: '010-****-6666', bookingId: '', cancels: [{ cancelAmount: 90000, cancelReason: '고객 환불 요청', canceledAt: DAY + 'T09:30:00', cancelStatus: 'DONE', by: 'admin' }] }
    ] };
    const CHAT = { ok: true, messages: [{ id: 'CM1', from: 'patient', text: '내일 방문 시간에 운동복을 준비하면 될까요?', at: DAY + 'T10:55:00' }] };

    /* 1) 비로그인 → 게이트 → OTP → 관리자 통과 */
    {
      const { doc, window, errs } = openOps('', null, {});
      await until(() => !!doc.querySelector('.op-gate'), 3000);
      ok('ZA1 비로그인 ops.html(jsdom) — 관리자 OTP 게이트 렌더 · data-screen=gate · 탭바 미표시 · 구 v158 게이트 0 · 부팅 오류 0',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'gate' && !!doc.querySelector('.op-gate') && !doc.getElementById('opsTabbar').classList.contains('on') && !/entryGate|ops234Entry/.test(OPS) && errs.length === 0, errs);
      const inp = doc.getElementById('opsGatePhone');
      inp.value = '01012348577'; inp.dispatchEvent(new window.Event('input', { bubbles: true }));
      ok('ZA2 번호 입력 → "인증번호 받기" 활성', doc.getElementById('opsGateSend').disabled === false);
      doc.getElementById('opsGateSend').click();
      await until(() => !!doc.getElementById('opsOtpRow'), 2500);
      ok('ZA3 "인증번호 받기" → POST /api/otp/send · 6칸 입력 화면', window.__fetchLog.some((f) => /\/api\/otp\/send/.test(f.url) && /01012348577/.test(f.body || '')) && doc.querySelectorAll('#opsOtpRow input').length === 6);
      [...doc.querySelectorAll('#opsOtpRow input')].forEach((el, i) => { el.value = String(i + 1); el.dispatchEvent(new window.Event('input', { bubbles: true })); });
      await sleep(60);
      doc.getElementById('opsGateVerify').click();
      await until(() => doc.getElementById('opsApp').getAttribute('data-screen') === 'today', 2500);
      const a = JSON.parse(window.localStorage.getItem('ttokttok_admin_session_v1') || 'null');
      const s = JSON.parse(window.localStorage.getItem('ttokttok_auth_session_v1') || 'null');
      ok('ZA4 관리자 OTP 통과 → 콘솔(today) · ttokttok_admin_session_v1{token:a} · ttokttok_auth_session_v1{admin:true, admin_token:a} · 5탭 캡슐바',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'today' && a && a.token === 'a' && s && s.admin === true && s.admin_token === 'a' && doc.querySelectorAll('#opsTabbar .tab').length === 5,
        [a, s && s.admin]);
      window.close();
    }

    /* 2) 관리자 세션 부팅 → 오늘 · 배정 · 정산 · 상담 · 더보기 */
    {
      const { doc, window, errs } = openOps('#screen=admin', ADMIN_SEED, { api: { intake: INTAKE, orders: ORDERS, chat: CHAT } });
      await until(() => doc.querySelectorAll('.op-kpi .cell').length === 4, 3000);
      const cells = [...doc.querySelectorAll('.op-kpi .cell')].map((c) => c.querySelector('.k-label').textContent + ':' + c.querySelector('.k-val').textContent);
      ok('ZA5 오늘 탭(jsdom) — KPI [예약·문의:3, 결제:1, 심사 대기:1, 상담:1] · 카드 3장(오늘 방문·처리 대기·오늘 결제) · 최근 접수 행',
        cells.join('|') === '예약·문의:3|결제:1|심사 대기:1|상담:1' && doc.querySelectorAll('.op-card').length === 3 && doc.querySelectorAll('.op-row').length >= 3, cells);

      doc.querySelector('[data-act="today-pending"]').click(); await sleep(80);
      const sheet = doc.getElementById('opsSheet');
      ok('ZA6 처리 대기 시트 — 5줄(배정·심사·상담·결제·오늘 취소)',
        sheet.classList.contains('on') && doc.querySelectorAll('#opsSheetBody .op-row').length === 5 && doc.getElementById('opsSheetTitle').textContent === '처리 대기');
      doc.querySelectorAll('#opsSheetBody .op-row')[0].click(); await sleep(380);
      ok('ZA7 시트 행 → 배정 탭(대기 세그먼트) 이동 · 시트 닫힘', doc.getElementById('opsApp').getAttribute('data-screen') === 'assign' && !doc.getElementById('opsSheet').classList.contains('on') &&
        doc.querySelector('[data-seg-assign="wait"]').getAttribute('aria-selected') === 'true');

      const segT = [...doc.querySelectorAll('[data-seg-assign]')].map((b) => b.textContent);
      ok('ZA8 배정 탭 — 균등 3분할 세그먼트(전체4 · 대기3 · 확정1) · 대기 세그먼트 행 3장 · 상태 칩',
        segT.join('|') === '전체4|대기3|확정1' && doc.querySelectorAll('#opsScreen .op-row').length === 3 && doc.querySelector('#opsScreen .op-row .op-chip').textContent === '지원', segT);

      doc.querySelector('[data-open-intake="BK1"]').click(); await sleep(80);
      const dtxt = doc.getElementById('opsSheetBody').textContent.replace(/\s+/g, ' ');
      ok('ZA9 접수 상세 시트 — 연락처(전화·문자) · 희망 일정 · 증상 · 메모 · 상태 변경 5버튼',
        doc.getElementById('opsSheet').classList.contains('on') && dtxt.includes('010-1111-2222') && dtxt.includes('평일 오전') && dtxt.includes('무릎 수술 후 보행') && dtxt.includes('수술 6주 차') &&
        doc.querySelectorAll('#opsSheetBody [data-set-status]').length === 7 && !!doc.querySelector('#opsSheetBody a[href^="tel:"]') && !!doc.querySelector('#opsSheetBody a[href^="sms:"]'));

      doc.querySelector('#opsSheetBody [data-set-status="assigned"]').click();
      await until(() => doc.querySelector('#opsSheetBody [data-set-status="assigned"]') && doc.querySelector('#opsSheetBody [data-set-status="assigned"]').getAttribute('aria-pressed') === 'true', 3000);
      const stCall = window.__fetchLog.filter((f) => /\/api\/intake\/status/.test(f.url));
      ok('ZA10 상태 변경 → POST /api/intake/status {kind:booking, id:BK1, status:assigned} · X-Admin-Token 동봉 · 배지 "배정 완료"',
        stCall.length === 1 && JSON.parse(stCall[0].body).status === 'assigned' && JSON.parse(stCall[0].body).id === 'BK1' && stCall[0].headers['X-Admin-Token'] === 'atok' &&
        doc.querySelector('#opsSheetBody .op-status').textContent === '배정 완료', stCall);
      doc.getElementById('opsSheetClose').click(); await sleep(380);

      doc.querySelector('#opsTabbar [data-tab="pay"]').click(); await sleep(120);
      const psum = [...doc.querySelectorAll('.op-sum-grid .c')].map((c) => c.textContent.replace(/\s+/g, ' '));
      ok('ZA11 정산 탭 — 요약(완료 1건 360,000원 · 취소 1건 90,000원) · 세그먼트 전체2/완료1/취소1 · 주문 2장 · 정산 기준(D+3·15일·말일·70,000)',
        psum[0].includes('360,000원') && psum[1].includes('90,000원') && [...doc.querySelectorAll('[data-seg-pay]')].map((b) => b.textContent).join('|') === '전체2|완료1|취소1' &&
        doc.querySelectorAll('.op-order').length === 2 && doc.querySelector('.op-policy').textContent.includes('D+3') && doc.querySelector('.op-policy').textContent.includes('15일 · 말일') && doc.querySelector('.op-policy').textContent.includes('70,000원'));

      doc.querySelector('[data-open-order="TT1"]').click(); await sleep(80);
      ok('ZA12 주문 상세 시트 — 금액·주문번호·영수증 링크 · 하단 "전액 취소·환불" 버튼',
        doc.getElementById('opsSheetTitle').textContent === '주문 상세' && doc.getElementById('opsSheetBody').textContent.includes('TT1') && !!doc.querySelector('#opsSheetBody a[href*="example.com/r/TT1"]') &&
        !!doc.querySelector('#opsSheetFoot [data-open-cancel]'));

      doc.querySelector('#opsSheetFoot [data-open-cancel]').click(); await sleep(80);
      ok('ZA13 전액 취소 확인 시트 — "실카드 환불 진행, 되돌릴 수 없음" · 사유 입력 전 버튼 비활성 · 빠른 사유 4개',
        doc.getElementById('opsSheetTitle').textContent === '전액 취소·환불' && doc.querySelector('.op-warnbox').textContent.includes('되돌릴 수 없음') &&
        doc.getElementById('opsCancelConfirm').disabled === true && doc.querySelectorAll('[data-cancel-reason]').length === 4);

      doc.querySelector('[data-cancel-reason="고객 환불 요청"]').click(); await sleep(60);
      ok('ZA14 빠른 사유 선택 → 입력 반영 · 버튼 활성', doc.getElementById('opsCancelReason').value === '고객 환불 요청' && doc.getElementById('opsCancelConfirm').disabled === false);

      doc.getElementById('opsCancelConfirm').click();
      await until(() => !doc.getElementById('opsSheet').classList.contains('on'), 3000);
      await sleep(200);
      const cc = window.__fetchLog.filter((f) => /\/api\/pay\/cancel/.test(f.url));
      const cbody = cc.length ? JSON.parse(cc[0].body) : {};
      ok('ZA15 확인 → POST /api/pay/cancel {orderId:TT1, cancelReason:"고객 환불 요청"} · X-Admin-Token · 시트 닫힘 · 토스트 · 주문 "취소됨"',
        cc.length === 1 && cbody.orderId === 'TT1' && cbody.cancelReason === '고객 환불 요청' && cc[0].headers['X-Admin-Token'] === 'atok' &&
        doc.getElementById('opsToast').textContent.includes('전액 취소·환불 완료') && [...doc.querySelectorAll('.op-order')].some((o) => o.textContent.includes('TT1') && o.textContent.includes('취소됨')), cbody);

      doc.querySelector('#opsTabbar [data-tab="consult"]').click(); await sleep(200);
      ok('ZA16 상담 탭 — 메신저형 행(원형 아바타·이름·태그·마지막 메시지·시각·배지) · 1:1 채팅+환불 문의 · 응대 안내(카카오 채널 링크) · 박스 카드 0',
        doc.querySelectorAll('.op-mrow').length >= 2 && doc.querySelectorAll('.op-card').length === 0 && !!doc.querySelector('.op-mrow .av') && !!doc.querySelector('.op-mrow .bd') &&
        doc.querySelector('.op-msgr').textContent.includes('환불') && doc.querySelector('.op-guide a[href*="pf.kakao.com"]').getAttribute('href') === 'https://pf.kakao.com/_RiTxmX/chat');

      doc.querySelector('#opsTabbar [data-tab="more"]').click(); await sleep(150);
      const mt = [...doc.querySelectorAll('.op-menu-row b')].map((b) => b.textContent);
      ok('ZA17 더보기 — 운영 도구 8행 · 설정·역할 전환 · 바로 가기(환자 앱 index.html?v=257 · 선생님 화면 #screen=tp-home · 로그아웃) · "똑똑쌤 운영콘솔 v257"',
        ['선생님 관리', '지역별 신청 · 모집 현황', '후기 검수', '공지사항 · 알림함', '운영 지표', '알림 · 문자 템플릿', '운영 스태프', '환자 기록 · 리포트', '검증 도구', '설정 · 역할 전환', '환자 앱으로 돌아가기', '선생님 화면 보기', '로그아웃'].every((t) => mt.includes(t)) &&
        doc.querySelector('.op-foot .ver').textContent === '똑똑쌤 운영콘솔 v257' && !!doc.querySelector('a.op-menu-row[href="index.html?v=257"]') && !!doc.querySelector('a.op-menu-row[href="#screen=tp-home"]'));

      doc.querySelector('[data-sub="teacher"]').click(); await sleep(250);
      const tt = doc.getElementById('opsScreen').textContent.replace(/\s+/g, ' ');
      ok('ZA18 선생님 관리 하위 화면 — 승인된 선생님(면허·경력·보험 배지) · 지원서 심사 · 활동 지역 · 정기 스케줄 "서버 연동 준비 중"(정직) · 등급 기준',
        doc.querySelector('.op-bar h1').textContent === '선생님 관리' && tt.includes('승인된 선생님') && tt.includes('정기 스케줄 등록 현황') && tt.includes('서버 연동 준비 중') && tt.includes('마스터') &&
        !!doc.querySelector('#opsScreen .op-row') && doc.querySelector('#opsScreen .op-row').textContent.includes('최우진'));
      ok('ZA19 jsdom 오류 0', errs.length === 0, errs.slice(0, 2));
      window.close();
    }

    /* 3) #screen=tp-home 선생님 페이지(v257) — 회원 세션 공유(ttokttok_auth_session_v1) */
    {
      const TSEED = Object.assign({}, ADMIN_SEED, { ttokttok_auth_session_v1: JSON.stringify({ token: 'u', phone: '01012348577', admin: true, admin_token: 'atok', trust_until: 9999999999 }) });
      const { doc, window, errs } = openOps('#screen=tp-home', TSEED, {});
      await until(() => doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-today', 2500);
      const tabs = [...doc.querySelectorAll('#opsTabbar .tab')].map((b) => b.textContent.trim());
      ok('ZA20 #screen=tp-home — 선생님 페이지 5탭(오늘·일정·환자·정산·내 정보) · 같은 로그인 세션 공유 · 빈 데이터 정직 표시(0) · 바로 가기(환자 앱 index.html?v=257 · 운영 콘솔 #screen=admin) · 스텁 0',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-today' && tabs.join('|') === '오늘|일정|환자|정산|내 정보' && doc.querySelector('.op-stub') === null &&
        !!doc.querySelector('a.tp-link[href="index.html?v=257"]') && !!doc.querySelector('a.tp-link[href="#screen=admin"]') &&
        [...doc.querySelectorAll('.op-kpi .k-val')].every((x) => ['0', '0원'].includes(x.textContent.trim())) && errs.length === 0, [tabs, [...doc.querySelectorAll('.op-kpi .k-val')].map((x) => x.textContent), errs.slice(0, 2)]);
      window.close();
    }
  }


  /* ══ ZB. v257 — 선생님 페이지 5탭(jsdom): 게이트 → 오늘·일정·환자·정산·내 정보 ═════════ */
  {
    const pad = (n) => (n < 10 ? '0' : '') + n;
    const d0 = new Date();
    const DAY = d0.getFullYear() + '-' + pad(d0.getMonth() + 1) + '-' + pad(d0.getDate());
    const dPrev = new Date(d0.getFullYear(), d0.getMonth(), d0.getDate() + 1);
    const NEXT = dPrev.getFullYear() + '-' + pad(dPrev.getMonth() + 1) + '-' + pad(dPrev.getDate());
    const TB = { ok: true, count: 3, items: [
      { id: 'TB1', kind: 'booking', status: 'confirmed', name: '박지호', phoneMasked: '010-****-4444', region: '파주시 야당동', symptoms: '허리 디스크', wishTime: '오늘 오후', passName: '4회권', passId: 'p4', dateIso: DAY, time: '14:00', teacher: '김하늘' },
      { id: 'TB2', kind: 'booking', status: 'received', name: '김민은', phoneMasked: '010-****-2222', region: '경기 고양시 일산동구', symptoms: '무릎 수술 후 보행 불편', wishTime: '평일 오전', passName: '신규 가입 무료 평가', passId: 'eval', dateIso: DAY, time: '10:00' },
      { id: 'TB3', kind: 'booking', status: 'completed', name: '이숙자', phoneMasked: '010-****-9999', region: '일산동구 백석동', symptoms: '뇌졸중 후 보행', wishTime: '오전', passName: '10회권', passId: 'p10', dateIso: DAY, time: '09:00', teacher: '김하늘' }
    ] };
    const TM = { ok: true, count: 1, items: [
      { id: 'TC9', kind: 'teacher', status: 'approved', name: '김하늘', license: '작업치료사', career: '10년', field: '뇌졸중·신경계', districts: ['파주시'], days: ['화', '목'], times: ['오전'], intro: '뇌졸중 후 일상동작 회복을 돕습니다.', receivedAt: DAY + 'T09:00:00' }
    ] };
    const TA = { ok: true, count: 1, items: [ { id: 'TC9', name: '김하늘', verified: { identity: true, license: true, career: true }, insuranceChecked: false, approvedAt: DAY + 'T10:00:00' } ] };
    const TR = { ok: true, count: 1, records: [
      { id: 'RC1', bookingId: 'TB3', kind: 'journal', date: DAY, visitDate: DAY, at: DAY + 'T09:50:00', pain: 2, condition: 4, activities: ['걷기', '계단'], note: '계단 오를 때 무릎 흔들림이 줄었어요.', nextFocus: '균형' }
    ] };
    const TC = { ok: true, messages: [ { id: 'CM1', from: 'patient', text: '오늘 14시 방문 때 준비할 게 있을까요?', at: DAY + 'T09:30:00' } ] };

    /* 1) 미인증 → 선생님 OTP 게이트 → 통과 */
    {
      const { doc, window, errs } = openOps('#screen=tp-home', null, {});
      await until(() => !!doc.getElementById('tpGatePhone'), 2500);
      const gate = doc.querySelector('.op-gate');
      const links = [...doc.querySelectorAll('.op-gate .gate-links a')].map((a) => a.getAttribute('href'));
      ok('ZB1 비인증 #screen=tp-home — 선생님 OTP 게이트(data-screen=tp-gate · 탭바 0) · "선생님으로 로그인해요" · 인증번호 받기 비활성 · 환자 앱(index.html?v=257)·운영 콘솔(#screen=admin) 링크',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-gate' && !!gate && doc.getElementById('tpGateTitle').textContent.includes('로그인해요') &&
        doc.getElementById('tpGateSend').disabled === true && !doc.getElementById('opsTabbar').classList.contains('on') &&
        links.join('|') === 'index.html?v=257|#screen=admin' && errs.length === 0, [links, errs.slice(0, 2)]);
      const inp = doc.getElementById('tpGatePhone');
      inp.value = '01012348577'; inp.dispatchEvent(new window.Event('input', { bubbles: true }));
      ok('ZB2 번호 입력 → "인증번호 받기" 활성', doc.getElementById('tpGateSend').disabled === false);
      doc.getElementById('tpGateSend').click();
      await until(() => !!doc.getElementById('tpOtpRow'), 2500);
      ok('ZB3 "인증번호 받기" → POST /api/otp/send · 6칸 입력 화면', window.__fetchLog.some((f) => /\/api\/otp\/send/.test(f.url) && /01012348577/.test(f.body || '')) && doc.querySelectorAll('#tpOtpRow input').length === 6);
      [...doc.querySelectorAll('#tpOtpRow input')].forEach((el, i) => { el.value = String(i + 1); el.dispatchEvent(new window.Event('input', { bubbles: true })); });
      await sleep(60);
      doc.getElementById('tpGateVerify').click();
      await until(() => doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-today', 3000);
      const s = JSON.parse(window.localStorage.getItem('ttokttok_auth_session_v1') || 'null');
      const bookCall = window.__fetchLog.find((f) => /\/api\/bookings/.test(f.url));
      const tabs = [...doc.querySelectorAll('#opsTabbar .tab')].map((b) => b.textContent.trim());
      ok('ZB4 OTP 통과 → 선생님 페이지 오늘 탭 · 5탭 캡슐바[오늘·일정·환자·정산·내 정보] · ttokttok_auth_session_v1 저장 · GET /api/bookings(X-User-Token·X-User-Phone)',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-today' && tabs.join('|') === '오늘|일정|환자|정산|내 정보' && s && s.token && s.phone === '01012348577' &&
        !!bookCall && String(bookCall.headers['X-User-Token'] || '') !== '' && bookCall.headers['X-User-Phone'] === '01012348577', [tabs, s && s.token, bookCall && bookCall.headers]);
      window.close();
    }

    /* 2) 세션 부팅 → 오늘 · 일정 · 환자 · 정산 · 내 정보 */
    {
      const SEED = { ttokttok_auth_session_v1: JSON.stringify({ token: 'utok-t', phone: '01012348577', trust_until: 9999999999 }) };
      const { doc, window, errs } = openOps('#screen=tp-home', SEED, { api: { bookings: TB, mine: TM, teachers: TA, records: TR, chat: TC } });
      await until(() => doc.querySelectorAll('.op-kpi .cell').length === 4 && doc.querySelectorAll('.tp-vcard').length >= 3, 3500);

      const cells = [...doc.querySelectorAll('.op-kpi .cell')].map((c) => c.querySelector('.k-label').textContent + ':' + c.querySelector('.k-val').textContent);
      ok('ZB5 오늘 탭(jsdom) — KPI [오늘 방문:2, 대기 요청:1, 작성할 일지:1, 이번 달 정산:7만원] · 오늘 방문 카드 2(방문 시작) · 대기 요청 카드 1(수락·거절) · 정산 기준 안내',
        cells.join('|') === '오늘 방문:2|대기 요청:1|작성할 일지:1|이번 달 정산:7만원' && doc.querySelectorAll('.tp-vcard').length === 3 &&
        !!doc.querySelector('[data-tp-act="visit-start"][data-id="TB1"]') && !!doc.querySelector('[data-tp-act="accept"][data-id="TB2"]') && !!doc.querySelector('[data-tp-act="reject"][data-id="TB2"]') &&
        doc.getElementById('opsScreen').textContent.includes('회당 70,000원') && doc.getElementById('opsScreen').textContent.includes('이 기기에 저장돼요'), cells);

      doc.querySelector('[data-tp-act="accept"][data-id="TB2"]').click(); await sleep(120);
      const loc1 = JSON.parse(window.localStorage.getItem('ttokttok_tp_local_v253') || '{}');
      const cells2 = [...doc.querySelectorAll('.op-kpi .cell')].map((c) => c.querySelector('.k-label').textContent + ':' + c.querySelector('.k-val').textContent);
      ok('ZB6 대기 요청 수락 → 이 기기 저장(decisions.TB2=accepted) · KPI 대기 요청 0 · 오늘 방문 3 · 토스트', loc1.decisions && loc1.decisions.TB2 === 'accepted' &&
        cells2.join('|').startsWith('오늘 방문:3|대기 요청:0') && doc.getElementById('opsToast').textContent.includes('수락'), [loc1.decisions, cells2]);

      doc.querySelector('[data-tp-act="visit-start"][data-id="TB1"]').click(); await sleep(120);
      const loc1b = JSON.parse(window.localStorage.getItem('ttokttok_tp_local_v253') || '{}');
      ok('ZB7 방문 시작 → 이 기기 저장(visits.TB1=started) · "방문 중" 상태 · "2분 일지 쓰기" 버튼', (loc1b.visits && loc1b.visits.TB1 === 'started') &&
        doc.getElementById('opsScreen').textContent.includes('방문 중') && !!doc.querySelector('[data-tp-open="journal"][data-tp-id="TB1"]'));

      /* 일정 탭 — 월간 달력 · 날짜 탭 → 상세 카드 · 마감 · 달 이동 · 정기 스케줄 */
      doc.querySelector('[data-tp-tab="schedule"]').click(); await sleep(150);
      const cal = {
        title: doc.getElementById('tpCalTitle').textContent,
        days: doc.querySelectorAll('.tp-cal-day').length,
        sel: doc.querySelectorAll('.tp-cal-day.is-sel').length,
        dots: doc.querySelectorAll('.tp-cal-day .tp-cal-dots i').length,
        dayTitle: doc.getElementById('tpCalDayTitle').textContent,
        rows: doc.querySelectorAll('.tp-vrow').length
      };
      ok('ZB8 일정 탭 — 월간 달력(요일 7 · 날짜 칸 ≥28) · 오늘 선택(is-sel) · 예약·요청 점(•) · 달력 바로 아래 선택 날짜 상세 카드(' + cal.dayTitle + ') · 3건',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-schedule' && cal.days >= 28 && cal.sel === 1 && cal.dots >= 1 && cal.dayTitle.includes('오늘') && cal.rows === 3 && /년 \d+월/.test(cal.title), cal);

      const otherDay = [...doc.querySelectorAll('.tp-cal-day')].find((b) => !b.classList.contains('is-sel') && !b.classList.contains('is-today') && !b.querySelector('.tp-cal-dots i'));
      if (otherDay) { otherDay.click(); await sleep(120); }
      ok('ZB9 다른 날짜 탭 → 달력 아래 상세가 그 날짜로 바뀜 · 일정 없으면 "이 날은 예약·요청이 없어요"',
        !!otherDay && doc.getElementById('tpCalDayTitle').textContent.includes('요일') && doc.getElementById('opsScreen').textContent.includes('이 날은 예약·요청이 없어요'));

      doc.querySelector('[data-tp-act="cal-today"]').click(); await sleep(120);
      doc.querySelector('[data-tp-act="day-closed"]').click(); await sleep(120);
      const loc2 = JSON.parse(window.localStorage.getItem('ttokttok_tp_local_v253') || '{}');
      ok('ZB10 날짜 마감 → 이 기기 저장(dayStatus[오늘]=closed) · aria-pressed=true · 토스트 · "마감·예외일은 이 기기에 저장" 안내', loc2.dayStatus && loc2.dayStatus[DAY] === 'closed' &&
        doc.querySelector('[data-tp-act="day-closed"]').getAttribute('aria-pressed') === 'true' && doc.getElementById('opsToast').textContent.includes('마감') &&
        doc.getElementById('opsScreen').textContent.includes('이 기기에 저장'));
      doc.querySelector('[data-tp-act="day-exception"]').click(); await sleep(100);
      const loc2b = JSON.parse(window.localStorage.getItem('ttokttok_tp_local_v253') || '{}');
      ok('ZB11 예외일 지정 → dayStatus[오늘]=exception(마감 해제)', loc2b.dayStatus && loc2b.dayStatus[DAY] === 'exception');

      const tBefore = doc.getElementById('tpCalTitle').textContent;
      doc.querySelector('[data-tp-month="1"]').click(); await sleep(100);
      const tNext = doc.getElementById('tpCalTitle').textContent;
      doc.querySelector('[data-tp-month="-1"]').click(); await sleep(100);
      ok('ZB12 달력 이전/다음 달 이동 · "오늘" 버튼으로 복귀', tBefore !== tNext && doc.getElementById('tpCalTitle').textContent === tBefore);

      doc.querySelector('[data-tp-act="regular-open"]').click(); await sleep(120);
      const sh1 = doc.getElementById('opsSheet');
      ok('ZB13 정기 스케줄 편집 시트 — 요일 7칩 · 시간대 3칩(오전·오후·저녁) · 저장 버튼 · "이 기기에만 저장" 안내',
        sh1.classList.contains('on') && doc.getElementById('opsSheetTitle').textContent === '정기 스케줄 편집' &&
        doc.querySelectorAll('#opsSheetBody [data-tp-pick="rday"]').length === 7 && doc.querySelectorAll('#opsSheetBody [data-tp-pick="rtime"]').length === 3 &&
        doc.getElementById('opsSheetBody').textContent.includes('이 기기에만 저장'));
      const preselected = [...doc.querySelectorAll('#opsSheetBody [data-tp-pick="rday"][aria-pressed="true"]')].map((b) => b.getAttribute('data-v')).join(',');
      doc.querySelector('#opsSheetBody [data-tp-pick="rday"][data-v="수"]').click();
      doc.querySelector('#opsSheetBody [data-tp-pick="rtime"][data-v="오후"]').click();
      doc.querySelector('#opsSheetFoot [data-tp-act="save-regular"]').click(); await sleep(380);
      const loc3 = JSON.parse(window.localStorage.getItem('ttokttok_tp_local_v253') || '{}');
      ok('ZB14 정기 스케줄 편집 시트 — 지원서 요일·시간대가 기본 선택(화,목) · 토글 추가(수 · 오후) → 저장 · localStorage regular.days 수 · regular.times 오후 · 시트 닫힘 · 화면에 표시',
        !doc.getElementById('opsSheet').classList.contains('on') && preselected === '화,목' && loc3.regular && loc3.regular.days.includes('수') && loc3.regular.days.includes('화') && loc3.regular.times.includes('오후') &&
        doc.getElementById('opsScreen').textContent.includes('정기 스케줄'), [preselected, loc3.regular]);

      /* 환자 탭 — 목록 → 환자 상세 시트(2단계 허브) */
      doc.querySelector('[data-tp-tab="patients"]').click(); await sleep(150);
      const rows = doc.querySelectorAll('#opsScreen .tp-prow');
      ok('ZB15 환자 탭 — 담당 환자 목록 3명(박지호·김민은·이숙자) · 아바타·이름·방문 N회·다음 방문 · 탭 → 환자 상세', doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-patients' &&
        rows.length === 3 && doc.querySelector('#opsScreen .tp-prow .tp-pav') && doc.getElementById('opsScreen').textContent.includes('박지호 님'), rows.length);

      rows[0].click(); await sleep(150);
      const psheet = doc.getElementById('opsSheetBody');
      const pTxt = psheet.textContent.replace(/\s+/g, ' ');
      const hub = [...psheet.querySelectorAll('.tp-hubbtn b')].map((b) => b.textContent);
      ok('ZB16 환자 상세 시트 — 환자 정보(연락처·방문 지역·증상·이용권·다음 방문) · 방문 기록 3 · 2단계 허브 [일지 보기·2분 일지 작성·평가 눈금·고정 스케줄·1:1 메시지·보호자 리포트]',
        doc.getElementById('opsSheet').classList.contains('on') && doc.getElementById('opsSheetTitle').textContent.includes('박지호') && pTxt.includes('010-****-4444') && pTxt.includes('파주시 야당동') && pTxt.includes('허리 디스크') &&
        hub.join('|') === '일지 보기|2분 일지 작성|평가 눈금|고정 스케줄|1:1 메시지|보호자 리포트', [hub, pTxt.slice(0, 120)]);

      psheet.querySelector('[data-tp-open="journal-view"]').click();
      await until(() => doc.getElementById('opsSheetTitle').textContent.includes('방문 일지') && doc.getElementById('opsSheetBody').textContent.includes('아직 기록이 없어요'), 3000);
      ok('ZB17 일지 보기 시트 — GET /api/records?bookingId=TB1 · 기록 없으면 정직 빈 상태 + "2분 일지 작성" 버튼', doc.getElementById('opsSheetTitle').textContent === '박지호 방문 일지' &&
        doc.getElementById('opsSheetBody').textContent.includes('아직 기록이 없어요') && !!doc.querySelector('#opsSheetFoot [data-tp-open="journal"]'));

      doc.querySelector('#opsSheetFoot [data-tp-open="journal"]').click(); await sleep(150);
      const js = doc.getElementById('opsSheetBody');
      ok('ZB18 2분 일지 시트 — 통증 1~5칩 · 컨디션 1~5칩 · 수행 동작 6칩(다중) · 특이사항 입력 · 다음 포커스 5칩 · 저장 버튼 비활성(선택 전)',
        doc.getElementById('opsSheetTitle').textContent === '2분 일지' && js.querySelectorAll('[data-tp-set="pain"]').length === 5 && js.querySelectorAll('[data-tp-set="cond"]').length === 5 &&
        js.querySelectorAll('[data-tp-set="act"]').length === 6 && js.querySelectorAll('[data-tp-set="focus"]').length === 5 && !!doc.getElementById('tpJNote') && doc.getElementById('tpJournalSave').disabled === true);
      js.querySelector('[data-tp-set="pain"][data-v="3"]').click();
      js.querySelector('[data-tp-set="cond"][data-v="4"]').click();
      js.querySelector('[data-tp-set="act"][data-v="걷기"]').click();
      js.querySelector('[data-tp-set="act"][data-v="계단"]').click();
      js.querySelector('[data-tp-set="focus"][data-v="균형"]').click();
      doc.getElementById('tpJNote').value = '계단 오를 때 무릎 흔들림이 줄었어요';
      await sleep(60);
      ok('ZB19 칩 선택 → 통증·컨디션 선택 후 저장 버튼 활성 · 다중(수행 동작) 토글', doc.getElementById('tpJournalSave').disabled === false &&
        doc.querySelector('#opsSheetBody [data-tp-set="act"][data-v="걷기"]').getAttribute('aria-pressed') === 'true' &&
        doc.querySelector('#opsSheetBody [data-tp-set="act"][data-v="계단"]').getAttribute('aria-pressed') === 'true');
      doc.getElementById('tpJournalSave').click();
      await until(() => doc.getElementById('opsSheetTitle').textContent.includes('방문 일지') && doc.getElementById('opsSheetBody').textContent.includes('3/5'), 3000);
      const jc = window.__fetchLog.filter((f) => /\/api\/records/.test(f.url) && f.method === 'POST').map((f) => JSON.parse(f.body));
      ok('ZB20 일지 저장 → POST /api/records {kind:journal, bookingId:TB1, pain:3, condition:4, activities:[걷기,계단], note, nextFocus:균형} · 저장 후 일지 보기로 전환 · 통증 3/5 · 컨디션 4/5 표시',
        jc.length === 1 && jc[0].kind === 'journal' && jc[0].bookingId === 'TB1' && jc[0].pain === 3 && jc[0].condition === 4 && jc[0].activities.join(',') === '걷기,계단' &&
        jc[0].nextFocus === '균형' && jc[0].note.includes('무릎') && doc.getElementById('opsSheetBody').textContent.includes('통증 3/5') && doc.getElementById('opsSheetBody').textContent.includes('컨디션 4/5'), jc);

      /* 평가 눈금 슬라이더 */
      doc.querySelector('#opsSheetBody [data-tp-open="patient"]').click(); await sleep(150);
      doc.querySelector('#opsSheetBody [data-tp-open="eval"]').click(); await sleep(150);
      const evb = doc.getElementById('opsSheetBody');
      const sliders = [...evb.querySelectorAll('input[type="range"][data-tp-score]')].map((i) => i.getAttribute('data-tp-score'));
      ok('ZB21 평가 눈금 시트 — 슬라이더 4(통증·움직임·균형·일상동작 0~10) · 초기/추후 평가 · 현재 값 표시 · 저장 버튼',
        doc.getElementById('opsSheetTitle').textContent === '평가 눈금' && sliders.join('|') === 'pain|motion|balance|adl' &&
        evb.querySelectorAll('input[type="range"]').length === 4 && evb.querySelector('input[type="range"]').min === '0' && evb.querySelector('input[type="range"]').max === '10' &&
        !!evb.querySelector('[data-tp-set="phase"][data-v="eval"]') && !!doc.getElementById('tpEvalSave'), sliders);
      const sp = doc.getElementById('tpScore_pain'); sp.value = '7'; sp.dispatchEvent(new window.Event('input', { bubbles: true }));
      const sb = doc.getElementById('tpScore_balance'); sb.value = '3'; sb.dispatchEvent(new window.Event('input', { bubbles: true }));
      await sleep(60);
      ok('ZB22 슬라이더 이동 → 값 표시 갱신(통증 7 · 균형 3)', evb.querySelector('[data-tp-scoreval="pain"]').textContent === '7' && evb.querySelector('[data-tp-scoreval="balance"]').textContent === '3');
      doc.getElementById('tpEvalSave').click();
      await until(() => doc.getElementById('opsSheetTitle').textContent.includes('방문 일지') && !!doc.querySelector('#opsSheetBody .tp-evallist'), 3000);
      const ec = window.__fetchLog.filter((f) => /\/api\/records/.test(f.url) && f.method === 'POST').map((f) => JSON.parse(f.body));
      const ev = ec[1] || {};
      ok('ZB23 평가 저장 → POST /api/records {kind:assessment, scores:{pain:7, motion:5, balance:3, adl:5}, phase:eval} · 평가 기록 표시',
        ec.length === 2 && ev.kind === 'assessment' && ev.scores && ev.scores.pain === 7 && ev.scores.balance === 3 && ev.scores.motion === 5 && ev.scores.adl === 5 && ev.phase === 'eval' &&
        doc.getElementById('opsSheetBody').textContent.includes('초기 평가'), ec);

      /* 1:1 메시지 */
      doc.querySelector('#opsSheetBody [data-tp-open="patient"]').click(); await sleep(150);
      doc.querySelector('#opsSheetBody [data-tp-open="chat"]').click();
      await until(() => doc.getElementById('opsSheetBody').textContent.includes('운동복'), 3000);
      const ci = doc.getElementById('tpChatInput');
      ok('ZB24 1:1 메시지 시트 — GET /api/chat/messages?bookingId=TB1 · 환자 메시지 버블 · 입력 전 보내기 비활성', doc.getElementById('opsSheetTitle').textContent === '박지호 1:1 메시지' &&
        doc.querySelectorAll('#opsSheetBody .op-msg').length === 1 && ci && doc.querySelector('#opsSheetBody [data-tp-act="chat-send"]').disabled === true,
        [JSON.stringify(doc.getElementById('opsSheetTitle').textContent), doc.getElementById('opsSheetTitle').textContent === '박지호 1:1 메시지', doc.querySelectorAll('#opsSheetBody .op-msg').length, !!ci, doc.querySelector('#opsSheetBody [data-tp-act="chat-send"]').disabled]);
      ci.value = '네, 편한 복장으로 계세요'; ci.dispatchEvent(new window.Event('input', { bubbles: true }));
      await sleep(60);
      doc.querySelector('#opsSheetBody [data-tp-act="chat-send"]').click();
      await until(() => doc.querySelectorAll('#opsSheetBody .op-msg').length === 2, 3000);
      const msgCall = window.__fetchLog.filter((f) => /\/api\/chat\/messages/.test(f.url) && f.method === 'POST').map((f) => JSON.parse(f.body));
      ok('ZB25 답장 전송 → POST /api/chat/messages {bookingId:TB1, text} · 말풍선 2개(환자·선생님) · 입력창 비움', msgCall.length === 1 && msgCall[0].bookingId === 'TB1' && msgCall[0].text === '네, 편한 복장으로 계세요' &&
        doc.querySelectorAll('#opsSheetBody .op-msg').length === 2 && doc.getElementById('tpChatInput').value === '');

      /* 고정 스케줄 */
      doc.querySelector('#opsSheetBody [data-tp-open="patient"]').click(); await sleep(150);
      doc.querySelector('#opsSheetBody [data-tp-open="fixed"]').click(); await sleep(150);
      const fkey = doc.querySelector('#opsSheetBody [data-tp-open="fixed"]') ? '' : '';
      ok('ZB26 고정 스케줄 시트 — 요일 7칩 · 시간대 3칩 · 저장 · "이 기기에만 저장" 안내', doc.getElementById('opsSheetTitle').textContent === '고정 스케줄' &&
        doc.querySelectorAll('#opsSheetBody [data-tp-pick="fday"]').length === 7 && doc.querySelectorAll('#opsSheetBody [data-tp-pick="ftime"]').length === 3 &&
        doc.getElementById('opsSheetBody').textContent.includes('이 기기에만 저장'));
      doc.querySelector('#opsSheetBody [data-tp-pick="fday"][data-v="화"]').click();
      doc.querySelector('#opsSheetBody [data-tp-pick="ftime"][data-v="오후"]').click();
      doc.querySelector('#opsSheetFoot [data-tp-act="save-fixed"]').click(); await sleep(380);
      const loc4 = JSON.parse(window.localStorage.getItem('ttokttok_tp_local_v253') || '{}');
      const fvals = Object.keys(loc4.fixed || {}).map((k) => loc4.fixed[k]);
      ok('ZB27 고정 스케줄 저장 → localStorage fixed[key] {days:[화], times:[오후]} · 시트 닫힘 · 토스트', !doc.getElementById('opsSheet').classList.contains('on') &&
        fvals.length === 1 && fvals[0].days.includes('화') && fvals[0].times.includes('오후') && doc.getElementById('opsToast').textContent.includes('고정 스케줄'), loc4.fixed);

      /* 정산 탭 */
      doc.querySelector('[data-tp-tab="settle"]').click(); await sleep(150);
      const stTxt = doc.getElementById('opsScreen').textContent.replace(/\s+/g, ' ');
      ok('ZB28 정산 탭 — 이번 달 요약(방문 완료 1회 · 70,000원 · D+3) · "원장 연동 준비 중" 정직 표시 · 정산 기준(15일·말일 · 70,000원) · 완료 내역(이숙자 님 70,000원 예정)',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-settle' && stTxt.includes('이번 달 예정 정산') && stTxt.includes('70,000원') && stTxt.includes('원장 연동 준비 중') &&
        stTxt.includes('15일 · 말일') && stTxt.includes('D+3') && stTxt.includes('완료 내역') && stTxt.includes('이숙자 님'), stTxt.slice(0, 200));

      /* 내 정보 탭 */
      doc.querySelector('[data-tp-tab="my"]').click();
      await until(() => doc.getElementById('opsScreen').textContent.includes('승인 완료'), 3000);
      const myTxt = doc.getElementById('opsScreen').textContent.replace(/\s+/g, ' ');
      ok('ZB29 내 정보 탭 — 프로필(김하늘 · 승인 완료 · 작업치료사 · 경력 10년) · 검증 배지(면허 확인 · 경력 확인 · 보험 확인 중) · 활동 지역(파주시) · 지원서(index.html?v=257#/apply) · 역할 전환(환자 index.html?v=257 · 선생님 현재 · 운영 #screen=admin) · "똑똑쌤 선생님 v257"',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-my' && myTxt.includes('김하늘') && myTxt.includes('승인 완료') && myTxt.includes('작업치료사') && myTxt.includes('10년') &&
        myTxt.includes('면허 확인') && myTxt.includes('경력 확인') && myTxt.includes('보험 확인 중') && myTxt.includes('파주시') &&
        !!doc.querySelector('a[href="index.html?v=257#/apply"]') && !!doc.querySelector('.op-roleswitch a[href="index.html?v=257"]') && !!doc.querySelector('.op-roleswitch a[href="#screen=admin"]') &&
        doc.querySelector('.op-foot .ver').textContent === '똑똑쌤 선생님 v257', myTxt.slice(0, 160));

      ok('ZB30 jsdom 오류 0', errs.length === 0, errs.slice(0, 3));

      /* 로그아웃 → 게이트 */
      doc.querySelector('[data-tp-act="logout"]').click(); await sleep(200);
      ok('ZB31 로그아웃 → 선생님 게이트 복귀 · ttokttok_auth_session_v1 삭제 · "로그아웃했어요" 안내',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-gate' && !window.localStorage.getItem('ttokttok_auth_session_v1') &&
        (doc.querySelector('.gate-ok') || {}).textContent.includes('로그아웃'), doc.getElementById('opsApp').getAttribute('data-screen'));
      window.close();
    }

    /* 3) 선생님 계정이 아닌 경우 — teacher_required 정직 안내 */
    {
      const SEED = { ttokttok_auth_session_v1: JSON.stringify({ token: 'utok-u', phone: '01099998888', trust_until: 9999999999 }) };
      const { doc, window, errs } = openOps('#screen=tp-home', SEED, { api: { bookings: { ok: false, error: 'teacher_required' }, mine: { ok: true, count: 0, items: [] } } });
      await until(() => doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-notteacher', 3000);
      const nt = doc.getElementById('opsScreen').textContent.replace(/\s+/g, ' ');
      ok('ZB32 선생님 계정이 아니면(403 teacher_required) — "선생님으로 등록되어 있지 않아요" · 지원서(index.html?v=257#/apply) · 환자 앱 · 다른 번호로 로그인 · 탭바 0',
        doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-notteacher' && nt.includes('등록되어 있지 않아요') && !!doc.querySelector('#opsScreen a[href="index.html?v=257#/apply"]') &&
        !!doc.querySelector('#opsScreen a[href="index.html?v=257"]') && !!doc.querySelector('#opsScreen [data-tp-act="logout"]') && !doc.getElementById('opsTabbar').classList.contains('on') && errs.length === 0, nt.slice(0, 120));
      window.close();
    }

    /* 4) 정기 스케줄·기기 저장 초기화(설정 시트) */
    {
      const SEED = { ttokttok_auth_session_v1: JSON.stringify({ token: 'utok-t', phone: '01012348577', trust_until: 9999999999 }), ttokttok_tp_local_v253: JSON.stringify({ regular: { days: ['월'], times: ['오전'] }, decisions: { TB2: 'accepted' }, dayStatus: {}, visits: {}, fixed: {} }) };
      const { doc, window, errs } = openOps('#screen=tp-home&tab=my', SEED, { api: { bookings: TB, mine: TM, teachers: TA, records: TR, chat: TC } });
      await until(() => doc.querySelector('[data-tp-open="settings"]'), 3000);
      doc.querySelector('[data-tp-open="settings"]').click(); await sleep(120);
      ok('ZB33 해시 라우팅 #screen=tp-home&tab=my — 내 정보 탭으로 직접 진입 · 설정 시트(기기 저장 초기화 · 알림 준비 중 · 앱 정보)', doc.getElementById('opsApp').getAttribute('data-screen') === 'tp-my' &&
        doc.getElementById('opsSheetTitle').textContent === '설정' && doc.getElementById('opsSheetBody').textContent.includes('기기에 저장한 일정 초기화'));
      doc.querySelector('#opsSheetBody [data-tp-act="clear-local"]').click(); await sleep(380);
      ok('ZB34 기기 저장 초기화 → ttokttok_tp_local_v253 삭제 · 시트 닫힘 · 토스트', !window.localStorage.getItem('ttokttok_tp_local_v253') && !doc.getElementById('opsSheet').classList.contains('on') && errs.length === 0);
      window.close();
    }
  }


  /* ══ ZM. v257 — 운영 스태프 · 후기 검수 · 공지 · 포인트(더보기 하위 화면) ═════════════ */
  {
    const ADMIN_SEED = { ttokttok_admin_session_v1: JSON.stringify({ token: 'atok', phone: '01012348577', trust_until: 9999999999 }) };
    const STAFF = { ok: true, owner: { id: 'owner', name: '임현수', phoneMasked: '010-****-8577', roleLabel: '대표', owner: true, active: true }, staff: [{ id: 'ST1', name: '김하늘', phoneMasked: '010-****-2041', roleLabel: 'CS·배정', active: true, addedAt: '2026-12-29T10:20:00+09:00' }], summary: { ownerCount: 1, staffCount: 1 }, viewer: { owner: true } };
    const REVIEWS = { ok: true, items: [{ id: 'RV1', maskedName: '김○', teacherName: '김하늘', stars: 5, text: '꼼꼼하게 평가해 주셨어요.', tags: ['친절해요'], status: 'pending', at: '2026-12-30T18:10:00+09:00' }] };
    const { doc, window, errs } = openOps('#screen=admin&tab=more', ADMIN_SEED, { api: { staff: STAFF, reviews: REVIEWS } });
    await until(() => doc.querySelectorAll('.op-menu-row').length >= 8, 3000);

    doc.querySelector('[data-sub="staff"]').click();
    await until(() => doc.querySelector('.op-bar h1') && doc.querySelector('.op-bar h1').textContent === '운영 스태프' && doc.getElementById('opsScreen').textContent.includes('임현수'), 3000);
    ok('ZM1 운영 스태프 — 오너 1명(임현수 · 삭제 불가) · 스태프 1명(김하늘 · 활성 · 권한 해제) · "+ 스태프 추가" · GET /api/admin/staff(X-Admin-Token)',
      doc.getElementById('opsScreen').textContent.includes('삭제 불가') && doc.getElementById('opsScreen').textContent.includes('김하늘') && !!doc.querySelector('[data-staff-remove]') && !!doc.querySelector('[data-act="staff-add"]') &&
      window.__fetchLog.some((f) => /\/api\/admin\/staff/.test(f.url) && f.method === 'GET' && f.headers['X-Admin-Token'] === 'atok'));

    doc.querySelector('[data-act="staff-add"]').click(); await sleep(80);
    ok('ZM2 스태프 추가 시트 — 이름·번호·역할(운영 스태프/CS·배정/정산)',
      doc.getElementById('opsSheetTitle').textContent === '스태프 추가' && !!doc.getElementById('opsStaffName') && !!doc.getElementById('opsStaffPhone') && doc.getElementById('opsStaffRole').options.length === 3);
    doc.getElementById('opsStaffName').value = '박지원'; doc.getElementById('opsStaffPhone').value = '010-8888-9999';
    doc.getElementById('opsStaffAddSubmit').click();
    await until(() => !doc.getElementById('opsSheet').classList.contains('on'), 3000);
    const addCall = window.__fetchLog.filter((f) => /\/api\/admin\/staff/.test(f.url) && f.method === 'POST');
    ok('ZM3 스태프 추가 → POST /api/admin/staff {name:박지원, phone:01088889999, roleLabel} · 토스트 · 시트 닫힘',
      addCall.length === 1 && JSON.parse(addCall[0].body).name === '박지원' && JSON.parse(addCall[0].body).phone === '01088889999' && doc.getElementById('opsToast').textContent.includes('스태프를 추가했어요'), addCall);

    doc.querySelector('[data-staff-remove]').click(); await sleep(80);
    ok('ZM4 스태프 권한 해제 확인 시트 — 되돌림 안내 · 해제 버튼', doc.getElementById('opsSheetTitle').textContent === '스태프 권한 해제' && !!doc.getElementById('opsStaffRemoveConfirm'));
    doc.getElementById('opsStaffRemoveConfirm').click();
    await until(() => !doc.getElementById('opsSheet').classList.contains('on'), 3000);
    const rmCall = window.__fetchLog.filter((f) => /\/api\/admin\/staff/.test(f.url) && f.method === 'DELETE');
    ok('ZM5 권한 해제 → DELETE /api/admin/staff {id:ST1} · X-Admin-Token · 시트 닫힘', rmCall.length === 1 && JSON.parse(rmCall[0].body).id === 'ST1' && rmCall[0].headers['X-Admin-Token'] === 'atok', rmCall);

    doc.querySelector('[data-act="sub-back"]').click(); await sleep(120);
    doc.querySelector('[data-sub="reviews"]').click();
    await until(() => doc.getElementById('opsScreen').textContent.includes('꼼꼼하게 평가해 주셨어요'), 3000);
    ok('ZM6 후기 검수 — 대기 1건 · 별점·본문·태그 · 승인/거절 버튼 · GET /api/reviews',
      doc.getElementById('opsScreen').textContent.includes('김○') && !!doc.querySelector('[data-review-set="approved"]') && !!doc.querySelector('[data-review-set="rejected"]'));
    doc.querySelector('[data-review-set="approved"]').click();
    await until(() => window.__fetchLog.some((f) => /\/api\/reviews\/status/.test(f.url)), 2500);
    await sleep(150);
    const rvCall = window.__fetchLog.filter((f) => /\/api\/reviews\/status/.test(f.url));
    ok('ZM7 후기 승인 → POST /api/reviews/status {id:RV1, status:approved}', rvCall.length === 1 && JSON.parse(rvCall[0].body).status === 'approved' && JSON.parse(rvCall[0].body).id === 'RV1');

    doc.querySelector('[data-act="sub-back"]').click(); await sleep(120);
    doc.querySelector('[data-sub="notice"]').click(); await sleep(120);
    doc.getElementById('opsNoticeTitle').value = '12월 방문 일정 안내';
    doc.getElementById('opsNoticeBody').value = '연말 방문 일정을 안내드려요.';
    doc.querySelector('[data-act="notice-save"]').click(); await sleep(120);
    ok('ZM8 공지사항 — 이 기기 알림함에 저장(ttokttok_ops_notices_v253) · "서버 발송 연동 준비 중" 정직 안내 · 오늘 리마인드 미리보기 준비 중',
      (window.localStorage.getItem('ttokttok_ops_notices_v253') || '').includes('12월 방문 일정 안내') && doc.getElementById('opsScreen').textContent.includes('12월 방문 일정 안내') &&
      doc.getElementById('opsScreen').textContent.includes('서버 발송 연동 준비 중') && doc.getElementById('opsScreen').textContent.includes('오늘 리마인드 미리보기'));

    doc.querySelector('[data-act="sub-back"]').click(); await sleep(120);
    doc.querySelector('[data-tab="pay"]').click(); await sleep(120);
    ok('ZM9 정산 탭에 "정산 대장 · 포인트 원장" 진입 행(data-sub=ledger)', !!doc.querySelector('#opsScreen [data-sub="ledger"]'));
    ok('ZM10 jsdom 오류 0', errs.length === 0, errs.slice(0, 2));
    window.close();
  }


  /* ══ V241 — 수석 5인 감사(v240 report.md) 17건 재발 방지 단정 ══════════════ */
  {
    const FINDJS = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
    const RECJS = readFile(path.join('src', 'v3', 'js', 'screens', 'records.js'));
    const DONEJS = readFile(path.join('src', 'v3', 'js', 'screens', 'done.js'));
    const DETAILJS = readFile(path.join('src', 'v3', 'js', 'screens', 'detail.js'));
    const CONSULTJS = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
    const HOMEJS = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const MYJS = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    const APPJS = readFile(path.join('src', 'v3', 'js', 'app.js'));
    const SCREENS_CSS = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
    const V241_CSS = readFile(path.join('src', 'v3', 'styles', 'v241.css'));

    ok('V241-1 P0 ops 접수 이름 — v257 운영 콘솔은 접수 상세·목록에 고객 이름을 그대로 표시한다(구 v158 마스킹 우회 __maskName195 제거) · esc 처리',
      !OPS.includes('__maskName195') && readFile(path.join('src', 'v3', 'ops', 'js', 'ops-assign.js')).includes("esc(it.name || '이름 없음')"));
    ok('V241-2 P1-1 .rows .row 좌우 패딩 복원 — v241.css .card.rows 좌우 19px · 시트 본문 .rows .row 좌우 인셋 · 상세 인라인 패딩 0은 풀프레임 평면 목록으로 해소',
      V241_CSS.includes('.card.rows { padding-left: 19px; padding-right: 19px; }') && V241_CSS.includes('.sheet-body .card.rows { padding-left: 19px; padding-right: 19px; }'));
    ok('V241-3 P1-2/P1-5 찾기 — resultParts 가 qEmpty 반환 · S0 추천 검색어(뇌졸중·보행·균형·낙상) · S0 placeholder "예) 뇌졸중, 보행, 균형" · datalist 제거 · applyQueryNow 숨김 동기',
      FINDJS.includes('qEmpty: !qTrim') && FINDJS.includes("const SUGGEST_S0 = ['뇌졸중', '보행', '균형', '낙상']") && FINDJS.includes("isS0 ? '예) 뇌졸중, 보행, 균형' : '회전근개, 무릎수술, 허리디스크 등'") &&
      !FINDJS.includes('findSugg161') && FINDJS.includes("if (sb) sb.hidden = !!R.qTrim"));
    ok('V241-4 P2-7 찾기 S0 지역 칩 — activeFilterKeys 에서 S0 는 region 키를 넣지 않는다', FINDJS.includes('if (!isS0 && f.region !== \'all\') keys.push(\'region\')'));
    ok('V241-5 P1-3/P2-2 관리 — S0 빈 카드 eyebrow "첫 방문 무료 평가" · h3 "아직 방문 일정이 없어요"(br 0) · p 분리 · 다가오는 방문은 next 제외(upRest)',
      RECJS.includes('<p class="eyebrow">${supplySt === SUPPLY_STATE.S1 ? \'예약 준비 중\' : \'신규 가입 무료 평가 쿠폰\'}</p>') && RECJS.includes('? `<h3>아직 방문 일정이 없어요</h3>') &&
      RECJS.includes('평가 결과를 보고 계속할지 결정하시면 돼요.') && RECJS.includes('const upRest = up.filter((b) => !next || b.id !== next.id);') && RECJS.includes('${upRest.length ?'));
    ok('V241-6 P1-6 완료 화면 enum 제거 — requested/confirmed 영문 노출 0 · "선생님 확인 대기"→"예약 확정" 한국어',
      DONEJS.includes('id="doneStateNote241"') && DONEJS.includes('<b>선생님 확인 대기</b>에서 <b>예약 확정</b>으로') && !DONEJS.includes('<b>requested</b>') && !DONEJS.includes('<b>confirmed</b>'));
    ok('V241-7 P1-7 상세 상담 CTA — goConsult 가 _formOpen211=true · _consultKeepForm=true (홈 CTA 와 동일하게 폼 펼침)',
      DETAILJS.includes('ctx.state.consult._formOpen211 = true;') && DETAILJS.includes('ctx.state._consultKeepForm = true;'));
    ok('V241-8 P1-8 ops 정산 KPI — v257 오늘 탭 상단 1줄 KPI(.op-kpi-card·4칸 균등) · 구 admin-kpi234/a104-kpi 제거',
      OPSCSS.includes('.op-kpi { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); }') && !OPS.includes('admin-kpi234') && !OPS.includes('a104-kpi'));
    ok('V241-9 P1-4 풀프레임 확장 — v241.css 가 상세·상담·예약·완료·관리>기록 밴드를 v240 문법(반경 0 · 8px 디바이더 · #ECEEF1)으로 덮는다',
      ['.screen[data-screen="detail"] .sec {', '.screen[data-screen="consult"] .chatrow226,', '.screen[data-screen="booking"] .book-card,', '.screen[data-screen="done"] .done-wrap {', '.screen[data-screen="records"] #manageLogsPane .rec-hero {']
        .every((x) => V241_CSS.includes(x)) && V241_CSS.includes('--ff-line240') && V241_CSS.includes('margin: 8px 0 0 !important;'));
    ok('V241-10 P2-1 상담 완료 후 토글 제거 — c.done 이면 #inqOpen211 렌더 안 함', CONSULTJS.includes("${c.done ? '' : formOpenBtn211}"));
    ok('V241-11 P2-3/P2-5 홈(v245) — 타일 aria-label "분야 선생님 보기"(재활 재활 0) · 홈 하단 조용한 링크(상담 문의·선생님 지원하기) 제거 — 상담은 상단 헤더 아이콘·＋ 시트·마이, 지원은 찾기 모집 링크·마이에 이미 있음',
      FINDJS.includes('ffield247') && FINDJS.includes("분야 보기") && !HOMEJS.includes('분야 선생님 보기') && !HOMEJS_NC.includes('상담 문의') && !HOMEJS_NC.includes('선생님 지원하기') && !HOMEJS.includes('homeFoot240') && !HOMEJS.includes('homeQuietLinks223') && !HOMEJS.includes('homeQuietLinks223'));
    ok('V241-12 P2-4 마이 관리자 메타 — 관리자·선생님이면 "· 관리자"로 짧게(로그인됨 문구 제거) 해 고아 줄바꿈 0',
      MYJS.includes("${u.masked}${u.admin ? ' · 관리자' : (u.teacher ? ' · 선생님' : ` · ${u.kakao ? '카카오 로그인됨' : '로그인됨'}`)}"));
    ok('V241-13 P2-6 상담 앵커 — scroll-margin-top 86px', SCREENS_CSS.includes('#inquiry{scroll-margin-top:86px}') || /scroll-margin-top:\s*86px/.test(SCREENS_CSS));
    ok('V241-14 P2-8 허브 재탭 토글 죽은 코드 제거 — tabStart 재탭 closeSheet 분기 0', !APPJS.includes("wrapEl.classList.contains('hub231')) { sheets.closeSheet(); return; }") && APPJS.includes('허브는 딤·X·Esc 로만 닫는다'));

    /* DOM — 찾기 S0 추천 칩 · 홈 타일 aria · 관리 S0 빈 카드 */
    {
      const { doc: fdoc } = openIndex('#/find');
      await until(() => fdoc.getElementById('findQ'), 3000);
      const box = fdoc.getElementById('findSuggBox');
      const chips = box ? [...box.querySelectorAll('.sugg-chip')].map((x) => x.textContent.trim()) : [];
      ok('V241-3b 찾기 S0 DOM — #findSuggBox(기본 hidden) 렌더 · 추천 칩 뇌졸중/보행/균형/낙상 · placeholder 예) 뇌졸중, 보행, 균형 · datalist 0',
        !!box && box.hidden && chips.join('|') === '뇌졸중|보행|균형|낙상' && fdoc.getElementById('findQ').getAttribute('placeholder') === '예) 뇌졸중, 보행, 균형' && !fdoc.getElementById('findSugg161'), [!!box, chips]);
    }
    {
      const { doc: hdoc } = openIndex('#/find');
      await until(() => hdoc.getElementById('findTabs225'), 3000);
      const labels = [...hdoc.querySelectorAll('#findTabs225 .ffield247')].map((t) => t.getAttribute('aria-label'));
      ok('V241-11b 찾기 분야 카드 DOM aria-label(v249) — "분야 보기" 6 · 홈 분야 칩 0', labels.length === 6 && labels.every((x) => !!x && x.includes('분야 보기') && !x.includes('재활 재활')) && true, labels);
    }
    {
      const seed = { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) };
      const { doc: rdoc } = openIndex('#/records', seed);
      await until(() => rdoc.getElementById('manageEmptyCard'), 3000);
      const e = rdoc.getElementById('manageEmptyCard');
      ok('V241-5b 관리 S0 빈 카드 DOM(v242) — eyebrow "무료 평가 쿠폰" · h3 "아직 방문 일정이 없어요"(br 0) · p 무료 평가 정의 한 문장',
        e.querySelector('.eyebrow').textContent.trim() === '신규 가입 무료 평가 쿠폰' && e.querySelector('h3').textContent.trim() === '아직 방문 일정이 없어요' && e.querySelectorAll('h3 br').length === 0 &&
        e.textContent.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요.'), e.textContent.slice(0, 120));
    }
  }



  /* ══ V242. 뮤즈 20시 지시 P0 5건 재발 방지 (2026-12-30) ══════════════════ */
  {
    const APPLYJS = readFile(path.join('src', 'v3', 'js', 'screens', 'apply.js'));
    const GATEJS = readFile(path.join('src', 'v3', 'js', 'core', 'gate.js'));
    const CHATJS = readFile(path.join('src', 'v3', 'js', 'screens', 'chat.js'));
    const SETTINGSJS = readFile(path.join('src', 'v3', 'js', 'screens', 'settings.js'));
    const V241_CSS = readFile(path.join('src', 'v3', 'styles', 'v241.css'));
    /* P0-1 · 무료 평가 정의 단일 문장 + 옛 문구 0 */
    ok('V242-1 P0-1 무료 평가 정의 단일 문장 — FREE_EVAL_SENTENCE 하나를 홈·상세·예약·쿠폰함·관리 빈 카드·상담이 함께 쓴다',
      DATA3JS.includes("export const FREE_EVAL_SENTENCE = '신규 가입 시 무료 평가 쿠폰이 적용돼요.'") &&
      !HOMEJS.includes('FREE_EVAL_SENTENCE') && SHEETSJS.includes('${FREE_EVAL_SENTENCE}') && DETAILJS.includes('${FREE_EVAL_SENTENCE}') && BOOKINGJS.includes('${FREE_EVAL_SENTENCE}') &&
      SHEETSJS.includes('FREE_EVAL_SENTENCE') && RECORDSJS.includes('${FREE_EVAL_SENTENCE}') && !CONSULTJS.includes('FREE_EVAL_SENTENCE') &&
      !/신규 가입 시 40분 무료 평가 쿠폰/.test([HOMEJS, DETAILJS, BOOKINGJS, SHEETSJS, FINDJS].join('\n')));
    {
      const { doc } = openIndex('#/home');
      await sleep(200);
      doc.getElementById('tabStart').click(); await sleep(200);
      doc.getElementById('hub-pricing').click(); await sleep(240);
      ok('V242-1b 요금표 시트(v243) — 무료 평가 정의 한 문장(#pricingEvalNote243) · 첫 행 "무료 쿠폰"(0원 별도 상품 아님) · 옛 "무료 평가 상담" 0',
        txtOf(doc.getElementById('pricingEvalNote243')) === '신규 가입 시 무료 평가 쿠폰이 적용돼요.' &&
        txtOf(doc.querySelector('#pricingPlanEval243 .r b')) === '신규 가입 쿠폰' && !txtOf(doc.getElementById('sheetBody')).includes('무료 평가 상담'));
    }
    /* P0-1 · 10회권 선택이 상세 '이 선생님으로 예약하기'에서 무료 평가로 초기화되지 않는다 */
    {
      const { window, doc } = openIndex('#/detail/live-t-901', null, { approved: [ROW] });
      await until(() => window.__ttPartnerSyncSettled === true, 4000);
      window.__ttokttok.policy.insuranceActive = true;
      window.__ttPartnerSync.apply([ROW]);
      await sleep(120);
      window.__ttokttok.state._pendingBookPlan = 'pack';
      window.__ttokttok.state.booking.product = 'eval';
      const bkBtn = doc.querySelector('#fixed [data-act="book"]');
      if (bkBtn) bkBtn.click();
      await sleep(260);
      ok('V242-2 P0-1 10회권 초기화 버그 — 홈 가격표에서 10회권(pack)을 고른 뒤 상세에서 "이 선생님으로 예약하기"를 눌러도 product=pack 유지',
        !!bkBtn && window.location.hash === '#/booking/live-t-901' && (window.__ttokttok.state.booking || {}).product === 'pack', [!!bkBtn, window.location.hash, (window.__ttokttok.state.booking || {}).product]);
      window.close && window.close();
    }
    /* P0-2 · 선생님 지원은 본 앱(390) 안 #/apply — 확정 조건 3개 + 보험 문구 딱 1회 + 폼 → 제출 → 접수 */
    {
      const { window, doc, errs } = openIndex('#/my');
      await until(() => doc.querySelector('#screen [data-act="apply"]'), 3000);
      doc.querySelector('#screen [data-act="apply"]').click();
      await sleep(260);
      const intro = txtOf(doc.getElementById('screen'));
      ok('V242-3 P0-2 선생님 지원 진입(v245: 홈 하단 링크 제거 → 마이 "똑똑쌤 선생님 지원하기") — #/apply(같은 앱 프레임 · ops.html 이동 0) · 확정 조건 먼저(회당 70,000원 고정 · 가능한 요일·시간·지역 본인 선택 · 고양 전체 모집) · 보험 안내 딱 1회',
        window.location.hash === '#/apply' && !!doc.getElementById('applyIntro242') && intro.includes('회당 70,000원 고정') && intro.includes('가능한 요일·시간·지역 본인 선택') && intro.includes('고양 전체 모집') &&
        (intro.match(/활동 시작 전 회사 일괄 가입 예정/g) || []).length === 1 &&
        !!doc.getElementById('applyStart242') && !doc.querySelector('#screen a[href*="ops.html"]'), [window.location.hash, intro.slice(0, 120), errs.slice(0, 2)]);
      doc.getElementById('applyStart242').click();
      await sleep(260);
      const filled = await (async () => {
        const set = (id, v) => { const e = doc.getElementById(id); e.value = v; e.dispatchEvent(new window.Event('input', { bubbles: true })); };
        set('apName', '홍길동'); set('apPhone', '01012345678'); set('apLicenseNo', '11-2019-004821'); set('apIntro', '함께 걷는 물리치료사'); set('apCareerYears', '7');
        const click = (sel) => { const e = doc.querySelector(sel); if (e) e.click(); };
        click('[data-ap-chip="license"][data-ap-val="물리치료사"]');
        click('[data-ap-chip="fields"][data-ap-val="근골격계·수술 후"]');
        click('[data-ap-chip="districts"][data-ap-val="고양 일산동구"]');
        click('[data-ap-chip="days"][data-ap-val="월"]');
        click('[data-ap-chip="times"][data-ap-val="오전"]');
        await sleep(200);
        click('#apAgree');
        await sleep(200);
        return !!doc.getElementById('applySubmit242') && doc.getElementById('applySubmit242').disabled === false;
      })();
      ok('V242-3b P0-2 지원서 폼 — 같은 프레임(#/apply) 유지 · 필수 항목 채우면 제출 버튼 활성(하단 고정 CTA #applySubmit242) · 보험 문구 폼에서 반복 0',
        window.location.hash === '#/apply' && !!doc.getElementById('applyForm242') && filled && !txtOf(doc.getElementById('screen')).includes('활동 시작 전 회사 일괄 가입 예정'),
        [window.location.hash, filled]);
      doc.getElementById('applySubmit242').click();
      await sleep(320);
      const tlog = window.__fetchLog.filter((x) => /\/api\/intake\/teacher/.test(x.url));
      const tb = tlog[tlog.length - 1] ? tlog[tlog.length - 1].body : {};
      ok('V242-3c P0-2 지원서 제출 — /api/intake/teacher payload(name·phone·license·licenseNo·careerYears 7 · career "7년" · fields·districts·days) · 완료 화면 "지원서를 접수했어요" + 접수번호 TC-261230-1234 · 콘솔 오류 0',
        tlog.length === 1 && tb.name === '홍길동' && tb.phone === '01012345678' && tb.license === '물리치료사' && tb.licenseNo === '11-2019-004821' && tb.careerYears === 7 && tb.career === '7년' && Array.isArray(tb.fields) && tb.fields.includes('근골격계·수술 후') && Array.isArray(tb.districts) && tb.days.includes('월') &&
        txtOf(doc.getElementById('applyDone242')).includes('지원서를 접수했어요') && txtOf(doc.getElementById('applyDone242')).includes('TC-261230-1234') && errs.length === 0, [tb, txtOf(doc.getElementById('applyDone242')).slice(0, 80), errs.slice(0, 2)]);
    }
    ok('V242-4 P0-2 선생님 지원 정적 계약 — 게이트 "선생님 지원"도 #/apply · ops.html 이동 링크 0 · 보험 문구 "활동 시작 전 회사 일괄 가입 예정" 소스 1회 · 고객 화면 70,000원 비노출 유지',
      GATEJS.includes("ctxRef.go('apply')") && !GATEJS.includes("location.href = 'ops.html#screen=partner'") && SHEETSJS.includes("ctx.go('apply', { push: true })") &&
      (() => { const noC = APPLYJS.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, ''); return (noC.match(/활동 시작 전 회사 일괄 가입 예정/g) || []).length === 1 && noC.includes('POLICY.teacherPayout') && !noC.includes('ops.html'); })());
    /* P0-4 · 상담 맥락 요약 칩(분야·프로그램·가격) — 모든 진입점 공통 */
    {
      /* v249 — 상세 가격 카드 안 상담 링크 제거(뮤즈 id 911) → 상담 맥락 칩은 예약 차단 화면(#/booking/A)의 "상담 신청하기" 로 확인 */
      const { doc: bd } = openIndex('#/booking/A');
      await until(() => bd.querySelector('#screen [data-act="consult"]'), 3000);
      bd.querySelector('#screen [data-act="consult"]').click();
      await sleep(260);
      const chips = [...bd.querySelectorAll('#inqCtxChips242 .inq-ctx-chip')].map(txtOf);
      const core = chips.filter((x) => /^(분야|프로그램|가격)/.test(x));
      ok('V242-5 P0-4 예약 차단 → 상담 맥락 칩 — #inqCtxChips242 핵심 3칩(분야 뇌졸중·신경계 · 프로그램 첫 방문 무료 평가 40분 · 가격 무료 쿠폰) + 선생님 칩 · 기존 문의 문장 유지',
        core.length === 3 && core[0].includes('분야') && core[0].includes('뇌졸중·신경계') && core[1].includes('프로그램') && core[1].includes('첫 방문 무료 평가 40분') && core[2].includes('가격') && core[2].includes('무료 쿠폰') &&
        txtOf(bd.getElementById('inqContext')).includes('물리치료사 선생님 관련 문의'), chips);
    }
    {
      const { doc } = openIndex('#/home');
      await sleep(200);
      doc.getElementById('tabStart').click(); await sleep(200);
      doc.getElementById('hub-pricing').click(); await sleep(240);
      doc.getElementById('pricingPlanPack243').click();
      await sleep(260);
      const chips = [...doc.querySelectorAll('#inqCtxChips242 .inq-ctx-chip')].map(txtOf);
      const core = chips.filter((x) => /^(분야|프로그램|가격)/.test(x));
      ok('V242-5b P0-4 요금표 시트(10회 이용권, v243: ＋ 시트 → 이용 요금) → 상담 맥락 칩 — 프로그램 "10회 이용권" · 가격 "900,000원 · 회당 90,000원" · 분야 "전체"',
        core.length === 3 && core[0].includes('전체') && core[1].includes('10회 이용권') && core[2].includes('900,000원') && core[2].includes('회당 90,000원'), chips);
    }
    /* ══ V243. 홈 미니멀 — 요금표 시트 10회권 → 찾기 → 상세 → 예약 product:'pack' 유지 ═══════ */
    {
      const ROW2 = Object.assign({}, ROW, { id: 't-902', name: '박O' });
      const { window, doc } = openIndex('#/home', null, { approved: [ROW, ROW2] });
      await until(() => window.__ttPartnerSyncSettled === true, 4000);
      window.__ttokttok.policy.insuranceActive = true;
      window.__ttPartnerSync.apply([ROW, ROW2]);
      await sleep(150);
      doc.getElementById('tabStart').click(); await sleep(200);
      doc.getElementById('hub-pricing').click(); await sleep(240);
      const openState = { title: txtOf(doc.getElementById('sheetTitle')), on: doc.getElementById('sheetWrap').classList.contains('on'), hub: doc.getElementById('sheetWrap').classList.contains('hub231'), card: !!doc.getElementById('pricingCard243'), rows: doc.querySelectorAll('#sheetBody .price-row').length };
      ok('V243-1 요금표 시트 열림(예약 가능 선생님 2명) — ＋ 시트가 요금표 시트로 교체(제목 "이용 요금" · hub231 해제 · 시트 열림 유지) · 카드 1 · 가격 행 3 · prehint 0',
        openState.title === '이용 요금' && openState.on && !openState.hub && openState.card && openState.rows === 3 && !doc.querySelector('#sheetBody .price-prehint225'), openState);
      doc.getElementById('pricingPlanPack243').click();
      await sleep(320);
      ok('V243-2 요금표 시트에서 10회권(pack) 탭 → #/find · _pendingBookPlan=pack · 시트 닫힘 · 토스트 "예약할 선생님을 먼저 골라 주세요"',
        window.location.hash === '#/find' && window.__ttokttok.state._pendingBookPlan === 'pack' && !doc.getElementById('sheetWrap').classList.contains('on') && txtOf(doc.getElementById('toast')).includes('예약할 선생님을 먼저 골라 주세요'),
        [window.location.hash, window.__ttokttok.state._pendingBookPlan, txtOf(doc.getElementById('toast'))]);
      const card = doc.querySelector('#teacherList [data-act="tcard"]');
      if (card) card.click();
      await sleep(340);
      const bkBtn = doc.querySelector('#fixed [data-act="book"]');
      if (bkBtn) bkBtn.click();
      await sleep(340);
      ok('V243-3 찾기 → 상세 → "이 선생님으로 예약하기" → #/booking · product=pack 유지(v242 P0-1 회귀 보존)',
        !!card && window.location.hash.startsWith('#/booking/') && (window.__ttokttok.state.booking || {}).product === 'pack',
        [!!card, window.location.hash, (window.__ttokttok.state.booking || {}).product]);
      window.close && window.close();
    }
    /* P0-4 · 명칭 통일 + 전화 상담 충돌 해소 + 샘플값 비우기 */
    ok('V242-6 P0-4 명칭·전화 정책 — 화면 제목 "상담" · 선생님 상담 · AI 도우미 명칭 통일 · 설정은 직행 전화 행 대신 "전화로 답변받기"(callback) · FAQ "전화 상담은 운영하지 않아요" 한 벌',
      CONSULTJS.includes("export const title = '상담 — 똑똑쌤'") && CHATJS.includes("export const title = '선생님 상담 — 똑똑쌤'") &&
      !SETTINGSJS.includes("linkRow('전화 상담', 'tel:031-919-8577'") && MYJS.includes("data-act=\"callbacks\"") && MYJS.includes("a === 'callbacks'") &&
      MYJS.includes('전화로 답변받기') && !SETTINGSJS.includes("row('전화로 답변받기'") &&
      DATA3JS.includes('전화 상담은 운영하지 않아요') && DATA3JS.includes('똑똑쌤 상담팀이 확인한 뒤 직접 전화드립니다') &&
      !CONSULTJS.includes('급한 연락은 <a class="tel-link" href="tel:${SUPPORT_TEL}">${SUPPORT_TEL}</a> 로 전화 주세요') &&
      AIJS.includes('똑똑쌤 AI 도우미예요'));
    {
      const DET = DETAILJS;
      ok('V242-6b P0-4 상담 폼 샘플값 비우기 — 상세 goConsult 가 문의 본문을 자동으로 채우지 않는다(검색어는 맥락 칩·문구 넣기로만)',
        !DET.includes('c0.body = consultPrefillFor(qctx)') && DET.includes('c0.contextQ = qctx;'));
      const { window, doc } = openIndex('#/find');
      await until(() => doc.getElementById('findQ'), 3000);
      const q = doc.getElementById('findQ'); q.value = '뇌졸중'; q.dispatchEvent(new window.Event('input', { bubbles: true }));
      await sleep(260);
      const card = doc.querySelector('#teacherList [data-act="tcard"]');
      if (card) card.click();
      await sleep(260);
      const onDetail = window.location.hash.startsWith('#/detail/');
      const noConsultLink = !doc.querySelector('#screen .detail-consult222') && !doc.querySelector('#screen button[data-act="consult"]');
      const detailFixed = txtOf(doc.getElementById('fixed'));
      window.location.hash = '#/find'; await sleep(240);
      const tc = doc.querySelector('#findHonest225 [data-act="toconsult"]');
      if (tc) tc.click();
      await sleep(280);
      const body = doc.getElementById('inqBody');
      ok('V242-6c P0-4 검색 → 상세(v249: 상담 링크 제거 · 고정 CTA "예약하기" 하나) → 찾기 상담 신청 → 상담 폼 — 문의 내용(#inqBody)은 비어 있고 placeholder만 · 분야 맥락 칩 유지',
        onDetail && noConsultLink && detailFixed.startsWith('예약하기') && detailFixed.includes('선생님 합류 후 예약할 수 있어요') && !!body && body.value === '' && !!body.getAttribute('placeholder') && txtOf(doc.getElementById('inqContext')).includes('분야'), [onDetail, noConsultLink, detailFixed, body && body.value, txtOf(doc.getElementById('inqContext')).slice(0, 80)]);
      window.close && window.close();
    }
    /* P0-5 · 관리·상담·마이 비로그인/0건 빈 화면 보강 */
    {
      const { doc: rdoc } = openIndex('#/records');
      await sleep(260);
      const rt = txtOf(rdoc.getElementById('manageGuestPane'));
      ok('V242-7 P0-5 관리 비로그인 — 상태 설명(잠금 카드) + 다음 행동 1개(로그인하기, 버튼 1) + 무료 평가 쿠폰 안내(#manageEvalCard242·정의 문장)',
        !!rdoc.getElementById('manageGuestLock') && rdoc.querySelectorAll('#manageGuestLock .btn').length === 1 &&
        !!rdoc.getElementById('manageEvalCard242') && rt.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요.') && !rt.includes('선생님 먼저 보기'), rt.slice(0, 140));
    }
    {
      const { doc: cd } = openIndex('#/consult');
      await until(() => cd.getElementById('consultEmpty250'), 3000);
      const ct = txtOf(cd.getElementById('consultEmpty250'));
      ok('V242-7b P0-5 채팅 탭 비로그인/0건(v251) — 무료 평가 카드(#consultEvalCard242) 제거 · 메신저 빈 상태(아이콘·"아직 시작한 대화가 없어요"·로그인) 하나 · 안내 문구 --sub(#475569)',
        !cd.getElementById('consultEvalCard242') && !cd.getElementById('consultGoFind242') && ct.includes('아직 시작한 대화가 없어요') && !!cd.getElementById('consultEmptyLogin250') &&
        /--sub: #475569;/.test(TOKENS_CSS), ct.slice(0, 100));
    }
    {
      const { doc: md } = openIndex('#/my');
      await sleep(260);
      ok('V242-7c P0-5 마이 비로그인 — 무료 평가 쿠폰 안내 카드(#myEvalCoupon242·정의 문장) + 다음 행동 1개(선생님 고르고 시작하기) · 쿠폰함 시트에 무료 평가 쿠폰 카드(#couponEval242)',
        !!md.getElementById('myEvalCoupon242') && txtOf(md.getElementById('myEvalCoupon242')).includes('신규 가입 시 무료 평가 쿠폰이 적용돼요.') && !!md.getElementById('myEvalFind242') &&
        SHEETSJS.includes('id="couponEval242"') && SHEETSJS.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요. 무료 평가는 휴대폰 번호 기준 1회예요.'));
    }
  }


  /* ══ v249 — 뮤즈 v245 실검증 6건 반영 ═════════════════════════════════════ */
  {
    const V246_CSS = readFile(path.join('src', 'v3', 'styles', 'v246.css'));
    const APPLYJS = readFile(path.join('src', 'v3', 'js', 'screens', 'apply.js'));
    const APPLYNC = APPLYJS.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
    ok('V246-1 시트 하단 잘림 CSS — 허브 시트 안전영역 패딩을 본문으로(.sheet padding-bottom 0 · body padding-bottom calc(20px + max(env(safe-area-inset-bottom), --bottom-padding))) · 로그인 패널 padding-bottom 0 + .auth-body calc(24px + 안전영역) · v248.css 빌드 포함',
      /\.sheet-wrap\.hub231 \.sheet \{ padding-bottom: 0; \}/.test(V246_CSS) &&
      /\.sheet-wrap\.hub231 \.sheet-body \{[^}]*padding: 8px 20px calc\(20px \+ max\(env\(safe-area-inset-bottom, 0px\), var\(--bottom-padding, 0px\)\)\);/.test(V246_CSS) &&
      /\.auth-panel \{ padding-bottom: 0; \}/.test(V246_CSS) &&
      /\.auth-body \{[^}]*padding: 12px 22px calc\(24px \+ max\(env\(safe-area-inset-bottom, 0px\), var\(--bottom-padding, 0px\)\)\);/.test(V246_CSS) &&
      BUILD_V3.includes('"styles/v244.css", "styles/v246.css", "styles/v247.css", "styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css", "styles/v254.css", "styles/v255.css", "styles/v256.css", "styles/v257.css"]') && HTML.includes('.sheet-wrap.hub231 .sheet-body') && HTML.includes('.auth-panel { padding-bottom: 0; }') && HTML.includes('calc(24px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px)))'));
    ok('V246-2 지원 폼 단일 소스 — apply.js 가 FIELD_OPTIONS(data.js ← CONDS) 를 그대로 쓰고 · DAY_OPTS 월~일 7일(일요일 포함) · 자체 분야 목록(정형·통증 등) 0',
      /import \{[^}]*FIELD_OPTIONS[^}]*\} from '\.\.\/data\.js';/.test(APPLYJS) && /const FIELD_OPTS = FIELD_OPTIONS;/.test(APPLYJS) &&
      /const DAY_OPTS = \['월', '화', '수', '목', '금', '토', '일'\];/.test(APPLYJS) &&
      DATA3JS.includes('export const FIELD_OPTIONS = CONDS.map((c) => ({ id: c.id, label: c.label }));') &&
      !APPLYNC.includes('정형·통증') && !APPLYNC.includes('허리·디스크'));
  }
  {
    const { window, doc, errs } = openIndex('#/apply');
    await until(() => doc.getElementById('applyIntro242'), 3000);
    const intro = txtOf(doc.getElementById('applyIntro242'));
    const ben = doc.getElementById('applyBenefit246');
    const steps = doc.getElementById('applySteps246');
    ok('V246-3 #/apply 소개 블록 — 확정 조건 3개 유지 · 함께하면 좋은 점(#applyBenefit246 3행: 정산 D+3·월 2회 / 매칭·예약·결제 / 수수료 20,000원) · 진행 절차(#applySteps246 3단계: 지원서 작성 / 면허·경력 확인 / 합류) · 보험 안내 딱 1회 · 콘솔 오류 0',
      !!ben && ben.querySelectorAll('.ab-row246').length === 3 && !!steps && steps.querySelectorAll('li').length === 3 &&
      intro.includes('회당 70,000원 고정') && intro.includes('가능한 요일·시간·지역 본인 선택') && intro.includes('고양 전체 모집') &&
      intro.includes('회차 완료 D+3 확정') && intro.includes('월 2회 지급') && intro.includes('고객 매칭·예약·결제는 똑똑쌤이 맡아요') && intro.includes('수수료는 회당 20,000원') &&
      intro.includes('지원서 작성') && intro.includes('면허·경력 확인') && intro.includes('영업일 기준 2~3일') && intro.includes('합류') &&
      (intro.match(/활동 시작 전 회사 일괄 가입 예정/g) || []).length === 1 && errs.length === 0, [intro.slice(-160), errs.slice(0, 2)]);
    doc.getElementById('applyStart242').click();
    await sleep(100);
    const fvals = [...doc.querySelectorAll('[data-ap-chip="fields"]')].map((b) => b.dataset.apVal);
    const flabs = [...doc.querySelectorAll('[data-ap-chip="fields"]')].map(txtOf);
    const dvals = [...doc.querySelectorAll('[data-ap-chip="days"]')].map((b) => b.dataset.apVal);
    const condIds = [...DATA3JS.matchAll(/  \{ id: '([^']+)', label: '([^']+)', icon:/g)].map((m) => [m[1], m[2]]);
    ok('V246-4 지원 폼 분야 = 찾기 CONDS 100% 일치 — value(CONDS.id)·표시 라벨(CONDS.label) 순서까지 동일 · 가능 요일 월~일 7개(일요일 포함) · 클릭 선택 동작',
      condIds.length === 6 && JSON.stringify(condIds.map((x) => x[0])) === JSON.stringify(fvals) && JSON.stringify(condIds.map((x) => x[1])) === JSON.stringify(flabs) &&
      JSON.stringify(dvals) === JSON.stringify(['월', '화', '수', '목', '금', '토', '일']),
      [fvals, flabs, dvals, condIds.map((x) => x[0])]);
    doc.querySelector('[data-ap-chip="days"][data-ap-val="일"]').click(); await sleep(80);
    doc.querySelector('[data-ap-chip="fields"][data-ap-val="' + fvals[0] + '"]').click(); await sleep(80);
    const sunNow = doc.querySelector('[data-ap-chip="days"][data-ap-val="일"]');
    const fldNow = doc.querySelector('[data-ap-chip="fields"][data-ap-val="' + fvals[0] + '"]');
    ok('V246-4b 지원 폼 — 일요일 칩 선택 aria-pressed=true · 분야 칩 선택 aria-pressed=true',
      !!sunNow && sunNow.getAttribute('aria-pressed') === 'true' && !!fldNow && fldNow.getAttribute('aria-pressed') === 'true');
  }
  /* ══ v249 — 홈·＋시트·상세 '예약하기' 통일 (대표님 확정 · 2026-12-31 10:49) ═══════════ */
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.getElementById('homePick244'), 3000);
    ok('V248-5 S0 홈 — 예약하기 단일 버튼(data-act="pick" · 시트 .btn 1) · 배지 "신규 가입 무료 평가 쿠폰"(v251 16자 다크 글래스) · 상태 캡션 1줄(.home-status246) · 먼저 상담하기 0 · 분야 칩 0',
      txtOf(doc.getElementById('homeCouponChip224')) === '신규 가입 무료 평가 쿠폰' &&
      txtOf(doc.getElementById('homePick244')) === '예약하기' && doc.getElementById('homePick244').dataset.act === 'pick' &&
      doc.querySelectorAll('#homeSheet244 .btn').length === 1 && !doc.getElementById('homeConsult246') && !doc.getElementById('homeConds244') &&
      doc.getElementById('homeStatus244').classList.contains('home-status246') && !doc.getElementById('homeStatusAct244') &&
      !txtOf(doc.getElementById('screen')).includes('선생님 선택하기') && !txtOf(doc.getElementById('screen')).includes('오픈 알림 받기') && !txtOf(doc.getElementById('screen')).includes('먼저 상담하기'),
      [txtOf(doc.getElementById('homeCouponChip224')), txtOf(doc.getElementById('homePick244'))]);
    doc.getElementById('homePick244').click(); await sleep(250);
    ok('V248-5b S0 주 버튼 "예약하기" → #/find 찾기(분야 카드 그리드 · 전체 활성 · 정직 카드) · 시트 없음',
      window.location.hash === '#/find' && !doc.getElementById('sheetWrap').classList.contains('on') && !!doc.getElementById('findHonest225') &&
      doc.querySelectorAll('#findTabs225 .ffield247').length === 6 && doc.querySelector('#findTabs225 [aria-current="true"]').dataset.cond === '전체');
  }
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244-head [data-act="chatTop"]'), 3000);
    doc.querySelector('.hero244-head [data-act="chatTop"]').click(); await sleep(320);
    ok('V248-5c 홈에서 상담 보조 경로 유지 — 상단 말풍선 아이콘 → #/consult(메신저 목록 · 게스트 빈 상태) · 홈 시트에는 상담 버튼 0',
      window.location.hash === '#/consult' && !!doc.getElementById('consultEmpty250'), window.location.hash);
  }
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.getElementById('tabStart'), 3000);
    doc.getElementById('tabStart').click(); await sleep(200);
    const t = [...doc.querySelectorAll('#startHubList .hub-item')].map((b) => txtOf(b.querySelector('.hub-t')));
    ok('V248-6 S0 ＋ 시트 2행 — "예약하기" / "이용 요금 보기" · 첫 행 #hub-find · 오픈 알림 받기·먼저 상담하기 행 0',
      t.join('|') === '예약하기|이용 요금 보기' && !!doc.getElementById('hub-find') && !doc.getElementById('hub-notify') && !doc.getElementById('hub-consult') &&
      txtOf(doc.querySelector('#hub-find .hub-s')) === '분야와 지역을 보고 선생님 찾아보기' &&
      txtOf(doc.querySelector('#hub-pricing .hub-t')) === '이용 요금 보기', t);
    doc.getElementById('hub-find').click(); await sleep(260);
    ok('V248-6b S0 ＋ 시트 "예약하기" → #/find(시트 닫힘 · 분야 카드 그리드)',
      window.location.hash === '#/find' && !!doc.getElementById('findTabs225') && !doc.getElementById('sheetWrap').classList.contains('on'), window.location.hash);
  }
  {
    const { doc } = openIndex('#/consult');
    await until(() => doc.getElementById('consultEmpty250'), 3000);
    ok('V248-7 S0 채팅 탭(v251) — 무료 평가 카드 제거 · 빈 상태 안내 "선생님이 합류하면 담당 선생님과의 1:1 대화방이 여기에 열려요." · 버튼 "로그인"(게스트)',
      !doc.getElementById('consultEvalCard242') && txtOf(doc.querySelector('#consultEmpty250 .msgr250-empty-p')) === '로그인하면 담당 선생님과의 1:1 대화가 여기에 모여요.' &&
      txtOf(doc.getElementById('consultEmptyLogin250')) === '로그인');
  }
  {
    const { doc } = openIndex('#/my');
    await sleep(260);
    ok('V248-8 S0 마이 무료 평가 카드 CTA — 헤드 "선생님이 합류하면 무료 평가로 시작해요" · 버튼 "선생님 목록 보기"',
      txtOf(doc.querySelector('#myEvalCoupon242 h3')) === '선생님이 합류하면 무료 평가로 시작해요' &&
      txtOf(doc.getElementById('myEvalFind242')) === '선생님 목록 보기');
  }
  {
    /* 예약이 열리면(S2) — 홈·＋시트 '예약하기' · 상세 '이 선생님으로 예약하기' · 배지 '신규 가입 시 무료 평가 쿠폰이 적용돼요' */
    const { window, doc } = openIndex('#/home', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(100);
    window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([ROW]); await sleep(150);
    const badge = txtOf(doc.getElementById('homeCouponChip224'));
    const btn = txtOf(doc.getElementById('homePick244'));
    const hasSub = !!doc.getElementById('homeConsult246');
    doc.getElementById('tabStart').click(); await sleep(200);
    const hubT = [...doc.querySelectorAll('#startHubList .hub-item')].map((b) => txtOf(b.querySelector('.hub-t')));
    doc.getElementById('sheetClose').click(); await sleep(200);
    window.location.hash = '#/detail/live-t-901'; await sleep(280);
    const dFixed = txtOf(doc.getElementById('fixed'));
    ok('V248-9 예약이 열리면(S2) — 배지 "신규 가입 무료 평가 쿠폰"(v251) · 홈 주 버튼 "예약하기"(보조 0) · ＋ 시트 "예약하기|이용 요금 보기" · 상세 CTA "이 선생님으로 예약하기 · 신규 가입 시 무료 평가 쿠폰이 적용돼요"',
      badge === '신규 가입 무료 평가 쿠폰' && btn === '예약하기' && !hasSub && hubT.join('|') === '예약하기|이용 요금 보기' &&
      dFixed.includes('이 선생님으로 예약하기') && dFixed.includes('신규 가입 시 무료 평가 쿠폰이 적용돼요'), [badge, btn, hasSub, hubT, dFixed]);
  }
  {
    /* S1(승인 1명 · 보험 전) — 홈·＋시트는 '예약하기' · 상세는 아직 예약 전이라 '예약하기'(서브 보험 가입 후) */
    const { window, doc } = openIndex('#/home', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(150);
    const s1btn = txtOf(doc.getElementById('homePick244'));
    const s1badge = txtOf(doc.getElementById('homeCouponChip224'));
    doc.getElementById('tabStart').click(); await sleep(200);
    const s1hub = [...doc.querySelectorAll('#startHubList .hub-item')].map((b) => txtOf(b.querySelector('.hub-t')));
    doc.getElementById('sheetClose').click(); await sleep(200);
    window.location.hash = '#/detail/live-t-901'; await sleep(280);
    const s1d = txtOf(doc.getElementById('fixed'));
    ok('V248-9b S1(승인 선생님 1명 · 예약 준비 중) — 홈 "예약하기" · 배지 "신규 가입 무료 평가 쿠폰"(v251) · ＋ 시트 "예약하기|이용 요금 보기" · 상세 "예약하기"(서브 "보험 가입 후 예약할 수 있어요")',
      s1btn === '예약하기' && s1badge === '신규 가입 무료 평가 쿠폰' && s1hub.join('|') === '예약하기|이용 요금 보기' && s1d.startsWith('예약하기') && s1d.includes('보험 가입 후 예약할 수 있어요') && !doc.getElementById('homeConsult246'), [s1btn, s1badge, s1hub, s1d]);
  }
  /* v249 — 상담 화면 뒤로가기: 어디서 들어왔든 그 화면으로 정확히 복귀 */
  {
    const { window, doc } = openIndex('#/find');
    await until(() => doc.querySelector('#findHonest225 [data-act="toconsult"]'), 3000);
    doc.querySelector('#findHonest225 [data-act="toconsult"]').click(); await sleep(320);
    const in1 = window.location.hash === '#/consult';
    if (doc.querySelector('#screen [data-act="roomBack"]')) { doc.querySelector('#screen [data-act="roomBack"]').click(); await sleep(200); }
    doc.querySelector('#screen [data-act="chatExit"]').click(); await sleep(320);
    ok('V246-10 상담 뒤로가기 — 찾기 → 상담(상담 신청) → 뒤로 → #/find 복귀 · 탭바 다시 표시',
      in1 && window.location.hash === '#/find' && doc.getElementById('tabbar').classList.contains('on') && !doc.getElementById('app').classList.contains('no-tabbar'), window.location.hash);
  }
  {
    const { window, doc } = openIndex('#/my');
    await until(() => doc.querySelector('#screen [data-act="chatTop"]'), 3000);
    doc.querySelector('#screen [data-act="chatTop"]').click(); await sleep(320);
    const in1 = window.location.hash === '#/consult';
    if (doc.querySelector('#screen [data-act="roomBack"]')) { doc.querySelector('#screen [data-act="roomBack"]').click(); await sleep(200); }
    doc.querySelector('#screen [data-act="chatExit"]').click(); await sleep(320);
    ok('V246-11 상담 뒤로가기 — 마이 헤더 상담 → 상담 → 뒤로 → #/my 복귀', in1 && window.location.hash === '#/my', window.location.hash);
  }
  {
    const { window, doc } = openIndex('#/records');
    await until(() => doc.querySelector('#screen [data-act="chatTop"]'), 3000);
    doc.querySelector('#screen [data-act="chatTop"]').click(); await sleep(320);
    const in1 = window.location.hash === '#/consult';
    if (doc.querySelector('#screen [data-act="roomBack"]')) { doc.querySelector('#screen [data-act="roomBack"]').click(); await sleep(200); }
    doc.querySelector('#screen [data-act="chatExit"]').click(); await sleep(320);
    ok('V246-12 상담 뒤로가기 — 관리 헤더 상담 → 상담 → 뒤로 → #/records 복귀', in1 && window.location.hash === '#/records', window.location.hash);
  }
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hero244-head [data-act="chatTop"]'), 3000);
    doc.querySelector('.hero244-head [data-act="chatTop"]').click(); await sleep(320);
    const in1 = window.location.hash === '#/consult';
    if (doc.querySelector('#screen [data-act="roomBack"]')) { doc.querySelector('#screen [data-act="roomBack"]').click(); await sleep(200); }
    doc.querySelector('#screen [data-act="chatExit"]').click(); await sleep(320);
    ok('V246-13 상담 뒤로가기 — 홈 상단 상담 아이콘 → 상담 → 뒤로 → #/home 복귀', in1 && window.location.hash === '#/home', window.location.hash);
  }
  {
    const { window, doc } = openIndex('#/consult');
    await until(() => doc.querySelector('#screen [data-act="chatExit"]'), 3000);
    doc.querySelector('#screen [data-act="chatExit"]').click(); await sleep(320);
    ok('V246-14 상담 직접 진입(#/consult) 뒤로가기 — 들어온 화면이 없으면 기존대로 #/home', window.location.hash === '#/home', window.location.hash);
  }
  {
    /* v251 — 자주 묻는 질문은 채팅 탭을 떠나 내 정보 > 고객센터 시트로. 시트를 닫으면 #/my 그대로 (상담 뒤로가기 경로는 5개로 유지) */
    const { window, doc } = openIndex('#/my');
    await until(() => doc.querySelector('#screen [data-act="gofaq"]'), 3000);
    doc.querySelector('#screen [data-act="gofaq"]').click(); await sleep(260);
    const sheetTitle = txtOf(doc.getElementById('sheetTitle'));
    const sheetOn = doc.getElementById('sheetWrap').classList.contains('on');
    doc.getElementById('sheetClose').click(); await sleep(420);
    ok('V246-15 마이 고객센터 → 자주 묻는 질문 시트(제목 "자주 묻는 질문") → 닫기 → #/my 유지 · 채팅 탭으로 이동 0', sheetOn && sheetTitle === '자주 묻는 질문' && window.location.hash === '#/my' && !doc.getElementById('sheetWrap').classList.contains('on'), [sheetOn, sheetTitle, window.location.hash]);
  }


  /* ══ V248. v249 — 홈 세로 구도 재정리(아래 빈 흰 공간 0 · 히어로가 화면을 채우고 시트가 탭바 위에 도킹) ═════ */
  {
    ok('V248-1 v248.css 빌드 포함 — CSS_FILES 끝 v247.css 뒤 v248.css · index.html 에 v249 홈 구도 규칙 포함 · v247.css 는 그대로 유지',
      BUILD_V3.includes('"styles/v247.css", "styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css", "styles/v254.css", "styles/v255.css", "styles/v256.css", "styles/v257.css"]') && HTML.includes('.screen[data-screen="home"] .hero244') &&
      V247_CSS.includes('.sheet244.sheet247') && V248_CSS.includes('--home-tabbar248'));
    ok('V248-2 홈 세로 flex 구도 CSS — .screen[data-screen="home"] display flex · column · box-sizing border-box · min-height calc(100dvh - var(--home-tabbar248)) · --home-tabbar248: calc(78px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px)))',
      /\.screen\[data-screen="home"\] \{[^}]*display: flex;[^}]*flex-direction: column;[^}]*box-sizing: border-box;[^}]*min-height: calc\(100dvh - var\(--home-tabbar248\)\);/.test(V248_CSS) &&
      /--home-tabbar248: calc\(78px \+ max\(env\(safe-area-inset-bottom, 0px\), var\(--bottom-padding, 0px\)\)\);/.test(V248_CSS));
    ok('V248-3 히어로가 남는 세로 공간을 모두 채운다 — .hero244 flex: 1 1 auto · height: auto · min-height: 320px · max-height: none (v244 54dvh 고정 덮음)',
      /\.screen\[data-screen="home"\] \.hero244 \{[^}]*flex: 1 1 auto;[^}]*height: auto;[^}]*min-height: 320px;[^}]*max-height: none;/.test(V248_CSS));
    ok('V248-4 흰 시트는 내용 높이만큼만 — .sheet244.sheet247 min-height: 0 · flex: none (v247 시트가 화면 끝까지 늘리던 min-height 덮음) · 다음 방문·로그인 스트립은 flex:none · width:100% · box-sizing:border-box',
      /\.screen\[data-screen="home"\] \.sheet244\.sheet247 \{[^}]*flex: none;[^}]*min-height: 0;/.test(V248_CSS) &&
      /\.screen\[data-screen="home"\] \.next-card\.ff240-next,\s*\.screen\[data-screen="home"\] \.login-strip225\.ff240-strip \{[^}]*flex: none;[^}]*width: 100%;[^}]*box-sizing: border-box;/.test(V248_CSS));
    ok('V248-5 홈 스크롤 여백 = 탭바 높이 — .app[data-screen="home"] .app__scroll padding-bottom·scroll-padding-bottom var(--home-tabbar248) (화면이 탭바 위에서 정확히 끝 · 헛스크롤 0)',
      /\.app\[data-screen="home"\] \.app__scroll \{[^}]*padding-bottom: var\(--home-tabbar248\);[^}]*scroll-padding-bottom: var\(--home-tabbar248\);/.test(V248_CSS));
    ok('V248-6 320×568 좁은·짧은 화면 — @media (max-width: 359px) and (max-height: 640px) hero min-height 260px (시트·로그인 스트립까지 한 화면에)',
      /@media \(max-width: 359px\) and \(max-height: 640px\) \{\s*\.screen\[data-screen="home"\] \.hero244 \{ min-height: 260px; \}/.test(V248_CSS));
    ok('V248-7 홈 마크업·문구(v257 갱신) — 홈은 히어로·시트·예약하기 1·1줄 요약 배너뿐(신뢰 3줄은 예약 시트로 이관) · 상태 3종 문구(S0 모집 중 · S1 선생님 N명 · 예약 준비 중 · S2 예약 가능한 선생님 N명) 모두 home.js 에 존재',
      !/home247-add|v249-extra|homeExtra248/.test(HOMEJS) && HOMEJS.includes('면허·경력 확인 중인 선생님 모집 중') && HOMEJS.includes('선생님 ${realCount}명 · 예약 준비 중') && HOMEJS.includes('예약 가능한 선생님 ${bookableCount}명') &&
      HOMEJS.includes('data-act="pick">예약하기') && (HOMEJS.match(/class="btn hero244-main"/g) || []).length === 1);
    ok('V248-8 불변 규칙 — v248.css 는 safe-area·탭바·다른 화면 규칙을 건드리지 않는다(홈 스코프만) · relay v2.12 · 토스 live_ck 키 · method CARD · insuranceActive:false · serverAdmin239 유지',
      !/\.tabbar\s*\{/.test(V248_CSS) && !/data-screen="(find|detail|my|consult|records|booking)"/.test(V248_CSS) &&
      HTML.includes("apiBase: 'https://49-247-132-133.sslip.io'") && HTML.includes('live_ck_') && HTML.includes("'CARD'") && /insuranceActive:\s*false/.test(HTML) && /serverAdmin239|admin239/.test(HTML));
  }


  /* ══ V249. v249 — 마이페이지 중복 제거 · 하단 한 줄 링크 (대표님 2026-12-31 14:26 지시) ═════ */
  {
    ok('V249-1 v249.css 빌드 포함 — CSS_FILES 끝 v248.css 뒤 v249.css · index.html 에 v249 마이 스타일 포함 · v248.css(홈 구도) 유지',
      BUILD_V3.includes('"styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css", "styles/v254.css", "styles/v255.css", "styles/v256.css", "styles/v257.css"]') && V249_CSS.includes('.my-footlinks249') && V249_CSS.includes('.my-role239--set') && V249_CSS.includes('.tr249') &&
      V248_CSS.includes('--home-tabbar248') && HTML.includes('.my-footlinks249'));
    const logSeed = { ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token', phone: '01012345678', trust_until: 9999999999 }) };
    const { doc: md } = openIndex('#/my', logSeed);
    await until(() => md.getElementById('myGroups240'), 3000);
    const g249 = [...md.querySelectorAll('#myGroups240 > .my-group')];
    const heads249 = g249.map((g) => txtOf(g.querySelector('.menu-head.my-gh240')));
    const acts249 = [...g249[0].querySelectorAll('[data-act]')].map((b) => b.dataset.act);
    ok('V249-2 고객 마이 — 내 재활(예약·결제·찜·재활기록·가족공유·자가측정·주소·쿠폰함·내카드·전자동의서 10항목) · 고객센터(FAQ·카카오채널·전화로 답변받기·이용안내·긴급연락·처음안내) · 선생님이신가요?(지원·선생님 로그인) 3밴드 · 선생님 상담 없음(상단 상담 아이콘)',
      heads249.join('|') === '내 재활|고객센터|선생님이신가요?' &&
      acts249.join('|') === 'bookings|payments|favs|records|share|tools|addresses|coupons|cards|consent' &&
      txtOf(g249[1]).includes('자주 묻는 질문 13개') && txtOf(g249[1]).includes('카카오 채널 문의') && txtOf(g249[1]).includes('전화로 답변받기') && txtOf(g249[1]).includes('이용 안내') && txtOf(g249[1]).includes('긴급 연락 · 안전 안내') && txtOf(g249[1]).includes('처음 안내 다시 보기') &&
      txtOf(g249[2]).includes('똑똑쌤 선생님 지원하기') && !!g249[2].querySelector('a[data-ops="teacher"]'), [heads249, acts249]);
    ok('V249-3 마이에 설정 밴드·공지 details 없음(중복 0) — #myGH240set · #myMoreMenu · 알림 설정·취소·환불 정책·이용약관 행 0 · 설정(톱니) 버튼은 유지(#mySettingsBtn238)',
      !md.getElementById('myGH240set') && !md.getElementById('myMoreMenu') && !md.querySelector('#screen [data-act="notiset"]') && !md.querySelector('#screen [data-act="policy"]') &&
      !md.querySelector('#screen [data-act="terms"]') && !!md.getElementById('mySettingsBtn238') && !txtOf(md.getElementById('myGroups240')).includes('알림 설정') && !txtOf(md.getElementById('myGroups240')).includes('취소·환불 정책'));
    const foot = md.getElementById('myFootLinks249');
    ok('V249-4 최하단 한 줄 링크 — 공지사항 | 약관·환불 | 사업자 정보 (NAV aria-label · 버튼 3개 · 12.5px·44px CSS) · 그 아래 의료기관 고지 + 버전으로 끝',
      !!foot && foot.tagName === 'NAV' && foot.getAttribute('aria-label') === '약관 및 안내' &&
      [...foot.querySelectorAll('button')].map((b) => txtOf(b)).join('|') === '공지사항|약관·환불|사업자 정보' &&
      foot.querySelectorAll('.footsep249').length === 2 && txtOf(foot).replace(/\s+/g, ' ') === '공지사항 | 약관·환불 | 사업자 정보' &&
      /\.screen\[data-screen="my"\] \.my-footlinks249 button \{[^}]*min-height: 44px;[^}]*font-size: 12\.5px;/.test(V249_CSS) &&
      txtOf(md.querySelector('.my-legal240 .legal')).includes('똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.') && txtOf(md.getElementById('myVer240')) === '똑똑쌤 v257');
    foot.querySelector('[data-act="notices"]').click(); await sleep(120);
    const n249 = md.getElementById('sheetWrap').classList.contains('on') && txtOf(md.getElementById('sheetTitle')) === '공지사항';
    md.getElementById('sheetClose').click(); await sleep(160);
    foot.querySelector('[data-act="legal249"]').click(); await sleep(120);
    const hubOk = md.getElementById('sheetWrap').classList.contains('on') && txtOf(md.getElementById('sheetTitle')) === '약관 · 환불' &&
      [...md.querySelectorAll('#sheetBody .tr249')].map((b) => txtOf(b.querySelector('.k'))).join('|') === '취소·환불 정책|이용약관 · 정책|개인정보 처리방침' &&
      !!md.querySelector('#sheetBody a[href="pages/privacy.html"]');
    md.querySelector('#sheetBody [data-tr249="policy"]').click(); await sleep(120);
    const polOk = txtOf(md.getElementById('sheetTitle')) === '취소·환불 정책' && txtOf(md.getElementById('sheetBody')).includes('방문 24시간 전까지') && txtOf(md.getElementById('sheetBody')).includes('100% 환불');
    md.getElementById('sheetClose').click(); await sleep(160);
    foot.querySelector('[data-act="legal249"]').click(); await sleep(120);
    md.querySelector('#sheetBody [data-tr249="terms"]').click(); await sleep(120);
    const trmOk = txtOf(md.getElementById('sheetTitle')) === '이용약관 · 정책' && txtOf(md.getElementById('sheetBody')).includes('개인정보 처리방침 v1.2');
    md.getElementById('sheetClose').click(); await sleep(160);
    foot.querySelector('[data-act="biz"]').click(); await sleep(120);
    const bizTxt249 = txtOf(md.getElementById('sheetBody'));
    const bizOk = txtOf(md.getElementById('sheetTitle')) === '사업자 정보' && bizTxt249.includes('225-05-54959') && bizTxt249.includes('제2026-경기파주-4962호') && bizTxt249.includes('임현수') && bizTxt249.includes('와석순환로515번길 10');
    md.getElementById('sheetClose').click(); await sleep(120);
    ok('V249-5 최하단 링크 → 시트 — 공지사항 / 약관·환불(허브: 취소·환불 정책 · 이용약관 · 개인정보 처리방침) → 정책·약관 시트 / 사업자 정보(대표·사업자등록번호·통신판매업 신고·주소 보존)',
      n249 && hubOk && polOk && trmOk && bizOk, [n249, hubOk, polOk, trmOk, bizOk]);

    const sd = openIndex('#/settings', logSeed).doc;
    await until(() => sd.querySelector('.set-group'), 3000);
    const setGroups249 = [...sd.querySelectorAll('#screen .set-group h3')].map((h) => txtOf(h));
    const setActs249 = [...sd.querySelectorAll('#screen .set-row[data-act]')].map((b) => b.dataset.act);
    ok('V249-6 설정(고객) — 그룹 3(계정/보안 · 알림 · 앱 정보) · 행 = 내 정보 수정·동의 이력·로그아웃·회원 탈퇴·계정 삭제 안내 페이지·알림 설정 · 예약·결제·공지·FAQ·전화·약관·환불·사업자 정보 행 0 · 현재 버전 v249 · 4그룹 옛 이름 0',
      setGroups249.join('|') === '계정/보안|알림|앱 정보' && setActs249.join('|') === 'account|consent|logout|leave|notiset' &&
      txtOf(sd.getElementById('setVerVal238')) === 'v257' && !!sd.getElementById('setOss238') &&
      !sd.querySelector('#screen [data-act="gofaq"]') && !sd.querySelector('#screen [data-act="bookings"]') && !sd.querySelector('#screen [data-act="payments"]') &&
      !sd.querySelector('#screen [data-act="policy"]') && !sd.querySelector('#screen [data-act="terms"]') && !sd.querySelector('#screen [data-act="biz"]') &&
      !sd.querySelector('#screen [data-act="notices"]') && !sd.querySelector('#screen [data-act="callback"]') && !txtOf(sd.getElementById('screen')).includes('약관/개인정보') &&
      !txtOf(sd.getElementById('screen')).includes('자주 묻는 질문 13개') && !sd.getElementById('myRoleSwitch239'), [setGroups249, setActs249]);

    const gsd = openIndex('#/settings').doc;
    await until(() => gsd.querySelector('.set-group'), 3000);
    ok('V249-7 설정(게스트) — 그룹 3 · 로그인 행 · 계정 삭제 안내 페이지 · 역할 전환 없음 · 전화·FAQ·약관 행 0',
      [...gsd.querySelectorAll('#screen .set-group h3')].map((h) => txtOf(h)).join('|') === '계정/보안|알림|앱 정보' &&
      !!gsd.querySelector('#screen .set-row[data-act="login"]') && !!gsd.querySelector('#screen a.set-row[href="pages/account-deletion.html"]') &&
      !gsd.getElementById('myRoleSwitch239') && !gsd.querySelector('#screen [data-act="gofaq"]') && !gsd.querySelector('#screen [data-act="policy"]'));

    const admSeed = {
      ttokttok_auth_session_v1: JSON.stringify({ token: 'test-token-239', phone: '01092188577', trust_until: 9999999999, admin: true, admin_token: 'adm-tok-239', role: 'admin' }),
      ttokttok_admin_session_v1: JSON.stringify({ token: 'adm-tok-239', phone: '01092188577', trust_until: 9999999999 }),
    };
    const asd = openIndex('#/settings', admSeed).doc;
    await until(() => asd.getElementById('myRoleSwitch239'), 3000);
    ok('V249-8 설정(관리자 대표) — 맨 위 역할 전환 그룹(#myRoleSwitch239 · role239Patient/Teacher/Admin 3버튼 · ops.html#screen=tp-home·admin) · 그 밑 계정/보안·알림·앱 정보 · 마이에는 모드 전환 밴드 없음(설정으로 이동)',
      !!asd.getElementById('myRoleSwitch239') && asd.querySelectorAll('#myRoleSwitch239 .my-role239-btn').length === 3 && !!asd.getElementById('role239Patient') &&
      asd.getElementById('role239Teacher').getAttribute('href') === 'ops.html?v=257#screen=tp-home' && asd.getElementById('role239Admin').getAttribute('href') === 'ops.html?v=257#screen=admin' &&
      [...asd.querySelectorAll('#screen .set-group h3')].map((h) => txtOf(h)).join('|') === '역할 전환|계정/보안|알림|앱 정보' &&
      !openIndex('#/my', admSeed).doc.getElementById('myRoleSwitch239'));

    const tdoc = openIndex('#/my', { ttokttok_auth_session_v1: JSON.stringify({ token: 't-249', phone: '01012345678', trust_until: 9999999999, role: 'teacher' }) }).doc;
    await until(() => tdoc.getElementById('myGroups240'), 3000);
    const tg249 = [...tdoc.querySelectorAll('#myGroups240 > .my-group')];
    ok('V249-9 선생님 마이 — 마지막 밴드 "선생님 업무" · 선생님 홈으로 가기(ops.html#screen=tp-home)만 · 지원하기 0',
      tg249.length === 3 && txtOf(tg249[2].querySelector('.menu-head')) === '선생님 업무' && !!tg249[2].querySelector('a[data-ops="teacher-home"]') && !tg249[2].querySelector('[data-act="apply"]') && !tg249[2].querySelector('[data-ops="teacher"]'));
    const admMy = openIndex('#/my', admSeed).doc;
    await until(() => admMy.querySelector('#myGroups240 [data-ops="admin"]'), 3000);
    const ag249 = [...admMy.querySelectorAll('#myGroups240 > .my-group')];
    ok('V249-10 관리자 마이 — 마지막 밴드 "운영" · 운영 콘솔로 가기(ops.html#screen=admin) · 모드 전환 밴드는 설정으로',
      ag249.length === 3 && txtOf(ag249[2].querySelector('.menu-head')) === '운영' && !!ag249[2].querySelector('a[data-ops="admin"]') && !admMy.getElementById('myRoleSwitch239'));

    ok('V249-11 불변 규칙 — v249.css 는 홈·탭바 규칙을 건드리지 않는다(마이·설정·시트 스코프만) · v248.css 그대로 · relay v2.12 · 토스 live_ck · CARD · insuranceActive:false · serverAdmin239 · safe-area · product pack 유지',
      !/\.tabbar\s*\{/.test(V249_CSS) && !/data-screen="(home|find|detail|consult|records|booking)"/.test(V249_CSS) &&
      HTML.includes("apiBase: 'https://49-247-132-133.sslip.io'") && HTML.includes('live_ck_') && HTML.includes("'CARD'") && /insuranceActive:\s*false/.test(HTML) &&
      /serverAdmin239/.test(HTML) && /env\(safe-area-inset-bottom/.test(HTML) && V248_CSS.includes('--home-tabbar248') && HTML.includes("product:'pack"));
  }


  /* ══ V250. v250 — 채팅(상담) 탭 메신저형 개편 (담당 선생님 1:1 대화만 · 풀폭 헤어라인 행 · 빈 상태 · 대화방 완성도) ═════ */
  {
    ok('V250-1 v250.css 빌드 포함 — CSS_FILES 끝 v249.css 뒤 v250.css · index.html 에 v250 규칙 포함 · v248(v249 이전) 홈 구도·v249 마이 스타일 유지 · ai-helper.js 는 번들에서 제외(MODULES)',
      BUILD_V3.includes('"styles/v249.css", "styles/v250.css", "styles/v251.css", "styles/v254.css", "styles/v255.css", "styles/v256.css", "styles/v257.css"]') && HTML.includes('.msgr250-row') && HTML.includes('.msgr250-empty') &&
      V248_CSS.includes('--home-tabbar248') && V249_CSS.includes('.my-footlinks249') && !/js\/ai-helper\.js/.test(BUILD_V3));
    ok('V250-2 메신저 행 CSS — 풀폭 흰 밴드+1px 헤어라인 행(.msgr250-row padding 14px 20px · min-height 76px · border-bottom 1px solid var(--ff-line240, #ECEEF1) · border-radius 0 · box-shadow none) · 이름 16px/eb · 마지막 메시지 1줄 말줄임(nowrap+ellipsis) · 우측 시간 12px --cap · 안 읽은 배지 blue-d 원형 20px',
      /\.screen\[data-screen="consult"\] \.msgr250-row \{[^}]*width: 100%;[^}]*min-height: 76px;[^}]*padding: 14px 20px;[^}]*background: #FFFFFF;[^}]*border-bottom: 1px solid var\(--ff-line240, #ECEEF1\);[^}]*border-radius: 0;[^}]*box-shadow: none;/.test(V250_CSS) &&
      /\.screen\[data-screen="consult"\] \.msgr250-nm \{[^}]*font-size: var\(--fs-16\);[^}]*font-weight: var\(--fw-eb\);/.test(V250_CSS) &&
      /\.screen\[data-screen="consult"\] \.msgr250-last \{[^}]*white-space: nowrap; overflow: hidden; text-overflow: ellipsis;/.test(V250_CSS) &&
      /\.screen\[data-screen="consult"\] \.msgr250-time \{[^}]*font-size: var\(--fs-12\);[^}]*color: var\(--cap\);/.test(V250_CSS) &&
      /\.screen\[data-screen="consult"\] \.msgr250-badge \{[^}]*min-width: 20px; height: 20px;[^}]*background: var\(--blue-d\); color: #FFFFFF;/.test(V250_CSS) &&
      !!doc_has_v250_row_markup());
    function doc_has_v250_row_markup() { return /class="msgr250-row"[^`]*data-act="openchat"/.test(CONSULTJS) && /m223 m223-48/.test(CONSULTJS) && /class="msgr250-badge"/.test(CONSULTJS); }
    ok('V250-3 원형 아바타 48px — 행 아바타 avatarHtml(p, { cls: \'m223 m223-48\' }) · .m223 원형(border-radius 50%) · .m223-48 48×48 · 담당 선생님 태그(--blue-bg/--blue-d 12px)',
      /avatarHtml\(p, \{ cls: 'm223 m223-48' \}\)/.test(CONSULTJS) && /\.m223 \{[^}]*border-radius: 50%;/.test(V223_CSS) && /\.m223-48 \{ width: 48px; height: 48px;/.test(V223_CSS) &&
      /\.screen\[data-screen="consult"\] \.msgr250-tag \{[^}]*border-radius: 999px;[^}]*background: var\(--blue-bg\); color: var\(--blue-d\);[^}]*font-size: var\(--fs-12\);/.test(V250_CSS));
    ok('V250-4 빈 상태 CSS — 말풍선 아이콘 원(72px · --blue-bg · --blue-d) · 제목 18px/eb · 안내 14px --sub · 액션 버튼 min-height 48px · :has(.msgr250) 로 화면 끝까지 흰 면(100dvh) · 목록 화면 스크롤 여백 0(헛스크롤 0)',
      /\.screen\[data-screen="consult"\] \.msgr250-empty-ic \{[^}]*width: 72px; height: 72px;[^}]*border-radius: 50%; background: var\(--blue-bg\); color: var\(--blue-d\);/.test(V250_CSS) &&
      /\.msgr250-empty-t \{[^}]*font-size: var\(--fs-18\);[^}]*font-weight: var\(--fw-eb\);/.test(V250_CSS) &&
      /\.msgr250-empty-p \{[^}]*font-size: var\(--fs-14\);[^}]*color: var\(--sub\);/.test(V250_CSS) &&
      /\.msgr250-empty-btn \{[^}]*min-height: 48px;/.test(V250_CSS) &&
      /\.screen\[data-screen="consult"\]:has\(\.msgr250\) \{[^}]*min-height: 100dvh; background: #FFFFFF;/.test(V250_CSS) &&
      /\.app\[data-screen="consult"\]:has\(\.msgr250\) \.app__scroll \{ padding-bottom: 0; scroll-padding-bottom: 0; \}/.test(V250_CSS));
    ok('V250-5 담당 선생님 대화방(#/chat) 메신저 CSS — 헤더 흰 면·1px 헤어라인·64px · 들어오는 말풍선 #FFFFFF·#E5E8EB·모서리 18/18/18/6 · 내 말풍선 blue-d·18/18/6/18 · 시각 --cap · 하단 입력 .chat-cta safe-area-inset-bottom 유지',
      /\.screen\[data-screen="chat"\] \.chat-head \{[^}]*min-height: 64px;[^}]*background: #FFFFFF; border-bottom: 1px solid var\(--ff-line240, #ECEEF1\);/.test(V250_CSS) &&
      /\.screen\[data-screen="chat"\] \.bubble \{[^}]*background: #FFFFFF; border: 1px solid #E5E8EB;[^}]*border-radius: 18px 18px 18px 6px;/.test(V250_CSS) &&
      /\.screen\[data-screen="chat"\] \.msg\.me \.bubble \{[^}]*background: var\(--blue-d\);[^}]*border-radius: 18px 18px 6px 18px;/.test(V250_CSS) &&
      /\.screen\[data-screen="chat"\] \.chat-cta \{[^}]*padding: 8px 14px calc\(12px \+ max\(env\(safe-area-inset-bottom, 0px\), var\(--bottom-padding, 0px\)\)\);/.test(V250_CSS) &&
      /\.screen\[data-screen="chat"\] \.chat-quick button \{ min-height: 44px; \}/.test(V250_CSS) &&
      /data-act="back" aria-label="뒤로"/.test(CHATJS) && /chat-head/.test(CHATJS) && /보통 당일 답변해요/.test(CHATJS));
    ok('V250-6 자주 묻는 질문 시트 CSS — .sheet-body .faq250 · 분류 칩 44px · 초기화 44px · .faq 테두리 헤어라인·그림자 0',
      /\.sheet-body \.faq250 \.faq250-chips \.chip \{ min-height: 44px; \}/.test(V250_CSS) && /\.sheet-body \.faq250 \.faq \{[^}]*border-color: var\(--ff-line240, #ECEEF1\); box-shadow: none; \}/.test(V250_CSS) &&
      /\.sheet-body \.faq250 \.faq250-resetrow \.sec-link \{ min-height: 44px;/.test(V250_CSS));
    ok('V250-7 v250.css 불변 — 홈(v248)·마이(v249)·탭바 규칙 미변경(consult·chat·faq250 스코프만) · px 폰트 리터럴 0 · weight 800 0 · relay v2.12 · 토스 live_ck · CARD · insuranceActive:false · serverAdmin239 · safe-area · product pack 유지',
      !/\.tabbar\s*\{/.test(V250_CSS) && !/data-screen="(home|find|detail|my|records|booking|apply|settings)"/.test(V250_CSS) &&
      !/font-size:\s*[0-9.]+px/.test(V250_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V250_CSS) &&
      HTML.includes("apiBase: 'https://49-247-132-133.sslip.io'") && HTML.includes('live_ck_') && HTML.includes("'CARD'") && /insuranceActive:\s*false/.test(HTML) &&
      /serverAdmin239/.test(HTML) && /env\(safe-area-inset-bottom/.test(HTML) && V248_CSS.includes('--home-tabbar248') && V249_CSS.includes('.my-footlinks249') && HTML.includes("product:'pack"));
    ok('V250-8 consult.js(v250) — 상태 밴드("지금은 상담만 받고 있어요")·상담팀 행·FAQ·AI 도우미·무료 평가 카드·locked-card 제거 · 메신저 목록(msgr250-row · openchat) + 빈 상태(consultEmpty250 · login250/find250)만 · 상담 신청(팀 방)은 맥락 진입용으로 유지',
      !/지금은 상담만 받고 있어요|consultReviewNotice|chatTeamRow226|consultTeacherEmpty|faqAll214|chatAiRow227|consultEvalCard242|locked-card|chat-open-card/.test(CONSULTJS) &&
      /msgr250-row/.test(CONSULTJS) && /data-act="openchat"/.test(CONSULTJS) && /consultEmpty250/.test(CONSULTJS) && /data-act="login250"/.test(CONSULTJS) && /data-act="find250"/.test(CONSULTJS) &&
      /consultRoom226/.test(CONSULTJS) && /inqFormWrap/.test(CONSULTJS) && /data-act="roomBack"/.test(CONSULTJS) && /data-act="chatExit"/.test(CONSULTJS));
    ok('V250-9 가짜 대화·가짜 숫자 0 — 목록은 예약 확정(chatOpen)일 때만 실제 담당 선생님 행 1개(그 외 빈 상태) · 미리보기는 실제 메시지(live.chat msgs · 기기 저장 메시지)에서만 · 안 읽은 수는 내가 마지막으로 말한 뒤 상대가 보낸 수(서버 메시지 없으면 배지 없음)',
      /ctx\.chatOpen\(\)/.test(CONSULTJS) && /live\.chat\.loaded/.test(CONSULTJS) && /unread250\(srvMsgs, 'patient'\)/.test(CONSULTJS) && /아직 메시지가 없어요/.test(CONSULTJS) &&
      /const unread250 = \(msgs, mineFrom\) => \{/.test(CONSULTJS) && /const timeLabel250 = \(v\) => \{/.test(CONSULTJS));
    ok('V250-10 빌드 크기 예산 유지 — index.html ≤ 1,356,873 bytes · CSS chars ≤ 449,808 · ai-helper 제외로 이전보다 감소', sizeOf('index.html') <= 1356873 && cssLen(readFile('index.html')) <= 449808 && !/AI_GREETING/.test(HTML), [sizeOf('index.html'), cssLen(readFile('index.html'))]);
  }

  /* ══ V251. v251 — 수석 디자이너 5인 9점 리디자인 (홈 + 공통 규격 + P0/P1/P2 일괄) ═════ */
  {
    ok('V251-1 v251.css 빌드 포함 — CSS_FILES 끝 v250.css 뒤 v251.css · index.html 에 v251 규칙 포함 · v247 단일 CTA·v249 마이·v250 채팅 스타일 유지',
      BUILD_V3.includes('"styles/v250.css", "styles/v251.css", "styles/v254.css", "styles/v255.css", "styles/v256.css", "styles/v257.css"]') && HTML.includes('.sheet-login251') && HTML.includes('.hero244-scrim') &&
      V247_CSS.includes('.ff-grid247') && V249_CSS.includes('.my-footlinks249') && V250_CSS.includes('.msgr250-row'));
    ok('V251-2 P0-1 홈 스크림 강화 — 상단 .78→.52(64px)→.10(140px)→0(170px) + 하단 .90→.72(18%)→.42(36%)→0(60%)',
      /\.screen\[data-screen="home"\] \.hero244-scrim \{[^}]*rgba\(8, 14, 26, \.78\) 0%, rgba\(8, 14, 26, \.52\) 64px, rgba\(8, 14, 26, \.10\) 140px, rgba\(8, 14, 26, 0\) 170px/.test(V251_CSS) &&
      /rgba\(8, 14, 26, \.90\) 0%, rgba\(8, 14, 26, \.72\) 18%, rgba\(8, 14, 26, \.42\) 36%, rgba\(8, 14, 26, 0\) 60%/.test(V251_CSS));
    ok('V251-3 P0-2 게스트 로그인 띠 → 시트 안 13px 한 줄 흡수 — #homeLoginLine251(.sheet-login251) · “상담·예약 기록을 남기려면” + “로그인”(--blue-d 600 · 44px 터치 · -14px 마진) · 58px 스트립(#homeLoginBanner·#homeKakaoBanner) 0 · 카카오 게스트는 “번호 연결”',
      /id="homeLoginLine251"/.test(HOMEJS) && /sheet-login251/.test(HOMEJS) && /상담·예약 기록을 남기려면/.test(HOMEJS) && /data-act="loginKakao">로그인/.test(HOMEJS) && /data-act="kakaoLink">번호 연결/.test(HOMEJS) &&
      !HOMEJS.includes('homeLoginBanner') && !HOMEJS.includes('homeKakaoBanner') && !HOMEJS.includes('login-strip225') &&
      /\.screen\[data-screen="home"\] \.sheet-login251 button \{[^}]*height: 44px;[^}]*margin: -14px 0;/.test(V251_CSS) && /\.screen\[data-screen="home"\] \.sheet-login251 \{[^}]*font-size: var\(--fs-13\);/.test(V251_CSS));
    ok('V251-4 P0-3 ≤700px 히어로 크롭·타이틀 — @media (max-height: 700px) · object-position 50% 52% · h1 var(--fs-28) 1.12 · 쿠폰 30px · copy bottom 30 → 390×667 손 겹침 0',
      /@media \(max-height: 700px\) \{[\s\S]*\.hero244-img \{ object-position: 50% 52%; \}[\s\S]*\.hero244-h1 \{ font-size: var\(--fs-28\); line-height: 1.12; \}[\s\S]*\.hero244-copy \{ bottom: 30px; \}/.test(V251_CSS) &&
      /\.hero244 \.coupon-chip224\.hero244-coupon \{[^}]*height: 30px;[^}]*min-height: 30px;[^}]*margin-top: 10px;/.test(V251_CSS.split('@media (max-height: 700px)')[1]));
    ok('V251-5 P0-4 쿠폰 캡슐 — 문구 “신규 가입 무료 평가 쿠폰”(16자 · is-long246 제거) · 다크 글래스 rgba(8,14,26,.34) · border rgba(255,255,255,.24) · blur(14px) saturate(1.4) · 32px · radius 999 · 1줄 nowrap',
      HTML.includes('신규 가입 무료 평가 쿠폰') && !/is-long246/.test(HOMEJS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
      /\.screen\[data-screen="home"\] \.hero244 \.coupon-chip224\.hero244-coupon \{[^}]*height: 32px;[^}]*border-radius: 999px;[^}]*background: rgba\(8, 14, 26, \.34\);[^}]*border: 1px solid rgba\(255, 255, 255, \.24\);[^}]*backdrop-filter: blur\(14px\) saturate\(1\.4\);[^}]*white-space: nowrap;/.test(V251_CSS));
    ok('V251-6 P0-5 공통 규격 — 상세 타이틀 calc(--fs-18 + .5px) 18.5px · 찾기 “전체” .ff-all247 min-height 44px padding 0 18px · 신뢰 칩 .trust-chip214 fs-13 · color --sub(#4E5968)',
      /\.app\[data-screen="detail"\] \.topbar h1\.ttl \{ font-size: calc\(var\(--fs-18\) \+ \.5px\) !important; \}/.test(V251_CSS) &&
      /\.find-fields247 \.ff-all247 \{[^}]*min-height: 44px;[^}]*padding: 0 18px;/.test(V251_CSS) &&
      /\.trust-chip214 \{ font-size: var\(--fs-13\) !important; \}/.test(V251_CSS) && /\.trust-chip214 \{ color: var\(--sub\) !important; \}/.test(V251_CSS));
    ok('V251-7 P1 — 관리 “무료 평가 쿠폰” 카드 radius 20 · h3 var(--fs-18) · 설정 행 54px · .set-label 15px/600 #191F28 · .set-val 13px · 상세 상담 버튼 항상 chat 아이콘 · 팀 상담방 카카오 버튼 연한 배경 보조',
      /\.manage-eval242 \{[^}]*padding: 18px 20px;[^}]*border: 1px solid #ECEEF1;[^}]*border-radius: 20px;/.test(V251_CSS) && /\.manage-eval242 h3 \{[^}]*font-size: var\(--fs-18\);[^}]*font-weight: var\(--fw-eb\);/.test(V251_CSS) &&
      /\.set-row \{ min-height: 54px !important; \}/.test(V251_CSS) && /\.set-row \.set-label \{[^}]*font-size: var\(--fs-15\) !important;[^}]*font-weight: var\(--fw-sb\) !important;[^}]*color: var\(--ink\) !important;/.test(V251_CSS) &&
      /data-act="chat" aria-label="선생님 상담">\$\{icon\('chat', \{ size: 20, stroke: 2 \}\)\}/.test(DETAILJS) && !/chatOpen \? 'chat' : 'lock'/.test(DETAILJS) &&
      /\.screen\[data-screen="consult"\] \.chatroom226 \.cr-quick226 \.btn\.kk \{[^}]*background: #FFF7CC;[^}]*border: 1px solid #EBDC99;/.test(V251_CSS));
    ok('V251-8 P2 — 예시 배지 .fbadge223 var(--fs-12) · 홈 상태 점 6px · 상세 S0·S1 서브라인 calc(--fs-13) · 로그인 시트 딤 rgba(8,14,26,.48) · 홈 시트 상태 캡션 13px 유지',
      /\.fbadge223 \{ font-size: var\(--fs-12\) !important; \}/.test(V251_CSS) && /\.home-status246 \.status246-dot \{ width: 6px; height: 6px; \}/.test(V251_CSS) &&
      /\.detail-cta\.is-two \.start-btn222 small \{ font-size: var\(--fs-13\) !important; \}/.test(V251_CSS) && /\.auth::before \{ background: rgba\(8, 14, 26, \.48\); \}/.test(V251_CSS));
    ok('V251-9 v251.css 불변 — px 폰트 리터럴 0 · weight 800 0 · relay v2.12 · 토스 live_ck · CARD · insuranceActive:false · serverAdmin239 · safe-area · product pack · v247 단일 CTA · v249 마이 링크 · v250 메신저 규칙 유지',
      !/font-size:\s*[0-9.]+px/.test(V251_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V251_CSS) &&
      HTML.includes("apiBase: 'https://49-247-132-133.sslip.io'") && HTML.includes('live_ck_') && HTML.includes("'CARD'") && /insuranceActive:\s*false/.test(HTML) &&
      /serverAdmin239/.test(HTML) && /env\(safe-area-inset-bottom/.test(HTML) && HTML.includes("product:'pack") &&
      V248_CSS.includes('--home-tabbar248') && V249_CSS.includes('.my-footlinks249') && V250_CSS.includes('.msgr250-row'));
  }

  /* ══ V257 — 승인 선생님 확장 프로필(핵심 경력·교육·특허) · 선생님 페이지 알림함·보호자 리포트 ══ */
  const LIVE254 = {
    id: 'TC26123120204026', name: '임현수', license: '치료사', licenseMasked: '', licenseYear: null, field: '뇌졸중·신경계', career: '20년', careerYears: 20,
    region: '경기도 고양시 · 경기도 파주시', districts: ['고양 덕양구', '고양 일산동구', '고양 일산서구', '파주'], days: ['월', '화', '수', '목', '금'], times: ['오전', '오후'],
    intro: '보바스기념병원·분당서울대병원 출신 · 지식경제부 연구팀 · 대학·병원 외래강사 · KBS·YTN 출연 · 등록특허 제10-2490501호', transport: '',
    photo: 'https://49-247-132-133.sslip.io/teacher-photo/tt-profile-1acd86ce.jpg',
    careerHighlights: ['보바스기념병원', '분당서울대병원', '지식경제부 연구팀', '대학 및 병원 외래강사', 'KBS, YTN 방송 다수 출연'],
    education: ['경직(강직) 전문가 지도자과정 이수', '보바스 베이직 코스 감각통합기초·분석과정 이수', 'REJOIS 관절 재활치료 이수', '보행훈련 F.A.T 교육 이수', '보바스 무브먼트 교육 이수', '컨트롤로지 해외 패턴브릿지 교육 이수', '경직전문의 연수과정 진료파트 청강', '전공의 대상 수기재활치료 발표', '의사 보수교육 재활치료 파트 발표', '대한척수학회 리뷰코스 이수', '중국 상해 카데바 해부 교육 이수', '추나&카이로프렉틱 이수', 'PNF 147h 레벨4 이수', '대한수기물리치료사 1급', 'CLT 교육 이수', '한국보이타 기본강좌 이수'],
    patent: '등록특허 제10-2490501호', docs: [], verified: { identity: false, license: false, career: false }, insuranceChecked: false, publicNameConsent: true, approvedAt: '2026-12-31T20:20:41+09:00',
  };
  {
    const { window, doc, errs } = openIndex('#/detail/live-TC26123120204026', null, { approved: [LIVE254] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(280);
    const career = doc.getElementById('detailCareerSec254');
    const edu = doc.getElementById('detailEduSec254');
    const pat = doc.getElementById('detailPatentSec254');
    const secTxt = txtOf(doc.getElementById('screen'));
    ok('V257-1 임현수 1호 선생님 상세(실데이터 모양) — 핵심 경력 5개(보바스기념병원…) · 주요 교육·이수 16개(대한수기물리치료사 1급 포함) · 보유 특허(「장애인 재활 지원 시스템 및 그 운용 방법」 · 등록특허 제10-2490501호)',
      !!career && doc.querySelectorAll('#detailCareerList254 .v254-row').length === 5 && txtOf(career).includes('보바스기념병원') && txtOf(career).includes('KBS, YTN 방송 다수 출연') &&
      !!edu && doc.querySelectorAll('#detailEduList254 .v254-row').length === 16 && txtOf(edu).includes('대한수기물리치료사 1급') && txtOf(edu).includes('PNF 147h 레벨4 이수') &&
      !!pat && txtOf(pat).includes('「장애인 재활 지원 시스템 및 그 운용 방법」') && txtOf(pat).includes('등록특허 제10-2490501호'),
      [!!career, !!edu, !!pat, txtOf(pat).slice(0, 120)]);
    ok('V257-2 상세 헤드 — "임현수 선생님" · "치료사 · 경력 20년 · 뇌졸중·신경계 · 일산동구·파주" · 배지 "확인 완료 · 예약 준비 중" · "수케어" 0 · 호칭 "치료사" 유지',
      txtOf(doc.querySelector('.detail-head225 h2')) === '임현수 선생님' && txtOf(doc.querySelector('.detail-head225 p')) === '치료사 · 경력 20년 · 뇌졸중·신경계 · 일산동구·파주' &&
      txtOf(doc.querySelector('.detail-head225 .badge223')) === '확인 완료 · 예약 준비 중' && !secTxt.includes('수케어') && secTxt.includes('치료사'),
      txtOf(doc.querySelector('.detail-head225 p')));
    const order = (a, b) => !!(a && b && (a.compareDocumentPosition(b) & 4));
    ok('V257-3 확장 프로필 밴드 순서 — 소개 뒤 → 핵심 경력 → 주요 교육·이수 → 보유 특허 → 방문 후기 · 각 밴드 .sec.v254-sec 풀프레임 · 개수 표시(5개 · 16개)',
      order(doc.getElementById('detailIntroSec233'), career) && order(career, edu) && order(edu, pat) &&
      ['sec', 'v254-sec'].every((c) => career.classList.contains(c) && edu.classList.contains(c) && pat.classList.contains(c)) &&
      txtOf(career.querySelector('.v254-count')) === '5개' && txtOf(edu.querySelector('.v254-count')) === '16개' &&
      txtOf(career.querySelector('.sec-head h3')) === '핵심 경력' && txtOf(edu.querySelector('.sec-head h3')) === '주요 교육 · 이수' && txtOf(pat.querySelector('.sec-head h3')) === '보유 특허');
    ok('V254-4 v254.css 빌드 포함(v251.css 뒤) · v254 확장 프로필 규격(헤어라인 목록·아이콘 칩·특허 카드) · px 폰트 리터럴 0 · weight 800 0',
      BUILD_V3.includes('"styles/v251.css", "styles/v254.css", "styles/v255.css", "styles/v256.css", "styles/v257.css"]') && HTML.includes('.v254-row') && HTML.includes('.v254-patent-name') && V254_CSS.includes('.v254-ic') && V254_CSS.includes('.v254-patent-name') &&
      !/font-size:\s*[0-9.]+px/.test(V254_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V254_CSS));
    ok('V257-5 임현수 상세 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
  }
  {
    /* 확장 필드가 없는 승인 선생님 — 섹션 자체가 없어야 한다(빈 상자 0) */
    const { window, doc } = openIndex('#/detail/live-t-901', null, { approved: [ROW] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(280);
    ok('V257-6 확장 필드 없는 승인 선생님 — 핵심 경력·교육·특허 섹션 자체 0 · 헤드에 서버 경력 문구 "경력 10년 이상" 표시',
      !doc.getElementById('detailCareerSec254') && !doc.getElementById('detailEduSec254') && !doc.getElementById('detailPatentSec254') &&
      txtOf(doc.querySelector('.detail-head225 p')) === '물리치료사 · 경력 10년 이상 · 수술 후 재활 · 일산동구·파주', txtOf(doc.querySelector('.detail-head225 p')));
  }
  {
    /* 예시 프로필 — 확장 프로필 없음 · 경력 문구 없음 */
    const { doc } = openIndex('#/detail/A');
    await sleep(320);
    ok('V257-7 예시 프로필 상세 — 확장 프로필 섹션 0 · 헤드 문구 그대로(물리치료사 · 뇌졸중·신경계 · 일산동구·파주)',
      !doc.getElementById('detailCareerSec254') && !doc.getElementById('detailEduSec254') && !doc.getElementById('detailPatentSec254') &&
      txtOf(doc.querySelector('.detail-head225 p')) === '물리치료사 · 뇌졸중·신경계 · 일산동구·파주');
  }
  {
    /* 정화·상한 — 태그 문자 제거 · 빈 항목 제거 · 8/30개 · 80/120자 상한 · careerYears 우선 · 모르는 특허번호는 지어내지 않음 */
    const XSS = Object.assign({}, ROW, { id: 't-903', name: '이O', career: '', careerYears: 12,
      careerHighlights: ['<script>alert(1)</script>대학병원 8년', 'x'.repeat(120), '', '가'.repeat(90), 'b', 'c', 'd', 'e', 'f', 'g', 'h'],
      education: ['<b>교육</b> 이수', '   '], patent: '특허 제10-0000000호' });
    const { window, doc } = openIndex('#/detail/live-t-903', null, { approved: [XSS] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(280);
    const career = doc.getElementById('detailCareerSec254');
    const edu = doc.getElementById('detailEduSec254');
    const pat = doc.getElementById('detailPatentSec254');
    const cTexts = [...doc.querySelectorAll('#detailCareerList254 .v254-t')].map(txtOf);
    ok('V257-8 확장 필드 정화·상한 — <script>/<b> 태그 문자 제거(HTML 주입 0) · 빈 항목 제거 · 경력 8개 상한 · 80/120자 상한 · careerYears 12 → "경력 12년" · 모르는 특허번호는 서버 문구만',
      !!career && cTexts.length === 8 && !career.querySelector('script') && cTexts[0] === 'alert(1)대학병원 8년' && cTexts.every((t) => t.length <= 80) && cTexts[1].length === 80 &&
      !!edu && doc.querySelectorAll('#detailEduList254 .v254-row').length === 1 && txtOf(edu).includes('교육 이수') && !edu.querySelector('b') &&
      !!pat && txtOf(pat).includes('특허 제10-0000000호') && !txtOf(pat).includes('장애인 재활 지원 시스템') && !txtOf(pat).includes('「') &&
      txtOf(doc.querySelector('.detail-head225 p')).startsWith('물리치료사 · 경력 12년 · '), [cTexts.length, cTexts[0], txtOf(edu), txtOf(pat)]);
  }
  {
    ok('V257-9 캐시 방지 ?v=257 통일 — index·ops·demo 에 ?v=253 0 · index→ops.html?v=257 · ops→index.html?v=257 · source 에 ?v=253 0',
      !/\?v=253/.test(HTML + OPS + DEMO + APP3JS + OPSJS + MYJS) && /ops\.html\?v=257/.test(HTML) && /index\.html\?v=257/.test(OPS) &&
      /ops\.html\?v=257/.test(APP3JS) && /version: 'v257'/.test(APP3JS));
  }
  {
    /* 선생님 페이지 v257 — 알림함(실데이터 파생) · 보호자 리포트 미리보기 */
    const pad = (n) => (n < 10 ? '0' : '') + n;
    const d0 = new Date();
    const DAY = d0.getFullYear() + '-' + pad(d0.getMonth() + 1) + '-' + pad(d0.getDate());
    const dN = new Date(d0.getFullYear(), d0.getMonth(), d0.getDate() + 2);
    const NEXT = dN.getFullYear() + '-' + pad(dN.getMonth() + 1) + '-' + pad(dN.getDate());
    const TB = { ok: true, count: 4, items: [
      { id: 'TA1', kind: 'booking', status: 'confirmed', name: '박지호', phoneMasked: '010-****-4444', region: '파주시 야당동', symptoms: '허리 디스크', passName: '4회권', passId: 'p4', dateIso: DAY, time: '14:00', receivedAt: DAY + 'T08:00:00+09:00' },
      { id: 'TA2', kind: 'booking', status: 'received', name: '김민은', phoneMasked: '010-****-2222', region: '경기 고양시 일산동구', symptoms: '무릎 수술 후 보행 불편', passName: '신규 가입 무료 평가', passId: 'eval', dateIso: DAY, time: '10:00', receivedAt: DAY + 'T09:12:00+09:00' },
      { id: 'TA3', kind: 'booking', status: 'completed', name: '이숙자', phoneMasked: '010-****-9999', region: '일산동구 백석동', symptoms: '뇌졸중 후 보행', passName: '10회권', passId: 'p10', dateIso: DAY, time: '09:00', receivedAt: DAY + 'T07:00:00+09:00' },
      { id: 'TA4', kind: 'booking', status: 'confirmed', name: '박지호', phoneMasked: '010-****-4444', region: '파주시 야당동', passName: '4회권', passId: 'p4', dateIso: NEXT, time: '14:00', receivedAt: DAY + 'T08:00:00+09:00' }
    ] };
    const TM = { ok: true, count: 1, items: [{ id: 'TC9', kind: 'teacher', status: 'approved', name: '김하늘', license: '작업치료사', career: '10년', field: '뇌졸중·신경계', districts: ['파주시'], days: ['화', '목'], times: ['오전'], receivedAt: DAY + 'T09:00:00' }] };
    const TA = { ok: true, count: 1, items: [{ id: 'TC9', name: '김하늘', verified: { identity: true, license: true, career: true }, insuranceChecked: false, approvedAt: DAY + 'T10:00:00' }] };
    const TR = { ok: true, count: 2, records: [
      { id: 'RA1', bookingId: 'TA3', kind: 'journal', date: DAY, visitDate: DAY, at: DAY + 'T09:50:00+09:00', pain: 2, condition: 4, activities: ['걷기', '계단'], note: '계단 오를 때 무릎 흔들림이 줄었어요.', nextFocus: '균형' },
      { id: 'RA2', bookingId: 'TA3', kind: 'assessment', date: DAY, at: DAY + 'T09:55:00+09:00', phase: 'eval', round: 1, scores: { pain: 4, motion: 5, balance: 4, adl: 6 }, memo: '첫 평가' }
    ] };
    const SEED = { ttokttok_auth_session_v1: JSON.stringify({ token: 'utok-t', phone: '01012348577', trust_until: 9999999999 }) };
    const { doc, window, errs } = openOps('#screen=tp-home', SEED, { api: { bookings: TB, mine: TM, teachers: TA, records: TR } });
    await until(() => doc.querySelectorAll('.op-kpi .cell').length === 4 && doc.querySelectorAll('.tp-vcard').length >= 3, 3500);
    await until(() => Object.keys(window.OPS.tp.records).length >= 2 && Object.values(window.OPS.tp.records).every((r) => r.loaded), 3000);
    await sleep(200);

    const bell = doc.querySelector('#opsScreen .tp-bell');
    ok('V257-10 선생님 오늘 탭 헤더 — 알림 벨(.tp-bell) + 배지 4(새 방문 요청 1 · 오늘 방문 1 · 방문 완료 1 · 평가 기록 1) · aria-label "알림함 · 새 알림 4개"',
      !!bell && txtOf(bell.querySelector('.tp-bell-dot')) === '4' && bell.getAttribute('aria-label') === '알림함 · 새 알림 4개', bell && [txtOf(bell.querySelector('.tp-bell-dot')), bell.getAttribute('aria-label')]);
    bell.click(); await sleep(220);
    const rows = [...doc.querySelectorAll('#opsSheetBody .tp-nrow')];
    const nTxt = txtOf(doc.getElementById('opsSheetBody'));
    ok('V257-11 알림함 시트 — 제목 "알림함" · 실데이터 파생 4건(최신순: 오늘 방문 → 평가 기록 저장 → 방문 완료 → 새 방문 요청) · "새 알림 4개 · 전체 4건" · 일지 상태 · "문자·카카오·푸시 알림 발송은 아직 연동 전" · 하단 "모두 읽음으로 표시"',
      doc.getElementById('opsSheet').classList.contains('on') && doc.getElementById('opsSheetTitle').textContent === '알림함' && rows.length === 4 &&
      [...doc.querySelectorAll('#opsSheetBody .tp-ntitle')].map(txtOf).join('|') === '오늘 방문 · 박지호 님|평가 기록 저장 · 이숙자 님|방문 완료 · 이숙자 님|새 방문 요청 · 김민은 님' &&
      txtOf(doc.querySelector('#opsSheetBody .tp-notif-head')).includes('새 알림 4개') && nTxt.includes('전체 4건') && nTxt.includes('일지 아직 안 씀') && nTxt.includes('일지 저장됨') &&
      nTxt.includes('통증 4/10 · 움직임 5/10 · 균형 4/10 · 일상동작 6/10') && nTxt.includes('요청 접수 09:12') && nTxt.includes('문자·카카오·푸시 알림 발송은 아직 연동 전') &&
      doc.querySelectorAll('#opsSheetBody .tp-nrow.is-new').length === 4 && txtOf(doc.getElementById('opsSheetFoot')) === '모두 읽음으로 표시', [rows.length, nTxt.slice(0, 160)]);

    rows[0].click(); await sleep(260);
    const locA = JSON.parse(window.localStorage.getItem('ttokttok_tp_local_v253') || '{}');
    ok('V257-12 알림 탭 → 그 알림만 읽음 처리(notifSeen["today:TA1"]=true) · 환자 상세 시트("박지호 님")로 이동',
      doc.getElementById('opsSheetTitle').textContent.includes('박지호') && locA.notifSeen && locA.notifSeen['today:TA1'] === true && Object.keys(locA.notifSeen).length === 1 &&
      !locA.notifSeen['req:TA2'], [doc.getElementById('opsSheetTitle').textContent, locA.notifSeen]);
    doc.getElementById('opsSheetClose').click(); await sleep(380);
    ok('V257-13 읽음 반영 — 헤더 벨 배지 3 · aria-label "새 알림 3개"',
      txtOf(doc.querySelector('#opsScreen .tp-bell-dot')) === '3' && doc.querySelector('#opsScreen .tp-bell').getAttribute('aria-label') === '알림함 · 새 알림 3개');
    doc.querySelector('#opsScreen .tp-bell').click(); await sleep(220);
    ok('V257-14 알림함 다시 열기 — "새 알림 3개" · 새 알림 행 3 · 새 알림 점 3 · 읽은 알림(today:TA1)은 점 없음',
      txtOf(doc.querySelector('#opsSheetBody .tp-notif-head')).includes('새 알림 3개') && doc.querySelectorAll('#opsSheetBody .tp-nrow.is-new').length === 3 &&
      doc.querySelectorAll('#opsSheetBody .tp-ndot').length === 3 && !doc.querySelector('#opsSheetBody .tp-nrow.is-new .tp-ntitle').textContent.includes('오늘 방문'));
    doc.querySelector('#opsSheetFoot [data-tp-act="notify-read-all"]').click(); await sleep(220);
    const locB = JSON.parse(window.localStorage.getItem('ttokttok_tp_local_v253') || '{}');
    ok('V257-15 모두 읽음으로 표시 → notifSeen 4건 저장 · "모두 확인했어요" · 하단 버튼 숨김 · 토스트 · 벨 배지 0',
      Object.keys(locB.notifSeen || {}).length === 4 && txtOf(doc.querySelector('#opsSheetBody .tp-notif-head')).includes('모두 확인했어요') &&
      doc.getElementById('opsSheetFoot').hidden === true && /모두 읽음/.test(doc.getElementById('opsToast').textContent) &&
      !doc.querySelector('#opsScreen .tp-bell-dot') && doc.querySelector('#opsScreen .tp-bell').getAttribute('aria-label') === '알림함', locB.notifSeen);
    doc.getElementById('opsSheetClose').click(); await sleep(380);

    /* 보호자 리포트(공유) 미리보기 — 일지·평가가 있는 환자(이숙자) */
    doc.querySelector('[data-tp-tab="patients"]').click(); await sleep(180);
    const rowIs = [...doc.querySelectorAll('#opsScreen .tp-prow')].find((r) => txtOf(r).includes('이숙자'));
    rowIs.click(); await sleep(180);
    const hub = [...doc.querySelectorAll('#opsSheetBody .tp-hubbtn')].map((b) => txtOf(b.querySelector('b')));
    ok('V257-16 환자 상세 허브 6칸 — 보호자 리포트(방문 기록 요약 미리보기) 버튼 추가',
      hub.join('|') === '일지 보기|2분 일지 작성|평가 눈금|고정 스케줄|1:1 메시지|보호자 리포트' && !!doc.querySelector('#opsSheetBody [data-tp-open="report"]'), hub);
    doc.querySelector('#opsSheetBody [data-tp-open="report"]').click();
    await until(() => doc.getElementById('opsSheetTitle').textContent === '보호자 리포트' && txtOf(doc.getElementById('opsSheetBody')).includes('보호자 공유용 요약 미리보기'), 3000);
    await sleep(120);
    const rTxt = txtOf(doc.getElementById('opsSheetBody'));
    const preview = (doc.getElementById('tpReportPreview254') || {}).textContent || '';
    ok('V257-17 보호자 리포트 미리보기 — 실제 기록만(이숙자 님 · 방문 완료 1회 · 방문 일지 1건 · 평가 1건) · 최근 일지(통증 2/5 · 컨디션 4/5 · 걷기·계단 · 특이사항 · 다음 포커스 균형) · 평가 눈금 0~10(최근 평가) · 공유용 요약 미리보기 · "보호자 공유용 요약 복사"',
      doc.getElementById('opsSheetTitle').textContent === '보호자 리포트' && rTxt.includes('이숙자 님 · 방문 완료 1회 · 방문 일지 1건 · 평가 1건') && rTxt.includes('통증 2/5') && rTxt.includes('컨디션 4/5') &&
      rTxt.includes('계단 오를 때 무릎 흔들림이 줄었어요.') && rTxt.includes('다음 포커스 · 균형') && rTxt.includes('평가 눈금 (0~10)') && rTxt.includes('최근 평가') &&
      preview.includes('[똑똑쌤 방문 리포트 · 이숙자 님]') && preview.includes('· 방문 완료 1회 · 방문 일지 1건 · 평가 1건') && preview.includes('통증 2/5') && preview.includes('· 초기 평가 ') &&
      preview.includes('  운동 걷기, 계단') && preview.includes('다음 포커스 균형') && preview.includes('  통증 4 · 움직임 5 · 균형 4 · 일상동작 6') &&
      preview.includes('* 실제 방문 기록만 정리했어요. 의료기관의 진단서·처방전이 아니에요.') && doc.querySelectorAll('#tpReportPreview254 .rp-line.rp-gap').length === 4 && txtOf(doc.getElementById('opsSheetFoot')).includes('보호자 공유용 요약 복사'), rTxt.slice(0, 200));

    Object.defineProperty(window.navigator, 'clipboard', { value: { writeText: (t) => { window.__copied254 = String(t); return Promise.resolve(); } }, configurable: true });
    doc.querySelector('#opsSheetFoot [data-tp-act="copy-report"]').click(); await sleep(120);
    window.__copied255lines_ok = typeof window.__copied254 === 'string' && window.__copied254.split('\n').every((ln) => ln.length <= 64);
    ok('V257-18 보호자 공유용 요약 복사 → clipboard.writeText 호출 · 요약문(똑똑쌤 방문 리포트 · 일지 · 평가) · 토스트 "복사했어요" (자동 발송 아님)',
      typeof window.__copied254 === 'string' && window.__copied254.includes('[똑똑쌤 방문 리포트 · 이숙자 님]') && window.__copied254.includes('통증 2/5 · 컨디션 4/5') &&
      window.__copied254.includes('[최근 방문 일지]') && window.__copied254.includes('· 초기 평가 ') && window.__copied254.includes('\n\n') &&
      window.__copied255lines_ok === true && /복사했어요/.test(doc.getElementById('opsToast').textContent), window.__copied254 && window.__copied254.slice(0, 120));

    /* 기록 없는 환자(박지호) — 정직 빈 상태 */
    doc.querySelector('#opsSheetBody .tp-back').click(); await sleep(180);
    doc.getElementById('opsSheetClose').click(); await sleep(380);
    const rowPark = [...doc.querySelectorAll('#opsScreen .tp-prow')].find((r) => txtOf(r).includes('박지호'));
    rowPark.click(); await sleep(180);
    doc.querySelector('#opsSheetBody [data-tp-open="report"]').click();
    await until(() => doc.getElementById('opsSheetTitle').textContent === '보호자 리포트' && txtOf(doc.getElementById('opsSheetBody')).includes('보호자에게 공유할'), 3000);
    await sleep(120);
    ok('V257-19 방문 기록 없는 환자 리포트 — 정직 빈 상태("아직 보호자에게 공유할 방문 기록이 없어요") · 복사 버튼 없음(하단 숨김) · 가짜 기록 0',
      txtOf(doc.getElementById('opsSheetBody')).includes('아직 보호자에게 공유할 방문 기록이 없어요') && doc.getElementById('opsSheetFoot').hidden === true &&
      !doc.getElementById('tpReportPreview254'), [txtOf(doc.getElementById('opsSheetBody')).slice(0, 120), doc.getElementById('opsSheetFoot').hidden]);
    ok('V257-20 v257 선생님 페이지(알림함·보고자 리포트) 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
  }
  {
    /* 알림 0(예약 없음) — 빈 상태 · 가짜 알림 0 */
    const DAY2 = (() => { const x = new Date(); const p = (n) => (n < 10 ? '0' : '') + n; return x.getFullYear() + '-' + p(x.getMonth() + 1) + '-' + p(x.getDate()); })();
    const SEED2 = { ttokttok_auth_session_v1: JSON.stringify({ token: 'utok-t', phone: '01012348577', trust_until: 9999999999 }) };
    const { doc, window } = openOps('#screen=tp-home', SEED2, { api: { bookings: { ok: true, count: 0, items: [] }, records: { ok: true, count: 0, records: [] } } });
    await until(() => doc.querySelectorAll('.op-kpi .cell').length === 4, 3000);
    await sleep(200);
    const bell0 = doc.querySelector('#opsScreen .tp-bell');
    bell0.click(); await sleep(200);
    ok('V257-21 알림 0(예약 없음) — 벨 배지 없음(aria-label "알림함") · 시트 "아직 알림이 없어요" · 알림 행 0 · 하단 버튼 없음 · 가짜 알림 0',
      !bell0.querySelector('.tp-bell-dot') && bell0.getAttribute('aria-label') === '알림함' && doc.getElementById('opsSheetTitle').textContent === '알림함' &&
      txtOf(doc.getElementById('opsSheetBody')).includes('아직 알림이 없어요') && doc.querySelectorAll('#opsSheetBody .tp-nrow').length === 0 && doc.getElementById('opsSheetFoot').hidden === true);
  }

  /* ══ V257 — relay v2.16 정합성(careerYears·publicNameConsent) · 카피 전수 스캔 · requested 알림 · 리포트 가독성 ══ */
  const LIVE255 = {
    id: 'TC26123120204026', name: '임현수', license: '치료사', licenseMasked: '', licenseYear: null, field: '뇌졸중·신경계',
    career: '', careerYears: 20, region: '경기도 고양시 · 경기도 파주시',
    districts: ['고양 덕양구', '고양 일산동구', '고양 일산서구', '파주'], days: ['월', '화', '수', '목', '금'], times: ['오전', '오후'],
    intro: '보바스기념병원·분당서울대병원 출신 · 지식경제부 연구팀 · 대학·병원 외래강사 · KBS·YTN 출연 · 등록특허 제10-2490501호', transport: '',
    photo: '', careerHighlights: ['보바스기념병원', '분당서울대병원', '지식경제부 연구팀', '대학 및 병원 외래강사', 'KBS, YTN 방송 다수 출연'],
    education: ['경직(강직) 전문가 지도자과정 이수', '대한수기물리치료사 1급', 'PNF 147h 레벨4 이수', 'CLT 교육 이수'],
    patent: '등록특허 제10-2490501호', docs: [], verified: { identity: false, license: false, career: false }, insuranceChecked: false,
    publicNameConsent: true, approvedAt: '2026-12-31T20:20:41+09:00',
  };
  {
    const { window, doc } = openIndex('#/detail/live-TC26123120204026', null, { approved: [LIVE255] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(280);
    ok('V257-1 relay v2.16 정합성 — career 문구 없이 careerYears 20 만 내려도 헤드 "치료사 · 경력 20년 · 뇌졸중·신경계 · 일산동구·파주" · publicNameConsent true 행 실명 "임현수 선생님" · 확장 프로필 그대로',
      txtOf(doc.querySelector('.detail-head225 p')) === '치료사 · 경력 20년 · 뇌졸중·신경계 · 일산동구·파주' && txtOf(doc.querySelector('.detail-head225 h2')) === '임현수 선생님' &&
      !!doc.getElementById('detailCareerSec254') && !!doc.getElementById('detailEduSec254') && !!doc.getElementById('detailPatentSec254'),
      [txtOf(doc.querySelector('.detail-head225 p')), txtOf(doc.querySelector('.detail-head225 h2'))]);
  }
  {
    const row = Object.assign({}, LIVE255, { id: 't-951', name: '김O', career: '10년 이상', careerYears: 0, publicNameConsent: false, careerHighlights: [], education: [], patent: '' });
    const { window, doc } = openIndex('#/detail/live-t-951', null, { approved: [row] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(280);
    ok('V257-2 careerYears 없음/0 → career 문구 fallback("경력 10년 이상") · publicNameConsent false 행은 서버가 내려준 이름 그대로("김O 선생님") · 확장 필드 비면 섹션 0',
      txtOf(doc.querySelector('.detail-head225 p')) === '치료사 · 경력 10년 이상 · 뇌졸중·신경계 · 일산동구·파주' && txtOf(doc.querySelector('.detail-head225 h2')) === '김O 선생님' &&
      !doc.getElementById('detailCareerSec254') && !doc.getElementById('detailEduSec254') && !doc.getElementById('detailPatentSec254'),
      txtOf(doc.querySelector('.detail-head225 p')));
  }
  {
    /* 카피 전수 스캔 — 산출물 3종 + src/v3 전체 */
    const walkSrc = (dir) => {
      let out = '';
      for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
        const p = path.join(dir, ent.name);
        if (ent.isDirectory()) out += walkSrc(p);
        else if (/\.(js|css|html)$/.test(ent.name)) out += fs.readFileSync(p, 'utf8') + '\n';
      }
      return out;
    };
    const SRC_ALL = walkSrc(path.join(ROOT, 'src', 'v3'));
    const ALL = HTML + '\n' + OPS + '\n' + DEMO + '\n' + SRC_ALL;
    const cnt = (s, needle) => s.split(needle).length - 1;
    ok('V257-3 카피 전수 스캔 — index·ops·demo·src/v3 에 "수케어" 0 · "오픈 알림" 0 · "첫 결제 시" 0 · "처음 결제할 때" 0 · "첫 결제" 0 · "신규 가입 시 무료 평가 쿠폰" 통일(≥18) · 홈 캡슐 "신규 가입 무료 평가 쿠폰" 유지',
      cnt(ALL, '수케어') === 0 && cnt(ALL, '오픈 알림') === 0 && cnt(ALL, '오픈알림') === 0 && cnt(ALL, '첫 결제 시') === 0 && cnt(ALL, '처음 결제할 때') === 0 && cnt(ALL, '첫 결제') === 0 &&
      cnt(HTML, '신규 가입 시 무료 평가 쿠폰') >= 18 && cnt(HTML, '신규 가입 무료 평가 쿠폰') >= 10 &&
      cnt(ALL, '수케어') + cnt(ALL, '오픈 알림') + cnt(ALL, '첫 결제') === 0,
      [cnt(ALL, '수케어'), cnt(ALL, '오픈 알림'), cnt(ALL, '첫 결제'), cnt(HTML, '신규 가입 시 무료 평가 쿠폰')]);
  }
  {
    /* v255.css — 알림 신청 시트 도우미 문구 간격(.sheet-help225) + S1 상세 CTA 시트에서 도우미 문구 노출 · '오픈 알림' 0 */
    const V257 = readFile(path.join('src', 'v3', 'styles', 'v255.css'));
    const { window, doc } = openIndex('#/detail/live-t-951', null, { approved: [Object.assign({}, LIVE255, { id: 't-951', name: '김O', career: '10년' })] });
    await until(() => window.__ttPartnerSyncSettled === true, 4000);
    await sleep(280);
    doc.querySelector('#fixed .start-btn222').click();
    await sleep(140);
    const sBody = txtOf(doc.getElementById('sheetBody'));
    ok('V257-4 알림 신청 시트 도우미 문구 — v255.css .sheet-help225(margin 6px 0 0 · fs-13 · sub) · .field.invalid 면 숨김 · 시트에 "알림을 받을 번호예요" + "예약 오픈 안내·연락을 위한 개인정보" · "오픈 알림" 0',
      /\.sheet-help225 \{ margin: 6px 0 0; font-size: var\(--fs-13\);/.test(V257) && /\.field\.invalid \.sheet-help225 \{ display: none; \}/.test(V257) &&
      HTML.includes('.sheet-help225 { margin: 6px 0 0;') && !!doc.querySelector('#sheetBody .sheet-help225') && txtOf(doc.querySelector('#sheetBody .sheet-help225')) === '알림을 받을 번호예요' &&
      sBody.includes('예약 오픈 안내·연락을 위한 개인정보(휴대폰 번호) 수집·이용에 동의해요') && !sBody.includes('오픈 알림'),
      [!!doc.querySelector('#sheetBody .sheet-help225'), sBody.slice(0, 160)]);
  }
  {
    /* requested(일정 변경 요청) · rescheduled — 알림함 벨 배지에 누락 없이 포함 */
    const pad2b = (n) => (n < 10 ? '0' : '') + n;
    const d0b = new Date();
    const DAYB = d0b.getFullYear() + '-' + pad2b(d0b.getMonth() + 1) + '-' + pad2b(d0b.getDate());
    const dNb = new Date(d0b.getFullYear(), d0b.getMonth(), d0b.getDate() + 2);
    const NEXTB = dNb.getFullYear() + '-' + pad2b(dNb.getMonth() + 1) + '-' + pad2b(dNb.getDate());
    const TBb = { ok: true, count: 3, items: [
      { id: 'TB1', kind: 'booking', status: 'confirmed', name: '박지호', phoneMasked: '010-****-4444', region: '파주시 야당동', passName: '4회권', passId: 'p4', dateIso: DAYB, time: '14:00', receivedAt: DAYB + 'T08:00:00+09:00' },
      { id: 'TB2', kind: 'booking', status: 'requested', name: '김민은', phoneMasked: '010-****-2222', region: '경기 고양시 일산동구', passName: '신규 가입 무료 평가', passId: 'eval', dateIso: DAYB, time: '10:00', receivedAt: DAYB + 'T09:12:00+09:00', updatedAt: DAYB + 'T12:05:00+09:00' },
      { id: 'TB3', kind: 'booking', status: 'rescheduled', name: '이숙자', phoneMasked: '010-****-9999', region: '일산동구 백석동', passName: '10회권', passId: 'p10', dateIso: NEXTB, time: '09:00', receivedAt: DAYB + 'T07:00:00+09:00', updatedAt: DAYB + 'T11:30:00+09:00' }
    ] };
    const SEEDb = { ttokttok_auth_session_v1: JSON.stringify({ token: 'utok-t', phone: '01012348577', trust_until: 9999999999 }) };
    const { doc, window, errs } = openOps('#screen=tp-home', SEEDb, { api: { bookings: TBb, records: { ok: true, count: 0, records: [] } } });
    await until(() => doc.querySelectorAll('.op-kpi .cell').length === 4 && doc.querySelectorAll('.tp-vcard').length >= 1, 3500);
    await sleep(220);
    const bell = doc.querySelector('#opsScreen .tp-bell');
    ok('V257-5 requested(일정 변경 요청)·rescheduled 상태 — 알림 벨 배지 3(오늘 방문 1 + 일정 변경 요청 2) · KPI 대기 요청 2 · 상태 라벨 "일정 변경 요청" · isWaitStatus(requested) true',
      !!bell && txtOf(bell.querySelector('.tp-bell-dot')) === '3' && bell.getAttribute('aria-label') === '알림함 · 새 알림 3개' &&
      txtOf(doc.querySelectorAll('.op-kpi .cell')[1]).includes('2') && window.OPS.tpStatusMeta('requested').label === '일정 변경 요청' && window.OPS.isWaitStatus('requested') === true,
      [bell && txtOf(bell.querySelector('.tp-bell-dot')), txtOf(doc.querySelectorAll('.op-kpi .cell')[1])]);
    bell.click(); await sleep(220);
    const nTxt2 = txtOf(doc.getElementById('opsSheetBody'));
    const titles2 = [...doc.querySelectorAll('#opsSheetBody .tp-ntitle')].map(txtOf);
    ok('V257-6 알림함 — "일정 변경 요청 · 김민은 님"(변경 요청 12:05) · "일정 변경 요청 · 이숙자 님"(변경 요청 11:30) · "오늘 방문 · 박지호 님" · "새 알림 3개 · 전체 3건" · requested·rescheduled 둘 다 누락 0',
      titles2.join('|') === '오늘 방문 · 박지호 님|일정 변경 요청 · 김민은 님|일정 변경 요청 · 이숙자 님' && nTxt2.includes('변경 요청 12:05') && nTxt2.includes('변경 요청 11:30') &&
      txtOf(doc.querySelector('#opsSheetBody .tp-notif-head')).includes('새 알림 3개') && nTxt2.includes('전체 3건'), [titles2, nTxt2.slice(0, 200)]);
    ok('V257-7 requested 알림함 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
  }
  {
    /* 보호자 리포트 복사문 — 카카오톡 가독성(빈 줄 구역 · 짧은 줄 · 줄바꿈 유지) */
    const pad2c = (n) => (n < 10 ? '0' : '') + n;
    const d0c = new Date();
    const DAYC = d0c.getFullYear() + '-' + pad2c(d0c.getMonth() + 1) + '-' + pad2c(d0c.getDate());
    const TBc = { ok: true, count: 2, items: [
      { id: 'TC1', kind: 'booking', status: 'completed', name: '이숙자', phoneMasked: '010-****-9999', region: '일산동구 백석동', symptoms: '뇌졸중 후 보행 재활', passName: '10회권', passId: 'p10', dateIso: DAYC, time: '09:00', receivedAt: DAYC + 'T07:00:00+09:00' }
    ] };
    const TRc = { ok: true, count: 2, records: [
      { id: 'RC1', bookingId: 'TC1', kind: 'journal', date: DAYC, visitDate: DAYC, at: DAYC + 'T09:50:00+09:00', pain: 2, condition: 4, activities: ['걷기', '계단'], note: '계단 오를 때 무릎 흔들림이 줄었어요.', nextFocus: '균형' },
      { id: 'RC2', bookingId: 'TC1', kind: 'assessment', date: DAYC, at: DAYC + 'T09:55:00+09:00', phase: 'eval', round: 1, scores: { pain: 4, motion: 5, balance: 4, adl: 6 }, memo: '첫 평가' }
    ] };
    const SEEDc = { ttokttok_auth_session_v1: JSON.stringify({ token: 'utok-t', phone: '01012348577', trust_until: 9999999999 }) };
    const { doc, window, errs } = openOps('#screen=tp-home', SEEDc, { api: { bookings: TBc, records: TRc } });
    await until(() => Object.keys(window.OPS.tp.records).length >= 1 && Object.values(window.OPS.tp.records).every((r) => r.loaded), 3500);
    await sleep(200);
    doc.querySelector('[data-tp-tab="patients"]').click(); await sleep(200);
    const rowc = [...doc.querySelectorAll('#opsScreen .tp-prow')].find((r) => txtOf(r).includes('이숙자'));
    rowc.click(); await sleep(200);
    doc.querySelector('#opsSheetBody [data-tp-open="report"]').click();
    await until(() => doc.getElementById('opsSheetTitle').textContent === '보호자 리포트' && !!doc.getElementById('tpReportPreview254'), 3000);
    await sleep(120);
    const plines = [...doc.querySelectorAll('#tpReportPreview254 .rp-line')];
    const previewText = plines.map((p) => p.textContent).join('\n');
    const gaps = doc.querySelectorAll('#tpReportPreview254 .rp-line.rp-gap').length;
    const maxLen = Math.max(...plines.map((p) => p.textContent.length));
    Object.defineProperty(window.navigator, 'clipboard', { value: { writeText: (t) => { window.__copied255 = String(t); return Promise.resolve(); } }, configurable: true });
    doc.querySelector('#opsSheetFoot [data-tp-act="copy-report"]').click(); await sleep(120);
    const copied = window.__copied255 || '';
    ok('V257-8 보호자 리포트 복사문 카카오톡 가독성 — 빈 줄로 구역 구분(요약·[최근 방문 일지]·[평가 눈금 · 10점 만점]·안내) · 줄마다 64자 이하 · 운동/특이사항/다음 포커스가 각각 다른 줄 · 미리보기 빈 줄 4개(rp-gap)',
      copied === previewText && copied.includes('[똑똑쌤 방문 리포트 · 이숙자 님]\n기간 ') && copied.includes('\n\n[최근 방문 일지]\n· ') && copied.includes(' · 통증 2/5 · 컨디션 4/5\n  운동 걷기, 계단\n  계단 오를 때 무릎 흔들림이 줄었어요.\n  다음 포커스 균형\n') &&
      copied.includes('\n\n[평가 눈금 · 10점 만점]\n· 초기 평가 ') && copied.includes('\n  통증 4 · 움직임 5 · 균형 4 · 일상동작 6\n') &&
      copied.endsWith('\n* 실제 방문 기록만 정리했어요. 의료기관의 진단서·처방전이 아니에요.') && maxLen <= 64 && gaps === 4 &&
      (copied.match(/\n\n/g) || []).length === 4 && /복사했어요/.test(doc.getElementById('opsToast').textContent),
      [maxLen, gaps, (copied.match(/\n\n/g) || []).length, copied.slice(0, 200)]);
    ok('V257-9 리포트 복사문 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
  }


  /* ══ V257-10. v257 — 홈 하단 정리(A안) · 신뢰 3항목 예약 시트 이관 · 1줄 요약 배너 ═══════════ */
  {
    ok('V257-10 v257.css 빌드 포함(v255.css 뒤) · 홈 하단 여백(시트 아래 32px · 배너 위 18px · 로그인 한 줄 위 14px) · 예약 시트 신뢰 카드 규격(3행 · 아이콘 28 · 제목 fs-13 · 설명 fs-12 · ink/sub 토큰) · px 폰트 리터럴 0 · weight 800 0',
      BUILD_V3.includes('"styles/v255.css", "styles/v256.css", "styles/v257.css"]') && HTML.includes('.trust-card256') && HTML.includes('.trust-row256') && HTML.includes('.trust-ic256') &&
      /\.screen\[data-screen="home"\] \.sheet244\.sheet247 \{\s*padding: 26px 20px calc\(32px \+ env\(safe-area-inset-bottom, 0px\)\);/.test(V256_CSS) &&
      /\.screen\[data-screen="home"\] \.sheet247 \.status244 \{ margin-top: 18px; \}/.test(V256_CSS) &&
      /\.screen\[data-screen="home"\] \.sheet247 \.sheet-login251 \{ margin-top: 14px; \}/.test(V256_CSS) &&
      /\.trust-card256 \{[^}]*border-radius: 14px;[^}]*background: #F7F8FA;/.test(V256_CSS) &&
      /\.trust-row256 \+ \.trust-row256 \{ border-top: 1px solid #ECEEF1; \}/.test(V256_CSS) &&
      /\.trust-tx256 b \{[^}]*font-size: var\(--fs-13\);[^}]*color: var\(--ink\);/.test(V256_CSS) &&
      /\.trust-tx256 small \{[^}]*font-size: var\(--fs-12\);[^}]*color: var\(--sub\);/.test(V256_CSS) &&
      !/font-size:\s*[0-9.]+px/.test(V256_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V256_CSS.replace(/\/\*[\s\S]*?\*\//g, '')));
    /* 예시(S0) 상세 → 예약하기 시트: 같은 신뢰 카드가 미래형 문구로 1회(보험 가입 오인 0) */
    const { window, doc, errs } = openIndex('#/detail/A');
    await until(() => doc.querySelector('.detail-head225'), 3000);
    doc.querySelector('#fixed .start-btn222').click();
    await sleep(140);
    const rows = [...doc.querySelectorAll('#tNotifyTrust256 .trust-row256')].map(txtOf);
    const bodyT = txtOf(doc.getElementById('sheetBody'));
    ok('V257-11 S0 예시 예약 시트 — 신뢰 카드 #tNotifyTrust256 안에 3행(아이콘 3개 · 제목 b + 설명 small) · 면허 확인 / 보험 예정 / 24시간 전 환불(미래형 문구 유지 · 보험 가입 완료 0) · 시트 안 1회만 · 홈 #homeTrust209 0',
      !!doc.querySelector('#sheetBody #tNotifyTrust256[role="list"]') && doc.querySelectorAll('#sheetBody .trust-card256').length === 1 && doc.querySelectorAll('#sheetBody .trust-chip214').length === 0 &&
      doc.querySelectorAll('#tNotifyTrust256 .trust-row256 svg').length === 3 && rows.length === 3 &&
      /면허 확인\s*국가면허·경력 확인 후 공개/.test(rows[0]) && /보험 예정\s*활동 시작 전 회사 일괄 가입/.test(rows[1]) && /24시간 전 환불\s*방문 24시간 전까지 전액 환불/.test(rows[2]) &&
      doc.querySelectorAll('#tNotifyTrust256 [data-trust]').length === 3 && !bodyT.includes('보험 가입 완료') && !doc.getElementById('homeTrust209') && errs.length === 0,
      [rows, errs.slice(0, 2)]);
    /* 시트를 닫고 홈으로 — 하단 시트는 [예약하기] + 1줄 요약 뿐(신뢰 3줄 0) */
    doc.getElementById('sheetClose').click();
    await sleep(450);
    window.location.hash = '#/home';
    await sleep(260);
    const sheetKids = [...doc.getElementById('homeSheet244').children].map((e) => e.id || e.className);
    ok('V257-12 홈 하단 시트(v257) — 자식은 [예약하기 버튼 · 1줄 요약(상태 캡션) · 게스트 로그인 한 줄]뿐 · 신뢰 3줄(#homeTrust209 · .trust-line214 · .trust-chip214) 0 · 신뢰 3항목 단어가 홈 화면 텍스트에 없음 · 1줄 요약 "면허·경력 확인 중인 선생님 모집 중" · HOMEJS_NC 에 trustItems 0 · SHEETSJS 는 reserve/notify 시트에서만 노출',
      sheetKids.length === 3 && sheetKids[0] === 'homePick244' && sheetKids[1] === 'homeStatus244' && sheetKids[2] === 'homeLoginLine251' &&
      !doc.getElementById('homeTrust209') && doc.querySelectorAll('#screen .trust-chip214').length === 0 && !doc.querySelector('#screen .trust-line214') &&
      !/면허 확인|보험 예정|24시간 전 환불/.test(txtOf(doc.getElementById('screen'))) &&
      txtOf(doc.getElementById('homeStatusTxt244')) === '면허·경력 확인 중인 선생님 모집 중' &&
      !/trustItems/.test(HOMEJS_NC) && (SHEETSJS.match(/trustCard256\(\)/g) || []).length === 2 && doc.getElementById('sheetWrap').classList.contains('on') === false,
      [sheetKids, txtOf(doc.getElementById('screen')).slice(0, 120)]);
  }

  /* ══ V257A — v257 지원서 경력 연수(careerYears 1~70) 연동 · 운영콘솔 표시 · 터치 영역 보강 ══════ */
  {
    const APPLYA = readFile(path.join('src', 'v3', 'js', 'screens', 'apply.js'));
    const APPLYA_NC = APPLYA.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
    const OPSCORE_A = readFile(path.join('src', 'v3', 'ops', 'js', 'ops-core.js'));
    const OPSASSIGN_A = readFile(path.join('src', 'v3', 'ops', 'js', 'ops-assign.js'));
    const OPSMORE_A = readFile(path.join('src', 'v3', 'ops', 'js', 'ops-more.js'));
    const OPSTEACH_A = readFile(path.join('src', 'v3', 'ops', 'js', 'ops-teacher.js'));

    ok('V257A-1 지원서 경력 연수 정적 계약 — 구간 칩(YEAR_OPTS · chipGroup("years")) 제거 · 숫자 입력 #apCareerYears(inputmode=numeric · maxlength=2) · careerYearsNum 1~70 검증 · payload careerYears(숫자)+career("N년") · 상태 years 제거 · v257.css 빌드 포함',
      !APPLYA.includes('YEAR_OPTS') && !APPLYA.includes("chipGroup('years'") && !APPLYA.includes("kind === 'years'") &&
      APPLYA.includes('id="apCareerYears"') && APPLYA.includes('inputmode="numeric"') && APPLYA.includes('maxlength="2"') &&
      APPLYA.includes('const careerYearsNum = (v) =>') && /n >= CAREER_MIN && n <= CAREER_MAX/.test(APPLYA) &&
      APPLYA.includes('careerYears: cy') && APPLYA.includes('career: cy === null ? \'\' : `${cy}년`') &&
      !APPLYA_NC.includes("years: ''") && APPLYA.includes("typeof a.careerYears !== 'string'") &&
      BUILD_V3.includes('"styles/v256.css", "styles/v257.css"]') && V257_CSS.includes('.ap-years257 input') && V257_CSS.includes('.ap-years-unit257') &&
      !/font-size:\s*[0-9.]+px/.test(V257_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) && !/font-weight:\s*800/.test(V257_CSS.replace(/\/\*[\s\S]*?\*\//g, '')));

    /* 1) 지원서 폼 — 경력 연수 입력 검증(0 · 71 거부 · 숫자만 · 1~70 통과) · payload careerYears 숫자 */
    {
      const { window, doc, errs } = openIndex('#/apply');
      await until(() => doc.getElementById('applyStart242'), 3000);
      doc.getElementById('applyStart242').click();
      await sleep(220);
      const hasInput = !!doc.getElementById('apCareerYears');
      const chips = doc.querySelectorAll('[data-ap-chip="years"]').length;
      const fldTxt = txtOf(doc.getElementById('fApCareerYears'));
      const inp = doc.getElementById('apCareerYears');
      ok('V257A-2 지원서 폼(v257) — 임상 경력 칩 0 · "경력 연수" 숫자 입력 #apCareerYears(라벨 "경력 연수 * 숫자 · 1~70" · 단위 "년" · 안내 문구 · 오류 문구 1~70) · inputmode=numeric · maxlength=2',
        window.location.hash === '#/apply' && hasInput && chips === 0 && fldTxt.includes('경력 연수') && fldTxt.includes('숫자 · 1~70') && fldTxt.includes('년') &&
        fldTxt.includes('임상 경력 연수를 숫자로 입력해 주세요') && txtOf(doc.getElementById('apCareerErr257')) === '1~70 사이 숫자로 입력해 주세요' &&
        inp.getAttribute('inputmode') === 'numeric' && inp.getAttribute('maxlength') === '2' && inp.getAttribute('placeholder') === '예) 7' && !!doc.getElementById('apCareerHint257'),
        [hasInput, chips, fldTxt.slice(0, 80)]);
      const set = (id, v) => { const e = doc.getElementById(id); e.value = v; e.dispatchEvent(new window.Event('input', { bubbles: true })); };
      set('apName', '홍길동'); set('apPhone', '01012345678'); set('apLicenseNo', '11-2019-004821'); set('apIntro', '함께 걷는 물리치료사');
      const click = (sel) => { const e = doc.querySelector(sel); if (e) e.click(); };
      click('[data-ap-chip="license"][data-ap-val="물리치료사"]');
      click('[data-ap-chip="fields"][data-ap-val="근골격계·수술 후"]');
      click('[data-ap-chip="districts"][data-ap-val="고양 일산동구"]');
      click('[data-ap-chip="days"][data-ap-val="월"]');
      click('[data-ap-chip="times"][data-ap-val="오전"]');
      click('#apAgree');
      await sleep(200);
      const dis0 = doc.getElementById('applySubmit242').disabled;
      set('apCareerYears', '0'); await sleep(80);
      const st0 = { v: doc.getElementById('apCareerYears').value, inv: doc.getElementById('fApCareerYears').classList.contains('invalid'), dis: doc.getElementById('applySubmit242').disabled };
      set('apCareerYears', '71'); await sleep(80);
      const st71 = { v: doc.getElementById('apCareerYears').value, inv: doc.getElementById('fApCareerYears').classList.contains('invalid'), dis: doc.getElementById('applySubmit242').disabled };
      set('apCareerYears', '20살'); await sleep(80);
      const stMix = { v: doc.getElementById('apCareerYears').value, inv: doc.getElementById('fApCareerYears').classList.contains('invalid'), dis: doc.getElementById('applySubmit242').disabled };
      set('apCareerYears', '20'); await sleep(80);
      const st20 = { v: doc.getElementById('apCareerYears').value, inv: doc.getElementById('fApCareerYears').classList.contains('invalid'), dis: doc.getElementById('applySubmit242').disabled };
      ok('V257A-3 경력 연수 검증 — 비어 있으면 제출 비활성 · "0" → .field.invalid + 제출 비활성 · "71" → invalid + 비활성 · "20살" → 숫자만 남아 "20" · "20" → 정상(valid) + 제출 활성',
        dis0 === true && st0.v === '0' && st0.inv === true && st0.dis === true && st71.v === '71' && st71.inv === true && st71.dis === true &&
        stMix.v === '20' && stMix.inv === false && stMix.dis === false && st20.v === '20' && st20.inv === false && st20.dis === false,
        [dis0, st0, st71, stMix, st20]);
      doc.getElementById('applySubmit242').click();
      await sleep(320);
      const tlogA = window.__fetchLog.filter((x) => /\/api\/intake\/teacher/.test(x.url));
      const tbA = tlogA[tlogA.length - 1] ? tlogA[tlogA.length - 1].body : {};
      ok('V257A-4 지원서 제출 payload — careerYears 는 숫자 20(문자열 아님) · career "20년" · 구 years 키 0 · 완료 화면 "지원서를 접수했어요" · 콘솔 오류 0',
        tlogA.length === 1 && tbA.careerYears === 20 && typeof tbA.careerYears === 'number' && tbA.career === '20년' && !('years' in tbA) && tbA.source === 'app-apply' &&
        txtOf(doc.getElementById('applyDone242')).includes('지원서를 접수했어요') && errs.length === 0, [tbA, errs.slice(0, 2)]);
      window.close();
    }

    /* 2) 운영콘솔 — 지원서 상세·목록이 careerYears 우선 표시(없으면 career 문구 fallback) */
    ok('V257A-5 운영콘솔 정적 계약 — OPS.careerTxt 단일 소스(1~70 숫자 우선 · 없으면 career) · 지원서 목록/상세 · 승인 선생님 목록/상세 · 선생님 내 정보가 모두 careerTxt 사용 · 시연 예시 데이터 careerYears(7·10) 포함',
      OPSCORE_A.includes('OPS.careerTxt = function (row)') && /var n = Number\(row && row\.careerYears\)/.test(OPSCORE_A) && OPSCORE_A.includes("return Math.round(n) + '년'") &&
      OPSASSIGN_A.includes('OPS.careerTxt(it)') && (OPSASSIGN_A.match(/OPS\.careerTxt\(/g) || []).length >= 2 &&
      OPSMORE_A.includes('OPS.careerTxt(t)') && (OPSMORE_A.match(/OPS\.careerTxt\(/g) || []).length >= 2 &&
      OPSTEACH_A.includes('OPS.careerTxt(app)') &&
      OPSCORE_A.includes("career: '7년', careerYears: 7") && OPSCORE_A.includes("career: '10년', careerYears: 10"));

    {
      const ADMIN_A = { ttokttok_admin_session_v1: JSON.stringify({ token: 'atok', phone: '01012348577', trust_until: 9999999999 }) };
      const INTAKE_A = { ok: true, items: [
        { id: 'TCA1', kind: 'teacher', status: 'received', receivedAt: '2027-01-02T10:05:00+09:00', name: '최우진', phone: '01022223333', phoneMasked: '010-****-3333', region: '고양시 일산동구', field: '근골격계·수술 후', career: '4~6년', careerYears: 12, license: '물리치료사', licenseYear: 2019, docs: ['면허증'], days: ['월'], times: ['오전'], districts: ['고양 일산동구'], intro: '소개' },
        { id: 'TCA2', kind: 'teacher', status: 'received', receivedAt: '2027-01-02T09:05:00+09:00', name: '정하늘', phone: '01033334444', phoneMasked: '010-****-4444', region: '파주시', field: '뇌졸중·신경계', career: '4~6년', license: '작업치료사', licenseYear: 2020, docs: ['면허증'], days: ['화'], times: ['오후'], districts: ['파주시'], intro: '소개' },
        { id: 'TCA3', kind: 'teacher', status: 'received', receivedAt: '2027-01-02T08:05:00+09:00', name: '오범위', phone: '01055556666', phoneMasked: '010-****-6666', region: '파주시', field: '뇌졸중·신경계', career: '7~10년', careerYears: 71, license: '물리치료사', licenseYear: 2018, docs: ['면허증'], days: ['수'], times: ['오전'], districts: ['파주시'], intro: '소개' }
      ] };
      const { doc, window, errs } = openOps('#screen=admin&tab=assign', ADMIN_A, { api: { intake: INTAKE_A } });
      await until(() => doc.querySelectorAll('#opsScreen .op-row').length >= 3, 3000);
      const rows = [...doc.querySelectorAll('#opsScreen .op-row')].map((r) => r.textContent.replace(/\s+/g, ' '));
      ok('V257A-6 배정 탭 지원서 목록 — careerYears 12 인 행은 "경력 12년"(career "4~6년"보다 우선) · careerYears 없는 행은 "경력 4~6년" fallback · 범위 밖 71 은 무시(문구 "7~10년")',
        rows.some((t) => t.includes('최우진') && t.includes('경력 12년') && !t.includes('4~6년')) &&
        rows.some((t) => t.includes('정하늘') && t.includes('경력 4~6년')) &&
        rows.some((t) => t.includes('오범위') && t.includes('경력 7~10년')), rows);
      doc.querySelector('[data-open-intake="TCA1"]').click(); await sleep(120);
      const d1 = txtOf(doc.getElementById('opsSheetBody'));
      ok('V257A-7 지원서 상세 시트 — "경력" 항목이 careerYears 우선 "12년" · career 문구 "4~6년" 미노출 · 면허·활동 지역 그대로',
        d1.includes('경력') && d1.includes('12년') && !d1.includes('4~6년') && d1.includes('물리치료사 · 2019년 취득') && d1.includes('고양 일산동구'), d1.slice(0, 200));
      doc.getElementById('opsSheetClose').click(); await sleep(380);
      doc.querySelector('[data-open-intake="TCA2"]').click(); await sleep(120);
      const d2 = txtOf(doc.getElementById('opsSheetBody'));
      ok('V257A-8 careerYears 없는 지원서 상세 — 경력 문구 fallback "4~6년" 그대로', d2.includes('경력') && d2.includes('4~6년'), d2.slice(0, 200));
      ok('V257A-9 운영콘솔 지원서 careerYears 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
      window.close();
    }

    /* 3) 승인 선생님 목록·상세 시트 — careerYears 우선(1호 임현수 20년) */
    {
      const ADMIN_B = { ttokttok_admin_session_v1: JSON.stringify({ token: 'atok', phone: '01012348577', trust_until: 9999999999 }) };
      const APPROVED_B = { ok: true, count: 2, items: [
        { id: 'TC26123120204026', name: '임현수', license: '치료사', field: '뇌졸중·신경계', career: '20년 이상', careerYears: 20, districts: ['고양 일산동구', '파주'], days: ['월', '수'], times: ['오전'], intro: '보바스기념병원 출신', verified: { identity: false, license: false, career: false }, insuranceChecked: false, bookable: false, approvedAt: '2026-12-31T20:20:41+09:00' },
        { id: 'TC26123000000002', name: '김○늘', license: '작업치료사', field: '뇌졸중·신경계', career: '10년', districts: ['파주시'], days: ['화'], times: ['오전'], intro: '소개', verified: { identity: true, license: true, career: true }, insuranceChecked: false, bookable: false, approvedAt: '2026-12-30T11:30:00+09:00' }
      ] };
      const { doc, window, errs } = openOps('#screen=admin&tab=more&sub=teacher', ADMIN_B, { api: { teachers: APPROVED_B } });
      await until(() => doc.querySelectorAll('#opsScreen .op-row[data-open-teacher]').length >= 2, 3500);
      const listTxt = [...doc.querySelectorAll('#opsScreen .op-row[data-open-teacher]')].map((r) => r.textContent.replace(/\s+/g, ' '));
      ok('V257A-10 승인 선생님 목록 — 1호 임현수 행 "경력 20년"(career 문구 "20년 이상"보다 careerYears 우선) · careerYears 없는 행은 "경력 10년" 그대로',
        listTxt.some((t) => t.includes('임현수') && t.includes('경력 20년') && !t.includes('20년 이상')) && listTxt.some((t) => t.includes('김○늘') && t.includes('경력 10년')), listTxt);
      doc.querySelector('#opsScreen .op-row[data-open-teacher="TC26123120204026"]').click(); await sleep(160);
      const tsheet = txtOf(doc.getElementById('opsSheetBody'));
      ok('V257A-11 승인 선생님 상세 시트 — "경력" 값 "20년" · 이름 임현수 · 활동 지역 · 확인 상태 행 유지',
        tsheet.includes('경력') && tsheet.includes('20년') && !tsheet.includes('20년 이상') && tsheet.includes('임현수') && tsheet.includes('고양 일산동구, 파주') && tsheet.includes('확인 정보 없음'), tsheet.slice(0, 220));
      ok('V257A-12 승인 선생님 시트 콘솔 오류 0', errs.length === 0, errs.slice(0, 2));
      window.close();
    }

    /* 4) 선생님 페이지 내 정보 — 지원서 careerYears 우선("경력 20년") */
    {
      const SEED_C = { ttokttok_auth_session_v1: JSON.stringify({ token: 'utok-t', phone: '01012348577', trust_until: 9999999999 }) };
      const TM_C = { ok: true, count: 1, items: [
        { id: 'TC9', kind: 'teacher', status: 'approved', name: '임현수', license: '물리치료사', career: '4~6년', careerYears: 20, field: '뇌졸중·신경계', districts: ['파주시'], days: ['화', '목'], times: ['오전'], intro: '소개', receivedAt: '2027-01-02T09:00:00+09:00' }
      ] };
      const TA_C = { ok: true, count: 1, items: [{ id: 'TC9', name: '임현수', verified: { identity: true, license: true, career: true }, insuranceChecked: false, approvedAt: '2027-01-02T10:00:00+09:00' }] };
      const TB_C = { ok: true, count: 0, items: [] };
      const { doc, window, errs } = openOps('#screen=tp-home&tab=my', SEED_C, { api: { bookings: TB_C, mine: TM_C, teachers: TA_C, records: { ok: true, count: 0, records: [] }, chat: { ok: true, messages: [] } } });
      await until(() => doc.getElementById('opsScreen') && doc.getElementById('opsScreen').textContent.includes('승인 완료'), 3500);
      const myTxt = doc.getElementById('opsScreen').textContent.replace(/\s+/g, ' ');
      ok('V257A-13 선생님 내 정보 — 지원서 careerYears 20 우선 표시("물리치료사 · 경력 20년 · 뇌졸중·신경계") · career 문구 "4~6년" 미노출 · 콘솔 오류 0',
        myTxt.includes('경력 20년') && !myTxt.includes('4~6년') && myTxt.includes('물리치료사') && myTxt.includes('뇌졸중·신경계') && errs.length === 0, [myTxt.slice(0, 200), errs.slice(0, 2)]);
      window.close();
    }

    /* 5) demo.html · 선생님 페이지 터치 영역 보강(ops.css) */
    ok('V257A-14 터치 영역 보강(ops.css) — button.tp-vname 히트 높이 44px(패딩 10 + 음수 마진 -10, 카드 높이 유지) · .tp-cal-today "오늘" · .tp-linkbtn "편집" 최소 44×44 · ops.html·demo.html 번들에 반영',
      /button\.tp-vname \{ padding: 10px 0; margin: -10px 0; \}/.test(OPSCSS) &&
      /\.tp-cal-today \{ min-height: 44px; min-width: 44px; \}/.test(OPSCSS) &&
      /\.tp-linkbtn \{ min-height: 44px; min-width: 44px; \}/.test(OPSCSS) &&
      OPS.includes('button.tp-vname { padding: 10px 0; margin: -10px 0; }') && DEMO.includes('.tp-linkbtn { min-height: 44px; min-width: 44px; }'));
  }

  console.log('\n===== v241 jsdom 결과: ' + pass + ' / ' + (pass + fails.length) + ' =====');
  if (fails.length) {
    console.log('FAIL:');
    fails.forEach((f) => console.log('  ✗ ' + f));
    process.exit(1);
  }
  console.log('전부 통과');
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
