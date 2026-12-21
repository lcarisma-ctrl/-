#!/usr/bin/env node
/*
 * 똑똑쌤 v143 — 라이브 QA P2 마감 · E2E 하네스 live 정합 · PC 상세 열 10px 정렬 (jsdom)
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v143.test.js
 *
 * 이 스위트가 고정하는 것
 *   · P2-1 옛 결제수단 칩 — live 결제 카드에서 #f-pays 를 숨긴다(v142 수정 유지 확인).
 *   · P2-2 상품 안내 '뒤로' — 첫 화면에서 연 경우 시작 화면으로 복귀, 홈에서 연 경우 홈으로.
 *   · P2-3 CTA 명칭 통일 — 첫 화면·홈 모두 '방문 재활 예약하기'(상품명 1:1 방문 운동 60분 프로그램은 유지).
 *   · P2-4 선생님 상세 운영 용어 → 고객 눈높이(아직 없음·면허 확인 중·등급 안내·면허 진위 확인하기).
 *   · P2-6 FAQ Q10 '센터(031-919-8577)' → '똑똑쌤 고객센터(031-919-8577)'.
 *   · v46 PC 선생님 상세 열 — scrollbar-gutter 10px 보정(30px).
 *   · E2E 하네스 — live 기본값에서 시연 결제 흐름은 런타임 test 모드 주입(PAY_TEST_INIT).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const E2E = fs.readFileSync(path.join(__dirname, 'e2e_chromium.py'), 'utf8');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const st = { errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) st.errors.push(e.message); });
  vc.on('error', (...a) => st.errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      if (o.devtools) w.__TT_DEVTOOLS__ = true;
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      w.scrollTo = function () {};
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, st };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(320);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const fire = (el, type) => { if (el) el.dispatchEvent(new w.Event(type, { bubbles: true })); };
  const setSel = (el, v) => { if (!el) return; el.value = v; fire(el, 'change'); };
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  return { $, $$, click, fire, setSel, text };
}

(async function main() {
  /* ── A. 버전·예산 ─────────────────────────────────────────────── */
  ok('A1 meta v147', /<meta name="app-version" content="v147">/.test(HTML) && /<meta name="app-version" content="v147">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v147', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v147</.test(HTML) && /id="setVer98">똑똑쌤 v147 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v143) 없음', !/똑똑쌤 v143/.test(HTML) && !/content="v143"/.test(TPL));
  ok('A4 CSS 548,570자(v147 P0 레이어 규칙 +708) · 여유 9,430 · 중괄호 5,830 · @media 183',
    STYLE.length === 548570 && 558000 - STYLE.length === 9430 &&
    (STYLE.match(/\{/g) || []).length === 5830 && (STYLE.match(/\}/g) || []).length === 5830 && (STYLE.match(/@media/g) || []).length === 183, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하 · 2,822,873 bytes', bytes <= 2760 * 1024 && bytes === 2822873, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 && !/live_sk_|live_gsk_/.test(HTML));

  /* ── B. P2-2 상품 안내 '뒤로' 동선 ────────────────────────────── */
  {
    const A = await boot({ search: '?intro=0&skipTutorial=1' });
    const h = helpers(A.window, A.doc);
    ok('B1 첫 화면(시작 화면) 열림', h.$('#entryGate').classList.contains('is-open'));
    h.click(h.$('#gateProductLink94'));
    await sleep(120);
    ok('B2 첫 화면에서 상품 안내 1탭 → 상품 화면', h.$('#screen-product').classList.contains('is-active') && !h.$('#entryGate').classList.contains('is-open'));
    h.click(h.$('[data-product-back94]'));
    await sleep(100);
    ok('B3 첫 화면에서 연 뒤로 → 둘러보기·고객 홈이 아니라 시작 화면으로(v143)',
      h.$('#entryGate').classList.contains('is-open') && !h.$('#screen-home').classList.contains('is-active'),
      [h.$('#entryGate').className, h.$('#screen-home').className]);
    h.click(h.$('[data-product-back94]'));
    await sleep(100);
    ok('B4 뒤로를 한 번 더 누르면(시작 화면 복귀 뒤) 홈으로', h.$('#screen-home').classList.contains('is-active'));
    A.dom.window.close();
  }
  {
    const C = await boot({});
    const h = helpers(C.window, C.doc);
    h.click(h.$('[data-login="customer"]'));
    await sleep(260);
    const link = h.$('#screen-home [data-go="product"]') || h.$('#homeSimple81 [data-go="product"]');
    ok('B5 고객 홈에 상품 안내 1탭 링크', !!link);
    h.click(link);
    await sleep(100);
    ok('B6 홈에서 연 상품 안내', h.$('#screen-product').classList.contains('is-active'));
    h.click(h.$('[data-product-back94]'));
    await sleep(100);
    ok('B7 홈에서 연 뒤로는 홈 그대로(v143)', h.$('#screen-home').classList.contains('is-active') && !h.$('#entryGate').classList.contains('is-open'));
    C.dom.window.close();
  }

  /* ── C. P2-3 CTA 명칭 통일 ─────────────────────────────────────── */
  {
    const G = await boot({ search: '?intro=0&skipTutorial=1' });
    const h = helpers(G.window, G.doc);
    ok('C1 첫 화면 CTA = 방문 재활 예약하기(홈과 같은 이름) · v147 중복 예약 타일 대신 예약 카드 하나',
      h.text('#gateCta') === '방문 재활 예약하기' && h.text('#g94BookTitle') === '방문 재활 예약' && !h.$('#g94QuickBook') && h.$$('#entryGate .g94-q').length === 3,
      [h.text('#gateCta'), h.text('#g94BookTitle'), h.$$('#entryGate .g94-q').length]);
    ok('C2 옛 첫 화면 CTA(방문 운동 예약하기) 0건 · 상품명은 그대로',
      !/방문 운동 예약하기/.test(HTML) && /1:1 방문 운동 60분 프로그램/.test(HTML));
    G.dom.window.close();
  }

  /* ── D. P2-4 선생님 상세 운영 용어 → 고객 눈높이 ──────────────── */
  {
    const P = await boot({});
    const w = P.window, h = helpers(w, P.doc);
    h.click(h.$('[data-login="customer"]'));
    await sleep(240);
    h.click(h.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
    await sleep(400);
    h.click(h.$('#teacherList [data-teacher-open]'));
    await sleep(300);
    const sheet = h.text('#teacherSheet');
    ok('D1 상세 시트 열림 · 응답률·재방문율 칩은 아직 없음', h.$('#teacherSheet').classList.contains('is-open') &&
      /응답률\s*아직 없음/.test(sheet.replace(/\u00a0/g, ' ')) && /재방문율\s*아직 없음/.test(sheet.replace(/\u00a0/g, ' ')), sheet.slice(0, 200));
    ok('D2 표본 부족·확인 단계 진행 중·아직 등급을 부여하지 않았어요 0건', !/표본 부족/.test(sheet) && !/확인 단계 진행 중/.test(sheet) && !/아직 등급을 부여하지 않았어요/.test(sheet));
    ok('D3 근거 문단도 고객 눈높이(아직 없음)', /아직 없음/.test(h.text('#teacherTrustHow90')) && !/표본 부족/.test(h.text('#teacherTrustHow90')));
    ok('D4 등급 안내 · 등급 산정 전이에요 · 면허 확인 중 · 면허 진위 확인하기 링크',
      /등급 안내/.test(sheet) && /등급 산정 전이에요/.test(sheet) && /면허 확인 중/.test(sheet) &&
      /면허 진위 확인하기/.test(sheet) && !/국가시험원에서 면허 조회/.test(sheet) && !/등급 · 인증 사유/.test(sheet));
    const link = h.$('#teacherTrust90 a');
    ok('D5 국시원 진위 확인 링크는 새 창·noopener 유지', !!link && link.getAttribute('href') === 'https://www.q-net.or.kr' &&
      link.getAttribute('target') === '_blank' && /noopener/.test(link.getAttribute('rel') || ''));
    ok('D6 부팅 오류 0', P.st.errors.length === 0, P.st.errors.slice(0, 2));
    P.dom.window.close();
  }

  /* ── E. P2-6 FAQ Q10 브랜드 용어 ──────────────────────────────── */
  {
    const F = await boot({});
    const h = helpers(F.window, F.doc);
    h.click(h.$('[data-login="customer"]'));
    await sleep(240);
    h.click(h.$('#mpFaqRow'));
    await sleep(160);
    h.click(h.$('#faqList [data-faq="faq-safety"]'));
    await sleep(80);
    const fi = h.$('#faqList [data-faq="faq-safety"]');
    const ans = fi && fi.closest('.faq-item') ? fi.closest('.faq-item').querySelector('.faq-a') : null;
    const at = ans ? ans.textContent.replace(/\s+/g, ' ') : '';
    ok('E1 FAQ Q10 — 똑똑쌤 고객센터(031-919-8577)로 안내', /똑똑쌤 고객센터\(031-919-8577\)로/.test(at) && !/이어서 센터\(031-919-8577\)/.test(at) && /119/.test(at), at.slice(0, 120));
    F.dom.window.close();
  }

  /* ── F. v46 PC 상세 열 정렬 · P2-1 확인 · E2E 하네스 ───────────── */
  ok('F1 PC 선생님 상세 열 right = (100vw - 1180px)/2 + 30px (scrollbar-gutter 10px 보정)', /right:calc\(\(100vw - 1180px\) \/ 2 \+ 30px\);width:348px;z-index:58/.test(HTML) && /\.app\{scrollbar-gutter:stable\}/.test(HTML));
  ok('F2 P2-1 live 결제 카드에서 옛 결제수단 칩(#f-pays) 숨김(v142)', /var fL = \$\('#f-pays'\); if \(fL\) fL\.hidden = true;/.test(HTML));
  ok('F3 E2E 하네스 — PAY_TEST_INIT(test 모드 주입) · 시연 결제 흐름에 적용', /PAY_TEST_INIT = """/.test(E2E) && (E2E.match(/ctx\.add_init_script\(PAY_TEST_INIT\)/g) || []).length >= 14);
  ok('F4 E2E — v24·v31·v43 은 live 1회권(p1) · v87·v98 live 문구 분기', (E2E.match(/\[data-pass="p1"\]/g) || []).length >= 4 && /v143 · live 실서비스 문구/.test(E2E) && /live 1종\(1회권\)/.test(E2E));
  ok('F5 E2E — 첫 화면 CTA 방문 재활 예약하기', /"방문 재활 예약하기" in page\.inner_text\("#gateCta"\)/.test(E2E));

  /* ── G. 등록·문서 ──────────────────────────────────────────────── */
  const shotDir = path.join(ROOT, 'downloads', 'v143-shot');
  ok('G1 qa_gate 에 app.v143.test.js · app.v142.test.js 등록', /"app\.v143\.test\.js"/.test(QAGATE) && /"app\.v142\.test\.js"/.test(QAGATE));
  ok('G2 DESIGN-v143.md · downloads/v143-shot 캡처(5컷 이상) + v143_measure.json',
    fs.existsSync(path.join(ROOT, 'DESIGN-v143.md')) && fs.existsSync(path.join(shotDir, 'v143_measure.json')) &&
    fs.existsSync(shotDir) && fs.readdirSync(shotDir).filter((f) => /\.png$/.test(f)).length >= 5);

  console.log('\n=== v143 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})();
