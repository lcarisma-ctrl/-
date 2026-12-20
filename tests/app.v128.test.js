#!/usr/bin/env node
/*
 * 똑똑쌤 v141 — 토스 블루(#3182F6) 파랑 톤 단일화 · 관리자 상단 고지 1줄 정리 · 미세 마감 (v127 이어서)
 * 실행: cd tests && node --max-old-space-size=2000 app.v128.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v141)와 CSS 예산(558,000자 이하, @media 180개 이하, 중괄호 균형).
 *   · 브랜드 파랑 한 벌 — 토스 블루 #3182F6(채움·아이콘) / #1B64DA(글자·흰 글자 CTA) /
 *     #E8F3FF(옅은 배경) / #CFE3FF(선·진한 틴트) / #7FB2FF(어두운 면) 밖의 옛 파랑 톤(#2563EB·#2A6FEB·
 *     #1D4ED8·#1E5FD8·#2F6BEA 등)은 템플릿 어디에도 남지 않는다.
 *   · 흰 글자가 얹히는 작은 파랑 배지·말풍선은 --blue-strong(#1B64DA, AA 5.4:1)을 쓴다.
 *     --blue(#3182F6)는 글자색으로 쓰지 않는다(옅은 틴트 위 글자는 --ink-blue).
 *   · CSS 본문의 파랑 rgba 는 토스 블루 rgb(49,130,246) 하나로 모인다(글로우 rgba(27,100,218) 제외).
 *   · 의미색(완료 초록·경고 주황·오류 빨강·카카오 노랑)은 그대로다.
 *   · 관리자 상단 고지 1줄: '예약·지원 접수는 국내 서버에 저장 · 문자·알림톡은 시연 모드라 실제로 보내지 않습니다.'
 *     (옛 '이 기기에만 저장 · 서버 미연결(이 브라우저에만 반영)' 문구는 걷어냈다.)
 *   · 정책 불변(가격·환불·dry_run·단일 파일 구조).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const state = { errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) state.errors.push(e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.matchMedia = (q) => ({ media: q, matches: !!(o.wide && /min-width:\s*1280px/.test(q)), addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.width) {
        Object.defineProperty(w, 'innerWidth', { value: o.width, configurable: true, writable: true });
        Object.defineProperty(w, 'outerWidth', { value: o.width, configurable: true, writable: true });
      }
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, state };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(420);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  return { $, $$, click, text };
}
function bootedLogin(w, doc, role) {
  const h = helpers(w, doc);
  const btn = doc.querySelector('[data-login="' + (role || 'customer') + '"]');
  if (btn) h.click(btn);
  return h;
}

/* :root 토큰(마지막 선언이 이긴다) */
const ROOT = (function () {
  const i = STYLE.indexOf(':root{');
  let d = 0;
  for (let p = i + 6; p < STYLE.length; p++) {
    if (STYLE[p] === '{') d++;
    else if (STYLE[p] === '}') { if (d === 0) return STYLE.slice(i + 6, p); d--; }
  }
  return '';
})();
const TOK = {};
(function () {
  const re = /(--[a-z0-9-]+)\s*:\s*([^;}\n]+)/g;
  let m;
  while ((m = re.exec(ROOT))) TOK[m[1]] = m[2].trim();
})();
/* v141 · 파랑 별칭 통합 — --brand 같은 이름이 var(--blue)/var(--blue-ink)를 가리키므로
   이름의 '마지막 실제 색 값'을 보도록 var() 별칭을 끝까지 풀어 쓴다(값 변경 0 계약 유지). */
