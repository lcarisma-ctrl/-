import { icon } from '../icons.js';
import { BRAND, PARTNERS, PLANS, won, GUEST_POLICY, COMPARE_ROWS, isPartnerReviewing } from '../data.js';
import { loadReviews } from '../core/live.js';
import { reviewCardHtml } from './home.js';
import * as store from '../core/store.js';
import * as auth from '../core/auth.js';

export const title = '마이 — 똑똑쌤';

const esc = (v) => String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
/* v186 — 눈으로 확인하는 현재 버전 — index.html 의 meta app-version 을 그대로 읽는다(빌드마다 자동 갱신) */
const appVersion = () => {
  try {
    const m = typeof document !== 'undefined' && document.querySelector('meta[name="app-version"]');
    return (m && m.getAttribute('content')) || 'v217';
  } catch (_) { return 'v215'; }
};

const STATUS_KO = { requested: '예약 요청 · 선생님 확인 대기', confirmed: '예약 확정', canceled: '취소됨', completed: '방문 완료', noshow: '노쇼' };

/* v239 — 서버가 발급한 관리자 토큰(OTP·카카오 로그인 응답의 admin_token)이 있고,
   지금 로그인한 번호와 같은 번호일 때만 '모드 전환' 밴드를 노출한다(일반 고객·게스트 비노출). */
export function serverAdmin239() {
  try {
    const s = auth.currentSession();
    if (!s || s.admin !== true) return false;
    const a = auth.adminSession();
    if (!a || !a.token) return false;
    const p = auth.normPhone(s.phone || '');
    const ap = auth.normPhone(a.phone || '');
    return !!p && ap === p;
  } catch (_) { return false; }
}

