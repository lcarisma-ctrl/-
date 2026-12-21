#!/usr/bin/env node
/*
 * 똑똑쌤 v145 — 뮤즈 P1 안전 마감 (jsdom + 실측 v145_measure.json)
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v145.test.js
 *
 * 이 스위트가 고정하는 것
 *   · P1-1 예약 주소 — 지역명 중복 제거(요약 줄은 도로명 이하), 시·도/시군구 배지 상시 노출(입력 전·후),
 *          요약 줄이 카드 둘째 줄 전체 폭을 써서 잘리지 않는다.
 *   · P1-2 예약 시간 칩 — CSS 자체가 최소 높이 44px·좌우 여백 16px·간격 8px (실측 360·375·390 ≥ 44px, 겹침 0).
 *   · P1-3 선생님 상세 — 스크롤을 내린 뒤 닫고 같은/다른 선생님을 다시 열어도 scrollTop = 0.
 *   · P1-4 '리뷰 없음/미기재' 반복 축소 — 상세 시트의 빈 행(평균 별점·경력·경력 연수) 숨김, 머리 배지 1회만.
 *   · P1-5 360×800·390×844 실화면 — 가로 넘침·잘림·터치 44px 미만 0, v144 토스트/스크롤 페이드 간섭 0(375 포함).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v145-shot', 'v145_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v145-shot');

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
    url: 'https://ttokttok.test/' + (o.search || '?intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      window.fetch = function () { return Promise.resolve({ ok: false, status: 404, text: () => Promise.resolve('{}') }); };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      const FIXED = new Date('2026-12-01T01:00:00.000Z').getTime();
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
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
  const type = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  const count = (t, re) => (String(t || '').match(re) || []).length;
  return { $, $$, click, fire, setSel, type, text, count };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v146', /<meta name="app-version" content="v146">/.test(HTML) && /<meta name="app-version" content="v146">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v146', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v146</.test(HTML) && /id="setVer98">똑똑쌤 v146 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v145) 없음', !/똑똑쌤 v145/.test(HTML) && !/content="v145"/.test(TPL));
  ok('A4 CSS 541,750자(v145 541,307 + v146 규칙 443) · 여유 16,250 · 중괄호 5,755 · @media 179 · 글자 선언 1,564(15px 상향 미적용)',
    STYLE.length === 541750 && 558000 - STYLE.length === 16250 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5755 && (STYLE.match(/\}/g) || []).length === 5755 &&
    (STYLE.match(/@media/g) || []).length === 179 && (STYLE.match(/font-size:/g) || []).length === 1564, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하 · 2,809,857 bytes(여유 16,383)', bytes <= 2760 * 1024 && bytes === 2809857, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A7 v145 CSS 규칙이 주석으로 표시 · v144 규칙 유지',
    /\/\* v145 · P1-1 주소 요약/.test(STYLE) && /\/\* v145 · P1-2 예약 시간 칩/.test(STYLE) && /\/\* v144 · P0-1 예약 시트 레이어/.test(STYLE));

  /* ══ B. P1-1 예약 주소 — 중복 제거 + 시·도/시군구 상시 노출 ═══════ */
  ok('B1 주소 요약 CSS — 카드 둘째 줄 전체 폭·두 줄 허용(말줄임 해제) · 시·도/시군구 줄은 1단계에서 항상 flex',
    /#wstep-1 \.d3-addr\{flex-wrap:wrap;row-gap:4px\}/.test(STYLE) &&
    /#wstep-1 \.d3-addr \.d3-ad\{display:contents\}/.test(STYLE) &&
    /#wstep-1 \.d3-addr \.d3-act\{order:1\}/.test(STYLE) &&
    /#wstep-1 #bookAddrLine103\{order:2;flex:1 0 100%;min-width:0;margin-top:0;line-height:1\.45;letter-spacing:-\.01em;word-break:keep-all;overflow-wrap:anywhere;white-space:normal;overflow:visible;text-overflow:clip\}/.test(STYLE) &&
    /#wstep-1 #bookRegionLine101\{display:flex\}/.test(STYLE) &&
    /#wstep-1 #bookRegionLine101\.is-empty b\{background:var\(--surface-3\);color:var\(--ink-caption\);font-weight:600\}/.test(STYLE));
  ok('B2 주소에서 지역 앞머리를 덜어 내는 addrDetail145 · 요약 줄은 도로명 이하만(지역은 배지가 맡는다)',
    /function addrDetail145\(addr, region\)/.test(HTML) &&
    /var PROV_FULL = \{ '서울': \['서울특별시', '서울시'\]/.test(HTML) &&
    /if \(h && out\.indexOf\(h\) === 0\) \{ out = out\.slice\(h\.length\)\.replace\(\/\^\[\\s,·\]\+\/, ''\); moved = true; break; \}/.test(HTML) &&
    /el\.textContent = region \? \(detail \|\| addr\) : addr;/.test(HTML));
  ok('B3 시·도/시군구 줄 — 빈 상태에서도 숨기지 않고 옅은 자리표시(시·도 / 시·군·구)를 보여 준다',
    /line\.hidden = false;\s*line\.classList\.toggle\('is-empty', !p && !d\);\s*var pe = \$\('#bookRegionProv101'\), de = \$\('#bookRegionDist101'\);\s*if \(pe\) pe\.textContent = p \|\| '시·도';\s*if \(de\) de\.textContent = d \|\| '시·군·구';/.test(HTML));

  /* ── B4~B9 jsdom — 게스트 예약 1단계 실동작 ─────────────────── */
  let G = await boot();
  let g = helpers(G.window, G.doc);
  ok('B4 부팅 오류 0 · 첫 화면(게이트)', G.st.errors.length === 0 && g.$('#entryGate').classList.contains('is-open'), G.st.errors.slice(0, 2));
  g.click(g.$("#entryGate [data-login='demo']"));
  await sleep(450);
  g.click(g.$("#guestHome [data-book='p1']"));
  await sleep(600);
  ok('B5 1단계 열림 — 입력 전 요약 줄 "주소를 검색해 주세요" · 시·도/시군구 자리표시가 보인다(hidden 아님·is-empty)',
    g.$('#bookSheet101').classList.contains('is-open') &&
    g.text('#bookAddrLine103') === '주소를 검색해 주세요' &&
    g.$('#bookRegionLine101').hidden === false && g.$('#bookRegionLine101').classList.contains('is-empty') &&
    g.text('#bookRegionProv101') === '시·도' && g.text('#bookRegionDist101') === '시·군·구',
    [g.text('#bookAddrLine103'), g.$('#bookRegionLine101').hidden, g.text('#bookRegionLine101')]);
  g.type(g.$('#bookAddress'), '경기도 파주시 와석순환로515번길 10, 111동 4603호');
  await sleep(90);
  ok('B6 주소 입력 후 — 방문 지역 경기·파주시 자동 · 요약 줄은 도로명 이하(지역명 중복 0) · 배지 경기/파주시',
    g.$('#bookProvince').value === '경기' && g.$('#bookDistrict').value === '파주시' &&
    g.text('#bookAddrLine103') === '와석순환로515번길 10, 111동 4603호' &&
    !/경기도|파주시/.test(g.text('#bookAddrLine103')) &&
    g.$('#bookRegionLine101').hidden === false && !g.$('#bookRegionLine101').classList.contains('is-empty') &&
    g.text('#bookRegionProv101') === '경기' && g.text('#bookRegionDist101') === '파주시',
    [g.$('#bookProvince').value, g.$('#bookDistrict').value, g.text('#bookAddrLine103'), g.text('#bookRegionLine101')]);
  /* 시·군·구가 두 토큰인 지역(고양시 일산동구)도 앞머리 제거 */
  g.type(g.$('#bookAddress'), '경기도 고양시 일산동구 장항동 5, 101동 202호');
  await sleep(90);
  ok('B7 두 토큰 시군구(고양시 일산동구) — 앞머리 제거 후 장항동 이하 · 배지 경기/고양시 일산동구',
    g.$('#bookProvince').value === '경기' && g.$('#bookDistrict').value === '고양시 일산동구' &&
    g.text('#bookAddrLine103') === '장항동 5, 101동 202호' &&
    g.text('#bookRegionProv101') === '경기' && g.text('#bookRegionDist101') === '고양시 일산동구',
    [g.$('#bookDistrict').value, g.text('#bookAddrLine103')]);
  /* 시·도·시군구를 먼저 고른 뒤 동 주소: 지역 유지 + 주소에 지역이 없으면 그대로 */
  g.setSel(g.$('#bookProvince'), '서울');
  await sleep(30);
  g.setSel(g.$('#bookDistrict'), '강남구');
  await sleep(30);
  g.type(g.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  await sleep(70);
  ok('B8 먼저 고른 지역(서울 강남구) + 동 주소 — 지역 유지 · 요약 줄은 주소 그대로 · 배지 서울/강남구',
    g.$('#bookProvince').value === '서울' && g.$('#bookDistrict').value === '강남구' &&
    g.text('#bookAddrLine103') === '대치동 123-4, 101동 1203호' &&
    g.text('#bookRegionProv101') === '서울' && g.text('#bookRegionDist101') === '강남구',
    [g.$('#bookProvince').value, g.$('#bookDistrict').value, g.text('#bookAddrLine103')]);
  /* 다시 파주 주소 → 3단계 요약의 방문 지역은 그대로 경기 파주시 */
  g.type(g.$('#bookAddress'), '경기도 파주시 와석순환로515번길 10, 111동 4603호');
  await sleep(70);
  g.click(g.$('#bookSyms .pick'));
  g.click(g.$('#bookDates .date-chip'));
  await sleep(80);
  const slotBtn = g.$$('#bookSlots button:not([disabled])')[0];
  if (slotBtn) g.click(slotBtn);
  await sleep(80);
  g.click(g.$('#bookNextFoot103'));
  await sleep(220);
  g.click(g.$('#bookNextFoot103'));
  await sleep(400);
  ok('B9 3단계 요약 "방문 지역 경기 파주시" 유지 · 주소 줄 중복 없음',
    g.$('#wstep-3').classList.contains('is-active') &&
    /방문 지역\s*경기 파주시/.test(g.text('#bookSummary').replace(/\s+/g, ' ')) &&
    !/경기 파주시\s*경기도 파주시/.test(g.text('#bookSummary').replace(/\s+/g, ' ')),
    g.text('#bookSummary').replace(/\s+/g, ' ').slice(0, 100));
  G.dom.window.close();

  /* ══ C. P1-2 예약 시간 칩 — 44px 터치 · 간격 8px ═════════════════ */
  ok('C1 CSS 자체가 최소 높이 44px·높이 자동·좌우 여백 16px·줄 간격 8px',
    /#bookSlots\.d3-slots\{gap:8px\}/.test(STYLE) &&
    /#bookSlots\.d3-slots \.slot\{min-height:44px;height:auto;padding:0 16px;line-height:1\.2\}/.test(STYLE));
  ok('C2 실측 — 360·375·390 시간 칩 모두 높이 44px 이상 · 좌우 간격 8px · 칩 겹침 0 · 가로 넘침 0',
    !!MEASURE && ['360', '375', '390'].every((t) => {
      const S = MEASURE.checks.slots[t];
      return !!S && S.count > 0 && S.minH >= 44 && S.heights.every((h) => h >= 44) && S.gapX === 8 &&
        (S.rows === 1 || S.gapY === 8) && S.chipOverlap === 0 && S.over === 0 && S.containerOver === 0 &&
        S.padL === '16px' && S.containerW >= 300 && S.minW >= 44;
    }), MEASURE && MEASURE.checks.slots);
  ok('C3 실측 — 줄바꿈이 깔끔(360: 한 줄 4개+2개 · 390: 한 줄 4개+2개, 칩이 컨테이너를 넘지 않는다)',
    !!MEASURE && ['360', '390'].every((t) => {
      const S = MEASURE.checks.slots[t];
      return S.rows === 2 && S.rowInfo.every((r) => r.left >= 0 && r.right <= S.containerW + 20) && S.rowInfo[0].n === 4;
    }), MEASURE && ['360', '390'].map((t) => MEASURE.checks.slots[t].rowInfo));

  /* ══ D. P1-3 선생님 상세 재오픈 스크롤 0 ═════════════════════════ */
  ok('D1 openTeacherSheet · 전체 프로필 보기 모두 시트를 연 뒤 scrollTop = 0',
    /try \{ \$\('#teacherSheetBody'\)\.scrollTop = 0; \} catch \(eS145\) \{\}/.test(HTML) &&
    /try \{ \$\('#teacherSheetBody'\)\.scrollTop = 0; \} catch \(eS145b\) \{\}/.test(HTML));
  {
    const idxOpen = HTML.indexOf("$('#teacherSheetBody').innerHTML = sheetHtml;");
    const blk = idxOpen >= 0 ? HTML.slice(idxOpen, idxOpen + 700) : '';
    const iClass = blk.indexOf("classList.add('is-open')");
    const iScroll = blk.indexOf('scrollTop = 0');
    ok('D2 스크롤 초기화는 is-open 뒤(보일 때)에 — 닫힌 상태의 0 읽기와 별개로 실제 초기화', iClass >= 0 && iScroll > iClass, [iClass, iScroll]);
  }
  let T = await boot();
  let tt = helpers(T.window, T.doc);
  tt.click(tt.$("#entryGate [data-login='demo']"));
  await sleep(300);
  tt.click(tt.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(400);
  const cards = tt.$$('#teacherList .teacher');
  ok('D3 선생님 목록 카드 있음', cards.length >= 1, cards.length);
  if (cards.length) {
    tt.click(cards[0].querySelector('[data-teacher-open]') || cards[0]);
    await sleep(250);
    tt.$('#teacherSheetBody').scrollTop = 500;
    await sleep(40);
    const st1 = tt.$('#teacherSheetBody').scrollTop;
    tt.click(tt.$('#teacherSheet [data-sheet-close]'));
    await sleep(120);
    tt.click(cards[0].querySelector('[data-teacher-open]') || cards[0]);
    await sleep(250);
    const st2 = tt.$('#teacherSheetBody').scrollTop;
    let st3 = null;
    if (cards.length > 1) {
      tt.$('#teacherSheetBody').scrollTop = 500;
      tt.click(tt.$('#teacherSheet [data-sheet-close]'));
      await sleep(120);
      tt.click(cards[1].querySelector('[data-teacher-open]') || cards[1]);
      await sleep(250);
      st3 = tt.$('#teacherSheetBody').scrollTop;
    }
    ok('D4 스크롤 500을 내린 상세를 닫고 같은 선생님 재오픈 → scrollTop 0 · 다른 선생님 재오픈도 0',
      st1 === 500 && st2 === 0 && (st3 === null || st3 === 0) && tt.$('#teacherSheet').classList.contains('is-open'),
      [st1, st2, st3]);
  }
  T.dom.window.close();

  /* ══ E. P1-4 '리뷰 없음 / 미기재' 반복 축소 ═════════════════════ */
  ok('E1 신뢰 배지 블록 — 후기 0이면 평균 별점 행 숨김, 경력 연수 모르면 경력 행 숨김 · 등급 블록 경력 연수 행도 조건부',
    /\(hasReviews116\(t\) \? '<div class="sum-row"><span>평균 별점<\/span><b>' \+ trust\.rating\.toFixed\(1\) \+ '점 · 후기 ' \+ trust\.reviewCount \+ '개<\/b><\/div>' : ''\) \+/.test(HTML) &&
    /\(yearsLabel116\(t\) \? '<div class="sum-row"><span>경력<\/span><b>' \+ yearsLabel116\(t\) \+ '<\/b><\/div>' : ''\) \+/.test(HTML) &&
    /\(yearsLabel116\(t\) \? '<div class="sum-row"><span>경력 연수<\/span><b>' \+ Number\(t\.years\) \+ '년<\/b><\/div>' : ''\) \+/.test(HTML) &&
    !/yearsLabel116\(t\) \|\| '미기재'/.test(HTML) && !/yearsLabel116\(t\) \? Number\(t\.years\) \+ '년' : '미기재'/.test(HTML));
  ok('E2 고객 후기 라벨 — 후기가 있을 때만 "최근 2건" 표기', /'고객 후기 ' \+ t\.reviews \+ \(hasReviews116\(t\) \? ' <span class="fs-micro c-cap fw-600">최근 2건<\/span>' : ''\) \+ '<\/p>'/.test(HTML));

  let D = await boot({ search: '?auth=demo&intro=0&skipTutorial=1' });
  let d = helpers(D.window, D.doc);
  d.click(d.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(450);
  /* 대표(후기 0·경력 연수 없음) */
  d.click(d.$('#teacherList [data-teacher="owner"]'));
  await sleep(200);
  {
    const sheetTxt = d.text('#teacherSheetBody');
    const trustTxt = d.text('#teacherTrustBlock');
    const gradeTxt = d.text('#teacherGradeBlock82');
    ok('E3 대표 상세 — "리뷰 없음"은 머리 배지 1회만 · "미기재" 0 · 평균 별점 행 없음',
      d.count(sheetTxt, /리뷰 없음/g) === 1 && d.count(sheetTxt, /미기재/g) === 0 &&
      d.text('#teacherSheetBody .sheet-rating') === '리뷰 없음' &&
      !/평균 별점/.test(trustTxt),
      [sheetTxt.slice(0, 80), d.count(sheetTxt, /리뷰 없음/g), d.count(sheetTxt, /미기재/g)]);
    ok('E3a 대표 상세 — 신뢰 배지에 평균 별점 행 없음 · 등급 블록에 경력 연수 행 없음',
      !/평균 별점/.test(trustTxt) && !/경력 연수/.test(gradeTxt) && !/최근 2건/.test(sheetTxt) &&
      d.count(sheetTxt, /아직 받은 후기가 없어요/g) === 1,
      [trustTxt.slice(0, 120), gradeTxt.slice(0, 120)]);
    ok('E3b 대표 상세 — 면허·응답률·완료 방문 같은 다른 행은 그대로(블록 비지 않음)',
      /면허·자격/.test(gradeTxt) && /응답률\(최근 30일\)/.test(gradeTxt) && /완료 방문/.test(trustTxt) && /재방문/.test(trustTxt));
  }
  ok('E4 대표 카드(목록)는 기존 계약 유지 — .rating.is-new "리뷰 없음" (v116 C5)',
    !!d.$('#teacherList [data-teacher="owner"] .rating.is-new') && /리뷰 없음/.test(d.text('#teacherList [data-teacher="owner"] .rating')));
  d.click(d.$('#teacherSheet [data-sheet-close]'));
  await sleep(80);
  /* 샘플(경력 연수 있음·후기 0) */
  d.click(d.$('#teacherList [data-teacher="s_leejunho"]'));
  await sleep(200);
  {
    const sheetTxt = d.text('#teacherSheetBody');
    const trustTxt = d.text('#teacherTrustBlock');
    const gradeTxt = d.text('#teacherGradeBlock82');
    ok('E5 샘플 상세 — 리뷰 없음 1회 · 미기재 0 · 평균 별점 행 없음 · 경력 연수/경력 행은 숫자와 함께 그대로',
      d.count(sheetTxt, /리뷰 없음/g) === 1 && d.count(sheetTxt, /미기재/g) === 0 &&
      !/평균 별점/.test(trustTxt) && /경력 연수/.test(gradeTxt) && /\d+년/.test(gradeTxt) &&
      /경력/.test(trustTxt) && /경력 \d+년/.test(trustTxt),
      [d.text('#sheetName'), trustTxt.slice(0, 120), gradeTxt.slice(0, 120)]);
  }
  d.click(d.$('#teacherSheet [data-sheet-close]'));
  await sleep(80);
  /* 후기가 있는 시드 선생님 — 평균 별점·경력 행 유지 */
  {
    const seedCard = d.$('#teacherList [data-teacher="park"]') || d.$('#teacherList .teacher[data-teacher]:not([data-teacher="owner"])');
    d.click(seedCard);
    await sleep(220);
    const sheetTxt = d.text('#teacherSheetBody');
    const trustTxt = d.text('#teacherTrustBlock');
    ok('E6 후기가 있는 선생님 — 평균 별점(점·후기 N개) 행과 경력 행이 그대로 보인다 · 리뷰 없음 없음',
      /평균 별점/.test(trustTxt) && /\d\.\d점 · 후기 \d+개/.test(trustTxt) && !/리뷰 없음/.test(sheetTxt) &&
      /후기 \d+ <span/.test(d.$('#teacherReviews94') ? d.$('#teacherReviews94').innerHTML : ''),
      [trustTxt.slice(0, 160), sheetTxt.slice(0, 120)]);
  }
  D.dom.window.close();

  /* ══ F. P1-5 실측 v145_measure.json (360·390·375) ════════════════ */
  ok('F1 v145_measure.json — ok true · 오류 0 · 버전 v145 · 예산 일치',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    MEASURE.checks.budget.version === 'v145' && MEASURE.checks.budget.index_bytes === 2808522 &&
    MEASURE.checks.budget.css_chars === 541307 && MEASURE.checks.budget.live_secret === false &&
    MEASURE.checks.budget.phone_010 === 2 && MEASURE.checks.budget.phone_031 === 27,
    MEASURE && MEASURE.checks.budget);
  ok('F2 360·390 12개 상태(첫 화면·홈·찾기·상세·예약 1~3단계·고객센터) — 가로 넘침 0 · 잘린 라벨 0 · 44px 미만 조작 요소 0',
    !!MEASURE && ['360', '390'].every((t) => Object.keys(MEASURE.checks.layout[t]).length === 12 &&
      Object.values(MEASURE.checks.layout[t]).every((L) => L.over === 0 && L.clipped.length === 0 && L.touchViolCount === 0)),
    MEASURE && MEASURE.checks.layout);
  ok('F3 실측 주소 — 360·390 모두 입력 전 자리표시(시·도/시·군·구) · 입력 후 "와석순환로515번길 10, 111동 4603호"·잘림 0·배지 경기/파주시',
    !!MEASURE && ['360', '390'].every((t) => {
      const A = MEASURE.checks.address[t];
      return A.empty.lineText === '주소를 검색해 주세요' && A.empty.regionVisible === true && A.empty.regionB === '시·도' && A.empty.regionS === '시·군·구' &&
        A.filled.lineText === '와석순환로515번길 10, 111동 4603호' && !/경기도 파주시/.test(A.filled.lineText) &&
        A.filled.lineClipped === false && A.filled.lineWS === 'normal' && A.filled.lineLines === 1 &&
        A.filled.regionVisible === true && A.filled.regionB === '경기' && A.filled.regionS === '파주시' &&
        A.filled.cardOver === 0 && A.filled.lineRect.w >= 250;
    }), MEASURE && MEASURE.checks.address);
  ok('F4 실측 스크롤 — 360·390 모두 open 0 → scrolled 500 → 재오픈 0 (시트 열림·내용 높이 2,300px 이상)',
    !!MEASURE && ['360', '390'].every((t) => {
      const S = MEASURE.checks.scroll[t];
      return S.open === 0 && S.scrolled === 500 && S.reopen_same === 0 && S.sheetOpen === true && S.scrollH > 2000;
    }), MEASURE && MEASURE.checks.scroll);
  ok('F5 실측 문구 — 상세 시트 리뷰 없음 1회·미기재 0·평균 별점 행 0·최근 2건 0 · 목록 카드 리뷰 없음 유지',
    !!MEASURE && ['360', '390'].every((t) => {
      const X = MEASURE.checks.texts[t];
      return X.sheetReviewNone === 1 && X.sheetMissing === 0 && X.sheetAvgRow === 0 && X.sheetRecent2 === 0 &&
        X.listReviewNone >= 1 && X.sheetRatingBadge === '리뷰 없음';
    }), MEASURE && MEASURE.checks.texts);
  ok('F6 실측 v144 레이어 재확인(360·375·390 토스트) — 겹침 전부 0 · 토스트와 시트 간격 ≥ 40px · 토스트 실제 표시',
    !!MEASURE && ['360', '375', '390'].every((t) => {
      const L = MEASURE.checks.p01_layers[t].toast_step1;
      return L.toastOn === true && Object.values(L.overlaps).every((v) => v === 0) && L.gaps.toast_to_sheet >= 40 && L.gaps.head_to_body === 0;
    }), MEASURE && MEASURE.checks.p01_layers);

  /* ══ G. 문서·캡처·등록 ═══════════════════════════════════════════ */
  ok('G1 qa_gate 에 app.v145.test.js 등록 · app.v144.test.js 유지', /"app\.v145\.test\.js"/.test(QAGATE) && /"app\.v144\.test\.js"/.test(QAGATE));
  const shots = fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f)) : [];
  ok('G2 downloads/v145-shot — 360·390 핵심 컷 + 375 토스트 컷(30컷 이상)',
    shots.length >= 30 &&
    ['v145_360_01_gate.png', 'v145_360_03_teachers.png', 'v145_360_04_teacher_sheet.png', 'v145_360_05_teacher_sheet_scrolled.png',
      'v145_360_06_teacher_sheet_reopen.png', 'v145_360_07_step1_addr_empty.png', 'v145_360_08_step1_addr.png',
      'v145_360_09_step1_slots.png', 'v145_360_10_step1_toast.png', 'v145_360_11_step2_teacher.png', 'v145_360_12_step3.png',
      'v145_360_14_guest_cs.png', 'v145_390_08_step1_addr.png', 'v145_390_09_step1_slots.png', 'v145_390_14_guest_cs.png',
      'v145_375_01_step1_toast.png'].every((f) => fs.existsSync(path.join(SHOT_DIR, f)) && fs.statSync(path.join(SHOT_DIR, f)).size > 1000),
    shots.length);
  const DESIGN = fs.existsSync(path.join(ROOT, 'DESIGN-v145.md')) ? fs.readFileSync(path.join(ROOT, 'DESIGN-v145.md'), 'utf8') : '';
  ok('G3 DESIGN-v145.md — P1 4건 원인·수정·실측(360·390) · 예산 541,307 / 2,808,522 · 캡처·측정 파일 기록',
    DESIGN.length > 800 && /P1-1/.test(DESIGN) && /P1-2/.test(DESIGN) && /P1-3/.test(DESIGN) && /P1-4/.test(DESIGN) &&
    /541,307|541307/.test(DESIGN) && /2,808,522|2808522/.test(DESIGN) && /16,693|16693/.test(DESIGN) &&
    /v145_measure\.json/.test(DESIGN) && /downloads\/v145-shot/.test(DESIGN) && /360/.test(DESIGN) && /390/.test(DESIGN), DESIGN.length);

  console.log('\n=== v145 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((x) => console.log(' - ' + x));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
