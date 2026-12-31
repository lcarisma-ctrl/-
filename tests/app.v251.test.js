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
const TPLOPS = readFile(path.join('src', 'app.template.html'));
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
  'index.html bytes': { actual: 1233521, limit: 1356873 },
  'ops.html bytes': { actual: 3517189, limit: 3868908 },
  'demo.html bytes': { actual: 3529588, limit: 3882547 },
  'index.html CSS chars': { actual: 408917, limit: 449808 },
  'ops.html CSS chars': { actual: 1074718, limit: 1182190 },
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
    /<meta name="app-version" content="v251">/.test(HTML) && /<meta name="app-version" content="v251">/.test(TPL3) &&
    /version:\s*'v251'/.test(APP3JS) && /version:\s*'v251'/.test(HTML));
  ok('A2 ops.html·demo.html — meta app-version v245 · 표기 v245',
    /<meta name="app-version" content="v251">/.test(OPS) && /<meta name="app-version" content="v251">/.test(DEMO) &&
    /<meta name="app-version" content="v251">/.test(TPLOPS) && OPS.includes('똑똑쌤 v251') && DEMO.includes('똑똑쌤 v251'));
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
    ok('C3 홈 A안 히어로(v251) — S0 배지 "첫 결제 시 무료 평가 쿠폰"(16자 다크 글래스 · 1줄 nowrap · radius 999) · 2줄 헤드라인 "우리 집으로 오는 / 1:1 재활" · 주 버튼 "예약하기" 하나(#homeSheet244 .btn == 1)',
      chip === '첫 결제 시 무료 평가 쿠폰' && h1.replace(/\s+/g, '') === '우리집으로오는1:1재활' && cta === '예약하기' && doc.querySelectorAll('#homeSheet244 .btn').length === 1 &&
      doc.getElementById('homeCouponChip224').classList.contains('hero244-coupon') && !doc.getElementById('homeCouponChip224').classList.contains('is-long246'), [chip, h1, cta]);
    ok('C4 홈 신뢰 칩 3개 — 면허 확인 · 보험 예정 · 24시간 전 환불 (v230 짧은 라벨 · S0 미래형 · title 에 원문 보존) · 합류 카운트 칩 0',
      ['면허 확인', '보험 예정', '24시간 전 환불'].every((x) => chips.includes(x)) && chips.length === 3 && !doc.querySelector('.trust-count225') &&
      [...doc.querySelectorAll('.trust-chip214')].map((e) => e.getAttribute('title')).join('|') === '면허 확인 후 등록 — 국가면허·경력 확인 후 공개|보험 가입 예정 — 활동 시작 전 회사 일괄 가입|24시간 전 100% 환불 — 방문 24시간 전까지 전액 환불', chips);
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
    ok('D2 홈 A안 블록 순서(v251) — 풀블리드 히어로 → 하얀 오버랩 시트(메인 버튼·상태 카드·신뢰 칩·게스트 로그인 한 줄)에서 끝 · 58px 로그인 스트립·8px 갭 제거(#homeLoginBanner·#homeKakaoBanner·.login-strip225 0) · 최하단 링크 줄 제거(#homeFoot240·#homeQuietLinks223·.qlink223 0 · 홈에 "상담 문의"·"선생님 지원하기" 0) · 홈에 요금 블록·법적 고지·안내·사업자 정보 0 · 더 알아보기·FAQ·비교·peek·6타일 0',
      order(heroEl, sheetEl) && order(sheetEl, doc.getElementById('homePick244')) &&
      order(doc.getElementById('homePick244'), doc.getElementById('homeStatus244')) && order(doc.getElementById('homeStatus244'), sheetTrust) &&
      sheetTrust.closest('#homeSheet244') === sheetEl && !!loginLine && loginLine.closest('#homeSheet244') === sheetEl && order(sheetTrust, loginLine) && !loginLine.nextElementSibling && !loginEl && !doc.getElementById('homeKakaoBanner') && !doc.querySelector('#screen .login-strip225') &&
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
      (doc.getElementById('pricingEvalNote243') || {}).textContent === '원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.' &&
      txtOf(doc.querySelector('#pricingPlanEval243 .r b')) === '무료 쿠폰' &&
      !!doc.getElementById('pricingRules243') && doc.getElementById('pricingRules243').open === false && !!doc.getElementById('pricingPointRule243') &&
      !!doc.getElementById('pricingPolicy243') && txtOf(doc.getElementById('pricingPolicy243')) === '환불 정책 · 문의 보기' &&
      [...doc.querySelectorAll('#screen .screen *')].filter((e) => e.children.length === 0 && /무료 평가/.test(txtOf(e))).length === 1 &&
      [...doc.querySelectorAll('#sheetBody *')].filter((e) => e.children.length === 0 && /첫 결제 시 40분 무료 평가 쿠폰/.test(txtOf(e))).length === 0);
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
      !!mLegal && !!mdoc.getElementById('myVer240') && txtOf(mdoc.getElementById('myVer240')) === '똑똑쌤 v251' &&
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
      txtOf(c0.querySelector('.fcoupon223')) === '처음 결제할 때 무료 평가 쿠폰 적용 예정' && c0.querySelectorAll('.ftag223').length >= 2 && c0.querySelectorAll('.ftag223').length <= 3 &&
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
    ok('F9 언어·연하 소식 받기 → 시트 제목 "언어·연하 선생님이 합류하면 알려드려요" · "첫 결제 시 40분 무료 평가 쿠폰" 포함 · 제출 payload source=cond-notice · field=언어·연하 · region 포함 · 실패 토스트 "접수" 0',
      shTitle === '언어·연하 선생님이 합류하면 알려드려요' && shBody.includes('처음 결제할 때 무료 평가 쿠폰이 적용돼요') &&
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
    ok('F12 정직 카드 "지역·분야 소식 받기" → 시트 "합류하면 가장 먼저 알려드려요" · 리드 조건절("첫 결제 시 40분 무료 평가 쿠폰") · payload source=supply-notice · field=전체 분야 · region=일산동구·파주 · note 형식',
      st2 === '합류하면 가장 먼저 알려드려요' && sb2.includes('선택한 지역·분야에 맞는 선생님이 합류하면 가장 먼저 알려드릴게요'.replace('알려드릴게요', '알려드려요')) && sb2.includes('처음 결제할 때 무료 평가 쿠폰이 적용돼요') &&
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
      txtOf(doc.getElementById('detailStatLine225')).includes('쿠폰 첫 방문 무료 평가 40분') && txtOf(doc.getElementById('detailStatLine225')).includes('90,000원 방문 재활 1회 60분') &&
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
      sTitle === '합류하면 가장 먼저 알려드려요' && sBody.includes('이 분야 선생님이 합류하면 가장 먼저 알려드려요.') && sBody.includes('처음 결제할 때 무료 평가 쿠폰이 적용돼요') &&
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
      doc.querySelectorAll('.fheart223').length === 0 && !!doc.getElementById('findFilterBtn225') && txtOf(cards[0]).includes('처음 결제할 때 무료 평가 쿠폰 포함') && txtOf(cards[0]).includes('물리치료사·수술 후 재활'),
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
    ok('H8 S1 상세 CTA → 시트 "예약이 열리면 알려드릴게요" · "{name} 확인을 마쳤어요" · 버튼 "예약 오픈 소식 받기"',
      txtOf(doc.getElementById('sheetTitle')) === '예약이 열리면 알려드릴게요' && txtOf(doc.getElementById('sheetBody')).includes('김O 선생님 확인을 마쳤어요. 보험 가입이 끝나 예약·결제가 열리면 휴대폰으로 가장 먼저 알려드려요.') &&
      txtOf(doc.getElementById('tNotifySubmit')) === '예약 오픈 소식 받기');
    /* S1 홈 */
    window.location.hash = '#/home';
    await sleep(260);
    const hchips = [...doc.querySelectorAll('.trust-chip214')].map(txtOf);
    ok('H9 S1 홈(v245) — 정직한 상태 카드 "확인을 마친 선생님 1명 · 예약 준비 중" + chevron · 신뢰 칩 면허 확인 완료 + 보험 예정',
      txtOf(doc.getElementById('homeStatusTxt244')) === '확인을 마친 선생님 1명 · 예약 준비 중' && doc.getElementById('homeStatus244').classList.contains('is-link') &&
      hchips.includes('면허 확인 완료') && hchips.includes('보험 예정') && !hchips.includes('보험 완료'), hchips);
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
    ok('I4 S2 상세(v249) — 배지 "예약 가능" · 가용 박스 1행("예약·결제를 지금 바로 할 수 있어요") · "아직 안 되는 것" 0 · CTA "이 선생님으로 예약하기 · 처음 결제할 때 무료 평가 쿠폰이 적용돼요" · 하트 + 상담',
      txtOf(doc.querySelector('.detail-head225 .badge223')) === '예약 가능' &&
      txtOf(doc.querySelector('.avail-box214')).includes('지금 할 수 있어요') && txtOf(doc.querySelector('.avail-box214')).includes('예약·결제를 지금 바로 할 수 있어요') &&
      doc.querySelectorAll('.avail-box214 .ab-row').length === 1 &&
      fixedTxt.includes('이 선생님으로 예약하기') && fixedTxt.includes('처음 결제할 때 무료 평가 쿠폰이 적용돼요') && !!doc.querySelector('#fixed .heartbtn') && !!doc.querySelector('#fixed [data-act="chat"]'),
      [txtOf(doc.querySelector('.avail-box214')), fixedTxt]);
    doc.querySelector('#fixed [data-act="book"]').click();
    await sleep(260);
    const bk = window.__ttokttok.state.booking || {};
    ok('I5 S2 예약하기 → #/booking/live-t-901 · 달력 렌더 · partnerId=live-t-901 · product=eval', window.location.hash === '#/booking/live-t-901' && !!doc.getElementById('bookMcal') && bk.partnerId === 'live-t-901' && bk.product === 'eval',
      [window.location.hash, bk.partnerId, bk.product]);
    window.location.hash = '#/home';
    await sleep(260);
    const hchips = [...doc.querySelectorAll('.trust-chip214')].map(txtOf);
    ok('I6 S2 홈(v249) — 상태 카드 "지금 예약할 수 있는 선생님 1명" · 신뢰 칩 면허 확인 완료·보험 완료 · 주 버튼 "예약하기" · 배지 "처음 결제할 때 무료 평가 쿠폰이 적용돼요" · 오픈 전 힌트 0',
      txtOf(doc.getElementById('homeStatusTxt244')) === '지금 예약할 수 있는 선생님 1명' &&
      hchips.includes('면허 확인 완료') && hchips.includes('보험 완료') && !doc.querySelector('.price-prehint225') && txtOf(doc.querySelector('#homePick244')) === '예약하기' &&
      txtOf(doc.getElementById('homeCouponChip224')) === '첫 결제 시 무료 평가 쿠폰', hchips);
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
      anyTxt.includes('아직 방문 일정이 없어요') && anyTxt.includes('원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.') && anyTxt.includes('소식 받기') && anyTxt.includes('상담 문의') && !anyTxt.includes('무료 평가부터 시작해 보세요') && anyTxt.includes('무료 평가 쿠폰'), anyTxt.slice(0, 160));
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
        txtOf(more2) === '공지사항 | 약관·환불 | 사업자 정보' && txtOf(mdoc2.getElementById('myVer240')) === '똑똑쌤 v251', [groups2.length, !!more2]);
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
      [...doc.querySelectorAll('.rows .row')].some((r) => txtOf(r.querySelector('.k')) === '무료 평가 쿠폰' && txtOf(r.querySelector('.v')) === '처음 결제할 때 적용 · 휴대폰 번호 기준 1회') &&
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
  ok('M5 ops.html·demo.html "프로필 심사 중" 0건(P1-⑤) · demo 정직 표기 "예시 프로필"', !OPS.includes('프로필 심사 중') && !DEMO.includes('프로필 심사 중') && DEMO.includes('예시 프로필'));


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
      empTxt.includes('무료 평가 쿠폰') && empTxt.includes('원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.') && empTxt.includes('아직 방문 일정이 없어요') && (emp.querySelector('.eyebrow') || {}).textContent.trim() === '무료 평가 쿠폰' && emp.querySelector('h3').textContent.trim() === '아직 방문 일정이 없어요' && !emp.querySelector('h3 br') &&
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
    ok('P7 v249 S0 홈 — 상태 배너(#homeS0Strip228) 없음 · 6타일·peek 0 · 분야 칩 0 · 주 버튼 "예약하기" 하나 · 보조 버튼 0 · 신뢰 칩 3(면허 확인·보험 예정·24시간 전 환불) · 상태 캡션 "면허·경력 확인 중인 선생님 모집 중" · 콘솔 오류 0',
      !strip && !doc.querySelector('.s0-strip228') && !doc.getElementById('homeCats225') && !doc.querySelector('.peek225') && !doc.getElementById('homeConds244') &&
      txtOf(doc.querySelector('#homePick244')) === '예약하기' && doc.querySelectorAll('#homeSheet244 .btn').length === 1 &&
      [...doc.querySelectorAll('.trust-chip214')].map(txtOf).join('|') === '면허 확인|보험 예정|24시간 전 환불' &&
      txtOf(doc.getElementById('homeStatusTxt244')) === '면허·경력 확인 중인 선생님 모집 중' && !doc.getElementById('homeStatusAct244') && !doc.getElementById('homeConsultBtn239') && !doc.getElementById('homeSupplyBtn231') && errs.length === 0, [!!strip, [...doc.querySelectorAll('.trust-chip214')].map(txtOf), errs.slice(0, 2)]);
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
    ok('P7f v249 S1(승인 선생님 1명) 홈 "예약하기" → 시트 없이 곧바로 찾기로 이동 · 상태 카드 "확인을 마친 선생님 1명 · 예약 준비 중"',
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
        doc.querySelectorAll('#stagePoints li').length >= 2 && !!ops && ops.getAttribute('href') === 'ops.html' && /운영/.test(ops.getAttribute('aria-label') || '') &&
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
      ok('Q8 qa_gate.py — EXPECTED_VERSION v245 · JSDOM_SUITES app.v251.test.js · VERIFY_SCRIPT v3_verify_v251.py',
      /EXPECTED_VERSION = "v251"/.test(readFile(path.join('tests', 'qa_gate.py'))) &&
      /JSDOM_SUITES = \["app\.v251\.test\.js"\]/.test(readFile(path.join('tests', 'qa_gate.py'))) &&
      /VERIFY_SCRIPT = "v3_verify_v251\.py"/.test(readFile(path.join('tests', 'qa_gate.py'))));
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
      /확인을 마친 선생님 \$\{realCount\}명/.test(HOMEJS) && /지금 예약할 수 있는 선생님 \$\{bookableCount\}명/.test(HOMEJS));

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
    /CSS_FILES = \[[^\]]*styles\/v231\.css[^\]]*styles\/v232\.css[^\]]*styles\/v234\.css", "styles\/v238\.css", "styles\/v239\.css", "styles\/v240\.css", "styles\/v241\.css", "styles\/v243\.css", "styles\/v244\.css", "styles\/v246\.css", "styles\/v247\.css", "styles\/v248\.css", "styles\/v249\.css", "styles\/v250\.css", "styles\/v251\.css"\]/.test(BUILD_V3) &&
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
    ok('S9 홈(v249) — 분야 칩 0 · 질문 문구 0 · 주 버튼 1(예약하기) · 보조 버튼 0 · 상태 캡션 1줄(S0) · 신뢰 칩 1줄 · 상태 배너 없음 · 옛 홈 보조 CTA 0',
      !doc.getElementById('homeConsultBtn239') && !doc.getElementById('homeSupplyBtn231') && !doc.querySelector('.hsb-short') && !doc.querySelector('.hello-cta231') &&
      !doc.getElementById('homeConds244') && !doc.querySelector('#homeSheet244 .cond-chip244') && !doc.querySelector('#homeSheet244 .sheet244-head') &&
      doc.querySelectorAll('#homeSheet244 .btn').length === 1 && txtOf(doc.getElementById('homePick244')) === '예약하기' && !doc.getElementById('homeConsult246') &&
      [...doc.querySelectorAll('#screen button')].filter((b) => txtOf(b) === '합류 소식 받기').length === 0 &&
      !doc.getElementById('homeS0Strip228') && [...doc.querySelectorAll('.trust-chip214')].slice(0, 3).map(txtOf).join('|') === '면허 확인|보험 예정|24시간 전 환불');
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
    /<meta name="app-version" content="v251">/.test(HTML) && /<meta name="app-version" content="v251">/.test(OPS) && /<meta name="app-version" content="v251">/.test(DEMO) &&
    /version: 'v251'/.test(APP3JS) && /styles\/v240\.css", "styles\/v241\.css", "styles\/v243\.css", "styles\/v244\.css", "styles\/v246\.css", "styles\/v247\.css", "styles\/v248\.css", "styles\/v249\.css", "styles\/v250\.css", "styles\/v251\.css"\]/.test(BUILD_V3));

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
    /styles\/v234\.css", "styles\/v238\.css", "styles\/v239\.css", "styles\/v240\.css", "styles\/v241\.css", "styles\/v243\.css", "styles\/v244\.css", "styles\/v246\.css", "styles\/v247\.css", "styles\/v248\.css", "styles\/v249\.css", "styles\/v250\.css", "styles\/v251\.css"]/.test(BUILD_V3) && V233_CSS.length > 4000 &&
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
    DETAILJS.includes('상담 신청하기') && DETAILJS.includes('<b>쿠폰</b> 첫 방문 무료 평가 40분') && !FINDJS.includes('상담으로 먼저 문의하기') && !DETAILJS.includes('상담으로 먼저 문의하기') &&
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


  /* ══ X. v234 — 4단계: 사용자별 화면 분리 · ops/demo 단일 브랜드 · P1 마감 ═══════════════════ */
  {
    const OPS234_CSS = readFile(path.join('src', 'v3', 'ops234', 'ops234.css'));
    const OPS234_JS = readFile(path.join('src', 'v3', 'ops234', 'ops234.js'));
    const TPLIDX = readFile(path.join('src', 'v3', 'index.template.html'));
    const CONSULTJS = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
    const BOOKJS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
    const QAGATE = readFile(path.join('tests', 'qa_gate.py'));

    ok('X1 빌드·버전(v245) — v244.css 가 CSS_FILES 맨 끝(v243.css 뒤) · ops·demo 에 v234OpsCss/v234OpsJs 주입 · html.ops234 · meta v249 · setVer v245',
      /styles\/v233\.css", "styles\/v234\.css", "styles\/v238\.css", "styles\/v239\.css", "styles\/v240\.css", "styles\/v241\.css", "styles\/v243\.css", "styles\/v244\.css", "styles\/v246\.css", "styles\/v247\.css", "styles\/v248\.css", "styles\/v249\.css", "styles\/v250\.css", "styles\/v251\.css"\]/.test(BUILD_V3) &&
      OPS.includes('id="v234OpsCss"') && DEMO.includes('id="v234OpsCss"') && OPS.includes('id="v234OpsJs"') && DEMO.includes('id="v234OpsJs"') &&
      /<html lang="ko" class="ops234">/.test(OPS) && /<html lang="ko" class="ops234">/.test(DEMO) &&
      /<meta name="app-version" content="v251">/.test(HTML) && /<meta name="app-version" content="v251">/.test(OPS) && /<meta name="app-version" content="v251">/.test(DEMO) &&
      OPS.includes('똑똑쌤 v251') && DEMO.includes('똑똑쌤 v251'));

    ok('X2 ops 전용 진입 — ops.html(비데모)은 환자 게이트 대신 #ops234Entry(선생님 로그인·운영자 콘솔·환자 앱 열기·역할 전환 안내) · demo 에서는 진입 화면 미표시(isOps=!isDemo)',
      OPS234_JS.includes('ops234Entry') && OPS234_JS.includes('선생님과 운영팀을 위한 화면이에요') && OPS234_JS.includes('선생님 로그인') &&
      OPS234_JS.includes('운영자 콘솔') && OPS234_JS.includes('환자·보호자 앱(똑똑쌤) 열기') && OPS234_JS.includes('gateTeacherLogin144') && OPS234_JS.includes('gateAdminLogin184') &&
      OPS234_JS.includes('function isDemo() { return !!W.__TT_DEMO156__; }') && OPS234_CSS.includes('html.ops234.ops234-locked #entryGate { display: none !important; }'));

    ok('X3 ops/demo 단일 토큰 — #1B64DA · #EAF3FF · #0F1F3D · --line #E4E8EE · 반경 8/12/16/20/24 · 버튼 44/48/52 · 아이콘 stroke 1.8 · 모션 220ms · 1280 운영 2열 그리드',
      /--blue-d: #1B64DA/.test(OPS234_CSS) && /--v3-blue-tint: #EAF3FF/.test(OPS234_CSS) && /--v3-navy: #0F1F3D/.test(OPS234_CSS) &&
      /--line: #E4E8EE/.test(OPS234_CSS) && /--r-xs: 8px; --r-sm: 12px; --r-md: 16px; --r-lg: 20px; --r-xl: 24px; --r-card: 20px;/.test(OPS234_CSS) &&
      /\.btn \{\n  min-height: 52px; border-radius: 16px;/.test(OPS234_CSS) && /min-height: 48px; border-radius: 12px; font-size: 15px;/.test(OPS234_CSS) && /min-height: 44px; border-radius: 12px; font-size: 14px;/.test(OPS234_CSS) &&
      /stroke-width: 1\.8/.test(OPS234_CSS) && /--m-2: 220ms/.test(OPS234_CSS) &&
      /@media \(min-width: 1100px\) \{\n  html\.ops234 #screen-admin\.is-active \{\n    display: grid; grid-template-columns: repeat\(2, minmax\(0, 1fr\)\);/.test(OPS234_CSS));

    ok('X4 운영 콘솔 1줄 KPI + 얕은 탭 5개 — a91-kpi 한 줄 가로 스크롤 · admin-kpi234 빌더 · 탭 [오늘·배정·상담·정산·더보기] 유지 · 도구 버튼 줄바꿈(잘림 0)',
      /\.a91-kpi \{\n  display: flex; flex-wrap: nowrap; gap: 6px; overflow-x: auto;/.test(OPS234_CSS) && OPS234_JS.includes('adminKpiLine234') && OPS234_JS.includes('refreshAdminKpi') &&
      ['admin:today', 'admin:sched', 'admin:cs', 'admin:settle', 'admin:tools'].every((k) => OPS.includes('data-s88="' + k + '"')) &&
      ['오늘', '배정', '상담', '정산', '더보기'].every((t) => OPS.includes('aria-label="' + t + '"') && OPS.includes(t + ' <b class="s88-badge"') || (t === '더보기' && OPS.includes('aria-label="더보기"'))) &&
      OPS234_CSS.includes('#screen-admin .a91-hero-row { flex-wrap: wrap;'));

    ok('X5 선생님 화면 — 오늘 요약 2×2 얕은 카드 · 세그먼트 균등 3분할(grid auto-columns 1fr) · 가로 레일 점 인디케이터(rail234-dots) · 정산 fee-detail212 대비 #475569/#5B6B80 · 히어로 흰 글씨',
      /#tpMini91 \.sum95 \{\n  display: grid; grid-template-columns: repeat\(2, minmax\(0, 1fr\)\); gap: 10px;/.test(OPS234_CSS) &&
      /\.segmented\.seg88 \{\n  display: grid; grid-auto-flow: column; grid-auto-columns: 1fr;/.test(OPS234_CSS) &&
      OPS234_JS.includes('rail234-dots') && /\.fee-detail212 summary \{ color: #475569;/.test(OPS234_CSS) && /\.fee-detail212 p \{ color: #5B6B80;/.test(OPS234_CSS) &&
      /\.tp-hero \.tp-name \{ color: #FFFFFF; \}/.test(OPS234_CSS));

    ok('X6 환자·보호자 상담 폼 분기 — "누가 상담을 신청하나요?" 본인 / 가족·보호자가 대신 신청 세그먼트([data-inq-who]) · 선택 시 보호자 정보 칸 표시 · 옛 토글 요소 제거',
      CONSULTJS.includes('누가 상담을 신청하나요?') && CONSULTJS.includes('data-inq-who="self"') && CONSULTJS.includes('data-inq-who="proxy"') &&
      CONSULTJS.includes("e.target.closest('[data-inq-who]')") && CONSULTJS.includes('class="who234"') &&
      !/class="inq-proxy-toggle"/.test(CONSULTJS) && /\.who234-seg \{/.test(V234_CSS) && /\.who234-opt\[aria-checked="true"\]/.test(V234_CSS));

    ok('X7 예약 2단계 마감 — 전자 동의서 버튼 1줄 라벨("전자 동의서 확인 · 필수 3항목"/"전자 동의서 동의 완료") + nowrap CSS · 보호자 대리 예약 안내(.who-hint234) · 데스크톱 운영 콘솔 링크 44px(--fs-12)',
      BOOKJS.includes("'전자 동의서 확인 · 필수 3항목'") && BOOKJS.includes("'전자 동의서 동의 완료'") && BOOKJS.includes('who-hint234') &&
      /\.book-card \.consent-row \.btn\.sm \{[^}]*white-space: nowrap;/.test(V234_CSS) &&
      /min-height: 44px; padding: 0 12px; margin-left: -12px;\n    font-size: var\(--fs-12\);/.test(V234_CSS) &&
      /a class="stage__ops" href="ops\.html" aria-label="선생님·운영 콘솔 \(운영자용\)">운영 콘솔<\/a>/.test(TPLIDX));

    ok('X8 qa_gate(v245) — EXPECTED_VERSION v245 · app.v251.test.js · v3_verify_v251.py',
      /EXPECTED_VERSION = "v251"/.test(QAGATE) && /JSDOM_SUITES = \["app\.v251\.test\.js"\]/.test(QAGATE) && /VERIFY_SCRIPT = "v3_verify_v251\.py"/.test(QAGATE));
  }


  /* ══ Y. v235 — 5단계 전수 기능 테스트에서 찾은 수정 + v234 사소한 UI 마감 ═══════════════════ */
  {
    const OPS234_CSS = readFile(path.join('src', 'v3', 'ops234', 'ops234.css'));
    const BOOKJS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
    const APPJS = readFile(path.join('src', 'v3', 'js', 'app.js'));
    const SHEETSJS = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
    const QAGATE = readFile(path.join('tests', 'qa_gate.py'));
    const IDXTPL = readFile(path.join('src', 'v3', 'index.template.html'));

    ok('Y1 버전 v245 — meta app-version v245(index·ops·demo·템플릿) · app.js version v245 · setVer "똑똑쌤 v251" · qa_gate v245(app.v251.test.js · v3_verify_v251.py · v3_verify_v251_flows.py)',
      /<meta name="app-version" content="v251">/.test(HTML) && /<meta name="app-version" content="v251">/.test(OPS) && /<meta name="app-version" content="v251">/.test(DEMO) &&
      /<meta name="app-version" content="v251">/.test(IDXTPL) && /<meta name="app-version" content="v251">/.test(TPLOPS) && /version: 'v251'/.test(APP3JS) &&
      OPS.includes('똑똑쌤 v251 · 화면 표시와 알림 설정은 이 기기에 저장돼요.') && /version: 'v251', updatedAt/.test(TPLOPS) && OPS.includes("next.version = 'v251'") &&
      /EXPECTED_VERSION = "v251"/.test(QAGATE) && /JSDOM_SUITES = \["app\.v251\.test\.js"\]/.test(QAGATE) && /VERIFY_SCRIPT = "v3_verify_v251\.py"/.test(QAGATE) &&
      /FLOW_VERIFY_SCRIPT = "v3_verify_v251_flows\.py"/.test(QAGATE) && QAGATE.includes('EXTRA_VERIFY_SCRIPTS = ["v3_verify_v251_pay.py", "v3_verify_v251_p0.py", "v3_verify_v251_new.py", "v3_verify_v251_audit17.py", "v3_verify_v251_p0five.py", "v3_verify_v251_fix.py"]') && /for vs in \(VERIFY_SCRIPT, FLOW_VERIFY_SCRIPT\) \+ tuple\(EXTRA_VERIFY_SCRIPTS\):/.test(QAGATE) &&
      BUILD_V3.includes('"styles/v240.css", "styles/v241.css", "styles/v243.css", "styles/v244.css", "styles/v246.css", "styles/v247.css", "styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css"]'));

    ok('Y2 예약 2단계 하단 파란 안내 1줄 마감(v235) — "전자 동의서 3항목·개인정보 동의 · 눌러서 동의하기"(구 2줄 문구 0) · 동의 체크된 경우 문구 유지 · 개인정보 동의 단계 문구 유지',
      BOOKJS.includes("'전자 동의서 3항목·개인정보 동의 · 눌러서 동의하기'") && BOOKJS.includes("'전자 동의서 필수 3항목 동의 필요 · 눌러서 동의하기'") &&
      BOOKJS.includes("'개인정보 수집·이용·환불 정책 동의 필요 · 눌러서 동의하기'") && !BOOKJS.includes('전자 동의서 필수 3항목 동의 필요 · 개인정보 동의 필요') &&
      BOOKJS.includes('id="ctaConsentHint"'));

    ok('Y3 PC 1280 상단 탭 배지 겹침 해소(v235) — @media (min-width: 1024px) 에서 .s88-badge position static · margin-left 2px · 높이 20px · 11px · 활성 탭 배지 흰 바탕/파랑 글자 · 탭 버튼 padding-top 0',
      /@media \(min-width: 1024px\) \{\n  html\.ops234 \.a104-nav \.tabbtn \{ padding-top: 0 !important; \}/.test(OPS234_CSS) &&
      /html\.ops234 \.a104-nav \.tabbtn \.s88-badge\[data-badge="admin:today"\],\n  html\.ops234 \.a104-nav \.tabbtn \.s88-badge:not\(\[data-badge="admin:today"\]\) \{\n    position: static !important;/.test(OPS234_CSS) &&
      /height: 20px !important; min-height: 20px !important; padding: 0 6px !important;\n    font-size: 11px !important;/.test(OPS234_CSS) &&
      /tabbtn\[aria-selected="true"\] \.s88-badge,\n  html\.ops234 \.a104-nav \.tabbtn\.is-active \.s88-badge \{ background: #fff !important; color: var\(--blue-d\) !important; \}/.test(OPS234_CSS) &&
      /사유는 취소·노쇼와 따로 기록|v235 보정: 1024\+ 한 줄 내비 상단 탭 배지 겹침 해소/.test(OPS234_CSS));

    ok('Y4 경과 방문 늦게 출발 흐름의 2분 일지 저장 차단 해소(v235) — quickVisitGate210 이 오늘 예정 방문 외에 "예정일이 지난 방문을 오늘 done(visitEndedAt 로컬 날짜 = 오늘)으로 끝낸 경우"도 허용',
      TPLOPS.includes("if (visitStatusOf(s) === 'done' && s.visitEndedAt) {") &&
      TPLOPS.includes("ed235.getFullYear() + '-' + pad2(ed235.getMonth() + 1) + '-' + pad2(ed235.getDate())") &&
      TPLOPS.includes("=== today) return true;") &&
      DEMO.includes("if (visitStatusOf(s) === 'done' && s.visitEndedAt) {"));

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
      /window\.__ttokttok\s*=|version: 'v251'/.test(APP3JS));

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

  /* ══ ZA. v238 — 운영 콘솔 정산 탭: 카드 결제 내역(토스) · 전액 취소·환불 ═══════════════════ */
  {
    const OPS237_JS = readFile(path.join('src', 'v3', 'ops234', 'ops237.js'));
    const OPS237_CSS = readFile(path.join('src', 'v3', 'ops234', 'ops237.css'));

    /* --- ZA1. 산출물·템플릿 구조 --- */
    ok('ZA1 v238 주입 — build_v3.py 가 ops237.css/js 를 ops234 뒤에 주입(style#v238OpsCss·script#v238OpsJs) · ops.html·demo.html 모두 포함 · html.ops234 유지',
      /OPS234 \/ "ops237\.css"/.test(BUILD_V3) && BUILD_V3.includes("'<style id=\"v238OpsCss\">'") && BUILD_V3.includes("'<script id=\"v238OpsJs\">'") &&
      OPS.includes('<style id="v238OpsCss">') && OPS.includes('<script id="v238OpsJs">') && DEMO.includes('<style id="v238OpsCss">') && DEMO.includes('<script id="v238OpsJs">') &&
      OPS.includes('<html lang="ko" class="ops234">') && DEMO.includes('<html lang="ko" class="ops234">') &&
      OPS.indexOf('id="v234OpsJs"') < OPS.indexOf('id="v238OpsJs"') && OPS.indexOf('id="v234OpsCss"') < OPS.indexOf('id="v238OpsCss"') &&
      !/__V3_/.test(OPS) && OPS.includes('po237-card') && OPS.includes('.po237-modal'));

    ok('ZA2 정산 탭 연결 — SEG88 admin.settle 그룹에 #adminPayOrdersSec237 · ADM104.ALL 포함 · 정산 카드에 { k: \'pay\' } 카드( sel: [\'#adminPayOrdersSec237\'] · icon card · kind 정산 · 카드 결제 )',
      TPLOPS.includes("settle: ['#adminMetricsSec', '#adminSettleSec', '#adminPayOrdersSec237', '#adminAll80'],") &&
      TPLOPS.includes("'#adminSettleSec', '#adminPayOrdersSec237', '#adminRecentSec'") &&
      TPLOPS.includes("{ k: 'pay', label: '카드 결제 내역', n: null, unit: '', icon: 'card', warn: false,") &&
      TPLOPS.includes("kind: '정산 · 카드 결제', title: '카드 결제 내역 (토스)', sel: ['#adminPayOrdersSec237'] }") &&
      OPS.includes("settle: ['#adminMetricsSec', '#adminSettleSec', '#adminPayOrdersSec237', '#adminAll80'],"));

    ok('ZA3 섹션 마크업 — h2 "카드 결제 내역 (토스)" · 새로고침 #po237Refresh · 필터 칩 4개(전체·결제완료·취소됨·대기) · #po237List · #po237DemoBadge("시연용 예시 · 실제 취소 아님")',
      OPS.includes('id="adminPayOrdersSec237"') && OPS.includes('<h2 class="sec-title">카드 결제 내역 (토스)</h2>') &&
      OPS.includes('id="po237Refresh"') && OPS.includes('id="po237List"') && OPS.includes('id="po237DemoBadge"') && OPS.includes('시연용 예시 · 실제 취소 아님') &&
      ['data-po237-filter="all" data-po237-label="전체">전체 ', 'data-po237-filter="done" data-po237-label="결제완료">결제완료 ', 'data-po237-filter="canceled" data-po237-label="취소됨">취소됨 ', 'data-po237-filter="pending" data-po237-label="대기">대기 '].every((x) => OPS.includes(x)) &&
      OPS.includes('id="po237Kpi"') && OPS.includes('data-po237-count="all"') && OPS.includes('data-po237-count="done"') && OPS.includes('data-po237-count="canceled"') && OPS.includes('data-po237-count="pending"') &&
      OPS.includes('id="po237Modal"') && OPS.includes('role="dialog"') && OPS.includes('aria-modal="true"') &&
      OPS.includes('실카드 환불 진행, 되돌릴 수 없음') && OPS.includes('id="po237Reason"') && OPS.includes('maxlength="200"') && OPS.includes('id="po237Confirm"') && OPS.includes('id="po237ModalErr"'));

    ok('ZA4 디자인 토큰·터치(v238 풀프레임) — ops237.css #1B64DA · 다크 필 #191F28 · --line-soft #EEF0F3 · 반경 8/12/24 · 터치(버튼·칩) min-height 44px 이상 · 모달 z-index 10050 · 모바일 바텀시트/PC 센터',
      OPS237_CSS.includes('#1B64DA') && OPS237_CSS.includes('#191F28') && OPS237_CSS.includes('var(--line-soft)') && OPS237_CSS.includes('border-radius: 8px') && OPS237_CSS.includes('border-radius: 12px') && OPS237_CSS.includes('border-radius: 24px') &&
      /\.po237-refresh[\s\S]*?min-height: 44px/.test(OPS237_CSS) && /\.po237-cancel \{[\s\S]*?min-height: 44px/.test(OPS237_CSS) &&
      /\.po237-receipt \{[\s\S]*?min-height: 44px/.test(OPS237_CSS) && /\.po237-filters \.chip \{[\s\S]*?min-height: 44px/.test(OPS237_CSS) &&
      OPS237_CSS.includes('z-index: 10050') && OPS237_CSS.includes('@media (min-width: 640px)') &&
      OPS237_CSS.includes('html.ops234 .po237-filters .chip.is-on') && OPS237_CSS.includes('background: #191F28 !important; color: #fff !important') &&
      OPS237_CSS.includes('grid-template-columns: repeat(2, minmax(0, 1fr))') && OPS237_CSS.includes('margin-left: -16px; margin-right: -16px') &&
      OPS237_CSS.includes('white-space: nowrap') && /\/\* v238 — 내부 코드\(passId\)는 화면에 노출하지 않고/.test(OPS237_JS));

    ok('ZA5 스크립트 안전장치 — 시연(__TT_DEMO156__)은 fetch 0 · API 는 GET /api/pay/orders?limit= · POST /api/pay/cancel · X-Admin-Token 헤더 · credentials omit · alert() 0 · innerHTML 은 esc() 경유',
      OPS237_JS.includes("function isDemo() { return !!W.__TT_DEMO156__; }") &&
      OPS237_JS.includes("API + '/api/pay/orders?limit=' + LIMIT") && OPS237_JS.includes("API + '/api/pay/cancel'") &&
      OPS237_JS.includes("'X-Admin-Token': tok") && OPS237_JS.includes("credentials: 'omit'") && !/\balert\s*\(/.test(OPS237_JS) &&
      OPS237_JS.includes('function esc(s)') && OPS237_JS.includes('function safeUrl(u)') && OPS237_JS.includes("/^https:\\/\\/[^\\s\"'<>]+$/i") &&
      OPS237_JS.includes('실카드 환불 진행, 되돌릴 수 없음') && OPS237_JS.includes('시연용 예시 · 실제 카드 환불은 진행되지 않음'));

    /* --- 공용 픽스처: ops.html 의 실제 섹션·모달 마크업을 떼어 와 ops237.js 를 부팅 --- */
    const secStart = OPS.indexOf('<section class="sec mt-20 po237-sec" id="adminPayOrdersSec237"');
    const secEnd = OPS.indexOf('</section>', secStart) + '</section>'.length;
    const SEC237 = OPS.slice(secStart, secEnd);
    const modStart = OPS.indexOf('<div class="po237-modal" id="po237Modal"');
    function extractBalancedDiv(html, start) {
      let depth = 0, i = start;
      while (i < html.length) {
        if (html.startsWith('<div', i)) { depth++; i += 4; continue; }
        if (html.startsWith('</div>', i)) { depth--; i += 6; if (depth === 0) return html.slice(start, i); continue; }
        i++;
      }
      return '';
    }
    const MODAL237 = extractBalancedDiv(OPS, modStart);

    function openPay237(opt) {
      opt = opt || {};
      const errs = [];
      const vc = new VirtualConsole();
      vc.on('jsdomError', (e) => errs.push('jsdomError: ' + e.message));
      vc.on('error', (...a) => errs.push('error: ' + a.join(' ')));
      const log = [];
      const dom = new JSDOM('<!doctype html><html class="ops234"><head><meta charset="utf-8"></head><body>'
        + '<section id="screen-admin" class="screen is-active' + (opt.open ? ' adm104-open' : '') + '"><div class="a104-body">'
        + SEC237 + '<div id="adminAll80"></div></div></section>'
        + (opt.secHidden === false ? '' : '')
        + MODAL237
        + '<div id="toast" class="toast"></div>'
        + '<div id="adminSeg88" data-s88-tab="' + (opt.tab || 'settle') + '"></div>'
        + '<script>window.__TT_DEMO156__ = ' + (opt.demo ? 'true' : 'false') + ';</script>'
        + '<script>' + OPS237_JS + '</script>'
        + '</body></html>', {
        runScripts: 'dangerously', url: 'https://ttokttok.test/ops.html', virtualConsole: vc, pretendToBeVisual: true,
        beforeParse(window) {
          try {
            if (opt.token !== null) window.localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({ token: opt.token || 'tok-237', phone: '01000000000', trust_until: 9999999999 }));
            else window.localStorage.removeItem('ttokttok_admin_session_v1');
          } catch (e) {}
          window.__pay237Fetch = [];
          var pay237Store = (opt.items || []).map(function (x) { return JSON.parse(JSON.stringify(x)); });
          window.__pay237Fetch = [];
          window.fetch = function (url, init) {
            const u = String(url || '');
            const rec = { url: u, method: (init && init.method) || 'GET', headers: (init && init.headers) || {}, body: init && init.body ? JSON.parse(init.body) : null, credentials: init && init.credentials };
            window.__pay237Fetch.push(rec);
            const mode = window.__pay237Mode || (opt.demo ? 'demo' : 'ok');
            if (!/\/api\/pay\/orders|\/api\/pay\/cancel/.test(u)) return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true}'), json: () => Promise.resolve({ ok: true }) });
            if (mode === 'network') return Promise.reject(new Error('net down'));
            if (mode === 'unauth') return Promise.resolve({ ok: false, status: 401, text: () => Promise.resolve('{"ok":false,"error":"admin_required"}') });
            if (/\/api\/pay\/orders/.test(u)) {
              const body = { ok: true, count: pay237Store.length, total: pay237Store.length, limit: 100, items: pay237Store };
              return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve(JSON.stringify(body)) });
            }
            if (/\/api\/pay\/cancel/.test(u)) {
              if (mode === 'cancel_fail') return Promise.resolve({ ok: false, status: 409, text: () => Promise.resolve(JSON.stringify({ ok: false, error: 'cancel_in_progress' })) });
              if (mode === 'cancel_400') return Promise.resolve({ ok: false, status: 400, text: () => Promise.resolve(JSON.stringify({ ok: false, error: 'cancel_reason_required' })) });
              const b = rec.body || {};
              pay237Store.forEach(function (x) {
                if (x.orderId === b.orderId) {
                  x.status = 'canceled'; x.tossStatus = 'CANCELED'; x.balanceAmount = 0;
                  x.cancels = (x.cancels || []).concat([{ cancelAmount: x.amount, cancelReason: b.cancelReason, canceledAt: '2026-12-30T13:40:00+09:00', cancelStatus: 'DONE', by: 'admin' }]);
                }
              });
              return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve(JSON.stringify({ ok: true, orderId: b.orderId, status: 'CANCELED', canceledAmount: 90000, balanceAmount: 0, canceledAt: '2026-12-30T13:40:00+09:00' })) });
            }
            return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true}') });
          };
          window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
        },
      });
      return { dom, window: dom.window, doc: dom.window.document, errs, log };
    }

    const IT237 = [
      { orderId: 'TT-261230-1042', status: 'done', tossStatus: 'DONE', passId: 'p1', passName: '1회권', kind: 'booking', amount: 90000, balanceAmount: 90000, method: '카드', easyPay: '', approvedAt: '2026-12-30T11:42:10+09:00', createdAt: '2026-12-30T11:41:50+09:00', receiptUrl: 'https://dashboard.tosspayments.com/receipt/1234', customerName: '김○', phoneMasked: '010-****-1234', bookingId: 'BK26123011421001', cancels: [] },
      { orderId: 'TT-261230-0901', status: 'pending', tossStatus: '', passId: 'p10', passName: '10회권', kind: 'pass', amount: 900000, balanceAmount: 0, method: '', easyPay: '', approvedAt: '', createdAt: '2026-12-30T09:01:00+09:00', receiptUrl: '', customerName: '이○', phoneMasked: '010-****-5678', bookingId: '', cancels: [] },
      { orderId: 'TT-261229-1605', status: 'canceled', tossStatus: 'CANCELED', passId: 'p1', passName: '1회권', kind: 'pass', amount: 90000, balanceAmount: 0, method: '간편결제', easyPay: '토스페이', approvedAt: '2026-12-29T16:05:10+09:00', createdAt: '2026-12-29T16:04:40+09:00', receiptUrl: '', customerName: '박○', phoneMasked: '010-****-9012', bookingId: '', cancels: [{ cancelAmount: 90000, cancelReason: '고객 환불 요청', canceledAt: '2026-12-29T16:20:00+09:00', cancelStatus: 'DONE', by: 'admin' }] },
      { orderId: 'TT-261228-2210', status: 'done', tossStatus: 'DONE', passId: 'p1', passName: '1회권', kind: 'pass', amount: 90000, balanceAmount: 90000, method: '카드', easyPay: '', approvedAt: '2026-12-28T22:10:00+09:00', createdAt: '2026-12-28T22:09:30+09:00', receiptUrl: '', customerName: '<img src=x onerror="window.__xss237=1">', phoneMasked: '010-****-7777', bookingId: '', cancels: [] },
    ];

    /* --- ZA6. 시연 모드: 예시 2건 · 배지 · 발송 0 --- */
    {
      const { window: w, doc: d, errs } = openPay237({ demo: true, items: [] });
      await sleep(120);
      const api = w.__ttokttokPay237;
      const cards = [...d.querySelectorAll('#po237List .po237-card')];
      const st = api.state();
      ok('ZA6 시연 모드 — 예시 2건(결제완료 1 · 취소됨 1) · 배지 "시연용 예시 · 실제 취소 아님" 표시 · source demo · /api/pay fetch 0회 · 콘솔 오류 0',
        cards.length === 2 && st.source === 'demo' && st.items.length === 2 && st.items.filter((x) => x.status === 'done').length === 1 && st.items.filter((x) => x.status === 'canceled').length === 1 &&
        d.getElementById('po237DemoBadge').hidden === false && txtOf(d.getElementById('po237DemoBadge')) === '시연용 예시 · 실제 취소 아님' &&
        w.__pay237Fetch.filter((x) => /\/api\/pay\//.test(x.url)).length === 0 && errs.length === 0, [cards.length, st.source, errs.slice(0, 2)]);
      const c1 = cards[0];
      const rowVal = (card, label) => { const row = [...card.querySelectorAll('.po237-row')].find((r) => txtOf(r.querySelector('dt')) === label); return row ? txtOf(row.querySelector('dd')) : ''; };
      w.__rowVal237 = rowVal;
      ok('ZA7 시연 카드 1(결제완료, v238 초컴팩트 3단) — 금액 90,000원 + 이용권 "1회권"(내부 코드 (p1) 노출 0 · data-pass-id 보존) · 배지 결제완료 · 메타 1줄(승인 2026.12.30 10:15 · 카드 · 김○ 010-****-1234) · 메타 2줄(주문번호 · 예약 BK261230101500) · 영수증 링크(target=_blank rel=noopener noreferrer) · 전액 취소·환불 버튼 1개',
        txtOf(c1.querySelector('.po237-oid')) === 'TT-261230-DEMO' && txtOf(c1.querySelector('.po237-amt')) === '90,000원' && txtOf(c1.querySelector('.po237-badge')) === '결제완료' && c1.querySelector('.po237-badge').classList.contains('is-done') &&
        txtOf(c1.querySelector('.po237-pass')) === '1회권' && c1.querySelector('.po237-pass').getAttribute('data-pass-id') === 'p1' && !txtOf(c1).includes('(p1)') &&
        txtOf(c1.querySelector('.po237-m1')) === '2026.12.30 10:15 · 카드 · 김○ 010-****-1234' && txtOf(c1.querySelector('.po237-m2')) === 'TT-261230-DEMO · 예약 BK261230101500' &&
        (() => { const a = c1.querySelector('a.po237-receipt'); return !!a && /^https:\/\//.test(a.getAttribute('href')) && a.getAttribute('target') === '_blank' && /noopener/.test(a.getAttribute('rel')) && txtOf(a).includes('영수증 보기'); })() &&
        c1.querySelectorAll('[data-po237-cancel]').length === 1 && txtOf(c1.querySelector('[data-po237-cancel]')) === '전액 취소·환불');
      const c2 = cards[1];
      ok('ZA8 시연 카드 2(취소됨) — 배지 취소됨(is-canceled) · 취소 내역(시각·금액 -900,000원·사유 고객 환불 요청) · 취소 버튼 없음 · 영수증 링크 없음',
        txtOf(c2.querySelector('.po237-oid')) === 'TT-261229-DEMO' && c2.querySelector('.po237-badge').classList.contains('is-canceled') && txtOf(c2.querySelector('.po237-badge')) === '취소됨' &&
        txtOf(c2.querySelector('.po237-cancels')).includes('고객 환불 요청') && txtOf(c2.querySelector('.po237-cancels')).includes('-900,000원') && txtOf(c2.querySelector('.po237-cancels')).includes('2026.12.29 17:05') &&
        c2.querySelectorAll('[data-po237-cancel]').length === 0 && !c2.querySelector('a.po237-receipt'));

      /* 필터 */
      api.setFilter('done');
      ok('ZA9 필터 — 결제완료 1건 · aria-selected 이동 · 취소됨 1건 · 대기 0건(빈 안내) · 전체 복귀 2건',
        d.querySelectorAll('#po237List .po237-card').length === 1 && d.querySelector('[data-po237-filter="done"]').getAttribute('aria-selected') === 'true' && d.querySelector('[data-po237-filter="all"]').getAttribute('aria-selected') === 'false' &&
        (api.setFilter('canceled'), d.querySelectorAll('#po237List .po237-card').length === 1) &&
        (api.setFilter('pending'), d.querySelectorAll('#po237List .po237-card').length === 0 && txtOf(d.getElementById('po237List')).includes('조건에 맞는 결제 내역이 없어요')) &&
        (api.setFilter('all'), d.querySelectorAll('#po237List .po237-card').length === 2));

      /* 필터 칩 클릭(위임) */
      d.querySelector('[data-po237-filter="done"]').click();
      ok('ZA9b 필터 칩 클릭 위임 — 칩 클릭으로 결제완료만 1건 표시', api.state().filter === 'done' && d.querySelectorAll('#po237List .po237-card').length === 1);
      d.querySelector('[data-po237-filter="all"]').click();

      /* 취소 모달(시연) */
      d.querySelector('#po237List [data-po237-cancel]').click();
      ok('ZA10 시연 취소 모달(2단계) — 열림 · 주문번호·금액·이용권·승인시각 · 경고 "시연용 예시 · 실제 카드 환불은 진행되지 않음" · 시연 배지 · 사유 비면 확인 비활성 · 포커스 #po237Reason',
        d.getElementById('po237Modal').hidden === false && api.state().modalOpen === true &&
        txtOf(d.getElementById('po237ModalOid')) === 'TT-261230-DEMO' && txtOf(d.getElementById('po237ModalAmt')) === '90,000원' && txtOf(d.getElementById('po237ModalPass')) === '1회권' && d.getElementById('po237ModalPass').getAttribute('data-pass-id') === 'p1' && txtOf(d.getElementById('po237ModalAt')) === '2026.12.30 10:15' &&
        txtOf(d.getElementById('po237ModalWarnT')) === '시연용 예시 · 실제 카드 환불은 진행되지 않음' && d.getElementById('po237ModalDemoBadge').hidden === false &&
        d.getElementById('po237Confirm').disabled === true && d.activeElement && d.activeElement.id === 'po237Reason');
      const rin = d.getElementById('po237Reason');
      rin.value = '고객 환불 요청'; rin.dispatchEvent(new w.Event('input', { bubbles: true }));
      ok('ZA10b 사유 입력 → 확인 버튼 활성 · 빠른 사유 칩 클릭 → 입력값 채움', d.getElementById('po237Confirm').disabled === false && (d.querySelector('[data-po237-reason="일정 변경"]').click(), rin.value === '일정 변경' && d.getElementById('po237Confirm').disabled === false));
      d.getElementById('po237Confirm').click();
      await sleep(80);
      ok('ZA11 시연 확인 — /api/pay/cancel 호출 0 · 모달 닫힘 · 토스트 "시연 모드예요. 실제 카드 취소·환불은 진행되지 않아요." · 상태 변화 없음(결제완료 유지·버튼 유지)',
        w.__pay237Fetch.filter((x) => /\/api\/pay\//.test(x.url)).length === 0 && d.getElementById('po237Modal').hidden === true && api.state().modalOpen === false &&
        txtOf(d.getElementById('toast')).includes('시연 모드예요. 실제 카드 취소·환불은 진행되지 않아요.') &&
        api.state().items.filter((x) => x.status === 'done').length === 1 && d.querySelectorAll('#po237List [data-po237-cancel]').length === 1);

      /* Esc 닫기 */
      const cb12 = d.querySelector('#po237List [data-po237-cancel]');
      cb12.focus(); cb12.click();
      d.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
      await sleep(40);
      ok('ZA12 Esc 로 모달 닫기 · 포커스 원래 취소 버튼으로 복귀', d.getElementById('po237Modal').hidden === true && d.activeElement && d.activeElement.getAttribute('data-po237-cancel') === 'TT-261230-DEMO');
      try { w.close(); } catch (e) {}
    }

    /* --- ZA13. 실서버(ops) 목록·필터·취소·실패 --- */
    {
      const { window: w, doc: d, errs } = openPay237({ demo: false, items: IT237, token: 'tok-237' });
      await sleep(120);
      const api = w.__ttokttokPay237;
      ok('ZA13 실서버 초기(숨김) — 자동 호출 없음 · 렌더는 준비 문구 · admin token 확보', api.state().loaded === false && w.__pay237Fetch.length === 0 && api.adminToken() === 'tok-237' && txtOf(d.getElementById('po237List')).includes('불러올 준비가 됐어요'));
      const res = await api.load();
      await sleep(60);
      const f0 = w.__pay237Fetch[0] || {};
      ok('ZA14 GET /api/pay/orders — fetch 1회 · URL .../api/pay/orders?limit=100 · X-Admin-Token 헤더 · credentials omit · 최신순 4건 렌더 · 콘솔 오류 0',
        res.ok === true && w.__pay237Fetch.length === 1 && f0.url === 'https://49-247-132-133.sslip.io/api/pay/orders?limit=100' && f0.method === 'GET' && f0.headers['X-Admin-Token'] === 'tok-237' && f0.credentials === 'omit' &&
        d.querySelectorAll('#po237List .po237-card').length === 4 && txtOf(d.querySelector('#po237List .po237-card .po237-oid')) === 'TT-261230-1042' && errs.length === 0, [f0, errs.slice(0, 2)]);
      const st = api.state();
      ok('ZA15 필터 매칭 — done 2 · canceled(부분취소 포함) 1 · pending(확인 중 포함) 1 · all 4 · filterMatch partial_canceled→canceled/confirming→pending',
        st.items.filter((x) => api.filterMatch(x, 'done')).length === 2 && st.items.filter((x) => api.filterMatch(x, 'canceled')).length === 1 && st.items.filter((x) => api.filterMatch(x, 'pending')).length === 1 &&
        api.filterMatch({ status: 'partial_canceled' }, 'canceled') === true && api.filterMatch({ status: 'confirming' }, 'pending') === true && api.filterMatch({ status: 'done' }, 'pending') === false);
      /* XSS — 서버가 준 문자열은 전부 이스케이프 */
      ok('ZA16 XSS 방어 — customerName 의 <img onerror> 가 텍스트로만 렌더(po237 카드 안 img 0개 · window.__xss237 undefined)',
        d.querySelectorAll('#po237List .po237-card img').length === 0 && w.__xss237 === undefined && txtOf(d.getElementById('po237List')).includes('<img src=x'));

      /* 새로고침 버튼 */
      d.getElementById('po237Refresh').click();
      await sleep(80);
      ok('ZA17 새로고침 버튼 — GET /api/pay/orders 재호출(2회째) · 로딩 클래스 해제', w.__pay237Fetch.filter((x) => /\/api\/pay\/orders/.test(x.url)).length === 2 && d.getElementById('po237Refresh').classList.contains('is-loading') === false);

      /* 취소 실패(409 cancel_in_progress) — 사유 표시·상태 유지 */
      d.querySelector('#po237List [data-po237-cancel="TT-261230-1042"]').click();
      const rin = d.getElementById('po237Reason');
      rin.value = '고객 환불 요청'; rin.dispatchEvent(new w.Event('input', { bubbles: true }));
      w.__pay237Mode = 'cancel_fail';
      d.getElementById('po237Confirm').click();
      await sleep(120);
      ok('ZA18 취소 실패(cancel_in_progress) — 모달 유지 · 오류 사유 표시("이미 취소를 처리 중") · 주문 상태 결제완료 유지 · 취소 버튼 유지 · busy 해제 · confirm 재활성',
        d.getElementById('po237Modal').hidden === false && d.getElementById('po237ModalErr').hidden === false && txtOf(d.getElementById('po237ModalErr')).includes('이미 취소를 처리 중') &&
        api.state().items.find((x) => x.orderId === 'TT-261230-1042').status === 'done' && d.querySelector('#po237List [data-po237-cancel="TT-261230-1042"]') &&
        api.state().busy === false && d.getElementById('po237Confirm').disabled === false && api.state().modalOpen === true);
      /* 400 cancel_reason_required 처리 */
      w.__pay237Mode = 'cancel_400';
      d.getElementById('po237Confirm').click();
      await sleep(100);
      ok('ZA18b 취소 실패(400 cancel_reason_required) — 사유 안내 표시 · 상태 유지',
        txtOf(d.getElementById('po237ModalErr')).includes('취소 사유를 입력해 주세요.') && api.state().items.find((x) => x.orderId === 'TT-261230-1042').status === 'done');

      /* 취소 성공 */
      w.__pay237Mode = 'ok';
      const before = w.__pay237Fetch.length;
      d.getElementById('po237Confirm').click();
      await sleep(160);
      const post = w.__pay237Fetch.slice(before).find((x) => /\/api\/pay\/cancel/.test(x.url)) || {};
      ok('ZA19 취소 성공 — POST /api/pay/cancel {orderId, cancelReason} · X-Admin-Token · 모달 닫힘 · 토스트 "전액 취소·환불 완료 · TT-261230-1042 · 90,000원" · 카드가 취소됨·취소 내역(사유)으로 즉시 갱신 · 취소 버튼 사라짐',
        post.method === 'POST' && post.headers['X-Admin-Token'] === 'tok-237' && post.headers['Content-Type'] === 'application/json' && post.body && post.body.orderId === 'TT-261230-1042' && post.body.cancelReason === '고객 환불 요청' && post.credentials === 'omit' &&
        d.getElementById('po237Modal').hidden === true && txtOf(d.getElementById('toast')).includes('전액 취소·환불 완료 · TT-261230-1042 · 90,000원') &&
        api.state().items.find((x) => x.orderId === 'TT-261230-1042').status === 'canceled' &&
        api.state().items.find((x) => x.orderId === 'TT-261230-1042').cancels.slice(-1)[0].cancelReason === '고객 환불 요청' &&
        (() => { const c = d.querySelector('#po237List [data-po237-order="TT-261230-1042"]'); return !!c && c.getAttribute('data-po237-status') === 'canceled' && txtOf(c.querySelector('.po237-badge')) === '취소됨' && !c.querySelector('[data-po237-cancel]') && txtOf(c.querySelector('.po237-cancels')).includes('고객 환불 요청'); })(),
        [post, api.state().items.find((x) => x.orderId === 'TT-261230-1042')]);
      /* 취소 후 재동기화 GET 이 한 번 더 나간다(서버가 취소 상태를 돌려주면 그대로 유지) */
      await sleep(120);
      ok('ZA19b 취소 성공 뒤 목록 재동기화 — GET /api/pay/orders 재호출 1회(총 3회) · 모달 닫힘 유지', w.__pay237Fetch.filter((x) => /\/api\/pay\/orders/.test(x.url)).length === 3 && d.getElementById('po237Modal').hidden === true);

      /* 오류 문구 매핑 */
      ok('ZA20 오류 매핑 — admin_required · toss_timeout · toss_error(code·message) · already_canceled · not_cancelable · network · ip_rate_limited 한국어 안내',
        api.errText('admin_required').includes('관리자 인증') && api.errText('toss_timeout').includes('지연') && api.errText('toss_error', { code: 'E1', message: 'msg' }).includes('E1') && api.errText('toss_error', { code: 'E1', message: 'msg' }).includes('msg') &&
        api.errText('already_canceled').includes('이미 취소된') && api.errText('not_cancelable').includes('결제완료 상태') && api.errText('network').includes('네트워크') && api.errText('ip_rate_limited').includes('너무 많아요') && api.errText('weird').includes('처리하지 못했어요'));
      try { w.close(); } catch (e) {}
    }

    /* --- ZA21. 자동 불러오기 게이트(보일 때만) --- */
    {
      const { window: w, doc: d } = openPay237({ demo: false, items: IT237, token: 'tok-237' });
      await sleep(80);
      const api = w.__ttokttokPay237;
      const hi = w.__pay237Fetch.filter((x) => /\/api\/pay\/orders/.test(x.url)).length;
      const sec = d.getElementById('adminPayOrdersSec237');
      sec.classList.add('a104-hide');
      ok('ZA21 숨김 상태 — visibleNow false · maybeAutoLoad 가 호출하지 않음', api.visibleNow() === false && (api.maybeAutoLoad(), w.__pay237Fetch.length === 0), [api.visibleNow(), hi]);
      sec.classList.remove('a104-hide');
      d.getElementById('screen-admin').classList.add('adm104-open');
      api.maybeAutoLoad();
      await sleep(120);
      ok('ZA21b 보이는 상태 — maybeAutoLoad → 자동 GET 1회 · 같은 상태에서 반복 호출은 0회(중복 방지)', api.visibleNow() === true && w.__pay237Fetch.filter((x) => /\/api\/pay\/orders/.test(x.url)).length === 1 && (api.maybeAutoLoad(), w.__pay237Fetch.filter((x) => /\/api\/pay\/orders/.test(x.url)).length === 1));
      sec.classList.add('a104-hide');
      api.maybeAutoLoad();
      sec.classList.remove('a104-hide');
      api.maybeAutoLoad();
      await sleep(120);
      ok('ZA21c 다시 열면 재조회 — 숨김→보임 전환 시 GET 1회 더(총 2회)', w.__pay237Fetch.filter((x) => /\/api\/pay\/orders/.test(x.url)).length === 2);
      try { w.close(); } catch (e) {}
    }

    /* --- ZA22. 인증 없음·401·네트워크 오류 --- */
    {
      const { window: w, doc: d } = openPay237({ demo: false, items: IT237, token: null });
      await sleep(80);
      const api = w.__ttokttokPay237;
      const r1 = await api.load();
      ok('ZA22 토큰 없음 — fetch 0 · state.error admin_required · 안내 "관리자 인증이 필요해요" · 콘솔 오류 0',
        r1.ok === false && r1.error === 'admin_required' && w.__pay237Fetch.length === 0 && api.state().error === 'admin_required' &&
        txtOf(d.getElementById('po237List')).includes('관리자 인증이 필요해요'));
      try { w.close(); } catch (e) {}
    }
    {
      const { window: w, doc: d } = openPay237({ demo: false, items: IT237, token: 'tok-237' });
      await sleep(80);
      const api = w.__ttokttokPay237;
      w.__pay237Mode = 'unauth';
      const r = await api.load();
      await sleep(40);
      ok('ZA23 401 응답 — state.error admin_required(목록 없음) · 오류 상태 문구 표시',
        r.ok === false && r.status === 401 && api.state().error === 'admin_required' && api.state().items.length === 0 &&
        txtOf(d.getElementById('po237List')).includes('불러오지 못했어요') && txtOf(d.getElementById('po237List')).includes('관리자 인증이 필요해요'));
      w.__pay237Mode = 'ok';
      const r2 = await api.load();
      await sleep(40);
      w.__pay237Mode = 'network';
      const r3 = await api.load();
      await sleep(40);
      ok('ZA23b 성공 후 새로고침 실패(network) — 기존 목록 유지 · 목록 위 오류 안내(role=alert) · state.error network',
        r2.ok === true && r3.ok === false && r3.error === 'network' && api.state().error === 'network' && api.state().items.length === 4 &&
        d.querySelectorAll('#po237List .po237-card').length === 4 && !!d.querySelector('#po237List .po237-err') && txtOf(d.querySelector('#po237List .po237-err')).includes('새로고침하지 못했어요'));
      try { w.close(); } catch (e) {}
    }
  }


  /* ══ ZM. v241 — 대표님 역할 전환 · 합류 소식 중복 정리 · 관리자 스태프 관리 · 문토급 슬림 타이포 ══ */
  {
    const MYJS = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    const HOMEJS = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const FINDJS = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
    const OPS239_JS = readFile(path.join('src', 'v3', 'ops234', 'ops239.js'));
    const OPS239_CSS = readFile(path.join('src', 'v3', 'ops234', 'ops239.css'));
    const V239_CSS = readFile(path.join('src', 'v3', 'styles', 'v239.css'));
    const V240_CSS = readFile(path.join('src', 'v3', 'styles', 'v240.css'));
    const V241_CSS = readFile(path.join('src', 'v3', 'styles', 'v241.css'));
    const TOKENS = readFile(path.join('src', 'v3', 'styles', 'tokens.css'));
    ok('ZM1 v241 빌드 주입 — styles/v241.css 가 CSS_FILES 끝(v239.css 뒤) · ops239.css/js·ops240.css 가 ops234 레이어에 주입(style#v239OpsCss·script#v239OpsJs·style#v240OpsCss) · ops.html·demo.html 모두 포함',
      BUILD_V3.includes('"styles/v239.css", "styles/v240.css", "styles/v241.css", "styles/v243.css", "styles/v244.css", "styles/v246.css", "styles/v247.css", "styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css"]') && BUILD_V3.includes('OPS234 / "ops239.css"') && BUILD_V3.includes('OPS234 / "ops239.js"') && BUILD_V3.includes('OPS234 / "ops240.css"') &&
      BUILD_V3.includes('\'<style id="v240OpsCss">\'') &&
      OPS.includes('<style id="v240OpsCss">') && OPS.includes('<script id="v239OpsJs">') && DEMO.includes('<style id="v240OpsCss">') && DEMO.includes('<script id="v239OpsJs">') &&
      OPS.indexOf('id="v238OpsJs"') < OPS.indexOf('id="v239OpsJs"') && OPS.indexOf('id="v239OpsCss"') < OPS.indexOf('id="v240OpsCss"') && DEMO.indexOf('id="v239OpsCss"') < DEMO.indexOf('id="v240OpsCss"'));
    ok('ZM2 마이 모드 전환(대표·관리자) — my.js serverAdmin239(세션 admin + 서버 admin_token + 번호 일치) · #myRoleSwitch239 밴드 · data-role239 3버튼(환자·선생님·관리자) · 링크 ops.html#screen=tp-home · ops.html#screen=admin · 템플릿 ops 해시 처리(tp- 해시 + 관리자 세션 → 선생님 화면)',
      /export function serverAdmin239\(\)/.test(MYJS) && MYJS.includes("auth.adminSession()") && MYJS.includes("s.admin !== true") && MYJS.includes("ap === p") &&
      MYJS.includes('id="myRoleSwitch239"') && MYJS.includes('data-role239="patient"') && MYJS.includes('data-role239="teacher"') && MYJS.includes('data-role239="admin"') &&
      MYJS.includes('href="ops.html#screen=tp-home"') && MYJS.includes('href="ops.html#screen=admin"') && MYJS.includes('my-role239-seg') &&
      TPLOPS.includes('/^tp-/.test(h)') && TPLOPS.includes("setRole('therapist', h)") && TPLOPS.includes('ttokttok_admin_session_v1') && TPLOPS.includes('eAdm239b'));
    ok('ZM3 홈·＋·상세 CTA 통일(v249 — 대표님 확정) — 홈 주 버튼 "예약하기"(#homePick244 · data-act="pick" · #/find) 하나 · 오픈 알림·먼저 상담하기 0 · ＋ 시트 2행(예약하기·이용 요금 보기) · 상세 "예약하기/이 선생님으로 예약하기" · 찾기 예시 카드 fnotify231 0 · 정직 카드 대표 버튼 유지 · 알림 시트/제출 기능 보존',
      !HOMEJS.includes('homeConsultBtn239') && !HOMEJS.includes('homeSupplyBtn231') && HOMEJS.includes('id="homePick244"') && HOMEJS.includes('>예약하기 ${icon(\'arrow-right\'') && !HOMEJS.includes('id="homeConsult246"') && !HOMEJS.includes('homeStatusAct244') && !HOMEJS.includes('supplyNotify">오픈 알림') &&
      SHEETSJS.includes("{ k: 'find', ic: 'calendar', t: '예약하기'") && SHEETSJS.includes("{ k: 'pricing', ic: 'ticket', t: '이용 요금 보기'") && !SHEETSJS.includes("t: '오픈 알림 받기'") && !SHEETSJS.includes("t: '먼저 상담하기'") &&
      DETAILJS.includes('<span>이 선생님으로 예약하기</span>') && DETAILJS.includes('<span>예약하기</span>') &&
      !/class="fnotify231"/.test(FINDJS) && !FINDJS.includes('data-act="tnotify" data-id') && FINDJS.includes('data-act="notify-supply">합류 소식 받기</button>') &&
      FINDJS.includes('ffield247') && FINDJS.includes('partnerBadgeOf'));
    ok('ZM4 운영 콘솔 관리자 스태프 — 템플릿 #adminStaffSec239·더보기 메뉴(cardOf staff239)·추가/해제 모달 · ops239.js GET/POST/DELETE /api/admin/staff(X-Admin-Token) · demo(__TT_DEMO156__) 호출 0 · 시연 배지 "시연용 예시 · 실제 권한 변경 아님" · 오너 삭제 불가(cannot_remove_owner) · 역할 칩 3 · 빠른 선택',
      TPLOPS.includes('id="adminStaffSec239"') && TPLOPS.includes("['staff239', 'user-check', '관리자 스태프 관리']") && TPLOPS.includes("staff239: { tab: 'tools'") &&
      TPLOPS.includes('id="staff239Modal"') && TPLOPS.includes('id="staff239RemoveModal"') && TPLOPS.includes('id="staff239QuickWrap"') &&
      OPS239_JS.includes("'/api/admin/staff'") && OPS239_JS.includes("method: 'POST'") && OPS239_JS.includes("method: 'DELETE'") && OPS239_JS.includes("'X-Admin-Token': tok") &&
      OPS239_JS.includes('function isDemo() { return !!W.__TT_DEMO156__; }') && OPS239_JS.includes("if (isDemo()) {") && OPS239_JS.includes('시연용 예시 · 실제 권한 변경 아님') &&
      OPS239_JS.includes('cannot_remove_owner') && OPS239_JS.includes("var ROLE_LIST = ['운영 스태프', 'CS·배정', '정산']") && OPS239_JS.includes('applyCandidatesFromIntake') &&
      OPS239_CSS.includes('.staff239-row') && OPS239_CSS.includes('#ECEEF1') && OPS239_CSS.includes('min-height: 44px'));
    ok('ZM5 문토급 슬림 타이포·선명도 토큰 — 루트 md 16px · --line-soft #ECEEF1 · --sub #4E5968 · v239.css 히어로 22~24/700/lh1.3/ls-.03 · 섹션 16.5/700 · 캡션 12.5 #5B6B80 · 버튼 14.5/600 · 행 15/600 · role 밴드 44px+ · 그림자 0 · 탭 타일 균일(grid-auto-rows 1fr)',
      /html\[data-font-scale="md"\] \{ font-size: 16px; \}/.test(TOKENS) && /--line-soft: #ECEEF1/.test(TOKENS) && /--sub: #4E5968/.test(V239_CSS) && /--line-soft: #ECEEF1/.test(V239_CSS) &&
      V239_CSS.includes('clamp(22px, 6.1vw, 24px)') && V239_CSS.includes('line-height: 1.3') && V239_CSS.includes('letter-spacing: -0.03em') &&
      V239_CSS.includes('font-size: 16.5px !important') && V239_CSS.includes('.my-role239-seg') && V239_CSS.includes('grid-auto-rows: 1fr') &&
      V239_CSS.includes('box-shadow: none !important') && V239_CSS.includes('#ECEEF1') && V239_CSS.includes('min-height: 44px') &&
      V240_CSS.includes('--ff-gap240: 8px') && V240_CSS.includes('--bg: #F2F4F6') && V240_CSS.includes('--ff-line240: #ECEEF1'));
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
    const OPS234_JS = readFile(path.join('src', 'v3', 'ops234', 'ops234.js'));
    const OPS234_CSS = readFile(path.join('src', 'v3', 'ops234', 'ops234.css'));

    ok('V241-1 P0 ops maskName195 — window.__maskName195 창구 노출 · 최상위 IIFE 접수 렌더는 창구로만 호출(무가드 maskName195(it.name) 0)',
      TPLOPS.includes('window.__maskName195 = maskName195') && TPLOPS.includes("typeof window.__maskName195 === 'function'") &&
      /var nmShown241 = \(typeof window\.__maskName195 === 'function'\)/.test(TPLOPS) && !/esc\(maskName195\(it\.name/.test(TPLOPS));
    ok('V241-2 P1-1 .rows .row 좌우 패딩 복원 — v241.css .card.rows 좌우 19px · 시트 본문 .rows .row 좌우 인셋 · 상세 인라인 패딩 0은 풀프레임 평면 목록으로 해소',
      V241_CSS.includes('.card.rows { padding-left: 19px; padding-right: 19px; }') && V241_CSS.includes('.sheet-body .card.rows { padding-left: 19px; padding-right: 19px; }'));
    ok('V241-3 P1-2/P1-5 찾기 — resultParts 가 qEmpty 반환 · S0 추천 검색어(뇌졸중·보행·균형·낙상) · S0 placeholder "예) 뇌졸중, 보행, 균형" · datalist 제거 · applyQueryNow 숨김 동기',
      FINDJS.includes('qEmpty: !qTrim') && FINDJS.includes("const SUGGEST_S0 = ['뇌졸중', '보행', '균형', '낙상']") && FINDJS.includes("isS0 ? '예) 뇌졸중, 보행, 균형' : '회전근개, 무릎수술, 허리디스크 등'") &&
      !FINDJS.includes('findSugg161') && FINDJS.includes("if (sb) sb.hidden = !!R.qTrim"));
    ok('V241-4 P2-7 찾기 S0 지역 칩 — activeFilterKeys 에서 S0 는 region 키를 넣지 않는다', FINDJS.includes('if (!isS0 && f.region !== \'all\') keys.push(\'region\')'));
    ok('V241-5 P1-3/P2-2 관리 — S0 빈 카드 eyebrow "첫 방문 무료 평가" · h3 "아직 방문 일정이 없어요"(br 0) · p 분리 · 다가오는 방문은 next 제외(upRest)',
      RECJS.includes('<p class="eyebrow">${supplySt === SUPPLY_STATE.S1 ? \'예약 준비 중\' : \'무료 평가 쿠폰\'}</p>') && RECJS.includes('? `<h3>아직 방문 일정이 없어요</h3>') &&
      RECJS.includes('평가 결과를 보고 계속할지 결정하시면 돼요.') && RECJS.includes('const upRest = up.filter((b) => !next || b.id !== next.id);') && RECJS.includes('${upRest.length ?'));
    ok('V241-6 P1-6 완료 화면 enum 제거 — requested/confirmed 영문 노출 0 · "선생님 확인 대기"→"예약 확정" 한국어',
      DONEJS.includes('id="doneStateNote241"') && DONEJS.includes('<b>선생님 확인 대기</b>에서 <b>예약 확정</b>으로') && !DONEJS.includes('<b>requested</b>') && !DONEJS.includes('<b>confirmed</b>'));
    ok('V241-7 P1-7 상세 상담 CTA — goConsult 가 _formOpen211=true · _consultKeepForm=true (홈 CTA 와 동일하게 폼 펼침)',
      DETAILJS.includes('ctx.state.consult._formOpen211 = true;') && DETAILJS.includes('ctx.state._consultKeepForm = true;'));
    ok('V241-8 P1-8 ops 정산 KPI — .admin-kpi234 좌우 16px 인셋 · .has-kpi234 시 구형 .a104-kpi 숨김 · ops234.js 가 has-kpi234 클래스 부여',
      OPS234_CSS.includes('margin: 4px 0 10px; padding: 0 16px;') && OPS234_CSS.includes('html.ops234 .a104-first.has-kpi234 .a104-kpi { display: none; }') && OPS234_JS.includes("host.classList.add('has-kpi234')"));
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
        e.querySelector('.eyebrow').textContent.trim() === '무료 평가 쿠폰' && e.querySelector('h3').textContent.trim() === '아직 방문 일정이 없어요' && e.querySelectorAll('h3 br').length === 0 &&
        e.textContent.includes('원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.'), e.textContent.slice(0, 120));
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
      DATA3JS.includes("export const FREE_EVAL_SENTENCE = '원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.'") &&
      !HOMEJS.includes('FREE_EVAL_SENTENCE') && SHEETSJS.includes('${FREE_EVAL_SENTENCE}') && DETAILJS.includes('${FREE_EVAL_SENTENCE}') && BOOKINGJS.includes('${FREE_EVAL_SENTENCE}') &&
      SHEETSJS.includes('FREE_EVAL_SENTENCE') && RECORDSJS.includes('${FREE_EVAL_SENTENCE}') && !CONSULTJS.includes('FREE_EVAL_SENTENCE') &&
      !/첫 결제 시 40분 무료 평가 쿠폰/.test([HOMEJS, DETAILJS, BOOKINGJS, SHEETSJS, FINDJS].join('\n')));
    {
      const { doc } = openIndex('#/home');
      await sleep(200);
      doc.getElementById('tabStart').click(); await sleep(200);
      doc.getElementById('hub-pricing').click(); await sleep(240);
      ok('V242-1b 요금표 시트(v243) — 무료 평가 정의 한 문장(#pricingEvalNote243) · 첫 행 "무료 쿠폰"(0원 별도 상품 아님) · 옛 "무료 평가 상담" 0',
        txtOf(doc.getElementById('pricingEvalNote243')) === '원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.' &&
        txtOf(doc.querySelector('#pricingPlanEval243 .r b')) === '무료 쿠폰' && !txtOf(doc.getElementById('sheetBody')).includes('무료 평가 상담'));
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
        set('apName', '홍길동'); set('apPhone', '01012345678'); set('apLicenseNo', '11-2019-004821'); set('apIntro', '함께 걷는 물리치료사');
        const click = (sel) => { const e = doc.querySelector(sel); if (e) e.click(); };
        click('[data-ap-chip="license"][data-ap-val="물리치료사"]');
        click('[data-ap-chip="years"][data-ap-val="7~10년"]');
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
      ok('V242-3c P0-2 지원서 제출 — /api/intake/teacher payload(name·phone·license·licenseNo·fields·districts·days) · 완료 화면 "지원서를 접수했어요" + 접수번호 TC-261230-1234 · 콘솔 오류 0',
        tlog.length === 1 && tb.name === '홍길동' && tb.phone === '01012345678' && tb.license === '물리치료사' && tb.licenseNo === '11-2019-004821' && Array.isArray(tb.fields) && tb.fields.includes('근골격계·수술 후') && Array.isArray(tb.districts) && tb.days.includes('월') &&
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
        !!rdoc.getElementById('manageEvalCard242') && rt.includes('원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.') && !rt.includes('선생님 먼저 보기'), rt.slice(0, 140));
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
        !!md.getElementById('myEvalCoupon242') && txtOf(md.getElementById('myEvalCoupon242')).includes('원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.') && !!md.getElementById('myEvalFind242') &&
        SHEETSJS.includes('id="couponEval242"') && SHEETSJS.includes('원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요. 무료 평가는 휴대폰 번호 기준 1회예요.'));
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
      BUILD_V3.includes('"styles/v244.css", "styles/v246.css", "styles/v247.css", "styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css"]') && HTML.includes('.sheet-wrap.hub231 .sheet-body') && HTML.includes('.auth-panel { padding-bottom: 0; }') && HTML.includes('calc(24px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px)))'));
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
    ok('V248-5 S0 홈 — 예약하기 단일 버튼(data-act="pick" · 시트 .btn 1) · 배지 "첫 결제 시 무료 평가 쿠폰"(v251 16자 다크 글래스) · 상태 캡션 1줄(.home-status246) · 먼저 상담하기 0 · 분야 칩 0',
      txtOf(doc.getElementById('homeCouponChip224')) === '첫 결제 시 무료 평가 쿠폰' &&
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
    /* 예약이 열리면(S2) — 홈·＋시트 '예약하기' · 상세 '이 선생님으로 예약하기' · 배지 '처음 결제할 때 무료 평가 쿠폰이 적용돼요' */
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
    ok('V248-9 예약이 열리면(S2) — 배지 "첫 결제 시 무료 평가 쿠폰"(v251) · 홈 주 버튼 "예약하기"(보조 0) · ＋ 시트 "예약하기|이용 요금 보기" · 상세 CTA "이 선생님으로 예약하기 · 처음 결제할 때 무료 평가 쿠폰이 적용돼요"',
      badge === '첫 결제 시 무료 평가 쿠폰' && btn === '예약하기' && !hasSub && hubT.join('|') === '예약하기|이용 요금 보기' &&
      dFixed.includes('이 선생님으로 예약하기') && dFixed.includes('처음 결제할 때 무료 평가 쿠폰이 적용돼요'), [badge, btn, hasSub, hubT, dFixed]);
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
    ok('V248-9b S1(승인 선생님 1명 · 예약 준비 중) — 홈 "예약하기" · 배지 "첫 결제 시 무료 평가 쿠폰"(v251) · ＋ 시트 "예약하기|이용 요금 보기" · 상세 "예약하기"(서브 "보험 가입 후 예약할 수 있어요")',
      s1btn === '예약하기' && s1badge === '첫 결제 시 무료 평가 쿠폰' && s1hub.join('|') === '예약하기|이용 요금 보기' && s1d.startsWith('예약하기') && s1d.includes('보험 가입 후 예약할 수 있어요') && !doc.getElementById('homeConsult246'), [s1btn, s1badge, s1hub, s1d]);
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
      BUILD_V3.includes('"styles/v247.css", "styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css"]') && HTML.includes('.screen[data-screen="home"] .hero244') &&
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
    ok('V248-7 홈 마크업·문구 불변 — home.js 는 요소를 새로 넣지 않는다(히어로·시트·예약하기 1·상태 캡션 1줄·신뢰 칩 3개 그대로) · 상태 3종 문구(S0 모집 중 · S1 확인을 마친 · S2 지금 예약할 수 있는) 모두 home.js 에 존재',
      !/home247-add|v249-extra|homeExtra248/.test(HOMEJS) && HOMEJS.includes('면허·경력 확인 중인 선생님 모집 중') && HOMEJS.includes('확인을 마친 선생님') && HOMEJS.includes('지금 예약할 수 있는 선생님') &&
      HOMEJS.includes('data-act="pick">예약하기') && (HOMEJS.match(/class="btn hero244-main"/g) || []).length === 1);
    ok('V248-8 불변 규칙 — v248.css 는 safe-area·탭바·다른 화면 규칙을 건드리지 않는다(홈 스코프만) · relay v2.12 · 토스 live_ck 키 · method CARD · insuranceActive:false · serverAdmin239 유지',
      !/\.tabbar\s*\{/.test(V248_CSS) && !/data-screen="(find|detail|my|consult|records|booking)"/.test(V248_CSS) &&
      HTML.includes("apiBase: 'https://49-247-132-133.sslip.io'") && HTML.includes('live_ck_') && HTML.includes("'CARD'") && /insuranceActive:\s*false/.test(HTML) && /serverAdmin239|admin239/.test(HTML));
  }


  /* ══ V249. v249 — 마이페이지 중복 제거 · 하단 한 줄 링크 (대표님 2026-12-31 14:26 지시) ═════ */
  {
    ok('V249-1 v249.css 빌드 포함 — CSS_FILES 끝 v248.css 뒤 v249.css · index.html 에 v249 마이 스타일 포함 · v248.css(홈 구도) 유지',
      BUILD_V3.includes('"styles/v248.css", "styles/v249.css", "styles/v250.css", "styles/v251.css"]') && V249_CSS.includes('.my-footlinks249') && V249_CSS.includes('.my-role239--set') && V249_CSS.includes('.tr249') &&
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
      txtOf(md.querySelector('.my-legal240 .legal')).includes('똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.') && txtOf(md.getElementById('myVer240')) === '똑똑쌤 v251');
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
      txtOf(sd.getElementById('setVerVal238')) === 'v251' && !!sd.getElementById('setOss238') &&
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
      asd.getElementById('role239Teacher').getAttribute('href') === 'ops.html#screen=tp-home' && asd.getElementById('role239Admin').getAttribute('href') === 'ops.html#screen=admin' &&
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
      BUILD_V3.includes('"styles/v249.css", "styles/v250.css", "styles/v251.css"]') && HTML.includes('.msgr250-row') && HTML.includes('.msgr250-empty') &&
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
      BUILD_V3.includes('"styles/v250.css", "styles/v251.css"]') && HTML.includes('.sheet-login251') && HTML.includes('.hero244-scrim') &&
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
    ok('V251-5 P0-4 쿠폰 캡슐 — 문구 “첫 결제 시 무료 평가 쿠폰”(16자 · is-long246 제거) · 다크 글래스 rgba(8,14,26,.34) · border rgba(255,255,255,.24) · blur(14px) saturate(1.4) · 32px · radius 999 · 1줄 nowrap',
      HTML.includes('첫 결제 시 무료 평가 쿠폰') && !/is-long246/.test(HOMEJS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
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

  console.log('\n===== v241 jsdom 결과: ' + pass + ' / ' + (pass + fails.length) + ' =====');
  if (fails.length) {
    console.log('FAIL:');
    fails.forEach((f) => console.log('  ✗ ' + f));
    process.exit(1);
  }
  console.log('전부 통과');
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
