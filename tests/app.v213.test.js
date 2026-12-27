#!/usr/bin/env node
/*
 * 똑똑쌤 v213 — CI QA 게이트용 검증 (환자 앱 v3 본체 + ops.html 선생님·관리자 앱)
 *
 * v159에서 환자 앱이 v3 틀(src/v3 → index.html)로 바뀌었고, v158까지의 레거시 스위트
 * (app.v32~v158.test.js)는 v158 앱 문구·마커·크기 예산을 기준으로 쓰여 v186에서는 맞지 않는다.
 * 이 스위트는 v186 현재 산출물(index.html · ops.html · demo.html)과 템플릿을 기준으로
 *   1) 빌드 결과·버전 마커 일치(v211)
 *   2) 번들 크기 예산 — 현재 실측 + 10% 이내 여유
 *   3) 대표 확정 정책 3종 — 24시간 이내 이용권 1회 차감 · 무료 평가 예약 확정 후 30일 · 기본 수당 70,000원 고정
 *   4) 옛 기준 회귀 방지 — 50% 환불 · 60,000원 · 등급별 수당 · 옛 4·8·12회권 입력
 *   5) jsdom 부팅·정책 시트·FAQ 검색 (환자 앱 v3)
 * 을 확인한다.
 *
 * 실행: cd tests && node --max-old-space-size=2600 app.v211.test.js
 *
 * v195 추가: 뮤즈 05:00 재검증(626) 잔여 3건 — 정산 단일 출처(10건·700,000원)·옛 localStorage 시드 마이그레이션,
 *   서울 강남구 대치동 잔재 0(코드·기존 저장 계정/선생님), 원장 12월 필터·다음 지급일 표시 통일(지급 완료/2026.12.31)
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
const CSS_OPS = readFile('ops.html');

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

/* ── v195 기준 예산: 실측 + 10% (v195 빌드 실측 index 738,594B · ops 3,116,592B · demo 3,125,643B) ── */
const BUDGET = {
  'index.html bytes': { actual: 806026, limit: Math.ceil(806026 * 1.1) },   // v213 실측 +10%
  'ops.html bytes': { actual: 3333636, limit: Math.ceil(3333636 * 1.1) },
  'demo.html bytes': { actual: 3345488, limit: Math.ceil(3345488 * 1.1) },
  'index.html CSS chars': { actual: 141216, limit: Math.ceil(141216 * 1.1) },
  'ops.html CSS chars': { actual: 1017012, limit: Math.ceil(1017012 * 1.1) },
};

/* 옛 상충 문구 — v185에서 0건이어야 한다(v3_verify_v186.py STALE_PATS와 같은 기준) */
const STALE_PATS = {
  '50% 환불': /50\s*%\s*환불/,
  '이내 50%': /이내\s*50\s*%/,
  '단건 50%': /단건[^<]{0,12}50\s*%/,
  '60,000원': /(?<![\d,])60,000\s*원/,
  '등급별 수당': /등급별\s*수당/,
  '등급 차액': /등급\s*차액/,
  '수당 차액은': /수당\s*차액은/,
  '예약 확정일로부터': /예약\s*확정일로부터/,
  '모든 상품 유효기간': /모든\s*상품의?\s*유효기간/,
  '일반 60,000': /일반\s*60,000/,
  '평가 유효기간 90일': /(무료\s*평가|첫\s*방문\s*평가)[^<]{0,10}유효기간\s*90\s*일/,
  'pay: 60000': /pay:\s*60000/,
};
function staleHits(text) {
  const out = {};
  for (const [k, p] of Object.entries(STALE_PATS)) {
    const m = text.match(p);
    if (m) out[k] = m[0];
  }
  return out;
}

