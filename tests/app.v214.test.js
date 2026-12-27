#!/usr/bin/env node
/*
 * 똑똑쌤 v214 — CI QA 게이트용 검증 (구조 리빌드: 보안·SSOT·상태머신·UX)
 *
 * v214 수용 기준(정적 + jsdom):
 *   A. 버전 v214 · 산출물 3종 메타/템플릿 일치 · 크기 예산(실측+10%)
 *   B. 정책 상수 단일화(POLICY) · 고객 화면 내부 수수료/수당 비노출 · 옛 기준 회귀 0
 *   C. 보안 — 저장형 XSS 이스케이프(consult·my·booking·home·sheets) + CSP meta 3파일
 *   D. Visit 단일 엔티티(SSOT) — TT_VISITS214 · 고객 예약/선생님 일정/알림이 같은 방문 파생
 *   E. 경과 방문 late 복구 전이 — '늦게 출발' 사유 선택 → departed → arrived → done → 일지
 *   F. 숫자 SSOT — 처리할 일 = 대기 큐 합계 · 알림 회차 = 완료 3회 · 통증 추세는 평가 전 비움
 *   G. 예약 상세 라우팅(기록 탭 아님) · 알림 최신순 · 고객 카테고리(예약·기록·혜택·안내)
 *   H. 심사 중 화면 — 죽은 달력 0 · CTA 상담 전환 · 상세 컴팩트 헤더 · 찾기 단순 목록/중첩 버튼 0
 *   I. 접근성 — 주 CTA 대비 토큰(--blue-d) · 44px 타깃 · offscreen 이미지 lazy
 *   J. 관리자 — 배지 숫자만 · 이름 마스킹 정** · 공개 배지 3단계 통과 후만 · 지역 밖 큐 제외
 *
 * 실행: cd tests && node --max-old-space-size=2600 app.v214.test.js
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
const CONSULTJS = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
const MYJS = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
const BOOKINGJS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
const HOMEJS = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
const FINDJS = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
const DETAILJS = readFile(path.join('src', 'v3', 'js', 'screens', 'detail.js'));
const SHEETSJS = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
const SCREENS_CSS = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
const GLOSSARY = readFile('GLOSSARY.md');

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

/* 크기 예산 — v214 실측 + 10% */
const BUDGET = {
  'index.html bytes': { actual: 815034, limit: 896538 },
  'ops.html bytes': { actual: 3349142, limit: 3684057 },
  'demo.html bytes': { actual: 3360994, limit: 3697094 },
  'index.html CSS chars': { actual: 147804, limit: 162585 },
  'ops.html CSS chars': { actual: 1019859, limit: 1121845 },
};

/* 옛 상충 문구 — v185 이후 0건 유지 */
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

