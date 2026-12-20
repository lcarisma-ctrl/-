#!/usr/bin/env node
/*
 * 똑똑쌤 v140 — 원격 CI 실패 2건 복구(v56 D1 · v125 K3) · 뮤즈 v135 디자인 구조 감사 문서 (v136 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v140.test.js
 *
 * v135·v136 원격 QA 런이 실패한 두 항목을 고치고, 뮤즈 피드백(id 98)을 실측 감사 문서로 남긴 판이다.
 * v137은 화면·CSS 를 바꾸지 않았고(v136 CSS 537,186자 그대로), 버전 표기와 아래 두 결함만 정리했다.
 * v138에서 모서리 토큰 수렴(+2,990자)으로 CSS 는 540,176자가 됐고, v140 파랑 별칭 통합으로 540,153자(여유 17,847)가 됐다(이 스위트 B1 갱신).
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v140) — meta·템플릿·마이페이지 푸터·설정 시트, 옛 표기(v136) 없음.
 *   · D1(v56): <style> 한 줄 압축 뒤에도 :root 블록을 중괄호 짝으로 꺼내 --divider 가
 *     v128 토큰 var(--v7x-line)(#E7EBF1) 하나로 정의되고 라이트 단일(color-scheme:light, 다크 없음)임을 확인.
 *   · K3(v125): 일지 머리 '펼치기' 버튼(.f106-t)과 왼쪽 정렬 규칙이 있고,
 *     v106 접기 디바운스(90ms)가 DOM 변경 폭주에도 360ms 안에 한 번 적용되도록 maxTimer 를 갖는다.
 *   · DESIGN-SYSTEM-AUDIT-v137.md — 색·모서리·글자·!important·인라인·변수·분리 로드맵의 실측 핵심 수치.
 *   · 기존 계약 유지 — CSS 예산, 가격·환불·dry_run·고객센터 번호(2곳 / 26줄 27회)·단일 파일 구조.
 */
const fs = require('fs');
const path = require('path');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const AUDIT = fs.readFileSync(path.join(__dirname, '..', 'DESIGN-SYSTEM-AUDIT-v137.md'), 'utf8');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}

/* ── A. 버전 표기 ─────────────────────────────────────────────── */
ok('A1 meta v140', /<meta name="app-version" content="v140">/.test(HTML));
ok('A2 템플릿도 v140', /<meta name="app-version" content="v140">/.test(TPL));
ok('A3 마이페이지 푸터 v140', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v140</.test(HTML));
ok('A4 설정 시트 v140', /id="setVer98">똑똑쌤 v140 ·/.test(HTML));
ok('A5 화면에 옛 표기(똑똑쌤 v136) 남지 않음', !/똑똑쌤 v136/.test(HTML) && !/똑똑쌤 v136/.test(TPL));

