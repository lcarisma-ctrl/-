#!/usr/bin/env node
/*
 * 똑똑쌤 v183 — CI QA 게이트용 검증 (환자 앱 v3 본체 + ops.html 선생님·관리자 앱)
 *
 * v159에서 환자 앱이 v3 틀(src/v3 → index.html)로 바뀌었고, v158까지의 레거시 스위트
 * (app.v32~v158.test.js)는 v158 앱 문구·마커·크기 예산을 기준으로 쓰여 v183에서는 맞지 않는다.
 * 이 스위트는 v183 현재 산출물(index.html · ops.html · demo.html)과 템플릿을 기준으로
 *   1) 빌드 결과·버전 마커 일치(v183)
 *   2) 번들 크기 예산 — 현재 실측 + 10% 이내 여유
 *   3) 대표 확정 정책 3종 — 24시간 이내 이용권 1회 차감 · 무료 평가 예약 확정 후 30일 · 기본 수당 70,000원 고정
 *   4) 옛 기준 회귀 방지 — 50% 환불 · 60,000원 · 등급별 수당 · 옛 4·8·12회권 입력
 *   5) jsdom 부팅·정책 시트·FAQ 검색 (환자 앱 v3)
 * 을 확인한다.
 *
 * 실행: cd tests && node --max-old-space-size=2600 app.v183.test.js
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

/* ── v183 기준 예산: 실측 + 10% (v183 빌드 실측 index 673,151B · ops 2,873,491B · demo 2,882,542B) ── */
const BUDGET = {
  'index.html bytes': { actual: 673151, limit: 740467 },   // +67,316 (10%)
  'ops.html bytes': { actual: 2873491, limit: 3160841 },   // +287,350 (10%)
  'demo.html bytes': { actual: 2882542, limit: 3170797 },  // +288,255 (10%)
  'index.html CSS chars': { actual: 104811, limit: 115293 },
  'ops.html CSS chars': { actual: 917221, limit: 1008944 },
};

/* 옛 상충 문구 — v183에서 0건이어야 한다(v3_verify_v183.py STALE_PATS와 같은 기준) */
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

function makeDom(html, hash) {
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
async function until(fn, ms, step) {
  const end = Date.now() + (ms || 8000);
  while (Date.now() < end) { try { if (fn()) return true; } catch (e) {} await sleep(step || 40); }
  return false;
}

(async function main() {
  /* ══ A. 버전 마커 · 빌드 산출물 일치 ══════════════════════════════ */
  ok('A1 index.html(v3 환자 앱) — meta app-version v183 · 템플릿 v183 · app.js version v183 · v182 표기 0',
    /<meta name="app-version" content="v183">/.test(HTML) && /<meta name="app-version" content="v183">/.test(TPL3) &&
    /version:\s*'v183'/.test(APP3JS) && /version:\s*'v183'/.test(HTML) && !/content="v182"/.test(HTML),
    [HTML.match(/<meta name="app-version" content="[^"]+">/), TPL3.match(/<meta name="app-version" content="[^"]+">/)]);

  ok('A2 ops.html·demo.html — meta app-version v183 · 템플릿 v183 · 푸터 v183 · 옛 v182 표기 0',
    /<meta name="app-version" content="v183">/.test(OPS) && /<meta name="app-version" content="v183">/.test(DEMO) &&
    /<meta name="app-version" content="v183">/.test(TPLOPS) &&
    OPS.includes('똑똑쌤 v183') && DEMO.includes('똑똑쌤 v183') &&
    !/content="v182"/.test(OPS) && !/content="v182"/.test(DEMO) &&
    /version:\s*'v183'/.test(TPLOPS) && /updatedAt:\s*'2026-12-25'/.test(TPLOPS));

  ok('A3 빌드 잔여물 0 — index.html 에 __V3_ 자리표시자·demo 가드 0 · ops/demo 에 __LOGODATA__ 0 · demo.html 에 demo156Guard·__TT_DEMO156__ = true',
    !/__V3_/.test(HTML) && HTML.includes('__ttokttok') && !HTML.includes('demo156Guard') && !HTML.includes('__TT_DEMO156__') &&
    !OPS.includes('__LOGODATA__') && !DEMO.includes('__LOGODATA__') &&
    DEMO.includes('demo156Guard') && DEMO.includes('window.__TT_DEMO156__ = true') &&
    !OPS.includes('window.__TT_DEMO156__ = true'));

  const idxBytes = sizeOf('index.html'), opsBytes = sizeOf('ops.html'), demoBytes = sizeOf('demo.html');
  const idxCss = cssLen(HTML), opsCss = cssLen(OPS);
  ok('A4·크기 예산 — index.html ' + idxBytes.toLocaleString() + 'B ≤ 740,467B(실측+10%) · CSS ' + idxCss.toLocaleString() + '자 ≤ 115,293자',
    idxBytes <= BUDGET['index.html bytes'].limit && idxCss <= BUDGET['index.html CSS chars'].limit,
    [idxBytes, idxCss, BUDGET['index.html bytes'].limit, BUDGET['index.html CSS chars'].limit]);
  ok('A4·크기 예산 — ops.html ' + opsBytes.toLocaleString() + 'B ≤ 3,160,841B(실측+10%) · CSS ' + opsCss.toLocaleString() + '자 ≤ 1,008,944자',
    opsBytes <= BUDGET['ops.html bytes'].limit && opsCss <= BUDGET['ops.html CSS chars'].limit,
    [opsBytes, opsCss, BUDGET['ops.html bytes'].limit, BUDGET['ops.html CSS chars'].limit]);
  ok('A4·크기 예산 — demo.html ' + demoBytes.toLocaleString() + 'B ≤ 3,170,797B(실측+10%)',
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

  /* ══ C. jsdom — v3 환자 앱 부팅·정책 시트·FAQ ═════════════════════ */
  const ctx = makeDom(HTML, '#/home');
  const w = ctx.window, d = ctx.doc;
  const booted = await until(() => w.__ttokttok && w.__ttokttok.version === 'v183' && d.getElementById('screen') && d.getElementById('screen').children.length > 0, 15000);
  ok('C1 jsdom — index.html 부팅 · window.__ttokttok.version v183 · 홈 화면 렌더', booted && w.__ttokttok.version === 'v183', [w.__ttokttok && w.__ttokttok.version]);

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
    const recReady = await until(() => d.getElementById('screen') && text(d, '#screen').includes('관리'), 6000);
    ok('C7 jsdom 관리 화면 렌더 — 일정|기록 세그먼트(#msegLogs) · 50% 환불 없음',
      recReady && !!d.getElementById('msegLogs') && !/50\s*%\s*환불/.test(text(d, '#screen')), text(d, '#screen').slice(0, 120));

    ok('C8 jsdom 페이지 오류 0 — index.html 부팅·화면 이동 통틀어', ctx.errs.length === 0, ctx.errs.slice(0, 3));
  }
  try { w.close(); } catch (e) {}

  console.log('\n=== v183 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(1); });