export function html(ctx) {
  const u0 = ctx.user();
  const nv213 = u0.loggedIn ? store.nextVisit213(ctx.state) : null;
  const r = nv213 || ctx.state.reservation;
  const st = ctx.reservationStatus();
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
  const plan = PLANS.find((x) => x.id === r.planId) || PLANS[0];
  const u = ctx.user();
  /* v173 — 비로그인(게스트·번호 미연결 카카오)에는 예약·이용권·포인트 같은 계정 정보를 보여주지 않는다
     v182 — 카카오 번호 미연결과 게스트를 같은 말(번호 연결 후 / 로그인 후)로 구분한다 */
  const kg0 = ctx.user().kakaoGuest;
  const lockWord = kg0 ? '번호 연결 후' : '로그인 후';
  const has = u.loggedIn && !!nv213;

  const passes = (ctx.state.passes || []).reduce((n, x) => n + (x && x.status === 'active' && Number(x.remaining) > 0 ? Number(x.remaining) : 0), 0);
  const points = Number(ctx.state.points) || 0;
  const wPass = u.loggedIn ? `${passes}<small> 회</small>` : lockWord;
  const wPoints = u.loggedIn ? `${won(points)}<small> P</small>` : lockWord;
  const wEval = u.loggedIn ? (ctx.state.evalUsed ? '사용 완료' : '사용 가능') : lockWord;
  /* v174 — 실제 있는 선생님 id만 센다(찜 목록·개수 불일치 방지). 로그아웃·계정 전환 시 이전 찜은 지워진다. */
  /* v182 — 프로필 심사 중(예시 자리) 선생님은 찜 대상이 아니므로 개수에서 뺀다 */
  const favCount = [...ctx.state.favs].filter((id) => PARTNERS.some((p) => p.id === id && !isPartnerReviewing(p))).length;
  const bkCount = (ctx.state.bookings || []).filter((b) => b && b.status !== 'canceled').length;
  const payCount = (ctx.state.bookings || []).filter((b) => b && (b.paymentStatus === 'paid' || Number(b.amount) > 0)).length;
  /* v174 — 게스트에게는 이 기기에 남은 자가 측정값을 보여주지 않는다 */
  const toolsText = u.loggedIn
    ? [ctx.state.tools.fall ? `낙상 위험 ${ctx.state.tools.fall}` : '', ctx.state.tools.chair ? `의자 일어나기 ${ctx.state.tools.chair}` : ''].filter(Boolean).join(' · ')
    : lockWord;

  /* v227 — 홈에서 이동해 온 '더 알아보기'(자가 측정·이용 과정·후기) + '병원 통원 비교'
     v229 — UX-03: 마이의 중복 FAQ 6개는 제거하고 정본(채팅 화면 검색 가능 FAQ 13개)으로 가는 행 1개로 통합 */
  const moreOpen227 = ctx.state._myMoreOpen227 === 'more';
  const bookable227 = ctx.hasBookable();
  const reviews227 = ctx.serverReviews().slice(0, 3);

  const nextCard = has
    ? `<div class="next-card">
        <p class="eyebrow">다음 방문</p>
        <h3>${ctx.dateLabelIso(r.dateIso)} ${r.time}<br>${ctx.teacherSubject(p)} 방문해요</h3>
        <p>${plan.name} · ${esc(r.addr)}</p>
        <p style="margin-top:-6px"><span class="status-pill status-pill--${r.status === 'confirmed' ? 'confirmed' : 'requested'}" data-status-pill="${r.status}"><i></i>${STATUS_KO[r.status] || st.label}</span></p>
        <div class="btns">
          <button class="btn soft" type="button" data-act="chat">${icon(ctx.chatOpen() ? 'chat' : 'lock', { size: 17, stroke: 2 })}선생님 채팅</button>
          <button class="btn line" type="button" data-act="manage">일정 변경·취소</button>
        </div>
        ${u.loggedIn
    ? '<button class="btn line" type="button" data-act="sync" style="margin-top:8px;width:100%">예약 상태 새로고침</button>'
    : '<button class="btn line" type="button" data-act="login" style="margin-top:8px;width:100%">로그인하고 확정 상태 받기</button>'}
      </div>`
    : '';

  const kg = u.kakaoGuest;
  const adminMode239 = u.loggedIn && serverAdmin239();
  const roleBand239 = adminMode239 ? `<section class="my-role239" id="myRoleSwitch239" aria-label="모드 전환">
    <div class="my-role239-top">
      <p class="my-role239-ttl">모드 전환</p>
      <p class="my-role239-sub">관리자 권한으로 로그인됐어요 · 세 화면을 오갈 수 있어요</p>
    </div>
    <div class="my-role239-seg" role="tablist" aria-label="환자·선생님·관리자 모드 전환">
      <button class="my-role239-btn is-on" type="button" role="tab" aria-selected="true" data-role239="patient" id="role239Patient" aria-label="환자 모드(현재)">${icon('user', { size: 17, stroke: 2 })}<span>환자</span></button>
      <a class="my-role239-btn" role="tab" aria-selected="false" data-role239="teacher" id="role239Teacher" href="ops.html#screen=tp-home" aria-label="선생님 모드로 이동">${icon('verified', { size: 17, stroke: 2 })}<span>선생님</span></a>
      <a class="my-role239-btn" role="tab" aria-selected="false" data-role239="admin" id="role239Admin" href="ops.html#screen=admin" aria-label="관리자 모드로 이동">${icon('shield', { size: 17, stroke: 2 })}<span>관리자</span></a>
    </div>
  </section>` : '';
  const profile = u.loggedIn
    ? `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>${esc(u.name)}</h2><p>${u.masked} · ${u.kakao ? '카카오 로그인됨' : '로그인됨'}${u.admin ? ' · 관리자' : ''}${u.teacher ? ' · 선생님' : ''}</p></div>
          <button class="btn line" type="button" data-act="account" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size: var(--fs-15);font-weight:600;white-space:nowrap">내 정보</button>
        </div>
        <div class="wallet">
          <button type="button" data-act="passes" style="background:none;text-align:left"><span>남은 이용권</span><b>${wPass}</b></button>
          <button type="button" data-act="points" style="background:none;text-align:left"><span>포인트</span><b>${wPoints}</b></button>
          <div><span>무료 평가</span><b>${wEval}</b></div>
        </div>
      </div>`
    : (kg ? `<div class="profile" id="myKakaoPending">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>${esc(kg.nickname || '카카오')}</h2><p>카카오 로그인됨 · 휴대폰 번호 미연결</p></div>
          <button class="btn line" type="button" data-act="kakaoLink" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size: var(--fs-15);font-weight:600;white-space:nowrap">번호 연결</button>
        </div>
        <p class="notice" style="margin-top:12px">카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 되고, 번호를 연결하면 이용권·포인트·기록을 볼 수 있어요</p>
      </div>` : `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>로그인 전</h2><p>로그인하면 내 재활 메뉴가 열려요</p></div>
          <button class="btn line" type="button" data-act="login" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size: var(--fs-15);font-weight:600;white-space:nowrap">로그인</button>
        </div>
        <p class="notice" style="margin-top:12px">로그인하면 남은 이용권·포인트·무료 평가 상태와 예약·기록을 이어서 볼 수 있어요. 예약은 마지막 단계에서 본인확인(1회) 후 요청돼요.</p>
      </div>`);

  return `
  <div class="topbar">
    <h1 class="ttl">마이</h1>
    <div class="spacer"></div>
    <button class="iconbtn chat-hdr231" type="button" data-act="chatTop" aria-label="채팅·상담">${icon('chat', { size: 23, stroke: 2 })}</button>
    <button class="iconbtn" type="button" data-act="notifs" aria-label="알림함">${icon('bell', { size: 23, stroke: 2 })}</button>
    <button class="iconbtn" type="button" data-act="settings" id="mySettingsBtn238" aria-label="설정">${icon('settings', { size: 23, stroke: 2 })}</button>
  </div>

  ${profile}
  ${roleBand239}
  ${nextCard}

  <div class="pad" style="padding-top:2px">
    <p class="menu-head">내 재활</p>
    ${!u.loggedIn ? `<div class="menu-card menu" id="myGuestLock">
      <button type="button" data-act="${kg ? 'kakaoLink' : 'login'}"><span class="mic">${icon('lock', { size: 20, stroke: 2 })}</span>예약 내역<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="${kg ? 'kakaoLink' : 'login'}"><span class="mic">${icon('lock', { size: 20, stroke: 2 })}</span>이용권 · 포인트<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="${kg ? 'kakaoLink' : 'login'}"><span class="mic">${icon('lock', { size: 20, stroke: 2 })}</span>기록 · 보호자 리포트<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>` : `<div class="menu-card menu">
      <button type="button" data-act="chat"><span class="mic">${icon('chat', { size: 20, stroke: 2 })}</span>선생님 채팅<span class="val">${ctx.chatOpen() ? '열림' : '예약 확정 후 열림'}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="bookings"><span class="mic">${icon('calendar', { size: 20, stroke: 2 })}</span>예약 내역<span class="val">${bkCount ? `${bkCount}건` : ''}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="payments"><span class="mic">${icon('card', { size: 20, stroke: 2 })}</span>결제 내역 · 영수증<span class="val">${payCount ? `${payCount}건` : ''}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="favs"><span class="mic">${icon('heart', { size: 20, stroke: 2 })}</span>찜한 선생님<span class="val">${favCount ? `${favCount}명` : ''}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="records"><span class="mic">${icon('activity', { size: 20, stroke: 2 })}</span>재활 기록 보기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="share"><span class="mic">${icon('users', { size: 20, stroke: 2 })}</span>가족과 기록 공유<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="tools"><span class="mic">${icon('activity', { size: 20, stroke: 2 })}</span>자가 측정 기록<span class="val">${toolsText}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="addresses"><span class="mic">${icon('pin', { size: 20, stroke: 2 })}</span>내 주소 관리<span class="val">${((ctx.state.profile && ctx.state.profile.addr) ? '기본 주소 있음' : '')}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="coupons"><span class="mic">${icon('ticket', { size: 20, stroke: 2 })}</span>쿠폰함<span class="val">${((ctx.state.coupons || []).filter((c) => c && !c.used).length ? `${(ctx.state.coupons || []).filter((c) => c && !c.used).length}장` : '')}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="cards"><span class="mic">${icon('card', { size: 20, stroke: 2 })}</span>내 카드 (끝 4자리)<span class="val">${((ctx.state.cards || []).length ? `${ctx.state.cards.length}장` : '')}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="consent"><span class="mic">${icon('doc', { size: 20, stroke: 2 })}</span>방문 전 전자 동의서<span class="val">${ctx.state.consentSheet && ctx.state.consentSheet.at ? '확인 완료' : '확인 전'}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="callbacks"><span class="mic">${icon('phone', { size: 20, stroke: 2 })}</span>전화로 답변받기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>`}

    <p class="menu-head">설정</p>
    <div class="menu-card menu">
      <button type="button" data-act="notiset"><span class="mic">${icon('bell', { size: 20, stroke: 2 })}</span>알림 설정<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="policy"><span class="mic">${icon('file', { size: 20, stroke: 2 })}</span>취소·환불 정책<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>
    <details class="menu-more" id="myMoreMenu" style="margin-top:9px">
      <summary>공지사항 · 약관 · 사업자 정보</summary>
      <div class="menu-card menu">
        <button type="button" data-act="notices"><span class="mic">${icon('megaphone', { size: 20, stroke: 2 })}</span>공지사항<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="terms"><span class="mic">${icon('doc', { size: 20, stroke: 2 })}</span>이용약관 · 정책<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="biz"><span class="mic">${icon('info', { size: 20, stroke: 2 })}</span>사업자 정보<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      </div>
    </details>

    <p class="menu-head">도움말</p>
    <div class="menu-card menu">
      <button type="button" data-act="guide"><span class="mic">${icon('file', { size: 20, stroke: 2 })}</span>이용 안내<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="tutorial"><span class="mic">${icon('help', { size: 20, stroke: 2 })}</span>처음 안내 다시 보기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="safety"><span class="mic">${icon('shield', { size: 20, stroke: 2 })}</span>긴급 연락 · 안전 안내<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>

    <p class="menu-head">선생님이신가요?</p>
    <div class="menu-card menu">
      <button type="button" data-act="apply"><span class="mic">${icon('user-plus', { size: 20, stroke: 2 })}</span>똑똑쌤 선생님 지원하기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      ${u.admin ? `<a href="ops.html#screen=admin" class="ops-link" data-ops="admin"><span class="mic">${icon('shield', { size: 20, stroke: 2 })}</span>운영 콘솔로 가기<span class="val">관리자</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
      ${u.teacher ? `<a href="ops.html#screen=tp-home" class="ops-link" data-ops="teacher-home"><span class="mic">${icon('verified', { size: 20, stroke: 2 })}</span>선생님 홈으로 가기<span class="val">선생님</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
      ${!u.admin && !u.teacher ? `<a href="ops.html" class="ops-link" data-ops="teacher"><span class="mic">${icon('badge-check', { size: 20, stroke: 2 })}</span>선생님 로그인 · 업무 화면<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
    </div>

    <p class="menu-head">도움이 필요하세요?</p>
    <div class="contact-row">
      <a class="contact kakao" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener">${icon('chat', { size: 20, stroke: 2 })}카카오로 문의</a>
      <button class="contact ask" type="button" data-act="ask">${icon('file', { size: 20, stroke: 2 })}상담 신청하기</button>
    </div>

    <div class="legal">
      <p><b>똑똑쌤</b> 문의는 카카오 채널이나 상담팀 대화방에서 남겨 주세요 · 고객센터 <a class="tel-link" href="tel:031-919-8577">031-919-8577</a></p>
      <p>똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.</p>
      <p class="biz-line">똑똑쌤 · 대표 ${BRAND.biz.ceo} · 사업자등록번호 ${BRAND.biz.regNo} · 통신판매업 신고 ${BRAND.biz.mailOrder} · ${BRAND.biz.addr}</p>
      <p>선생님 프로필은 면허·경력 검증이 끝나면 실제 정보로 표시돼요.</p>
    </div>

    <!-- v227 — 홈 하단에서 이동: 더 알아보기(자가 측정·이용 과정·후기) · 자주 묻는 질문 6개 · 병원 통원 비교 (기존 ID·details 접기 유지) -->
    <div class="my-more227" id="myMore227">
    <div class="sec" id="homeMore">
      <details class="home-more214 home-more220" id="homeMoreAll220"${moreOpen227 ? ' open' : ''}>
        <summary><span><b>더 알아보기</b><small>자가 측정 · 이용 과정 · 후기</small></span><em>펼치기 +</em></summary>
        <div class="hm220-body">
          <section class="hm220-sub" id="homeTools220" aria-label="1분 자가 측정">
            <h3 class="hm220-h">1분 자가 측정</h3>
            <p class="hm220-p">지금 상태를 숫자로 확인해 보세요</p>
            <div class="tool-grid">
              <button class="tool a" type="button" data-act="tool" data-kind="fall">
                <span class="ic">${icon('activity', { size: 22, stroke: 2 })}</span>
                <b>낙상 위험<br>체크</b>
                <span>5개 질문으로 위험도를 확인해요</span>
                <span class="go">시작하기 ${icon('chev-right', { size: 14, stroke: 2.2 })}</span>
              </button>
              <button class="tool b" type="button" data-act="tool" data-kind="chair">
                <span class="ic">${icon('timer', { size: 22, stroke: 2 })}</span>
                <b>30초 의자<br>일어나기</b>
                <span>일어나는 횟수를 직접 세요</span>
                <span class="go">측정하기 ${icon('chev-right', { size: 14, stroke: 2.2 })}</span>
              </button>
            </div>
            <p class="sl-safety" id="homeToolSafety">통증·<wbr>어지러움·<wbr>호흡곤란이 있으면 바로 멈추고, 응급 시 <a class="tel-link" href="tel:119">119</a>에 연락하세요.</p>
          </section>

          <section class="hm220-sub" id="homeSteps220" aria-label="이렇게 시작해요" tabindex="-1">
            <h3 class="hm220-h">이렇게 시작해요</h3>
            <p class="hm220-p home-sub209">${bookable227 ? '면허를 확인한 선생님이 집으로 방문해요. 첫 결제 시 40분 무료 평가 쿠폰이 함께 적용돼요.' : '면허를 확인한 선생님이 곧 활동을 시작해요. 지금은 상담과 오픈 알림을 받고 있어요.'}</p>
            <div class="steps">
              <div class="step"><span class="n">1</span><div><b>${bookable227 ? '선생님 고르고 무료 평가 요청' : '선생님 고르고 오픈 알림 받기'}</b><p>${bookable227 ? '원하는 선생님을 고르고 날짜를 정하면 돼요.' : '마음에 드는 선생님을 찾아 알림을 신청해 두세요.'}</p></div></div>
              <div class="step"><span class="n">2</span><div><b>집에서 평가</b><p>움직임·근력·균형을 살펴보고 목표를 함께 정해요.</p></div></div>
              <div class="step"><span class="n">3</span><div><b>맞춤 재활 시작</b><p>방문할 때마다 기록이 남고, 10회를 마치면 ${won(BRAND.reward)}P를 드려요.</p></div></div>
            </div>
          </section>

          <section class="hm220-sub" id="homeReviews" aria-label="확인된 후기">
            <h3 class="hm220-h">확인된 후기</h3>
            <p class="hm220-p">실제 방문을 마친 분들이 남긴 후기만 보여드려요</p>
            ${reviews227.length
    ? `${reviews227.map(reviewCardHtml).join('')}<p class="notice" style="margin-top:6px">운영 확인(승인)을 거친 후기에만 별점이 표시돼요. 가짜 후기·가짜 별점은 넣지 않아요.</p>`
    : '<div class="review-empty"><b>아직 후기가 없어요</b><p>실제 방문을 마친 분의 후기만 올려요. 가짜 후기는 넣지 않아요.</p></div>'}
          </section>
        </div>
      </details>
    </div>

    <div class="sec" id="homeFaqCompareWrap225">
      <!-- v229 — UX-03: FAQ 정본은 채팅 탭(검색 가능 13개) 하나. 마이에는 바로 가는 행 1개만 둔다 -->
      <button class="my-faq-row229" id="myFaqRow229" type="button" data-act="gofaq" aria-label="자주 묻는 질문 13개 — 채팅 화면에서 검색해서 찾아보기">
        <span class="mic">${icon('help', { size: 20, stroke: 2 })}</span>
        <span class="mfr-t229"><b>자주 묻는 질문 13개</b><small>가격·환불·이용 방법 · 채팅 화면에서 검색해 보세요</small></span>
        <span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span>
      </button>
      <details class="home-more214 home-more220 faq-compare225" id="homeFaqCompare225">
        <summary><span><b>병원 통원과 비교해 보기</b><small>가격·시간·이동</small></span><em>펼치기 +</em></summary>
        <div class="faq-compare-body225">
          <div class="cmp-card" id="homeCompare214">
            <div class="cmp-row h"><span></span><span>병원 통원</span><span class="us">똑똑쌤</span></div>
            ${COMPARE_ROWS.map((r2) => `<div class="cmp-row"><span>${r2[0]}</span><span>${r2[1]}</span><span class="us">${r2[2]}</span></div>`).join('')}
          </div>
        </div>
      </details>
    </div>
    </div>
  </div>`;
}

export function mount(host, ctx) {
  host.addEventListener('click', (e) => {
    /* v239 — 모드 전환 밴드: 환자는 현재 화면 안내, 선생님·관리자는 ops.html 해시 링크로 이동 */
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
    if (a === 'settings') ctx.go('settings', { push: true });
    else if (a === 'notifs' || a === 'noti') ctx.sheets.openNotifs(ctx);
    else if (a === 'notices') ctx.sheets.openNotices(ctx);
    else if (a === 'book') {
      ctx.bookOrConsult('eval');
    } else if (a === 'chat') {
      if (ctx.chatOpen()) ctx.go('chat', { push: true });
      else ctx.sheets.openLockedChat(ctx);
    } else if (a === 'bookings') { ctx.state.manageTab = 'schedule'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }
    else if (a === 'payments') ctx.sheets.openPayments(ctx);
    else if (a === 'passes') ctx.sheets.openPasses(ctx);
    else if (a === 'points') ctx.sheets.openPoints(ctx);
    else if (a === 'favs') { ctx.state.homeRegion = 'all'; ctx.state._findFavKeep = true; ctx.state.find = Object.assign({}, ctx.state.find, { cond: '전체', region: 'all', gender: '전체', career: '전체', day: '전체', time: '전체', q: '', favOnly: true, showAll: false }); ctx.save(); ctx.go('find'); }
    else if (a === 'records') { ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }
    else if (a === 'share') ctx.sheets.openReport(ctx);
    else if (a === 'tools') ctx.sheets.openTools(ctx);
    else if (a === 'addresses') ctx.sheets.openAddresses(ctx);
    else if (a === 'coupons') ctx.sheets.openCoupons(ctx);
    else if (a === 'cards') ctx.sheets.openCards(ctx);
    else if (a === 'consent') ctx.sheets.openConsentSheet(ctx);
    else if (a === 'callbacks') ctx.sheets.openCallback(ctx);
    else if (a === 'tutorial') ctx.openTutorial();
    else if (a === 'notifpreview') ctx.sheets.openNotifPreview(ctx);
    else if (a === 'login') ctx.openAuth(ctx.user().kakaoGuest ? { intent: 'login', mode: 'phone', purpose: 'link' } : { intent: 'login' });
    else if (a === 'kakaoLink') ctx.openAuth({ intent: 'login', mode: 'phone', purpose: 'link' });
    else if (a === 'account') ctx.sheets.openAccount(ctx);
    else if (a === 'sync') ctx.syncMine(true);
    else if (a === 'notiset') ctx.sheets.openNotiSet(ctx);
    else if (a === 'policy') ctx.sheets.openPolicy(ctx);
    else if (a === 'terms') ctx.sheets.openTerms(ctx);
    else if (a === 'biz') ctx.sheets.openBiz(ctx);
    else if (a === 'guide') ctx.sheets.openGuide(ctx);
    else if (a === 'safety') ctx.sheets.openSafety(ctx);
    else if (a === 'apply') ctx.sheets.openApply(ctx);
    else if (a === 'ask') {
      /* v228 — UX-04: 마이의 '상담 신청하기'는 상담팀 방 + 상담 폼으로 직행 */
      ctx.state.consult = Object.assign({}, ctx.state.consult, { _formOpen211: true });
      ctx.state._consultKeepForm = true;
      ctx.go('consult', { anchor: 'inquiry' });
    }
    else if (a === 'manage') ctx.sheets.openManage(ctx);
    else if (a === 'tool') { if (b.dataset.kind === 'fall') ctx.sheets.openFallCheck(ctx); else ctx.sheets.openChairCheck(ctx); }
    else if (a === 'gofaq') {
      /* v228 — UX-04: "상담팀 대화방 Q&A 전체 보기"는 채팅 화면 FAQ가 열린 상태로 진입 */
      ctx.state._consultFaqOpen228 = true;
      ctx.go('consult', { anchor: 'faq' });
    }
  });

  /* v227 — 마이 맨 아래로 이동한 '더 알아보기'·'FAQ·비교': 열림 상태 유지 · 후기는 열 때 불러온다 */
  const moreD227 = host.querySelector('#homeMoreAll220');
  if (moreD227) {
    moreD227.addEventListener('toggle', () => {
      ctx.state._myMoreOpen227 = moreD227.open ? 'more' : '';
      if (moreD227.open) loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
    });
    if (moreD227.open) loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
  }
  /* 홈 캐러셀 1번 슬라이드에서 넘어온 경우: '이렇게 시작해요'로 스크롤·포커스 */
  if (ctx.state._myMoreScroll227) {
    ctx.state._myMoreScroll227 = '';
    requestAnimationFrame(() => {
      const t = document.getElementById('homeSteps220') || document.getElementById('homeMoreAll220');
      if (t) {
        try { t.scrollIntoView({ block: 'start' }); } catch (_) {}
        try { t.focus({ preventScroll: true }); } catch (_) {}
      }
    });
  }
}
