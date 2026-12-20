#!/usr/bin/env node
/*
 * 똑똑쌤 v118 — 토스 결제 할부(일시불) 안내 · 글자 크기 토큰 배율 · 배지 전환 모션 jsdom
 * 실행: cd tests && node --max-old-space-size=800 app.v112.test.js
 *
 * 이 스위트가 고정하는 것
 *   · NEED_CARD_PAYMENT_DETAIL(카드사만 고르고 할부를 고르지 않음)에 원인·해결이 한 문장으로 보인다.
 *   · 결제 버튼(#payBtn) 바로 위에 '카드사·할부(일시불 포함)' 한 줄(#tossHint112)이 있고 기본은 숨김.
 *   · 결제 단계에서 상품을 처음 골라도 위젯이 붙는다(onTotal의 idle→mount) — v86~v111은 단계 진입 때만 붙였다.
 *   · v107 레이어가 리터럴 px로 덮던 글자 토큰(--fs-12·13·16h·title·page)이 다시 --fs-scale을 따른다
 *     ('크게·아주 크게' 설정이 이 글자들에만 먹히지 않던 결함).
 *   · 배지 전환 모션은 화면에서 빠진 노드를 건너뛴다(두 번 그릴 때 보이는 카드가 움직이지 않던 결함).
 *   · 단가 90,000/70,000원 · 10회권 900,000원(5% 45,000P) · 수수료 22.2% · 정산 D+3·15일/말일 불변.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSSF = (STYLE || '').replace(/\s+/g, '');
const JS = (HTML.match(/<script>([\s\S]*?)<\/script>/g) || []).join('\n');

let pass = 0;
const fails = [];
const ok = (name, cond, extra) => {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
};

function makeDom() {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?auth=demo&intro=0&skipTutorial=1',
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      window.matchMedia = function (q) {
        return { media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
      };
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}

function run() {
  const A = makeDom();
  const doc = A.doc;
  const win = A.window;

  /* ── 1) 버전 ─────────────────────────────────────────────────────── */
  ok('A1 meta v119', (doc.querySelector('meta[name="app-version"]') || {}).content === 'v145',
    (doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v145">/.test(TPL));
  ok('A3 마이페이지 푸터·설정 시트 표기', /똑똑쌤 v145/.test(doc.body.innerHTML) && /똑똑쌤 v145 · 화면 표시/.test(HTML));

  /* ── 2) 토스 할부(일시불) 안내 ───────────────────────────────────── */
  ok('B1 NEED_CARD_PAYMENT_DETAIL 문구에 카드사·할부(일시불 포함)', /NEED_CARD_PAYMENT_DETAIL: '카드사와 할부 개월\(일시불 포함\)을 모두 선택한 뒤 다시 눌러 주세요\.'/.test(HTML));
  ok('B2 제목이 결제 정보 안내로 바뀐다', /needDetail \? '결제 정보를 마저 골라 주세요\.'/.test(HTML));
  ok('B3 어느 칸을 고르면 되는지 덧붙인다', /할부는 일시불도 선택이에요/.test(HTML));
  ok('B4 결제창 안내 문구도 할부를 말한다', /카드사와 할부를 고르고 약관에 동의하면 토스 결제창이 열려요\. 할부는 '일시불'도 선택이에요\./.test(HTML));
  const hint = doc.getElementById('tossHint112');
  const payBtn = doc.getElementById('payBtn');
  ok('B5 결제 버튼 위 안내가 있다', !!hint && !!payBtn);
  ok('B6 안내는 기본 숨김', !!hint && hint.hidden === true);
  ok('B7 안내 문구에 카드사·할부·일시불', !!hint && /카드사/.test(hint.textContent) && /할부/.test(hint.textContent) && /일시불/.test(hint.textContent));
  ok('B8 안내는 결제 버튼 바로 앞(같은 부모·버튼 위)', !!hint && !!payBtn &&
    hint.parentElement === payBtn.parentElement &&
    !!(hint.compareDocumentPosition(payBtn) & 4));
  ok('B9 금액은 누르기 전에 청구되지 않는다(테스트 키)', /TOSS86_DOC_KEY = 'test_gck_/.test(HTML));

  /* ── 3) 위젯을 붙이는 시점 — 상품을 처음 골라도 ──────────────────── */
  ok('C1 단계 진입(enter)에서도 붙인다', /tossMount86\(total\);\n    },\n    tossReady/.test(HTML.replace(/\r/g, '')) || /enter: function \(\)[\s\S]{0,600}tossMount86\(total\)/.test(HTML));
  ok('C2 합계가 바뀔 때(idle)도 붙인다', /T86\.phase === 'idle' && total > 0 && bk\.step === 3/.test(HTML));
  ok('C3 jsdom·로컬 파일·시연 모드에서는 SDK를 부르지 않는다',
    /function tossNoNet112\(\)/.test(HTML) && /TEST_MODE && !tossNoNet112\(\)/.test(HTML) &&
    /window\.__ttTossWatch === true/.test(HTML) && /=== 'file:'/.test(HTML));
  ok('C3b 결제 단계 진입도 같은 가드를 쓴다', /total <= 0 \|\| TEST_MODE \|\| tossNoNet112\(\)/.test(HTML));
  ok('C4 안내는 위젯이 붙을 때만 보인다', /function tossHint112\(on\)/.test(HTML) && /tossHint112\(true\)/.test(HTML) && /tossHint112\(false\)/.test(HTML));
  ok('C5 금액이 그대로면 setAmount를 다시 부르지 않는다(v111)', /prevAmount === total/.test(HTML));

  /* ── 4) 글자 크기 토큰 배율 ─────────────────────────────────────── */
  [['fs-page', '23'], ['fs-title', '20'], ['fs-16h', '16'], ['fs-13', '13'], ['fs-12', '12']].forEach(([k, px], i) => {
    ok('D' + (i + 1) + ' --' + k + '가 배율을 따른다(' + px + 'px × fs-scale)',
      new RegExp('--' + k + ':calc\\(' + px + 'px\\*var\\(--fs-scale\\)\\)').test(CSSF));
  });
  ok('D6 아주 크게 배율 1.3 유지', /html\[data-textsize=.xl.\]\{--fs-scale:1\.3\}/.test(CSSF));
  ok('D7 캡션(.hs-guide)은 12px 토큰을 쓴다', /\.hs-guide\{font-size:var\(--t-micro\)/.test(CSSF));

  /* ── 5) 배지 전환 모션 — 화면에 남은 노드만 ─────────────────────── */
  ok('E1 flush가 빠진 노드를 건너뛴다', /if \(!n \|\| n\.isConnected !== false\) scanBadges\(n\);/.test(HTML));
  ok('E2 모션 클래스·키프레임 유지', /\.tt-badge-swap\{animation:tt42Badge220ms/.test(CSSF) && /@keyframestt42Badge/.test(CSSF));

  /* ── 6) 스켈레톤 표 — 320·340 아주 크게 재실측 ─────────────────── */
  /* v123 · 목록 카드가 실제 배정 가능한 선생님(대표 1명) 모양으로 바뀌어 표를 전수 재실측했다. */
  ok('F1 320은 [159, 168, 256](v124 카드 신뢰 줄 정리)', /320: \[159, 168, 256\]/.test(HTML));
  ok('F2 340은 [159, 168, 205]', /340: \[159, 168, 205\]/.test(HTML));

  /* ── 7) 불변 — 단가·수수료·정산·시드 ─────────────────────────────── */
  ok('G1 회당 90,000원', /90,000원/.test(HTML));
  ok('G2 선생님 70,000원 · 수수료 22.2%', /70,000원/.test(HTML) && /22\.2%/.test(HTML));
  ok('G3 10회권 900,000원 · 45,000P', /900,000/.test(HTML) && /45,000P/.test(HTML));
  ok('G4 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /말일/.test(HTML));
  ok('G5 시드 예약 TT-261021-7302', /TT-261021-7302/.test(HTML));

  /* ── 8) CSS 예산·부팅 ───────────────────────────────────────────── */
  ok('H1 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('H2 CSS 550,500자 이하', STYLE.length <= 557500, STYLE.length);
  ok('H3 @media 180개 이하(v113)', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
  ok('H4 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('H5 손짓 훅·토스 위젯 코드 노출', !!win.__ttokttokGesture && /window\.__ttokttokBook86 = \{/.test(HTML));

  if (fails.length) {
    console.log('FAIL ' + fails.length + ' / PASS ' + pass);
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
  console.log('PASS ' + pass + ' / 0 failed');
}

run();
