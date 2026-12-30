// 똑똑쌤 v238 — 설정 전용 화면 (#/settings) · 문토 벤치마크 P0-4 (v239 타이포 슬림)
// 4그룹 풀프레임 리스트: 계정/보안 · 알림/연락 · 약관/개인정보 · 앱 정보(현재 버전 v238)
// 기존 마이의 도움 2버튼·법정 고지·FAQ·탈퇴 경로는 그대로 마이에 남는다(유실 금지).
import { icon } from '../icons.js';
import { BRAND, escHtml } from '../data.js';

export const title = '설정 — 똑똑쌤';

/* 빌드마다 자동 갱신되는 meta app-version 을 그대로 읽는다 */
const appVersion = () => {
  try {
    const m = typeof document !== 'undefined' && document.querySelector('meta[name="app-version"]');
    return (m && m.getAttribute('content')) || 'v242';
  } catch (_) { return 'v242'; }
};

const CHEV = `<span class="chev" aria-hidden="true">${icon('chev-right', { size: 18, stroke: 2 })}</span>`;

function row(label, act, val) {
  return `<button class="set-row" type="button" data-act="${escHtml(act)}">`
    + `<span class="set-label">${escHtml(label)}</span>`
    + (val ? `<span class="set-val">${escHtml(val)}</span>` : '')
    + CHEV + '</button>';
}
function linkRow(label, href, val, extra) {
  return `<a class="set-row" href="${escHtml(href)}"${extra || ''}>`
    + `<span class="set-label">${escHtml(label)}</span>`
    + (val ? `<span class="set-val">${escHtml(val)}</span>` : '')
    + CHEV + '</a>';
}

export function html(ctx) {
  const u = ctx.user();
  const logged = u.loggedIn;
  const kg = u.kakaoGuest;
  const bookings = (ctx.state.bookings || []).filter((b) => b && b.id);
  const bkCount = bookings.filter((b) => b.status !== 'canceled' && b.status !== 'noshow').length;
  const payCount = bookings.filter((b) => b.paymentStatus === 'paid' || Number(b.amount) > 0).length;
  const ver = appVersion();

  const accountRows = [];
  if (logged) {
    accountRows.push(row('내 정보 수정', 'account', u.masked));
    accountRows.push(row('예약 내역', 'bookings', bkCount ? `${bkCount}건` : ''));
    accountRows.push(row('결제 내역 · 영수증', 'payments', payCount ? `${payCount}건` : ''));
    accountRows.push(row('동의 이력 · 전자 동의서', 'consent', ''));
    accountRows.push(row('로그아웃', 'logout', ''));
    accountRows.push(row('회원 탈퇴 · 계정 삭제', 'leave', ''));
    accountRows.push(linkRow('계정 삭제 안내 페이지', 'pages/account-deletion.html', '열기', ' target="_blank" rel="noopener noreferrer"'));
  } else {
    accountRows.push(row(kg ? '카카오 번호 연결' : '로그인', kg ? 'kakaolink' : 'login', '로그인 전'));
    accountRows.push(row('예약 내역', logged ? 'bookings' : (kg ? 'kakaolink' : 'login'), '로그인 후'));
    accountRows.push(row('결제 내역 · 영수증', kg ? 'kakaolink' : 'login', '로그인 후'));
    accountRows.push(row('동의 이력 · 전자 동의서', logged ? 'consent' : (kg ? 'kakaolink' : 'login'), '로그인 후'));
    accountRows.push(linkRow('계정 삭제 안내 페이지', 'pages/account-deletion.html', '열기', ' target="_blank" rel="noopener noreferrer"'));
  }

  const noticeRows = [
    row('알림 설정', 'notiset', ''),
    row('공지사항', 'notices', ''),
    row('자주 묻는 질문 13개', 'gofaq', '검색'),
    linkRow('카카오 채널 문의', BRAND.kakaoUrl, '카카오톡', ' target="_blank" rel="noopener"'),
    /* v242 — FAQ("전화 상담은 운영하지 않아요")와 충돌하던 직행 전화 행을 '전화로 답변받기'(번호 남기면 상담팀이 전화)로 통일 */
    row('전화로 답변받기', 'callback', '번호 남기면 전화드려요'),
  ].join('');

  const legalsRows = [
    row('취소·환불 정책', 'policy', ''),
    row('이용약관', 'terms', ''),
    linkRow('개인정보 처리방침', 'pages/privacy.html', 'v1.2', ' target="_blank" rel="noopener noreferrer"'),
    row('사업자 정보', 'biz', ''),
  ].join('');

  const appRows = [
    `<div class="set-row is-static" id="setVerRow238"><span class="set-label">현재 버전</span><span class="set-val" id="setVerVal238">${escHtml(ver)}</span></div>`,
    `<details class="set-details" id="setOss238"><summary class="set-row"><span class="set-label">오픈소스 라이선스</span>${CHEV}</summary>`
      + '<div class="set-details-body"><p>Pretendard (SIL Open Font License 1.1) · 토스페이먼츠 결제 SDK · 카카오 지도·우편번호 SDK</p>'
      + '<p>그 밖의 화면·아이콘은 똑똑쌤이 직접 만들었어요.</p></div></details>',
  ].join('');

  return `
  <div class="set-screen">
    <div class="topbar">
      <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
      <h1 class="ttl">설정</h1>
    </div>

    <section class="set-group" aria-labelledby="setGH238a">
      <div class="sec-head set-head" id="setGH238a"><div><h3>계정/보안</h3><p>내 정보 · 예약 · 결제 · 로그인</p></div></div>
      <div class="set-band">${accountRows.join('')}</div>
    </section>

    <section class="set-group" aria-labelledby="setGH238b">
      <div class="sec-head set-head" id="setGH238b"><div><h3>알림/연락</h3><p>알림 설정 · 공지 · 문의</p></div></div>
      <div class="set-band">${noticeRows}</div>
    </section>

    <section class="set-group" aria-labelledby="setGH238c">
      <div class="sec-head set-head" id="setGH238c"><div><h3>약관/개인정보</h3><p>환불 정책 · 약관 · 개인정보 · 사업자 정보</p></div></div>
      <div class="set-band">${legalsRows}</div>
    </section>

    <section class="set-group" aria-labelledby="setGH238d">
      <div class="sec-head set-head" id="setGH238d"><div><h3>앱 정보</h3><p>버전 · 라이선스</p></div></div>
      <div class="set-band">${appRows}</div>
    </section>

    <p class="set-footer-legal">똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.<br>똑똑쌤 · 대표 ${escHtml(BRAND.biz.ceo)} · 사업자등록번호 ${escHtml(BRAND.biz.regNo)} · 통신판매업 신고 ${escHtml(BRAND.biz.mailOrder)}</p>
  </div>`;
}