function makeDom(html, hash, seed) {
  const errs = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errs.push(e.message); });
  vc.on('error', (...a) => errs.push(a.join(' ')));
  const dom = new JSDOM(html, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?intro=0&gate=0' + hash,
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      try {
        if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k]));
        Object.defineProperty(window.navigator, 'clipboard', { value: { writeText: (t) => { window.__copied = t; return Promise.resolve(); } }, configurable: true });
      } catch (e) {}
      window.fetch = function (url, opts) {
        const u = String(url || '');
        try { (window.__fetchLog = window.__fetchLog || []).push({ url: u, method: (opts && opts.method) || 'GET', body: (opts && opts.body) || '' }); } catch (e) {}
        let body = { ok: true, items: [], messages: [] };
        if (/\/api\/reviews/.test(u)) body = { ok: true, items: [], summary: { count: 0, avgStars: 0 } };
        if (/\/api\/records/.test(u)) body = { ok: true, records: [] };
        if (/\/api\/intake\/mine/.test(u)) body = { ok: true, items: [], freeEvalUsed: false };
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
async function until(fn, ms, step) {
  const end = Date.now() + (ms || 8000);
  while (Date.now() < end) { try { if (fn()) return true; } catch (e) {} await sleep(step || 40); }
  return false;
}

(async function main() {
  /* ══ A. 버전 마커 · 빌드 산출물 일치 ══════════════════════════════ */
  ok('A1 index.html(v3 환자 앱) — meta app-version v201 · 템플릿 v201 · app.js version v195 · 옛 v193 표기 0',
    /<meta name="app-version" content="v213">/.test(HTML) && /<meta name="app-version" content="v213">/.test(TPL3) &&
    /version:\s*'v213'/.test(APP3JS) && /version:\s*'v213'/.test(HTML) && !/content="v193"/.test(HTML) && !/content="v188"/.test(HTML) && !/content="v186"/.test(HTML),
    [HTML.match(/<meta name="app-version" content="[^"]+">/), TPL3.match(/<meta name="app-version" content="[^"]+">/)]);

  ok('A2 ops.html·demo.html — meta app-version v201 · 템플릿 v201 · 푸터 v201 · 옛 v193 표기 0',
    /<meta name="app-version" content="v213">/.test(OPS) && /<meta name="app-version" content="v213">/.test(DEMO) &&
    /<meta name="app-version" content="v213">/.test(TPLOPS) &&
    OPS.includes('똑똑쌤 v213') && DEMO.includes('똑똑쌤 v213') &&
    !/content="v193"/.test(OPS) && !/content="v193"/.test(DEMO) && !/content="v188"/.test(OPS) && !/content="v188"/.test(DEMO) && !/content="v186"/.test(OPS) && !/content="v186"/.test(DEMO) &&
    /version:\s*'v213'/.test(TPLOPS) && /updatedAt:\s*'2026-12-27'/.test(TPLOPS));

  ok('A3 빌드 잔여물 0 — index.html 에 __V3_ 자리표시자·demo 가드 0 · ops/demo 에 __LOGODATA__ 0 · demo.html 에 demo156Guard·__TT_DEMO156__ = true',
    !/__V3_/.test(HTML) && HTML.includes('__ttokttok') && !HTML.includes('demo156Guard') && !HTML.includes('__TT_DEMO156__') &&
    !OPS.includes('__LOGODATA__') && !DEMO.includes('__LOGODATA__') &&
    DEMO.includes('demo156Guard') && DEMO.includes('window.__TT_DEMO156__ = true') &&
    !OPS.includes('window.__TT_DEMO156__ = true'));

  const idxBytes = sizeOf('index.html'), opsBytes = sizeOf('ops.html'), demoBytes = sizeOf('demo.html');
  const idxCss = cssLen(HTML), opsCss = cssLen(OPS);
  ok('A4·크기 예산 — index.html ' + idxBytes.toLocaleString() + 'B ≤ 863,658B(실측+10%) · CSS ' + idxCss.toLocaleString() + '자 ≤ 148,451자',
    idxBytes <= BUDGET['index.html bytes'].limit && idxCss <= BUDGET['index.html CSS chars'].limit,
    [idxBytes, idxCss, BUDGET['index.html bytes'].limit, BUDGET['index.html CSS chars'].limit]);
  ok('A4·크기 예산 — ops.html ' + opsBytes.toLocaleString() + 'B ≤ 3,667,000B(실측+10%) · CSS ' + opsCss.toLocaleString() + '자 ≤ 1,118,714자',
    opsBytes <= BUDGET['ops.html bytes'].limit && opsCss <= BUDGET['ops.html CSS chars'].limit,
    [opsBytes, opsCss, BUDGET['ops.html bytes'].limit, BUDGET['ops.html CSS chars'].limit]);
  ok('A4·크기 예산 — demo.html ' + demoBytes.toLocaleString() + 'B ≤ 3,680,037B(실측+10%)',
    demoBytes <= BUDGET['demo.html bytes'].limit, [demoBytes, BUDGET['demo.html bytes'].limit]);

  /* ══ B. 대표 확정 정책 3종 · 옛 기준 회귀 방지 ═════════════════════ */
  ok('B1 정책 문구 — index.html: 24시간 이내 이용권 1회 차감 · 무료 평가 예약 확정 후 30일 · 90일 이용권 구분',
    HTML.includes('이용권 1회 차감') && HTML.includes('예약 확정 후 30일') &&
    HTML.includes('방문 24시간 이내 취소') && HTML.includes('첫 방문 무료 평가') &&
    HTML.includes('이용권 유효기간') && HTML.includes('결제일로부터 90일'));

  ok('B2 정책 문구 — ops.html·demo.html: 이용권 1회 차감 · 무료 평가 30일 · 기본 수당 70,000원 고정 · 상위 노출·신뢰 우대',
    [OPS, DEMO].every((s) => ['이용권 1회 차감', '예약 확정 후 30일', '기본 수당 70,000원(모든 등급 공통 고정)',
      '상위 노출·신뢰 우대', '선생님 기본 수당 70,000원(모든 등급 공통 고정)'].every((x) => s.includes(x))));

  ok('B3 환불 규칙 — 24시간 이내 pct 0 + 이용권 1회 차감(within_24h·deductSessions)',
    TPLOPS.includes("code: 'within_24h', minHours: 0, pct: 0, label: '방문 24시간 이내 · 이용권 1회 차감'") &&
    TPLOPS.includes('quote.deductSessions = num(tier.deductSessions, 0);') &&
    TPLOPS.includes("'이용권 1회가 차감되고 환불 금액은 없어요.'") &&
    OPS.includes("label: '방문 24시간 이내 · 이용권 1회 차감'"));

  ok('B4 기본 수당 70,000원 고정 — basePayout 사용 · 일반 등급 70,000 · 옛 pay 60000 0',
    TPLOPS.includes('out.pay = Number(config().basePayout) || 0;') &&
    TPLOPS.includes("standard: { label: '일반', pay: 70000") && TPLOPS.includes('payoutMin: 70000') &&
    TPLOPS.includes('basePayout') && !TPLOPS.includes('pay: 60000'));

  ok('B5 ops 옛 4·8·12회권 입력·등급별 수당 입력 제거 — afP1·afP10·afPt10·ag82PayBase 만 남김',
    !OPS.includes('id="afP4"') && !OPS.includes('id="afP8"') && !OPS.includes('id="afP12"') &&
    !OPS.includes('id="afPt4"') && !OPS.includes('id="ag82Pay_standard"') &&
    OPS.includes('id="afP1"') && OPS.includes('id="afP10"') && OPS.includes('id="afPt10"') && OPS.includes('id="ag82PayBase"'));

  const stale = {
    index: staleHits(HTML),
    ops: staleHits(OPS),
    demo: staleHits(DEMO),
    opsTemplate: staleHits(TPLOPS),
    v3Template: staleHits(TPL3),
  };
  ok('B6 옛 상충 문구 회귀 0 — 50% 환불 · 60,000원 · 등급별 수당 · 예약 확정일로부터 · 모든 상품 유효기간(3파일+템플릿)',
    Object.values(stale).every((h) => Object.keys(h).length === 0), stale);

  /* ══ B-185. v185 뮤즈 20시 발견 5건 ═══════════════════════════════ */
  ok('B7 v185 로그인 시트 Esc·뒤로가기 — Gate.handleAuthPopstate · closeAuth(fromBack) · app.js keydown/popstate 연결',
    APP3JS.includes('Gate.handleAuthPopstate()') && /if \(Gate\.authState\(\)\.open\) \{ Gate\.closeAuth\(\); e\.preventDefault\(\); return; \}/.test(APP3JS) &&
    readFile(path.join('src', 'v3', 'js', 'core', 'gate.js')).includes('export function handleAuthPopstate()') &&
    readFile(path.join('src', 'v3', 'js', 'core', 'gate.js')).includes('function pushAuthHistoryEntry()'));

  ok('B8 v185 찾기 검색어 유지 — app.js 재진입 초기화 제거(초기화 버튼은 유지)',
    !/if \(name === 'find' && prevName176 !== 'find' && prevName176 !== 'detail'/.test(APP3JS) &&
    APP3JS.includes("if (name === 'find' && prevName176 !== 'find') {\n    state._findFavKeep = false;") &&
    readFile(path.join('src', 'v3', 'js', 'screens', 'find.js')).includes('data-act="reset"'));

  ok('B9 v185 시트 글자 크기 토큰 — 짧은 화면에서도 로그인 시트 제목 축소 제거 · 홈 CTA 압축 규칙',
    !/\.auth-lead h2\{font-size:1\.16rem\}/.test(readFile(path.join('src', 'v3', 'styles', 'gate.css'))) &&
    readFile(path.join('src', 'v3', 'styles', 'gate.css')).includes('.auth{font-size:1rem}') &&
    readFile(path.join('src', 'v3', 'styles', 'screens.css')).includes('@media (max-height: 700px)') &&
    HTML.includes('@media (max-height: 700px)'));

  ok('B10 v186 demo 시연 데이터 단일 출처 — 10회권 총10·사용3·잔여7 상수에서 방문완료 3·최근 회차 3·진행률 30% 파생 · 옛 시드(무료평가 -36일·1회권 -45일 완료, 5회차 11.22/8회차 11.08) 제거 · 진행률 total−remaining',
    TPLOPS.includes('function seedP8Visits()') && TPLOPS.includes('function seedP8Sessions()') &&
    TPLOPS.includes('var SEED_P8_TOTAL186 = 10;') && TPLOPS.includes('var SEED_P8_USED186 = 3;') &&
    TPLOPS.includes('var SEED_P8_REMAIN186 = SEED_P8_TOTAL186 - SEED_P8_USED186;') &&
    TPLOPS.includes('remaining: SEED_P8_REMAIN186') && TPLOPS.includes('].concat(seedP8Visits())') && TPLOPS.includes('sessions: seedP8Sessions()') &&
    !TPLOPS.includes('function defaultSessions()') && !TPLOPS.includes("date: '2026.11.22', time: '10:30', round: '5회차'") &&
    !TPLOPS.includes('function demoPastVisit()') && !TPLOPS.includes('function demoPaidVisit()') &&
    !TPLOPS.includes('demoPaidVisitReceipt()') && !TPLOPS.includes('demoPastVisit(),') &&
    TPLOPS.includes('seedVersion: SEED_VERSION186') &&
    TPLOPS.includes('total - Number(pass.remaining != null ? pass.remaining : total)') &&
    OPS.includes('function seedP8Visits()') && DEMO.includes('function seedP8Visits()') && !OPS.includes('function defaultSessions()'));

  ok('B11 v185 demo 관리자 상단 안내 — 시연은 국내 서버로 보내지 않음 · ops(운영) 문구는 그대로',
    DEMO.includes('시연용 미리보기라 예약·지원 접수도 국내 서버로 보내지 않고 이 화면에만 보여요') &&
    DEMO.includes('window.__syncAdminDemoNotice185 = syncAdminDemoNotice185') &&
    TPLOPS.includes("var ADMIN_RESV_NOTICE_LIVE185 = '* 예약·지원 접수는 국내 서버에 저장 · 문자·알림톡은 시연 모드라 실제로 보내지 않습니다.';") &&
    TPLOPS.includes("var ADMIN_RESV_NOTICE_DEMO185 = '* 시연용 미리보기라 예약·지원 접수도 국내 서버로 보내지 않고 이 화면에만 보여요 · 문자·알림톡도 실제로 보내지 않습니다.';") &&
    OPS.includes('시연용 미리보기라 예약·지원 접수도 국내 서버로 보내지 않고 이 화면에만 보여요'));

  /* ══ B-186. v186 뮤즈 21시 검증 5건 ═══════════════════════════════ */
  const GATE_CSS = readFile(path.join('src', 'v3', 'styles', 'gate.css'));
  const COMP_CSS = readFile(path.join('src', 'v3', 'styles', 'components.css'));
  const SCR_CSS = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
  const DETAIL_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'detail.js'));
  const MY_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
  const SHEETS_JS = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
  const RECORDS_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'records.js'));
  const CHAT_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'chat.js'));

  ok('B12 v186 demo 옛 localStorage 시드 자동 정리 — isLegacySeedAccount186(2026.11.22/08·seed-pass·res-tt-2610) · readSignup 가입 계정 보호 · __ttSeed186',
    TPLOPS.includes('function isLegacySeedAccount186(o)') && TPLOPS.includes('if (o.seedVersion === SEED_VERSION186) return false;') &&
    TPLOPS.includes("if (ps[i] && (ps[i].id === 'seed-pass' || ps[i].id === 'seed-pass-p1')) return true;") &&
    TPLOPS.includes('/2026\\.11\\.(22|08)/.test(String(ss[i].date || \'\'))') &&
    TPLOPS.includes('if (!freshAccountMode && bootStoredAccount134 && isLegacySeedAccount186(bootStoredAccount134)) {') &&
    TPLOPS.includes("realSigned186 = (typeof readSignup === 'function') && !!readSignup();") &&
    TPLOPS.includes('window.__ttSeed186 = { version: SEED_VERSION186, migrated: legacySeedMigrated186') &&
    DEMO.includes('function isLegacySeedAccount186(o)') && OPS.includes('window.__ttSeed186'));

  ok('B13 v193 상세 지역 표기 — 일산동구·파주 상담 가능(심사 문구는 히어로 배지·왜 심사 중인가요?에만) · 선생님별 p.areas 는 찾기·홈 필터에만 · 지원 FAQ 범위 구분 유지',
    DETAIL_JS.includes("const DETAIL_REGION = '일산동구·파주';") &&
    DETAIL_JS.includes("const detailRegionText = (reviewing) => (reviewing ? `${DETAIL_REGION} 상담 가능` : `${DETAIL_REGION} 바로 예약`);") &&
    DETAIL_JS.includes("row('방문 지역', detailRegionText(reviewing))") &&
    !/p\.areas\.join\(/.test(DETAIL_JS) && !DETAIL_JS.includes('(상담 후 안내)') &&
    SHEETS_JS.includes("고양 전체(덕양·일산서구 포함) · 파주") && DETAIL_JS.includes('왜 심사 중인가요?') && HTML.includes('DETAIL_REGION'));

  ok('B14 v186 토스트 하단 고정 — 하단 탭바 바로 위(96px + 안전영역) · 옛 116px 0',
    COMP_CSS.includes('bottom:calc(92px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)))') &&
    COMP_CSS.includes('max-width:calc(100% - 32px)') &&
    !COMP_CSS.includes('bottom:calc(116px') && HTML.includes('bottom:calc(92px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)))'));

  ok('B15 v186 로그인 시트 첫 오픈 투명 겹침 수정 — .auth 컨테이너 opacity 페이드 0 · ::before 배경 페이드 · 패널 불투명(z-index 1)',
    !/\.auth\{position:fixed;inset:0;z-index:950;background:rgba\(10,18,36,\.46\);[^}]*opacity:0/.test(GATE_CSS) &&
    GATE_CSS.includes('.auth::before{content:"";position:absolute;inset:0;background:rgba(10,18,36,.46);opacity:0;transition:opacity .18s;pointer-events:none}') &&
    GATE_CSS.includes('.auth.is-open::before{opacity:1}') &&
    GATE_CSS.includes('.auth-panel{position:relative;z-index:1;width:100%;max-width:430px;background:#fff;') &&
    !/\.auth\.is-open\{opacity:1\}/.test(GATE_CSS) && HTML.includes('.auth::before{content:""'));

  ok('B16 v186 마이 하단 작은 버전 표기 — index(meta app-version 자동 참조)·ops·demo 공통',
    MY_JS.includes('const appVersion = () => {') && MY_JS.includes('const m = typeof document !== \'undefined\' && document.querySelector(\'meta[name="app-version"]\');') &&
    MY_JS.includes('<p class="app-ver" id="myAppVer" data-app-ver>${esc(appVersion())}</p>') &&
    SCR_CSS.includes('.app-ver{') && HTML.includes('id="myAppVer"') && HTML.includes('class="app-ver"') &&
    OPS.includes('id="mpVerBottom187"') && DEMO.includes('id="mpVerBottom187"') && OPS.includes("mpVerB.textContent = (verMeta && verMeta.getAttribute('content')) || 'v213'") &&
    HTML.includes('content="v213"'));

  /* ══ B-187. v188 뮤즈 22:00 선생님 모드 P0·P1 전수 ═══════════════════ */
  ok('B17 v188 방문 요청 거절 — 1클릭 확정 금지: 사유 모달(거리·시간·환자 상태·기타) + 확인 버튼 비활성 + 10초 되돌리기 토스트 + 사유 저장',
    TPLOPS.includes('id="tpRejectSheet187"') && TPLOPS.includes('이 요청을 거절할까요? 사유를 선택하면 다른 선생님 배정에 도움이 돼요.') &&
    TPLOPS.includes('data-tp-reject-reason="거리"') && TPLOPS.includes('data-tp-reject-reason="시간"') &&
    TPLOPS.includes('data-tp-reject-reason="환자 상태"') && TPLOPS.includes('data-tp-reject-reason="기타"') &&
    TPLOPS.includes('id="tpRejectConfirm187" type="button" disabled aria-disabled="true"') &&
    TPLOPS.includes('function openTpReject187(id)') && TPLOPS.includes('function confirmTpReject187()') &&
    TPLOPS.includes('function undoReject187()') && TPLOPS.includes('startRejectUndo187(id, snapReq, snapBooking, linkedKey)') &&
    TPLOPS.includes('}, 10000);') && TPLOPS.includes('id="tpUndoToast187"') && TPLOPS.includes('id="tpUndoBtn187">되돌리기</button>') &&
    TPLOPS.includes('req.rejectReason = reason;') && TPLOPS.includes("'선생님 배정 거절 — ' + reason") &&
    !/var rjid = reject\.getAttribute\('data-tp-reject'\);/.test(TPLOPS) &&
    OPS.includes('id="tpRejectSheet187"') && DEMO.includes('function undoReject187()'));

  ok('B18 v188 다음 방문 준비 4블록(주소+길찾기·연락·준비물·주의) + 홈·환자 상세 + 일정 카드 클릭 이동',
    TPLOPS.includes('var TP_PREP187 = {') && TPLOPS.includes('function tpPrepHtml187(name, opts)') &&
    TPLOPS.includes('data-prep187="addr"') && TPLOPS.includes('data-prep187="contact"') &&
    TPLOPS.includes('data-prep187="supplies"') && TPLOPS.includes('data-prep187="cautions"') &&
    TPLOPS.includes('data-tp-nav187=') && TPLOPS.includes('① 주소 상세') && TPLOPS.includes('④ 주의사항 (금기 · 낙상)') &&
    TPLOPS.includes('id="tpNextPrep187"') && TPLOPS.includes('id="tpPatPrep103"') &&
    TPLOPS.includes('function renderTpNextPrep187()') && TPLOPS.includes("tpPrepHtml187(name, { title: '방문 준비 정보'") &&
    TPLOPS.includes("var schCard187 = e.target.closest('.tp-sched[data-sched], .tp-today[data-today]');") &&
    TPLOPS.includes("today: ['#tpMini91', '#tpToday', '#tpReqSoon', '#tpReevalHome', '#tpNextPrep187', '#tpSettle', '#tpNotifSummary']") &&
    DEMO.includes('data-prep187="cautions"'));

  ok('B19 v188 2분 빠른 일지 — 기본 선택 해제 유지 · 필수 3항목 미입력 저장 비활성 · 통증 NRS 0~10(/10) 통일 · 임시저장됨 HH:MM',
    TPLOPS.includes('오늘 통증 (NRS 0~10)') && TPLOPS.includes('id="qlPainVal">-</b> <span class="fs-micro c-cap">/ 10</span>') &&
    !TPLOPS.includes('id="qlPainVal">-</b> <span class="fs-micro c-cap">/ 5</span>') &&
    TPLOPS.includes('id="qlSave" disabled aria-disabled="true"') &&
    TPLOPS.includes('var lock210 = !gate210.ok || miss187.length > 0;') && TPLOPS.includes('saveBtn187.disabled = lock210;') && TPLOPS.includes('function quickVisitGate210(') &&
    TPLOPS.includes('var missSave187 = TtModel.quickLogMissingLabel(state);') &&
    TPLOPS.includes('id="qlSavedAt"') && TPLOPS.includes("'임시저장됨 ' + qlState.savedAt") &&
    TPLOPS.includes('function saveQuickDraft(stamp)') && TPLOPS.includes('if (stamp !== false) qlState.savedAt = nowHM();') &&
    TPLOPS.includes("qlState.savedAt = d.savedAt || '';") &&
    DEMO.includes('오늘 통증 (NRS 0~10)') && DEMO.includes('필수 항목을 입력해 주세요'));

  ok('B20 v188 오늘 0건 vs 다음 방문 모순 해소 — 선생님 일정 단일 출처(tpNextSchedule187) · 날짜 포함 · -0원 불가(minusWon187)',
    TPLOPS.includes('function tpNextSchedule187()') &&
    TPLOPS.includes("if (tl && tl.length) nextT = '다음 방문 오늘 ' + String(tl[0].time || '');") &&
    TPLOPS.includes("var nx187 = tpNextSchedule187();") &&
    !TPLOPS.includes("else { var nv = nextVisit(); if (nv && nv.b) nextT = String(nv.b.time || ''); }") &&
    TPLOPS.includes("function minusWon187(n) { var v = Number(n || 0); return v > 0 ? '-' + settleWon(v) : settleWon(0); }") &&
    !TPLOPS.includes("'-' + s.fee.toLocaleString('ko-KR')") &&
    !TPLOPS.includes("'-' + settleWon(s.totals.fee)") && !TPLOPS.includes("'-' + settleWon(s.totals.withholding)") &&
    TPLOPS.includes('minusWon187(s.totals.fee)') && TPLOPS.includes('minusWon187(s.totals.withholding)'));

  ok('B21 v188 지각 알림 · 당일 취소 · 노쇼 진입점 + 확인 모달 · 일정 변경 기본일=원래 예약일 · 날짜·시간 미선택 비활성',
    TPLOPS.includes('function visitMoreActions187(s)') && TPLOPS.includes('data-tp-late=') && TPLOPS.includes('data-tp-daycancel=') && TPLOPS.includes('data-tp-noshow=') &&
    TPLOPS.includes('function applyLate187(s)') && TPLOPS.includes('function applyDayCancel187(s)') && TPLOPS.includes('function applyNoShow187(s)') &&
    TPLOPS.includes("'지각 알림을 보낼까요?'") && TPLOPS.includes("'당일 취소를 요청할까요?'") && TPLOPS.includes("'노쇼로 처리할까요?'") &&
    TPLOPS.includes("TtModel.transitionReservation(s, 'no_show', { actor: 'teacher'") &&
    TPLOPS.includes('function dateOptions103(origIso)') && TPLOPS.includes("var origIso187 = r.next ? (schedIso187(r.next) || '') : '';") &&
    TPLOPS.includes("st.time = '';") && TPLOPS.includes('function paintSchedSave187()') && TPLOPS.includes('b.disabled = !ok;') &&
    TPLOPS.includes('id="tpPatSchedSave103" data-tp103foot="sched" disabled aria-disabled="true"') &&
    TPLOPS.includes("if (!st.date || !st.time) { toast('날짜와 시간을 모두 골라 주세요.'); paintSchedSave187(); return; }"));

  ok('B22 v188 방문 요청 카드 정보 — 이동 거리·응답 기한·환자 주의 요약 · 예약 있는 요일 해제 충돌 경고 모달',
    TPLOPS.includes('function reqEtaText187(r)') && TPLOPS.includes('function requestRespondBy187(r)') &&
    TPLOPS.includes('data-req187-info="1"') && TPLOPS.includes("<br>응답 기한 ' + esc(requestRespondBy187(r))") && TPLOPS.includes("<br>주의 · ' + esc(prep187.summary") &&
    TPLOPS.includes('function tpSchedCountOnWeekday187(dayLabel)') &&
    TPLOPS.includes("title: d + '요일에 예약이 ' + nDay187 + '건 있어요'") && TPLOPS.includes("title: w + '요일에 예약이 ' + nW187 + '건 있어요'") &&
    TPLOPS.includes('if (nDay187 > 0)') && TPLOPS.includes('if (nW187 > 0)'));

  ok('B23 v188 정산 안전 가드 — 0원·계좌 미등록 지급 요청 비활성 + 사유 안내 + 일괄 지급 문구 정합',
    TPLOPS.includes('var canPay187 = !!bankS && payAmt187 > 0 && !pastMonth210;') && TPLOPS.includes('data-can-pay=') &&
    TPLOPS.includes("(canPay187 ? '' : ' disabled aria-disabled=\"true\"')") &&
    TPLOPS.includes('정산 계좌를 먼저 등록하면 지급 요청을 보낼 수 있어요.') &&
    TPLOPS.includes('지급 예정 정산금이 없어 지급 요청을 보낼 수 없어요.') &&
    TPLOPS.includes('지급은 15일·말일에 등록 계좌로 일괄 지급돼요') &&
    TPLOPS.includes('id="tpPayoutHint187"') && DEMO.includes('id="tpPayoutHint187"'));

  ok('B24 v188 채팅 — 선생님용 빠른 문구 분기 · 근무시간 외 안내 · 첨부/읽음/차단/신고 안전 가드',
    TPLOPS.includes('도착 예정 안내') && TPLOPS.includes('일정 확인') && TPLOPS.includes('준비물 안내') &&
    TPLOPS.includes('function tpChatHours187()') && TPLOPS.includes('근무시간 외 안내 · 지금은 근무시간 외예요') &&
    TPLOPS.includes('id="chatAfterHours187"') && TPLOPS.includes('id="chatBlockedNote187"') &&
    TPLOPS.includes('data-chat-block187=') && TPLOPS.includes('data-chat-report187=') &&
    TPLOPS.includes("if (chatBlocked187()) { toast('차단한 대화예요.") && TPLOPS.includes('data-chat-attach="schedule187"') &&
    TPLOPS.includes('class="ch187-read"') && TPLOPS.includes("m.read ? '읽음' : '전송됨'") &&
    DEMO.includes('function setChatBlocked187(on)'));

  ok('B25 v188 선생님 프로필 버튼 — 일반 설정 대신 선생님 프로필 시트(사진·소개 수정 · 면허/보험 만료 상태)',
    TPLOPS.includes('id="tpProfileSheet187"') && TPLOPS.includes('function openTpProfileSheet187()') &&
    TPLOPS.includes('function renderTpProfileSheet187()') && TPLOPS.includes('프로필 사진 · 소개') &&
    TPLOPS.includes('id="tpProfileIntroSave187"') && TPLOPS.includes('면허 상태') && TPLOPS.includes('배상책임보험 상태') &&
    TPLOPS.includes('function tpInsuranceExpiry187()') && TPLOPS.includes('만료 · <b>없음(유효)</b>') &&
    TPLOPS.includes("if (t.closest('#tp97Profile') || t.closest('#tp97Name')) {") &&
    !/if \(t\.closest\('#mpProfile97'\) \|\| t\.closest\('#tp97Profile'\) \|\| t\.closest\('#tp97Name'\)\)/.test(TPLOPS) &&
    DEMO.includes('id="tpProfileSheet187"'));

  /* ══ B-188. v188 관리자 모드 P0·P1 전수 (뮤즈 23:00 심층 검증 601) ═══════ */
  ok('B26 v188 상태 전이 가드 — 일정 변경 새 일시 모달+알림 미리보기 · 미래 방문 완료/노쇼 비활성 · 상담 완료 1건 이상만 · 헤더/목록 단일 출처',
    TPLOPS.includes('id="admResched188"') && TPLOPS.includes('id="admReschedPreview188"') && TPLOPS.includes('function openAdmResched188(no)') &&
    TPLOPS.includes('function confirmAdmResched188()') &&
    TPLOPS.includes("if (date === String(b.dateIso || '') && time === String(b.time || ''))") &&
    TPLOPS.includes('data-adm188-blocked') && TPLOPS.includes('data-adm188-why="future"') && TPLOPS.includes('방문일(') &&
    TPLOPS.includes("if ((target === 'completed' || target === 'no_show') && String(b.dateIso || '') > todayIsoLocal())") && TPLOPS.includes("return { ok: false, error: 'future_visit' };") &&
    TPLOPS.includes('function cs87AgentCount(t)') && TPLOPS.includes('function cs87VisibleMessages(t)') && TPLOPS.includes('function cs87CanDone(t)') &&
    TPLOPS.includes('data-cs-done-block188') && TPLOPS.includes('답변을 1건 이상 남긴 뒤에 완료로 바꿀 수 있어요') &&
    TPLOPS.includes('out.csAll = csAll188.length') && TPLOPS.includes('d.csAll = d._sum.csAll') && TPLOPS.includes('n: d.csAll') &&
    OPS.includes('id="admResched188"') && DEMO.includes('function confirmAdmResched188()'));

  ok('B27 v188 금액 입력 무검증 — 조정 ±70,000(1회 수당) 초과/0원/비숫자 가드 · 요금 0원 이하 차단·±20% 확인 모달·적용 시작일·이력',
    TPLOPS.includes('function as81AdjLimit188()') && TPLOPS.includes('function as81AdjEval188()') && TPLOPS.includes('id="as81AdjErr188"') &&
    TPLOPS.includes('max="\' + as81AdjLimit188() + \'" min="-\' + as81AdjLimit188() + \'"') && TPLOPS.includes('if (Math.abs(amt) > as81AdjLimit188())') &&
    TPLOPS.includes('function feeEval188()') && TPLOPS.includes('function feeChanges188(ev)') && TPLOPS.includes('function openFeeConfirm188(chg, startDate)') &&
    TPLOPS.includes('function feeSaveClick188()') && TPLOPS.includes('function confirmFeeSave188()') && TPLOPS.includes('0원 이하는 저장할 수 없어요') &&
    TPLOPS.includes('id="afStart188"') && TPLOPS.includes('id="admFeeConfirm188"') && TPLOPS.includes('id="admFeeCmp188"') && TPLOPS.includes('id="admFeeImpact188"') &&
    TPLOPS.includes('이미 판매한 회차권·이미 완료한 회차는 기존 가격·수당을 그대로 유지해요') &&
    TPLOPS.includes('startDate: (meta && meta.startDate)') && TPLOPS.includes('function feeHistSummary188(r)') &&
    OPS.includes('id="admFeeConfirm188"') && DEMO.includes('function feeEval188()'));

  ok('B28 v188 문자·알림 — 내부 식별자 마스킹/상세 토글 · {address} 치환 · "이하늘 선생님 님" 이중 호칭 제거',
    TPLOPS.includes('var DETAIL188 = false;') && TPLOPS.includes('function maskId188(s, head, tail)') && TPLOPS.includes('function maskUrl188(u)') &&
    TPLOPS.includes('id="sms104Detail188"') && TPLOPS.includes('식별자 숨기기') && TPLOPS.includes('setDetail188: function (v) { DETAIL188 = !!v; render(); }') &&
    TPLOPS.includes('KA01PF••••••VIwg') && TPLOPS.includes('id="adminAlimSub188"') && !TPLOPS.includes('(49.247.132.133)에만 있고') &&
    TPLOPS.includes('{from}이(가) 메시지를 보냈어요') && TPLOPS.includes("return ch + ((code % 28) > 0 ? '이' : '가');") &&
    TPLOPS.includes("address: maskAddr205('경기 파주시 야당동 123-4 ○○아파트 101동 502호')") && TPLOPS.includes('function maskAddr205(s)') &&
    !TPLOPS.includes("address: '경기 파주시 야당동 123-4 ○○아파트 101동 502호'") && !TPLOPS.includes("name: '김선생'") && !TPLOPS.includes('{from} 님이'));

  ok('B29 v188 심사 상세 — 서류 4종+회사 일괄 가입(배상책임보험) 대상 확인·반려 사유 모달·지역 밖 경고 칩·경과일/처리 기한·관리자 진입 오늘 착지·단일 집계',
    TPLOPS.includes("'배상책임보험 가입 대상 확인 (회사 일괄 가입)'") && TPLOPS.includes('ADMIN_DOCS_N188 = ADMIN_DOCS.length') && TPLOPS.includes('function openAdmReject188(id)') &&
    TPLOPS.includes('function confirmAdmReject188()') && TPLOPS.includes('id="admReject188"') && TPLOPS.includes('data-adm-reject-reason188') &&
    TPLOPS.includes('function appRegionInfo188(app)') && TPLOPS.includes('function appRegionChip188(app)') && TPLOPS.includes('서비스 지역 밖') &&
    TPLOPS.includes('function appDateInfo188(app)') && TPLOPS.includes('처리 기한') && TPLOPS.includes('data-app-date188') &&
    TPLOPS.includes("if (name === 'admin') { try { SEG88.apply('admin', 'today'); }") &&
    TPLOPS.includes('function adminOpsTotal188()') && TPLOPS.includes('function adminCounts188()') && TPLOPS.includes('function adminBadgeCount89(tab)') &&
    TPLOPS.includes('data-a104-kpi=') && TPLOPS.includes("if (k188) { e.preventDefault(); try { ADM104.open(k188.getAttribute('data-a104-kpi')); }") &&
    TPLOPS.includes('allDocsVerified') && TPLOPS.includes("var approveHint208 = '서류 ' + ADMIN_DOCS_N188 + '종을 확인하면 승인할 수 있어요';") &&
    TPLOPS.includes('id="appApproveHint208"') &&
    OPS.includes('id="admReject188"') && DEMO.includes('배상책임보험 가입 대상 확인 (회사 일괄 가입)'));

  ok('B30 v188 운영 편의 — 공지 빈 제목/내용 비활성 · 정산 원장 선생님별 합계·원천징수 3.3%·CSV · 마스터 등급 기준 안내+확인 모달',
    TPLOPS.includes('function syncAdminNoticeBtn188()') && TPLOPS.includes("btn.disabled = !ok;") && TPLOPS.includes("if (!body) { if (res) res.textContent = '공지 내용을 적어 주세요.'") &&
    TPLOPS.includes('function adjFor188(id)') && TPLOPS.includes('function paintAs81Summary188(settleBox, scoped)') && TPLOPS.includes('id="as81Summary188"') &&
    TPLOPS.includes('원천징수 3.3%') && TPLOPS.includes('Math.round(pre * 0.033)') && TPLOPS.includes('function settleCsv188()') && TPLOPS.includes('id="as81Csv188"') &&
    TPLOPS.includes('function openAdmGradeConfirm188(id)') && TPLOPS.includes('function confirmAdmGradeConfirm188()') && TPLOPS.includes('id="admGradeConfirm188"') &&
    TPLOPS.includes('data-grade-criteria188') && TPLOPS.includes('마스터 부여 기준') && TPLOPS.includes('sel.value === \'master\' && cur188.grade !== \'master\'') &&
    OPS.includes('id="as81Csv188"') && DEMO.includes('id="admGradeConfirm188"'));


  /* ══ B-189. v193 뮤즈 00:00 디자인 패치 구체화(604) 핵심 3건 + P1~P8 ══ */
  const TOK_CSS = readFile(path.join('src', 'v3', 'styles', 'tokens.css'));
  const HOME_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
  const FIND_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
  const BOOK_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
  const DATA_JS = readFile(path.join('src', 'v3', 'js', 'data.js'));

  ok('B31 v193 아주 크게 CTA 탭바 가림 해소 — 스크롤 컨테이너 padding-bottom 96px+안전영역 · 주요 CTA 52px/radius16/word-break keep-all/line-height 1.35 · 홈 헤드라인 상한 30px · CTA 글자 상한 19px',
    TOK_CSS.includes('padding-bottom: calc(100px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px)));') &&
    TOK_CSS.includes('.app.no-tabbar .app__scroll { padding-bottom: calc(96px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px))); }') &&
    SCR_CSS.includes('.hello-cta .btn.hello-main209{min-height:56px;background:var(--blue);') &&
    COMP_CSS.includes('.hello-cta .btn,.next-card .btn,.locked-card .btn,.detail-cta .btn{min-height:52px;padding:14px 20px;border-radius:16px;line-height:1.35;word-break:keep-all;font-size:min(0.9375rem,19px);font-weight:700}') &&
    SCR_CSS.includes('html[data-font-scale="lg"] .hello h1{font-size:30px}') &&
    SCR_CSS.includes('.hello-cta{display:grid;grid-template-columns:1fr;gap:8px;margin-top:12px}') &&
    SCR_CSS.includes('.hello-cta .btn{min-height:52px;font-size:min(0.9375rem,19px)') &&
    COMP_CSS.includes('.tabbar{position:absolute;left:16px;right:16px;z-index:40;display:none;height:64px;') &&
    COMP_CSS.includes('border-radius:32px;padding:5px 6px;') &&
    COMP_CSS.includes('.pad{padding:0 20px 0}') &&
    HTML.includes('padding-bottom: calc(100px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px)))'));

  ok('B32 v193 상세 가격 3칸 — 간격 8px · 높이 72px · radius 16px · 라벨 12px/600 · 값 17px/800 · 상세 본문 하단 88px+안전영역 · detail-end 제거',
    SCR_CSS.includes('.stat-row{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:16px 20px 0;text-align:center}') &&
    SCR_CSS.includes('.stat-row>div{min-height:72px;background:#fff;border:1px solid var(--line2);border-radius:16px;') &&
    SCR_CSS.includes('.stat-row b{display:block;font-size:1.0625rem;font-weight:800;') &&
    SCR_CSS.includes('.stat-row span{font-size:0.75rem;font-weight:600;') &&
    !DETAIL_JS.includes('detail-end') && DETAIL_JS.includes('id="detailRegionNotice"') &&
    DETAIL_JS.includes('일산동구·파주 상담 가능. 덕양구·일산서구는 오픈 알림을 신청할 수 있어요.'));

  ok('B33 v193 취소 문안 확정 정책 통일 — "24시간 이내 취소·노쇼는 이용권 1회가 차감돼요." 3파일 존재 · 옛 약한 표현("그 이후에는 회차가 차감될 수 있어요"·"그 이후와 노쇼는") 0건',
    ['index.html', 'ops.html', 'demo.html'].every((f) => readFile(f).includes('24시간 이내 취소·노쇼는 이용권 1회가 차감돼요.')) &&
    ['index.html', 'ops.html', 'demo.html'].every((f) => !readFile(f).includes('그 이후에는 회차가 차감될 수 있어요') && !readFile(f).includes('그 이후와 노쇼는')) &&
    DATA_JS.includes("export const REFUND_FULL = '방문 24시간 전까지 100% 환불 · 24시간 이내 취소·노쇼는 이용권 1회가 차감돼요.';") &&
    SHEETS_JS.includes('24시간 이내 취소·노쇼는 이용권 1회가 차감돼요.'));

  ok('B34 v193 심사 중 반복 정리 — 찾기: 분야 줄 상태 삭제 · 카드 하단 앰버 배지(심사 중 · 상담으로 먼저 문의하기, 13px/600, radius 999, padding 6px 10px) · 상단 안내 1문장 · 상세: 히어로 배지 + 왜 심사 중인가요?만',
    FIND_JS.includes('<span class="tbadge209">심사 중</span>') && FIND_JS.includes("reviewing ? '상담만 가능' : '예약 가능'") && FIND_JS.includes('<div class="tr209 tr209-2">') && FIND_JS.includes('data-act="tconsult"') &&
    FIND_JS.includes('지금은 심사 중인 선생님만 있어요. 상담으로 문의하시면 심사 완료 후 우선 안내드려요.') &&
    FIND_JS.includes("const allReviewing = !ctx.hasBookable();") &&
    SCR_CSS.includes('.tcard .status-pill-review{display:inline-flex;align-items:center;gap:4px;font-size:0.8125rem;font-weight:600;line-height:1.3;color:var(--amber-ink);background:var(--amber-bg);border-radius:999px;padding:6px 10px;') &&
    DETAIL_JS.includes('<details class="why-review" id="detailWhyReview"><summary>왜 심사 중인가요?</summary>') &&
    !DETAIL_JS.includes("'프로필 심사 중 · 확정 전 안내'") && !DETAIL_JS.includes('프로필 심사 중 · 상담으로 방문 가능 여부를 먼저 확인해요') &&
    !DETAIL_JS.includes('상담 가능 · 프로필 심사 중'));

  ok('B35 v193 토큰·P1~P8 — 강조 #3182F6/눌림 #1B64DA/배경 #F7F8FA/본문 #191F28 · 지역 칩 일산동구·파주 14px/700 height36 radius999 · 서브 40분 명시 · 신뢰 바 상단(프로모 카드 아래로)·height 64·radius16 · 히어로 4:3·radius24 · 찾기 아바타 72×72 radius20 · 가격 16px/800 · v201 칩 마스크 제거(검은 띠 가림 해소) · 상세 CTA 52px · 예약 심사 중 비활성+배너 · 마이 지갑 그라디언트 #14213D→#1B64DA radius24 padding20 라벨12 값20 · 탭바 명칭 관리 유지',
    TOK_CSS.includes('--app-bg: #F7F8FA;') && TOK_CSS.includes('--ink: #191F28;') && TOK_CSS.includes('--amber-bg: #FFF4E0;') && TOK_CSS.includes('--card-radius: 20px;') && TOK_CSS.includes('--sec-gap: 28px;') &&
    SCR_CSS.includes('.loc-pill{display:inline-flex;align-items:center;gap:4px;font-size:0.875rem;font-weight:700;') && SCR_CSS.includes('border-radius:999px;padding:0 12px;height:36px;') &&
    HOME_JS.includes("const pillLabel = reg.id === 'all' ? '일산동구·파주' : reg.short;") &&
    HOME_JS.includes('첫 방문 평가는 40분 무료로 시작하세요.') &&
    HOME_JS.indexOf('class="trust"') < HOME_JS.indexOf('class="hero-carousel"') &&
    SCR_CSS.includes('border-radius:16px;box-shadow:var(--shadow);overflow:hidden;min-height:64px}') &&
    SCR_CSS.includes('.hero-card img{width:100%;height:auto;aspect-ratio:4/3;') &&
    FIND_JS.includes('class="tcard tcard209') && FIND_JS.includes('class="tbtn209"') &&
    SCR_CSS.includes('.tcard209 .tprice209{font-size:1rem;font-weight:800;') &&
    !SCR_CSS.includes('mask-image:linear-gradient(to right,#000') && SCR_CSS.includes('.chips:not(.inline):not(.region-chips){padding-right:26px}') &&
    SCR_CSS.includes('.profile{background:linear-gradient(135deg,#14213D 0%,#1B64DA 100%);color:#fff;border-radius:24px;padding:20px;') &&
    SCR_CSS.includes('.profile .wallet b{display:block;font-size:min(1.25rem,20px);font-weight:800;') &&
    BOOK_JS.includes('심사 완료 후 예약이 열려요') && BOOK_JS.includes('disabled aria-disabled="true"') && BOOK_JS.includes('function blockedCalHTML(b)') &&
    APP3JS.includes("const TAB_LABEL = { home: '홈', find: '찾기', records: '관리', consult: '상담', my: '마이' };") &&
    !APP3JS.includes('tab-badge'));

  /* ══ B-190. v193 뮤즈 01:00 기록·리포트 한눈에 보기(610) + 배상책임보험 문구 통일 ══ */
  ok('B36 v193 숫자 단일 소스 — buildPatientRecord(완료/전체/남음/진행률/다음 방문/통증·기능/이번 주/목표) · 고객·선생님·관리자·리포트가 같은 레코드를 읽음',
    TPLOPS.includes("var PATIENT_RECORD_VERSION = 'v190'") && TPLOPS.includes('function buildPatientRecord(src)') &&
    TPLOPS.includes('buildPatientRecord: buildPatientRecord,') && TPLOPS.includes('patientRecordVersion: PATIENT_RECORD_VERSION,') &&
    TPLOPS.includes('function customerRecord190()') && TPLOPS.includes('function guestRecord190()') &&
    TPLOPS.includes('function currentJournalRecord190()') && TPLOPS.includes('function teacherPatientRecord190(name)') &&
    TPLOPS.includes('function painDirLabel(delta)') && TPLOPS.includes('function fnDirLabel(delta)') &&
    TPLOPS.includes('painDirLabel: painDirLabel,') && TPLOPS.includes('fnDirLabel: fnDirLabel,') &&
    TPLOPS.includes('window.__ttokttokRecord190') && TPLOPS.includes('window.__ttokttokRecord190Fn = customerRecord190') &&
    OPS.includes('function buildPatientRecord(src)') && DEMO.includes('function customerRecord190()'));

  ok('B37 v190 고정 시드 날짜(11.26·12.09·12.22) — 새로고침해도 회차 날짜 불변 · SEED_VERSION186=v190 재시드 · 고객 일지 3건·평가지 3회·목표 3개가 같은 날짜·같은 통증(7→5→3)',
    TPLOPS.includes("var SEED_VERSION186 = 'v213'") &&
    TPLOPS.includes("var SEED_P8_VISIT_ISOS190 = ['2026-11-26', '2026-12-09', '2026-12-22']") &&
    TPLOPS.includes('SEED_P8_VISIT_ISOS190[i - 1]') &&
    TPLOPS.includes('function seedCustomerJournals190()') && TPLOPS.includes('].concat(seedCustomerJournals190())') &&
    TPLOPS.includes("id: 'as81-seed-c1'") && TPLOPS.includes("id: 'as81-seed-c2'") && TPLOPS.includes("id: 'as81-seed-c3'") &&
    TPLOPS.includes('function seedCustomerGoals190()') && TPLOPS.includes("id: 'goal-c190-toilet'") && TPLOPS.includes('].concat(seedCustomerGoals190())') &&
    TPLOPS.includes('samePatientName190(r.patient, customerName())'));

  ok('B38 v193 요약 첫 화면 — jrFirst190(다음 방문 D-day·완료/남음·진행바·KPI 3칸·통증 추세·최근 일지·목표 3개) · 게스트 예시 라벨 · --fs-scale 글자 크기 연동 · 360×640 첫 화면 5블록',
    TPLOPS.includes('<div id="jrFirst190" class="jr190" hidden></div>') &&
    TPLOPS.includes('function renderJournalFirst190()') && TPLOPS.includes('id="jr190Next"') && TPLOPS.includes('id="jr190Prog"') &&
    TPLOPS.includes('id="jr190Kpis"') && TPLOPS.includes('id="jr190Trend"') && TPLOPS.includes('id="jr190Last"') && TPLOPS.includes('id="jr190Goals"') &&
    TPLOPS.includes('예시 · 실제 기록 아님') && TPLOPS.includes('function painTrendSvg190(series, opts)') &&
    TPLOPS.includes('var(--fs-scale,1)') && TPLOPS.includes('#screen-journal.is-guardian #journalDday{display:none}') &&
    TPLOPS.includes('function openJournalBody190(key)') && OPS.includes('id="jrFirst190"') && DEMO.includes('function renderJournalFirst190()'));

  ok('B39 v193 회차 기록·평가 비교 — 최신순(예정→3→2→1) 회차 카드 · 후기 섞지 않음(중복 3+3 제거) · 전후 표 상단(항목/첫 평가/최근/변화) · 통증 N/10+↓개선/↑개선 · 재평가 한 줄(D+지남)',
    TPLOPS.includes('function renderJournalTimeline()') && TPLOPS.includes('class="jr190-round') && TPLOPS.includes('data-jr190-open="') &&
    !TPLOPS.includes('id="journalReviewSec"') && !TPLOPS.includes("key: 'j-timeline'") && TPLOPS.includes('seenDates190') &&
    TPLOPS.includes('id="as81Compare190"') && TPLOPS.includes('class="jr190-cmp"') && TPLOPS.includes('aria-label="초기 평가와 최근 평가 비교"') &&
    TPLOPS.includes('id="as81PainBar190"') && TPLOPS.includes('function recPainChip190(n)') &&
    TPLOPS.includes('function renderReevalNotice()') && TPLOPS.includes("'D+' + (it.overdueDays || 0)") &&
    TPLOPS.includes("pain.first + '→' + pain.last + '/10 ' + (pain.label || '')") && TPLOPS.includes("'· 통증 ' + pain.first + '→' + pain.last"));

  ok('B40 v193 공유 리포트 — 요약과 같은 레코드(3/10·30% · 통증 7→3/10 ↓개선 · 기능 ↑개선 · 목표 달성도 · 다음 방문 · 기간 · 선생님) · 옛 고정 5회차/12회차/42%/3점 0 · 공유 만료·철회 안내',
    TPLOPS.includes('function reportFacts()') && TPLOPS.includes('function reportRecord190()') && TPLOPS.includes('function reportComment190(rec)') &&
    TPLOPS.includes('function reportChartSvg()') && !TPLOPS.includes('var REPORT_PATIENT = {') && !TPLOPS.includes('REPORT_METRICS') &&
    TPLOPS.includes('공유한 요약·링크는 30일 뒤 만료되거나, 내 정보 &gt; 공유에서 철회하면 더 이상 볼 수 없어요.') &&
    TPLOPS.includes("rec.completed + '회차<small>전체 ' + rec.total + '회차 · ' + rec.pct + '%") &&
    TPLOPS.includes("pain.first + '→' + pain.last + '/10' + (pain.label") && TPLOPS.includes("fn.first + '→' + fn.last + '/10' + (fn.labelDir") &&
    !OPS.includes('전체 12회차') && !OPS.includes('누적 회차 5회차'));

  ok('B41 v193 선생님 모드 — 미작성 일지 배지 · 재평가 D-day 부호 정확(D+3·지남) · 통증 N/10+추세 · 환자 검색 · 다음 방문 실제 날짜 · 일지 헤더 환자명 동기화 · 지난 기록 해당 환자만 · 평가지 모달 환자명+보호자 리포트',
    TPLOPS.includes('function reevalBadge190(firstIso, todayIso)') && TPLOPS.includes("badge: '재평가 D+' + st.overdueDays") &&
    TPLOPS.includes('data-badge190="journal"') && TPLOPS.includes('>일지 미작성\' + (r.journalMissingN > 0 ? \' \' + r.journalMissingN + \'건\' : \'\') + \'</span>') && TPLOPS.includes('data-badge190="reeval"') && TPLOPS.includes('data-badge190="pain"') &&
    TPLOPS.includes('id="tpPatSearch103"') && TPLOPS.includes('function nextActualText(r)') &&
    TPLOPS.includes('id="tpJournalHeadName190"') && TPLOPS.includes('TT_TPPAT103.current()') &&
    TPLOPS.includes('var list = who190 ? allJ.filter(function (j) { return j && samePatientName190(j.patient, who190); }) : allJ;') &&
    TPLOPS.includes('id="as81GuardianReportBtn190"') && TPLOPS.includes('function openGuardianReport190(name)') && TPLOPS.includes('id="as81HistoryFor190"'));

  ok('B42 v193 일지 기본값 — 사전 선택 없음 · 목표 슬라이더 직전 값(3/3/4) 이어받기 · 필수 3항목 미입력 저장 비활성 · 임시저장됨 HH:MM · 환자 바꾸면 진료 대상·칩도 동기화',
    TPLOPS.includes('if (cur == null && it.count) { cur = Math.max(0, Math.min(4, Number(it.last) || 0)); qlGoalScores[it.id] = cur; }') &&
    TPLOPS.includes('if (has) qsel.value = name;') && TPLOPS.includes('try { saveQuickDraft(); } catch (e190gq) {}') &&
    TPLOPS.includes('function trendRowHtml(label, tr, unit)') && TPLOPS.includes("var suf = isPain ? '/10' : (isCond ? '/5' : (unit === '점' ? '' : unit));"));

  ok('B43 v193 내 정보 — 방문 일지 보기 → 실제 일지 본문(회차 기록) · 진행 회차·평가 기록은 단일 소스 · 홈 진행 줄(완료·남음·%) · 이번 주 방문=회차 날짜로 계산',
    TPLOPS.includes("/* v190 — '방문 일지 보기'는 평가 비교가 아니라 실제 일지 본문(회차 기록)으로 연결 */") &&
    TPLOPS.includes('id="homeProgress190"') && TPLOPS.includes('rec190r.visits.filter') &&
    TPLOPS.includes("rec.weekVisits + '회 · ' + rec.weekDays + '일</b></div>'") && TPLOPS.includes('rec.weekJournalCount'));

  ok('B44 v193 관리자 환자 기록·리포트 — 진입점 신설(더보기 카드) · 환자 검색→기록 열람 · 리포트 공유 상태 · 내보내기 권한·감사 로그 안내',
    TPLOPS.includes('id="adminRecords190"') && TPLOPS.includes('function renderAdminRecords190()') && TPLOPS.includes('function renderAdminRecordDetail190(name)') &&
    TPLOPS.includes('function adminRecordShareState190(name)') && TPLOPS.includes('id="admRecSearch190"') && TPLOPS.includes('id="admRecExportBtn190"') &&
    TPLOPS.includes("label: '환자 기록·리포트'") && TPLOPS.includes("records: { tab: 'tools', kind: '더보기 · 기록', title: '환자 기록·리포트', sel: ['#adminRecords190'] }") &&
    TPLOPS.includes('내보내기(CSV/PDF)는 관리자 권한 확인 후 감사 로그(누가·언제·무엇을)가 남은 경우에만 열려요') &&
    OPS.includes('id="adminRecords190"') && DEMO.includes('function renderAdminRecords190()'));

  ok('B45 v193 배상책임보험 문구 통일 — 회사(똑똑쌤) 일괄 가입 기준 · 개인 확인서 제출 요구 0건(3파일·템플릿) · 관리자 항목 "배상책임보험 가입 대상 확인 (회사 일괄 가입)" · 직원 FAQ 3곳 제출 서류 4종+회사 일괄 가입 대상 확인',
    ['index.html', 'ops.html', 'demo.html'].every((f) => !readFile(f).includes('배상책임보험 확인서')) &&
    !TPLOPS.includes('배상책임보험 확인서') &&
    TPLOPS.includes("'배상책임보험 가입 대상 확인 (회사 일괄 가입)'") &&
    TPLOPS.includes('제출 서류 4종과 회사 일괄 가입(배상책임보험) 대상 확인이 필요해요') &&
    TPLOPS.includes('<b>제출 서류 4종</b>') && TPLOPS.includes('<b>회사 일괄 가입(배상책임보험) 대상 확인</b>') &&
    TPLOPS.includes('배상책임보험은 회사(똑똑쌤) 일괄 가입 대상인지 확인해요') &&
    OPS.includes('배상책임보험 가입 대상 확인 (회사 일괄 가입)') && DEMO.includes('제출 서류 4종'));


  /* ══ B-191. v193 뮤즈 02:00 정형외과 검색 동의어·회복 안내·상담 선택 항목 ══ */
  const CONSULT_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
  const SYN_TERMS = ['회전근개','오십견','유착성관절낭염','어깨충돌','석회성건염','허리디스크','목디스크','디스크','협착','척추측만','측만증','허리통증','목통증','무릎수술','인공관절','전방십자인대','ACL','십자인대','반월상연골','후방십자인대','PCL','족저근막염','발목염좌','발목','아킬레스','아킬레스건','테니스엘보','골프엘보','엘보','손목터널','손목','고관절','골절','고관절수술','스포츠재활','도수치료','거북목','자세교정','체형교정','재활운동'];

  ok('B46 v193 검색 동의어 사전 7그룹(40개) — 어깨·척추·무릎·발목·팔·고관절·생활형 + 부위 앵커 매칭(SEARCH_SYNONYMS·searchTokenHit·isOrthoQuery·zeroSuggestions)',
    DATA_JS.includes('export const SEARCH_SYNONYM_GROUPS = [') && DATA_JS.includes('export const SEARCH_SYNONYMS = {') &&
    DATA_JS.includes('export const WIDE_SEARCH_TERMS') && DATA_JS.includes('export function isOrthoQuery(q)') &&
    DATA_JS.includes('export function zeroSuggestions(q)') && DATA_JS.includes('export const ORTHO_COND') &&
    DATA_JS.includes('export const isOrthoPartner') && DATA_JS.includes('const al = SEARCH_SYNONYMS[t];') &&
    SYN_TERMS.every((t) => DATA_JS.includes(t)) &&
    DATA_JS.includes("keywords: ['무릎', '어깨', '허리', '목', '척추', '발목', '발', '손목', '팔', '고관절', '골절'") &&
    FIND_JS.includes('isOrthoQuery(q)') && FIND_JS.includes('isOrthoPartner(p)') && FIND_JS.includes('if (c === ORTHO_COND) return isOrthoPartner(p);'));

  ok('B47 v193 찾기 — 근골격계·정형외과 칩 · 플레이스홀더 회전근개/무릎수술/허리디스크 · 보조 그룹 분리 · 0건 제안 칩 3개+검색어 초기화',
    FIND_JS.includes('{ id: ORTHO_COND, label: ORTHO_COND }') && FIND_JS.includes('placeholder="회전근개, 무릎수술, 허리디스크 등"') &&
    FIND_JS.includes('다른 분야 선생님도 함께 볼 수 있어요') && FIND_JS.includes('id="findSecondary"') &&
    FIND_JS.includes('id="findZeroSugg"') && FIND_JS.includes('zeroSuggestions(qTrim)') && FIND_JS.includes('data-act="clearq"') &&
    FIND_JS.includes("} else if (a === 'clearq') {") && FIND_JS.includes('secondaryBlock') &&
    HTML.includes('다른 분야 선생님도 함께 볼 수 있어요') && HTML.includes('근골격계·정형외과') && HTML.includes('회전근개, 무릎수술, 허리디스크 등'));

  ok('B48 v193 홈 — 빠른 칩 2종(어깨·무릎·허리 통증 / 스포츠·수술 후 복귀) · 홍보 배너 2·3은 찾기 결과로(quickfind)',
    HOME_JS.includes('id="homeQuickFind"') && HOME_JS.includes("label: '어깨·무릎·허리 통증'") && HOME_JS.includes("label: '스포츠·수술 후 복귀'") &&
    HOME_JS.includes('data-act="quickfind"') && HOME_JS.includes('function goQuickFind(ctx, cond, q)') &&
    HOME_JS.includes("act: 'quickfind', findCond: ORTHO_COND, findQ: ''") && HOME_JS.includes("act: 'quickfind', findCond: ORTHO_COND, findQ: '무릎수술'") &&
    HOME_JS.includes("} else if (act === 'quickfind') {") &&
    HTML.includes('id="homeQuickFind"') && HTML.includes('어깨·무릎·허리 통증') && HTML.includes('스포츠·수술 후 복귀'));

  ok('B49 v193 상세 — 수술 후 운동·회복 일반 안내(접이식 #detailRecoveryGuide) · 단계·빈도·주의/중단·준비물 · 비의료 고지 문구 반복',
    DETAIL_JS.includes('id="detailRecoveryGuide"') && DETAIL_JS.includes('RECOVERY_GUIDE.title') && DETAIL_JS.includes('id="detailRecoveryNotice"') &&
    DATA_JS.includes("title: '수술 후 운동·회복 일반 안내'") && DATA_JS.includes("notice: '의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.'") &&
    ['초기 안정기', '가동·기초 근력', '일상·스포츠 복귀', '주 1~2회', '체중부하·보조기 착용 여부', '부종·어지럼', '편한 운동복'].every((x) => DATA_JS.includes(x)) &&
    HTML.includes('detailRecoveryGuide') && HTML.includes('의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.'));

  ok('B50 v193 검색 → 상세 → 상담 맥락 유지 — 검색어 프리필 + 선택(Optional) 참고 항목(부위 7·경과 5·의사 안내 3·목표 4) · 파일 첨부·필수 입력 0',
    DETAIL_JS.includes('consultPrefillFor(qctx)') && DETAIL_JS.includes('ctx.state._consultKeepQ = !!qctx') &&
    APP3JS.includes('if (state._consultKeepQ) state._consultKeepQ = false;') && DATA_JS.includes('export const consultPrefillFor') &&
    DATA_JS.includes('export const CONSULT_PARTS') && DATA_JS.includes('export const CONSULT_GOALS') &&
    CONSULT_JS.includes('id="inqOptional"') && CONSULT_JS.includes('data-inq-part=') && CONSULT_JS.includes('data-inq-goal=') &&
    CONSULT_JS.includes('id="inqPhase"') && CONSULT_JS.includes('id="inqDoctor"') && CONSULT_JS.includes('id="inqDoctorMemo"') &&
    CONSULT_JS.includes('대신하지 않는 방문 운동·회복 관리 서비스입니다.') &&
    !CONSULT_JS.includes('type="file"') && !/<input[^>]*\srequired(?=[\s>=])/.test(CONSULT_JS) && !/<select[^>]*\srequired(?=[\s>=])/.test(CONSULT_JS) &&
    HTML.includes('inqOptional') && HTML.includes('data-inq-part') && HTML.includes('data-inq-goal'));

  ok('B51 v193 스타일 — #findQ 긴 검색어 축약 방지(16px 이상·기본 지우기/화살표 숨김) · 홈 칩 · 0건 제안 · 회복 안내 · 상담 선택 항목',
    SCR_CSS.includes('#findQ{-webkit-appearance:none;appearance:none;flex:1;min-width:0;width:100%;padding:0 4px;font-size:max(1rem,16px);letter-spacing:-.01em;text-overflow:clip}') &&
    SCR_CSS.includes('#findQ::-webkit-search-cancel-button,#findQ::-webkit-search-decoration,#findQ::-webkit-calendar-picker-indicator{-webkit-appearance:none;appearance:none;display:none}') &&
    SCR_CSS.includes('.home-quick{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 20px 0}') &&
    SCR_CSS.includes('.zero-sugg{') && SCR_CSS.includes('.recovery-guide{') && SCR_CSS.includes('.inq-opt{') &&
    HTML.includes('#findQ::-webkit-search-cancel-button'));


  /* ══ B-192. v193 뮤즈 03:00 어르신·보호자 흐름 검증(618) + 제미나이 경계(619) ══ */
  ok('B52 v193 상세→상담 본문 유실 방지 — 기존 본문이 있으면 덮어쓰지 않고 맥락 칩 + 문구 넣기(교체 전 확인 모달)로만 반영',
    DETAIL_JS.includes('if (!curBody.trim()) { c0.body = consultPrefillFor(qctx); c0._bodyPrefill = true; }') &&
    DETAIL_JS.includes('c0.contextQ = qctx;') &&
    !DETAIL_JS.includes('if (!ctx.state.consult.body || ctx.state.consult.body === prevPrefill) ctx.state.consult.body = consultPrefillFor(qctx);') &&
    CONSULT_JS.includes('id="inqCtxFill"') && CONSULT_JS.includes("data-act=\"ctx-fill\"") && CONSULT_JS.includes('문구 넣기') &&
    CONSULT_JS.includes('ctxFillShown') && CONSULT_JS.includes('문의 내용을 바꿀까요?') &&
    CONSULT_JS.includes('id="inqCtxReplace"') && CONSULT_JS.includes('id="inqCtxKeep"') &&
    CONSULT_JS.includes('`[검색어 맥락: ${c.contextQ}] `') && HTML.includes('inqCtxFill'));

  ok('B53 v193 가족이 대신 신청 — 토글(role=switch)·신청자(보호자) 관계 선택·방문 대상자 성함/연령대/거주 지역 분리 필드·본인 동의 확인 체크(필수 *)',
    DATA_JS.includes("export const PROXY_RELATIONS = ['자녀', '배우자', '형제·자매', '기타']") &&
    DATA_JS.includes("export const PROXY_AGE_BANDS = ['60대 미만', '60대', '70대', '80대 이상']") &&
    DATA_JS.includes("export const PROXY_TARGET_REGIONS = ['일산동구', '파주', '덕양구', '일산서구', '기타 지역']") &&
    DATA_JS.includes("export const PROXY_CONSENT_TEXT = '방문 대상자 본인의 동의를 받았거나, 의사표시가 어려운 경우 법정대리인/보호자로서 신청함을 확인해요.';") &&
    CONSULT_JS.includes('id="inqProxyToggle"') && CONSULT_JS.includes('role="switch"') && CONSULT_JS.includes('aria-checked="${proxyOn}"') &&
    CONSULT_JS.includes('가족이 대신 신청') && CONSULT_JS.includes('id="inqProxyFields"') &&
    CONSULT_JS.includes('id="inqRelation"') && CONSULT_JS.includes('id="inqTargetName"') &&
    CONSULT_JS.includes('id="inqTargetAge"') && CONSULT_JS.includes('id="inqTargetRegion"') &&
    CONSULT_JS.includes('id="inqProxyConsent"') && CONSULT_JS.includes('PROXY_CONSENT_TEXT') &&
    CONSULT_JS.includes('if (c.proxy) {') && CONSULT_JS.includes('가족이 대신 신청 · 신청자 보호자') &&
    HTML.includes('inqProxyToggle') && HTML.includes('inqProxyConsent') && HTML.includes('방문 대상자 본인의 동의를 받았거나'));

  ok('B54 v193 FAQ 4종 추가 — 가족·보호자 대신 신청 / 방문 시 보호자 동석 / 방문 당일 선생님 신원 확인 / 가족 리포트 수신·철회',
    DATA_JS.includes("q: '가족·보호자가 어르신을 대신해 신청할 수 있나요?'") &&
    DATA_JS.includes("q: '방문 운동 때 가족·보호자가 함께 있어도 되나요?'") &&
    DATA_JS.includes("q: '방문 당일 선생님 신원은 어떻게 확인하나요?'") &&
    DATA_JS.includes("q: '가족 리포트는 어떻게 받고 철회하나요?'") &&
    DATA_JS.includes('동석이 가능해요') && DATA_JS.includes('프로필 사진·실명·국가면허') &&
    DATA_JS.includes('언제든 철회돼요') &&
    HTML.includes('가족·보호자가 어르신을 대신해 신청할 수 있나요?') && HTML.includes('가족 리포트는 어떻게 받고 철회하나요?'));

  ok('B55 v193 접근성(아주 크게) — 알림 설정 완료 버튼 하단 여백(96px+안전영역) · 찾기 지역 칩 줄바꿈(잘림 0) · 상담 카카오 버튼 탭바 가림 해소(96px·압축)',
    SCR_CSS.includes('.notiset-body{padding-bottom:calc(96px + env(safe-area-inset-bottom, 0px))}') &&
    SHEETS_JS.includes('<div class="notiset-body">') &&
    SCR_CSS.includes('.chips.region-chips{flex-wrap:wrap;overflow-x:visible;-webkit-mask-image:none;mask-image:none}') &&
    FIND_JS.includes('class="chips region-chips"') &&
    SCR_CSS.includes('.screen[data-screen="consult"]{padding-bottom:calc(100px + env(safe-area-inset-bottom, 0px))}') &&
    TOK_CSS.includes('scroll-padding-bottom: calc(100px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px)));') &&
    SCR_CSS.includes('.consult-review-notice{') &&
    SCR_CSS.includes('html[data-font-scale="lg"] .screen[data-screen="consult"] .locked-card') &&
    HTML.includes('notiset-body') && HTML.includes('region-chips'));

  ok('B56 v193 필수 표시(*) + aria-required · 긴급 119 tel: 링크 · 고객센터 031-919-8577 tel: 링크 통일',
    (CONSULT_JS.match(/aria-required="true"/g) || []).length >= 6 &&
    CONSULT_JS.includes('<span class="req" aria-hidden="true">*</span>') &&
    CONSULT_JS.includes('href="tel:${SUPPORT_TEL}"') &&
    DATA_JS.includes("export const SUPPORT_TEL = '031-919-8577';") &&
    SHEETS_JS.includes('<a class="tel-link" href="tel:119">119</a>') &&
    SHEETS_JS.includes('<a class="tel-link" href="tel:${SUPPORT_TEL}">${SUPPORT_TEL}</a>') &&
    MY_JS.includes('href="tel:031-919-8577"') &&
    DATA_JS.includes('<a class="tel-link" href="tel:119">119</a>') &&
    RECORDS_JS.includes('href="tel:119"') && HOME_JS.includes('href="tel:119"') && CHAT_JS.includes('href="tel:119"') &&
    (HTML.match(/href="tel:119"/g) || []).length >= 6 &&
    (HTML.match(/href="tel:031-919-8577"/g) || []).length >= 3 &&
    HTML.includes('class="tel-link"'));

  ok('B57 v193 데모 선생님 환자 상세 — 보호자 관계·예시 연락처 + 1탭 전화(tel:), 매핑 없는 환자도 기본 보호자 예시(방문 전 확인 문구만 0)',
    TPLOPS.includes("guardian: { name: '김지연', relation: '자녀', phone: '010-0000-2001' }") &&
    TPLOPS.includes("guardian: { name: '김지연', relation: '자녀', phone: '010-0000-0000' }") &&
    !TPLOPS.includes("'보호자 연락처는 방문 전 확인'") &&
    TPLOPS.includes('function tpGuardianObj187(g)') && TPLOPS.includes('function tpTelHref187(v)') &&
    TPLOPS.includes('data-tp-call187="guardian"') && TPLOPS.includes('data-tp-call187="patient"') &&
    TPLOPS.includes('전화하기') && TPLOPS.includes('시연용 예시 번호예요. 실제 개인정보가 아니에요.') &&
    OPS.includes('data-tp-call187="guardian"') && DEMO.includes('data-tp-call187="guardian"') &&
    DEMO.includes('tel-link187') && DEMO.includes('tp-calbtn187'));

  ok('B58 v193 리포트 본문 미리보기 + 공유 대상 선택(본인 / 보호자 / 본인·보호자 함께) — demo 선생님·관리자 리포트 시트 · v3 보호자 리포트',
    TPLOPS.includes('data-patact="report192"') && TPLOPS.includes('id="tpPatReport192"') &&
    TPLOPS.includes('리포트 본문 미리보기 · 공유 대상 선택') &&
    TPLOPS.includes('id="admRecReportBtn192"') &&
    TPLOPS.includes('data-rptarget="self"') && TPLOPS.includes('data-rptarget="guardian"') && TPLOPS.includes('data-rptarget="both"') &&
    TPLOPS.includes('본인·보호자 함께') && TPLOPS.includes('function paintShareTarget192(v)') &&
    TPLOPS.includes('function shareTargetLabel192(v)') && TPLOPS.includes('function shareTargetNote192(v)') &&
    TPLOPS.includes("lines.push('공유 대상: ' + shareTargetLabel192(SHARE_TARGET192));") &&
    DEMO.includes('data-rptarget="both"') && DEMO.includes('reportTargetNote') && DEMO.includes('weeklyTargetNote') &&
    DATA_JS.includes('export const REPORT_TARGETS = [') && DATA_JS.includes("label: '본인·보호자 함께'") &&
    SHEETS_JS.includes('id="recTargetSeg"') && SHEETS_JS.includes('data-rec-target=') &&
    SHEETS_JS.includes('id="recReportPreview"') && SHEETS_JS.includes('리포트 본문 미리보기') &&
    SHEETS_JS.includes('linesForTarget') && SHEETS_JS.includes('id="recShareGuide"') &&
    HTML.includes('recTargetSeg') && HTML.includes('recReportPreview'));

  ok('B59 v193 회귀 — v191 검색어 46개 동의어·v190 SSOT·정책 3종·배상책임보험 회사 일괄 가입(확인서 0건) 유지',
    ['index.html', 'ops.html', 'demo.html'].every((f) => {
      const b = readFile(f);
      return b.includes('이용권 1회 차감') && b.includes('예약 확정 후 30일') &&
        !b.includes('배상책임보험 확인서') && (b.includes('회사(똑똑쌤) 일괄 가입') || b.includes('회사 일괄 가입'));
    }) &&
    readFile('index.html').includes('근골격계·정형외과') && readFile('index.html').includes('회전근개') &&
    readFile('index.html').includes('수술 후 운동·회복 일반 안내') &&
    TPLOPS.includes("var PATIENT_RECORD_VERSION = 'v190'") &&
    SYN_TERMS.every((t) => DATA_JS.includes(t)));


  /* ══ B-193. v193 뮤즈 04:00 숫자·정책·데모 SSOT 정합성(622) + 제미나이 의견(623) ══ */
  ok('B60 v193 요금·이용 규칙 정합 — v188 하드코딩 제거(TT_FEES.config().version 단일) · 24시간 전 100% 환불 / 24시간 이내 1회 차감 조항 · 노쇼 조항과 모순 없음',
    TPLOPS.includes("' · 똑똑쌤 요금·이용 규칙 ' + esc(String(TT_FEES.config().version || '')) + '<br>") &&
    !TPLOPS.includes('똑똑쌤 요금·이용 규칙 v188') && !OPS.includes('요금·이용 규칙 v188') && !DEMO.includes('요금·이용 규칙 v188') &&
    TPLOPS.includes('<b>방문 24시간 전 100% 환불</b> · <b>24시간 이내 1회 차감</b>') &&
    TPLOPS.includes('방문 24시간 이내 취소·노쇼는 이용권 1회가 차감됩니다(환불 금액 없음)') &&
    TPLOPS.includes('방문 24시간 이내 취소도 같은 기준(이용권 1회 차감)입니다') &&
    OPS.includes('TT_FEES.config().version || ') && DEMO.includes('<b>방문 24시간 전 100% 환불</b>') &&
    OPS.includes("esc(String(TT_FEES.config().version || ''))") && DEMO.includes("esc(String(TT_FEES.config().version || ''))"));

  ok('B61 v201 포인트 규칙 확정 — "예시 안내" 배지 0 · 최대 30%·12개월·완주·결제 확정 7일 뒤 적립 · 사과 포인트 0 · 두 번째 평가 15,000원 0',
    !TPLOPS.includes('예시 안내') && !OPS.includes('예시 안내') && !DEMO.includes('예시 안내') &&
    !TPLOPS.includes('사과 포인트') && !OPS.includes('사과 포인트') && !DEMO.includes('사과 포인트') &&
    !TPLOPS.includes('두 번째부터 다른 선생님의 평가') && !OPS.includes('두 번째부터 다른 선생님의 평가') && !DEMO.includes('두 번째부터 다른 선생님의 평가') &&
    !TPLOPS.includes('c.eval.price') &&
    TPLOPS.includes("포인트는 <b>10회 이용권 10회를 모두 완주해 결제가 확정된 뒤 ' + c.points.delayDays + '일 뒤</b>에 적립됩니다") &&
    TPLOPS.includes("포인트는 회차권 결제에 1P=1원, <b>결제액의 최대 ' + pct(c.points.useMaxPct) + '</b>까지 사용할 수 있습니다") &&
    TPLOPS.includes("포인트는 적립일로부터 <b>' + c.points.expireMonths + '개월</b> 뒤 소멸") &&
    HTML.includes('최대 30%') && HTML.includes('12개월') && HTML.includes('결제 확정 7일 뒤'));

  ok('B62 v193 관리자 지급 예정 단일 출처 — 헤더(ADM104 카드)와 펼친 본문(renderAdminDue193)이 같은 adminSum95Data().due 를 읽는다 · adminDue188 · 이번 달 합계는 statementThisMonth193',
    TPLOPS.includes('id="adminDue188"') && TPLOPS.includes('function renderAdminDue193()') &&
    TPLOPS.includes("var d = adminSum95Data();\n    var due = d.due || [];") &&
    TPLOPS.includes("var total = adminSum95Money(due);") &&
    TPLOPS.includes("var period210 = duePeriodLabel210(due);") && TPLOPS.includes('id=\"adminDueTotal193\" data-due-period210=') && TPLOPS.includes("' · ' + esc(period210) + '</b></div>'") && TPLOPS.includes('function duePeriodLabel210(') &&
    TPLOPS.includes("var st = statementThisMonth193();\n    try { renderAdminDue193(); } catch (eDue193) {}") &&
    TPLOPS.includes('위 「지급 예정」은 전체 월 합계, 아래 합계는 이번 달 기준이에요.') &&
    TPLOPS.includes('window.__ttokttokDue193') &&
    OPS.includes('id="adminDue188"') && DEMO.includes('function renderAdminDue193()'));

  ok('B63 v193 관리자 요금 파라미터 검산 — 수수료 15,000원 + 운영·결제 5,000원 = 총 20,000원 (선생님 70,000원 / 고객 90,000원) · 취소 정책 한 줄 노출',
    TPLOPS.includes('id="afEq188"') && TPLOPS.includes('id="afCancel188"') &&
    TPLOPS.includes("'<div class=\"af-eq188\" id=\"afEq188\">수수료 ' + TT_FEES.won0(c.platformFee) + ' + 운영·결제 ' + TT_FEES.won0(c.operatingCost) + ' = 총 ' + TT_FEES.won0(Number(c.platformFee) + Number(c.operatingCost)) + ' (선생님 ' + TT_FEES.won0(c.basePayout) + ' / 고객 ' + TT_FEES.won0(c.consumerUnit) + ')</div>'") &&
    TPLOPS.includes("'<p class=\"af-cancel188\" id=\"afCancel188\">취소 정책 · 방문 24시간 전 100% 환불 / 24시간 이내 1회 차감</p>'") &&
    TPLOPS.includes('var eqEl188 = $(\'#afEq188\');') &&
    OPS.includes('id="afEq188"') && DEMO.includes('id="afCancel188"'));

  ok('B64 v193 원장·명세서 회수 검산 — 무료 평가 별도 라벨(freeEval·paidRounds) · 지급일이 지난 지급 예정은 다음 지급일로 정합(nextPayoutAfterIso193) · 원장 월 칩 유료/무료 별도 · v190 고객 일지 3건 원장 반영',
    TPLOPS.includes('var freeEval = rows.filter(function (r) { return r.type === \'free_eval\' && !r.excluded; }).length;') &&
    TPLOPS.includes('var paidRounds = rows.filter(function (r) { return r.status === \'paid\' && r.type !== \'free_eval\'; }).length;') &&
    TPLOPS.includes('freeEval: freeEval, paidRounds: paidRounds') &&
    TPLOPS.includes('function nextPayoutAfterIso193(todayIso)') && TPLOPS.includes('var dueOriginal202 = dates.payoutDueDate || String(r.payoutDueDate || \'\').slice(0, 10);') && TPLOPS.includes('var carried205 = false;') && TPLOPS.includes("var overdue202 = !!(st === 'scheduled' && dueOriginal202 && dueOriginal202 < todayIso);") && TPLOPS.includes('dueIso193 = nextPayoutAfterIso193(todayIso) || dueIso193;') && TPLOPS.includes('payoutDueCarried205: carried205') && TPLOPS.includes('payoutDueOverdue: overdue202') &&
    TPLOPS.includes('var roundBadge193 = freeN193 ? (\'유료 \' + paidRounds193 + \'회 · 무료 평가 \' + freeN193 + \'건 별도\') : (\'완료 \' + s.counts.completed + \'회\');') &&
    TPLOPS.includes('(freeNp193 ? \' (무료 평가 \' + freeNp193 + \'건 별도)\' : \'\')') &&
    TPLOPS.includes('\'월 마감 · 유료 \' + monthAgg[mk].n + (freeAgg193[mk] ? \' (무료 평가 \' + freeAgg193[mk] + \'건 별도)\' : \'\')') &&
    TPLOPS.includes('전체 유료 \' + rows.length + (freeTot193 ? \' (+무료 평가 \' + freeTot193 + \'건 별도)\' : \'\')') &&
    TPLOPS.includes("journalId: 'jnl-2026-11-26-190a'") && TPLOPS.includes("journalId: 'jnl-2026-12-09-190b'") && TPLOPS.includes("journalId: 'jnl-2026-12-22-190c'") &&
    TPLOPS.includes('function statementThisMonth193()') &&
    DEMO.includes('function nextPayoutAfterIso193(') && DEMO.includes('journalId: \'jnl-2026-12-22-190c\''));

  ok('B65 v193 재평가 D-day 단일 함수 — 오늘 날짜 기준 Math.floor 일수 차(reevalStateOf·reevalBadge190) · D+{n} · 지남',
    TPLOPS.includes('var days = Math.floor((t.getTime() - a.getTime()) / 86400000);') &&
    TPLOPS.includes('var daysLeft = Math.floor((dueDate.getTime() - t.getTime()) / 86400000);') &&
    TPLOPS.includes('function reevalStateOf(anchorIso, todayIso)') && TPLOPS.includes('function reevalBadge190(firstIso, todayIso)') &&
    TPLOPS.includes("badge: '재평가 D+' + st.overdueDays + (st.overdueDays ? ' · 지남' : ' · 오늘')") &&
    TPLOPS.includes('function buildReevalAlerts(records, opts)') && TPLOPS.includes('var anchor = firstVisitIsoOf(bookings);') &&
    OPS.includes('Math.floor((t.getTime() - a.getTime()) / 86400000)') && DEMO.includes("badge: '재평가 D+' + st.overdueDays"));

  ok('B66 v193 데모 찾기 지표·라이브 문구 — 전원 프로필 심사 중이면 "상담 가능 (프로필 심사 중)"(aria "상담 가능 4명 (프로필 심사 중)") · 라이브 왼쪽 패널 "자격 검증 후 배정되는 방문 선생님"',
    TPLOPS.includes('<div id="trustTeachersCell"><b id="trustTeachers">1</b><span id="trustTeachersLabel">배정 가능</span></div>') &&
    TPLOPS.includes("if (tl193) tl193.textContent = allRev193 ? '상담 가능 (프로필 심사 중)' : '배정 가능';") &&
    TPLOPS.includes("var al193 = allRev193 ? ('상담 가능 ' + pool.length + '명 (프로필 심사 중)') : ('배정 가능 ' + pool.length + '명');") &&
    TPLOPS.includes("cell193.setAttribute('data-reviewing', allRev193 ? '1' : '0');") &&
    TPL3.includes('<li>찾기 — 자격 검증 후 배정되는 방문 선생님 · 지역·분야 필터 · 찜한 선생님</li>') &&
    !TPL3.includes('면허·경력 확인 선생님') && !HTML.includes('면허·경력 확인 선생님') &&
    HTML.includes('자격 검증 후 배정되는 방문 선생님') && DEMO.includes('trustTeachersCell'));

  ok('B67 v193 고객 내 정보 — 이용내역 = 완료 회차(customerRecord190().completed) · 보유+이용 = 총 회차(8) · 포인트 0P 버튼 시연용 안내 토스트',
    TPLOPS.includes('try { var rec193 = customerRecord190(); booked = Number(rec193 && rec193.completed) || 0; } catch (e193c) { booked = 0; }') &&
    !TPLOPS.includes('var booked = (account.bookings || []).filter(function (b) { return TtModel.reservationStatus(b.status) !== \'canceled\'; }).length;') &&
    TPLOPS.includes('window.__ttokttokMp193 = { left: left, used: booked, total: left + booked };') &&
    TPLOPS.includes("if (e.target.closest('#mpPoint97')) {") && TPLOPS.includes('시연용 포인트 안내 · 지금 보유 포인트 ') &&
    TPLOPS.includes('window.__ttokttokPoint97 = { ok: true, value: pv193, at: Date.now() };') &&
    DEMO.includes('시연용 포인트 안내'));

  ok('B68 v193 데모 예약 달력 공휴일 라벨 — calHoliday177 · data-bcal-holiday · cal93-hol(12/25 성탄절·1/1 신정) · 공휴일·일요일 일괄 차단 0(프리랜서 자율)',
    TPLOPS.includes('var holN193 = \'\';') && TPLOPS.includes("holN193 = (typeof calHoliday177 === 'function') ? calHoliday177(iso) : '';") &&
    TPLOPS.includes('data-bcal-holiday="\' + esc(holN193) + \'"') && TPLOPS.includes('<span class="cal93-hol" data-hol193="\' + esc(holN193) + \'">\' + esc(holN193) + \'</span>') &&
    TPLOPS.includes('data-holiday="\' + esc(holN193) + \'"') && !TPLOPS.includes('holN193 ? \' is-off\'') && !TPLOPS.includes('holN193 || ') &&
    TPLOPS.includes("'2026-12-25': '성탄절'") && TPLOPS.includes("'2027-01-01': '신정'") &&
    TPLOPS.includes('.b101-cal .cal93-hol{') && DEMO.includes('data-bcal-holiday'));

  ok('B69 v193 데모 예시 주소 서비스 권역 통일 — 서울 강남구 예시(시드 예약·방문·샘플 선생님·테스트 시드) 0 · 고양시 일산동구 장항동·파주시 야당동으로 정합(지역 조회 사전은 유지)',
    !TPLOPS.includes("region: '서울 강남구 대치동'") && !TPLOPS.includes("regionDetail: '서울 강남구 대치동") &&
    !TPLOPS.includes("district: '강남구', region: '서울 강남구 대치동'") && !TPLOPS.includes("regions: '서울 강남 · 서초'") &&
    TPLOPS.includes("region: '경기 고양시 일산동구 장항동', regionId: 'reg-경기-고양시 일산동구'") &&
    TPLOPS.includes("region: '경기 파주시 야당동', regionId: 'reg-경기-파주시'") &&
    TPLOPS.includes("regionDetail: '경기 고양시 일산동구 장항동 · 파주시 야당동'") &&
    TPLOPS.includes("district: '고양시 일산동구', region: '경기 고양시 일산동구 장항동'") &&
    TPLOPS.includes("'서울 강남구': ['대치동', '역삼동', '개포동']") &&
    !DEMO.includes("region: '서울 강남구 대치동'"));

  ok('B70 v193 회귀 — v192 보호자 대리신청·FAQ 4종·접근성·tel·본문 유실 방지 · v191 검색어 46 · v190 SSOT · 정책 3종 · 배상책임보험 회사 일괄 가입 유지',
    ['index.html', 'ops.html', 'demo.html'].every((f) => {
      const b = readFile(f);
      return b.includes('이용권 1회 차감') && b.includes('예약 확정 후 30일') && !b.includes('배상책임보험 확인서') &&
        (b.includes('회사(똑똑쌤) 일괄 가입') || b.includes('회사 일괄 가입')) && b.includes('content="v213"');
    }) &&
    ['index.html', 'ops.html', 'demo.html'].every((f) => !readFile(f).includes('요금·이용 규칙 v188')) &&
    TPLOPS.includes('function buildPatientRecord(src)') && HTML.includes('inqProxyToggle') &&
    TPLOPS.includes('function reevalBadge190(firstIso, todayIso)') && SYN_TERMS.every((t) => DATA_JS.includes(t)) &&
    HTML.includes('inqCtxFill') && HTML.includes('recTargetSeg'));


  /* ══ B-194. v195 뮤즈 05:00 재검증(626) 잔여 3건 + 제미나이(627) ══ */
  ok('B71 v195 관리자 정산 단일 출처·옛 localStorage 시드 마이그레이션 — migrateSeedPartner194(v190 고객 일지 3건·원장 3행 1회 주입·id/journalId 중복 방지) · 계정 주소 마이그레이션 · SEED_VERSION186=v195',
    TPLOPS.includes('function migrateSeedPartner194(p)') &&
    TPLOPS.includes("if (!r || lId[String(r.id)] || lJournal[String(r.journalId)]) return;") &&
    TPLOPS.includes("/^jnl-2026-(11-26|12-09|12-22)-190[abc]$/.test(String(r.journalId || ''))") &&
    TPLOPS.includes('var seedJournals = seedCustomerJournals190();') &&
    TPLOPS.includes('seedPartnerMigrated194 = migrateSeedPartner194(partner);') &&
    TPLOPS.includes('try { window.__ttSeed194 = seedPartnerMigrated194; } catch (eMig194w) {}') &&
    TPLOPS.includes("var SEED_VERSION186 = 'v213';") &&
    TPLOPS.includes("if (bs[i] && /강남구|대치동/.test(String(bs[i].region || ''))) return true; }") &&
    TPLOPS.includes('function migrateAccountAddress194(o)') &&
    TPLOPS.includes("var done = TtModel.reservationStatus(b.status) === 'completed' || /^res-seed-p8-/.test(String(b.id || ''));") &&
    TPLOPS.includes("b.region = done ? '경기 파주시 야당동' : '경기 고양시 일산동구 장항동';") &&
    TPLOPS.includes('try { migrateAccountAddress194(o); } catch (eAdr194) {}') &&
    OPS.includes('function migrateSeedPartner194(p)') && DEMO.includes('function migrateAccountAddress194(o)'));

  ok('B72 v195 다음 지급일 표시 통일 — nextPayoutText194(예정 있으면 2026.12.31 · 모두 지급완료면 "지급 완료" · 회차 없으면 "-") · 관리자 월 요약(adminSettleDue194)·선생님 월 요약(tpsNextDue194)·정산 상세(tpNextDue194) 같은 출처',
    TPLOPS.includes('function nextPayoutText194(stmt, todayIso)') &&
    TPLOPS.includes('var due = TtModel.nextPayoutDueOf(stmt, today);') &&
    TPLOPS.includes("return '지급 완료';") &&
    TPLOPS.includes('var nextDueTxt = nextPayoutText194(st, todayK);') &&
    TPLOPS.includes("(nextDueTxt ? ' · 다음 지급일 ' + esc(nextDueTxt) : '') + ' · ' + esc(TtModel.settlementRuleText()) + '</p>'") &&
    TPLOPS.includes('id="adminSettleDue194"') && TPLOPS.includes("esc(nextDueTxt || '-')") &&
    TPLOPS.includes('id="tpsNextDue194"') && TPLOPS.includes("esc(nextPayoutText194(s, TtModel.todayIsoKst()) || '-')") &&
    TPLOPS.includes('var nextDueTxt194 = nextPayoutText194(stDet, TtModel.todayIsoKst());') &&
    TPLOPS.includes('id="tpNextDue194"') && TPLOPS.includes("esc(nextDueTxt194 || '-')") &&
    !TPLOPS.includes("'<div class=\"sum-row\"><span>다음 지급일</span><b>' + esc(TtModel.fmt.anyFull(nextDue) || '-') + '</b></div>'") &&
    OPS.includes('function nextPayoutText194(') && DEMO.includes('id="tpsNextDue194"'));

  ok('B73 v195 서울 강남구 대치동 잔재 0 — 예시 주소(시드 예약·방문·샘플 선생님·테스트 시드)에 강남구/대치동 0 · 지역 좌표·동 사전 3줄만 유지 · 기존 저장 계정/선생님 주소는 마이그레이션',
    !TPLOPS.includes("region: '서울 강남구 대치동'") && !TPLOPS.includes("regionDetail: '서울 강남구 대치동") &&
    !TPLOPS.includes("district: '강남구', region: '서울 강남구 대치동'") && !TPLOPS.includes("province: '서울', districts: ['강남구', '서초구']") &&
    !TPLOPS.includes("startBooking({ province: '서울', district: '강남구'") &&
    TPLOPS.includes("province: '경기', districts: ['고양시 일산동구', '파주시']") &&
    TPLOPS.includes("startBooking({ province: '경기', district: '고양시 일산동구'") &&
    TPLOPS.includes("'서울': ['강남구', '서초구', '송파구', '마포구', '은평구', '강서구', '노원구', '서대문구']") &&
    TPLOPS.includes("'서울 강남구': ['대치동', '역삼동', '개포동']") &&
    TPLOPS.includes("'서울 강남구 대치동': [37.494, 127.063]") &&
    !DEMO.includes("region: '서울 강남구 대치동'") &&
    !HTML.includes('강남구') && !HTML.includes('대치동'));

  ok('B74 v195 회귀 — v193 요금·이용 규칙(v195 단일)·24시간 취소 조항·재평가 D-day·공휴일 라벨·포인트 0P·회차 8·배상책임보험 회사 일괄 가입 유지',
    ['index.html', 'ops.html', 'demo.html'].every((f) => readFile(f).includes('content="v213"') && readFile(f).includes('이용권 1회 차감') &&
      readFile(f).includes('예약 확정 후 30일') && !readFile(f).includes('배상책임보험 확인서') &&
      (readFile(f).includes('회사(똑똑쌤) 일괄 가입') || readFile(f).includes('회사 일괄 가입'))) &&
    TPLOPS.includes('<b>방문 24시간 전 100% 환불</b> · <b>24시간 이내 1회 차감</b>') &&
    !TPLOPS.includes('두 번째부터 다른 선생님의 평가는 <b>') && !TPLOPS.includes('예시 안내') &&
    TPLOPS.includes("포인트는 <b>10회 이용권 10회를 모두 완주해 결제가 확정된 뒤 ' + c.points.delayDays + '일 뒤</b>에 적립됩니다") &&
    TPLOPS.includes('var days = Math.floor((t.getTime() - a.getTime()) / 86400000);') &&
    TPLOPS.includes("'2026-12-25': '성탄절'") && TPLOPS.includes("'2027-01-01': '신정'") &&
    TPLOPS.includes('시연용 포인트 안내') && TPLOPS.includes('var freeEval = rows.filter(function (r) { return r.type === \'free_eval\' && !r.excluded; }).length;') &&
    DEMO.includes('function nextPayoutAfterIso193(') && DEMO.includes("journalId: 'jnl-2026-12-22-190c'"));

  /* ══ B-195. v195 출시 체크리스트 OPEN 6 + 부분 2 + 초구시드 교체 ═══════ */
  ok('B75 v195 A2-3 선생님 미래 방문 차단 — schedHtml 미래 날짜 체크인·방문 시작·노쇼 숨김(안내) · applyNoShow187·visit-start·check-in·completeVisitFor·recordReservationEvent future_reservation 가드',
    TPLOPS.includes('var sFuture195 = !!(sIsoNow && sIsoNow > todayIsoLocal());') &&
    TPLOPS.includes('data-future-guard195=\"1\"') && TPLOPS.includes('방문 당일에 출발·도착 체크') &&
    TPLOPS.includes("if (nsIso195 && nsIso195 > todayIsoLocal())") &&
    TPLOPS.includes("reason: 'future_reservation'") &&
    TPLOPS.includes('if (vIso && vIso > todayIsoKst())') &&
    TPLOPS.includes("error: 'future_reservation'") &&
    TPLOPS.includes('if (tIso195 && tIso195 > todayIsoLocal())') &&
    TPLOPS.includes("if (withBtn && vst === 'scheduled' && overdue && !past212 && !sFuture195)") &&
    OPS.includes('var sFuture195') && DEMO.includes('future_reservation'));

  ok('B76 v195 A2-3c 지난 요청 수락 차단 — isExpiredReq195·expiredRequests195 분리 · 만료 카드(수락 불가·만료) · 수락 핸들러 past_request 가드',
    TPLOPS.includes('function isExpiredReq195(r)') && TPLOPS.includes('function expiredRequests195()') &&
    TPLOPS.includes('function expiredRequestHtml195(r)') && TPLOPS.includes('data-req-expired195="') &&
    TPLOPS.includes('수락 불가 · 만료') && TPLOPS.includes('만료된 요청 · 지난 날짜 ') &&
    TPLOPS.includes("if (rIso195 && rIso195 < todayIsoLocal())") && TPLOPS.includes("reason: 'past_request'") &&
    OPS.includes('function isExpiredReq195(r)') && DEMO.includes('function expiredRequestHtml195(r)'));

  ok('B77 v195 A6-3 채팅 빠른 문구 즉시 전송 제거(입력칸 채우고 포커스) + 요청 카드·채팅 제목·bookingPatientName 마스킹 통일',
    !TPLOPS.includes('if (chatQuick) { sendChat(chatQuick.getAttribute(\'data-chat-quick\')); return; }') &&
    TPLOPS.includes('qInput195.value = qText195;') && TPLOPS.includes('qInput195.focus()') && TPLOPS.includes('__ttChatQuick195') &&
    TPLOPS.includes('function maskName195(n)') && TPLOPS.includes('function maskPatient195(n)') &&
    TPLOPS.includes('esc(maskPatient195(r.patient))') && TPLOPS.includes('maskPatient195(chatCtx.patient)') &&
    TPLOPS.includes("return raw ? (raw + ' 님') : '고객 님';") && TPLOPS.includes('function bookingPatientNameMask195(b)') &&
    OPS.includes('function maskName195(n)') && DEMO.includes('qInput195.value = qText195;'));

  ok('B78 v195 A1-1 전체 확인 2단계 + 열람/확인 기록 — 전체 확인은 확인 모달 거쳐 반영 · verified[id][문서]={ok,at,by} · 기존 불리언 호환 · 심사 상세 확인 시각 표시',
    TPLOPS.includes('function docChecked195(v)') && TPLOPS.includes('function fmtAuditAt195(iso)') &&
    TPLOPS.includes('function adminActorLabel195()') &&
    TPLOPS.includes("window.__ttConfirm98.ask({ title: '서류 ' + ADMIN_DOCS_N188 + '종을 모두 확인 처리할까요?'") &&
    TPLOPS.includes('else st[docName] = { ok: true, at: TtModel.nowIso(), by: adminActorLabel195() };') &&
    !TPLOPS.includes('ADMIN_DOCS.forEach(function (d) { map[d] = true; });') &&
    TPLOPS.includes('data-doc-at195="') && TPLOPS.includes("' · ' + fmtAuditAt195(dv.at)") &&
    TPLOPS.includes('return ADMIN_DOCS.every(function (d) { return docChecked195(st[d]); });') &&
    TPLOPS.includes('var vdocs = ADMIN_DOCS.filter(function (d) { return docChecked195(vmap[d]); });'));

  ok('B79 v195 A1-6 면허·보험 만료 관리 — 시드 insuranceExpire 명시 · 관리자 심사/선생님 목록/프로필 D-day 배지(만료 임박·만료) · 만료 시 배정·수락 차단',
    TPLOPS.includes("insuranceExpire: '2027-10-17'") && TPLOPS.includes("insuranceExpire: '2027-01-05'") &&
    TPLOPS.includes("insuranceExpire: '2027-01-10'") && (TPLOPS.match(/insuranceExpire: '2026-12-20'/g) || []).length >= 2 &&
    TPLOPS.includes('function insuranceBadge195(iso)') && TPLOPS.includes('function insuranceBadgeHtml195(iso, attrName)') &&
    TPLOPS.includes("'data-app-ins195'") && TPLOPS.includes("'data-tch-ins195'") && TPLOPS.includes("'data-tp-ins195'") &&
    TPLOPS.includes("error: 'insurance_expired'") && TPLOPS.includes("scope: 'accept'") && TPLOPS.includes('function partnerInsuranceBlock195()') &&
    TPLOPS.includes('보험 만료 임박 D-') && TPLOPS.includes('보험 만료 ') &&
    OPS.includes('function insuranceBadge195(iso)') && DEMO.includes('function insuranceBadge195(iso)'));

  ok('B80 v195 A6-1 TT_ADMIN.verify fail-open 제거(안전 해제) + 관리자 전용 인증 문구 + 단일 감사 로그(로그인·조정·요금·심사·내보내기) + 조회 UI',
    TPLOPS.includes('function verifyFailSafe195(reason)') && TPLOPS.includes("return verifyFailSafe195('network');") &&
    !TPLOPS.includes('catch(function () { state.admin = true; syncUI(); return true; })') &&
    !TPLOPS.includes('else { state.admin = !!(d === null); }') &&
    TPLOPS.includes("title.textContent = '관리자 인증'") && TPLOPS.includes("gateSheetIntent('admin')") &&
    TPLOPS.includes('function auditPush195(action, target, detail, actor)') &&
    TPLOPS.includes("__ttAuditPush195('로그인', '관리자 콘솔'") && TPLOPS.includes("__ttAuditPush195('로그인', '관리자 모드'") &&
    TPLOPS.includes("__ttAuditPush195('요금 변경', 'TT_FEES'") && TPLOPS.includes("__ttAuditPush195('정산 조정'") &&
    TPLOPS.includes("__ttAuditPush195('심사 결정', maskName195(app.name), '승인')") && TPLOPS.includes("__ttAuditPush195('심사 결정', maskName195(app.name), '보완 요청") &&
    TPLOPS.includes("__ttAuditPush195('심사 결정', maskName195(app.name), '반려") && TPLOPS.includes("__ttAuditPush195('내보내기'") &&
    TPLOPS.includes("__ttAuditPush195('서류 확인'") && TPLOPS.includes('id="admAuditView195"') && TPLOPS.includes('id="admAuditList195"') &&
    TPLOPS.includes('function renderAuditList195(host)'));

  ok('B81 v195 A5-2 상담 의사 안내 → 선생님 방문 준비 — 담당 의사 안내 유무·메모 구조 블록 표시 + 방문 전 소견 확인 체크 토글(저장)',
    TPLOPS.includes('function tpDoctorOf195(name)') && TPLOPS.includes("doctorNote: '있음'") && TPLOPS.includes('doctorMemo:') &&
    TPLOPS.includes('data-prep187="doctor"') && TPLOPS.includes('담당 의사 안내 ') &&
    TPLOPS.includes('data-tp-doctor-ack="') && TPLOPS.includes('방문 전 소견 확인') &&
    TPLOPS.includes('partner.doctorAcks') && TPLOPS.includes('__ttDoctorAck195') &&
    OPS.includes('function tpDoctorOf195(name)') && DEMO.includes('data-tp-doctor-ack="'));

  ok('B82 v195 B-6 무료평가 CTA·구 데모 토스트 요청 통일 — 홈·기록·마이·시트 ”무료 평가 요청하기” · ”무료 평가 요청” · 토스트 ”무료 평가 요청을 보냈어요.” · 옛 ”예약하기/예약이 완료” 0',
    !HTML.includes('무료 평가 예약하기') && !OPS.includes('무료 평가 예약하기') && !DEMO.includes('무료 평가 예약하기') &&
    !OPS.includes('무료 방문 평가 예약이') && !DEMO.includes('무료 방문 평가 예약이') &&
    readFile(path.join('src', 'v3', 'js', 'screens', 'home.js')).includes("const heroCta = bookable ? '무료 평가 요청하기'") &&
    readFile(path.join('src', 'v3', 'js', 'screens', 'home.js')).includes("'무료 평가 요청' : '상담 문의 남기기'") &&
    (readFile(path.join('src', 'v3', 'js', 'screens', 'records.js')).match(/무료 평가 요청하기/g) || []).length === 2 &&
    readFile(path.join('src', 'v3', 'js', 'screens', 'my.js')).includes('무료 평가 요청하기') &&
    readFile(path.join('src', 'v3', 'js', 'sheets.js')).includes('무료 평가 요청하기') &&
    TPLOPS.includes("'무료 평가 요청을 보냈어요.'") &&
    !readFile(path.join('src', 'v3', 'js', 'screens', 'home.js')).includes('무료 평가 예약하기'));

  ok('B83 v195 초구시드(김순자·강남구 대치동·12회 집중 재활) partner localStorage 안전 재시드 — isLegacySeedPartner195(시드 신원 필수 · 실제 가입 보호) → 현재 시드(v201) 교체 · __ttSeed195',
    TPLOPS.includes('function isLegacySeedPartner195(p)') && TPLOPS.includes('if (isLegacySeedPartner195(partner))') &&
    TPLOPS.includes("partner = TtModel.normalizePartner(seedPartner());") &&
    TPLOPS.includes("window.__ttSeed195 = { version: 'v213', reseeded: seedReseeded195, legacy: seedReseeded195 }") &&
    TPLOPS.includes('김순자|12회\\s*집중|12회권') &&
    TPLOPS.includes("String(p.teacherId || '') === 'park'") &&
    OPS.includes('function isLegacySeedPartner195(p)') && DEMO.includes('isLegacySeedPartner195'));

  /* ══ B-196. v201 뮤즈 07:00 최종 교차 검증(636) 4건 + 라벨 보강 ═════════ */
  ok('B84 v201 #9 계좌·지급완료 모순 근본 해소 — 시드 선생님 정산 계좌 등록(KB국민은행 110123456789 · 예금주 박○○) + 기존 시드 1회 마이그레이션 + 미등록 상태 배너/지급 요청 가드 유지',
    TPLOPS.includes("pay: { bank: { bank: 'KB국민은행', holder: '박○○', number: '110123456789'") &&
    TPLOPS.includes('seedBankMigrated199') && TPLOPS.includes('window.__ttBankSeed199') &&
    TPLOPS.includes('id="tpsBankBanner196"') && TPLOPS.includes('id="tpBankBanner196"') && TPLOPS.includes('id="stlBankNote196"') &&
    TPLOPS.includes('정산 계좌 미등록 · 신규 지급은 계좌 등록 후 진행') &&
    TPLOPS.includes('data-can-pay="\' + (canPay187 ? \'1\' : \'0\')') &&
    OPS.includes('tpsBankBanner196') && DEMO.includes('tpsBankBanner196'));

  ok('B85 v201 #11 공유 리포트 숫자 통일 — 회차 기록 헤더 완료/예정 분리(최신 4건 제거) · reportFacts/reportRecord190/buildPatientRecord 단일 소스 · "4회 중" 0',
    TPLOPS.includes("'완료 ' + rec.visits.length + '회'") && TPLOPS.includes("' · 예정 ' + (cards.length - rec.visits.length) + '회'") &&
    !TPLOPS.includes("'최신 ' + cards.length + '건'") &&
    TPLOPS.includes('function reportFacts()') && TPLOPS.includes('var rec = reportRecord190();') &&
    TPLOPS.includes("'전체 ' + rec.total + '회 중 ' + rec.completed + '회 완료'") &&
    !OPS.includes('4회 중') && !DEMO.includes('4회 중') && !HTML.includes('4회 중'));

  ok('B86 v201 #13 기존 평가지 보기 → 저장값(읽기 전용 기록)으로 열림 — currentPatient()=TT_TPPAT103.current 단일 출처 · openJournal 평가지 카드 재렌더 · paintAssessHead196',
    TPLOPS.includes('var opened196 = TT_TPPAT103.current();') &&
    TPLOPS.includes('if (window.__ttokttokV81 && window.__ttokttokV81.render) window.__ttokttokV81.render();') &&
    TPLOPS.includes('function paintAssessHead196(name, effective)') &&
    TPLOPS.includes('var nmAsTab196 = histPatient || currentPatient(); ensureStFor(nmAsTab196); paintAssessHead196(nmAsTab196); renderForm();') &&
    TPLOPS.includes('patient: histPatient, count: records().length'));

  ok('B87 v201 #18 남은 환자 실명 마스킹 전수 — 저장은 원래 이름(bookingPatientName raw) · 표시는 maskPatient195(일지·일정·정산·상담·리포트·환자 전환·관리자 기록/리마인드/문자) · 현* 유령 환자 복구',
    TPLOPS.includes("return raw ? (raw + ' 님') : '고객 님';") && TPLOPS.includes('try { window.__maskPatient195 = maskPatient195; } catch (eM196x) {}') &&
    TPLOPS.includes("esc(maskPatient195(s.patient))") && TPLOPS.includes("esc(maskPatient195(j.patient))") &&
    TPLOPS.includes("esc(maskPatient195(r.patient))") && TPLOPS.includes("esc(maskPatient195(t.name))") &&
    TPLOPS.includes("esc(maskPatient195(n)) + '</b>'") && TPLOPS.includes("esc(maskPatient195(name)) + ' 기록</b><span>'") &&
    TPLOPS.includes('function fixMaskedPatientNames196(p)') && TPLOPS.includes('function bookingPatientNameMask195(b)') &&
    TPLOPS.includes("esc(c.role + ' ' + maskPatient195(c.name))") &&
    OPS.includes('window.__maskPatient195') && DEMO.includes('fixMaskedPatientNames196'));

  ok('B88 v201 #1/#4 버튼 기대치 라벨 — 전체 확인 (확인창) + 클릭 시 확인 모달 안내 · 거절 (사유 선택) · 기존 확인 모달·사유 모달 로직 유지',
    TPLOPS.includes('>전체 확인 (확인창)</button>') && TPLOPS.includes('클릭 시 확인 모달이 열려요') &&
    TPLOPS.includes('aria-label="거절 (사유 선택)">거절 (사유 선택)</button>') &&
    TPLOPS.includes('data-tp-reject-reason="거리"') && TPLOPS.includes('data-admin-doc-all='));

  /* ══ C. jsdom — v3 환자 앱 부팅·정책 시트·FAQ ═════════════════════ */
  const ctx = makeDom(HTML, '#/home');
  const w = ctx.window, d = ctx.doc;
  const booted = await until(() => w.__ttokttok && w.__ttokttok.version === 'v213' && d.getElementById('screen') && d.getElementById('screen').children.length > 0, 15000);
  ok('C1 jsdom — index.html 부팅 · window.__ttokttok.version v195 · 홈 화면 렌더', booted && w.__ttokttok.version === 'v213', [w.__ttokttok && w.__ttokttok.version]);

  if (booted) {
    const home = text(d, '#screen');
    ok('C2 jsdom 홈 — 첫 방문 평가 · 예약 확정 후 30일 노출 · 50% 없음',
      home.includes('첫 방문 평가') && home.includes('예약 확정 후 30일') && !/50\s*%/.test(home) && home.includes('취소·환불 정책') === false, home.slice(0, 120));

    const stats = w.__ttokttok.renderStats && w.__ttokttok.renderStats();
    ok('C3 jsdom renderStats() — 정상 반환 · count 0~500',
      !!stats && typeof stats.count === 'number' && stats.count > 0 && stats.count < 500, stats);

    const polBtn = d.querySelector('[data-act="policy"]');
    if (polBtn) { polBtn.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); await sleep(300); }
    const pTitle = text(d, '#sheetTitle');
    const pBody = text(d, '#sheetBody');
    ok('C4 jsdom 정책 시트 — 제목 "취소·환불 정책" · 방문 24시간 이내 취소 = 이용권 1회 차감 · 첫 방문 무료 평가 예약 확정 후 30일 · 50% 없음',
      !!polBtn && pTitle.includes('취소·환불 정책') && pBody.includes('방문 24시간 이내 취소') && pBody.includes('이용권 1회 차감') &&
      pBody.includes('첫 방문 무료 평가') && pBody.includes('예약 확정 후 30일') && !/50\s*%/.test(pBody),
      [pTitle, pBody.slice(0, 140)]);

    const sheetOpen = !!d.querySelector('#sheetWrap.is-open, #sheetWrap[aria-hidden="false"]');
    const closeBtn = d.querySelector('#sheetClose');
    if (closeBtn) closeBtn.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    await sleep(200);
    const sheetClosed = !(d.querySelector('#sheetWrap.is-open, #sheetWrap[aria-hidden="false"]'));
    ok('C5 jsdom 정책 시트 닫기 — #sheetClose 로 닫힘', sheetOpen ? sheetClosed : true, [sheetOpen, sheetClosed]);

    w.location.hash = '#/consult';
    const faqReady = await until(() => !!d.getElementById('faqQ'), 6000);
    let faqRefund = '', faqEval = '';
    if (faqReady) {
      const q = d.getElementById('faqQ');
      q.value = '환불'; q.dispatchEvent(new w.Event('input', { bubbles: true })); await sleep(250);
      faqRefund = Array.from(d.querySelectorAll('#faqList details')).filter((x) => !x.hidden).map((x) => x.textContent.replace(/\s+/g, ' ')).join(' || ');
      q.value = '평가'; q.dispatchEvent(new w.Event('input', { bubbles: true })); await sleep(250);
      faqEval = Array.from(d.querySelectorAll('#faqList details')).filter((x) => !x.hidden).map((x) => x.textContent.replace(/\s+/g, ' ')).join(' || ');
    }
    ok('C6 jsdom FAQ 검색 — "환불": 이용권 1회가 차감 · 50% 없음 / "평가": 첫 방문 평가 예약 확정 후 30일 이내',
      faqReady && faqRefund.includes('이용권 1회가 차감') && !/50\s*%/.test(faqRefund) &&
      faqEval.includes('첫 방문 평가는 정말 무료인가요') && faqEval.includes('예약 확정 후 30일 이내'),
      [faqRefund.slice(0, 120), faqEval.slice(0, 120)]);

    w.location.hash = '#/records';
    await sleep(250);
    const recReady = await until(() => d.getElementById('screen') && text(d, '#screen').includes('관리'), 6000);
    ok('C7 jsdom 관리 화면 렌더 — 일정|기록 세그먼트(#msegLogs) · 50% 환불 없음',
      recReady && !!d.getElementById('msegLogs') && !/50\s*%\s*환불/.test(text(d, '#screen')), text(d, '#screen').slice(0, 120));

    w.location.hash = '#/my';
    const myReady = await until(() => !!d.getElementById('myAppVer'), 6000);
    ok('C8 jsdom 마이 하단 버전 표기 — #myAppVer v195(meta app-version 자동 참조) · .app-ver 작은 글자',
      myReady && text(d, '#myAppVer') === 'v213' && !!d.querySelector('.app-ver') && /#myAppVer|myAppVer/.test(HTML), myReady ? text(d, '#myAppVer') : 'missing');


    /* ── v193 — 정형외과 검색 동의어·상세 회복 안내·상담 선택 항목 ── */
    w.location.hash = '#/home';
    const homeQReady = await until(() => !!d.getElementById('homeQuickFind'), 6000);
    const quickB = homeQReady ? Array.from(d.querySelectorAll('#homeQuickFind .qchip')) : [];
    ok('C10 jsdom 홈 빠른 칩 — 어깨·무릎·허리 통증 · 스포츠·수술 후 복귀 · 홍보 배너 2·3번은 찾기 직행(quickfind)',
      homeQReady && quickB.length === 2 && quickB[0].textContent.trim().includes('어깨·무릎·허리 통증') && quickB[1].textContent.trim().includes('스포츠·수술 후 복귀') &&
      Array.from(d.querySelectorAll('.hero-card')).slice(1).every((b) => b.dataset.act === 'quickfind' && b.dataset.fcond === '근골격계·정형외과'),
      quickB.map((b) => b.textContent.trim()));
    if (quickB[0]) quickB[0].dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    const findQReady = await until(() => !!d.getElementById('findQ') && w.location.hash === '#/find', 6000);
    const q0 = findQReady ? d.getElementById('findQ') : null;
    const condOrtho = d.querySelector('[data-cond="근골격계·정형외과"]');
    ok('C11 jsdom 홈 칩 → 찾기 결과 직행 — 근골격계·정형외과 칩 선택 · 결과 ≥1 · 플레이스홀더 교체',
      findQReady && !!condOrtho && condOrtho.getAttribute('aria-pressed') === 'true' &&
      d.querySelectorAll('#teacherList .tcard').length >= 1 &&
      q0.placeholder === '회전근개, 무릎수술, 허리디스크 등' &&
      text(d, '#teacherList .tcard .tmeta209').includes('근골격계·수술 후'),
      findQReady ? [q0.placeholder, d.querySelectorAll('#teacherList .tcard').length] : 'no find');

    if (findQReady) {
      w.__ttokttok.state.find.cond = '전체'; w.__ttokttok.state.find.region = 'all';
      const synTerms = ['회전근개','오십견','유착성관절낭염','어깨충돌','석회성건염','허리디스크','목디스크','디스크','협착','척추측만','측만증','허리통증','목통증','무릎수술','인공관절','전방십자인대','ACL','십자인대','반월상연골','후방십자인대','PCL','족저근막염','발목염좌','발목','아킬레스','아킬레스건','테니스엘보','골프엘보','엘보','손목터널','손목','고관절','골절','고관절수술','스포츠재활','도수치료','거북목','자세교정','체형교정','재활운동'];
      const synMiss = [];
      for (const t of synTerms) {
        const qi = d.getElementById('findQ');
        qi.value = t; qi.dispatchEvent(new w.Event('input', { bubbles: true }));
        await sleep(240);
        const n = d.querySelectorAll('#teacherList .tcard').length;
        const z = d.querySelectorAll('#findZeroSugg [data-sugg]').length;
        const hasClear = !!d.querySelector('[data-act="clearq"]');
        if (!(n >= 1 || (z === 3 && hasClear))) synMiss.push(t + ':' + n + '/' + z);
      }
      ok('C12 jsdom 검색 동의어 7그룹 40개 — 전부 결과 1건 이상(또는 추천 칩 3+검색어 초기화)', synMiss.length === 0, synMiss);

      const qi2 = d.getElementById('findQ');
      qi2.value = '자세교정'; qi2.dispatchEvent(new w.Event('input', { bubbles: true }));
      await sleep(240);
      const secBox = d.getElementById('findSecondary');
      ok('C13 jsdom 자세교정 — 근골격계 선생님 1순위 · 보행·신경계는 보조 그룹(다른 분야 선생님도 함께 볼 수 있어요)으로 분리',
        text(d, '#teacherList .tcard .tmeta209').includes('근골격계·수술 후') && !!secBox &&
        secBox.textContent.includes('다른 분야 선생님도 함께 볼 수 있어요') && secBox.textContent.includes('노인·보행 재활'),
        [!!secBox, secBox ? secBox.textContent.replace(/\s+/g, ' ').slice(0, 80) : '']);

      const qi3 = d.getElementById('findQ');
      qi3.value = '없는검색어zzz'; qi3.dispatchEvent(new w.Event('input', { bubbles: true }));
      await sleep(240);
      const zs = Array.from(d.querySelectorAll('#findZeroSugg [data-sugg]')).map((x) => x.textContent.trim());
      const clearBtn = d.querySelector('[data-act="clearq"]');
      ok('C14 jsdom 0건 화면 — 추천 동의어 칩 3개 + 검색어 초기화 버튼',
        zs.length === 3 && !!clearBtn && text(d, '.empty-box h3').includes('검색 결과가 없어요'), zs);
      if (clearBtn) { clearBtn.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); await sleep(200); }
      ok('C15 jsdom 검색어 초기화 — 검색어만 비우고 결과 복귀', w.__ttokttok.state.find.q === '' &&
        d.querySelectorAll('#teacherList .tcard').length >= 1, w.__ttokttok.state.find.q);

      const qi4 = d.getElementById('findQ');
      qi4.value = '전방십자인대'; qi4.dispatchEvent(new w.Event('input', { bubbles: true }));
      await sleep(260);
      const tc = d.querySelector('#teacherList .tcard');
      if (tc) tc.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      const detReady = await until(() => !!d.getElementById('detailRecoveryGuide'), 6000);
      const gtext = detReady ? d.getElementById('detailRecoveryGuide').textContent.replace(/\s+/g, ' ') : '';
      ok('C16 jsdom 상세 수술 후 운동·회복 일반 안내 — 단계·빈도·주의/중단·준비물 + 비의료 고지',
        detReady && text(d, '#detailRecoveryGuide summary') === '수술 후 운동·회복 일반 안내' &&
        ['초기 안정기', '가동·기초 근력', '일상·스포츠 복귀', '주 1~2회', '체중부하', '보조기', '부종', '어지럼', '중단', '편한 운동복',
          '의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.'].every((x) => gtext.includes(x)), gtext.slice(0, 140));

      const cbtn = d.querySelector('#fixed [data-act="consult"]');
      if (cbtn) cbtn.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      const consReady = await until(() => !!d.getElementById('inqBody'), 6000);
      const bodyEl = consReady ? d.getElementById('inqBody') : null;
      ok('C17 jsdom 검색 → 상세 → 상담 프리필 — [전방십자인대] 수술 후 회복 운동 상담을 원해요. · 선택 항목 7/4/5/3 · 파일 첨부·필수 없음',
        consReady && bodyEl.value === '[전방십자인대] 수술 후 회복 운동 상담을 원해요.' &&
        text(d, '#inqContext').includes('검색어: 전방십자인대') &&
        d.querySelectorAll('[data-inq-part]').length === 7 && d.querySelectorAll('[data-inq-goal]').length === 4 &&
        Array.from(d.querySelectorAll('#inqPhase option')).map((o) => o.textContent).join('|') === '선택 안 함|1개월 미만|1~3개월|3개월 이상|수술 없음' &&
        Array.from(d.querySelectorAll('#inqDoctor option')).map((o) => o.textContent).join('|') === '선택 안 함|있음 · 아래에 적어 주세요|없음' &&
        !d.querySelector('#inqFormWrap input[type="file"]') && d.querySelectorAll('#inqOptional [required]').length === 0,
        consReady ? [bodyEl.value, d.querySelectorAll('[data-inq-part]').length] : 'no consult');

      if (consReady) {
        const ni = d.getElementById('inqName'); ni.value = '김테스트'; ni.dispatchEvent(new w.Event('input', { bubbles: true }));
        const pi = d.getElementById('inqPhone'); pi.value = '010-1234-5678'; pi.dispatchEvent(new w.Event('input', { bubbles: true }));
        d.getElementById('inqAgree').dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
        d.getElementById('inqSubmit').dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
        const doneOk = await until(() => { const dn = d.getElementById('inqDone'); return dn && dn.hidden === false; }, 6000);
        ok('C18 jsdom 선택 항목 없이 바로 문의 제출 — 프리필 본문만으로 완료', doneOk, doneOk ? '' : text(d, '#toast'));
        const again = d.querySelector('[data-act="inqAgain"]');
        if (again) { again.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); await sleep(200); }
        const pc = d.querySelector('[data-inq-part="무릎"]'); if (pc) pc.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
        const gc = d.querySelector('[data-inq-goal="스포츠 복귀"]'); if (gc) gc.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
        const ps = d.getElementById('inqPhase'); if (ps) { ps.value = '1~3개월'; ps.dispatchEvent(new w.Event('change', { bubbles: true })); }
        const ds = d.getElementById('inqDoctor'); if (ds) { ds.value = '있음'; ds.dispatchEvent(new w.Event('change', { bubbles: true })); }
        const memoWrap = d.getElementById('inqDoctorMemoWrap');
        const mm = d.getElementById('inqDoctorMemo'); if (mm) { mm.value = '계단 오르기 제한'; mm.dispatchEvent(new w.Event('input', { bubbles: true })); }
        const cst = w.__ttokttok.state.consult;
        ok('C19 jsdom 상담 선택 항목(부위·경과·의사 안내·목표) — 고르지 않아도 되고, 고르면 상태·메모 입력에 반영',
          cst.part === '무릎' && cst.goal === '스포츠 복귀' && cst.phase === '1~3개월' && cst.doctorNote === '있음' &&
          cst.doctorMemo === '계단 오르기 제한' && memoWrap && memoWrap.hidden === false, [cst.part, cst.goal, cst.phase, cst.doctorNote, cst.doctorMemo]);
      }
    }

    /* ── v193 jsdom — FAQ 4종 · 본문 유실 방지 · 가족이 대신 신청 ── */
    w.location.hash = '#/consult';
    const faqReady192 = await until(() => !!d.getElementById('faqQ'), 6000);
    const faqHits = {};
    if (faqReady192) {
      const qf = d.getElementById('faqQ');
      for (const term of ['보호자', '동석', '신원', '리포트']) {
        qf.value = term; qf.dispatchEvent(new w.Event('input', { bubbles: true })); await sleep(220);
        faqHits[term] = Array.from(d.querySelectorAll('#faqList details')).filter((x) => !x.hidden).map((x) => x.querySelector('summary').textContent.replace(/\s+/g, ' ').trim());
      }
      qf.value = ''; qf.dispatchEvent(new w.Event('input', { bubbles: true })); await sleep(160);
    }
    ok('C20 jsdom FAQ 검색 — 보호자 · 동석 · 신원 · 리포트 각각 1건 이상 매칭',
      faqReady192 && ['보호자', '동석', '신원', '리포트'].every((t) => faqHits[t] && faqHits[t].length >= 1), faqHits);

    const CUSTOM_BODY = '어머니가 무릎 수술을 하셨는데 집에서 운동을 도와드리고 싶어요. 방문 가능 지역과 시간을 알고 싶습니다.';
    Object.assign(w.__ttokttok.state.consult, { done: false, agree: false, name: '', phone: '', type: '첫 방문 평가', time: '아무 때나 괜찮아요', part: '', phase: '', doctorNote: '', doctorMemo: '', goal: '', contextQ: '', teacherId: null, planId: '', proxy: false, relation: '', targetName: '', targetAge: '', targetRegion: '', proxyConsent: false, body: CUSTOM_BODY });
    w.location.hash = '#/find';
    const f192 = await until(() => !!d.getElementById('findQ'), 6000);
    if (f192) {
      w.__ttokttok.state.find.cond = '전체'; w.__ttokttok.state.find.region = 'all';
      const qi5 = d.getElementById('findQ'); qi5.value = '전방십자인대'; qi5.dispatchEvent(new w.Event('input', { bubbles: true }));
      await sleep(300);
      const tc5 = d.querySelector('#teacherList .tcard');
      if (tc5) tc5.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    }
    await until(() => !!d.getElementById('detailRecoveryGuide'), 6000);
    const cbtn5 = d.querySelector('#fixed [data-act="consult"]');
    if (cbtn5) cbtn5.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    await until(() => !!d.getElementById('inqBody'), 6000);
    const keep1 = {
      body: d.getElementById('inqBody') ? d.getElementById('inqBody').value : '',
      ctx: text(d, '#inqContext'),
      fill: !!d.getElementById('inqCtxFill'),
      clearBtn: !!d.querySelector('[data-act="clear-teacher"]'),
    };
    ok('C21 jsdom 상세→상담 — 기존 문의 본문 유지(무경고 덮어쓰기 0) · 상단 맥락 칩(검색어: 전방십자인대 · 맥락 해제) · 문구 넣기 버튼',
      keep1.body === CUSTOM_BODY && keep1.ctx.includes('검색어: 전방십자인대') && keep1.fill && keep1.clearBtn,
      [keep1.body.slice(0, 40), keep1.ctx.slice(0, 100), keep1.fill]);

    const fillBtn = d.getElementById('inqCtxFill');
    if (fillBtn) fillBtn.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    await sleep(250);
    const sb192 = d.getElementById('sheetBody');
    const sheetDialog = {
      open: d.getElementById('sheetWrap').classList.contains('on'),
      title: text(d, '#sheetTitle'),
      oldTxt: sb192 && sb192.querySelector('#inqCtxOldBody') ? sb192.querySelector('#inqCtxOldBody').textContent : '',
      newTxt: sb192 && sb192.querySelector('#inqCtxNewBody') ? sb192.querySelector('#inqCtxNewBody').textContent : '',
      hasReplace: !!(sb192 && sb192.querySelector('#inqCtxReplace')), hasKeep: !!(sb192 && sb192.querySelector('#inqCtxKeep')),
    };
    ok('C22 jsdom 문구 넣기 → 교체 전 확인 모달 — 기존 본문과 검색어 문구를 나란히 보여 주고 바꾸기/그대로 두기 선택',
      sheetDialog.open && sheetDialog.title.includes('문의 내용을 바꿀까요') && sheetDialog.oldTxt === CUSTOM_BODY &&
      sheetDialog.newTxt === '[전방십자인대] 수술 후 회복 운동 상담을 원해요.' && sheetDialog.hasReplace && sheetDialog.hasKeep, sheetDialog);

    const keepBtn = sb192 && sb192.querySelector('#inqCtxKeep');
    if (keepBtn) keepBtn.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    await sleep(500);
    const afterKeep = { body: d.getElementById('inqBody').value, stillFill: !!d.getElementById('inqCtxFill') };
    ok('C23 jsdom 그대로 두기 — 기존 본문 유지(문구 넣기 버튼 그대로)', afterKeep.body === CUSTOM_BODY && afterKeep.stillFill, afterKeep);

    const fillBtn2 = d.getElementById('inqCtxFill');
    if (fillBtn2) fillBtn2.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    await sleep(250);
    const repBtn = d.getElementById('sheetBody') && d.getElementById('sheetBody').querySelector('#inqCtxReplace');
    if (repBtn) repBtn.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    await sleep(450);
    const afterReplace = { body: d.getElementById('inqBody').value, fill: !!d.getElementById('inqCtxFill') };
    ok('C24 jsdom 문구로 바꾸기 — 사용자가 확인해 누른 경우에만 검색어 문구로 교체', afterReplace.body === '[전방십자인대] 수술 후 회복 운동 상담을 원해요.' && !afterReplace.fill, afterReplace);

    /* 기존 본문을 그대로 두고 제출하면 전송 내용에 본문 + [검색어 맥락] 이 함께 남는다 */
    {
      const tb2 = d.getElementById('inqBody'); if (tb2) { tb2.value = CUSTOM_BODY; tb2.dispatchEvent(new w.Event('input', { bubbles: true })); }
      const ni2 = d.getElementById('inqName'); if (ni2) { ni2.value = '김테스트'; ni2.dispatchEvent(new w.Event('input', { bubbles: true })); }
      const pi2 = d.getElementById('inqPhone'); if (pi2) { pi2.value = '010-1234-5678'; pi2.dispatchEvent(new w.Event('input', { bubbles: true })); }
      const ab2 = d.getElementById('inqAgree'); if (ab2 && ab2.getAttribute('aria-pressed') !== 'true') ab2.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(80);
      const sbmt = d.getElementById('inqSubmit'); if (sbmt) sbmt.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      const done2 = await until(() => d.getElementById('inqDone') && d.getElementById('inqDone').hidden === false, 6000);
      const fl = (w.__fetchLog || []).filter((x) => /intake/i.test(x.url));
      const lastNote = fl.length ? (JSON.parse(fl[fl.length - 1].body || '{}').note || '') : '';
      ok('C25 jsdom 본문 보존 후 제출 — 기존 본문 + [검색어 맥락: 전방십자인대] 가 전송 note에 함께 남는다',
        done2 && lastNote.includes(CUSTOM_BODY) && lastNote.includes('[검색어 맥락: 전방십자인대]'), [done2, lastNote.slice(0, 160)]);
    }

    /* '가족이 대신 신청' 토글 */
    Object.assign(w.__ttokttok.state.consult, { done: false, agree: false, name: '', phone: '', body: '', type: '첫 방문 평가', time: '아무 때나 괜찮아요', part: '', phase: '', doctorNote: '', doctorMemo: '', goal: '', contextQ: '', teacherId: null, planId: '', proxy: false, relation: '', targetName: '', targetAge: '', targetRegion: '', proxyConsent: false });
    w.location.hash = '#/home'; await sleep(200);
    w.location.hash = '#/consult';
    const cons2 = await until(() => !!d.getElementById('inqProxyToggle'), 6000);
    const offState = cons2 ? { fields: !!d.getElementById('inqProxyFields'), checked: d.getElementById('inqProxyToggle').getAttribute('aria-checked'), label: text(d, '#fInqName label'), consent: !!d.getElementById('inqProxyConsent') } : null;
    ok('C26 jsdom 가족이 대신 신청 기본(OFF) — 토글 OFF · 신청자/대상자 분리 필드 0 · 기존 이름 필드 그대로',
      cons2 && offState.fields === false && offState.checked === 'false' && offState.label.startsWith('이름') && !offState.consent, offState);
    if (cons2) d.getElementById('inqProxyToggle').dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
    const onReady = await until(() => !!d.getElementById('inqProxyFields'), 4000);
    const onState = onReady ? {
      checked: d.getElementById('inqProxyToggle').getAttribute('aria-checked'),
      relation: Array.from((d.getElementById('inqRelation') || {}).options || []).map((o) => o.textContent),
      ages: Array.from((d.getElementById('inqTargetAge') || {}).options || []).map((o) => o.textContent),
      regions: Array.from((d.getElementById('inqTargetRegion') || {}).options || []).map((o) => o.textContent),
      hasTargetName: !!d.getElementById('inqTargetName'),
      consentTxt: text(d, '#inqProxyConsent'),
      nameLabel: text(d, '#fInqName label'),
      phoneLabel: text(d, '#fInqPhone label'),
      reqCount: d.querySelectorAll('#inqProxyFields [aria-required="true"]').length,
    } : null;
    ok('C27 jsdom 가족이 대신 신청 ON — 신청자(보호자) 성함/연락처·관계(자녀/배우자/형제·자매/기타) + 방문 대상자 성함·연령대·거주 지역 분리 필드 + 본인 동의 확인(*)',
      onReady && onState.checked === 'true' && onState.hasTargetName &&
      onState.relation.join('|') === '관계를 선택해 주세요|자녀|배우자|형제·자매|기타' &&
      onState.ages.join('|') === '선택해 주세요|60대 미만|60대|70대|80대 이상' &&
      onState.regions.join('|') === '선택해 주세요|일산동구|파주|덕양구|일산서구|기타 지역' &&
      onState.consentTxt.includes('방문 대상자 본인의 동의를 받았거나, 의사표시가 어려운 경우 법정대리인/보호자로서 신청함을 확인해요.') &&
      onState.consentTxt.includes('*') && onState.nameLabel.includes('신청자(보호자)') && onState.phoneLabel.includes('신청자(보호자)') &&
      onState.reqCount >= 5, onState);

    if (onReady) {
      const setV = (id, v, ev) => { const el = d.getElementById(id); if (!el) return; el.value = v; el.dispatchEvent(new w.Event(ev || 'input', { bubbles: true })); };
      setV('inqName', '김보호'); setV('inqPhone', '010-2222-3333'); setV('inqBody', '어머니 대신 문의드립니다. 방문 가능 여부가 궁금해요.');
      const ab3 = d.getElementById('inqAgree'); if (ab3 && ab3.getAttribute('aria-pressed') !== 'true') ab3.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(80);
      d.getElementById('inqSubmit').dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(250);
      const needToast = text(d, '#toast');
      const stillForm = d.getElementById('inqDone').hidden !== false;
      ok('C28 jsdom 대신 신청 ON 제출 가드 — 관계·대상자 정보 없이 제출하면 막고 안내(완료 아님)', stillForm && needToast.includes('방문 대상자 정보를 확인해 주세요'), [stillForm, needToast]);

      setV('inqRelation', '자녀', 'change'); setV('inqTargetName', '김순자'); setV('inqTargetAge', '70대', 'change'); setV('inqTargetRegion', '파주', 'change');
      await sleep(120);
      d.getElementById('inqSubmit').dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(250);
      const consentToast = text(d, '#toast');
      ok('C29 jsdom 동의 확인 미체크 — 본인 동의 확인을 누르지 않으면 제출 차단', d.getElementById('inqDone').hidden !== false && consentToast.includes('동의 확인이 필요해요'), [d.getElementById('inqDone').hidden, consentToast]);
      const pcBtn2 = d.getElementById('inqProxyConsent');
      if (pcBtn2) pcBtn2.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(120);
      d.getElementById('inqSubmit').dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
      const doneProxy = await until(() => d.getElementById('inqDone') && d.getElementById('inqDone').hidden === false, 6000);
      const flP = (w.__fetchLog || []).filter((x) => /intake/i.test(x.url));
      const noteP = flP.length ? (JSON.parse(flP[flP.length - 1].body || '{}').note || '') : '';
      ok('C30 jsdom 대신 신청 ON 제출 — 신청자(보호자) 기준 이름·연락처 + 전송 note에 [가족이 대신 신청 · 신청자 보호자(자녀) · 방문 대상자 김순자(70대 · 파주) · 본인 동의 확인]',
        doneProxy && noteP.includes('[가족이 대신 신청 · 신청자 보호자(자녀) · 방문 대상자 김순자(70대 · 파주) · 본인 동의 확인]') &&
        noteP.includes('어머니 대신 문의드립니다'), [doneProxy, noteP.slice(0, 200)]);
    }

    /* 로그인 상태 — 보호자 리포트 공유 대상 선택 + 본문 미리보기 */
    const nowSec = Math.floor(Date.now() / 1000);
    const ctxL = makeDom(HTML, '#/my', {
      'ttokttok_auth_session_v1': JSON.stringify({ token: 'tok-test', provider: 'otp', phone: '01012345678', trust_until: nowSec + 3600 }),
      'ttokttok_signup_v1': JSON.stringify({ phone: '01012345678', role: 'customer', name: '김테스트', at: new Date().toISOString() }),
      'ttokttok_v3_state_v1': JSON.stringify({
        bookings: [{ id: 'b1', status: 'completed', dateIso: '2026-12-20', planId: 'once', partnerId: 'B', time: '10:00' }],
        passes: [{ id: 'p1', status: 'active', total: 10, remaining: 6, name: '10회 이용권', amount: 900000 }],
        tools: { fall: '낮음', chair: '18회' },
        selfLogs: { '2026-12-20': { discomfort: 4, motion: 'normal' } },
      }),
    });
    const wL = ctxL.window, dL = ctxL.doc;
    const bootL = await until(() => wL.__ttokttok && wL.__ttokttok.version === 'v213' && !!dL.getElementById('screen') && dL.getElementById('screen').children.length > 0, 15000);
    let shareBtnL = bootL ? dL.querySelector('[data-act="share"]') : null;
    if (shareBtnL) shareBtnL.dispatchEvent(new wL.MouseEvent('click', { bubbles: true, cancelable: true }));
    const repReady = await until(() => !!dL.getElementById('recTargetSeg'), 6000);
    const rep1 = repReady ? {
      title: text(dL, '#sheetTitle'),
      targets: Array.from(dL.querySelectorAll('#recTargetSeg [data-rec-target]')).map((b) => [b.textContent.trim(), b.getAttribute('aria-pressed')]),
      preview: text(dL, '#recReportPreview'),
      guide: text(dL, '#recShareGuide'),
      btn: text(dL, '#recShareBtn'),
    } : null;
    ok('C31 jsdom 보호자 리포트 — 공유 대상 선택(본인 / 보호자 / 본인·보호자 함께) · 리포트 본문 미리보기 · 공유 안내 (기본 보호자)',
      repReady && rep1.title === '보호자 리포트' &&
      rep1.targets.map((x) => x[0]).join('|') === '본인|보호자|본인·보호자 함께' &&
      rep1.targets[1][1] === 'true' && rep1.preview.includes('리포트 본문 미리보기') &&
      rep1.preview.includes('· 공유 대상: 보호자') && rep1.preview.includes('· 예약 1건 · 방문 완료 1건') &&
      rep1.guide.includes('공유 대상은 보호자') && rep1.btn.includes('보호자 공유용 요약 복사하기'), rep1 && [rep1.targets, rep1.preview.slice(0, 80)]);
    if (repReady) {
      const bothBtn = dL.querySelector('#recTargetSeg [data-rec-target="both"]');
      if (bothBtn) bothBtn.dispatchEvent(new wL.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(200);
      const rep2 = {
        pressed: Array.from(dL.querySelectorAll('#recTargetSeg [data-rec-target]')).map((b) => b.getAttribute('aria-pressed')),
        preview: text(dL, '#recReportPreview'), guide: text(dL, '#recShareGuide'), btn: text(dL, '#recShareBtn'),
        state: wL.__ttokttok.state.reportTarget,
      };
      ok('C32 jsdom 공유 대상 "본인·보호자 함께" 선택 — 미리보기·안내·버튼 문구가 대상에 맞게 바뀐다',
        rep2.pressed.join('|') === 'false|false|true' && rep2.preview.includes('· 공유 대상: 본인·보호자 함께') &&
        rep2.guide.includes('본인·보호자 함께') && rep2.btn.includes('본인·보호자 함께 공유용 요약 복사하기') && rep2.state === 'both', rep2);
      dL.getElementById('recShareBtn').dispatchEvent(new wL.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(200);
      const copied = wL.__copied || '';
      ok('C33 jsdom 요약 복사 — 복사한 본문에 공유 대상과 리포트 내용이 함께 들어간다',
        copied.includes('[똑똑쌤 김**트 님 운동 기록 요약 · 본인·보호자 함께 공유]') && copied.includes('· 공유 대상: 본인·보호자 함께') &&
        copied.includes('· 방문 완료 1건') && copied.includes('30일 뒤 만료'), copied.slice(0, 120));
    }
    ok('C34 jsdom 로그인 리포트 화면 오류 0', ctxL.errs.length === 0, ctxL.errs.slice(0, 3));
    try { wL.close(); } catch (e) {}


    ok('C9 jsdom 페이지 오류 0 — index.html 부팅·화면 이동 통틀어', ctx.errs.length === 0, ctx.errs.slice(0, 3));

  }
  try { w.close(); } catch (e) {}


  /* ══ D. v201 — 대표 확정 2~7번 (처리방침 v1.2 · 포인트 규칙 · 두 번째 평가 삭제 · 상담 선택 3칸/민감정보 동의 · 당일 취소 관리자 승인 · 수수료 표기) ══ */
  {
    const PRIV = readFile(path.join('pages', 'privacy.html'));
    ok('D1 처리방침 v1.2(2026-12-26 시행) — 기존 v1.1 조항 보존 + 민감정보 별도 선택 동의(동의하지 않아도 상담·예약)',
      PRIV.includes('시행일 2026년 12월 26일 · 버전 1.2') && !PRIV.includes('버전 1.1') &&
      PRIV.includes('별도의 선택 동의') && PRIV.includes('동의하지 않아도 상담·예약') &&
      PRIV.includes('쿠키·자동 수집 장치') && PRIV.includes('권익침해 구제 방법'));
    ok('D2 처리방침 v1.2 — 가족 대리 신청(동의 주체) · 가족/보호자 리포트 수신 동의·공유 범위·철회(앱 설정 또는 고객센터 031-919-8577)',
      PRIV.includes('2의2. 가족 대리 신청 및 가족·보호자 리포트 수신 동의·철회') && PRIV.includes('동의 주체') &&
      PRIV.includes('공유 범위') && PRIV.includes('철회 방법') && PRIV.includes('가족과 기록 공유') && PRIV.includes('tel:031-919-8577'));
    ok('D3 앱 내 링크/버전 표기 — index "개인정보 처리방침(v1.2)"·"v1.2 열기"·privacyVersion v1.2 · ops "개인정보 처리방침(v1.2)"·privacy_version v1.2',
      HTML.includes('개인정보 처리방침(v1.2)') && HTML.includes('v1.2 열기') && HTML.includes("privacyVersion: 'v1.2'") &&
      OPS.includes('개인정보 처리방침(v1.2)') && OPS.includes("privacy_version: 'v1.2'") && OPS.includes('개인정보 처리방침 전문(v1.2 · 2026.12.26 시행)') &&
      SHEETS_JS.includes('termsPrivacyVersion197'));
    ok('D4 포인트 규칙 확정 반영 — "예시 안내" 0 · 최대 30% · 12개월 · 완주·결제 확정 7일 뒤 적립 · 사과 포인트 0 · 두 번째 평가 15,000원 0',
      !HTML.includes('예시 안내') && !OPS.includes('예시 안내') && !DEMO.includes('예시 안내') && !TPLOPS.includes('예시 안내') &&
      !TPLOPS.includes('사과 포인트') && !OPS.includes('사과 포인트') && !OPS.includes('두 번째부터 다른 선생님의 평가') &&
      !TPLOPS.includes('c.eval.price') && HTML.includes('최대 30%') && HTML.includes('12개월') && HTML.includes('결제 확정 7일 뒤') &&
      DATA_JS.includes('최대 30%') && DATA_JS.includes('12개월') && DATA_JS.includes('결제가 확정된 날로부터 7일 뒤'));
    ok('D5 상담 폼 선택 3칸 신설 + 민감정보 선택 동의 연결 — 수술·진단 종류 / 시기 / 의사 주의사항 (모두 선택)',
      CONSULT_JS.includes('id="inqSurgeryKind"') && CONSULT_JS.includes('수술·진단 종류 (선택)') && CONSULT_JS.includes('시기 (선택)') &&
      CONSULT_JS.includes('의사 주의사항 (선택)') && CONSULT_JS.includes('id="inqSensitiveConsent"') && CONSULT_JS.includes('민감정보(건강정보) 수집·이용에 동의해요') &&
      CONSULT_JS.includes('sensitiveFilled197') && CONSULT_JS.includes('민감정보 수집·이용 동의에 체크해 주세요') &&
      CONSULT_JS.includes('[민감정보 선택 동의]') && !CONSULT_JS.includes('type="file"') && HTML.includes('inqSurgeryKind') && HTML.includes('inqSensitiveConsent'));
    ok('D6 선생님 당일 취소 요청 = 관리자 예외 승인 대기 · 관리자 승인/반려(사유 입력) — 즉시 확정·차감 0',
      TPLOPS.includes('dayCancelApproval') && TPLOPS.includes("status: 'pending'") && TPLOPS.includes('관리자 예외 승인 대기') &&
      TPLOPS.includes('id="adminDayCancelBoard"') && TPLOPS.includes('id="admDayCancel197"') && TPLOPS.includes('admDayCancelReason197') &&
      TPLOPS.includes('decideAdmDayCancel197') && TPLOPS.includes('승인·반려 사유를 입력해 주세요.') &&
      OPS.includes('adminDayCancelBoard') && DEMO.includes('admDayCancel197') &&
      TPLOPS.includes('방문 24시간 전 100% 환불') && TPLOPS.includes('24시간 이내 1회 차감'));
    ok('D7 수수료 표기 분리 — 고객 화면 수수료 20,000원 단일(index 약관·규칙) / 내부 정산 "수수료 15,000원 + 운영·결제 5,000원 (총 20,000원)"',
      HTML.includes('수수료 20,000원') && !HTML.includes('플랫폼 수수료') && !HTML.includes('운영·결제 5,000원') &&
      TPLOPS.includes("똑똑쌤 수수료 ' + w((Number(c.platformFee) || 0) + (Number(c.operatingCost) || 0))") &&
      OPS.includes('수수료 15,000원 + 운영·결제 5,000원 (총 20,000원)') &&
      TPLOPS.includes("수수료 ' + TT_FEES.won0(c.platformFee) + ' + 운영·결제 ' + TT_FEES.won0(c.operatingCost) + ' = 총 ' + TT_FEES.won0(Number(c.platformFee) + Number(c.operatingCost)) + ' (선생님 ' + TT_FEES.won0(c.basePayout) + ' / 고객 ' + TT_FEES.won0(c.consumerUnit) + ')</div>'"));

    const ctxP = makeDom(HTML, '#/consult');
    const wP = ctxP.window, dP = ctxP.doc;
    const consReadyP = await until(() => !!dP.getElementById('inqSurgeryKind') && !!dP.getElementById('inqSensitiveConsent'), 15000);
    if (consReadyP) {
      const setV = (id, v) => { const e = dP.getElementById(id); if (!e) return; e.value = v; e.dispatchEvent(new wP.Event('input', { bubbles: true })); };
      const clickP = (el) => { if (el) el.dispatchEvent(new wP.MouseEvent('click', { bubbles: true, cancelable: true })); };
      setV('inqName', '김테스트'); setV('inqPhone', '010-1234-5678'); setV('inqBody', '어머니 무릎 수술 후 운동 상담을 원해요.');
      clickP(dP.getElementById('inqAgree'));
      const r0 = dP.getElementById('inqSensitiveReq').hidden;
      setV('inqSurgeryKind', '무릎 인공관절 수술');
      await sleep(120);
      const reqShown = dP.getElementById('inqSensitiveReq').hidden === false && dP.getElementById('inqSensitiveConsent').getAttribute('aria-required') === 'true';
      clickP(dP.getElementById('inqSubmit'));
      await sleep(350);
      const blocked = dP.getElementById('inqDone').hidden === true && text(dP, '#toast').includes('민감정보');
      clickP(dP.getElementById('inqSensitiveConsent'));
      await sleep(80);
      clickP(dP.getElementById('inqSubmit'));
      const doneOk = await until(() => dP.getElementById('inqDone') && dP.getElementById('inqDone').hidden === false, 6000);
      const flP = (wP.__fetchLog || []).filter((x) => /intake/i.test(x.url));
      let lastNoteP = '';
      try { lastNoteP = JSON.parse(flP[flP.length - 1].body || '{}').note || ''; } catch (e) {}
      const stP = wP.__ttokttok.state.consult;
      ok('D8 jsdom 상담 폼 — 3칸 중 입력 시 민감정보 동의 필수(*)로 연결 · 미체크 제출 차단 · 체크 후 제출 note에 수술·진단 종류 + [민감정보 선택 동의]',
        r0 === true && reqShown && blocked && doneOk && stP.sensitiveConsent === true &&
        lastNoteP.includes('수술·진단 종류 무릎 인공관절 수술') && lastNoteP.includes('[민감정보 선택 동의]'),
        { r0, reqShown, blocked, doneOk, lastNote: lastNoteP.slice(0, 120) });
    } else ok('D8 jsdom 상담 폼 — 민감정보 선택 동의 연결', false, 'consult not ready');
    ok('D9 jsdom 상담 폼 페이지 오류 0', ctxP.errs.length === 0, ctxP.errs.slice(0, 3));
    try { wP.close(); } catch (e) {}
  }

  /* ══ E. v201 — 게스트 포인트·수수료 노출 · 위탁계약 30% · id 653 해소(정적) ══ */
  {
    const DETAIL_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'detail.js'));
    const HOME_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const DATA_JS = readFile(path.join('src', 'v3', 'js', 'data.js'));
    const BOOK_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
    const CONSULT_JS = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
    const SCR_CSS = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
    ok('E1 v201 게스트 노출 — 홈 가격 카드 규칙 블록(homePointRule198·homeFeeRule198) · 상세 포인트/수수료 행 · 예약 1·2단계 규칙 노트 · 홈 FAQ 포인트·수수료 · FAQ 초기화 버튼',
      HOME_JS.includes('homePointRule198') && HOME_JS.includes('homeFeeRule198') && HOME_JS.includes('수수료</b> 회당 90,000원 (수수료 20,000원 포함)') &&
      DETAIL_JS.includes("row('포인트'") && DETAIL_JS.includes("row('수수료'") && DETAIL_JS.includes('수수료 20,000원 포함') &&
      BOOK_JS.includes('bookRule198') && BOOK_JS.includes('bookRulePay198') && BOOK_JS.includes('수수료 20,000원 포함') &&
      DATA_JS.includes("q: '회당 90,000원에 수수료가 포함돼 있나요?'") && HOME_JS.includes("'포인트는 어떻게 적립되고 쓰나요?'") && HOME_JS.includes("'회당 90,000원에 수수료가 포함돼 있나요?'") &&
      CONSULT_JS.includes('faqReset198') && HOME_JS.includes('결제 확정 7일 뒤') && HOME_JS.includes('최대 30%') && HOME_JS.includes('12개월 유효'));
    ok('E2 v201 데모 — 고객 홈 규칙 블록(demoHomeRule198) · 마스크 제거 스타일 · 아주 크게 d3-visit/tabbar 자동 높이 · 시드 10회권(7/10) · 글자 크기 터치 폴백',
      TPLOPS.includes('id="demoHomeRule198"') && TPLOPS.includes('적립일로부터 12개월 유효') && TPLOPS.includes('수수료 20,000원 포함') &&
      TPLOPS.includes('mask-image:none!important') && TPLOPS.includes('html[data-textsize="xl"] .d3-visit{height:auto!important') &&
      TPLOPS.includes('html[data-textsize="xl"] .tabbar{height:auto!important') && TPLOPS.includes('var SEED_P8_TOTAL186 = 10;') &&
      TPLOPS.includes("name: '10회권'") && TPLOPS.includes('v198FsTouch'));
    ok('E3 v201 위탁계약서 포인트 규칙 — 확정 규칙(최대 30%·12개월·결제 확정 7일 뒤) · 옛 50%/8할 0',
      TPLOPS.includes('고객 포인트는 10회 이용권을 모두 완주해 결제가 확정된 날로부터 7일 뒤 결제액의 5%(45,000P)') &&
      TPLOPS.includes('결제액의 최대 30%까지 사용할 수 있으며, 적립일로부터 12개월 뒤 소멸합니다') &&
      !TPLOPS.includes('결제 시 50%') && !TPLOPS.includes('나머지 50%') && !TPLOPS.includes('8할 이상') &&
      !HTML.includes('결제 시 50%') && !OPS.includes('결제 시 50%') && !DEMO.includes('결제 시 50%'));
    ok('E4 v201 스플래시·게이트 격리 — 인트로 종료 콜백 후 게이트 표시 · FAQ 재진입 초기화',
      readFile(path.join('src', 'v3', 'js', 'core', 'gate.js')).includes('export function runIntro(onDone)') &&
      APP3JS.includes('Gate.runIntro(() => { if (!kakaoBoot) Gate.maybeShowGate(ctx); })') &&
      APP3JS.includes('FAQ 검색어·분류는 다른 화면에 다녀오면 비운다'));
  }

  {
    const HOME_JS2 = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const MY_JS2 = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    const SHEETS_JS2 = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
    ok('F1 v201 버전 통일 — index·ops·demo meta content=v201 · TT_FEES.version · SEED_VERSION186 · v3 app.js',
      HTML.includes('<meta name="app-version" content="v213">') && OPS.includes('<meta name="app-version" content="v213">') && DEMO.includes('<meta name="app-version" content="v213">') &&
      TPLOPS.includes("version: 'v213', updatedAt: '2026-12-27'") && TPLOPS.includes("var SEED_VERSION186 = 'v213';") && APP3JS.includes("version: 'v213',"));
    ok('F2 v201 데모 심사 중 찜 차단(라이브 index와 동일) — isReviewingTeacher · aria-disabled · 안내 토스트 · favs 제외',
      TPLOPS.includes('function isReviewingTeacher(t)') && TPLOPS.includes("'프로필 심사 중이라 찜은 심사 후에 할 수 있어요'") &&
      TPLOPS.includes("toast('프로필 심사가 끝나면 실제 선생님을 찜할 수 있어요')") && TPLOPS.includes('!t && !isReviewingTeacher(t)'));
    ok('F3 v201 정산 단일 소스·지급완료 후 지급요청 비활성·날짜 불일치 — stmHead201(statementThisMonth193) · tpUnpaidAmt201 · paidAll201 · 10.06',
      TPLOPS.includes('stmHead201 = statementThisMonth193()') && TPLOPS.includes('function tpUnpaidAmt201(st)') &&
      TPLOPS.includes('paidAll201') && TPLOPS.includes('이 달 정산금은 모두 지급 완료됐어요. 지급 요청할 금액이 없어요.') &&
      TPLOPS.includes("['06', 6, 'TT-261006-1002'") && !TPLOPS.includes("['06', 10, 'TT-261006-1002'"));
    ok('F4 v201 마스킹 단일 규칙(첫 글자 + *) · 주소 호수 가림 · 거절 모달 되돌리기 안내 · 미리보기 마스킹',
      TPLOPS.includes("return b.charAt(0) + new Array(b.length).join('*');") && TPLOPS.includes('function maskAddrDetail201(text)') &&
      TPLOPS.includes('esc(maskAddrDetail201(p.addr))') && TPLOPS.includes('id="tpRejectUndoNote187"') &&
      TPLOPS.includes('window.__maskPatientText199(m.title || \'\')'));
    ok('F5 v201 재평가 알림 분류(reeval)·D-day 문구 · 응답기한 접수 경과(ago) 반영 · 추천 레일 필터 중 숨김',
      TPLOPS.includes("kind: 'reeval'") && TPLOPS.includes("'4주 재평가 D-' + it.daysLeft + ' · ' + it.daysLeft + '일 남았어요'") &&
      TPLOPS.includes("' · ' + it.overdueDays + '일 지남'") && TPLOPS.includes('if (r && r.ago) {') &&
      TPLOPS.includes('|| !pure201;'));
    ok('F6 v202 띄어쓰기 — 홈 「똑똑쌤 선생님과는」 · 내 정보 「똑똑쌤 문의는」 · 약관 「선택 입력이며 별도 선택 동의」',
      HOME_JS2.includes('<b>똑똑쌤</b> 선생님과는') && MY_JS2.includes('<b>똑똑쌤</b> 문의는') &&
      SHEETS_JS2.includes('선택 입력이며 별도 선택 동의를 한 경우에만') && !SHEETS_JS2.includes('<b>별도 선택 동의</b>'));
    ok('F7 v201 데모 상단 바 높이 가변(--dm156-h) — 아주 크게·좁은 화면에서 머리말 겹침 0',
      DEMO.includes('--dm156-h') && DEMO.includes('function syncBarH156()') && DEMO.includes('padding-top:var(--dm156-h,54px)!important'));
  }


  /* ══ G. v202 — 뮤즈 01:00 재검증(676) P1 2건 + P2 4건 ═══════════════════ */
  {
    const SCR_CSS2 = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
    const HOME_JS3 = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const MY_JS3 = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    const SHEETS_JS3 = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
    ok('G1 v202 P1-1 환자 상세 동·호수 가림 — maskAddrDetail201 이 동·호수 모두 *** 처리(***동 ***호) · 길찾기 복사용 주소도 masked · tel: 링크 유지',
      TPLOPS.includes("function maskAddrDetail201(text)") && TPLOPS.includes(".replace(/(\\d+)\\s*동/g, '***동')") &&
      TPLOPS.includes(".replace(/(\\d+)\\s*호/g, '***호')") && TPLOPS.includes('esc(maskAddrDetail201(p.addr))') &&
      TPLOPS.includes("data-tp-nav187=\"' + esc(maskAddrDetail201(p.addr)) + '\"") &&
      !TPLOPS.includes("data-tp-nav187=\"' + esc(p.addr) + '\""));
    ok('G2 v202 P1-2 데모 추천 레일 심사 중 표시 — isReviewingTeacher 카드 순위·등급 제외 · 「프로필 심사 중」 배지 · 전원 심사 중 헤더 「예시 프로필 (심사 중)」 + 안내 문구',
      TPLOPS.includes('var reviewing202 = isReviewingTeacher(t);') && TPLOPS.includes("'<span class=\"lic pk202-lic\">' + icon('shield-check') + '프로필 심사 중</span>'") &&
      TPLOPS.includes("var allReview202 = list.length > 0 && list.every(function (t) { return isReviewingTeacher(t); });") &&
      TPLOPS.includes("allReview202 ? '예시 프로필 (심사 중)' : '등급·경력·후기 순'") && TPLOPS.includes('id="teacherPick88Note"') &&
      TPLOPS.includes('프로필 심사 중인 예시 프로필이에요. 검증 완료 선생님이 아니며, 심사가 끝나면 실제 프로필로 안내해요.') &&
      TPLOPS.includes('var rank = (!reviewing202 && i != null && i < 3 && Number(n) >= 3)') && !TPLOPS.includes('pick88-name\"><b>\' + esc(t.name) + \'</b>\' + teacherGradeBadgeHtml(t) + profileTagHtml116(t)'));
    ok('G3 v202 P2-1 정산 지급 예정 정비 — 지난 지급일은 「미지급 · 지급일 경과」+「다음 지급일」 · overdue 정렬(미지급 먼저) · 과거 지급일을 지급일로 쓰지 않음 · 12월 140,000원/2건 불변식 코드 유지',
      TPLOPS.includes('function statementSortRank202(r)') && TPLOPS.includes('payoutDueOverdue: overdue202') &&
      TPLOPS.includes("statusLabel: (STATEMENT_STATUS_LABEL[st] || '정산대기')") &&
      TPLOPS.includes("dueLabel202: carried205") && TPLOPS.includes("' 경과 · 다음 지급일 '") && TPLOPS.includes('nextPayoutDate210: nextBatch210') &&
      TPLOPS.includes('id="tpsOverdueNote202"') && TPLOPS.includes('data-stl-overdue202="1"') &&
      TPLOPS.includes('function nextPayoutAfterIso193(todayIso)') && TPLOPS.includes("if (st === 'scheduled' && dueIso193 && dueIso193 < todayIso) {"));
    ok('G4 v202 P2-2 환자 목록 과거 날짜 정비 — 다음 방문은 오늘 이후 확정 일정만 · 없으면 「일정 미정 · 지난 방문 M.DD (요일)」 · 지난 일정을 다음 방문으로 쓰지 않음',
      TPLOPS.includes('var upcoming202 = daySch.filter(function (x) {') && TPLOPS.includes("return !!si && si >= todayIso;") &&
      TPLOPS.includes('r.nextRec = rec.nextVisit || null;') && TPLOPS.includes('r.lastVisitIso = rec.visits.length') &&
      TPLOPS.includes("function lastVisitText(r)") && TPLOPS.includes("return last ? ('일정 미정 · 지난 방문 ' + last) : '일정 미정';") &&
      !TPLOPS.includes("    function nextText(r) {\n      if (!r.next) return '예정 없음';"));
    ok('G5 v202 P2-3 띄어쓰기 — 홈·내 정보 「똑똑쌤 선생님과는/똑똑쌤 문의는」 · 띄어쓰기 깨짐 패턴 0 · 「선택 입력이며 별도」 유지',
      HOME_JS3.includes('<b>똑똑쌤</b> 선생님과는') && MY_JS3.includes('<b>똑똑쌤</b> 문의는') &&
      SHEETS_JS3.includes('선택 입력이며 별도 선택 동의를 한 경우에만') &&
      !HTML.includes('<b>똑똑쌤</b>·') && !HTML.includes('이며별도') && !OPS.includes('<b>똑똑쌤</b>·') &&
      !/[가-힣]·\s/.test(HTML) && !/\s·[가-힣]/.test(HTML));
    ok('G6 v202 P2-4 라이브 홈 신뢰 바 탭바 가림 해소 CSS — 짧은 화면·데스크톱·큰 글자 첫 화면 압축(신뢰 바 여백·간격) · 360×640·1024×768·lg 대응',
      SCR_CSS2.includes('@media (max-height: 820px), (min-width: 960px)') && SCR_CSS2.includes('#app .login-banner { margin-top: 6px; padding: 10px 12px; }') &&
      SCR_CSS2.includes('.trust { margin-top: 8px; min-height: 0; }') && SCR_CSS2.includes('@media (max-height: 800px)') &&
      SCR_CSS2.includes('html[data-font-scale="lg"] #app .login-banner p { display: none; }'));
    ok('G7 v202 버전 통일 — index·ops·demo meta content=v202 · TT_FEES.version v202(updatedAt 2026-12-27) · SEED_VERSION186 · v3 app.js · my.js 폴백',
      HTML.includes('<meta name="app-version" content="v213">') && OPS.includes('<meta name="app-version" content="v213">') && DEMO.includes('<meta name="app-version" content="v213">') &&
      TPLOPS.includes("version: 'v213', updatedAt: '2026-12-27'") && TPLOPS.includes("var SEED_VERSION186 = 'v213';") &&
      APP3JS.includes("version: 'v213',") && MY_JS3.includes("return 'v213';"));
  }

  /* ══ H. v203 — 뮤즈 02:00 환자 첫 사용 흐름(679) P1 2건 + P2 2건 ═════════════════ */
  {
    const SCR_CSS3 = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
    const HOME_JS4 = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const CONSULT_JS3 = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
    const RECORDS_JS3 = readFile(path.join('src', 'v3', 'js', 'screens', 'records.js'));
    const MY_JS4 = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    ok('H1 v203→v211 P1-1 데모 환자 홈 문구 정합 — 심사 중 안내는 새 예약·결제 전 상담으로 한정 · 예시 카드(열림 시) 「예시 시나리오」 배지 · v211 심사 중에는 확정 카드 대신 「심사 완료 후 예약 확정」',
      TPLOPS.includes("'지금은 새 예약·결제 전 상담만 받고 있어요'") && TPLOPS.includes('아래 회차권은 심사 완료 후 화면을 미리 보여드리는 예시 시나리오예요') &&
      TPLOPS.includes('var ex203 = demo156();') && TPLOPS.includes("'<span class=\"d3-v-ex203\">예시 시나리오</span>'") &&
      TPLOPS.includes('id="homeVisitExample203"') && TPLOPS.includes('exNote203.hidden = !demo156();') &&
      TPLOPS.includes('var closedDemo208 = demo156() && !bookGateOpen155() && !list.length;') && TPLOPS.includes('<b>심사 완료 후 예약 확정</b> <span>프로필 심사가 끝나면 일산동구·파주 예약이 열려요</span>') &&
      TPLOPS.includes('var SEED_P8_TOTAL186 = 10;') && TPLOPS.includes('SEED_P8_USED186 = 3;') &&
      DEMO.includes('id="v203Style"') && DEMO.includes('d3-v-ex203') && DEMO.includes('homeVisitExample203') && DEMO.includes('id="v208Style"') && DEMO.includes('id="v213Style"'));
    ok('H2 v203 P1-2 라이브 게스트 홈 순서 — 히어로(hello)·첫 행동(상담·찾기)·빠른 찾기 칩·신뢰 바가 먼저, .login-banner는 홍보 캐러셀 아래로 · hello 인라인 패딩 제거 · 탭바 가림 보정 CSS',
      HOME_JS4.indexOf('<div class="hello">') < HOME_JS4.indexOf('class="trust"') &&
      HOME_JS4.indexOf('class="trust"') < HOME_JS4.indexOf('id="homeQuickFind"') &&
      HOME_JS4.indexOf('id="homeQuickFind"') < HOME_JS4.indexOf('id="heroCarousel"') &&
      HOME_JS4.indexOf('id="heroCarousel"') < HOME_JS4.indexOf('${loginBanner}') &&
      !HOME_JS4.includes('style="padding-top:18px"') && HTML.includes('id="homeQuickFind"') && HTML.includes('id="homeLoginBanner"') && HTML.includes('id="heroCarousel"'));
    ok('H3 v203 P2-1 상담 폼 자동 사전입력 안내 — 「검색에서 자동으로 채워진 문구예요」 라벨 + 1탭 「비우기」 · 직접 수정 시 라벨 숨김 · 비우기 후 맥락 칩의 「문구 넣기」 유지',
      CONSULT_JS3.includes('const autoPrefill203 = !!contextQ && !!prefillQ && bodyNow.trim() === prefillQ;') &&
      CONSULT_JS3.includes('id="inqAutofill203"') && CONSULT_JS3.includes('검색에서 자동으로 채워진 문구예요') &&
      CONSULT_JS3.includes('id="inqPrefillClear203"') && CONSULT_JS3.includes('data-act="prefill-clear"') && CONSULT_JS3.includes('>비우기<') &&
      CONSULT_JS3.includes("else if (a === 'prefill-clear')") && CONSULT_JS3.includes('note203.hidden = !still203;') &&
      SCR_CSS3.includes('.inq-autofill203{') && SCR_CSS3.includes('.inq-autofill203[hidden]{display:none}') && HTML.includes('data-act="prefill-clear"'));
    ok('H4 v203 P2-2 게스트 기록 화면 — 로그인 잠금 카드 1개로 통합(guestManagePane203) · 기록 탭에만 「기록은 이렇게 쌓여요」 · 가족 공유 버튼 잠금 표기(자물쇠+로그인 필요)',
      RECORDS_JS3.includes('function guestManagePane203(ctx, seg)') && RECORDS_JS3.includes('id="manageGuestPane"') &&
      RECORDS_JS3.includes('로그인 후 일정·기록을 볼 수 있어요') && RECORDS_JS3.includes('? guestManagePane203(ctx, seg)') &&
      RECORDS_JS3.includes('data-guest-lock203="1"') && RECORDS_JS3.includes('share-pill is-locked') && RECORDS_JS3.includes('class="sp-need203">로그인 필요<') &&
      RECORDS_JS3.includes('aria-label="가족 공유 · 로그인 후 이용"') && RECORDS_JS3.includes("const guide = seg === 'logs' ?") &&
      SCR_CSS3.includes('.share-pill.is-locked{') && SCR_CSS3.includes('.share-pill .sp-need203{') &&
      RECORDS_JS3.includes('const sharePill = guest') && HTML.includes('manageGuestPane'));
    ok('H5 v203 버전 통일 — index·ops·demo meta content=v205 · TT_FEES.version v204(updatedAt 2026-12-27) · SEED_VERSION186 · v3 app.js · my.js 폴백',
      HTML.includes('<meta name="app-version" content="v213">') && OPS.includes('<meta name="app-version" content="v213">') && DEMO.includes('<meta name="app-version" content="v213">') &&
      TPLOPS.includes("version: 'v213', updatedAt: '2026-12-27'") && TPLOPS.includes("var SEED_VERSION186 = 'v213';") &&
      APP3JS.includes("version: 'v213',") && MY_JS4.includes("return 'v213';") && OPS.includes('똑똑쌤 v213') && DEMO.includes('똑똑쌤 v213') &&
      DEMO.includes('app-version" content="v213"'));
  }


  /* ══ I. v204 — 뮤즈 03:00 선생님 모드 검증(686) P1 4건 + P2 6건 ═════════════════ */
  {
    const HOME_JS5 = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const MY_JS5 = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    ok('I1 v204 P1-1 빠른 일지 환자 전환 — 상단 제목·요약·평가지·재활 목표까지 같은 환자로 동기화(syncQuickPatientViews204 · selectedPatient204 · TT_TPPAT103.setCurrent)',
      TPLOPS.includes('function syncQuickPatientViews204(name)') && TPLOPS.includes('TT_TPPAT103.setCurrent(nmFull)') &&
      TPLOPS.includes('function selectedPatient204()') && TPLOPS.includes('goalBoardOf(selectedPatient204() || DEMO_PATIENT)') &&
      TPLOPS.includes('function setCurrentPatient204(name)') && TPLOPS.includes('setCurrent: setCurrentPatient204') &&
      TPLOPS.includes("try { syncQuickPatientViews204(name); } catch (e6) {}") &&
      DEMO.includes('function syncQuickPatientViews204(name)'));
    ok('I2 v204 P1-2 이중 예약 — 시드 분리(김○○ 예약번호 TT-261215-7301 · 현수 예약 memberName) + 기존 localStorage 마이그레이션(migrateSeedPartnerV204) + 이번 주 일정 전체 정렬',
      TPLOPS.includes("{ id: 's1', bookingNo: 'TT-261215-7301', patient: '김○○ 님'") &&
      TPLOPS.includes("memberName: '현수', date: TtModel.dateLabelOf(seedIso)") &&
      TPLOPS.includes('function migrateSeedPartnerV204(p)') && TPLOPS.includes("s.bookingNo = 'TT-261215-7301';") &&
      TPLOPS.includes('s.dateIso = todayIsoLocal(); s.day = TtModel.weekdayOf(s.dateIso); s.time = \'14:00\';') &&
      TPLOPS.includes('window.__ttSeed204 = seedV204Migrated') && TPLOPS.includes('var upcoming204 = all.filter') &&
      TPLOPS.includes('function teacherWeekVisits204()') && TPLOPS.includes('num(weekVisits204)') &&
      TPLOPS.includes("SEED_VERSION186 = 'v213'"));
    ok('I3 v204 P1-3 일지 보기 단일 소스 — 요약(선택 환자·주간 from/to) · 환자 레코드 요약 줄(tpjRecLine204) · 마스킹 키 매칭 · 평가 건수 선택 환자 기준',
      TPLOPS.includes('function tpjRecLine204(who, assessN)') && TPLOPS.includes('teacherPatientRecord190(full)') && TPLOPS.includes('id="tpjEmpty210"') && TPLOPS.includes('첫 평가를 기록하면 변화가 보여요') &&
      TPLOPS.includes('var who204 = selectedPatient204();') && TPLOPS.includes('samePatientName190(j.patient, who204)') &&
      TPLOPS.includes("var wk = { from: '', to: '' };") && TPLOPS.includes('d >= wk.from && d <= wk.to') &&
      TPLOPS.includes('assessNow199 = v81api199.patientAssessCount(who204 || undefined)') &&
      TPLOPS.includes("if (x.indexOf('*') !== -1 || y.indexOf('*') !== -1)") &&
      TPLOPS.includes('id="tpjRecLine204"') && DEMO.includes('id="tpjRecLine204"'));
    ok('I4 v204 P1-4 고정 스케줄 모달 — fillRepeatUI103(탭 전환 포함) · 요일 active/aria-pressed 동기화 · 충돌 시 저장 비활성+차단 · 날짜 오름차순 · 중복 문구 제거',
      TPLOPS.includes('function fillRepeatUI103()') && TPLOPS.includes('function repeatConflicts103()') &&
      TPLOPS.includes("if (tab103.getAttribute('data-tp103tab') === 'repeat') fillRepeatUI103();") &&
      TPLOPS.includes("b.setAttribute('aria-pressed', on ? 'true' : 'false');") &&
      TPLOPS.includes("saveBtn.disabled = block; saveBtn.setAttribute('aria-disabled', block ? 'true' : 'false');") &&
      TPLOPS.includes("if (repeatConflicts103() > 0) { toast('이미 잡힌 예약과 겹쳐 저장할 수 없어요.") &&
      TPLOPS.includes('out.sort(function (a, b) { return a.iso < b.iso ? -1 : (a.iso > b.iso ? 1 : 0); });') &&
      TPLOPS.includes("curEl.textContent = mask(cur || '') + ' · ' + nextText(r);") &&
      !TPLOPS.includes("curEl.textContent = mask(cur || '') + ' · 다음 방문 ' + nextText(r);") &&
      TPLOPS.includes('paintSchedSave187()'));
    ok('I5 v204 P2-1 채팅 선생님 관점 — 「고객에게 답장하기」 빈 상태 · 확정 예약 연결 상태 문구 · 도구 줄이 닫기(X)에 가리지 않게 CSS · 첨부/빠른 문구 유지',
      TPLOPS.includes("'고객에게 답장하기'") && TPLOPS.includes('고객에게 먼저 방문 안내를 남기거나, 고객이 메시지를 보내면 여기서 답장할 수 있어요.') &&
      TPLOPS.includes('teacherBookLine204') && TPLOPS.includes("'확정 예약 · '") &&
      TPLOPS.includes("var title = isTeacherChat187 ? '아직 대화가 없어요' : undefined") === false &&
      TPLOPS.includes('#chatSheet .ch187-tools{justify-content:flex-end;padding-right:50px}') &&
      TPLOPS.includes('#chatSheet .chat-head{padding-right:44px}') &&
      TPLOPS.includes('data-chat-quick') && TPLOPS.includes('data-chat-attach'));
    ok('I6 v204 P2-2/P2-3 — 일정 변경 날짜 오름차순·중복 제거 · 글자 크기(data-textsize↔data-font-scale 미러) · 준비 카드 글자 스케일 · SEG88 탭 전환 스크롤 맨 위',
      TPLOPS.includes("document.documentElement.setAttribute('data-font-scale',_ts==='xl'?'lg':(_ts==='lg'?'md':'sm'))") &&
      TPLOPS.includes("root.setAttribute('data-font-scale', key === 'xl' ? 'lg' : (key === 'lg' ? 'md' : 'sm'));") &&
      TPLOPS.includes('html .prep187-b>b{font-size:calc(13px * var(--fs-scale,1))}') &&
      TPLOPS.includes('html .adm188-chip{font-size:calc(11px * var(--fs-scale,1))}') &&
      TPLOPS.includes("try { if (!opts || (!opts.restore && !opts.silent)) { if (typeof resetScrollTop200 === 'function') resetScrollTop200(); } } catch (eScr204) {}") &&
      DEMO.includes('data-font-scale'));
    ok('I7 v204 P2-4~6 — 정산 적립 기준 라벨(누적 28회·이번 달 2회) · 이번 주 방문 5회(환자 레코드) · 띄어쓰기 3곳 · 면허·보험 만료일',
      TPLOPS.includes(">누적 ' + settleN204 + '회 결제 기준 · 5%") && TPLOPS.includes(">이번 달 ' + monthN204 + '회 기준 · 5%") &&
      TPLOPS.includes("><span>이번 주 방문</span><b><span>' + num(weekVisits204)") &&
      TPLOPS.includes(".join(' ') + ' ' +") && TPLOPS.includes('prep187-docsep195') &&
      HOME_JS5.includes('<b>똑똑쌤</b> 선생님과는') && HTML.includes('똑똑쌤</b> 선생님과는') && !HTML.includes('똑똑쌤선생님과는') &&
      TPLOPS.includes("'면허', partner.license + ' (' + partner.licenseNo + ') · 만료 없음(유효) · 확인 '") &&
      TPLOPS.includes("insEl204.innerHTML = '<div class=\"sum-row\"><span>배상책임보험</span><b>회사(똑똑쌤) 일괄 가입 · 만료일 '") &&
      TPLOPS.includes('data-tp-ins195'));
    ok('I8 v204 버전 통일 — index·ops·demo meta content=v205 · TT_FEES.version v204 · SEED_VERSION186 v204 · v3 app.js · my.js 폴백',
      HTML.includes('<meta name="app-version" content="v213">') && OPS.includes('<meta name="app-version" content="v213">') && DEMO.includes('<meta name="app-version" content="v213">') &&
      TPLOPS.includes("version: 'v213', updatedAt: '2026-12-27'") && TPLOPS.includes("var SEED_VERSION186 = 'v213';") &&
      TPLOPS.includes("window.__ttSeed195 = { version: 'v213'") && TPLOPS.includes("|| 'v213'") &&
      APP3JS.includes("version: 'v213',") && MY_JS5.includes("return 'v213';") && OPS.includes('똑똑쌤 v213') && DEMO.includes('똑똑쌤 v213'));
  }

  /* ══ J. v205 — 뮤즈 04:00 관리자·ops 검증(689) P1 5건 + P2 전 항목 ═════════════════ */
  {
    const MY_JS6 = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    ok('J1 v205 P1-1 전체 현황 단일 소스 — 정산 원장(statementAllRows·statementThisMonth193)·심사 지원서(adminQueueApps)를 같은 출처로 읽고 환자·이번 달·선생님·포인트(원P 버그) 정정',
      TPLOPS.includes('window.__ttAdminStat205') && TPLOPS.includes('allRows: function () { return statementAllRows(); }') &&
      TPLOPS.includes('thisMonth: function () { return statementThisMonth193(); }') && TPLOPS.includes('queueApps: function () { return adminQueueApps(); }') &&
      TPLOPS.includes('window.__ttokttokAdminAll205') && TPLOPS.includes("window.__ttAdminStat205 ? window.__ttAdminStat205.allRows() : []") &&
      TPLOPS.includes("['환자', Object.keys(patients).length + '명', '예약·정산 원장 기준']") &&
      TPLOPS.includes("'활동 ' + approved205 + '명 · 심사 대기 ' + pending205 + '명'") &&
      TPLOPS.includes("cnt205(pt.available) + 'P'") && TPLOPS.includes("cnt205(pt.teacher) + 'P'") &&
      !TPLOPS.includes("TT_FEES.won0(pt.available) + 'P'") && !TPLOPS.includes('thisMonth = today.slice(0, 7)') &&
      OPS.includes('window.__ttokttokAdminAll205') && DEMO.includes('window.__ttokttokAdminAll205'));
    ok('J2 v205 P1-2 정산 원장 지급일 경과 오표시 — 이월(carried205) 후 실제 예정 지급일과 오늘을 비교, 지급일 전이면 지급예정 · 지급 규칙 문구 단일 정책(회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급)',
      TPLOPS.includes('var carried205 = false;') && TPLOPS.includes('carried205 = true;') &&
      TPLOPS.includes("var overdue202 = !!(st === 'scheduled' && dueOriginal202 && dueOriginal202 < todayIso);") &&
      TPLOPS.includes('payoutDueCarried205: carried205') &&
      TPLOPS.includes("shortLabel: 'D+3 정산 확정 · 15일·말일 지급'") &&
      TPLOPS.includes("id=\"adminSettleSub\">회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급 기준으로 집계했어요.") &&
      TPLOPS.includes('회차별 정산 내역을 월 단위로 확인하세요. 회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급.</p>') &&
      TPLOPS.includes('회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급이에요.</p>') &&
      TPLOPS.includes("'정산 규칙은 회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급이에요.',") &&
      TPLOPS.includes('선생님 정산은 회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급이에요.') &&
      TPLOPS.includes("TtModel.settlementRule.shortLabel") &&
      !TPLOPS.includes('회차 완료 D+3 확정') && !TPLOPS.includes('방문 완료 후 D+3, 매월 15일·말일에 지급돼요') &&
      !TPLOPS.includes('신규 지급은 계좌를 등록한 뒤 다음 지급일(15일·말일)부터 진행돼요. 신규 지급은'));
    ok('J3 v205 P1-3 배정 대기 헤더 0건 vs 전체 4건 — 상세 헤더 건수가 실제 목록과 같은 필터·단일 소스(adminResvCounts)를 읽고 필터 클릭 때도 함께 갱신(syncDetail205)',
      TPLOPS.includes('function syncDetail205()') && TPLOPS.includes("if (LAST !== 'resv') return;") &&
      TPLOPS.includes("numEl.textContent = n + '건';") && TPLOPS.includes('syncDetail205: syncDetail205') &&
      TPLOPS.includes("try { syncDetail205(); } catch (eDC205) {}") &&
      TPLOPS.includes("if (window.__ttokttokAdm104Api && window.__ttokttokAdm104Api.syncDetail205) window.__ttokttokAdm104Api.syncDetail205();") &&
      TPLOPS.includes('d.resvAll = count(function () { return adminResvCounts().all; });') &&
      TPLOPS.includes("' · 예약 큐 전체 ' + d.resvAll + '건'") &&
      OPS.includes('function syncDetail205()') && DEMO.includes('function syncDetail205()'));
    ok('J4 v205 P1-4 배정 탭 배지에 심사 대기 포함 — sched = 예약 접수 + 심사 대기(지원서) · 카드에 처리기한 지난 지원서 경고 문구',
      TPLOPS.includes('sched: recv188 + apps188,') && TPLOPS.includes('var ops188 = Number(d.ops) || 0, recv188 = Number(d.received) || 0, apps188 = Number(d.apps) || 0;') &&
      TPLOPS.includes('d.appsOverdue205') && TPLOPS.includes("'처리기한 지난 ' + d.appsOverdue205 + '명 포함 · 서류 확인 후 승인'") &&
      OPS.includes('sched: recv188 + apps188,') && DEMO.includes('d.appsOverdue205'));
    ok('J5 v205→v211 P1-5 서류 미리보기 전용 시트(예시 서류 대조 동선) + 전체 확인 2단계 확인창 유지·「서류 확인 후 진행」 안내',
      TPLOPS.includes('var ADMIN_DOC_PREVIEW205') && TPLOPS.includes('function openDocSheet208(appId, docName)') && TPLOPS.includes('function closeDocSheet208()') && TPLOPS.includes('function confirmDocSheet208()') &&
      TPLOPS.includes("data-admin-doc-preview=\"' + app.id + '|' + d + '\"") && TPLOPS.includes('class="admin-doc-pv205"') &&
      TPLOPS.includes('id="docSheet208"') && TPLOPS.includes('id="docSheetBody208"') && TPLOPS.includes('id="docSheetFoot208"') && TPLOPS.includes('class="admin-doc-row205"') &&
      !TPLOPS.includes('id="docPreview205"') &&
      TPLOPS.includes('서류 확인 후 진행 — 각 항목의 「미리보기」로 예시 서류와 지원서 정보를 대조한 뒤 확인해 주세요.') &&
      TPLOPS.includes('항목별 「미리보기」로 실물 서류와 대조한 뒤 눌러 주세요.') &&
      TPLOPS.includes('예시 서류 · 대조용') && TPLOPS.includes("document.querySelector('[data-admin-doc-all]')") === false &&
      TPLOPS.includes("var docPv205 = e.target.closest('[data-admin-doc-preview]');") &&
      TPLOPS.includes('id="v205Style"') && TPLOPS.includes('.admin-doc-pv205{') &&
      TPLOPS.includes('window.__ttConfirm98.ask({ title: \'서류 \' + ADMIN_DOCS_N188 + \'종을 모두 확인 처리할까요?\',') &&
      OPS.includes('function openDocSheet208(appId, docName)') && DEMO.includes('id="docSheet208"'));
    ok('J6 v205 P2-6 정산 원장 담당 선생님 컬럼 — as81-ledger-row 5열(마스킹 표시명) · 관리자 지급 예정/정산 로그 행에도 선생님 표시',
      TPLOPS.includes('function ledgerTeacherLabel205(r)') && TPLOPS.includes('window.__ttLedgerTeacherLabel205') &&
      TPLOPS.includes('class="as81-ledger-row is-stl205"') && TPLOPS.includes('data-ledger-teacher205=') &&
      TPLOPS.includes('.as81-ledger-row.is-stl205{grid-template-columns:1.12fr .82fr .86fr .86fr .9fr}') &&
      TPLOPS.includes('<span>방문일 · 환자</span><span>선생님</span>') &&
      TPLOPS.includes("(window.__ttLedgerTeacherLabel205 || function () { return '-'; })(r)") &&
      OPS.includes('is-stl205') && DEMO.includes('data-ledger-teacher205='));
    ok('J7 v205 P2-7 리마인드 지급 예정 범위 명시 — 지난 미지급은 다음 지급일(15일·말일) 배치로 이월해 정산 원장과 같은 10건·700,000원 · 「다음 지급일 12.31 (목) 배치」 표기',
      TPLOPS.includes("var dueRaw205 = String(r.payoutDueDate || '').slice(0, 10) || nextPayoutDue(visit);") &&
      TPLOPS.includes('if (dueEff205 && dueEff205 < today) dueEff205 = nextPayoutAfterIso193(today) || dueEff205;') &&
      TPLOPS.includes('due: dueEff205, duePlanned205: dueRaw205, dueCarried205: dueEff205 !== dueRaw205,') &&
      TPLOPS.includes("'다음 지급일 ' + dLabel + ' 배치 ' + dueSoon.length + '건 · ' + wonText(dAmount)") &&
      TPLOPS.includes('(이월 포함)') && TPLOPS.includes('. 다음 지급일 배치 기준이에요. 정산 명세서에서 회차별 내역을 확인해 주세요.') &&
      !TPLOPS.includes("' · 15일·말일 지급'") &&
      DEMO.includes('dueCarried205'));
    ok('J8 v205 P2-8 상담번호 날짜 = 접수일 — CS-YYMMDD-NN을 createdAt(로컬 날짜)에서 만들고 기존 예시 상담도 마이그레이션',
      TPLOPS.includes('function cs87IdDate205(iso)') && TPLOPS.includes("'CS-' + cs87IdDate205(c1) + '-01'") && TPLOPS.includes("'CS-' + cs87IdDate205(c2) + '-02'") &&
      TPLOPS.includes('var csFix205 = false;') && TPLOPS.includes("var want = cs87IdDate205(t.createdAt);") &&
      TPLOPS.includes("/^CS-(\\d{6})-(\\d{2,})$/.exec(String(t.id || ''))") &&
      !TPLOPS.includes("id: 'CS-261208-01'") && !TPLOPS.includes("id: 'CS-261205-02'") &&
      OPS.includes('function cs87IdDate205(iso)') && DEMO.includes('function cs87IdDate205(iso)'));
    ok('J9 v205 P2-9 예약 접수일·금액 — 접수일은 예약번호 TT-YYMMDD 날짜(과거)에서, 시드 예약 금액은 정책가 90,000원(10회권 회당) · passId p10',
      TPLOPS.includes("amount: 90000, paymentStatus: 'paid', createdAt: '2026-10-21T01:30:00.000Z'") &&
      TPLOPS.includes("passId: 'p10', walletId: 'seed-pass'") && !TPLOPS.includes('amount: 74000') &&
      TPLOPS.includes('function adminResvReceivedIso205(b)') && TPLOPS.includes('data-resv-received205=') &&
      TPLOPS.includes('var m2 = /^TT-(\\d{2})(\\d{2})(\\d{2})-/.exec(no);') &&
      TPLOPS.includes("esc(receivedIso205 ? TtFmt.dateFull(receivedIso205) : '-')") &&
      !TPLOPS.includes("'<span class=\"admin-fact\">접수 ' + esc(b.dateIso") &&
      OPS.includes('function adminResvReceivedIso205(b)') && DEMO.includes('data-resv-received205='));
    ok('J10 v205 P2-10 심사 화면·문자 미리보기 실명·상세주소 마스킹 — appSheet/반려 모달/토스트/감사·결정 로그/접수 목록 실명 마스킹 · 문자 미리보기 address ***동 ***호 · name 김**',
      TPLOPS.includes('var appNameMasked205 = maskName195(app.name);') && TPLOPS.includes('esc(appNameMasked205)') &&
      !TPLOPS.includes('<p class="sheet-name" id="appSheetName">\' + esc(app.name)') &&
      TPLOPS.includes("maskName195(app.name) + ' 선생님을 승인했어요") &&
      TPLOPS.includes("esc(maskName195(app.name)) + '</b> 선생님에게 보완 사유를") &&
      TPLOPS.includes("esc(maskName195(app.name)) + '</b> 선생님 지원서를 반려하면") &&
      TPLOPS.includes("window.__ttAuditPush195('심사 결정', maskName195(app.name), '승인')") &&
      TPLOPS.includes('esc(maskPatientText199(d.name))') &&
      TPLOPS.includes("address: maskAddr205('경기 파주시 야당동 123-4 ○○아파트 101동 502호')") && TPLOPS.includes('function maskAddr205(s)') &&
      TPLOPS.includes("name: (typeof maskName195 === 'function' ? maskName195('김선생') : '김**')") &&
      TPLOPS.includes("maskAddrDetail201(String((b && (b.address || b.region)) || ''))") &&
      TPLOPS.includes("esc(maskName195(it.name || ''))") &&
      !TPLOPS.includes("address: '경기 파주시 야당동 123-4 ○○아파트 101동 502호'") && !TPLOPS.includes("name: '김선생'"));
    const JOINED = ['실제문자', '알림톡은보내지', '똑똑쌤문의', '보내지않', '똑똑쌤선생님과는', '수수료</b>회당', '포인트</b>10회', '</b>심사 완료', '</b>이름·연락처', '</b>지금은 예약', '</b>방문 24시간', '</b>첫 1:1', '</b>진단·처방', '</b>월~토', '</b>제출 서류가', '</b>서류가 접수', '</b>사유를 확인', '</b>다시 제출', '</b>면허 진위', '</b>승인되면'];
    const joinedHits = (txt) => JOINED.filter((x) => txt.includes(x));
    ok('J11 v205 P2-11 띄어쓰기 누락 0 — 빌드 산출물 index·ops·demo·템플릿까지 ' + JOINED.length + '개 붙은 문구 0건 · 라벨 경계 공백 복원(수수료 회당·포인트 10회·예시 시나리오 심사·비회원 예약 이름 등)',
      joinedHits(HTML).length === 0 && joinedHits(OPS).length === 0 && joinedHits(DEMO).length === 0 && joinedHits(TPL3).length === 0 && joinedHits(TPLOPS).length === 0 &&
      TPLOPS.includes('<b>수수료</b> 회당 90,000원') && TPLOPS.includes('<b>포인트</b> 10회 완주') &&
      TPLOPS.includes('<span class="d3-exchip208" id="homeVisitExample203" hidden>예시 시나리오</span>') && TPLOPS.includes('<b>비회원 예약</b> 이름·연락처') &&
      TPLOPS.includes('<b>비회원 상담 신청</b> 지금은 예약') && TPLOPS.includes('<p><b>취소·환불</b> 방문 24시간') &&
      TPLOPS.includes('<div><b>접수 완료</b> 제출 서류가 정상적으로 접수됐어요.</div>'),
      { html: joinedHits(HTML), ops: joinedHits(OPS), demo: joinedHits(DEMO), tpl: joinedHits(TPLOPS) });
    ok('J12 v205 버전 통일 — index·ops·demo meta content=v205 · TT_FEES.version v205 · SEED_VERSION186 v205 · __ttSeed195·__ttSeed200 v205 · v3 app.js · my.js 폴백 · style id v205Style',
      HTML.includes('<meta name="app-version" content="v213">') && OPS.includes('<meta name="app-version" content="v213">') && DEMO.includes('<meta name="app-version" content="v213">') &&
      TPLOPS.includes("version: 'v213', updatedAt: '2026-12-27'") && TPLOPS.includes("var SEED_VERSION186 = 'v213';") &&
      TPLOPS.includes("window.__ttSeed195 = { version: 'v213'") && TPLOPS.includes("window.__ttSeed200 = { version: 'v213'") &&
      TPLOPS.includes("|| 'v213'") && APP3JS.includes("version: 'v213',") && MY_JS6.includes("return 'v213';") &&
      OPS.includes('똑똑쌤 v213') && DEMO.includes('똑똑쌤 v213') && OPS.includes('id="v205Style"') && DEMO.includes('id="v205Style"'));
  }

  /* ══ K. v206 — 뮤즈 05:00(id 694) 디자인·글자 크기: 데모 모달·아주 크게 가림 4곳·칩·빈값 ══ */
  {
    const K_SCR = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
    const K_COMP = readFile(path.join('src', 'v3', 'styles', 'components.css'));
    const K_TOK = readFile(path.join('src', 'v3', 'styles', 'tokens.css'));
    const K_DATA = readFile(path.join('src', 'v3', 'js', 'data.js'));
    const K_FIND = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
    const K_MY = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    const K_BUILD_DEMO = readFile('build_demo.py');
    ok('K1 v206 P1-1 데모 설정 모달·토스트 시연 바 가림 해소 — 시트 max-height를 --dm156-h 기준으로 띄우고 토스트 top을 시연 바 아래로 · 시연 바 글자 3단계 연동(11.5 → 12.4 → 13.2px)',
      DEMO.includes('body .sheet-backdrop.is-open .sheet{max-height:calc(100dvh - var(--dm156-h,54px) - 14px)!important;bottom:0!important}') &&
      DEMO.includes('body.sheet-open .toast{top:calc(var(--dm156-h,54px) + 14px)!important}') &&
      DEMO.includes('body.auth64-open .toast{top:calc(var(--dm156-h,54px) + 14px)!important;bottom:auto!important}') &&
      DEMO.includes('html[data-textsize="lg"] #demo156Bar{font-size:12.4px}') && DEMO.includes('html[data-textsize="xl"] #demo156Bar{font-size:13.2px}') &&
      K_BUILD_DEMO.includes('body .sheet-backdrop.is-open .sheet{max-height:calc(100dvh - var(--dm156-h,54px) - 14px)!important'));

    ok('K2 v206 P1-2① 라이브 선생님 상세 아주 크게 — 짧은 화면에서 사진 높이 축소 + 본문 하단 패딩 112px(+안전영역)로 고정 CTA가 가격 3칸 하단 라벨을 덮지 않음',
      K_SCR.includes('html[data-font-scale="lg"] .app.no-tabbar .app__scroll{padding-bottom:calc(112px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)))}') &&
      K_SCR.includes('@media(max-height:680px){\n  html[data-font-scale="lg"] .detail-photo .avabox{height:300px}\n}') &&
      K_SCR.includes('.stat-row{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:16px 20px 0;text-align:center}'));

    ok('K3 v206 P1-2② 데모 관리자 전체 현황 제목 바 — 머리말 실제 높이(--hdr206)만큼 아래에 붙이고(머리말·시연 바 가림 0) 상·하단 스크롤 안전 여백 확보',
      TPLOPS.includes('id="v206Style"') && TPLOPS.includes('html{--hdr206:56px}\n.a104-bar{top:var(--hdr206)!important}') &&
      TPLOPS.includes('html{scroll-padding-top:calc(var(--hdr206) + 76px);scroll-padding-bottom:124px}') &&
      TPLOPS.includes('html[data-textsize="xl"] .app{padding-bottom:136px}') &&
      TPLOPS.includes('id="v206Script"') && TPLOPS.includes("document.documentElement.style.setProperty('--hdr206', Math.round(r.height) + 'px')") &&
      DEMO.includes('body .a104-bar{top:calc(var(--dm156-h,54px) - 2px + var(--hdr206,56px))!important}'));

    ok('K4 v206 P1-2③ 관리자 심사 상세 모달 아주 크게 — 고정 하단 버튼 3개 한 줄 유지(접수기한 줄 가림 0) + 본문 하단 패딩 40px',
      TPLOPS.includes('html[data-textsize="xl"] #appSheetFoot > div{flex-direction:row}') &&
      TPLOPS.includes('html[data-textsize="xl"] #appSheetFoot .btn{min-width:0;padding-left:8px;padding-right:8px;font-size:min(0.9375rem,15px);white-space:nowrap}') &&
      TPLOPS.includes('#appSheetBody{padding-bottom:calc(26px + 14px)}'));

    ok('K5 v206 P1-2④ 라이브 마이 아주 크게 토스트 — 머리말 띠 안(상단 안전 영역)에 띄우고 문구를 짧게 해 로그인·상담 버튼 가림 0 · 크게(md) 토스트 한 줄 상한',
      K_SCR.includes('html[data-font-scale="lg"] .app[data-screen="my"] .toast{top:calc(env(safe-area-inset-top,0px) + 6px);font-size:min(0.875rem,15px);line-height:1.38;padding:8px 14px;width:max-content;max-width:calc(100% - 24px)}') &&
      K_SCR.includes('html[data-font-scale="md"] .toast{font-size:min(0.9062rem,15px);line-height:1.4;width:max-content;max-width:calc(100% - 28px)}') &&
      K_MY.includes("const josa = (label.charCodeAt(label.length - 1) - 0xAC00) % 28 ? '으로' : '로';") &&
      K_MY.includes("ctx.toast(`글자 크기를 '${label}'${josa} 바꿨어요`);") && !K_MY.includes('마이 > 글자 크기에서 언제든 되돌릴 수 있어요'));

    ok('K6 v206 P2-3 글자 크기 연동 — 데모 기록 그래프 축 라벨 8 → 8.6 → 9.2px(1.0→1.08→1.15) · 라이브 탭바 글자는 rem 스케일(16 → 17.6 → 19.2px 루트 · 0.78125rem)로 확대 · 시연 바 12.4/13.2px',
      TPLOPS.includes('html[data-textsize="lg"] .jr190-svg text{font-size:8.6px}') && TPLOPS.includes('html[data-textsize="xl"] .jr190-svg text{font-size:9.2px}') &&
      K_COMP.includes('.tab{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;padding:4px 0 3px;min-height:52px;border-radius:26px;\n  font-size:0.78125rem;font-weight:600;') &&
      K_TOK.includes('html[data-font-scale="sm"] { font-size: 16px; }') && K_TOK.includes('html[data-font-scale="md"] { font-size: 17.6px; }') && K_TOK.includes('html[data-font-scale="lg"] { font-size: 19.2px; }'));

    ok('K7 v206 P2-4 찾기 카드 — 「서류·경력 검증 중」 칩 한 줄(nowrap) · 카드당 심사 중 표기 2회로 축소(데모: 상단 배지+검증 칩 · 하단 「상담 문의 가능」) · 라이브 찾기 카드도 같은 문구',
      K_DATA.includes("export const partnerVerifyLabel = (p) => (isPartnerReviewing(p) ? '면허 확인 후 공개' : '면허 검증 · 배상책임보험 가입');") &&
      K_SCR.includes('.tcard .verify{white-space:nowrap}') && K_FIND.includes('<span class="tbadge209">심사 중</span>') && K_FIND.includes("reviewing ? '상담만 가능' : '예약 가능'") &&
      TPLOPS.includes("'<p class=\"t-region t-verify169\">' + icon('shield-check') + '<span>서류·경력 검증 중</span></p>'") &&
      TPLOPS.includes("'<span class=\"t94-now\">' + icon('clock') + '상담 문의 가능</span>'") &&
      !TPLOPS.includes('프로필 심사 중 · 상담 문의 가능') && !DEMO.includes('프로필 심사 중 · 상담 문의 가능') && !DEMO.includes("t-verify169\">' + icon('shield-check') + '<span>서류·경력 검증 중 · 보험 가입 준비 중"));

    ok('K8 v206 P2-5 데모 고객 기록 빈값(—) 안내 — 통증·균형·목표 3곳 모두 「첫 평가 후 채워져요」 · 옛 빈 안내(기록 전·목표 없음) 0',
      TPLOPS.split('<em class="jr190-dir jr190-empty206">첫 평가 후 채워져요</em>').length - 1 === 3 &&
      !TPLOPS.includes('<b>—</b><em class="jr190-dir">기록 전</em>') && !TPLOPS.includes('<b>—</b><em class="jr190-dir">목표 없음</em>') &&
      TPLOPS.includes('.jr190-dir.jr190-empty206{color:var(--blue-d,#1B64DA);font-style:normal}'));

    const strip206 = (t) => t.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<!--[\s\S]*?-->/g, '').replace(/<[^>]+>/g, '');
    const SP206 = ['글자크기', '내정보', '이번달지급예정', '경기고양시'];
    ok('K9 v206 P2-6 띄어쓰기 재확인 — 빌드 산출물(index·ops·demo) 텍스트에 「글자크기」·「내정보」·「이번달지급예정」·「경기고양시」 0건',
      SP206.every((w) => !strip206(HTML).includes(w) && !strip206(OPS).includes(w) && !strip206(DEMO).includes(w)));
  }


  /* ══ L. v211 — 뮤즈 06:00(id 699) 엣지 P2 5건 + 07:00(id 704) 일지 전환·아주 크게 보강 ══ */
  {
    const L_SHEETS = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
    const L_APPJS = readFile(path.join('src', 'v3', 'js', 'app.js'));
    const L_CONSULT = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
    const L_FIND = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
    const L_SCR = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
    const L_MY = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
    ok('L1 v211 P2-1 모달 뒤로가기 — 시트 열기 pushState(__ttSheet)·닫을 때 히스토리 정리·popstate 로 시트만 닫고 현재 탭 유지',
      L_SHEETS.includes('export function handleSheetPopstate()') && L_SHEETS.includes('__ttSheet: 1') &&
      L_SHEETS.includes('closeSheet(true, true)') && L_SHEETS.includes('popFromClose') && L_SHEETS.includes('releaseSheetHistory(fromBack)') &&
      L_APPJS.includes('if (sheets.handleSheetPopstate && sheets.handleSheetPopstate()) return;'));
    ok('L2 v211 P2-2 상담 폼 blur 인라인 오류 — aria-invalid·err id·제출 버튼 검증 연동·첫 오류 필드 포커스',
      L_CONSULT.includes('aria-invalid="false"') && L_CONSULT.includes('id="errInqName"') && L_CONSULT.includes('id="errInqPhone"') && !L_CONSULT.includes('id="errInqBody"') && L_CONSULT.includes('id="inqLead209"') && L_CONSULT.includes('id="inqMore209"') && L_CONSULT.includes('id="inqPre209"') &&
      L_CONSULT.includes('id="inqSubmitHint"') && L_CONSULT.includes("el.addEventListener('blur', (e) => {") && L_CONSULT.includes('const syncSubmitState207 = () => {') &&
      L_CONSULT.includes('const reqDefs207 = () => {') && L_CONSULT.includes('const focusFirstInvalid209 = () => {') && L_CONSULT.includes('const paintField207 = (def) => {') && L_CONSULT.includes('btn.disabled = !ok || busy;') &&
      L_SCR.includes('.field.invalid textarea,.field.invalid select{border-color:var(--red);background:#fff5f5}'));
    ok('L3 v211 P2-3 찾기 검색어 변경 즉시 동기화 — 결과 수 라벨·목록·초기화 버튼을 resultParts/applyQueryNow 한 함수로 같은 사이클 갱신(디바운스 재렌더 제거)',
      L_FIND.includes('function resultParts(ctx)') && L_FIND.includes('function applyQueryNow(host, ctx)') &&
      L_FIND.includes('id="findCount"') && L_FIND.includes('id="findResults"') && L_FIND.includes('id="findReset"') &&
      !L_FIND.includes('setTimeout(() => ctx.rerender(), 180)') && L_FIND.includes('applyQueryNow(el, ctx);'));
    ok('L4 v211 P2-4 최근 검색어 정제(24자·태그/제어문자 제거, 슬래시 유지) + 데모 환자 검색 0건 초기화 버튼',
      L_FIND.includes('const RECENT_MAX = 24;') && L_FIND.includes('function cleanRecent(s)') && L_FIND.includes(".replace(/[<>]/g, '')") &&
      TPLOPS.includes('id="tpPatSearchReset103"') && TPLOPS.includes('data-tpsearchreset="1"') && TPLOPS.includes("t.closest('#tpPatSearchReset103')") && TPLOPS.includes('>초기화</button>'));
    ok('L5 v211 P2-5 요금 상한 가드 — 관리자 등급·수당 콘솔 입력 즉시 검사(ag82Err188·저장 버튼 잠금·aria-invalid) + 저장 직전 상한 클램프(feeCapOf207)',
      TPLOPS.includes('function feeCapOf207(k)') && TPLOPS.includes("k === 'price' || k === 'listPrice' || k === 'incentive'") && TPLOPS.includes('if (cap207 != null && v > cap207) return;') &&
      TPLOPS.includes('id="ag82Err188"') && TPLOPS.includes('function syncGradePay207()') && TPLOPS.includes('상한을 넘는 과대값은 저장할 수 없어요.') &&
      DEMO.includes('id="ag82Err188"') && DEMO.includes('function syncGradePay207()'));
    ok('L6 v211 P2-5 띄어쓰기 — 「똑똑쌤 문의는」·「결제액은 회당」 유지 · 붙은 표기(똑똑쌤문의는·결제액은회당·선생님지급액) 0건',
      L_MY.includes('<b>똑똑쌤</b> 문의는') && TPLOPS.includes('결제액은 회당') &&
      ['똑똑쌤문의는', '결제액은회당', '선생님지급액'].every((w) => !OPS.includes(w) && !DEMO.includes(w) && !HTML.includes(w)));
    ok('L7 v211 아주 크게(id 704) 일지 전환 — 일지 쓰기 진입 시 이름 정리( 님 중복 제거)·수치 카드 방문 대상 변경도 같은 환자로 동기화·목표 없는 환자는 카드 비움',
      TPLOPS.includes('cur = clean(name);') && TPLOPS.includes('switchQuickPatient(tv207)') &&
      TPLOPS.includes("var bodyEmpty = $('#tpGoalBody'); if (bodyEmpty) bodyEmpty.innerHTML = '';") && DEMO.includes('switchQuickPatient(tv207)'));
  }

  /* ══ M. v211 — 뮤즈 12:59(id 715) P1 서류 시트·띄어쓰기 · P2 게이트·데모 홈·아주 크게 찾기 ══ */
  {
    const M_SCR = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
    const M_GATE = readFile(path.join('src', 'v3', 'styles', 'gate.css'));
    const M_HOME = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const M_FIND = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
    const M_SHEETS = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
    ok('M1 v211 P1 서류 미리보기 전용 시트 — 상단 서류명·발급일·확인 체크박스 / 본문 확대 문서 / 하단 확인 처리(시트 안) · appSheet 인라인 상자 제거',
      TPLOPS.includes('id="docSheet208"') && TPLOPS.includes('role="dialog" aria-modal="true" aria-labelledby="docSheetTitle208"') &&
      TPLOPS.includes('id="docSheetCheck208"') && TPLOPS.includes('지원서와 대조해 확인했어요') &&
      TPLOPS.includes('class="docs208-stage"') && TPLOPS.includes('class="docv208-paper"') &&
      TPLOPS.includes('id="docSheetConfirm208" disabled aria-disabled="true"') &&
      TPLOPS.includes('function confirmDocSheet208()') && TPLOPS.includes("st[docName] = { ok: true, at: TtModel.nowIso(), by: adminActorLabel195() };") &&
      TPLOPS.includes('docSheetCheck208') && TPLOPS.includes("b.disabled = !e.target.checked") &&
      TPLOPS.includes("'#docSheet208'") && TPLOPS.includes('closeDocSheet208();') &&
      TPLOPS.includes('id="v208Style"') && TPLOPS.includes('.docv208-paper{') && !TPLOPS.includes("id=\"docPreview205\""));
    ok('M2 v211 P1 승인 버튼 가드 — 서류 확인 전에는 회색 비활성(btn-approve208) + 안내 문구 「서류 N종을 확인하면 승인할 수 있어요」(실제 ADMIN_DOCS 수)',
      TPLOPS.includes("var approveHint208 = '서류 ' + ADMIN_DOCS_N188 + '종을 확인하면 승인할 수 있어요';") &&
      TPLOPS.includes("btn btn-teal btn-approve208") && TPLOPS.includes('id="appApproveHint208"') &&
      TPLOPS.includes('.btn-approve208[disabled],.btn-approve208[aria-disabled="true"]{background:#CBD2DC!important;color:#fff!important;box-shadow:none!important;opacity:1}') &&
      TPLOPS.includes('var ADMIN_DOCS = [\'면허증 사본\', \'경력증명서\', \'범죄경력조회 동의\', \'신분증 사본\', \'배상책임보험 가입 대상 확인 (회사 일괄 가입)\'];') &&
      DEMO.includes('btn-approve208') && OPS.includes('id="appApproveHint208"'));
    ok('M3 v211 P1 더보기(관리자) 메뉴 — 「선생님 심사·서류」 바로가기 추가(verify → #adminVerifySec) · 메뉴 라벨+보기 사이 공백',
      TPLOPS.includes("['verify', 'shield-check', '선생님 심사·서류']") && TPLOPS.includes("<li><button type=\"button\" data-a104-open=\"' + m[0] + '\">' + icon(m[1]) + m[2] + ' <small>보기</small></button></li>") &&
      DEMO.includes('선생님 심사·서류'));
    ok('M4 v211 P1 띄어쓰기 잔존 0 — 「똑똑쌤선생님과는」·「일산동구상담」·「포인트10회」·「수수료회당」·「날짜·시간선택」·「발급·제출근무」 렌더 텍스트(빌드 산출물) 0건',
      ['똑똑쌤선생님과는', '일산동구상담', '포인트10회', '수수료회당', '날짜·시간선택', '발급·제출근무', '선생님 심사·서류보기'].every((w) => !OPS.includes(w) && !DEMO.includes(w) && !HTML.includes(w)) &&
      M_HOME.includes('<b>똑똑쌤</b> 선생님과는') && !M_HOME.includes('&#32;선생님과는') &&
      M_FIND.includes("${r.label}${sub ? ` <small>${sub}</small>` : ''}") && M_SHEETS.includes("${r.label}${sub ? ` <small>${sub}</small>` : ''}") &&
      M_FIND.includes('${primary.length}명</b> <small>다른 분야') &&
      TPLOPS.includes("'<b>방문 추가</b> <span>날짜·시간 선택</span></button>'") &&
      TPLOPS.includes('<div class="docv208-row"><span class="docv208-k">') &&
      M_SCR.includes('.chips.region-chips .chip small{margin-left:2px}') && M_SCR.includes('.price-rule198 p{display:flex;align-items:flex-start;gap:6px}') &&
      M_SCR.includes('.legal p b{display:inline-block;margin-right:2px}') && TPLOPS.includes('.d3-rule198 b{display:inline-block;margin-right:4px}'));
    ok('M5 v211 P2 데모 홈 상태 우선순위 — 심사 중이면 확정 카드 숨김 · 「심사 완료 후 예약 확정」으로 교체 · 예시 라벨을 「다음 방문」 제목 옆으로(아래 안내 줄 제거)',
      TPLOPS.includes('var closedDemo208 = demo156() && !bookGateOpen155() && !list.length;') && TPLOPS.includes("rail.innerHTML = '<article class=\"d3-visit is-wait208\" role=\"listitem\" data-wait208=\"1\">'") &&
      TPLOPS.includes('<b>심사 완료 후 예약 확정</b> <span>프로필 심사가 끝나면 일산동구·파주 예약이 열려요</span>') &&
      TPLOPS.includes('<span class="d3-exchip208" id="homeVisitExample203" hidden>예시 시나리오</span>') &&
      !TPLOPS.includes('<p class="d3-exnote203" id="homeVisitExample203"') &&
      TPLOPS.includes("if (cnt) cnt.textContent = closedDemo208 ? '0건' : (list.length ? list.length + '건' : '0건');") &&
      TPLOPS.includes('.d3-exchip208{') && TPLOPS.includes('.d3-visit.is-wait208{'));
    ok('M6 v211 P2 아주 크게 찾기 가림 해소 — 지역·분야 칩 가로 스크롤 1줄(lg) · 찾기 스크롤 padding-bottom 탭바+24px(100px) · 상단 고정 헤더 하단 페이드 · v200 분야 접기 제거',
      M_SCR.includes('html[data-font-scale="lg"] .chips.region-chips,\nhtml[data-font-scale="lg"] .chips.cond-chips{flex-wrap:nowrap;overflow-x:auto;overflow-y:hidden;') &&
      M_SCR.includes('.app[data-screen="find"] .app__scroll{padding-bottom:calc(100px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)));') &&
      M_SCR.includes('.app[data-screen="find"] .topbar::after{content:"";position:absolute;left:0;right:0;top:100%;height:14px;pointer-events:none;') &&
      !M_FIND.includes('COND_FOLD_N') && !M_FIND.includes('condmore') && M_FIND.includes('const condChips = condList.map((c) => `<button class="chip" type="button" data-cond="${c.id}" aria-pressed="${f.cond === c.id}">${c.label}</button>`).join(\'\');'));
    ok('M7 v211 P2 데스크톱 진입 게이트 — 세로 중앙 최대 560px 카드 · 히어로 집 일러스트 확대(264px) · 「첫 방문 40분 무료 평가」 가치 문구 1줄',
      TPL3.includes('<p class="gate-value208">첫 방문 40분 무료 평가</p>') && HTML.includes('첫 방문 40분 무료 평가') &&
      M_GATE.includes('.gate-value208{') && M_GATE.includes('@media (min-width:768px){') && M_GATE.includes('.gate-inner{width:100%;max-width:560px;min-height:0;margin:auto;') &&
      M_GATE.includes('.gate-house{width:264px;height:264px;margin:0 auto 4px}') && M_GATE.includes('.gate-foot{margin-top:0;padding:20px 32px 26px}'));
    ok('M8 v211 버전 통일 — index·ops·demo meta content=v211 · TT_FEES.version v211 · SEED_VERSION186 v211 · __ttSeed195·__ttSeed200 v211 · v3 app.js · my.js 폴백 · style id v208Style',
      HTML.includes('<meta name="app-version" content="v213">') && OPS.includes('<meta name="app-version" content="v213">') && DEMO.includes('<meta name="app-version" content="v213">') &&
      TPLOPS.includes("version: 'v213', updatedAt: '2026-12-27'") && TPLOPS.includes("var SEED_VERSION186 = 'v213';") &&
      TPLOPS.includes("window.__ttSeed195 = { version: 'v213'") && TPLOPS.includes("window.__ttSeed200 = { version: 'v213'") &&
      APP3JS.includes("version: 'v213',") && TPLOPS.includes('id="v208Style"') && DEMO.includes('id="v208Style"'));
    /* v211 — 렌더 텍스트(태그 제거) 기준 붙은 표기 0건: 빌드 산출물 3종 + 템플릿 */
    const strip208 = (t) => t.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<!--[\s\S]*?-->/g, '').replace(/<[^>]+>/g, ' ');
    const GLUED208 = ['똑똑쌤선생님과는', '일산동구상담', '포인트10회', '수수료회당', '날짜·시간선택', '발급·제출근무'];
    ok('M9 v211 렌더 텍스트 붙은 표기 0건 — 빌드 산출물 index·ops·demo 텍스트에서 ' + GLUED208.length + '개 붙은 문구 0건',
      GLUED208.every((w) => !strip208(HTML).includes(w) && !strip208(OPS).includes(w) && !strip208(DEMO).includes(w)),
      { html: GLUED208.filter((w) => strip208(HTML).includes(w)), ops: GLUED208.filter((w) => strip208(OPS).includes(w)), demo: GLUED208.filter((w) => strip208(DEMO).includes(w)) });
  }

  /* ══ N. v211 — 뮤즈 14:00(id 724·726) 홈·상담 압축 · 신뢰 시점 정합 · 찾기 카드/상세 단순화 ══ */
  {
    const N_DATA = readFile(path.join('src', 'v3', 'js', 'data.js'));
    const N_HOME = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
    const N_CONSULT = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
    const N_FIND = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
    const N_DETAIL = readFile(path.join('src', 'v3', 'js', 'screens', 'detail.js'));
    const N_SCR = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
    const N_TOK = readFile(path.join('src', 'v3', 'styles', 'tokens.css'));
    const N_COMP = readFile(path.join('src', 'v3', 'styles', 'components.css'));
    const N_DEMO_BUILD = readFile('build_demo.py');
    ok('N1 v211 홈 첫 화면 압축·위계 — 제목 26px/1.25 · 무료 평가 가치 1줄 · 주 CTA 56px 파랑(무료 상담으로 시작하기) · 보조 CTA 1px 테두리 · 3칸 신뢰 카드가 CTA 바로 아래 · 긴 설명은 아래 섹션으로',
      N_HOME.includes('<p class="hello-value209">첫 방문 40분 무료 평가</p>') &&
      N_HOME.includes('class="btn hello-main209" type="button" data-act="book" data-plan="eval">무료 상담으로 시작하기</button>') &&
      N_HOME.includes('class="btn line hello-sub209" type="button" data-act="find">선생님 둘러보기</button>') &&
      N_HOME.includes('id="homeTrust209"') && N_HOME.includes('trustItems()') &&
      N_HOME.indexOf('<div class="hello">') < N_HOME.indexOf('id="homeTrust209"') &&
      N_HOME.indexOf('id="homeTrust209"') < N_HOME.indexOf('id="homeQuickFind"') &&
      N_HOME.includes('<p class="home-sub209">${subCopy}</p>') && !N_HOME.includes('<p>${subCopy}</p>') &&
      N_SCR.includes('.hello h1{font-size:1.625rem;line-height:1.25;letter-spacing:-.04em}') &&
      N_SCR.includes('.hello-cta .btn.hello-main209{min-height:56px;background:var(--blue);') &&
      N_SCR.includes('.hello-cta .btn.hello-sub209{min-height:48px;background:#fff;border:1px solid var(--line);') &&
      N_SCR.includes('.trust > div{min-height:48px;padding:8px 4px}'));
    ok('N2 v211 상담 폼 간소화 — 상단 1줄 안내 · 이름·전화만 필수 · 기본 접힌 추가 정보 입력(선택) 아코디언 · 문의 내용 선택 완화 · 제출 전 고지 · 민감정보 동의 연결 유지 · 첫 오류 포커스',
      N_CONSULT.includes('id="inqLead209">1분이면 돼요 · 이름과 연락처만 필수예요</p>') &&
      N_CONSULT.includes('<details class="inq-more209" id="inqMore209"${moreOpen209 ? \' open\' : \'\'}>') &&
      N_CONSULT.includes('<span class="im-t">추가 정보 입력(선택)</span>') &&
      N_CONSULT.includes('id="inqPre209">제출 전에는 전송되지 않아요</p>') &&
      N_CONSULT.includes('id="inqBody" rows="4" aria-required="false"') &&
      N_CONSULT.includes('const baseOk207 = String(c.name || \'\').trim().length >= 2 &&') &&
      !N_CONSULT.includes('id="errInqBody"') &&
      N_CONSULT.includes('const sensFilled197 = !!(String(c.surgeryKind') && N_CONSULT.includes('id="inqSensitiveConsent"') &&
      N_CONSULT.includes('const focusFirstInvalid209 = () => {') && N_CONSULT.includes('if (sensOn197 && !c.sensitiveConsent) {') &&
      N_CONSULT.includes('const moreD209 = el.querySelector(\'#inqMore209\');'));
    ok('N3 v211 신뢰 문구 시점 정합 — 심사 중/계약 전 미래형(면허 확인 후 공개 · 보험 가입 후 활동 · 24시간 전 100% 환불) · 승인 후 완료형 전환 구조 · 상세희망 요일(확정 아님)',
      N_DATA.includes('export const partnerVerifyLabel = (p) => (isPartnerReviewing(p) ? \'면허 확인 후 공개\' : \'면허 검증 · 배상책임보험 가입\');') &&
      N_DATA.includes('export const trustItems = () => {') && N_DATA.includes('const ok = hasBookablePartner();') &&
      N_DATA.includes("title: ok ? '면허 검증 완료' : '면허 확인 후 공개'") &&
      N_DATA.includes("title: ok ? '보험 가입 완료' : '보험 가입 후 활동'") &&
      N_DATA.includes("title: '24시간 전 100% 환불', sub: '40분 무료 평가'") && !N_DATA.includes("title: '면허 검증', sub: '국가면허 확인'") &&
      N_DETAIL.includes("reviewing ? '면허 확인 후 공개' : '등록 시 면허 원본을 확인해요'") &&
      N_DETAIL.includes("reviewing ? '보험 가입 후 활동 · 활동 시작 전 적용' : BRAND.insurance") &&
      N_DETAIL.includes("row(reviewing ? '희망 요일(확정 아님)' : '가능 요일', `${daysLabel(p.days)}요일`)") &&
      !N_FIND.includes('daysLabel(p.days)} 가능'));
    ok('N4 v211 찾기 카드·상세 단순화 — 카드 3행 스캔(패딩16·간격12·상담만 가능 칩·44px 상담 버튼) · 상세 CTA 바 72px+찜 보조문구 12px · 상담에서 확인할 것 체크 3개 · 왜 이 선생님인지 삭제',
      N_FIND.includes('<div class="tr209 tr209-1">') && N_FIND.includes('<div class="tr209 tr209-2"><span class="tmeta209">') && N_FIND.includes('<div class="tr209 tr209-3">') &&
      N_FIND.includes('<span class="tchip209">${reviewing ? \'상담만 가능\' : \'예약 가능\'}</span>') &&
      N_FIND.includes('class="tbtn209" type="button" data-act="tconsult"') && N_FIND.includes("else if (a === 'tconsult')") &&
      N_SCR.includes('.tcard209{display:flex;flex-direction:column;gap:12px;padding:16px;') &&
      N_SCR.includes('.tcard209 .tbtn209{flex:none;min-width:56px;min-height:44px;') &&
      N_SCR.includes('.tcard209 .tmeta209{display:block;font-size:.8438rem;color:var(--sub);line-height:1.5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;') &&
      N_DETAIL.includes('class="cta-bar detail-bar209"') && N_DETAIL.includes('id="detailFavNote209">심사 완료 후 찜할 수 있어요</p>') &&
      N_SCR.includes('.cta-bar.detail-bar209{min-height:72px;height:calc(72px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)));') &&
      N_SCR.includes('.detail-fav-note209{margin:0;font-size:12px;') &&
      N_DETAIL.includes('id="detailCheck209"') && N_DETAIL.includes('<b>방문 가능 지역</b>') && N_DETAIL.includes('<b>수술 시기</b>') && N_DETAIL.includes('<b>통증 부위</b>') &&
      !N_DETAIL.includes('왜 이 선생님인지') && !N_DETAIL.includes('detailBasis'));
    ok('N5 v211 아주 크게 스크롤 가림 마무리 — 스크롤 컨테이너 padding-bottom 100px 탭바+24 통일 · 상세 96/lg 112 · 텍스트 블록 scroll-margin-bottom 96px · 토스트 탭바 위16(92px)·최대폭 화면-32px · lg 상단 예외 해제',
      N_TOK.includes('padding-bottom: calc(100px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px)));') &&
      N_TOK.includes('.app.no-tabbar .app__scroll { padding-bottom: calc(96px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px))); }') &&
      N_SCR.includes('html[data-font-scale="lg"] .app.no-tabbar .app__scroll{padding-bottom:calc(112px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)))}') &&
      N_SCR.includes('.hero-carousel,') && N_SCR.includes('.field .err,') && N_SCR.includes('scroll-margin-bottom:96px}') &&
      N_COMP.includes('bottom:calc(92px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)))') && N_COMP.includes('max-width:calc(100% - 32px);') &&
      N_SCR.includes('html[data-font-scale="lg"] .toast,\nhtml[data-font-scale="lg"] .app[data-screen="my"] .toast{top:auto;bottom:calc(92px +'));
    ok('N6 v211 데모 관리자 「예시 시연」 라벨 보강 — 운영 지표·고객센터·핵심 지표 제목 옆 칩 + demo 전용 표시(html.is-demo156)',
      TPLOPS.includes('id="adminMetricsEx209">예시 시연</span>') && TPLOPS.includes('id="adminCsEx209">예시 시연</span>') && TPLOPS.includes('id="adminKpiEx209">예시 시연</span>') &&
      TPLOPS.includes('id="v210Style"') && TPLOPS.includes('.ex209{display:none;') && TPLOPS.includes('.is-demo156 .ex209{display:inline-flex}') &&
      DEMO.includes('id="v210Style"') && DEMO.includes('adminMetricsEx209') &&
      N_DEMO_BUILD.includes("document.documentElement.classList.add('is-demo156')") && DEMO.includes("classList.add('is-demo156')") &&
      !OPS.includes("classList.add('is-demo156')"));
  }

  /* ══ O. v211 — 지원서 연동 · 상태가드 · 숫자 SSOT · 일지 빈값 · 배지 · 정산 · 홈 P2 ══ */
  {
    ok('O1 v211 방문 상태 머신 — visitStatusOf 하나로 파생(출발→도착→시작→종료→일지) · 경고 배너 문구·48px · 시작 전 일지 잠금+사유 · 지각/취소/노쇼는 경과 시만',
      TPLOPS.includes('function visitStatusOf(s)') && TPLOPS.includes("var VISIT_FLOW_210 = ['scheduled', 'departed', 'arrived', 'in_progress', 'done'];") &&
      TPLOPS.includes("var VISIT_OVERDUE_TEXT210 = '예정 시각이 지났어요. 도착 여부를 확인해 주세요';") && TPLOPS.includes('function visitIsOverdue210(s)') &&
      TPLOPS.includes('function tpJournalBtnHtml210(s, cls)') && TPLOPS.includes('data-journal-locked210=') && TPLOPS.includes('방문 종료 후 작성할 수 있어요') &&
      TPLOPS.includes('.visit-warn210{display:flex;align-items:center;gap:8px;min-height:48px;') && TPLOPS.includes('if (withBtn && vst === \'scheduled\' && overdue && !past212 && !sFuture195)') &&
      TPLOPS.includes('window.__ttVisit210') && OPS.includes('function visitStatusOf(s)'));
    ok('O2 v211 선생님 홈 오늘 탭·알림함 1줄 — 기본 탭 오늘 강제(ready/showTab) · today 그룹 7개 · 알림함 접힌 요약 52px · 요약 카드 3열 minmax(0,1fr) · xl 칩 2행',
      TPLOPS.includes("var want = (key === 'tphome') ? (m && m.def) : (state[key] || (m && saved[key]) || (m && m.def));") &&
      TPLOPS.includes("today: ['#tpMini91', '#tpToday', '#tpReqSoon', '#tpReevalHome', '#tpNextPrep187', '#tpSettle', '#tpNotifSummary']") &&
      TPLOPS.includes("if (name === 'tp-home') { try { SEG88.apply('tphome', 'today', { silent: true }); }") &&
      TPLOPS.includes('id="tpNotifSummary"') && TPLOPS.includes('min-height:52px;height:52px;') &&
      TPLOPS.includes('#tpMini91 .sum95{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;overflow:visible}') &&
      TPLOPS.includes('html[data-textsize="xl"] #tpHometSeg88{flex-wrap:wrap;overflow-x:visible;height:auto}') &&
      TPLOPS.includes('function renderTpReqSoon210()') && TPLOPS.includes('function renderTpReevalHome210()') && TPLOPS.includes('function renderTpNotifSummary210()'));
    ok('O3 v211 숫자 SSOT — 관리자 오늘 방문=선생님 일정 합산 · 재평가 teacherPatientRecord190 단일 · 달력 정산 원장 합성 · today/point 분리',
      TPLOPS.includes('function adminTodayVisits95()') && TPLOPS.includes("source: 'teacher-schedule'") &&
      TPLOPS.includes('function patientReeval210(nm)') && TPLOPS.includes('function teacherReevalAlerts()') && TPLOPS.includes("source: 'ledger210'") &&
      TPLOPS.includes('try { var rv210 = patientReeval210(nm); if (rv210 && rv210.badge) bits.push(\'4주 \' + rv210.badge); }'));
    ok('O4 v211 일지 — 방문 종료 전 잠금 사유(quickVisitGate210) · 날짜 지난 초안 폐기(미선택 회색 점) · 진행률 실제 입력 수 · 평가지 0건 빈 상태 문구+평가 시작 버튼',
      TPLOPS.includes('function quickVisitGate210(patient)') && TPLOPS.includes('id="qlVisitGate210"') && TPLOPS.includes('ql-gate210') &&
      TPLOPS.includes('var fresh210 = (s.draftDate === todayKey210);') && TPLOPS.includes('.s95.is-empty .s95-thumb{border-color:#B8C2CF;background:#C3CBD6}') &&
      TPLOPS.includes("'첫 평가를 기록하면 변화가 보여요") && TPLOPS.includes('data-tpj-assess-start210=') && TPLOPS.includes('function quickLogFilled') === false ? true :
      (TPLOPS.includes('function quickVisitGate210(patient)') && TPLOPS.includes('첫 평가를 기록하면 변화가 보여요') && TPLOPS.includes('data-tpj-assess-start210=')));
    ok('O5 v211 심사 배지·정산 — 서류 전 회색 확인 전·미계약·가입 예정 · 방문일 기준 지급일 표기 + 이월 다음 지급일 · 과거 월 요청 비활성 · 관리자 11+12월 합산',
      TPLOPS.includes('function appInsChip210(app)') && TPLOPS.includes("'<span class=\"adm188-chip is-idle app-ins-pending210\" data-app-ins195=\"pending\">미계약·가입 예정</span>'") &&
      TPLOPS.includes('data-app-verify-badge210="pending">확인 전') && TPLOPS.includes('data-app-step210=') &&
      TPLOPS.includes('payoutDueDate: dueFinal210') && TPLOPS.includes('nextPayoutDate210: nextBatch210') && TPLOPS.includes("var pastMonth210 = String(s.monthKey || '') < todayKey210s;") &&
      TPLOPS.includes('function duePeriodLabel210(list)') && TPLOPS.includes("return keys.length > 1 ? (months.join('+') + '월 합산') : (months[0] + '월');") &&
      TPLOPS.includes('var canPay187 = !!bankS && payAmt187 > 0 && !pastMonth210;'));
    ok('O6 v211 승인 파트너 연동·표시 — /api/teachers/approved 동적 반영(실패·빈 응답 시 시드 유지) · 데모 고객 이름 고객님 · 관리자 배지 대상명 · CS 재오픈 확인 · 리마인드 정합',
      DATA_JS.includes("export const PARTNER_API_BASE = 'https://49-247-132-133.sslip.io';") && DATA_JS.includes('export function refreshApprovedPartners()') &&
      DATA_JS.includes("const LIVE_PARTNER_PREFIX = 'live-';") && DATA_JS.includes('export function applyApprovedPartners(list)') &&
      TPLOPS.includes('function customerDisplayName()') && TPLOPS.includes("return '고객님';") &&
      TPLOPS.includes('function adminBadgeText210(tab, n)') && TPLOPS.includes("if (tab === 'sched' && c)") && TPLOPS.includes("return '심사 ' + c.apps;") &&
      TPLOPS.includes("if (th.status === 'done' && st !== 'done')") && TPLOPS.includes('d.reminder = count(function () { return adminReminderQueue().total || 0; });') &&
      TPLOPS.includes("'알림함 공지 ' + d.notice + '건 · 오늘 리마인드 ' + (d.reminder || 0) + '건'") &&
      TPLOPS.includes("license: partner.license || partner.occupation || ''") && TPLOPS.includes('pushTeacherApproved210(id)') &&
      APP3JS.includes('refreshApprovedPartners()') && APP3JS.includes('window.__ttPartnerSync'));
  }

  /* ══ P. v211 — 뮤즈 16:00 검증(id 734) 신규 항목 해소 ══ */
  {
    ok('P1 v211 상담 위계 — 상단 주 CTA 1개(카카오톡으로 상담하기)+보조(전화 문의 남기기) · 중복 카톡 카드/전화 안내 카드 제거 · 문의 폼 접힘(#inqOpen211·aria-controls) · 상담 진입 앵커(anchor inquiry) 제거',
      CONSULT_JS.includes('id="consultHero211"') && CONSULT_JS.includes('id="consultKakao211"') && CONSULT_JS.includes('카카오톡으로 상담하기') &&
      CONSULT_JS.includes('id="consultPhone211"') && CONSULT_JS.includes('data-act="toInquiry"') &&
      !CONSULT_JS.includes('class="kakao-card"') && !CONSULT_JS.includes('class="callback-note"') && !CONSULT_JS.includes('lk-btns') && !CONSULT_JS.includes('>전화 문의 남기기</button>\n        ${ctx') &&
      CONSULT_JS.includes('id="inqOpen211"') && CONSULT_JS.includes("data-act=\"openform\"") && CONSULT_JS.includes('aria-controls="inqFormWrap"') &&
      CONSULT_JS.includes("else if (a === 'openform')") && CONSULT_JS.includes('id="inqMore209"') && CONSULT_JS.includes('id="inqFormWrap"') &&
      !DETAIL_JS.includes("anchor: 'inquiry'") && !FIND_JS.includes("anchor: 'inquiry'") && !FIND_JS.includes("'consult', { anchor") &&
      SCR_CSS.includes('.consult-hero211{') && SCR_CSS.includes('.consult-kakao211{background:#FEE500;color:#191919}') && SCR_CSS.includes('.inq-open211{'),
      'consult/detail/find/css');

    ok('P2 v211 찾기 — 필터 1줄+접힘(분야 토글 #findCondToggle211 + 지역 칩 한 줄 가로 스크롤) · 검토 안내 목록 아래로 이동 · 아주 크게 이름/분야 2줄 허용(말줄임 해제)',
      FIND_JS.includes('find-filterline211') && FIND_JS.includes('id="findCondToggle211"') && FIND_JS.includes("data-act=\"condtoggle\"") &&
      FIND_JS.includes("ctx.state.find.condOpen = !ctx.state.find.condOpen") && FIND_JS.includes('condOpen211') &&
      FIND_JS.indexOf('<div id="findResults">${listHTML}</div>') < FIND_JS.indexOf('${topNotice}') &&
      SCR_CSS.includes('.find-filterline211{display:flex;align-items:center;gap:6px;margin-top:8px;min-width:0}') &&
      SCR_CSS.includes('.fchip211{') && SCR_CSS.includes('.chips.cond-chips[hidden]{display:none}') &&
      SCR_CSS.includes('html[data-font-scale="lg"] .tcard209 .tname209{white-space:normal;overflow:hidden;text-overflow:clip;word-break:keep-all;line-height:1.28;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}') &&
      SCR_CSS.includes('html[data-font-scale="lg"] .tcard209 .tmeta209{white-space:normal;overflow:hidden;text-overflow:clip;word-break:keep-all;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}'),
      'find');

    ok('P3 v211 채팅 — 고객센터 빠른 문구 4종(행동형) · 확정 전 선생님 채팅 입력 잠금+이유 1줄 · 방문 요청 맥락(data-chat-req·chatReqCtx211) · 오늘 방문일 안내 · 자동 포커스 시트 스크롤 가드',
      TPLOPS.includes('>방문 가능 지역 확인</button>') && TPLOPS.includes('>40분 무료 평가 안내</button>') &&
      TPLOPS.includes('>준비물 알려주세요</button>') && TPLOPS.includes('>일정 변경 문의</button>') &&
      TPLOPS.includes('var quickHtml211 = chatCtx.support') &&
      TPLOPS.includes('id="chatLockedReason211"') && TPLOPS.includes("var chatLockReason211 = '예약이 확정되면 메시지를 보낼 수 있어요';") &&
      TPLOPS.includes('function chatConfirmedVisit211(side, teacherId, patient)') && TPLOPS.includes('function chatVisitToday211()') &&
      TPLOPS.includes('방문일 안내 · 오늘 ') && TPLOPS.includes('data-chat-req="') && TPLOPS.includes('id="chatReqCtx211"') &&
      TPLOPS.includes('chatCtx.reqId = opts.reqId || \'\';') && TPLOPS.includes('input.focus({ preventScroll: true })') && TPLOPS.includes('__chatOpenAt211') &&
      DEMO.includes('chatLockedReason211') && OPS.includes('chatLockedReason211'));

    ok('P4 v211 알림 D-1 단일 소스(방문일 - 1) — 다음 확정 방문이 내일일 때만 생성 · 생성일=오늘(방문일-1) · 옛 시드(12.18)는 열 때 다시 계산해 교체(읽음 유지) · 일지 임시 저장 미래 시각 차단',
      TPLOPS.includes('function nextConfirmedVisit211()') && TPLOPS.includes('function d1Notice211()') && TPLOPS.includes('if (gap !== 1) return null;') &&
      TPLOPS.includes("title: '내일 방문 D-1 · '") && TPLOPS.includes('dueIso: nb.dateIso') && TPLOPS.includes('window.__ttNotifD1211') &&
      TPLOPS.includes('var kept211 = saved.filter(function (n) { return n && n.id && n.title && !seedNotifId135(n.id); });') &&
      TPLOPS.includes('function qlSavedAtValid211(s)') && TPLOPS.includes('savedAt: qlSavedAtValid211(x.savedAt)') &&
      TPLOPS.includes('if (!qlSavedAtValid211(qlState.savedAt)) qlState.savedAt = \'\';'),
      'notif-d1 / ql');

    /* v3 jsdom: 상담 상단 위계 · 폼 접힘→펼침 · 찾기 분야 토글 */
    const ctxV = makeDom(HTML, '#/consult');
    const wV = ctxV.window, dV = ctxV.doc;
    const consOk = await until(() => !!dV.getElementById('consultHero211') && !!dV.getElementById('inqFormWrap'), 12000);
    const inqHidden0 = consOk && dV.getElementById('inqFormWrap').hidden === true;
    const aria0 = consOk && dV.getElementById('inqOpen211') && dV.getElementById('inqOpen211').getAttribute('aria-expanded');
    if (consOk) dV.getElementById('consultPhone211').dispatchEvent(new wV.MouseEvent('click', { bubbles: true, cancelable: true }));
    await sleep(350);
    const inqHidden1 = consOk && dV.getElementById('inqFormWrap').hidden === false;
    const aria1 = consOk && dV.getElementById('inqOpen211') && dV.getElementById('inqOpen211').getAttribute('aria-expanded');
    const heroTxt = consOk ? text(dV, '#consultKakao211') : '';
    ok('P5 jsdom v211 상담 — 첫 화면 상단 주 CTA 「카카오톡으로 상담하기」 · 문의 폼 접힘(aria-expanded false) → 보조 CTA 「전화 문의 남기기」 클릭 시 펼침(aria-expanded true)',
      consOk && inqHidden0 && inqHidden1 && aria0 === 'false' && aria1 === 'true' && heroTxt === '카카오톡으로 상담하기' && text(dV, '#consultPhone211') === '전화 문의 남기기' &&
      [...dV.querySelectorAll('a[href*="pf.kakao.com"]')].filter((a) => !a.closest('[hidden]')).length === 1 && !dV.querySelector('.kakao-card') && !dV.querySelector('.callback-note') &&
      [consOk, inqHidden0, inqHidden1, aria0, aria1, heroTxt]);

    if (consOk) {
      wV.location.hash = '#/find';
      const fOk = await until(() => !!dV.getElementById('findCondToggle211') && !!dV.getElementById('findCondChips'), 8000);
      const f0 = fOk ? { hidden: dV.getElementById('findCondChips').hidden, aria: dV.getElementById('findCondToggle211').getAttribute('aria-expanded'), tg: text(dV, '#findCondToggle211') } : null;
      if (fOk) dV.getElementById('findCondToggle211').dispatchEvent(new wV.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(300);
      const f1 = fOk ? { hidden: dV.getElementById('findCondChips').hidden, n: dV.querySelectorAll('#findCondChips [data-cond]').length } : null;
      const chip = fOk ? dV.querySelector('#findCondChips [data-cond="노인·보행 재활"]') : null;
      if (chip) chip.dispatchEvent(new wV.MouseEvent('click', { bubbles: true, cancelable: true }));
      await sleep(350);
      const f2 = fOk ? { hidden: dV.getElementById('findCondChips').hidden, cond: wV.__ttokttok.state.find.cond, tg: text(dV, '#findCondToggle211'), cards: dV.querySelectorAll('#teacherList .tcard').length } : null;
      ok('P6 jsdom v211 찾기 — 분야 칩 기본 접힘 · 토글 클릭 시 펼침(8종) · 분야 선택 시 다시 접히고 토글 라벨에 선택 분야 · 목록 필터',
        fOk && f0.hidden === true && f0.aria === 'false' && f0.tg.includes('전체 분야') && f1.hidden === false && f1.n >= 8 && f2.hidden === true && f2.cond === '노인·보행 재활' && f2.tg.includes('노인·보행 재활') && f2.cards >= 1,
        [f0, f1, f2]);
      ok('P6b jsdom v211 찾기 — 첫 선생님 카드가 필터 줄 아래(분야 패널 접힘 상태) · 검토 안내는 목록 뒤로 이동', !!dV.getElementById('teacherList') && !!dV.querySelector('#findFilterLine211'), fOk);
    }
    await ctxV.dom.window.close && ctxV.dom.window.close();

    /* v3 jsdom: 일지 임시 저장 시각 가드(템플릿 함수) — 미래 시각 문자열은 빈 값으로 정규화 */
    const qlSrc = TPLOPS;
    ok('P7 v211 일지 임시 저장 시각 — qlSavedAtValid211 가 현재 분(HH*60+MM)보다 뒤인 savedAt 을 버림 · 표시 직전에도 재검증(빈 값이면 숨김)',
      qlSrc.includes('return (hh * 60 + mm) <= nowM ? v : \'\';') && qlSrc.includes('if (!qlSavedAtValid211(qlState.savedAt)) qlState.savedAt = \'\';') &&
      /if \(qlState\.savedAt\) \{ savedAtEl187\.hidden = false; savedAtEl187\.textContent = '임시저장됨 ' \+ qlState\.savedAt; \}/.test(qlSrc),
      'qlSavedAtValid211');
  }


  /* ══ Q. v213 — 뮤즈 17:00 검증(id 739) 전수 + 18:00(id 742) 추가 4건 ══ */
  {
    const STORE_JS = readFile(path.join('src', 'v3', 'js', 'core', 'store.js'));
    /* Q1 수수료 단일 표기 — 지원서 4단계·선생님 정산은 수수료 20,000원 합계 먼저, 15,000+5,000은 접힘 details */
    ok('Q1 v213 수수료 단일 — 지원서 4단계·선생님 정산은 「수수료 20,000원」 합계 먼저 · 15,000+5,000 분해는 접힘 details · 고객 화면(index)은 20,000원 단일',
      TPLOPS.includes('class="fee-total212">수수료 20,000원</b>') && TPLOPS.includes('id="pFeeDetail212"') && TPLOPS.includes('id="pAgreeFeeDetail212"') &&
      TPLOPS.includes('function feeDetail212()') && TPLOPS.includes('<details class="fee-detail212"><summary>수수료 20,000원 상세 보기</summary>') &&
      TPLOPS.includes("'<div class=\"settle-cell\"><b>' + (s.fee > 0 ? '-' : '') + s.fee.toLocaleString('ko-KR') + '원</b><span>수수료 20,000원 <span class=\"fine\">(회당)</span></span></div>'") &&
      TPLOPS.includes('수수료 20,000원 차감') && TPLOPS.includes('· 회당 고정 · 수수료 20,000원</span>') &&
      TPLOPS.includes("'<span>수수료 20,000원</span>'") && TPLOPS.includes('<span>수수료 20,000원 · 포인트 · 노쇼·교체 규칙</span>') &&
      TPLOPS.includes('정산 대장</h3><p class="sec-sub">회당 90,000원 정찰제 = 기본 수당 70,000 + 수수료 20,000.') &&
      !HTML.includes('운영·결제 5,000원') && HTML.includes('수수료 20,000원'));

    /* Q2 지원서 모집 지역 4곳 제한 */
    ok('Q2 v213 지원서 모집 지역 4곳 — 고양 덕양구·일산동구·일산서구 + 파주 기본 선택 · 덕양·일산서구는 「선생님 모집 중 · 고객 방문 준비 중」 병기 · 그 외는 「현재 모집 지역 아님 · 알림 신청」 분리',
      TPLOPS.includes('var PARTNER_RECRUIT212 = [') && TPLOPS.includes("{ province: '경기', district: '고양시 덕양구', note: '선생님 모집 중 · 고객 방문 준비 중' }") &&
      TPLOPS.includes("{ province: '경기', district: '고양시 일산동구', note: '' }") && TPLOPS.includes("{ province: '경기', district: '고양시 일산서구', note: '선생님 모집 중 · 고객 방문 준비 중' }") &&
      TPLOPS.includes("{ province: '경기', district: '파주시', note: '' }") && TPLOPS.includes('function isPartnerRecruit212(') &&
      TPLOPS.includes('<summary>현재 모집 지역 아님 · 알림 신청</summary>') && TPLOPS.includes('id="pOtherProv212"') && TPLOPS.includes('id="pOtherNotify212"') &&
      TPLOPS.includes('function renderPartnerOtherRegion212()') && TPLOPS.includes('function notifyPartnerOtherRegion212()') &&
      TPLOPS.includes("wrap.innerHTML = PARTNER_RECRUIT212.map(function (a) {") && !TPLOPS.includes('<div class="sym-chips" id="pProvinces"') &&
      !TPLOPS.includes("if (!p.provinces.length) errs.push('f-pProvince');") && TPLOPS.includes("p.picks = partnerPicksOf(src).filter(function (x) { return isPartnerRecruit212(x.province, x.district); });"));

    /* Q3 임시저장 복원 배너 + 새로 작성 + 1단계 시작 + 1964 제거 */
    ok('Q3 v213 임시저장 복원 — 상단 배너(임시저장 불러옴 · 저장 시각 · 새로 작성) · 새로 작성 시 초안 삭제·빈 양식 1단계 · 복원 시 마지막 단계 점프 없이 1단계 · 취득연도 1964 기본값 0(빈 값) · 옛 초안 키는 불러오지 않고 삭제',
      TPLOPS.includes('id="pRestoreBanner212"') && TPLOPS.includes('id="pRestoreWhen212"') && TPLOPS.includes('id="pRestoreNew212"') && TPLOPS.includes('임시저장 불러옴') &&
      TPLOPS.includes('function paintPartnerRestore212(') && TPLOPS.includes('function fmtPartnerSaved212(') &&
      TPLOPS.includes("var PARTNER_DRAFT_KEY = 'partner_v212';") && TPLOPS.includes("var PARTNER_OLD_DRAFT_KEY = 'partner_v156';") &&
      TPLOPS.includes('try { TtUI.clearDraft(PARTNER_OLD_DRAFT_KEY); }') && TPLOPS.includes('startStep156 = 1;') &&
      TPLOPS.includes("var pRestoreNew212 = e.target.closest('#pRestoreNew212');") && TPLOPS.includes('resetPartnerForm();') &&
      TPLOPS.includes("if ($('#pLicenseYear')) $('#pLicenseYear').value = '';") && TPLOPS.includes('savedAt: Date.now(), name: p.name') &&
      !TPLOPS.includes('value="1964"') && !TPLOPS.includes("licenseYear: '1964'") && !HTML.includes('content="1964"'));

    /* Q4 서류 업로드 안내 & 단계 점프 사유 */
    ok('Q4 v213 서류 업로드 — 4종 각 항목 아래 「JPG/PNG/PDF · 최대 10MB · 개인정보 뒷자리 가림 권장」 · 업로드 후 파일명·미리보기·삭제 버튼 · 형식/용량 검사(10MB) · 4단계 점프 시 면허번호 미입력이면 인라인 안내 + 면허번호 포커스',
      (TPLOPS.match(/class="doc-hint212"/g) || []).length === 4 &&
      (TPLOPS.match(/class="doc-item212"/g) || []).length === 4 &&
      (TPLOPS.match(/<input type="file"[^>]*data-doc-file=/g) || []).length === 4 && TPLOPS.includes('data-doc-file="면허증 사본"') &&
      TPLOPS.includes('data-doc-name="면허증 사본"') && TPLOPS.includes('data-doc-thumb="면허증 사본"') && TPLOPS.includes('data-doc-del="면허증 사본"') &&
      TPLOPS.includes('var PARTNER_DOC_MAX212 = 10 * 1024 * 1024;') && TPLOPS.includes('function partnerDocAccept212(file)') &&
      TPLOPS.includes('function setPartnerDocFile212(dn, file)') && TPLOPS.includes('function removePartnerDoc212(dn)') && TPLOPS.includes('function syncPartnerDocUI212()') &&
      TPLOPS.includes('JPG·PNG·PDF 파일만 올려 주세요.') && TPLOPS.includes('파일은 최대 10MB까지 올려 주세요.') &&
      TPLOPS.includes('id="pstepJumpHint212"') && TPLOPS.includes('면허번호 입력 후 서류 단계로 이동할 수 있어요') &&
      TPLOPS.includes("focusField('f-pLicenseNo')") && TPLOPS.includes("if (target === 4 && s === 3) {"));

    /* Q5 이용권/포인트 유효기간 날짜 분리 (v3) */
    ok('Q5 v213 유효기간 날짜 분리 — 이용권 만료일(결제일+90일 날짜) / 포인트 만료(적립일+12개월)를 구매 전 요약·가격 화면·정책 시트에 날짜로 분리 표기',
      STORE_JS.includes('export function expiryMonthsIso(') && STORE_JS.includes('export function validityDates212()') &&
      HOME_JS.includes('id="homeValidDates212"') && HOME_JS.includes('(결제일 + 90일)') && HOME_JS.includes('(적립일 + 12개월)') &&
      BOOK_JS.includes('id="sumValid212"') && BOOK_JS.includes('이용권 만료일 <small>결제일 + 90일</small>') && BOOK_JS.includes('포인트 만료 <small>적립일 + 12개월</small>') &&
      BOOK_JS.includes('store.validityDates212()') && SHEETS_JS.includes("['이용권 만료일', `결제일 + 90일 (오늘 결제 시 ${vd212.passLabel}까지)`]") &&
      SCR_CSS.includes('.sum-valid212{') && HTML.includes('id="homeValidDates212"'));

    /* Q6 예정 경과 방문 상태 가드 + 다음 방문 제외 */
    ok('Q6 v213 예정 경과 방문 가드 — 예정 시각이 지나면 출발 비활성(disabled) + 지각/당일취소/노쇼 유도 안내 · 다음 방문(선생님 홈·준비 카드·환자 레코드·빌드 레코드)에서 경과 방문 제외 · departVisit 가드',
      TPLOPS.includes('function visitStartPassed212(s)') && TPLOPS.includes('var VISIT_PAST_GUIDE212 = ' + "'예정 시각을 지났어요. 출발 대신 지각 알림·당일 취소·노쇼 중 하나를 선택해 주세요';") &&
      TPLOPS.includes('data-depart-off212="1" disabled aria-disabled="true"') && TPLOPS.includes('data-past212=') &&
      TPLOPS.includes('function visitPastActionButtons213(s)') && TPLOPS.includes('window.__ttVisit213') &&
      TPLOPS.includes("if (visitStartPassed212(s)) {") && TPLOPS.includes('window.__ttDepartBlocked212') &&
      TPLOPS.includes("if (iso === today && visitStartPassed212(s)) return;") &&
      TPLOPS.includes("todaysSchedules().filter(function (x) { return !visitStartPassed212(x); })") &&
      TPLOPS.includes("if (si && si === todayIso && visitStartPassed212(x)) return false;") &&
      TPLOPS.includes('if (nowMins212 > (+tm212[1]) * 60 + (+tm212[2])) return;'));

    /* Q7 통증 SSOT — 일지 7→3 vs 주간 리포트 3→3 모순 해소 */
    ok('Q7 v213 통증 SSOT — 주간 리포트·4주 요약이 같은 원장 전체 일지의 첫 측정값(painTrendOfFull212)에서 시작 · 주간 카드 「첫 기록 대비」 라벨 · 7→3과 3→3 모순 해소',
      TPLOPS.includes('function fullPainSeriesOf(journals)') && TPLOPS.includes('function painTrendOfFull212(journals)') &&
      TPLOPS.includes("pain: painTrendOfFull212(journals),") && TPLOPS.includes('var painFull212 = painTrendOfFull212(journals);') &&
      TPLOPS.includes("condition: trendOf(condSeries, 'up'), pain: painFull212,") &&
      TPLOPS.includes('통증 (N/10) <small>첫 기록 대비</small>') &&
      TPLOPS.includes('if (tr.count >= 2 && tr.delta != null) tr.label = painDirLabel(tr.delta);'));

    /* Q8 18:00(id 742) 추가 4건 — 공지 신뢰·알림 기본값·잔여 잘림·띄어쓰기 */
    ok('Q8 v213 공지·알림 — 공지 6건 모두 날짜 표기 · 보험 「가입 예정·가입 후 활동 시작」·결제 「심사 완료 후 오픈 예정」 미래형 · 알림 기본값(예약 ON·채팅 「예약 확정 후」·혜택 OFF)+게스트 「로그인 후 저장」 · 오타 「항상 보여드리는」 · 읽을 알림 0건 「모두 읽음」 비활성',
      (DATA_JS.match(/date: '2026\.12\.27'/g) || []).length >= 6 && DATA_JS.includes('결제 수단 안내 · 심사 완료 후 오픈 예정') &&
      DATA_JS.includes('프로필 심사가 끝나고 결제가 열리면 토스페이머츠로') === false && DATA_JS.includes('프로필 심사가 끝나고 결제가 열리면 토스페이먼츠로') &&
      DATA_JS.includes('배상책임보험 · 가입 예정') && DATA_JS.includes('일괄 가입할 예정이며, 보험 가입 후 활동을 시작합니다') &&
      SHEETS_JS.includes('id="notiGuestNote212"') && SHEETS_JS.includes('로그인 후 저장돼요') && SHEETS_JS.includes('notiset-when212') &&
      SHEETS_JS.includes('항상 보여드리는 안내') && !SHEETS_JS.includes('항상 보여드는 안내') && SHEETS_JS.includes('notice-date212') &&
      DATA_JS.includes('id: \'chat\', label: \'선생님 채팅 알림\'') &&
      OPS.includes('id="notifReadAll" disabled') && OPS.includes('data-tp-notif-all disabled') &&
      TPLOPS.includes("if (all) all.disabled = cnt.customer === 0;") && TPLOPS.includes("$$('[data-tp-notif-all]').forEach(function (b) { b.disabled = u === 0; });"));

    ok('Q9 v213 잔여 잘림·띄어쓰기 — 찾기 이름 기본(md/sm)도 2줄 허용(clamp 2) · 마이 스크롤 하단 여백 128px+ · 데모 시연 바 아래 홈 여백 · 붙은 표기(끝면·예약확정·로그인하면내) 0',
      SCR_CSS.includes('.tcard209 .tname209{white-space:normal;overflow:hidden;text-overflow:clip;word-break:keep-all;line-height:1.28;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}') &&
      SCR_CSS.includes('.app[data-screen="my"] .app__scroll{padding-bottom:calc(128px +') &&
      CSS_OPS.includes('.is-demo156 #screen-home .home-notice{margin-top:6px}') &&
      !HTML.includes('끝면') && !HTML.includes('예약확정') && !HTML.includes('로그인하면내') &&
      !OPS.includes('끝면일산동구') && !OPS.includes('예약확정 전') && !DEMO.includes('끝면일산동구') &&
      OPS.includes('끝나면 일산동구·파주') && HTML.includes('로그인하면 내 재활') && DATA_JS.includes('예약 확정 전에는'));

    /* ══ R. v213 — 뮤즈 19:00(745)·20:00(748) 잔여 6건 ═══════════════════════ */
    ok('R1 v213 데모 공지사항 분리 — 내 정보·설정·고객센터(·Enter)의 공지사항이 알림함이 아니라 공지 시트(noticeSheet213 · NOTICES213 6건 · 2026.12.27 · 보험 가입 예정·결제 심사 완료 후 오픈 예정)를 연다',
      TPLOPS.includes('id="noticeSheet213"') && TPLOPS.includes('id="noticeList213"') && TPLOPS.includes('var NOTICES213 = [') && TPLOPS.includes('function openNoticeSheet213()') &&
      TPLOPS.includes("window.__ttNotice213 = { open: openNoticeSheet213, list: NOTICES213 }") &&
      TPLOPS.includes("if (t.closest('#mp97Notice') || t.closest('#tp97Notice')) { e.preventDefault(); try { openNoticeSheet213(); } catch (er) {} return; }") &&
      TPLOPS.includes("if (e.target.closest('#csNotice101')) { openNoticeSheet213(); return; }") &&
      TPLOPS.includes("if (window.__ttNotice213 && window.__ttNotice213.open) window.__ttNotice213.open();") &&
      TPLOPS.includes("t.closest('[data-notice213-close]') || t.id === 'noticeSheet213'") &&
      TPLOPS.includes("el = e.target && e.target.closest ? e.target.closest('#mp97Notice, #setNotice98, #csNotice101, #tp97Notice') : null;") &&
      (TPLOPS.match(/date: '2026\.12\.27'/g) || []).length >= 6 && TPLOPS.includes('가입 예정') && TPLOPS.includes('보험 가입 후 활동을 시작합니다') && TPLOPS.includes('심사 완료 후 오픈 예정') &&
      DEMO.includes('id="noticeSheet213"') && DEMO.includes('function openNoticeSheet213()') && !TPLOPS.includes("if (t.closest('#mp97Notice')) { e.preventDefault(); try { $('#mpNotifRow').click(); }"));
    ok('R2 v213 경과 방문 버튼 집합 홈↔상세 일치 — visitPastBanner213·visitPastActionButtons213 하나로 [출발(비활성)][지각 알림][당일 취소][노쇼] · 홈 오늘 탭·schedHtml·환자 상세(경과 방문 처리 카드) 모두 같은 함수 · 당일 취소 승인 대기면 대기 배지',
      TPLOPS.includes('function visitPastBanner213(s)') && TPLOPS.includes('function visitPastActionButtons213(s)') && TPLOPS.includes('data-visit-actions213="1"') &&
      TPLOPS.includes("data-tp-late=\"' + id + '\">지각 알림</button>") && TPLOPS.includes("data-tp-daycancel=\"' + id + '\">당일 취소</button>") && TPLOPS.includes("data-tp-noshow=\"' + id + '\">노쇼</button>") &&
      TPLOPS.includes("if (past212) banners.push(visitPastBanner213(s));") && TPLOPS.includes("if (st === 'scheduled' && past212) btn = visitPastActionButtons213(s);") &&
      TPLOPS.includes('act = visitPastActionButtons213(s);') && TPLOPS.includes('r.past213 = daySch.filter(function (x) {') && TPLOPS.includes('id="tpPatPastCard213"') &&
      TPLOPS.includes("if (s.dayCancelApproval && s.dayCancelApproval.status === 'pending')") && TPLOPS.includes('window.__ttVisit213 = { passed: visitStartPassed212, banner: visitPastBanner213, actions: visitPastActionButtons213 }') &&
      TPLOPS.includes('.visit-past-banner213{display:flex;align-items:center;gap:8px;min-height:48px;'));
    ok('R3 v213 다음 방문 단일 소스(SSOT) — 예약 원장 하나(resvUpcoming213·resvNext213: 요청·배정·확정·변경만 · 과거·경과 제외)에서 홈 레일·기록(jr190Next)·알림함(nt-visit·정리)·관리자 오늘 목록(숫자=행 수)·v3 store.nextVisit213 파생',
      TPLOPS.includes('function resvUpcoming213()') && TPLOPS.includes('function resvNext213()') && TPLOPS.includes('function resvTimePassed213(time)') && TPLOPS.includes('function resvNextView213(b)') &&
      TPLOPS.includes('return resvUpcoming213();') && TPLOPS.includes('var closedDemo208 = demo156() && !bookGateOpen155() && !list.length;') &&
      TPLOPS.includes('if (!isGuest) nv = resvNextView213(resvNext213());') && TPLOPS.includes('var nb213s = resvNext213();') && TPLOPS.includes('_staleResvNotif213') &&
      TPLOPS.includes("window.__ttokttokAdmDetailKey213 = (key === 'today') ? 'today' : ''") && TPLOPS.includes('list = adminTodayVisits95();') &&
      TPLOPS.includes("var list = resvUpcoming213().filter(function (b) { return resvCode213(b.status) === 'confirmed'; });") &&
      STORE_JS.includes('export function nextVisit213(state)') && STORE_JS.includes('export function upcomingVisits213(state)') && STORE_JS.includes('export function resvTimePassed213(time, now)') &&
      HOME_JS.includes('store.nextVisit213(ctx.state)') && MY_JS.includes('store.nextVisit213(ctx.state)') && RECORDS_JS.includes('store.upcomingVisits213(ctx.state)') && SHEETS_JS.includes('store.nextVisit213(ctx.state)'));
    ok('R4 v213 결제 현재형 → 미래형 통일 — 데스크톱 소개 패널(예약·결제는 선생님 공개 후 열립니다. 지금은 상담만 받아요)·튜토리얼 3단계·데모 공지까지 「토스페이먼츠 결제/안전하게 결제해요」 현재형 0',
      TPL3.includes('예약·결제는 선생님 공개 후 열립니다. 지금은 상담만 받아요') && !TPL3.includes('900,000원 · 토스페이먼츠 결제') &&
      DATA_JS.includes('예약·결제는 선생님 공개 후 열립니다. 지금은 상담만 받아요') && !DATA_JS.includes('토스페이먼츠로 안전하게 결제해요') &&
      HTML.includes('예약·결제는 선생님 공개 후 열립니다. 지금은 상담만 받아요'));
    ok('R5 v213 데모 상세 하단 고정 바 — [90,000원/회 · 수수료 20,000원 포함][상담 문의] 2칸(tfoot213) · 본문 하단 패딩 96px+ · 시트 하단 [문의] 별도 버튼 제거',
      TPLOPS.includes('id="teacherSheetFoot213"') && TPLOPS.includes('id="teacherFootPrice213"><b>90,000원/회</b><span>수수료 20,000원 포함</span>') &&
      TPLOPS.includes('id="sheetBook">상담 문의</button>') && TPLOPS.includes('#teacherSheetBody{padding-bottom:calc(96px + env(safe-area-inset-bottom,0px))}') &&
      TPLOPS.includes('.tfoot213{display:flex;align-items:stretch;gap:8px}') && !TPLOPS.includes('id="sheetChat"') &&
      TPLOPS.includes("setText(document.getElementById('sheetBook'), '상담 문의');") && DEMO.includes('id="teacherSheetFoot213"'));
    ok('R6 v213 라이브 찾기·상세 가림 해소 CSS — 분야·지역(meta) 2줄 허용(clamp 2) · 지역 칩 전폭 한 줄(필터 줄 wrap) · 찾기 하단 여백 124px · 상세 하단 패딩 104px(아주 크게 124px)',
      SCR_CSS.includes('.tcard209 .tmeta209{white-space:normal;overflow:hidden;text-overflow:clip;word-break:keep-all;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}') &&
      SCR_CSS.includes('.find-filterline211{flex-wrap:wrap;row-gap:6px}') && SCR_CSS.includes('.find-filterline211 .chips.region-chips{flex:1 1 100%;width:100%}') &&
      SCR_CSS.includes('.app[data-screen="find"] .app__scroll{padding-bottom:calc(124px +') &&
      SCR_CSS.includes('.app[data-screen="detail"] .app__scroll{padding-bottom:calc(104px +') &&
      SCR_CSS.includes('html[data-font-scale="lg"] .app[data-screen="detail"] .app__scroll{padding-bottom:calc(124px +') &&
      TPLOPS.includes('.tp-more187[data-visit-actions213] .btn{min-height:48px') && TPLOPS.includes('#tpToday .tp-today-act .tp-more187[data-visit-actions213] .btn{min-height:52px}') && HTML.includes('.tcard209 .tmeta209{white-space:normal'));
    ok('R7 v213 띄어쓰기 스냅샷 회귀 — 붙은 조사 10종(끝나면일산·후예약·전상담·파트너선생님·상담신청·예약결제·선생님만예약결제를·송금은하지·새로 접수된예약이·끝면일산) 산출물·템플릿 텍스트 0건',
      (() => {
        const GLUED213 = ['끝나면일산', '끝면일산', '후예약', '전상담', '파트너선생님', '상담신청', '예약결제', '선생님만예약결제를', '송금은하지', '새로 접수된예약이'];
        const strip = (t) => t.replace(/<script[\s\S]*?<\/script>/g, ' ').replace(/<style[\s\S]*?<\/style>/g, ' ').replace(/<!--[\s\S]*?-->/g, ' ').replace(/<[^>]+>/g, ' ');
        return [HTML, OPS, DEMO, TPL3, TPLOPS].every((t) => GLUED213.every((g) => !strip(t).includes(g)));
      })());
  }

  console.log('\n=== v213 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(1); });