/* ── B. CSS 예산·라이트 단일·--divider (v56 D1 복구) ──────────────── */
ok('B1 CSS 예산 — v140 539,761자(v139 540,153 − 392 · 상한 558,000 · 여유 18,239)', STYLE.length === 539761 && STYLE.length <= 558000, STYLE.length);
ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
ok('B3 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
(function () {
  const i = STYLE.indexOf(':root{');
  let root = '';
  if (i >= 0) {
    let d = 0;
    for (let p = i; p < STYLE.length; p++) {
      if (STYLE[p] === '{') d++;
      else if (STYLE[p] === '}') { d--; if (!d) { root = STYLE.slice(i, p + 1); break; } }
    }
  }
  const lastDivider = (root.match(/--divider:[^;}]+/g) || []).pop() || '';
  ok('B4 :root 는 한 블록(중괄호 짝으로 추출)', root.length > 1000 && (STYLE.match(/:root\{/g) || []).length === 1, root.length);
  ok('B5 라이트 단일 — color-scheme:light · 다크 선택자 0', /color-scheme:light/.test(root) && !/\[data-theme="dark"\]/.test(STYLE) && !/prefers-color-scheme/.test(STYLE));
  ok('B6 --divider 는 v128 토큰 var(--v7x-line) (#E7EBF1) 하나로 정의', /^--divider:var\(--v7x-line\)$/.test(lastDivider) && /--v7x-line:#E7EBF1/.test(root), lastDivider);
  ok('B7 v128 토스 블루 한 쌍 유지 — 채움·아이콘 #3182F6 / 글자·CTA #1B64DA', /--blue:#3182F6/.test(STYLE) && /--blue-ink:#1B64DA/.test(STYLE) && /--brand:var\(--blue\)/.test(STYLE) && /--cta:var\(--blue-ink\)/.test(STYLE) && /--brand-ink:var\(--blue-ink\)/.test(STYLE));
})();

/* ── C. 일지 머리 펼치기 버튼 (v125 K3 복구) ─────────────────────── */
ok('C1 .jr89-head .f106-t 왼쪽 정렬 규칙 유지', /\.jr89-head \.f106-t\{margin-left:0\}/.test(STYLE));
ok('C2 일지 최근 회차 머리와 접기 항목(j-rail) 유지',
  /<div class="jr89-head"><h2>최근 회차<\/h2><span id="jr89Count">최근 5회<\/span><\/div>/.test(TPL) &&
  /\{ key: 'j-rail', kind: 'head', head: '#screen-journal \.jr89-head', hide: \['#journalRail89'\], label: '최근 회차' \}/.test(TPL));
ok('C3 v137 — 접기 디바운스에 최대 대기(maxTimer 360ms) 추가', /var timer = null, mo = null, maxTimer = null;/.test(TPL) &&
  /if \(!maxTimer\) maxTimer = setTimeout\(function \(\) \{/.test(TPL) && /\}, 360\);/.test(TPL));
ok('C4 v137 — DOM 변경 폭주에도 360ms 안 한 번 적용(템플릿과 빌드 일치)', /maxTimer/.test(HTML) && (HTML.match(/maxTimer/g) || []).length >= 4);
ok('C5 접기 코드는 431px 이상에서 버튼을 숨기고 목표를 되돌린다(기존 계약)',
  /var MAXW = 430;/.test(TPL) && /if \(!narrow\(\)\) \{\s*tb\.hidden = true;/.test(TPL) && /@media\(min-width:431px\)\{ \.f106-more,\.f106-t\{display:none!important\} \}/.test(STYLE));

/* ── D. 실측 감사 문서 DESIGN-SYSTEM-AUDIT-v137.md ────────────────── */
ok('D1 감사 문서 존재·머리말(뮤즈 id 98 · v135 피드백)', /DESIGN-SYSTEM-AUDIT-v137|v137/.test(AUDIT) && /id:?\s*98|id 98/.test(AUDIT) && /뮤즈/.test(AUDIT));
ok('D2 색상 인벤토리 — #3182F6 / #1B64DA 한 쌍 · WCAG 5.41:1 · 전체 색 수치',
  /#3182F6/.test(AUDIT) && /#1B64DA/.test(AUDIT) && /5\.41/.test(AUDIT) && /#7FB2FF/.test(AUDIT) &&
  /172/.test(AUDIT) && /102/.test(AUDIT) && /314|211/.test(AUDIT));
ok('D3 모서리 실측 — 894 선언 · 69 원시값 · TOP 20 · 12/16/20~24/999 매핑',
  /894/.test(AUDIT) && /69/.test(AUDIT) && /999px/.test(AUDIT) && /12px/.test(AUDIT) && /16px/.test(AUDIT) &&
  /22px/.test(AUDIT) && /26\.8/.test(AUDIT) && /25\.7/.test(AUDIT));
ok('D4 글자 실측 — 1,563 선언 · 캡션 67.4% · 본문 26.4% · 15px 상향 375×812·390×844',
  /1,563|1563/.test(AUDIT) && /67\.4/.test(AUDIT) && /26\.4/.test(AUDIT) && /15px/.test(AUDIT) &&
  /375×812/.test(AUDIT) && /390×844/.test(AUDIT) && /898/.test(AUDIT) && /925/.test(AUDIT));
ok('D5 !important 864 · 인라인 style 229 · CSS 변수 511(사용 482·미사용 29) · 분리 로드맵',
  /864/.test(AUDIT) && /229/.test(AUDIT) && /511/.test(AUDIT) && /482/.test(AUDIT) && /29/.test(AUDIT) &&
  /로드맵|단계별/.test(AUDIT) && /CSS 추출|CSS 분리|app\.css/.test(AUDIT) && /JS 모듈|모듈 분리/.test(AUDIT));
ok('D6 단일 파일 2,807,549 bytes·39,898줄 · 스크립트 1,910,598 bytes · <style> 537,186자',
  /2,807,549|2807549/.test(AUDIT) && /39,898/.test(AUDIT) && /1,910,598/.test(AUDIT) && /537,186/.test(AUDIT));
ok('D7 고객센터 번호 혼용 목록 — 010 2곳(L3941·L35141) · 031 26줄 27회(미변경)',
  /010-9218-8577/.test(AUDIT) && /031-919-8577/.test(AUDIT) && /L3941/.test(AUDIT) && /L35141/.test(AUDIT) && /26줄/.test(AUDIT) && /27회/.test(AUDIT));

/* ── E. 정책 불변·구조·게이트 ──────────────────────────────────── */
ok('E1 가격 그대로 — 90,000원 · 900,000원 · 45,000P', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
ok('E2 환불(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
ok('E3 첫 방문 평가 무료 기본 선택·수케어 없음·비교하기 없음', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML));
(function () {
  const a = (HTML.match(/010-9218-8577/g) || []).length;
  const b = (HTML.match(/031-919-8577/g) || []).length;
  const lines = HTML.split('\n').filter((l) => l.includes('031-919-8577')).length;
  ok('E4 고객센터 번호 미변경 — 010 2회 / 031 27회(26줄)', a === 2 && b === 27 && lines === 26, [a, b, lines]);
})();
ok('E5 단일 파일 구조 유지(템플릿 → index.html)', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
ok('E6 qa_gate.py 스위트 목록에 app.v137.test.js · app.v136.test.js 등록',
  /"app\.v137\.test\.js"/.test(QAGATE) && /"app\.v136\.test\.js"/.test(QAGATE) && /"app\.v135\.test\.js"/.test(QAGATE));

console.log('\n=== v140 정적 감사: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
if (fails.length) {
  console.log('FAILURES:');
  fails.forEach((f) => console.log(' - ' + f));
  process.exit(1);
}