function openIndex(hash, seed) {
  const errs = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => errs.push('jsdomError: ' + e.message));
  vc.on('error', (...a) => errs.push('error: ' + a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?intro=0&gate=0' + hash,
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      try {
        if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k]));
        Object.defineProperty(window.navigator, 'clipboard', { value: { writeText: () => Promise.resolve() }, configurable: true });
      } catch (e) {}
      window.fetch = function (url) {
        const u = String(url || '');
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
async function until(fn, ms) {
  const end = Date.now() + (ms || 4000);
  while (Date.now() < end) { try { if (fn()) return true; } catch (e) {} await sleep(30); }
  return false;
}

(async function main() {
  /* ══ A. 버전 마커 · 빌드 산출물 일치 ══════════════════════════════ */
  ok('A1 index.html(v3) — meta app-version v214 · 템플릿 v214 · app.js version v214',
    /<meta name="app-version" content="v214">/.test(HTML) && /<meta name="app-version" content="v214">/.test(TPL3) &&
    /version:\s*'v214'/.test(APP3JS) && /version:\s*'v214'/.test(HTML) && !/content="v213"/.test(HTML),
    [HTML.match(/<meta name="app-version" content="[^"]+">/)]);
  ok('A2 ops.html·demo.html — meta app-version v214 · 템플릿 v214 · 표기 v214',
    /<meta name="app-version" content="v214">/.test(OPS) && /<meta name="app-version" content="v214">/.test(DEMO) &&
    /<meta name="app-version" content="v214">/.test(TPLOPS) && OPS.includes('똑똑쌤 v214') && DEMO.includes('똑똑쌤 v214') &&
    /version:\s*'v214'/.test(TPLOPS) && /updatedAt:\s*'2026-12-27'/.test(TPLOPS) && !/content="v213"/.test(OPS) && !/content="v213"/.test(DEMO));
  ok('A3 빌드 잔여물 0 — index 에 __V3_ 0 · demo 가드 0 · ops/demo 에 __LOGODATA__ 0 · demo 에 demo156Guard',
    !/__V3_/.test(HTML) && HTML.includes('__ttokttok') && !HTML.includes('demo156Guard') &&
    !OPS.includes('__LOGODATA__') && !DEMO.includes('__LOGODATA__') && DEMO.includes('demo156Guard') && !OPS.includes('window.__TT_DEMO156__ = true'));

  const idxBytes = sizeOf('index.html'), opsBytes = sizeOf('ops.html'), demoBytes = sizeOf('demo.html');
  const idxCss = cssLen(HTML), opsCss = cssLen(OPS);
  ok('A4 크기 예산 — index ' + idxBytes + 'B ≤ ' + BUDGET['index.html bytes'].limit + 'B · CSS ' + idxCss + ' ≤ ' + BUDGET['index.html CSS chars'].limit,
    idxBytes <= BUDGET['index.html bytes'].limit && idxCss <= BUDGET['index.html CSS chars'].limit);
  ok('A4 크기 예산 — ops ' + opsBytes + 'B ≤ ' + BUDGET['ops.html bytes'].limit + 'B · CSS ' + opsCss + ' ≤ ' + BUDGET['ops.html CSS chars'].limit,
    opsBytes <= BUDGET['ops.html bytes'].limit && opsCss <= BUDGET['ops.html CSS chars'].limit);
  ok('A4 크기 예산 — demo ' + demoBytes + 'B ≤ ' + BUDGET['demo.html bytes'].limit + 'B', demoBytes <= BUDGET['demo.html bytes'].limit);

  /* ══ B. 정책 상수 · 고객 화면 비노출 ═════════════════════════════≈ */
  ok('B1 정책 상수 POLICY — 90,000 / 900,000 / 45,000 / 40분 / 24시간 / 30% / 12개월 / 90일 한 곳',
    /export const POLICY = \{/.test(DATA3JS) && /price: 90000/.test(DATA3JS) && /pack10: 900000/.test(DATA3JS) &&
    /reward: 45000/.test(DATA3JS) && /evalMin: 40/.test(DATA3JS) && /refundHours: 24/.test(DATA3JS) &&
    /pointUsePct: 30/.test(DATA3JS) && /pointMonths: 12/.test(DATA3JS) && /passDays: 90/.test(DATA3JS));
  ok('B2 확정 정책 숫자 유지 — index 에 90,000원·900,000원·45,000P·24시간 전 100% 환불·40분',
    HTML.includes('90,000') && HTML.includes('900,000') && HTML.includes('45,000P') && HTML.includes('24시간 전까지 100% 환불') && HTML.includes('40분'));
  const HTML_NOCMT = HTML.replace(/\/\*[\s\S]*?\*\//g, '').replace(/<!--[\s\S]*?-->/g, '');
  ok('B3 고객 화면(index.html) 내부 수수료·선생님 수당·채널 ID 비노출',
    !/수수료\s*20,000/.test(HTML_NOCMT) && !/선생님\s*수당/.test(HTML_NOCMT) && !/70,000원/.test(HTML_NOCMT) && !/pf\.kakao\.com\/_RiTxmX[^'\"]/.test(HTML_NOCMT) && !HTML.includes('공식 채널 _RiTxmX') && !/정산\/운영/.test(HTML_NOCMT));
  ok('B4 선생님·관리자 화면(ops/demo)에는 수수료 20,000원·수당 70,000원 유지',
    OPS.includes('수수료 20,000원') && /70,000/.test(OPS) && DEMO.includes('수수료 20,000원'));
  ok('B5 옛 기준 회귀 0 — index·ops·demo', !Object.keys(staleHits(HTML)).length && !Object.keys(staleHits(OPS)).length && !Object.keys(staleHits(DEMO)).length,
    [staleHits(HTML), staleHits(OPS)]);
  ok('B6 심사 중 신뢰 문구 시점 — 데모 공지·자동답변에 "지금은 일산동구·파주에서 바로 예약할 수 있어요" 0 · 미래형/상담 중심',
    !/지금은 일산동구·파주에서 바로 예약할 수 있어요/.test(TPLOPS) && /프로필 심사가 끝나면 일산동구·파주에서 예약이 열려요/.test(TPLOPS));
  ok('B7 고객 홈 이용권/포인트 유효기간 조건형 — 구매 후 90일 · 적립 후 12개월 · 확정 만료일 날짜(YYYY.MM.DD) 0',
    HOMEJS.includes('구매 후 90일') && HOMEJS.includes('적립 후 12개월') && !/homeValidDates212/.test(HOMEJS) && !/validityDates212\(\)/.test(HOMEJS));
  ok('B8 왼쪽 패널 문구 — 상담 중심 미래형(상담 가능한 선생님·집으로 방문해요·무료로 시작하세요 0)',
    !/상담 가능한 선생님/.test(TPL3) && !/집으로 방문해요/.test(TPL3) && !/무료로 시작하세요/.test(TPL3) && /무료 평가 상담만 먼저 받고 있어요/.test(TPL3));

  /* ══ C. 보안 — 이스케이프 + CSP ══════════════════════════════════ */
  ok('C1 consult.js — 이름·연락처·본문 escA() 적용(원문 ${c.name}/${c.phone}/${c.body} 0)',
    CONSULTJS.includes('value="${escA(c.name)}"') && CONSULTJS.includes('value="${escA(c.phone)}"') && CONSULTJS.includes('${escA(c.body)}</textarea>') &&
    !CONSULTJS.includes('value="${c.name}"') && !CONSULTJS.includes('value="${c.phone}"') && !CONSULTJS.includes('>${c.body}</textarea>'));
  ok('C2 my.js·booking.js·home.js·sheets.js — 사용자 입력(r.addr·u.name·b.name·b.addr·b.memo) 이스케이프',
    MYJS.includes('${esc(r.addr)}') && MYJS.includes('${esc(u.name)}') && BOOKINGJS.includes('value="${escA(b.name)}"') &&
    BOOKINGJS.includes('value="${escA(b.addr)}"') && BOOKINGJS.includes('>${escA(b.memo)}</textarea>') && HOMEJS.includes('${esc(r.addr || \'\')}') &&
    SHEETSJS.includes("replace(/\"/g, '&quot;')") && SHEETSJS.includes('${escHtml(pf.addr)}'));
  ok('C3 CSP meta — index.html·ops.html·demo.html 모두 Content-Security-Policy 베이스라인',
    /http-equiv="Content-Security-Policy"/.test(HTML) && /http-equiv="Content-Security-Policy"/.test(OPS) && /http-equiv="Content-Security-Policy"/.test(DEMO) &&
    /script-src 'self' 'unsafe-inline' https:\/\/js\.tosspayments\.com/.test(HTML) && /connect-src 'self' https:\/\/49-247-132-133\.sslip\.io/.test(HTML) &&
    /object-src 'none'/.test(HTML) && !/frame-ancestors/.test(HTML) && !/frame-ancestors/.test(OPS));

  /* ══ D. Visit 단일 엔티티(SSOT) ══════════════════════════════════ */
  ok('D1 TT_VISITS214 단일 시드 — 다음 방문 1건(현수 님·박○○ 선생님·10:30·확정) + 오늘 경과 1건(김○○ 님·14:00)',
    /function seedVisits214\(\)/.test(TPLOPS) && /var TT_VISITS214 = seedVisits214\(\);/.test(TPLOPS) &&
    /id: 'v214-upcoming'[\s\S]{0,120}?time: '10:30'[\s\S]{0,240}?patient: '현수 님'[\s\S]{0,120}?teacher: '박○○ 선생님'[\s\S]{0,260}?status: 'confirmed'/.test(TPLOPS) &&
    /id: 'v214-today'[\s\S]{0,120}?time: '14:00'[\s\S]{0,240}?patient: '김○○ 님'/.test(TPLOPS));
  ok('D2 고객 예약·선생님 일정·알림이 같은 Visit 에서 파생(별도 nextIso 시드 제거)',
    /var vUp214 = visitSsot214\('upcoming'\);/.test(TPLOPS) && /visitSsot214\('today'\), vUp214 = visitSsot214\('upcoming'\)/.test(TPLOPS) &&
    /vUp214\.time, teacher: vUp214\.teacher/.test(TPLOPS) && !/patient: '박○○ 님', region: '경기 파주시 야당동', date: TtModel\.mdSlashOf\(nextIso\(1\)\)/.test(TPLOPS));
  ok('D3 역할 간 교차 검증 창구 — window.__ttVisits214 노출', /window\.__ttVisits214 = \{ all: TT_VISITS214/.test(TPLOPS));

  /* ══ E. 경과 방문 late 복구 전이 ════════════════════════════════ */
  ok('E1 경과 방문 버튼 — disabled 출발 대신 "늦게 출발"(data-tp-latedepart214) + 지각/당일취소/노쇼 분리',
    /data-tp-latedepart214/.test(TPLOPS) && (TPLOPS.match(/data-depart-off212="1" disabled/g) || []).length <= 1 &&
    /function applyLateDepart214\(s, reason\)/.test(TPLOPS) && /late: true, lateReason: rsn/.test(TPLOPS));
  ok('E2 늦게 출발 사유 선택 시트 — lateSheet214 · 사유 4종 · 확인 버튼', /id="lateSheet214"/.test(TPLOPS) && /data-late-reason214="교통 지연"/.test(TPLOPS) && /id="lateConfirm214"/.test(TPLOPS));
  ok('E3 홈·상세 동일 상태 함수 — visitPastActionButtons213 하나를 둘 다 사용', (TPLOPS.match(/visitPastActionButtons213\(/g) || []).length >= 4);
  ok('E4 취소·노쇼와 데이터 분리 — late 는 별도 필드(status 는 canceled/no_show 그대로)', /s\.late = true; s\.lateReason = rsn/.test(TPLOPS) && /statusHistory\.push\(\{ status: s\.status \|\| 'confirmed', from: 'scheduled', to: 'departed'/.test(TPLOPS));

  /* ══ F. 숫자 SSOT ═══════════════════════════════════════════════ */
  ok('F1 관리자 처리할 일 = 실제 대기 큐 합계(심사+예약접수+콜백+상담+후기)', /var total214 = apps214 \+ recv214 \+ cb214 \+ cs214 \+ rv214;/.test(TPLOPS) && /today: ops188,/.test(TPLOPS));
  ok('F2 알림 회복 리포트 회차 = 완료 회차(SEED_P8_USED186)와 같은 출처 — "5회차 회복 리포트" 0', /SEED_P8_USED186 \+ '회차 회복 리포트/.test(TPLOPS) && !/5회차 회복 리포트/.test(TPLOPS));
  ok('F3 기록 통증 추세 — 평가 전(assessCount 0)이면 KPI·추세 모두 "첫 평가 후 채워져요"', /assessOk190 = Number\(rec\.assessCount\) > 0/.test(TPLOPS) && /if \(assessOk190 && pain\.series/.test(TPLOPS));
  ok('F4 정책 상수 사용 — PLANS 가격이 POLICY 참조', /price: POLICY\.price/.test(DATA3JS) && /price: POLICY\.pack10/.test(DATA3JS));

  /* ══ G. 라우팅 · 알림 정렬/카테고리 ══════════════════════════════ */
  ok('G1 예약 다음 카드 클릭 → 예약 상세 시트(openManage·resvDetail214), 기록 탭 아님', /showTab\('booking'\);\s*openManage\(vno214\);/.test(TPLOPS) && /id="resvDetail214"/.test(TPLOPS) && /openSheetEl\('#manageSheet'\);/.test(TPLOPS));
  ok('G2 예약 상세 — 일시·상태·채팅 개방 조건 표시', /예약 확정 — 채팅 열림|예약 확정 후 열려요/.test(TPLOPS) && /<span>예약 상태<\/span>/.test(TPLOPS));
  ok('G3 알림 최신순 정렬 — notifListOf 가 sentAt/createdAt 내림차순', /function notifSort214\(a, b\)/.test(TPLOPS) && /list\.sort\(notifSort214\)/.test(TPLOPS));
  ok('G4 고객 알림 카테고리 — 예약·기록·혜택·안내 (정산/운영 라벨 미사용)', /NOTIF_CUSTOMER_CAT214 = \{ visit: '예약', report: '기록', ops: '혜택·안내' \}/.test(TPLOPS) && /var catLabel = notifCatLabel214\(scope, TtModel\.notificationCategoryOf\(n\)\);/.test(TPLOPS));

  /* ══ H. 심사 중 화면 ════════════════════════════════════════════ */
  ok('H1 bookable=false 죽은 달력 제거 → 상담 전환 화면 1장(달력·시간칩 0)', !/blockedCalHTML/.test(BOOKINGJS) && /consult-turn214/.test(BOOKINGJS) && !/class="time-pick" type="button" disabled/.test(BOOKINGJS));
  ok('H2 딥링크 #/booking (파라미터 없음) → 선생님 목록으로(선생님 A 기본값 제거)', /if \(name === 'booking' && !param\) \{ name = 'find'; param = null; \}/.test(APP3JS) && /rawParts0\[0\] === 'booking' && !rawParts0\[1\]/.test(APP3JS));
  ok('H3 bookOrConsult — 심사 중이면 상담으로 전환(예약 화면 대신)', /state\._consultKeepPlan = true;\s*ctx\.go\('consult'\);/.test(APP3JS));
  ok('H4 홈 첫 뷰포트 — 주 CTA "무료 평가 상담하기" 1개 · 심사 중 안내 1회 · 신뢰 칩 1줄 · 빠른 칩(중복 진입) 제거',
    HOMEJS.includes('무료 평가 상담하기') && HOMEJS.includes('homeReviewNotice214') && HOMEJS.includes('trust-chip214') && !HOMEJS.includes('homeQuickFind'));
  ok('H5 상세 — 컴팩트 헤더(140px대) + 가능/준비 중 1박스 + 심사 중 가격 비노출', /detail-head214/.test(DETAILJS) && /avail-box214/.test(DETAILJS) && /이용 금액은 공개 후 안내/.test(DETAILJS) && !DETAILJS.includes('수수료'));
  ok('H6 찾기 — 8명 미만 단순 목록(필터/정렬/2열 숨김) · article[role=button] 중첩 버튼 제거', /simpleList214/.test(FINDJS) && !/role="button" tabindex="0"/.test(FINDJS) && /tnamebtn214/.test(FINDJS) && /상담으로 안내/.test(FINDJS));
  ok('H7 상담 — 채널 ID(_RiTxmX) 노출 제거 · 영업일 1일 SLA 1줄 · FAQ 접힘', !/공식 채널 \$\{BRAND\.kakaoId\}/.test(CONSULTJS) && CONSULTJS.includes('영업일 1일 이내에 답변드려요') && /faq-all214/.test(CONSULTJS));

  /* ══ I. 접근성 · 성능 · 용어 ═════════════════════════════════════ */
  ok('I1 주 CTA 대비 — .hello-main209 background:var(--blue-d) (#1B64DA · 5.44:1)',
    /\.hello-cta \.btn\.hello-main209\{background:var\(--blue-d\)\}/.test(SCREENS_CSS) && !/\.hello-cta \.btn\.hello-main209\{min-height:56px;background:var\(--blue\)/.test(SCREENS_CSS));
  ok('I2 44px 타깃 보정 CSS — hero-pause·hero-dot·지역칩·게이트 링크', /\.hero-pause\{width:44px;height:44px\}/.test(SCREENS_CSS) && /\.hero-dot\{min-width:44px;height:44px\}/.test(SCREENS_CSS));
  ok('I3 offscreen 이미지 lazy — 홈 캐러셀 2·3번째 슬라이드 loading="lazy" · decoding="async"', /loading="lazy"/.test(HOMEJS) && HOMEJS.includes("decoding=\"async\"${i === 0 ? ' fetchpriority=\"high\"' : ' loading=\"lazy\"'}"));
  ok('I4 용어 통일 사전(GLOSSARY.md 11장) — 이용권·기록·마이·고객·무료 평가 상담 고정', GLOSSARY.includes('## 11. v214 환자 앱') && GLOSSARY.includes('**이용권**') && GLOSSARY.includes('무료 평가 상담'));

  /* ══ J. 관리자 ══════════════════════════════════════════════════ */
  ok('J1 관리자 탭 배지 — 숫자만(문자열 라벨 제거) + pill CSS(nowrap 정렬)', /function adminBadgeText210\(tab, n\) \{[^}]*return String\(Number\(n\) \|\| 0\);/.test(TPLOPS) && /\.a104-nav \.tabbtn \.s88-badge\{[^}]*display:inline-flex[^}]*height:22px/.test(TPLOPS));
  ok('J2 이름 마스킹 — maskTeacherName 첫 글자 + *(정하윤 → 정**)', /return s\.charAt\(0\) \+ masked;/.test(TPLOPS) && !/'O'/.test(TPLOPS.split('function maskTeacherName')[1].split('function ')[0]));
  ok('J3 공개 배지 — publicOnly 는 모든 단계(allVerified) 통과 후에만', /if \(o\.publicOnly && !allVerified\(teacher\)\) return \[\];/.test(TPLOPS));
  ok('J4 지역 밖 지원서는 심사 대기 큐 제외(알림 신청으로 분기)', /return appRegionInfo188\(a\)\.code === 'out';/.test(TPLOPS) && /!outOfRegion214\(a\)/.test(TPLOPS));

  /* ══ L. 뮤즈 22:00 재검증(7건 보강) ══════════════════════════════ */
  ok('L1 관리자 오늘 목록 — 경과·처리 필요 배지(visitOverdueBadge214 · 같은 visitStartPassed212)',
    /function visitOverdueBadge214\(s\)/.test(TPLOPS) && /data-visit-overdue214="1">경과·처리 필요<\/span>/.test(TPLOPS) && /var ovBadge214 = \(todayOnly213 && b\.overdue214\)/.test(TPLOPS));
  ok('L2 오늘 방문 단일 쿼리 visitsToday214 — 선생님 홈 건수·목록과 관리자 오늘 목록·건수가 같은 함수',
    /function visitsToday214\(\)/.test(TPLOPS) && /var list = visitsToday214\(\)\.map/.test(TPLOPS) && /var todayN = visitsToday214\(\)\.length;/.test(TPLOPS) && /var out = visitsToday214\(\)\.map/.test(TPLOPS) && !/var out = adminResvList\(\)\.filter/.test(TPLOPS));
  ok('L3 현재형 지역 문구 0 — v3 data.js·find.js·ops 규칙 시트에 "바로 예약할 수 있어요"·"바로 방문합니다" 없음(미래형/상담 중심)',
    !/일산동구·파주에서 바로 예약할 수 있어요/.test(DATA3JS) && !/지금은 일산동구와 파주에서 바로 예약할 수 있어요/.test(DATA3JS) && !/바로 예약할 수 있어요\. 덕양구/.test(FINDJS) &&
    !/파주시에서 바로 방문합니다/.test(TPLOPS) && /프로필 심사가 끝나면 일산동구·파주에서 예약·방문이 열려요/.test(DATA3JS) && /프로필 심사가 끝나면 예약·방문이 열리고/.test(TPLOPS));
  ok('L4 요금·이용 규칙(고객 시트) — 내부 수수료 20,000원·선생님 지급 70,000원 줄 제거',
    !/에는 선생님 지급 ' \+ w\(c\.basePayout\)/.test(TPLOPS) && !/기본 수당은 등급과 무관하게 회당 70,000원/.test(TPLOPS));
  ok('L5 띄어쓰기 — 홈 CTA 이후 문구 "상담만 받고 있어요" 정상 · v3/레거시에 붙은 "상담만받고" 0',
    !/상담만받고/.test(HTML) && !/상담만받고/.test(OPS) && !/상담만받고/.test(DEMO) && !/바로예약/.test(HTML));
  ok('L6 상담 "추가 정보 입력(선택)" 기본 접힘 — 경로·맥락과 무관하게 c._moreOpen209 없으면 닫힘',
    /const moreOpen209 = c\._moreOpen209 != null \? !!c\._moreOpen209 : false;/.test(CONSULTJS));
  ok('L7 데모 고객 홈 회차권 카드 — 확정 만료일 대신 조건형(구매 후 90일)', /meta\.textContent = \(name0 \|\| '회차권'\) \+ ' · 구매 후 90일'/.test(TPLOPS) && !/exp \? ' · ' \+ exp \+ '까지'/.test(TPLOPS));

  /* ══ K. jsdom 부팅 — index.html v3 ══════════════════════════════ */
  {
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    const homeTxt = text(doc, '#screen');
    ok('K1 index.html 부팅 — 홈 렌더 · 오류 0', !!doc.querySelector('.hello-main209') && !errs.length, errs.slice(0, 2));
    ok('K2 홈 주 CTA "무료 평가 상담하기" · 첫 방문 40분 무료 평가', homeTxt.includes('무료 평가 상담하기') && homeTxt.includes('첫 방문 40분 무료 평가'));
    ok('K3 홈에 내부 수수료·확정 만료일 0 · 조건형 유효기간 표기', !homeTxt.includes('수수료 20,000') && !/2027\.\d/.test(homeTxt) && homeTxt.includes('구매 후 90일') && homeTxt.includes('적립 후 12개월'));
    ok('K4 홈 신뢰 칩 1줄(3칩) · 심사 중 안내 1회 · FAQ/비교표 접힘', doc.querySelectorAll('.trust-chip214').length === 3 && !!doc.getElementById('homeReviewNotice214') && !doc.getElementById('homeFaqMore214').open);
    ok('K5 홈 빠른 찾기 칩(homeQuickFind) 제거 · 심사 중 카드에 가격 0건(상담으로 안내)', !doc.getElementById('homeQuickFind') && doc.querySelectorAll('.ccard .pr214').length > 0 && !/\/회/.test(text(doc, '.hscroll')));
  }
  {
    const { window, doc, errs } = openIndex('#/find');
    await until(() => doc.querySelector('.tcard209'), 3000);
    ok('K6 찾기 — 단순 목록(필터·정렬 버튼 숨김) · 중첩 role=button 0 · 카드 4장',
      !doc.querySelector('[data-act="filter"]') && !doc.querySelector('[data-act="sort"]') && doc.querySelectorAll('[role="button"] button').length === 0 && doc.querySelectorAll('.tcard209').length === 4 && !errs.length, errs.slice(0, 2));
    ok('K7 찾기 심사 중 카드 가격 0건(상담으로 안내) · 상담 버튼 4개', !/90,000원/.test(text(doc, '#teacherList')) && doc.querySelectorAll('.tbtn209').length === 4);
  }
  {
    const { window, doc, errs } = openIndex('#/detail/A');
    await until(() => doc.querySelector('.detail-head214'), 3000);
    const dtxt = text(doc, '#screen');
    ok('K8 상세 — 컴팩트 헤더 + 가능/준비 중 박스 · 자격과 검증(빈 값) 숨김 · 수수료 0', !!doc.querySelector('.detail-head214') && !!doc.getElementById('detailAvailBox214') && !dtxt.includes('자격과 검증') && !dtxt.includes('수수료') && !errs.length, errs.slice(0, 2));
    ok('K9 상세 — 예약·결제는 준비 중으로 표기(심사 중 현재형 0)', dtxt.includes('예약·결제 — 프로필 심사 완료 후 열려요'));
  }
  {
    const { window, doc } = openIndex('#/booking/A');
    await until(() => doc.getElementById('bookingBlocked'), 3000);
    ok('K10 #/booking/A(심사 중) — 상담 전환 화면 1장 · 달력/시간칩 0 · 선생님 A 이름 0',
      !!doc.getElementById('bookingBlocked') && !doc.querySelector('#bookMcal') && doc.querySelectorAll('.time-pick').length === 0 && !text(doc, '#screen').includes('파트너 선생님 A'));
  }
  {
    const { window, doc } = openIndex('#/booking');
    await until(() => doc.querySelector('.screen'), 3000);
    ok('K11 #/booking (파라미터 없음) — 선생님 찾기로 이동 · 예약하기/선생님 A 맥락 0', window.location.hash === '#/find' && !text(doc, '#screen').includes('예약하기') && !text(doc, '#screen').includes('상담 문의하기'));
  }
  {
    const { window, doc } = openIndex('#/consult');
    await until(() => doc.getElementById('consultSla214'), 3000);
    const ctxt = text(doc, '#screen');
    ok('K12 상담 — 채널 ID 0 · SLA 1줄 · FAQ 접힘(details)', !ctxt.includes('_RiTxmX') && ctxt.includes('영업일 1일 이내에 답변드려요') && !doc.getElementById('faqAll214').open);
  }
  {
    // XSS 재주입 회귀 — consult 저장값에 따옴표·태그가 있어도 실행되지 않는다
    const seed = { ttokttok_v3_state_v1: JSON.stringify({ consult: { name: '"><img src=x onerror="window.__xss=1">', phone: '010"><svg onload="window.__xss=2">', body: '<img src=x onerror="window.__xss=3">' }, find: {} }) };
    const { window, doc } = openIndex('#/consult', seed);
    await until(() => doc.querySelector('#inqOpen211'), 3000);
    const openBtn = doc.querySelector('#inqOpen211');
    if (openBtn) openBtn.click();
    await sleep(120);
    ok('K13 저장형 XSS 회귀 0 — consult 이름·번호·본문이 속성/텍스트를 깨지 않는다',
      !window.__xss && !doc.querySelector('#screen img[src="x"]') && !doc.querySelector('#screen svg[onload]'));
  }

  console.log('\n===== v214 jsdom 결과: ' + pass + ' / ' + (pass + fails.length) + ' =====');
  if (fails.length) {
    console.log('FAIL:');
    fails.forEach((f) => console.log('  ✗ ' + f));
    process.exit(1);
  }
  console.log('전부 통과');
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
