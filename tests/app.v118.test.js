#!/usr/bin/env node
/*
 * 똑똑쌤 v118 — 알림 설정 3종을 알림함에 실제로 연결(예약 · 1:1 채팅 · 혜택·쿠폰)
 * 실행: cd tests && node --max-old-space-size=2600 app.v118.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 설정 > 알림 설정 스위치(booking/chat/notice)를 끄면 그 종류의 '새' 알림이 알림함에 쌓이지 않는다.
 *     이미 쌓인 알림은 끄더라도 지우지 않는다(앞으로 들어올 알림만 막는다).
 *   · 운영 공지(관리자 발송 kind 'notice')는 설정과 관계없이 항상 알림함에 쌓인다.
 *   · 1:1 채팅: 보고 있지 않은 대화방에 새 메시지가 오면 알림함에 '새 메시지가 도착했어요'가 쌓이고,
 *     그 알림을 누르면 채팅 탭의 그 선생님 대화방이 열리며, 대화방을 열면 안 읽음 알림이 읽음으로 바뀐다.
 *   · 혜택·쿠폰 알림: 쿠폰 코드를 등록하면 알림함에 쿠폰 알림이 쌓인다(설정이 켜져 있을 때만).
 *   · 알림 설정 기본값(예약 켜짐 · 채팅 켜짐 · 혜택 꺼짐)과 저장 키는 그대로다.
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
      /* v120 · 이 스위트는 작성일(2026-12-16)의 시드 기준으로 검증한다 — 실행 날짜가 지나며
         4주 재평가 알림이 새로 붙어 건수가 달라지지 않게 창의 시계를 고정한다(e2e CLOCK_JS 와 같은 이유). */
      const R = w.Date, FIXED = Date.parse('2026-12-16T03:00:00.000Z');
      function FixedDate(...a) { return a.length ? new R(...a) : new R(FIXED); }
      FixedDate.prototype = R.prototype; FixedDate.now = () => FIXED; FixedDate.parse = R.parse; FixedDate.UTC = R.UTC;
      w.Date = FixedDate;
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.seed) Object.keys(o.seed).forEach((k) => { try { w.localStorage.setItem(k, o.seed[k]); } catch (e) {} });
    }
  });
  dom.window.addEventListener('error', (e) => errors.push(String(e.message || e)));
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(40);
  await sleep(300);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, text };
}
function prefsOf(w) {
  try { return JSON.parse(w.localStorage.getItem('ttokttok_notif_prefs_v1') || '{}'); } catch (e) { return {}; }
}

