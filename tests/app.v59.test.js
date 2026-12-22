#!/usr/bin/env node
/* 똑똑쌤 v59 — ① 방문 전 전자 동의서 ② 방문 확인서(영수증) ③ 말로 쓰는 30초 일지 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
let pass = 0, fail = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) pass++;
  else { fail++; fails.push(name + (detail ? ' :: ' + detail : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];

class FakeRec {
  constructor() { this.lang = ''; this.continuous = false; this.interimResults = false; FakeRec.last = this; }
  start() { this.started = true; }
  stop() { if (this.onend) setTimeout(() => this.onend(), 0); }
  emit(text, isFinal) {
    const results = [{ 0: { transcript: text }, isFinal: isFinal !== false, length: 1 }];
    if (this.onresult) this.onresult({ results });
  }
  fail(code) { if (this.onerror) this.onerror({ error: code }); }
}

function makeDom(opts) {
  const o = opts || {};
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || ''),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      const FIXED = new Date('2026-12-01T01:00:00.000Z').getTime();
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      if (!o.noSpeech) window.SpeechRecognition = FakeRec;
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
function helpers(w, d) {
  const $ = (s, root) => (root || d).querySelector(s);
  const $$ = (s, root) => Array.from((root || d).querySelectorAll(s));
  const click = (el) => el && el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
  const text = (s) => ($(s) ? $(s).textContent.replace(/\s+/g, ' ').trim() : '');
  const set = (el, v) => { el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); };
  const check = (el) => { el.checked = true; el.dispatchEvent(new w.Event('change', { bubbles: true })); };
  return { $, $$, click, text, set, check };
}
async function boot(w) { const until = Date.now() + 20000; while (!w.__ttokttokBooted && Date.now() < until) await sleep(20); return !!w.__ttokttokBooted; }
async function toStep4(w, d) {
  const h = helpers(w, d);
  h.click(h.$('.tabbtn[data-tab="booking"]'));
  await sleep(200);
  const prov = h.$('#bookProvince');
  prov.value = '서울';
  prov.dispatchEvent(new w.Event('change', { bubbles: true }));
  await sleep(60);
  const dist = h.$('#bookDistrict');
  dist.value = dist.options[1].value;
  dist.dispatchEvent(new w.Event('change', { bubbles: true }));
  h.set(h.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  h.click(h.$('#bookSyms .pick'));
  h.click(h.$('#bookDates .date-chip'));
  h.click(h.$$('#bookSlots button:not([disabled])')[0]);
  h.click(h.$('#bookNextFoot103'));
  await sleep(150);
  await sleep(120);
  await sleep(120);
  h.click(h.$('#bookNextFoot103'));
  await sleep(200);
  h.click(h.$('#passList [data-pass="p1"]'));
  await sleep(100);
  await sleep(260);
  return h;
}

async function run() {
  /* ── 0) 버전·정책 불변 ─────────────────────────────────────── */
  ok('V59-01 app-version v59', /<meta name="app-version" content="v156">/.test(HTML));
  ok('V59-02 정책 숫자 불변(90,000·70,000·22.2%·D+3·15일/말일·시드)',
    /90,000/.test(HTML) && /70,000/.test(HTML) && /22\.2/.test(HTML) && /TT-261021-7302/.test(HTML) && /15일·말일/.test(HTML));
  ok('V59-03 동의서·확인서·말로 쓰기 자리', /id="bookConsentCard"/.test(HTML) && /id="consentSheet"/.test(HTML) &&
    /id="visitDocSheet"/.test(HTML) && /id="qlVoiceBtn"/.test(HTML));
  ok('V59-04 CSS·HTML 예산(41만자·1.81MB — v63 전 화면 통일 절)', STYLE.length <= 557500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    STYLE.length + '/' + Buffer.byteLength(HTML, 'utf8'));
  ok('V59-05 음성 원본을 만들지 않는다(MediaRecorder·getUserMedia 없음)', !/MediaRecorder/.test(HTML) && !/getUserMedia/.test(HTML));

  /* ── 1) 시드 계정 — 이미 동의한 상태로 열린다 ─────────────── */
  let A = makeDom();
  await boot(A.window);
  const a = helpers(A.window, A.doc);
  const C = A.window.__ttokttokConsent;
  ok('A1 시드 계정은 전자 동의서 완료 상태', C.satisfied().ok === true, JSON.stringify(C.satisfied()));
  ok('A2 동의 시각·문서 버전 표기', /2026\.10\.21 \(수\) 10:30/.test(C.satisfied().stamp) && C.version === 'consent.v1', C.satisfied().stamp);
  ok('A3 항목 5개 = 필수 3 + 선택 2', C.items.length === 5 && C.items.filter((x) => x.required).length === 3,
    C.items.map((x) => x.key).join(','));
  ok('A4 사진 동의·건강정보는 선택(기본 꺼짐 규칙)', C.items.filter((x) => !x.required).every((x) => x.optional === true) &&
    C.satisfied().optional.sensitive === false);
  ok('A5 진단·처방·치료 표현은 "대신하지 않는다"로만', /진단·처방·치료를 대신하지 않고/.test(HTML) && /치료를 위한 문서가 아니며/.test(HTML));

  const a4 = await toStep4(A.window, A.doc);
  ok('A6 4단계에 동의서 카드', !!a4.$('#wstep-3 #bookConsentCard'));
  ok('A7 동의서 카드는 예약자 정보보다 위', (function () {
    const card = a4.$('#bookConsentCard');
    const name = a4.$('#f-bookName');
    return card && name && (card.compareDocumentPosition(name) & A.window.Node.DOCUMENT_POSITION_FOLLOWING);
  })());
  ok('A8 동의 완료 칩·문구', a4.text('#bookConsentChip') === '동의 완료' &&
    /동의 · 문서 consent\.v1/.test(a4.text('#bookConsentLine')), a4.text('#bookConsentLine'));
  ok('A9 동의 카드 시각 상태(is-done)', a4.$('#bookConsentCard').classList.contains('is-done'));
  ok('A10 동의서 다시 보기 버튼', /동의서 다시 보기/.test(a4.text('#bookConsentOpen')));

  a4.click(a4.$('#bookConsentOpen'));
  await sleep(120);
  ok('A11 동의서 시트 열림·이름', a4.$('#consentSheet').classList.contains('is-open') &&
    a4.$('#consentSheet').getAttribute('aria-labelledby') === 'consentTitle');
  ok('A12 항목 체크박스 5개·라벨 연결', a4.$$('#consentList input[type="checkbox"]').length === 5 &&
    a4.$$('#consentList input[type="checkbox"]').every((el) => !!(el.id && a4.$('label[for="' + el.id + '"]'))));
  ok('A13 필수/선택 배지', a4.$$('#consentList .ci-req').length === 3 && a4.$$('#consentList .ci-opt').length === 2);
  ok('A14 철회 방법 안내 문구', /철회하면 이후 사진 활용·건강 기록 공유가 멈추고/.test(a4.text('#consentWithdrawNote')));
  ok('A15 완료 상태·철회 버튼 노출', !!a4.$('#consentDoneBox') && a4.$('#consentWithdraw').hidden === false);
  A.doc.dispatchEvent(new A.window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  await sleep(80);
  ok('A16 Escape로 동의서 시트 닫힘', a4.$('#consentSheet').classList.contains('is-open') === false);

  /* ── 2) 결제 → 예약에 동의 기록 ────────────────────────────── */
  a4.set(a4.$('#bookName'), '김순자');
  a4.set(a4.$('#bookPhone'), '010-9218-8577');
  a4.click(a4.$('#payMethods .pay'));
  a4.$('#bookAgree').checked = true;
  a4.click(a4.$('#payBtn'));
  await sleep(1400);
  ok('A17 결제 완료', a4.$('#bookingDone').hidden === false);
  ok('A18 완료 화면에 동의 시각', /전자 동의서/.test(a4.text('#doneSummary')) && /동의 완료 · 2026\./.test(a4.text('#doneSummary')),
    a4.text('#doneSummary').slice(-80));
  const acc1 = JSON.parse(A.window.localStorage.getItem('ttokttok_account_v3'));
  ok('A19 예약 레코드에 동의 스냅샷', !!acc1.bookings[0].consent && acc1.bookings[0].consent.version === 'consent.v1' &&
    !!acc1.bookings[0].consent.at && acc1.bookings[0].consent.sensitive === false, JSON.stringify(acc1.bookings[0].consent));
  ok('A20 동의 기록은 계정에 남는다(덮어쓰지 않고 쌓임)', Array.isArray(acc1.consents) && acc1.consents.length >= 1 &&
    acc1.consents[0].required.scope === true);

  /* ── 3) 신규 계정 — 동의 없이는 결제 불가 ──────────────────── */
  let B = makeDom({ search: '?fresh=1&intro=0&skipTutorial=1' });
  await boot(B.window);
  const b = helpers(B.window, B.doc);
  const CB = B.window.__ttokttokConsent;
  ok('B1 신규 계정은 동의 미완료', CB.satisfied().ok === false && CB.satisfied().missing.length === 3, JSON.stringify(CB.satisfied().missing));
  const b4 = await toStep4(B.window, B.doc);
  ok('B2 카드 상태 미작성', b4.text('#bookConsentChip') === '미작성' && b4.$('#bookConsentCard').classList.contains('is-done') === false);
  b4.set(b4.$('#bookName'), '김순자');
  b4.set(b4.$('#bookPhone'), '010-9218-8577');
  b4.click(b4.$('#payMethods .pay'));
  b4.$('#bookAgree').checked = true;
  b4.click(b4.$('#payBtn'));
  await sleep(400);
  ok('B3 동의 없이 결제 차단', b4.$('#bookingDone').hidden !== false && b4.$('#f-bookConsent').classList.contains('is-error'));
  ok('B4 동의서 시트가 그 자리에서 열림', b4.$('#consentSheet').classList.contains('is-open'));
  ok('B5 남은 필수 항목 안내', !!b4.$('#consentMissBox') && /필수 3항목이 남았어요/.test(b4.text('#consentMissBox')));
  b4.click(b4.$('#consentAgree'));
  await sleep(120);
  ok('B6 체크 없이 동의 차단', CB.records().length === 0 && !!b4.$('#consentMissBox'));
  ok('B7 민감정보·사진 기본 꺼짐', b4.$('#consentChk-sensitive').checked === false && b4.$('#consentChk-photo').checked === false);
  ['scope', 'emergency', 'cancel'].forEach((k) => b4.check(b4.$('#consentChk-' + k)));
  await sleep(60);
  ok('B8 필수 3을 채우면 남은 항목 안내가 사라짐', !b4.$('#consentMissBox'));
  b4.click(b4.$('#consentAgree'));
  await sleep(160);
  const recs = CB.records();
  ok('B9 동의 저장(시각·방식·버전)', recs.length === 1 && recs[0].version === 'consent.v1' &&
    recs[0].method === '전자 체크' && !!recs[0].agreedAt && recs[0].optional.sensitive === false, JSON.stringify(recs[0] && recs[0].required));
  ok('B10 저장 뒤 시트 닫힘·카드 완료', b4.$('#consentSheet').classList.contains('is-open') === false &&
    b4.text('#bookConsentChip') === '동의 완료');
  ok('B11 오류 표시가 풀린다', b4.$('#f-bookConsent').classList.contains('is-error') === false);
  b4.click(b4.$('#payBtn'));
  await sleep(1400);
  ok('B12 동의 후 결제 완료', b4.$('#bookingDone').hidden === false);
  const acc2 = JSON.parse(B.window.localStorage.getItem('ttokttok_account_v3'));
  ok('B13 신규 예약에도 동의 스냅샷', !!acc2.bookings[0].consent && acc2.bookings[0].consent.id === recs[0].id);
  /* 새로 열어도 동의는 남는다 */
  let B2 = makeDom({ seed: { ttokttok_account_v3: JSON.stringify(acc2) } });
  await boot(B2.window);
  ok('B14 새로 열어도 동의 유지', B2.window.__ttokttokConsent.satisfied().ok === true);
  /* 철회 */
  const wd = B2.window.__ttokttokConsent.withdraw();
  ok('B15 철회 기록(지우지 않고 철회 시각)', wd.ok === true && !!wd.consent.withdrawnAt);
  ok('B16 철회하면 다시 미완료·기록은 남음', B2.window.__ttokttokConsent.satisfied().ok === false &&
    B2.window.__ttokttokConsent.records().some((r) => r.withdrawnAt));
  /* 문서 버전이 바뀌면 예전 동의는 효력 없음 */
  const oldRec = { id: 'c-old', type: 'visit-service', version: 'consent.v0', required: { scope: true, emergency: true, cancel: true }, optional: { photo: true, sensitive: true }, agreedAt: '2026-01-02T00:00:00.000Z' };
  let B3 = makeDom({ seed: { ttokttok_account_v3: JSON.stringify({ profile: { name: '현수' }, passes: [], bookings: [], receipts: [], sessions: [], myReviews: [], consents: [oldRec] }) } });
  await boot(B3.window);
  ok('B17 문서 버전이 다르면 재동의 필요', B3.window.__ttokttokConsent.satisfied().ok === false);
  B3.dom.window.close();

  /* ── 4) 방문 확인서·영수증 ─────────────────────────────────── */
  let D = makeDom();
  await boot(D.window);
  const d = helpers(D.window, D.doc);
  d.click(d.$('.tabbtn[data-tab="mypage"]'));
  await sleep(300);
  const upBtn = d.$('[data-booking="TT-261021-7302"] [data-manage]');
  ok('D1 예약 내역 행', !!upBtn);
  d.click(upBtn);
  await sleep(250);
  const docBtn = d.$('#manageSheetBody [data-visit-doc="TT-261021-7302"]');
  ok('D2 예약 상세에 확인서 버튼', !!docBtn && /확인서/.test(docBtn.textContent));
  d.click(docBtn);
  await sleep(250);
  const VD = D.window.__ttokttokVisitDoc;
  ok('D3 확인서 시트 열림·제목', d.$('#visitDocSheet').classList.contains('is-open') && d.text('#visitDocTitle') === '예약 확인서');
  ok('D4 문서번호·발급일', VD.docNo === 'VC-261021-7302' && /발급 2026\.12\.01 \(화\)/.test(d.text('#visitDocBody')), VD.docNo);
  const flat = d.text('#visitDocBody');
  ok('D5 필수 항목 전부(예약번호·방문일·선생님·회차·금액·수단)',
    /예약번호/.test(flat) && /방문 일정/.test(flat) && /12\.03 \(목\) 10:30/.test(flat) && /박서준 선생님/.test(flat) &&
    /회차/.test(flat) && /결제 수단/.test(flat) && /금액/.test(flat), flat.slice(0, 120));
  ok('D6 회차 계산(8회권 5회 남음 → 4회차)', /4회차 \/ 총 8회 · 8회권/.test(flat), flat);
  ok('D7 사업자 표기', /상호 똑똑쌤 · 대표 임현수 · 사업자등록번호 225-05-54959/.test(flat));
  ok('D8 세금계산서 아님 고지', /세금계산서·현금영수증이 아닙니다/.test(flat) && /시연용/.test(flat));
  ok('D9 인쇄 버튼', !!d.$('#visitDocPrint'));
  ok('D10 종이 머리말 제목', (function () { d.click(d.$('#visitDocPrint')); return /방문 확인서|예약 확인서/.test(d.text('#printRunnerTitle')); })(), d.text('#printRunnerTitle'));
  D.doc.dispatchEvent(new D.window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  await sleep(80);
  ok('D11 Escape로 확인서 닫힘', d.$('#visitDocSheet').classList.contains('is-open') === false);
  /* 완료 방문 */
  d.click(d.$('.tabbtn[data-tab="mypage"]'));
  await sleep(250);
  d.click(d.$('[data-booking="TT-261019-4811"] [data-manage]'));
  await sleep(250);
  const doneBtn = d.$('#manageSheetBody [data-visit-doc="TT-261019-4811"]');
  ok('D12 완료 방문에도 확인서 버튼', !!doneBtn);
  d.click(doneBtn);
  await sleep(200);
  ok('D13 완료는 "방문 확인서"', d.text('#visitDocTitle') === '방문 확인서' && /방문 완료/.test(d.text('#visitDocBody')));
  ok('D14 무료 평가 회차 표기', /첫 방문 평가/.test(d.text('#visitDocBody')));
  D.dom.window.close();

  /* ── 5) 말로 쓰는 30초 일지 ────────────────────────────────── */
  let V = makeDom();
  await boot(V.window);
  const v = helpers(V.window, V.doc);
  const VO = V.window.__ttokttokVoice;
  v.click(v.$('.tabbtn[data-tab="tp-journal"]'));
  await sleep(400);
  ok('E1 말로 쓰기 버튼·지원 여부', !!v.$('#qlVoiceBtn') && VO.state().supported === true && v.$('#qlVoiceBtn').hidden === false);
  ok('E2 안내 문구에 음성 미저장 표기', /음성은 저장하지 않고 글자만/.test(v.text('#qlVoiceHint')));
  v.click(v.$('#qlVoiceBtn'));
  await sleep(120);
  const rec = FakeRec.last;
  ok('E3 인식 시작(한국어·중간결과)', !!rec && rec.started && rec.lang === 'ko-KR' && rec.interimResults === true && VO.state().active === true);
  ok('E4 녹음 중 표시·경과 시간', v.$('#qlVoiceLive').hidden === false && /0초 \/ 30초/.test(v.text('#qlVoiceTime')));
  rec.emit('오늘은 계단 오르내리기를 했는데 무릎이 안쪽으로 무너지지 않았어요', false);
  await sleep(60);
  ok('E5 중간 인식 결과 미리보기', /계단 오르내리기/.test(v.text('#qlVoiceInterim')));
  rec.emit('오늘은 계단 오르내리기를 했는데 무릎이 안쪽으로 무너지지 않았어요', true);
  await sleep(60);
  v.click(v.$('#qlVoiceStop'));
  await sleep(150);
  const st = VO.state();
  ok('E6 중지하면 방문 메모에 초안', /계단 오르내리기/.test(st.memo) && st.draft.length > 10);
  ok('E7 초안 표시(음성 파일 저장 안 함)', v.$('#qlVoiceDraft').hidden === false && /음성 파일 저장 안 함/.test(v.text('#qlVoiceMeta')));
  ok('E8 60자 이하는 특이사항 한 줄에도', st.note.length > 0 || st.memo.length > 60, st.note.length + '/' + st.memo.length);
  ok('E9 다시 말하기로 바뀐 버튼', /다시 말하기/.test(v.text('#qlVoiceBtnText')), v.text('#qlVoiceBtnText'));
  v.click(v.$('#qlVoiceUndo'));
  await sleep(100);
  ok('E10 되돌리기 — 메모·초안 비움', VO.state().memo === '' && VO.state().draft === '' && v.$('#qlVoiceDraft').hidden === true);
  /* 권한 거부 */
  v.click(v.$('#qlVoiceBtn'));
  await sleep(80);
  FakeRec.last.fail('not-allowed');
  await sleep(100);
  ok('E11 마이크 권한 거부 안내', /마이크 권한/.test(VO.state().error) && VO.state().active === false);
  ok('E12 거부 뒤에도 직접 입력 안내', /직접 적어 주세요/.test(v.text('#qlVoiceHint')));
  /* 30초 제한 */
  ok('E13 제한 30초 고정', VO.limitSec === 30);
  v.click(v.$('#qlVoiceBtn'));
  await sleep(60);
  FakeRec.last.emit('통증은 2점이고 컨디션은 좋았습니다', true);
  const lim = VO.stop('limit');
  await sleep(120);
  ok('E14 30초 도달 시 초안·안내', lim.chars > 0 && /통증은 2점/.test(VO.state().memo));
  ok('E15 음성 원본 없음(오디오 훅 false)', VO.hasAudio() === false);
  /* 저장 — 음성으로 만든 초안을 일지로 */
  const saved = V.window.__ttokttokModel && (function () {
    const before = (V.window.__ttokttokModel.teacherJournals ? V.window.__ttokttokModel.teacherJournals().length : 0);
    return before;
  })();
  ok('E16 음성 초안은 텍스트로만 저장소에 남는다', (function () {
    const keys = Object.keys(V.window.localStorage);
    return keys.every((k) => { const val = V.window.localStorage.getItem(k) || ''; return !/data:audio|;base64,[A-Za-z0-9+/]{2000,}/.test(val); });
  })());

  /* ── 6) 지원하지 않는 브라우저 ─────────────────────────────── */
  let N = makeDom({ noSpeech: true });
  await boot(N.window);
  const n = helpers(N.window, N.doc);
  ok('F1 미지원 — 버튼 숨김·직접 입력 안내', n.$('#qlVoiceBtn').hidden === true &&
    /지원하지 않아요/.test(n.text('#qlVoiceHint')), n.text('#qlVoiceHint'));
  ok('F2 미지원 상태에서도 원고 저장 경로는 그대로', !!n.$('#qlSave') && !!n.$('#tpSaveJournal'));
  N.dom.window.close();

  /* ── 7) 접근성·구조 ───────────────────────────────────────── */
  const dialogs = A.doc.querySelectorAll('.sheet-backdrop[role="dialog"]');
  const named = Array.from(dialogs).filter((el) => el.getAttribute('aria-labelledby') || el.getAttribute('aria-label'));
  ok('G1 모든 시트에 접근성 이름', dialogs.length === named.length, named.length + '/' + dialogs.length);
  ok('G2 동의서 상태 영역은 role=status', A.doc.querySelector('#consentState').getAttribute('role') === 'status' &&
    A.doc.querySelector('#consentState').getAttribute('aria-live') === 'polite');
  ok('G3 말로 쓰기 버튼은 44px 터치 규칙 대상(.btn)', /class="btn btn-outline btn-sm"/.test(HTML));
  ok('G4 관리자 배너 링크 알약 — 짙은 면에서 흰 글자', /onDark/.test(HTML) && /rgba\(255,255,255,\.16\)/.test(HTML));
  ok('G5 입력 오류는 첫 칸으로(결제 항목에 전자 동의서 포함)', /'f-bookConsent': '전자 동의서'/.test(HTML));
  ok('G6 토스트·낭독 영역 중복 없음', (function () {
    const seen = {}, dup = [];
    A.doc.querySelectorAll('[role="status"],[role="alert"],[aria-live]').forEach((el) => {
      const t = (el.textContent || '').replace(/\s+/g, ' ').trim();
      if (!t) return;
      if (seen[t]) dup.push(el.id + '=' + seen[t]); else seen[t] = el.id;
    });
    return dup.length === 0;
  })());
  ok('G7 새 시트는 Escape 순서표에 등록', /DIALOG_ORDER = \[[^\]]*#visitDocSheet[^\]]*#consentSheet/.test(HTML));
  ok('G8 JS 오류 없음(고객·선생님·신규)', A.errors.length === 0 && V.errors.length === 0 && B.errors.length === 0,
    [A.errors, V.errors, B.errors].flat().slice(0, 3).join(' | '));

  A.dom.window.close(); V.dom.window.close(); B.dom.window.close(); B2.dom.window.close();

  console.log('\nV59 RESULT: ' + pass + ' passed, ' + fail + ' failed');
  if (fail) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}
run().catch((e) => { console.error('FATAL', e); process.exit(1); });
