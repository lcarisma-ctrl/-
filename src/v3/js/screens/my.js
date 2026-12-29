import { icon } from '../icons.js';
import { BRAND, FONT_SCALES, PARTNERS, PLANS, won, GUEST_POLICY, FAQ, COMPARE_ROWS, isPartnerReviewing } from '../data.js';
import { loadReviews } from '../core/live.js';
import { reviewCardHtml } from './home.js';
import * as store from '../core/store.js';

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

export function html(ctx) {
  const cur = ctx.fontScale();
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

  /* v227 — 홈에서 이동해 온 '더 알아보기'(자가 측정·이용 과정·후기) + '자주 묻는 질문·병원 통원 비교' */
  const moreOpen227 = ctx.state._myMoreOpen227 === 'more';
  const bookable227 = ctx.hasBookable();
  const reviews227 = ctx.serverReviews().slice(0, 3);
  const homeFaqs227 = ['첫 방문 평가는 정말 무료인가요?', '가격이 궁금해요', '포인트는 어떻게 적립되고 쓰나요?', '방문 재활 1회 금액에는 추가 비용이 있나요?', '환불·취소는 어떻게 되나요?', '우리 지역도 방문하나요?']
    .map((q) => FAQ.find((f) => f.q === q)).filter(Boolean);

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
  const profile = u.loggedIn
    ? `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>${esc(u.name)}</h2><p>${u.masked} · ${u.kakao ? '카카오 로그인됨' : '로그인됨'}${u.admin ? ' · 관리자' : ''}${u.teacher ? ' · 선생님' : ''}</p></div>
          <button class="btn line" type="button" data-act="account" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size:.9375rem;font-weight:600;white-space:nowrap">내 정보</button>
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
          <button class="btn line" type="button" data-act="kakaoLink" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size:.9375rem;font-weight:600;white-space:nowrap">번호 연결</button>
        </div>
        <p class="notice" style="margin-top:12px">카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 되고, 번호를 연결하면 이용권·포인트·기록을 볼 수 있어요</p>
      </div>` : `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>로그인 전</h2><p>로그인하면 내 재활 메뉴가 열려요</p></div>
          <button class="btn line" type="button" data-act="login" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size:.9375rem;font-weight:600;white-space:nowrap">로그인</button>
        </div>
        <p class="notice" style="margin-top:12px">로그인하면 남은 이용권·포인트·무료 평가 상태와 예약·기록을 이어서 볼 수 있어요. 예약은 마지막 단계에서 본인확인(1회) 후 요청돼요.</p>
      </div>`);

  return `
  <div class="topbar">
    <span class="ttl">마이</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="notifs" aria-label="알림함">${icon('bell', { size: 23, stroke: 2 })}</button>
  </div>

  ${profile}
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
      <div style="display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--line2);min-height:58px;flex-wrap:wrap">
        <span class="mic">${icon('type', { size: 20, stroke: 2 })}</span>
        <span style="font-size:0.9375rem;font-weight:600;color:var(--navy);letter-spacing:-.01em">글자 크기</span>
        <span class="seg" id="fsSeg" role="group" aria-label="글자 크기">
          ${FONT_SCALES.map((f) => `<button type="button" data-fs="${f.id}" aria-pressed="${cur === f.id}">${f.label}</button>`).join('')}
        </span>
        ${cur !== 'sm' ? '<button class="fs-reset" type="button" data-fs="sm" aria-label="글자 크기를 기본으로 되돌리기">기본으로</button>' : ''}
      </div>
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
      <p><b>똑똑쌤</b> 문의는 카카오 채널이나 상담 탭에서 남겨 주세요 · 고객센터 <a class="tel-link" href="tel:031-919-8577">031-919-8577</a></p>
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
            <h4 class="hm220-h">1분 자가 측정</h4>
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
            <h4 class="hm220-h">이렇게 시작해요</h4>
            <p class="hm220-p home-sub209">${bookable227 ? '면허를 확인한 선생님이 집으로 방문해요. 첫 결제 시 40분 무료 평가 쿠폰이 함께 적용돼요.' : '면허를 확인한 선생님이 곧 활동을 시작해요. 지금은 상담과 오픈 알림을 받고 있어요.'}</p>
            <div class="steps">
              <div class="step"><span class="n">1</span><div><b>${bookable227 ? '선생님 고르고 무료 평가 요청' : '선생님 고르고 오픈 알림 받기'}</b><p>${bookable227 ? '원하는 선생님을 고르고 날짜를 정하면 돼요.' : '마음에 드는 선생님을 찾아 알림을 신청해 두세요.'}</p></div></div>
              <div class="step"><span class="n">2</span><div><b>집에서 평가</b><p>움직임·근력·균형을 살펴보고 목표를 함께 정해요.</p></div></div>
              <div class="step"><span class="n">3</span><div><b>맞춤 재활 시작</b><p>방문할 때마다 기록이 남고, 10회를 마치면 ${won(BRAND.reward)}P를 드려요.</p></div></div>
            </div>
          </section>

          <section class="hm220-sub" id="homeReviews" aria-label="확인된 후기">
            <h4 class="hm220-h">확인된 후기</h4>
            <p class="hm220-p">실제 방문을 마친 분들이 남긴 후기만 보여드려요</p>
            ${reviews227.length
    ? `${reviews227.map(reviewCardHtml).join('')}<p class="notice" style="margin-top:6px">운영 확인(승인)을 거친 후기에만 별점이 표시돼요. 가짜 후기·가짜 별점은 넣지 않아요.</p>`
    : '<div class="review-empty"><b>아직 후기가 없어요</b><p>실제 방문을 마친 분의 후기만 올려요. 가짜 후기는 넣지 않아요.</p></div>'}
          </section>
        </div>
      </details>
    </div>

    <div class="sec" id="homeFaqCompareWrap225">
      <details class="home-more214 home-more220 faq-compare225" id="homeFaqCompare225">
        <summary><span><b>자주 묻는 질문 6개 · 병원 통원 비교</b><small>가격·환불·이용 방법</small></span><em>펼치기 +</em></summary>
        <div class="faq-compare-body225">
          <div class="home-faq" id="homeFaqMore214">
            ${homeFaqs227.map((f) => `<details><summary>${esc(f.q)}</summary><div class="faq-a">${f.a}</div></details>`).join('')}
          </div>
          <button class="more" type="button" data-act="gofaq" style="margin-top:10px">상담 탭 Q&amp;A 전체 보기 ${icon('chev-right', { size: 15, stroke: 2 })}</button>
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
    const fsBtn = e.target.closest('[data-fs]');
    if (fsBtn) {
      const v = ctx.setFontScale(fsBtn.dataset.fs);
      host.querySelectorAll('#fsSeg button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.fs === v)));
      const label = (FONT_SCALES.find((f) => f.id === v) || FONT_SCALES[0]).label;
      /* v206 — 토스트를 짧게: 아주 크게에서 로그인·상담 버튼을 가리지 않고 한 줄에 들어오게 */
      const josa = (label.charCodeAt(label.length - 1) - 0xAC00) % 28 ? '으로' : '로';
      ctx.toast(`글자 크기를 '${label}'${josa} 바꿨어요`);
      ctx.rerender();
      return;
    }
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'notifs' || a === 'noti') ctx.sheets.openNotifs(ctx);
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
      /* v228 — UX-04: "상담 탭 Q&A 전체 보기"는 채팅 탭 FAQ가 열린 상태로 진입 */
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
