// 똑똑쌤 v238 — 설정 전용 화면 (#/settings) · 문토 벤치마크 P0-4 (v239 타이포 슬림)
// v249 — 설정(톱니)에는 앱·계정 설정만 모은다: 역할 전환(관리자) · 계정/보안 · 알림 · 앱 정보.
//        고객센터(FAQ·카카오 채널·전화로 답변받기·이용/안전 안내)는 마이 본문으로,
//        공지사항·약관·환불·사업자 정보는 마이 최하단 한 줄 링크로 옮겼다(마이 ↔ 설정 중복 0).
import { icon } from '../icons.js';
import { BRAND, escHtml } from '../data.js';
import { serverAdmin239, roleSwitch239Html } from './my.js';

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
  const ver = appVersion();
  const adminMode239 = logged && serverAdmin239();

  /* v249 — 관리자(대표)만: 환자·선생님·관리자 화면 전환 (v239 마이 밴드에서 옮김) */
  const roleGroup = adminMode239 ? `
    <section class="set-group set-group-role249" aria-labelledby="setGH249role">
      <div class="sec-head set-head" id="setGH249role"><div><h3>역할 전환</h3><p>관리자 권한으로 로그인됐어요 · 세 화면을 오갈 수 있어요</p></div></div>
      <div class="set-band set-band-role249">${roleSwitch239Html()}</div>
    </section>` : '';

  const accountRows = [];
  if (logged) {
    accountRows.push(row('내 정보 수정', 'account', u.masked));
    accountRows.push(row('동의 이력 · 전자 동의서', 'consent', ''));
    accountRows.push(row('로그아웃', 'logout', ''));
    accountRows.push(row('회원 탈퇴 · 계정 삭제', 'leave', ''));
    accountRows.push(linkRow('계정 삭제 안내 페이지', 'pages/account-deletion.html', '열기', ' target="_blank" rel="noopener noreferrer"'));
  } else {
    accountRows.push(row(kg ? '카카오 번호 연결' : '로그인', kg ? 'kakaolink' : 'login', '로그인 전'));
    accountRows.push(linkRow('계정 삭제 안내 페이지', 'pages/account-deletion.html', '열기', ' target="_blank" rel="noopener noreferrer"'));
  }

  const noticeRows = row('알림 설정', 'notiset', '');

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
    ${roleGroup}

    <section class="set-group" aria-labelledby="setGH238a">
      <div class="sec-head set-head" id="setGH238a"><div><h3>계정/보안</h3><p>내 정보 · 동의 이력 · 로그인/로그아웃</p></div></div>
      <div class="set-band">${accountRows.join('')}</div>
    </section>

    <section class="set-group" aria-labelledby="setGH238b">
      <div class="sec-head set-head" id="setGH238b"><div><h3>알림</h3><p>알림 설정</p></div></div>
      <div class="set-band">${noticeRows}</div>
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
    /* v249 — 역할 전환 밴드(설정): 환자는 현재 화면 안내, 선생님·관리자는 ops.html 해시 링크로 이동 */
    const rs = e.target.closest ? e.target.closest('[data-role239]') : null;
    if (rs) {
      if (rs.dataset.role239 === 'patient') {
        e.preventDefault();
        try { if (ctx.toast) ctx.toast('지금 환자 화면이에요'); } catch (_) {}
      }
      return;
    }
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'back') { ctx.back('my'); return; }
    if (a === 'account') { if (ctx.user().loggedIn) ctx.sheets.openAccount(ctx); else ctx.openAuth({ intent: 'login' }); return; }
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
  });
}