const RESOLVED = (function () {
  const resolve = (v, depth) => {
    const m = /^var\((--[a-z0-9-]+)\)$/.exec(String(v || '').trim());
    if (!m || depth > 8) return v;
    return resolve(TOK[m[1]], depth + 1);
  };
  const out = {};
  for (const k of Object.keys(TOK)) out[k] = resolve(TOK[k], 0);
  return out;
})();
const token = (n) => RESOLVED[n];
const CSS_BODY = STYLE.replace(':root{' + ROOT + '}', '');
function lum(hex) {
  const h = String(hex || '').replace('#', '');
  if (h.length !== 6) return NaN;
  const c = [0, 2, 4].map((i) => { const v = parseInt(h.slice(i, i + 2), 16) / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
function ratio(a, b) { const l1 = lum(a), l2 = lum(b); const hi = Math.max(l1, l2), lo = Math.min(l1, l2); return (hi + 0.05) / (lo + 0.05); }

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v141', metaVer === 'v141', metaVer);
  ok('A2 템플릿도 v141', /<meta name="app-version" content="v141">/.test(TPL));
  ok('A3 마이페이지 푸터 v141', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v141</.test(HTML));
  ok('A4 설정 시트 v141', /id="setVer98">똑똑쌤 v141 ·/.test(HTML));

  /* ── B. CSS 예산·정적 계약 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 5,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 5000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('B3 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);

  /* ── C. 토스 블루 한 벌 — 토큰 ────────────────────────────────── */
  ok('C1 채움·아이콘 = 토스 블루 #3182F6', token('--brand') === '#3182F6' && token('--blue') === '#3182F6' &&
    token('--blue-toss') === '#3182F6' && token('--blue-mid') === '#3182F6' && token('--v7-acc') === '#3182F6' &&
    token('--stroke-blue') === '#3182F6', [token('--brand'), token('--blue'), token('--blue-toss'), token('--blue-mid'), token('--v7-acc'), token('--stroke-blue')]);
  ok('C2 글자·CTA = AA용 진한 토스 블루 #1B64DA', token('--brand-ink') === '#1B64DA' && token('--blue-strong') === '#1B64DA' &&
    token('--blue-deep') === '#1B64DA' && token('--ink-link') === '#1B64DA' && token('--v7-cta') === '#1B64DA' &&
    token('--v7-cta-2') === '#1B64DA' && token('--v7-cta-3') === '#1B64DA' && token('--v83-cta-bg') === '#1B64DA' &&
    token('--cta') === '#1B64DA' && token('--v7-acc-strong') === '#1B64DA' && token('--v7-acc-ink') === '#1B64DA',
    [token('--brand-ink'), token('--blue-strong'), token('--v7-cta-2'), token('--v83-cta-bg'), token('--cta')]);
  ok('C3 --ink-blue 계열 8개 모두 #1B64DA', ['--ink-blue', '--ink-blue-2', '--ink-blue-3', '--ink-blue-4', '--ink-blue-5', '--ink-blue-6', '--ink-blue-7', '--ink-blue-8'].every((t) => token(t) === '#1B64DA'),
    ['--ink-blue-3', '--ink-blue-4', '--ink-blue-6', '--ink-blue-8'].map((t) => t + '=' + token(t)));
  ok('C4 옅은 배경 틴트 = #E8F3FF 한 값', token('--brand-wash') === '#E8F3FF' && token('--brand-weak') === '#E8F3FF' &&
    token('--tint-blue') === '#E8F3FF' && token('--tint-blue-2') === '#E8F3FF' && token('--blue-50') === '#E8F3FF' && token('--v7-acc-bg') === '#E8F3FF',
    [token('--brand-wash'), token('--tint-blue'), token('--blue-50')]);
  ok('C5 선·진한 틴트 = #CFE3FF 한 값', token('--brand-line') === '#CFE3FF' && token('--line-tint-blue') === '#CFE3FF' &&
    token('--line-tint-blue-2') === '#CFE3FF' && token('--tint-blue-3') === '#CFE3FF' && token('--blue-ring') === '#CFE3FF' &&
    token('--v7-acc-line') === '#CFE3FF' && token('--art-fill-4') === '#CFE3FF',
    [token('--brand-line'), token('--tint-blue-3'), token('--blue-ring'), token('--line-tint-blue')]);
  ok('C6 어두운 면 밝은 파랑 = #7FB2FF 한 값', token('--on-dark-blue-2') === '#7FB2FF' && token('--blue-bright') === '#7FB2FF' &&
    token('--blue-bright-2') === '#7FB2FF' && token('--art-blue') === '#7FB2FF' && token('--art-blue-2') === '#7FB2FF',
    [token('--on-dark-blue-2'), token('--blue-bright'), token('--art-blue')]);
  /* v141 · --blue-grad·--grad-brand-96 은 --grad-brand(180deg) 별칭 — 두 정지점이 모두 #1B64DA 라
     96deg·180deg 어느 각도여도 렌더 결과는 같은 단색 #1B64DA(값 변경 0). */
  ok('C7 CTA 그라디언트는 모두 #1B64DA 한 값(흰 글자 AA 유지)', /^linear-gradient\(180deg,#1B64DA 0%,#1B64DA 100%\)$/.test(token('--blue-grad')) &&
    /^linear-gradient\(180deg,#1B64DA 0%,#1B64DA 100%\)$/.test(token('--grad-brand')) &&
    /^linear-gradient\((?:96|180)deg,#1B64DA 0%,#1B64DA 100%\)$/.test(token('--grad-brand-96')),
    [token('--blue-grad'), token('--grad-brand'), token('--grad-brand-96')]);
  ok('C8 파랑 rgba 는 rgb(49,130,246) 계열 하나', token('--line-blue') === 'rgba(49,130,246,.18)' && token('--line-blue-2') === 'rgba(49,130,246,.45)' &&
    token('--a-blue') === 'rgba(49,130,246,.16)' && token('--shade-blue') === 'rgba(49,130,246,.18)' &&
    token('--a-blue-0') === 'rgba(49,130,246,0)' && token('--a-blue-2') === 'rgba(49,130,246,.15)' && token('--a-blue-2-0') === 'rgba(49,130,246,0)',
    [token('--line-blue'), token('--a-blue'), token('--a-blue-2'), token('--a-blue-0')]);

  /* ── D. 옛 파랑 톤 잔존 0 (템플릿 전체) ───────────────────────── */
  const OLDTONES = ['#2563EB', '#1D4ED8', '#2A6FEB', '#1E5FD8', '#1E5FB8', '#2F6BEA', '#2F6BE0', '#2F5FD0', '#3B6FD8', '#2C68DC',
    '#1B7DE8', '#2F86E8', '#5B9BFF', '#C7DEFF', '#D6E9FF', '#DCE9FB', '#E3EDF9', '#DCEBFA', '#8FB6E4', '#BCD3F6'];
  const leftTones = OLDTONES.filter((h) => new RegExp(h, 'i').test(TPL));
  ok('D1 옛 파랑 hex 20종이 템플릿에 하나도 없다', leftTones.length === 0, leftTones);
  const leftRgba = /rgba?\((37,99,235|47,107,224|27,125,232|42,111,235|30,95,216)/.test(TPL.replace(/rgba\(27,100,218/g, ''));
  ok('D2 옛 파랑 rgb/rgba 리터럴도 없다', !leftRgba);
  ok('D3 CSS 본문에는 파랑 hex 리터럴 자체가 없다(모두 토큰)', (function () {
    const hs = (CSS_BODY.match(/#[0-9a-fA-F]{6}\b/g) || []).filter((h) => {
      const x = h.slice(1); const r = parseInt(x.slice(0, 2), 16), g = parseInt(x.slice(2, 4), 16), b = parseInt(x.slice(4, 6), 16);
      return b > r + 25 && b >= g - 10 && b > 110;
    });
    return hs.length === 0;
  })());
  ok('D4 HTML·JS의 파랑 hex 도 토스 블루 계열뿐(아바타 예시 포함)', (function () {
    const rest = HTML.slice(HTML.indexOf('<style>') + 1);
    const body = rest.slice(rest.indexOf('</style>'));
    const allowed = ['#3182F6', '#1B64DA', '#E8F3FF', '#CFE3FF', '#7FB2FF'];
    /* 채도 높은 파랑(hue 210~230 · L≥.45 · S≥.6)만 본다 — 남색(#12325C 등)·청록·보라는 중립·의미색이라 제외 */
    const found = (body.match(/#[0-9a-fA-F]{6}\b/g) || []).map((x) => x.toUpperCase()).filter((h) => {
      const r = parseInt(h.slice(1, 3), 16) / 255, g = parseInt(h.slice(3, 5), 16) / 255, b = parseInt(h.slice(5, 7), 16) / 255;
      const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
      if (d < 1e-6) return false;
      const s = d / (1 - Math.abs(2 * l - 1));
      const hue = mx === b ? 60 * ((r - g) / d + 4) : (mx === r ? 60 * (((g - b) / d) % 6) : 60 * ((b - r) / d + 2));
      return hue >= 210 && hue <= 230 && l >= 0.45 && s >= 0.6;
    });
    return found.every((h) => allowed.includes(h));
  })());

  /* ── E. 용도별 배치 — 작은 흰 글자 위에는 #1B64DA ─────────────── */
  ok('E1 예약 새 배지(.req-new)는 --blue-strong 배경', /\.req-top \.req-new\{[^}]*background:var\(--blue-strong\)/.test(STYLE));
  ok('E2 안 읽음 배지(.ch102-unread)도 --blue-strong 배경', /\.ch102-unread\{[^}]*background:var\(--blue-strong\);color:var\(--on-dark\)/.test(STYLE));
  ok('E3 내 말풍선(.bubble.me)은 --blue-strong 단색', /\.bubble\.me\{align-self:flex-end;background:var\(--blue-strong\);color:var\(--on-dark\)/.test(STYLE) &&
    !/background:linear-gradient\(180deg,var\(--blue\),var\(--blue-strong\)\)/.test(STYLE));
  ok('E4 틴트 위 아이콘·이니셜 3곳은 --ink-blue 글자', /\.hs97-ico\{[^}]*color:var\(--ink-blue\)/.test(STYLE) &&
    /\.mp97-av\{[^}]*color:var\(--ink-blue\)/.test(STYLE) && /\.mp97-place-ico\{[^}]*color:var\(--ink-blue\)/.test(STYLE));
  ok('E5 --blue 를 글자색(color:)으로 쓰는 규칙은 없다', !/(^|[;{\s])color:var\(--blue\)/.test(STYLE));
  ok('E6 CSS 본문 파랑 rgba 는 rgb(49,130,246) 하나', !/rgba\(37,99,235/.test(CSS_BODY) && !/rgba\(27,125,232/.test(CSS_BODY) &&
    /rgba\(49,130,246,\.1\)/.test(CSS_BODY) && /rgba\(49,130,246,\.14\)/.test(CSS_BODY));

  /* ── F. 의미색 불변 ───────────────────────────────────────────── */
  ok('F1 완료 초록·경고 주황·오류 빨강 그대로', token('--ok-ink') === '#0B7A45' && token('--ok-bg') === '#E9FBF0' &&
    token('--warn-ink') === '#9A5B12' && token('--warn-bg') === '#FFF6E8' &&
    token('--danger-ink') === '#9F1239' && token('--danger-bg') === '#FFF0F3',
    [token('--ok-ink'), token('--warn-ink'), token('--danger-ink')]);
  ok('F2 카카오 노랑·청록·장미 브랜드 토큰 그대로', token('--kakao') === '#FEE500' && token('--on-kakao') === '#191600' &&
    token('--teal') === '#0D9488' && token('--rose') === '#BE123C' && token('--amber') === '#B45309');

  /* ── G. 대비 수학 ─────────────────────────────────────────────── */
  ok('G1 #1B64DA 는 흰 바탕·틴트·회색 바탕에서 4.5:1 이상', ratio('#1B64DA', '#FFFFFF') >= 4.5 && ratio('#1B64DA', '#E8F3FF') >= 4.5 && ratio('#1B64DA', '#F2F4F6') >= 4.5,
    [ratio('#1B64DA', '#FFFFFF').toFixed(2), ratio('#1B64DA', '#E8F3FF').toFixed(2), ratio('#1B64DA', '#F2F4F6').toFixed(2)]);
  ok('G2 #3182F6 은 흰 바탕 3:1 이상(아이콘·경계)·글자 4.5:1 미만 → 글자에 쓰지 않는다', ratio('#3182F6', '#FFFFFF') >= 3 && ratio('#3182F6', '#FFFFFF') < 4.5,
    ratio('#3182F6', '#FFFFFF').toFixed(2));
  ok('G3 #7FB2FF 는 어두운 남색 면 위 4.5:1 이상', ratio('#7FB2FF', '#0A1931') >= 4.5 && ratio('#7FB2FF', '#12325C') >= 4.5,
    [ratio('#7FB2FF', '#0A1931').toFixed(2), ratio('#7FB2FF', '#12325C').toFixed(2)]);

  /* ── H. 관리자 상단 고지 1줄 ──────────────────────────────────── */
  const NEWNOTE = '예약·지원 접수는 국내 서버에 저장';
  const NEWNOTE2 = '문자·알림톡은 시연 모드라 실제로 보내지 않습니다';
  ok('H1 관리자 고지는 국내 서버 저장·문자 시연 모드 1줄', new RegExp('<p class="a91-note" id="adminResvDemoNotice">\\* ' + NEWNOTE + ' · ' + NEWNOTE2 + '\\.</p>').test(HTML));
  ok('H2 옛 문구(이 기기에만 저장 · 서버 미연결)는 걷어냈다', !/이 기기에만 저장 · 서버 미연결/.test(HTML) && !/이 브라우저에만 반영/.test(HTML));
  const H = await boot({ width: 390 });
  const h = bootedLogin(H.window, H.doc, 'admin');
  await sleep(400);
  const noteText = h.text('#adminResvDemoNotice');
  ok('H3 관리자 화면에 고지가 한 곳·한 줄로 보인다', h.$$('#screen-admin #adminResvDemoNotice').length === 1 &&
    noteText.includes(NEWNOTE) && noteText.includes(NEWNOTE2), noteText);
  ok('H4 고지 문구가 옛 문구보다 짧다', noteText.length < 58 && noteText.length > 20, noteText.length);
  ok('H5 지표 고지(adminMetricsNote)는 그대로', /이 기기 데이터로만 계산한 예시 수치예요/.test(h.text('#adminMetricsNote')));
  ok('H6 관리자 화면 부팅 오류 0', H.state.errors.length === 0, H.state.errors.slice(0, 2));
  H.dom.window.close();

  /* ── I. 정책 불변 ────────────────────────────────────────────── */
  ok('I1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('I2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('I3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('I4 첫 방문 평가 무료(0원) 기본 선택 문구 그대로', /첫 1:1 방문 평가권/.test(HTML) && /무료로 예약 완료/.test(HTML));

  console.log('\n=== v141 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