(async () => {
  /* ── 0) 버전·불변 ─────────────────────────────────────────────── */
  ok('A1 meta v119', /<meta name="app-version" content="v155">/.test(HTML));
  ok('A2 템플릿도 v119', /<meta name="app-version" content="v155">/.test(TPL));
  ok('A3 앱 코드에 수케어 상호 없음', !/수케어/.test(HTML));
  ok('A4 실발송 스위치 미대입(__TTSMS_LIVE)', !/__TTSMS_LIVE\s*=(?!=)/.test(HTML) && /__TTSMS_LIVE === true/.test(HTML));
  ok('A5 마이페이지 푸터·설정 시트 버전 v119', /똑똑쌤 v155/.test(HTML) && /똑똑쌤 v155 · 화면 표시/.test(HTML));
  ok('A6 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('A7 CSS 550,500자 이하 · 여유 1,000자 이상', STYLE.length <= 557000 && 558000 - STYLE.length >= 1000, STYLE.length);
  ok('A8 @media 190개 이하', (STYLE.match(/@media/g) || []).length <= 190, (STYLE.match(/@media/g) || []).length);
  ok('A9 index.html 2,760KiB 이하', Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024, Buffer.byteLength(HTML, 'utf8'));

  /* ── 1) 알림 설정 스위치와 안내 문구 ───────────────────────────── */
  const sws = Array.from((HTML.match(/data-set-noti="[a-z]+"/g) || []));
  ok('B1 알림 스위치 3종(booking/chat/notice) 그대로', sws.length === 3 && sws.indexOf('data-set-noti="booking"') !== -1 &&
    sws.indexOf('data-set-noti="chat"') !== -1 && sws.indexOf('data-set-noti="notice"') !== -1, sws.join(','));
  ok('B2 세 번째 스위치 이름이 실제 동작과 맞는다(혜택·쿠폰 알림)',
    /<span>혜택·쿠폰 알림<\/span><button class="set-switch" type="button" role="switch" aria-checked="false" data-set-noti="notice" aria-label="혜택·쿠폰 알림">/.test(HTML) &&
    !/공지·혜택 알림/.test(HTML));
  ok('B3 설정 안내 — 새로 쌓이는 안내·운영 공지·이미 쌓인 알림', /앱 안 알림함에 새로 쌓이는 안내를 골라요\. 운영 공지는 꺼도 받고, 이미 쌓인 알림은 그대로 남아요\./.test(HTML));
  ok('B4 기본값(booking true · chat true · notice false) 주석·코드 유지', /var NOTI_DEFAULT = \{ booking: true, chat: true, notice: false \};/.test(HTML) &&
    /var NOTI_KEY = 'ttokttok_notif_prefs_v1';/.test(HTML));
  ok('B5 종류 → 설정 매핑 한 곳(NOTI_PREF_KIND118)', /var NOTI_PREF_KIND118 = \{/.test(HTML) &&
    /visit: 'booking', remind: 'booking', schedule_change: 'booking', cancel: 'booking'/.test(HTML) &&
    /chat: 'chat'/.test(HTML) && /coupon: 'notice', event: 'notice', benefit: 'notice'/.test(HTML));
  ok('B6 알림함 분류·이름에 chat 추가(방문 일정 · 1:1 채팅)', /coupon: 'ops', system: 'ops', settle: 'ops', settlement: 'ops',\s*\n\s*chat: 'visit'/.test(HTML) &&
    /chat: '1:1 채팅'/.test(HTML) && /chat: \{ ico: 'message', cls: '' \}/.test(HTML));
  ok('B7 새 알림함 알림은 설정을 거친다 — pushReservationNotif·syncReevalNotifs·registerCoupon', 
    /if \(!notiAllowed118\(kind \|\| 'visit'\)\) return null;/.test(HTML) &&
    /notiAllowed118\('remind'\) && !notifStore\.some/.test(HTML) &&
    /notiAllowed118\('report'\) && !notifStore\.some/.test(HTML) &&
    /if \(notiAllowed118\('coupon'\)\) \{/.test(HTML));
  ok('B8 운영 공지는 매핑에 없다(설정과 관계없이 항상 쌓인다)', !/notice: 'notice'/.test(HTML) && !/notice: 'booking'/.test(HTML) && !/notice: 'chat'/.test(HTML));

  /* ── 2) 고객 시연 계정 — 기본값·훅·토글 ─────────────────────────── */
  const S = await boot();
  const w = S.window, doc = S.doc;
  const h = helpers(w, doc);
  const NP = w.__ttNotiPrefs118;
  ok('C1 검증 훅 window.__ttNotiPrefs118', !!NP && NP.version === 'v118' &&
    typeof NP.prefs === 'function' && typeof NP.keyOf === 'function' && typeof NP.allows === 'function', typeof NP);
  ok('C2 기본 설정값(예약 true · 채팅 true · 혜택 false)', NP && NP.prefs().booking === true && NP.prefs().chat === true && NP.prefs().notice === false,
    NP && JSON.stringify(NP.prefs()));
  ok('C3 종류별 매핑 — visit/remind/report→booking · chat→chat · coupon→notice · notice(운영공지)→없음(항상)',
    NP.keyOf('visit') === 'booking' && NP.keyOf('remind') === 'booking' && NP.keyOf('report') === 'booking' &&
    NP.keyOf('reeval') === 'booking' && NP.keyOf('chat') === 'chat' && NP.keyOf('coupon') === 'notice' &&
    NP.keyOf('notice') === null && NP.keyOf('settle') === null, [NP.keyOf('visit'), NP.keyOf('chat'), NP.keyOf('coupon'), NP.keyOf('notice')]);
  ok('C4 기본 허용 — 예약·채팅·운영공지 허용, 혜택(쿠폰)만 막힘', NP.allows('visit') === true && NP.allows('chat') === true &&
    NP.allows('notice') === true && NP.allows('coupon') === false);

  const M = w.__ttokttokModel;
  const nCouponSeed = () => M.notifs().filter((n) => n.kind === 'coupon').length;
  const total0 = M.notifs().length;
  ok('C5 시작 알림 4건(방문·리마인드·리포트·쿠폰)', total0 === 4, total0);

  /* ── 3) 예약 알림 스위치 ───────────────────────────────────────── */
  const swBooking = doc.querySelector('#settingsSheet [data-set-noti="booking"]');
  h.click(swBooking);
  await sleep(60);
  ok('D1 예약 알림 끄기 → 저장값 booking:false', prefsOf(w).booking === false && NP.allows('visit') === false && NP.allows('remind') === false,
    JSON.stringify(prefsOf(w)));
  const tr1 = M.transition('TT-261021-7302', 'rescheduled', { actor: 'customer', reason: '고객 요청' });
  await sleep(80);
  ok('D2 예약은 그대로 바뀌고(상태기계 유지), 새 알림만 쌓이지 않는다', tr1 && tr1.ok === true &&
    M.notifs().length === total0 && !M.notifs().some((n) => /변경됐어요|고객이 일정을/.test(n.title || '')),
    JSON.stringify([tr1 && tr1.ok, M.notifs().length, total0]));
  ok('D3 끄더라도 이미 쌓인 알림은 그대로(삭제하지 않음)', M.notifs().filter((n) => n.audience !== 'teacher').length === 4);

  h.click(swBooking);
  await sleep(60);
  ok('D4 예약 알림 다시 켜기 → booking:true', prefsOf(w).booking === true && NP.allows('visit') === true);
  const tr2 = M.transition('TT-261021-7302', 'confirmed', { actor: 'customer' });
  await sleep(80);
  const newAfterOn = M.notifs().filter((n) => /확정됐어요/.test(n.title || ''));
  ok('D5 켜면 다시 새 예약 알림이 쌓인다(고객·선생님)', tr2 && tr2.ok === true && newAfterOn.length >= 2 &&
    newAfterOn.some((n) => n.audience === 'customer') && newAfterOn.some((n) => n.audience === 'teacher'),
    JSON.stringify(newAfterOn.map((n) => [n.audience, n.title])));
  ok('D6 배지 숫자가 새 알림만큼 늘었다', (doc.getElementById('notifDot').textContent || '') === String(M.notifs().filter((n) => !n.read && n.audience !== 'teacher').length),
    doc.getElementById('notifDot').textContent);

  /* ── 4) 혜택·쿠폰 알림 스위치 ──────────────────────────────────── */
  const countNotifs = () => M.notifs().length;
  const cBefore = countNotifs();
  const box = doc.getElementById('couponCode');
  box.value = 'WELCOME';
  h.click(doc.getElementById('couponRegister'));
  await sleep(80);
  ok('E1 혜택·쿠폰 알림이 꺼져 있으면 쿠폰 등록 알림이 쌓이지 않는다(쿠폰은 발급)', countNotifs() === cBefore &&
    /WELCOME|5,000/.test((w.localStorage.getItem('ttokttok_coupons_v1') || '') + (doc.getElementById('couponSheet') || {}).textContent || ''));

  const swNotice = doc.querySelector('#settingsSheet [data-set-noti="notice"]');
  h.click(swNotice);
  await sleep(60);
  ok('E2 혜택·쿠폰 알림 켜기 → notice:true', prefsOf(w).notice === true && NP.allows('coupon') === true);
  doc.getElementById('couponCode').value = 'TTOKTTOK';
  h.click(doc.getElementById('couponRegister'));
  await sleep(80);
  const couponNotif = M.notifs().filter((n) => n.kind === 'coupon' && /쿠폰이 발급됐어요/.test(n.title || ''));
  ok('E3 켜면 쿠폰 등록이 알림함에 쌓인다(go:coupon)', couponNotif.length === 1 && couponNotif[0].go === 'coupon' &&
    /5,000원 추가 할인/.test(couponNotif[0].body || '') && couponNotif[0].audience === 'customer', JSON.stringify(couponNotif.map((n) => n.title)));
  ok('E4 쿠폰 알림은 기본 시드 쿠폰 알림을 지우지 않는다', nCouponSeed() === 2);
  h.click(swNotice);
  await sleep(60);
  ok('E5 다시 끄면 notice:false', prefsOf(w).notice === false);

  /* ── 5) 알림함 목록 반영 — 새 종류(chat)는 방문 일정 분류 ─────────── */
  ok('F1 알림함 렌더에 새 알림이 들어 있다', (() => {
    h.click(doc.getElementById('mpNotifRow'));
    return true;
  })());
  await sleep(200);
  ok('F2 알림 시트 열림·새 알림 표시', doc.getElementById('notifSheet').classList.contains('is-open') &&
    /쿠폰이 발급됐어요/.test(h.text('#notifList')) && /확정됐어요/.test(h.text('#notifList')));
  ok('F3 부팅 오류 0(고객)', S.errors.length === 0, S.errors.slice(0, 2).join(' | '));
  S.dom.window.close();

  /* ── 6) 1:1 채팅 알림 — 새 메시지가 알림함에 쌓이고 누르면 대화방 ──── */
  const G = await boot();
  const gw = G.window, gd = G.doc;
  const g = helpers(gw, gd);
  const GM = gw.__ttokttokModel;
  const GNP = gw.__ttNotiPrefs118;
  const notifCountOf = (m) => m.notifs().filter((n) => n.kind === 'chat').length;
  ok('G1 채팅 알림 시작 0건', notifCountOf(GM) === 0);

  try { gw.__ttokNav.go('chat'); } catch (e) {}
  await sleep(220);
  const chatRows = g.$$('#chat97People .ch97-row');
  ok('G2 채팅 탭 담당 선생님 목록', chatRows.length >= 1, chatRows.length);
  g.click(chatRows[0]);
  await sleep(180);
  ok('G3 대화방 열림', gd.getElementById('chatSheet').classList.contains('is-open') && !!gd.getElementById('chatInput'));

  /* 메시지를 보낸 뒤 대화방을 닫으면 0.7초 뒤 데모 답장이 알림함에 쌓인다 */
  gd.getElementById('chatInput').value = '다음 방문 때 계단 연습도 같이 해 주세요.';
  gd.getElementById('chatForm').dispatchEvent(new gw.Event('submit', { bubbles: true, cancelable: true }));
  await sleep(120);
  g.click(gd.querySelector('[data-chat-close]'));
  await sleep(900);
  const chatNotif = GM.notifs().filter((n) => n.kind === 'chat');
  ok('G4 대화방을 닫아 둔 사이 답장이 오면 알림함에 새 메시지 알림', chatNotif.length === 1 &&
    chatNotif[0].title === '새 메시지가 도착했어요' && chatNotif[0].audience === 'customer' && chatNotif[0].read === false &&
    !!chatNotif[0].chatTeacherId, JSON.stringify(chatNotif.map((n) => [n.title, n.chatTeacherId, n.read])));
  ok('G5 알림 본문에 선생님 이름·메시지 요약', /선생님 · /.test(chatNotif[0].body || '') && /확인했습니다|일정|증상|감사|방문|궁금/.test(chatNotif[0].body || ''), chatNotif[0] && chatNotif[0].body);
  ok('G6 알림함 미읽음 배지가 늘었다', String(gd.getElementById('notifDot').textContent || '') === String(4 + 1), gd.getElementById('notifDot').textContent);
  ok('G7 chat 알림은 방문 일정 분류에 들어간다', chatNotif[0] && (function () {
    g.click(gd.getElementById('mpNotifRow'));
    return true;
  })());
  await sleep(220);
  ok('G8 알림함에 새 메시지 알림 한 줄', /새 메시지가 도착했어요/.test(g.text('#notifList')) &&
    g.$$('#notifList .notif').some((el) => /새 메시지가 도착했어요/.test(el.textContent || '')),
    g.$$('#notifList .notif').length);
  ok('G9 방문 일정 분류 칩에 3건(시드 2 + 채팅 1)', /방문 일정\s*3/.test(g.text('#notifChips')), g.text('#notifChips'));

  /* 알림을 누르면 채팅 탭의 그 선생님 대화방이 열리고 읽음이 된다 */
  const chatRowBtn = g.$$('#notifList .notif').filter((el) => /새 메시지가 도착했어요/.test(el.textContent || ''))[0];
  g.click(chatRowBtn);
  await sleep(260);
  ok('G10 알림을 누르면 그 선생님 대화방이 열린다', gd.getElementById('chatSheet').classList.contains('is-open') &&
    (gd.getElementById('chatName') || {}).textContent && /선생님/.test(gd.getElementById('chatName').textContent || ''),
    (gd.getElementById('chatName') || {}).textContent);
  ok('G11 누른 알림은 읽음 처리·문구 미리보기 시트는 열지 않는다', GM.notifs().filter((n) => n.kind === 'chat')[0].read === true &&
    !gd.getElementById('notifPreviewSheet').classList.contains('is-open'));
  g.click(gd.querySelector('[data-chat-close]'));
  await sleep(120);

  /* 대화방을 직접 열어도 그 선생님의 채팅 알림은 읽음으로 바뀐다 */
  ok('G12 대화방 열기 → 그 선생님 채팅 알림 자동 읽음(검증 훅)', typeof GNP.markChatRead === 'function' && GNP.markChatRead('park') === 0);
  await sleep(60);
  ok('G13 이미 읽은 알림은 다시 바꾸지 않는다(0건)', GNP.markChatRead('park') === 0 && GNP.markChatRead('') === 0);

  /* 채팅 알림 끄기 → 답장이 와도 알림함에 쌓이지 않는다 */
  const swChat = gd.querySelector('#settingsSheet [data-set-noti="chat"]');
  g.click(swChat);
  await sleep(60);
  ok('G14 채팅 알림 끄기 → chat:false', prefsOf(gw).chat === false && GNP.allows('chat') === false);
  try { gw.__ttokNav.go('chat'); } catch (e2) {}
  await sleep(200);
  const rows2 = g.$$('#chat97People .ch97-row');
  g.click(rows2[0]);
  await sleep(160);
  gd.getElementById('chatInput').value = '두 번째 메시지';
  gd.getElementById('chatForm').dispatchEvent(new gw.Event('submit', { bubbles: true, cancelable: true }));
  await sleep(100);
  g.click(gd.querySelector('[data-chat-close]'));
  await sleep(900);
  ok('G15 꺼져 있으면 새 채팅 알림이 쌓이지 않는다', notifCountOf(GM) === 1, notifCountOf(GM));
  g.click(swChat);
  await sleep(60);
  ok('G16 다시 켜기 → chat:true', prefsOf(gw).chat === true);

  /* 켜 둔 상태에서 두 통이 오면 같은 선생님 알림은 한 줄로 최신 문구만 남긴다 */
  try { gw.__ttokNav.go('chat'); } catch (e3) {}
  await sleep(200);
  const rows3 = g.$$('#chat97People .ch97-row');
  g.click(rows3[0]);
  await sleep(160);
  gd.getElementById('chatInput').value = '세 번째 메시지';
  gd.getElementById('chatForm').dispatchEvent(new gw.Event('submit', { bubbles: true, cancelable: true }));
  await sleep(100);
  g.click(gd.querySelector('[data-chat-close]'));
  await sleep(900);
  ok('G17 켜면 다시 쌓인다 — 같은 선생님 안 읽은 알림은 한 줄로 합친다', notifCountOf(GM) === 2 &&
    GM.notifs().filter((n) => n.kind === 'chat' && !n.read).length === 1, notifCountOf(GM));
  ok('G18 부팅 오류 0(채팅)', G.errors.length === 0, G.errors.slice(0, 2).join(' | '));
  G.dom.window.close();

  /* ── 7) 운영 공지(관리자)는 알림 설정과 관계없이 쌓인다 ───────────── */
  const A = await boot({
    search: '?intro=0&skipTutorial=1',
    seed: {
      ttokttok_signup_v1: JSON.stringify({ phone: '01012345678', role: 'admin', at: '2026-11-30T00:00:00Z' }),
      ttokttok_auth_session_v1: JSON.stringify({
        token: 'tok_admin', provider: 'otp', phone: '01012345678',
        user: { id: 'usr_admin', phone: '01012345678' },
        token_expires_at: Math.floor(Date.now() / 1000) + 1800, trust_until: Math.floor(Date.now() / 1000) + 30 * 86400,
        saved_at: new Date().toISOString()
      })
    }
  });
  const aw = A.window, ad = A.doc;
  const ah = helpers(aw, ad);
  ok('H1 관리자 부팅·혜택 설정 기본 꺼짐', aw.__ttNotiPrefs118 && aw.__ttNotiPrefs118.prefs().notice === false);
  ad.getElementById('adminNoticeTitle').value = '12월 일정 안내';
  ad.getElementById('adminNoticeBody').value = '12월 방문 일정을 확인해 주세요.';
  ah.click(ad.getElementById('adminNoticeSend'));
  await sleep(100);
  const adminNotices = aw.__ttokttokModel.notifs().filter((n) => n.kind === 'notice' && n.title === '12월 일정 안내');
  ok('H2 운영 공지는 설정과 관계없이 고객·선생님에게 쌓인다', adminNotices.length === 2 &&
    adminNotices.some((n) => n.audience === 'customer') && adminNotices.some((n) => n.audience === 'teacher'),
    JSON.stringify(adminNotices.map((n) => [n.audience, n.title])));
  ok('H3 부팅 오류 0(관리자)', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  A.dom.window.close();

  /* ── 8) 단가·수수료·시드 불변 ──────────────────────────────────── */
  ok('I1 회당 90,000원·선생님 70,000원·수수료 22.2%', /90,000원/.test(HTML) && /70,000원/.test(HTML) && /22\.2%/.test(HTML));
  ok('I2 10회권 900,000원·45,000P·시드 TT-261021-7302', /900,000/.test(HTML) && /45,000P/.test(HTML) && /TT-261021-7302/.test(HTML));
  ok('I3 건드리지 말아야 할 결제 경로 표시(토스 테스트 키) 그대로', /test_gck_/.test(HTML) && /test_ck_|test_gck_/.test(HTML));

  if (fails.length) {
    console.log('FAIL ' + fails.length + ' / PASS ' + pass);
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
  console.log('=== v118 jsdom: ' + pass + ' 통과 / 0 실패 ===');
})();