export function mount(el, ctx) {
  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'back') { ctx.back('my'); return; }
    if (a === 'account') { if (ctx.user().loggedIn) ctx.sheets.openAccount(ctx); else ctx.openAuth({ intent: 'login' }); return; }
    if (a === 'bookings') { ctx.state.manageTab = 'schedule'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); return; }
    if (a === 'payments') { ctx.sheets.openPayments(ctx); return; }
    if (a === 'consent') { ctx.sheets.openConsentHistory(ctx); return; }
    if (a === 'logout') {
      ctx.logout();
      ctx.toast('로그아웃했어요');
      ctx.go('home');
      ctx.rerender();
      if (ctx.showGate) ctx.showGate();
      return;
    }
    if (a === 'leave') { ctx.sheets.openLeave(ctx); return; }
    if (a === 'kakaolink') { ctx.openAuth({ intent: 'login', mode: 'phone', purpose: 'link' }); return; }
    if (a === 'login') { ctx.openAuth({ intent: 'login' }); return; }
    if (a === 'notiset') { ctx.sheets.openNotiSet(ctx); return; }
    if (a === 'notices') { ctx.sheets.openNotices(ctx); return; }
    if (a === 'gofaq') { ctx.state._consultFaqOpen228 = true; ctx.go('consult', { anchor: 'faq' }); return; }
    if (a === 'callback') { ctx.sheets.openCallback(ctx); return; }
    if (a === 'policy') { ctx.sheets.openPolicy(ctx); return; }
    if (a === 'terms') { ctx.sheets.openTerms(ctx); return; }
    if (a === 'biz') { ctx.sheets.openBiz(ctx); return; }
  });
}
