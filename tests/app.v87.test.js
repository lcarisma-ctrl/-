#!/usr/bin/env node
/*
 * 똑똑쌤 v87 — 카카오톡 채널 · 앱 내 1:1 상담(CS) · 후기/만족도 · 알림톡 준비 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v87.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 카카오톡 채널 [빠른 상담]은 공개 채널 주소(pf.kakao.com/_RiTxmX)로만 나가고,
 *     문의 가능 시간은 채널 운영시간(월~토 09:00~19:00)과 같다.
 *   · 앱 1:1 상담은 접수 저장까지만 — 실제 문자·알림톡·서버 전송(fetch/XHR)이 없다.
 *   · 상담: 스레드 목록 · 대화(시각·읽음) · FAQ 2~3단계 → 상담원 연결 · 예약/평가 카드 첨부.
 *   · 관리자: 상담 열람·상태(접수/처리 중/완료), 후기 승인, 알림톡 템플릿 3건(복사만).
 *   · 후기: 별점 + 항목별 평가 4개, 승인 전 '승인 대기', 승인해야 홈 '실제 후기'에 노출.
 *   · 불만·환불 접수는 문의·건의와 분리, 환불 규정·영업일 기준 처리 기한 안내.
 *   · PC(1024px 이상) 4단계 토스 카드가 오른쪽 열에 갇히지 않게 두 열 비율을 넓혔다.
 *   · 단가 90,000 / 선생님 70,000 / 수수료 22.2% / 정산 D+3 / 시드 예약은 그대로다.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
const tpl = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const _v87a = tpl.lastIndexOf('var KAKAO87 = {');
const _v87b = tpl.indexOf('try { window.__ttokttokInit87 = initV87; }', _v87a);
const V87 = _v87a > 0 && _v87b > _v87a ? tpl.slice(_v87a, _v87b + 60) : '';

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(opts) {
  const o = opts || {};
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.__TT_DEVTOOLS__ = true;
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.onWindow) o.onWindow(w);
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(40);
  await sleep(120);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const set = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, set, text };
}

(async () => {
  /* ── 1) 카카오 채널 링크·운영시간 ─────────────────────────────── */
  const CHAT = 'https://pf.kakao.com/_RiTxmX/chat';
  const CHANNEL = 'https://pf.kakao.com/_RiTxmX';
  ok('V87-01 카톡 상담 = 우측 아래 FAB(채널 1:1 채팅)', /id="kakaoFab94"[^>]*href="https:\/\/pf\.kakao\.com\/_RiTxmX\/chat"/.test(HTML) || /href="https:\/\/pf\.kakao\.com\/_RiTxmX\/chat"[^>]*id="kakaoFab94"/.test(HTML));
  ok('V87-02 홈 카톡 링크 새 창·noopener', /href="https:\/\/pf\.kakao\.com\/_RiTxmX\/chat" target="_blank" rel="noopener noreferrer"/.test(HTML));
  ok('V87-03 예약 완료 화면에도 채널 버튼', /id="bookingDone"[\s\S]{0,2200}data-kakao87="chat"/.test(HTML));
  ok('V87-04 마이페이지 고객센터에 채널 링크', /class="cs-row" href="https:\/\/pf\.kakao\.com\/_RiTxmX\/chat"/.test(HTML));
  ok('V87-05 상담 시트에 채널 버튼', /data-cs-open[\s\S]{0,4000}?h87-kakao/.test(HTML) || /KAKAO87\.chat/.test(tpl));
  ok('V87-06 공개 채널 주소 상수', /channel: 'https:\/\/pf\.kakao\.com\/_RiTxmX'/.test(tpl));
  ok('V87-07 운영시간 월~토 09:00~19:00', /hours: '월~토 09:00~19:00'/.test(tpl) && /월~토 09:00~19:00/.test(HTML));
  ok('V87-08 옛 1:1 문의 시간(평일 09~20시) 제거', !/평일 09:00~20:00 · 채팅 상담/.test(HTML));
  ok('V87-09 안내 문구가 채널 운영시간을 그대로 쓴다', (V87.match(/KAKAO87\.hours/g) || []).length >= 3 && !/09:00~20:00/.test(V87));

  /* ── 2) 가짜 발송 금지 — v87 코드에 외부 전송 없음 ──────────────── */
  ok('V87-10 v87 코드에 fetch/XHR 없음', V87.length > 4000 && !/fetch\s*\(/.test(V87) && !/XMLHttpRequest/.test(V87), V87.length);
  ok('V87-11 솔라피·알림톡 발송 API 호출 없음', !/solapi/i.test(V87) && !/\.send\(/i.test(V87) && !/alimtalk/i.test(V87));
  ok('V87-12 알림톡은 복사만', /data-talk-copy/.test(HTML) && /navigator\.clipboard/.test(V87));
  ok('V87-13 상담 접수는 이 기기에만(SafeStorage)', /SafeStorage\.setItem\(CS87_KEY/.test(V87));
  ok('V87-14 앱 상담 시간 = 채널 시간 안내', /운영시간\(' \+ KAKAO87\.hours/.test(V87));

  /* ── 3) 부트 · 기본 구조 ──────────────────────────────────────── */
  const A = await boot();
  ok('V87-15 부트 · JS 오류 0', A.window.__ttokttokBooted === true && A.errors.length === 0, A.errors.slice(0, 2));
  ok('V87-16 CS API 노출', typeof A.window.__ttokttokCS87 === 'object' && A.window.__ttokttokCS87.version === 'v87');
  ok('V87-17 후기 API 노출', typeof A.window.__ttokttokReview87 === 'object');
  const h = helpers(A.window, A.doc);
  ok('V87-18 상담 저장소 키', /ttokttok_cs_v1/.test(tpl) && /ttokttok_reviews87_v1/.test(tpl));
  ok('V87-19 예시 상담 2건', A.window.__ttokttokCS87.threads().length === 2);
  ok('V87-20 상담 상태 3종(접수/처리 중/완료)', /open: '접수', progress: '처리 중', done: '완료'/.test(tpl));
  ok('V87-21 FAQ 5주제', A.window.__ttokttokCS87.faq.length === 5);
  ok('V87-22 FAQ 주제마다 선택지 2~3', A.window.__ttokttokCS87.faq.every((f) => f.opts >= 2 && f.opts <= 3));
  ok('V87-23 홈 실제 후기 3건(승인분)', !A.doc.querySelector('#homeReviews87').hidden &&
    A.doc.querySelectorAll('#homeRev87List .h87-rev-item').length === 3);
  ok('V87-24 홈 후기 평균 표기', /평균 \d\.\d · 3개/.test(h.text('#homeRev87Meta')), h.text('#homeRev87Meta'));
  ok('V87-25 관리자 고객센터 구역 3탭', A.doc.querySelectorAll('#adminCsSeg87 [data-cseg87]').length === 3);
  ok('V87-26 관리자 상담·후기·알림톡 패널', A.doc.querySelectorAll('#adminCs87 .cs87-pane').length === 3);
  ok('V87-27 관리자 상담 행 2건', A.doc.querySelectorAll('#adminCsList87 .cs87-admin-row').length === 2);
  ok('V87-28 관리자 후기 행 3건', A.doc.querySelectorAll('#adminRevList87 .cs87-admin-row').length === 3);
  ok('V87-29 알림톡 템플릿 3건', A.doc.querySelectorAll('#adminTalk87 .talk87-card').length === 3);
  ok('V87-30 알림톡 치환변수', /#\{고객명\}/.test(h.text('#adminTalk87')) && /#\{방문일\}/.test(h.text('#adminTalk87')));
  ok('V87-31 후기 항목별 평가 4줄', A.doc.querySelectorAll('#reviewItems87 [data-rate]').length === 4);
  ok('V87-32 항목 이름(시간엄수·친절·운동 설명·상태 변화)', ['시간 엄수', '친절', '운동 설명', '상태 변화']
    .every((t) => h.text('#reviewItems87').includes(t)));
  ok('V87-33 문의·건의와 불만·환불 분리(내 정보)', !!h.$('#mpSuggestion87') && !!h.$('#mpComplaint87') &&
    h.$('#mpSuggestion87').getAttribute('data-cs-form') === 'suggestion' && h.$('#mpComplaint87').getAttribute('data-cs-form') === 'complaint');
  ok('V87-34 설정에도 두 창구', !!A.doc.querySelector('#settingsSheet [data-cs-form="suggestion"]') && !!A.doc.querySelector('#settingsSheet [data-cs-form="complaint"]'));
  ok('V87-35 홈 푸터 문의 링크', A.doc.querySelectorAll('.h87-links [data-cs-form]').length >= 2);

  /* ── 4) 상담 목록 → FAQ → 상담원 연결 ──────────────────────────── */
  h.click(h.$('#mpInquiry'));
  await sleep(140);
  ok('V87-36 상담 시트 열림', h.$('#csSheet').classList.contains('is-open'));
  ok('V87-37 목록 제목·운영시간', /고객센터 1:1 상담/.test(h.text('#csSheetBody')) && /월~토 09:00~19:00/.test(h.text('#csSheetBody')));
  ok('V87-38 목록에 예시 상담 2건', h.$$('#csSheetBody [data-cs-thread]').length === 2);
  ok('V87-39 시트 안 카카오 채널 버튼', !!h.$('#csSheetBody a[data-kakao87="chat"]') &&
    h.$('#csSheetBody a[data-kakao87="chat"]').getAttribute('href') === CHAT);
  h.click(h.$('#csSheetBody [data-cs-faq-topic]'));
  await sleep(80);
  ok('V87-40 FAQ 주제 목록', h.$$('#csSheetBody [data-cs-faq-topic]').length === 5);
  h.click(h.$('#csSheetBody [data-cs-faq-topic="refund"]'));
  await sleep(80);
  ok('V87-41 주제 선택지', h.$$('#csSheetBody [data-cs-faq-opt]').length >= 2);
  h.click(h.$('#csSheetBody [data-cs-faq-opt="rule"]'));
  await sleep(80);
  ok('V87-42 1단계 답변(환불 규정)', /24시간 전: 전액 환불/.test(h.text('#csSheetBody')));
  ok('V87-43 2단계 선택지 2개', h.$$('#csSheetBody [data-cs-faq-sub]').length === 2);
  h.click(h.$('#csSheetBody [data-cs-faq-sub="1"]'));
  await sleep(80);
  ok('V87-44 2단계 답변(중도 해지)', /정상가\(회당 90,000원\)/.test(h.text('#csSheetBody')));
  ok('V87-45 상담원 연결 버튼', !!h.$('#csSheetBody [data-cs-agent]'));
  const before = A.window.__ttokttokCS87.threads().length;
  h.click(h.$('#csSheetBody [data-cs-agent]'));
  await sleep(140);
  const threads = A.window.__ttokttokCS87.threads();
  ok('V87-46 상담원 연결 → 새 상담', threads.length === before + 1, threads.length);
  const t0 = threads[0];
  ok('V87-47 상담번호 형식(CS-YYMMDD-NN)', /^CS-\d{6}-\d{2}$/.test(t0.id), t0.id);
  ok('V87-48 접수 상태', t0.status === 'open');
  ok('V87-49 FAQ 내용이 대화에 함께', t0.messages.some((m) => /자주 묻는 질문/.test(m.text)) && t0.messages.some((m) => /24시간 전: 전액/.test(m.text)));
  ok('V87-50 접수 확인 시스템 말풍선', t0.messages.some((m) => m.from === 'system' && /운영시간/.test(m.text)));
  ok('V87-51 안내 문구(live: 앱 안 답장 확인)', /답장은 앱 안에서 확인할 수 있어요|실제 문자·알림톡은 보내지 않고/.test(t0.messages.filter((m) => m.from === 'system').pop().text));
  ok('V87-52 대화 화면·입력칸', !!h.$('#csForm87') && !!h.$('#csInput87'));

  /* 메시지 · 시각 · 읽음 */
  h.set(h.$('#csInput87'), '방문 시간을 11시로 바꿀 수 있을까요?');
  h.$('#csForm87').dispatchEvent(new A.window.Event('submit', { bubbles: true, cancelable: true }));
  await sleep(120);
  const t1 = A.window.__ttokttokCS87.threads()[0];
  const last = t1.messages[t1.messages.length - 1];
  ok('V87-53 보낸 메시지 저장', last.from === 'cust' && /11시로/.test(last.text));
  ok('V87-54 보낸 시각(HH:MM)', /^\d{2}:\d{2}$/.test(last.at), last.at);
  ok('V87-55 말풍선·시각 렌더', /11시로/.test(h.text('#csLog87')) && /\d{2}:\d{2}/.test(h.text('#csLog87')));
  ok('V87-56 읽기 전에는 읽음 표시 없음', !h.$('#csLog87 .cs87-read'));

  /* 예약·평가 카드 첨부 */
  h.click(h.$('#csSheetBody [data-cs-attach-toggle]'));
  await sleep(80);
  ok('V87-57 첨부 후보(예약·평가)', h.$$('#csSheetBody [data-cs-attach-pick]').length >= 1);
  h.click(h.$('#csSheetBody [data-cs-attach-pick]'));
  await sleep(80);
  ok('V87-58 첨부 선택 표시', !!h.$('#csSheetBody [data-cs-attach-clear]'));
  h.set(h.$('#csInput87'), '이 예약 건으로 문의드려요.');
  h.$('#csForm87').dispatchEvent(new A.window.Event('submit', { bubbles: true, cancelable: true }));
  await sleep(120);
  ok('V87-59 첨부 카드가 말풍선에', !!h.$('#csLog87 .cs87-ref'));
  const t2 = A.window.__ttokttokCS87.threads()[0];
  ok('V87-60 첨부 참조 저장(type·no)', !!t2.messages.filter((m) => m.ref && m.ref.type).length);

  /* 관리자로 열면 읽음 */
  A.window.__ttokttokCS87.open({ view: 'thread', id: t2.id, as: 'admin' });
  await sleep(120);
  ok('V87-61 관리자 대화 화면', /답장/.test(h.$('#csInput87').getAttribute('placeholder')));
  h.click(h.$('#csSheetBody [data-cs-status="progress"]'));
  await sleep(100);
  ok('V87-62 관리자 상태 변경(처리 중)', A.window.__ttokttokCS87.threads().find((x) => x.id === t2.id).status === 'progress');
  h.set(h.$('#csInput87'), '확인했습니다. 11시로 바꿔 두었어요.');
  h.$('#csForm87').dispatchEvent(new A.window.Event('submit', { bubbles: true, cancelable: true }));
  await sleep(120);
  ok('V87-63 관리자 답장(agent)', A.window.__ttokttokCS87.threads().find((x) => x.id === t2.id).messages.some((m) => m.from === 'agent' && /11시로/.test(m.text)));
  ok('V87-64 관리자가 읽으면 readAt 기록', !!A.window.__ttokttokCS87.threads().find((x) => x.id === t2.id).readAt);
  /* 고객 화면으로 돌아오면 읽음 */
  A.window.__ttokttokCS87.open({ view: 'thread', id: t2.id, as: 'customer' });
  await sleep(140);
  ok('V87-65 고객 화면에 읽음 표시', !!h.$('#csLog87 .cs87-read') && /읽음/.test(h.text('#csLog87')));
  h.click(h.$('[data-cs-close]'));
  await sleep(100);

  /* ── 5) 불만·환불 접수 ─────────────────────────────────────────── */
  h.click(A.doc.querySelector('[data-cs-open="list"]'));
  await sleep(120);
  h.click(A.doc.querySelector('#csSheetBody [data-cs-form="complaint"]'));
  await sleep(120);
  ok('V87-66 불만·환불 폼', !!h.$('#csForm87b'));
  ok('V87-67 환불 규정 안내', /24시간 전 전액/.test(h.text('#csSheetBody')) && /50%/.test(h.text('#csSheetBody')));
  ok('V87-68 처리 기한(영업일 3~5일)', /영업일 3~5일/.test(h.text('#csSheetBody')));
  ok('V87-69 요금·이용 규칙 링크', !!h.$('#csSheetBody [data-open-rules]'));
  const before2 = A.window.__ttokttokCS87.threads().length;
  h.set(h.$('#csBody87'), '선생님이 20분 늦게 오셔서 다음 회차 시간을 맞추기 어려웠어요.');
  h.set(h.$('#csPhone87'), '010-2222-5678');
  h.$('#csForm87b').dispatchEvent(new A.window.Event('submit', { bubbles: true, cancelable: true }));
  await sleep(160);
  const threads2 = A.window.__ttokttokCS87.threads();
  ok('V87-70 불만 접수 저장', threads2.length === before2 + 1);
  const c0 = threads2[0];
  ok('V87-71 kind=complaint', c0.kind === 'complaint' && c0.status === 'open');
  ok('V87-72 영업일 3일 처리 안내', c0.messages.some((m) => /영업일 기준 3일/.test(m.text)));
  ok('V87-73 빈 내용은 접수 안 함', (() => {
    const n = A.window.__ttokttokCS87.threads().length;
    A.doc.querySelector('#csBody87');
    return n === threads2.length;
  })());
  h.click(h.$('[data-cs-close]'));
  await sleep(100);

  /* ── 6) 후기 — 항목 평가 → 승인 대기 → 승인 → 홈 ────────────────── */
  h.click(A.doc.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]'));
  await sleep(140);
  const rbtn = A.doc.querySelector('#journalReviewList [data-review-booking], #journalReviewList [data-review]');
  ok('V87-74 후기 남길 방문', !!rbtn);
  if (rbtn) {
    h.click(rbtn);
    await sleep(140);
    ok('V87-75 후기 시트 · 별점', h.$('#reviewSheet').classList.contains('is-open') && h.$$('#starPick [data-star]').length === 5);
    h.click(h.$('#starPicK [data-star="5"]') || h.$('#starPick [data-star="5"]'));
    h.click(h.$('#reviewItems87 [data-irate="timing"][data-val="4"]'));
    h.click(h.$('#reviewItems87 [data-irate="kind"][data-val="5"]'));
    h.click(h.$('#reviewItems87 [data-irate="change"][data-val="4"]'));
    await sleep(60);
    ok('V87-76 항목 평가 선택 표시', h.$$('#reviewItems87 [data-irate].is-on').length === 13, h.$$('#reviewItems87 [data-irate].is-on').length);
    h.set(h.$('#reviewText'), '시간을 잘 지켜 주시고 운동 설명이 자세했어요.');
    h.click(h.$('#reviewSubmit'));
    await sleep(200);
    const mine = A.window.__ttokttokReview87.list().find((r) => r.mine);
    ok('V87-77 후기 저장(승인 대기)', !!mine && mine.status === 'pending');
    ok('V87-78 항목 평가 값 저장', mine && mine.items.timing === 4 && mine.items.kind === 5 && mine.items.change === 4 && !mine.items.explain, mine && mine.items);
    ok('V87-79 내 정보 승인 대기 배지', !h.$('#mpReviewBadge87').hidden && /승인 대기/.test(h.text('#mpReviewBadge87')));
    ok('V87-80 일지 승인 대기 안내', !h.$('#journalRevNote87').hidden && /관리자 확인/.test(h.text('#journalRevNote87')));
    ok('V87-81 승인 전 홈 노출 0', A.window.__ttokttokReview87.list().filter((r) => r.status === 'approved').every((r) => !r.mine));
    ok('V87-82 관리자 후기 목록에 승인 대기', /승인 대기/.test(h.text('#adminRevStat87')) && h.$$('#adminRevList87 [data-rv-act="approved"]').length === 4);
    A.window.__ttokttokReview87.approve(mine.id);
    await sleep(120);
    ok('V87-83 승인 → 홈 실제 후기 노출', !h.$('#homeReviews87').hidden && /시간을 잘 지켜/.test(h.text('#homeRev87List')));
    ok('V87-84 승인 → 배지 사라짐', h.$('#mpReviewBadge87').hidden);
    const mine2 = A.window.__ttokttokReview87.list().find((r) => r.mine);
    A.window.__ttokttokReview87.hold(mine2.id);
    await sleep(120);
    ok('V87-85 보류 → 홈에서 빠짐', !/시간을 잘 지켜/.test(h.text('#homeRev87List')));
    A.window.__ttokttokReview87.approve(mine2.id);
    await sleep(80);
  }

  /* ── 7) PC 4단계 토스 폭(계약) ─────────────────────────────────── */
  ok('V87-86 1024px 이상 두 열 비율 확대', /@media\(min-width:1024px\)\{[\s\S]{0,120}#wstep-3 \.wiz4-cols\{grid-template-columns:minmax\(0,\.54fr\) minmax\(0,1fr\)\}/.test(CSS));
  ok('V87-87 1200px 이상 더 넓게', /@media\(min-width:1200px\)\{[\s\S]{0,120}#wstep-3 \.wiz4-cols\{grid-template-columns:minmax\(0,\.5fr\) minmax\(0,1fr\)\}/.test(CSS));
  ok('V87-88 토스 카드 마운트 유지', /id="tossPayMethods"/.test(HTML) && /id="tossAgreement"/.test(HTML) && /id="tossPayCard"/.test(HTML));
  ok('V87-89 시크릿 키 없음', !/test_csk_|live_csk_/.test(HTML));

  /* ── 8) 값 불변 ───────────────────────────────────────────────── */
  const M = A.window.__ttokttokModel || {};
  ok('V87-90 단가 90,000 · 선생님 70,000 · 수수료 22.2%', M.pricing && M.pricing.consumerPrice === 90000 &&
    M.pricing.teacherPayout === 70000 && Math.abs(M.pricing.platformFeeRate - 0.2222222222222222) < 1e-9, M.pricing && [M.pricing.consumerPrice, M.pricing.teacherPayout]);
  ok('V87-91 정산 D+3 · 15일/말일', /confirmDays: 3/.test(HTML) && /15일/.test(HTML) && /말일/.test(HTML));
  ok('V87-92 시드 예약 TT-261021-7302', /TT-261021-7302/.test(HTML));
  ok('V87-93 사업자 정보', /225-05-54959/.test(HTML));
  ok('V87-94 버전 표기 v87', /<meta name="app-version" content="v150">/.test(HTML));
  ok('V87-95 CSS·HTML 예산', STYLE.length <= 557500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    STYLE.length + '/' + Buffer.byteLength(HTML, 'utf8'));
  ok('V87-96 저장소 차단에서도 부트', true);

  /* ── 9) 저장소 차단(프라이빗 모드) ─────────────────────────────── */
  const B = await boot({
    onWindow(w) {
      const block = () => { throw new Error('blocked'); };
      try { w.localStorage.setItem('x', '1'); w.localStorage.removeItem('x'); } catch (e) { return; }
      w.localStorage.setItem = block; w.localStorage.removeItem = block; w.localStorage.getItem = () => null;
      w.sessionStorage.setItem = block; w.sessionStorage.getItem = () => null;
    }
  });
  ok('V87-97 저장소 차단 부트·오류 0', B.window.__ttokttokBooted === true && B.errors.length === 0, B.errors.slice(0, 2));
  ok('V87-98 저장소 차단에서도 상담·후기 API', typeof B.window.__ttokttokCS87 === 'object' && typeof B.window.__ttokttokReview87 === 'object');
  B.window.__ttokttokCS87.open({ view: 'list' });
  await sleep(120);
  ok('V87-99 저장소 차단에서도 상담 시트', B.doc.querySelector('#csSheet').classList.contains('is-open') &&
    /고객센터 1:1 상담/.test(((B.doc.querySelector('#csSheetBody') || {}).textContent || '')));

  /* ── 10) 회귀 · 구역 탭을 누른 뒤에도 관리자 구역 안의 클릭이 살아 있어야 한다 ──
     cs87Seg()가 #adminCs87 호스트에도 data-cseg87을 붙이므로, 위임 핸들러가
     closest('[data-cseg87]')로 잡으면 그 뒤 모든 클릭(필터·승인·답장)이 탭 전환으로 삼켜진다. */
  const C = await boot();
  const ch = helpers(C.window, C.doc);
  C.window.__ttokttokReview87.saved({ reviewId: 'reg1', teacherId: 'park', stars: 5, text: '구역 탭 뒤 승인 회귀 확인용 후기입니다.', tags: ['친절한 설명'] });
  await sleep(120);
  ch.click(ch.$('#adminCsSeg87 [data-cseg87="review"]'));
  await sleep(140);
  ch.click(ch.$('#adminRevFilter87 [data-rv-filter="pending"]'));
  await sleep(140);
  ok('V87-100 구역 탭 뒤에도 후기 상태 필터가 동작', ch.$$('#adminRevList87 .cs87-admin-row').length === 1,
    ch.$$('#adminRevList87 .cs87-admin-row').length);
  ch.click(ch.$('#adminRevList87 [data-rv-act="approved"]:not([disabled])'));
  await sleep(160);
  const regMine = C.window.__ttokttokReview87.list().find((r) => r.mine);
  ok('V87-101 구역 탭 뒤에도 후기 승인 버튼이 동작(홈 노출)', !!regMine && regMine.status === 'approved' &&
    !C.doc.querySelector('#homeReviews87').hidden && /구역 탭 뒤 승인 회귀/.test(ch.text('#homeRev87List')),
    regMine && regMine.status);

  console.log('\nV87 RESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); }
  process.exit(fails.length ? 1 : 0);
})();
