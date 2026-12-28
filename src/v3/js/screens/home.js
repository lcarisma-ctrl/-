import { icon, bustSVG } from '../icons.js';
import { BRAND, trustItems, CONDS, PARTNERS, PLANS, COMPARE_ROWS, won, isPartnerReviewing, isPartnerApproved, GUEST_POLICY, normalizeCond, condLabelOf, FAQ } from '../data.js';
import { live, loadReviews } from '../core/live.js';
import * as store from '../core/store.js';
import { gateSkipped } from '../core/gate.js';

export const title = '똑똑쌤 — 병원 밖에서도, 재활은 계속되어야 하니까요';

/* v222 — 선생님 선택 중심 홈: 지역(homeRegion) × 분야(homeCond)로 선생님 카드를 거른다 */
function recoList(ctx) {
  const reg = ctx.state.homeRegion;
  const regLabel = ctx.region(reg).label;
  const hcond = normalizeCond(ctx.state.homeCond || '전체');
  const areaOk = (p) => (reg === 'all' ? true : (p.areas || []).includes(regLabel));
  const condOk = (p) => (hcond === '전체' ? true : (p.field === hcond || p.fieldLabel === hcond));
  const inArea = PARTNERS.filter(areaOk);
  const list = inArea.filter(condOk);
  const elsewhere = !list.length && PARTNERS.some((p) => condOk(p) && !areaOk(p));
  return { list, elsewhere, hcond, regLabel };
}

function gateShowing(ctx) {
  try {
    if (document.documentElement.classList.contains('gate-open')) return true;
    const g = document.getElementById('entryGate');
    if (g && !g.hidden) return true;
    if (ctx && ctx.user && ctx.user().loggedIn) return false;
    return !gateSkipped();
  } catch (_) { return false; }
}
function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
export function reviewCardHtml(r) {
  return `<div class="review-card" data-review-id="${esc(r.id || '')}">`
    + `<div class="rc-top"><span class="rc-stars">별점 ${Number(r.stars) || 0} / 5</span><span class="rc-who">${esc(r.maskedName || '방문 완료 고객')}${r.teacherName ? ` · ${esc(r.teacherName)}` : ''}</span></div>`
    + `<p>${esc(r.text || '')}</p>`
    + ((r.tags && r.tags.length) ? `<div class="tags">${r.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>` : '')
    + '</div>';
}

/* v222 — 가장 예쁜 선생님 카드: 프로필 비주얼 · 분야/경력 · 지역 · 정직 배지 · 무료 평가 쿠폰 예정 칩
   · 심사 중(placeholder)은 '프로필 심사 중'(승인 후 예약 준비 중이면 '활동 준비 중'), 예약 가능일 때만 '예약 가능' */
export function teacherCard222(p) {
  const reviewing = isPartnerReviewing(p);
  const approved = isPartnerApproved(p);
  const tone = (p.tone === 'cream' || p.tone === 'mint') ? p.tone : 'blue';
  const statusTxt = !reviewing ? '예약 가능' : (approved ? '활동 준비 중' : '프로필 심사 중');
  const statusCls = reviewing ? 'is-wait' : 'is-ok';
  const extra = (approved && p.careerVerified === true && p.career) ? `경력 ${p.career}` : (p.tags || []).slice(0, 2).join(' · ');
  const areas = (p.areas || []).join(' · ');
  const couponState = reviewing ? '적용 예정' : '포함';
  const visual = p.photo
    ? `<img class="ph-img222" src="${esc(p.photo)}" alt="" loading="lazy" decoding="async">`
    : `<span class="bust222" aria-hidden="true">${bustSVG('bust222-svg')}</span>`;
  return `<button class="tcard222 tone-${tone}" type="button" data-act="pcard" data-id="${esc(p.id)}" data-reviewing="${reviewing}" aria-label="${esc(p.name)} · ${esc(p.fieldLabel)} · ${esc(areas)} · ${esc(statusTxt)} · 상세 보기">
      <span class="ph222">
        ${visual}
        <span class="tb222 ${statusCls}">${esc(statusTxt)}</span>
      </span>
      <span class="bd222">
        <span class="nm222">${esc(p.name)}</span>
        <span class="fd222">${esc(p.fieldLabel)}</span>
        <span class="ex222">${esc(extra)}</span>
        <span class="ar222">${icon('pin', { size: 12, stroke: 2 })}<span>${esc(areas)}</span></span>
        <span class="cp222">${icon('ticket', { size: 13, stroke: 2 })}<span>첫 결제 무료 평가 쿠폰 <em>${couponState}</em></span></span>
      </span>
    </button>`;
}

export function html(ctx) {
  const u = ctx.user();
  const reviews = ctx.serverReviews().slice(0, 3);
  /* v213 — 다음 방문 단일 소스: 기록·마이·알림함과 같은 원장(store.nextVisit213)에서 파생 · 과거·경과 건 제외 */
  const nv213 = u.loggedIn ? store.nextVisit213(ctx.state) : null;
  const r = nv213 || ctx.state.reservation;
  /* v173 — 예약(주소 포함)은 로그인한 계정의 홈에만 보여준다 */
  const hasNext = !!nv213;
  const nextP = hasNext ? (PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0]) : null;
  const nextPlan = hasNext ? ((PLANS.find((x) => x.id === r.planId) || PLANS[0]).name) : '';

  /* v214 — 신뢰 칩 1줄(홈 첫 뷰포트 압축): 상태 연동 문구 그대로, 한 줄 칩으로만 보여 준다 */
  const trust = trustItems().map((t) => `<span class="trust-chip214" role="listitem" title="${esc(t.title)} — ${esc(t.sub)}" aria-label="${esc(t.title)} — ${esc(t.sub)}">${icon(t.icon, { size: 13, stroke: 2 })}${esc(t.chip || t.title)}</span>`).join('');

  /* v222 — 선생님 고르기: 분야 칩 1줄 + 카드 그리드 (첫 화면에 바로 보이도록 최상단 전면 배치) */
  const pick = recoList(ctx);
  const bookable = ctx.hasBookable();
  const condList222 = [{ id: '전체', label: '전체' }, ...CONDS.map((c) => ({ id: c.id, label: c.label }))];
  const condChips222 = condList222.map((c) => `<button class="chip222${pick.hcond === c.id ? ' is-on' : ''}" type="button" data-act="hcond" data-cond="${esc(c.id)}" aria-pressed="${pick.hcond === c.id}">${esc(c.label)}</button>`).join('');
  const cards222 = pick.list.length
    ? `<div class="tgrid222" id="homeGrid222">${pick.list.map(teacherCard222).join('')}</div>`
    : `<div class="empty222" id="homePickEmpty222">
        <p>${pick.hcond === '전체' ? `${esc(pick.regLabel)}에는 아직 선생님이 없어요` : `${esc(condLabelOf(pick.hcond))} 선생님은 ${esc(pick.regLabel)}에 아직 없어요`}</p>
        ${pick.elsewhere
    ? '<button class="btn soft" type="button" data-act="hregionAll">지역 전체에서 보기</button>'
    : '<button class="btn soft" type="button" data-act="find">선생님 찾기에서 보기</button>'}
        <p class="empty-sub222">상담으로 먼저 문의하시면 확인되는 대로 안내해 드려요.</p>
      </div>`;
  const pickSub222 = bookable
    ? '원하는 선생님을 고르고 바로 예약하세요'
    : (pick.list.length ? '프로필 심사 중인 선생님이에요 · 예약·결제는 확인 후 열려요' : '조건에 맞는 선생님을 찾아보세요');

  /* v181 — 홈 자주 묻는 질문: 상담 탭의 FAQ 데이터에서 핵심 6개를 그대로 가져온다(가짜 항목 없음) */
  const homeFaqs = ['첫 방문 평가는 정말 무료인가요?', '가격이 궁금해요', '포인트는 어떻게 적립되고 쓰나요?', '방문 재활 1회 금액에는 추가 비용이 있나요?', '환불·취소는 어떻게 되나요?', '우리 지역도 방문하나요?']
    .map((q) => FAQ.find((f) => f.q === q)).filter(Boolean);
  /* v169 · 홈 홍보 캐러셀 3장 — 연령대 포용 구성(부모님 세대 재활 · 40~60대 통증 · 수술 후 재활).
     v220 — 슬라이드는 버튼·링크 없는 비상호작용 '텍스트 요약' 배너로 단순화한다(슬라이드 내부 두 번째 CTA 0).
     v222 — 선생님 선택 화면이 먼저 보이도록 프로모는 가격 카드 아래로 내린다(자동 전환 OFF·수동 도트/스와이프 유지). */
  const heroSlides = [
    {
      img: 'assets/hero-home.jpg', w: 700, h: 712, alt: '집에서 손목과 손을 살피며 이야기하는 선생님',
      badge: '첫 방문 한정', title: '움직임·근력·균형,<br>40분 무료 평가부터',
      desc: '평가 결과를 보고 계속할지 정하세요.',
      label: '첫 방문 40분 무료 평가 안내',
    },
    {
      img: 'assets/promo-pain.jpg', w: 895, h: 1120, alt: '거실에서 50대 남성 고객의 어깨를 살피는 선생님',
      badge: '어깨·허리 통증', title: '오래 앉아 생긴 통증,<br>집에서 함께 풀어가요',
      desc: '퇴근 후나 주말에 집으로 방문해요.',
      label: '어깨·허리 통증 재활 안내',
    },
    {
      img: 'assets/promo-ortho.jpg', w: 895, h: 1120, alt: '거실에서 50대 여성 고객의 무릎 운동을 지도하는 선생님',
      badge: '수술 후 재활', title: '수술하고 나서가<br>정말 중요하니까요',
      desc: '퇴원 후 집에서 이어지는 무릎·어깨 재활을 1:1로 지도해요.',
      label: '수술 후 재활 안내',
    },
  ];

  const kg = u.kakaoGuest;
  const loginBanner = !u.loggedIn ? (kg ? `
  <div class="login-banner" id="homeKakaoBanner">
    <b>${esc(kg.nickname || '카카오')} 님, 카카오 로그인됨</b>
    <p>카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 돼요</p>
    <div class="lb-btns single">
      <button class="btn line" type="button" data-act="kakaoLink">휴대폰 번호 연결하기</button>
    </div>
  </div>` : `
  <div class="login-banner" id="homeLoginBanner">
    <b>로그인하면 예약·기록·채팅이 이어져요</b>
    <p>${GUEST_POLICY.guest}</p>
    <div class="lb-btns">
      <button class="btn kk" type="button" data-act="loginKakao" aria-label="카카오로 시작하기"><span class="kk-sym" aria-hidden="true"><svg viewBox="0 0 24 24" focusable="false"><path fill="currentColor" d="M12 3.2c-5.1 0-9.2 3.2-9.2 7.2 0 2.6 1.7 4.8 4.3 6.1l-1.1 4c-.1.4.3.7.6.5l4.7-3.1c.2 0 .4.1.7.1 5.1 0 9.2-3.2 9.2-7.2S17.1 3.2 12 3.2z"/></svg></span>카카오로 시작</button>
      <button class="btn line" type="button" data-act="loginPhone" aria-label="휴대폰 번호로 시작하기">번호로 시작</button>
    </div>
  </div>`) : '';

  /* v189 — 지역 칩: '전체' 대신 고객이 실제로 예약·상담하는 두 지역을 그대로 적는다 */
  const pillLabel = ctx.region(ctx.state.homeRegion).id === 'all' ? '일산동구·파주' : ctx.region(ctx.state.homeRegion).short;

  /* v222 — 홈 순서: 압축 히어로(가치 1줄 + 첫 결제 무료 평가 쿠폰 칩) → 선생님 고르기(칩+카드)
     → 상담 보조 링크 → 모집 1줄 배너 → 가격(쿠폰 문구) → 프로모 → 더 알아보기 → 안내 */
  return `
  <div class="home-head">
    <p class="logo">똑똑<i>쌤</i></p>
    <div class="spacer"></div>
    <button class="loc-pill" id="locPill" type="button" data-act="region" aria-label="방문 지역 선택">
      ${icon('pin', { size: 14, stroke: 2 })}<span data-home-region>${pillLabel}</span>${icon('chev-down', { size: 14, stroke: 2 })}
    </button>
    <button class="iconbtn" type="button" data-act="noti" aria-label="알림">${icon('bell', { size: 23, stroke: 2 })}</button>
  </div>

  <!-- v222 · 히어로 압축 — 가치 1줄 + '첫 결제 시 40분 무료 평가 쿠폰' 핵심 혜택 칩 + 안심 1줄 -->
  <section class="hello222" aria-label="똑똑쌤 소개">
    <p class="hello-kicker222">집으로 오는 방문재활</p>
    <h1>원하는 선생님을<br>직접 고르세요</h1>
    <p class="coupon-hero222" id="homeCouponHero222">${icon('ticket', { size: 16, stroke: 2 })}<span>첫 결제 시 40분 무료 평가 쿠폰</span></p>
    <div class="trust-line214" id="homeTrust209" role="list" aria-label="똑똑쌤 신뢰 기준">${trust}</div>
  </section>

  <!-- v222 · 블록 1 — 선생님 고르기: 분야 칩 1줄 가로 스크롤 + 선생님 카드 그리드(첫 화면 최상단) -->
  <section class="sec pick222" id="homePick222" aria-label="선생님 고르기">
    <div class="sec-head">
      <div><h2>선생님을 골라 보세요</h2><p id="homePickSub222">${esc(pickSub222)}</p></div>
      <button class="more" type="button" data-act="find">찾기 ${icon('chev-right', { size: 15, stroke: 2 })}</button>
    </div>
    <div class="chips222" id="homeConds222" role="group" aria-label="전문 분야 선택">${condChips222}</div>
    ${cards222}
    <button class="consult-link222 hello-main209" type="button" data-act="consult" data-plan="eval">${icon('chat', { size: 16, stroke: 2 })}상담으로 먼저 문의하기</button>
  </section>

  <!-- v222 · 블록 2 — 파트너 선생님 모집 1줄 배너 -->
  <button class="recruit222" type="button" data-act="teacherApply" aria-label="선생님 지원하기 · 내 시간에 맞춰 일하고, 높은 수당을 받아요">
    <span class="rc-ic" aria-hidden="true">${icon('megaphone', { size: 18, stroke: 2 })}</span>
    <span class="rc-t"><b>내 시간에 맞춰 일하고, 높은 수당을 받아요</b><small>선생님 지원하기</small></span>
    ${icon('chev-right', { size: 18, stroke: 2 })}
  </button>

  ${loginBanner}

  ${hasNext ? `<button class="next-card" type="button" data-act="manage" style="display:block;width:calc(100% - 40px);text-align:left;margin:16px 20px 0">
    <p class="eyebrow">다음 방문</p>
    <h3>${esc(ctx.dateLabelIso(r.dateIso))} ${esc(r.time)}<br>${esc(ctx.teacherSubject(nextP))} 방문해요</h3>
    <p style="margin-bottom:6px">${esc(nextPlan)} · ${esc(r.addr || '')}</p>
    <span class="status-pill status-pill--${r.status === 'confirmed' ? 'confirmed' : 'requested'}"><i></i>${r.status === 'confirmed' ? '예약 확정' : '예약 요청 · 선생님 확인 대기'}</span>
  </button>` : ''}

  <div class="pad">
    <!-- v222 · 블록 3 — 가격(압축) · 첫 결제 시 40분 무료 평가 쿠폰 포함 -->
    <div class="sec home-price220" id="homePrice220">
      <div class="price-card">
        <h3>가격, 숨기지 않아요</h3>
        <p class="price-benefit222">${icon('ticket', { size: 16, stroke: 2 })}<span>첫 결제 시 40분 무료 평가 쿠폰 포함</span></p>
        <p>가격은 VAT 포함 · 결제일부터 90일 · 방문 24시간 전 100% 환불</p>
        <button class="price-policy" type="button" data-act="policy">환불 정책 · 문의 보기 ${icon('chev-right', { size: 13, stroke: 2 })}</button>
        <div class="price-rows">
          <button class="price-row" type="button" data-act="${bookable ? 'book' : 'consult'}" data-plan="eval">
            <span class="l"><b>첫 방문 평가</b><span>40분 · 움직임·근력·균형</span></span>
            <span class="r"><b>무료</b><span>휴대폰 번호 기준 1회</span></span>
          </button>
          <button class="price-row" type="button" data-act="${bookable ? 'book' : 'consult'}" data-plan="once">
            <span class="l"><b>방문 재활 1회</b><span>60분 · 맞춤 운동 1회</span></span>
            <span class="r"><b>${won(BRAND.price)}원</b><span>VAT 포함</span></span>
          </button>
          <button class="price-row" type="button" data-act="${bookable ? 'book' : 'consult'}" data-plan="pack">
            <span class="l"><b>10회 이용권</b><span>60분 × 10회 · 회당 ${won(BRAND.price)}원</span></span>
            <span class="r"><b>${won(BRAND.pack10)}원</b><span>VAT 포함 · 완주 시 ${won(BRAND.reward)}P 적립</span></span>
          </button>
        </div>
        <!-- v214 — 고객 화면에는 내부 수수료를 두지 않고, 구매 전 게스트에게는 확정 날짜 대신 조건형 유효기간만 보여 준다 -->
        <!-- v219 — 작은 안내문은 기본 접힘(details) -->
        <details class="price-rule-more219" id="homePriceRules219">
          <summary>포인트 · 유효기간 안내 <span aria-hidden="true">+</span></summary>
          <div class="price-rule198" id="homeRules198">
            <p id="homePointRule198"><b>포인트</b> 10회를 마치고 결제가 확정되면 7일 뒤 ${won(BRAND.reward)}P · 결제 금액의 30%까지 사용 · 12개월 유효</p>
            <p id="homeValidDates214"><b>이용권 유효기간</b> 구매 후 90일 · <b>포인트 유효기간</b> 적립 후 12개월</p>
          </div>
        </details>
      </div>
    </div>

    <!-- v222 · 블록 4 — 프로모 슬라이드: 버튼·링크 없는 텍스트 요약 배너(선생님 선택 아래로 이동) -->
    <div class="hero-carousel" id="heroCarousel" aria-roledescription="carousel" aria-label="똑똑쌤 홍보 슬라이드">
      <div class="hero-track" id="heroTrack" role="group" aria-label="홍보 슬라이드 전체 보기">
        ${heroSlides.map((s, i) => `
        <div class="hero-card${i === 0 ? ' is-first' : ''}" role="group" aria-roledescription="슬라이드" aria-label="${i + 1} / ${heroSlides.length} 슬라이드 — ${esc(s.label)}" data-slide="${i + 1}">
          <img ${(i === 0 && !gateShowing(ctx)) ? `src="${s.img}" fetchpriority="high"` : `data-src="${s.img}"`} onerror="if(!this.dataset.fb){this.dataset.fb='1';this.src='https://lcarisma-ctrl.github.io/-/assets/${s.img.split('/').pop()}';}else{this.closest('.hero-card').classList.add('is-noimg');this.style.visibility='hidden';}" width="${s.w}" height="${s.h}" alt="${s.alt}" decoding="async">
          <span class="shade" aria-hidden="true"></span>
          <div class="cap">
            <span class="badge coral">${s.badge}</span>
            <h2>${s.title}</h2>
            <p>${s.desc}</p>
          </div>
        </div>`).join('')}
      </div>
      <div class="hero-dots" role="group" aria-label="홍보 슬라이드 선택">
        ${heroSlides.map((s, i) => `<button class="hero-dot${i === 0 ? ' is-on' : ''}" type="button" aria-current="${i === 0 ? 'true' : 'false'}" data-hero-dot="${i}" aria-label="${i + 1} / ${heroSlides.length} 슬라이드${i === 0 ? ' · 현재' : ''}"></button>`).join('')}
      </div>
      <!-- v221 — 자동 전환 중단(뮤즈 id:839): 도트·스와이프로만 넘기므로 일시정지 버튼을 두지 않는다 -->
    </div>

    <!-- v220 · 블록 5 — 더 알아보기: 자가 측정·이용 과정·후기·FAQ·병원 비교를 한 접힘 블록으로 모은다(기본 접힘) -->
    <div class="sec" id="homeMore">
      <details class="home-more214 home-more220" id="homeMoreAll220">
        <summary><span><b>더 알아보기</b><small>자가 측정 · 이용 과정 · 후기 · FAQ · 병원 비교</small></span><em>펼치기 +</em></summary>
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

          <section class="hm220-sub" id="homeSteps220" aria-label="이렇게 시작해요">
            <h4 class="hm220-h">이렇게 시작해요</h4>
            <p class="hm220-p home-sub209">${bookable ? '면허를 확인한 선생님이 집으로 방문해요. 첫 결제 시 40분 무료 평가 쿠폰이 함께 적용돼요.' : '면허를 확인한 선생님이 집으로 방문할 예정이에요. 지금은 상담을 먼저 받아요.'}</p>
            <div class="steps">
              <div class="step"><span class="n">1</span><div><b>${bookable ? '선생님 고르고 무료 평가 요청' : '선생님 고르고 상담 신청하기'}</b><p>${bookable ? '원하는 선생님을 고르고 날짜를 정하면 돼요.' : '카카오톡이나 상담으로 남겨 주시면 확인 후 예약을 안내해요.'}</p></div></div>
              <div class="step"><span class="n">2</span><div><b>집에서 평가</b><p>움직임·근력·균형을 살펴보고 목표를 함께 정해요.</p></div></div>
              <div class="step"><span class="n">3</span><div><b>맞춤 재활 시작</b><p>방문할 때마다 기록이 남고, 10회를 마치면 ${won(BRAND.reward)}P를 드려요.</p></div></div>
            </div>
          </section>

          <section class="hm220-sub" id="homeReviews" aria-label="확인된 후기">
            <h4 class="hm220-h">확인된 후기</h4>
            <p class="hm220-p">실제 방문을 마친 분들이 남긴 후기만 보여드려요</p>
            ${reviews.length
    ? `${reviews.map(reviewCardHtml).join('')}<p class="notice" style="margin-top:6px">운영 확인(승인)을 거친 후기에만 별점이 표시돼요. 가짜 후기·가짜 별점은 넣지 않아요.</p>`
    : '<div class="review-empty"><b>아직 후기가 없어요</b><p>실제 방문을 마친 분의 후기만 올라와요.</p></div>'}
          </section>

          <details class="home-more214 home-subdet220" id="homeFaqMore214">
            <summary><span><b>자주 묻는 질문</b><small>가격·환불·이용 방법 ${homeFaqs.length}개</small></span><em>펼치기 +</em></summary>
            <div class="home-faq">
              ${homeFaqs.map((f) => `<details><summary>${esc(f.q)}</summary><div class="faq-a">${f.a}</div></details>`).join('')}
            </div>
            <button class="more" type="button" data-act="gofaq" style="margin-top:10px">상담 탭 Q&amp;A 전체 보기 ${icon('chev-right', { size: 15, stroke: 2 })}</button>
          </details>

          <details class="home-more214 home-subdet220" id="homeCompare214">
            <summary><span><b>병원 통원 vs 똑똑쌤</b><small>왜 집에서 할까요</small></span><em>펼치기 +</em></summary>
            <div class="cmp-card">
              <div class="cmp-row h"><span></span><span>병원 통원</span><span class="us">똑똑쌤</span></div>
              ${COMPARE_ROWS.map((r2) => `<div class="cmp-row"><span>${r2[0]}</span><span>${r2[1]}</span><span class="us">${r2[2]}</span></div>`).join('')}
            </div>
          </details>
        </div>
      </details>
    </div>

    <!-- v221 — 홈 하단 중복 CTA 제거 · v222 상담은 선생님 고르기 아래 보조 링크 1개 -->

    <!-- v220 · 블록 7 — 작은 고지·사업자 정보는 기본 접힘(details) -->
    <details class="legal-more219" id="homeLegal219">
      <summary>안내 · 사업자 정보 <small>의료기관 아님 · 문의처</small></summary>
      <div class="legal">
        <p>문의는 <a href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="color:var(--blue-d);font-weight:700">카카오 채널</a>이나 상담 탭에서 남겨 주세요.</p>
        <p>똑똑쌤은 의료기관이 아니에요. 진단이나 치료를 대신하지 않아요. 재활 운동은 담당 의료진과 상의한 뒤 진행해 주세요.</p>
        <p class="biz-line">똑똑쌤 · 대표 ${BRAND.biz.ceo} · 사업자등록번호 ${BRAND.biz.regNo} · 통신판매업 신고 ${BRAND.biz.mailOrder} · ${BRAND.biz.addr}</p>
        <p>선생님 정보는 확인이 끝나면 실제 정보로 보여드려요.</p>
        <p class="biz-line">특허 제10-2490501호 보유 · 지식경제부(현 산업통상자원부) 국가 R&D 사업 연구원 출신이 직접 개발</p>
      </div>
    </details>
  </div>`;
}

/* v169 · 홈 히어로 홍보 캐러셀 — 자동 전환(4.5초)·스와이프·점 표시기. render 마다 이전 타이머 정리
   v171 — 대표님 12:01 실기기 피드백("아래 점을 슬라이드도 맞지만 사진을 스와이프 하면 넘어가게"):
          touch-action pan-x pan-y + 명시적 터치/마우스 스와이프(|dx|≥38px · |dx|>|dy|×1.2) → 시작 슬라이드 기준 ±1장 이동 ·
          스와이프 직후 350ms click 무시(상담/예약 화면으로 오인 이동 방지) · 자동 전환 일시 정지 후 재개 */
let heroTimer = null;
let heroCleanup = null;
/* v221 — 뮤즈 id:839: 프로모 배너 자동 전환 기본 OFF · 사용자가 도트·스와이프로 직접 넘길 때만 전환 */
const HERO_AUTOPLAY = false;
const HERO_INTERVAL = 9000;   /* 자동 전환을 쓸 경우의 간격(참고값) — 기본은 시작하지 않는다 */
const HERO_SWIPE_MIN = 38;
function stopHeroCarousel() {
  if (heroTimer) { clearInterval(heroTimer); heroTimer = null; }
  if (heroCleanup) { try { heroCleanup(); } catch (_) {} heroCleanup = null; }
  try { if (window.__ttHeroCarousel) window.__ttHeroCarousel.autoplay = false; } catch (_) {}
  try { delete window.__ttHeroPauseToggle; } catch (_) {}
}
function setupHeroCarousel(el, ctx) {
  const track = el.querySelector('#heroTrack');
  if (!track) return;
  const slides = Array.from(track.querySelectorAll('.hero-card'));
  const dots = Array.from(el.querySelectorAll('.hero-dot'));
  const n = slides.length;
  if (!n) return;
  let idx = 0;
  let pausedUntil = 0;
  let userPaused = false;
  const pauseBtn = el.querySelector('#heroPause');
  let lockUntil = 0;
  let down = null;
  let raf = 0;
  let settleTimer = 0;
  let reduce = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  let inView = true;
  let io = null;
  if (typeof IntersectionObserver !== 'undefined') {
    try {
      io = new IntersectionObserver((es) => { inView = es[0].isIntersecting; if (inView) pausedUntil = Date.now() + 1500; }, { threshold: 0.15 });
      io.observe(el);
    } catch (_) { io = null; }
  }
  el.addEventListener('focusin', () => { pausedUntil = Date.now() + 6000; });
  const step = () => Math.max(1, track.clientWidth || 1);
  /* v218 — 게이트 첫 화면 뒤에선 홈 히어로 사진을 받지 않는다(첫 로드 절감). 게이트가 닫히면 활성 슬라이드만 로드 */
  let gateDeferTimer = 0;
  let heroGateBlock = gateShowing(ctx);
  const loadSlideImg = (i) => {
    if (heroGateBlock) return;
    const img = slides[i] && slides[i].querySelector('img[data-src]');
    if (img && !img.getAttribute('src')) img.setAttribute('src', img.getAttribute('data-src'));
  };
  const stopGateDefer = () => { if (gateDeferTimer) { clearInterval(gateDeferTimer); gateDeferTimer = 0; } };
  if (heroGateBlock) {
    gateDeferTimer = setInterval(() => {
      if (gateShowing(ctx)) return;
      heroGateBlock = false;
      clearInterval(gateDeferTimer); gateDeferTimer = 0;
      loadSlideImg(idx);
    }, 200);
  }
  const setActive = (i) => {
    idx = ((i % n) + n) % n;
    /* v215 — 오프스크린 슬라이드 이미지는 첫 로드에 함께 받지 않고, 활성 슬라이드가 될 때만 요청한다 */
    loadSlideImg(idx);
    dots.forEach((d, k) => {
      const on = k === idx;
      d.classList.toggle('is-on', on);
      d.setAttribute('aria-current', on ? 'true' : 'false');
      d.setAttribute('aria-label', `${k + 1} / ${n} 슬라이드${on ? ' · 현재' : ''}`);
    });
    /* v218 — 오프스크린 슬라이드는 스크린리더에서 제외
       v220 — 슬라이드는 버튼이 아닌 텍스트 요약 배너(탭 순서에 들어가지 않는다) */
    slides.forEach((s, k) => {
      s.removeAttribute('tabindex');
      if (k === idx) s.removeAttribute('aria-hidden'); else s.setAttribute('aria-hidden', 'true');
    });
    try { window.__ttHeroCarousel = { index: idx, count: n, autoplay: !!(HERO_AUTOPLAY && heroTimer), intervalMs: HERO_AUTOPLAY ? HERO_INTERVAL : 0 }; } catch (_) {}
  };
  const go = (i, smooth = true) => {
    const to = ((i % n) + n) % n;
    const animate = !!(smooth && !reduce);
    lockUntil = Date.now() + (animate ? 700 : 0);
    track.scrollTo({ left: to * step(), behavior: animate ? 'smooth' : 'auto' });
    setActive(to);
    /* v171 — 네이티브 스냅·관성 스크롤과 스크립트 스크롤이 겹칠 때 최종 위치를 한 번 더 빚어맞춘다 */
    if (settleTimer) clearTimeout(settleTimer);
    settleTimer = setTimeout(() => {
      settleTimer = 0;
      if (down || !document.body.contains(track)) return;
      const want = to * step();
      if (Math.abs(track.scrollLeft - want) > 2) track.scrollTo({ left: want, behavior: 'auto' });
    }, 480);
  };
  const onScroll = () => {
    if (raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      if (Date.now() < lockUntil) return; /* 프로그램 이동 중에는 활성 점을 되돌리지 않는다 */
      const i = Math.round(track.scrollLeft / step());
      if (i !== idx && i >= 0 && i < n) setActive(i);
    });
  };
  const onDot = (e) => {
    const d = e.target.closest ? e.target.closest('[data-hero-dot]') : null;
    if (!d) return;
    e.preventDefault(); e.stopPropagation();
    pausedUntil = Date.now() + 6000;
    go(Number(d.dataset.heroDot));
  };
  /* 스와이프 판정 — 시작 시점의 슬라이드(startIdx)를 붙잡아 네이티브 스크롤·scroll 이벤트와 겹쳐도 한 장만 넘어가게 한다 */
  const startSwipe = (x, y) => { if (settleTimer) { clearTimeout(settleTimer); settleTimer = 0; } down = { x, y, t: Date.now(), startIdx: idx }; };
  const endSwipe = (x, y) => {
    if (!down) return;
    const d = down; down = null;
    const dx = x - d.x, dy = y - d.y;
    if (Math.abs(dx) < HERO_SWIPE_MIN || Math.abs(dx) <= Math.abs(dy) * 1.2) return;
    pausedUntil = Date.now() + 6000;      /* 자동 전환 일시 정지 후 재개 */
    go(d.startIdx + (dx < 0 ? 1 : -1));
  };
  const onTouchStart = (e) => { const t = e.touches && e.touches[0]; if (t) startSwipe(t.clientX, t.clientY); };
  const onTouchEnd = (e) => {
    const t = (e.changedTouches && e.changedTouches[0]) || (e.touches && e.touches[0]);
    if (!t) { down = null; return; }
    endSwipe(t.clientX, t.clientY);
  };
  const onTouchCancel = () => { down = null; };
  const onPointerDown = (e) => { if (e.pointerType === 'touch') return; startSwipe(e.clientX, e.clientY); };
  const onPointerUp = (e) => { if (e.pointerType === 'touch') return; endSwipe(e.clientX, e.clientY); };
  const onPointerCancel = (e) => { if (e.pointerType === 'touch') return; down = null; };
  track.addEventListener('scroll', onScroll, { passive: true });
  const dotWrap = el.querySelector('.hero-dots');
  if (dotWrap) dotWrap.addEventListener('click', onDot);
  track.addEventListener('touchstart', onTouchStart, { passive: true });
  track.addEventListener('touchend', onTouchEnd, { passive: true });
  track.addEventListener('touchcancel', onTouchCancel, { passive: true });
  track.addEventListener('pointerdown', onPointerDown, { passive: true });
  track.addEventListener('pointerup', onPointerUp, { passive: true });
  track.addEventListener('pointercancel', onPointerCancel, { passive: true });
  heroCleanup = () => {
    stopGateDefer();
    try { if (io) io.disconnect(); } catch (_) {}
    try { track.removeEventListener('scroll', onScroll); } catch (_) {}
    try { if (dotWrap) dotWrap.removeEventListener('click', onDot); } catch (_) {}
    try {
      if (settleTimer) { clearTimeout(settleTimer); settleTimer = 0; }
      track.removeEventListener('touchstart', onTouchStart); track.removeEventListener('touchend', onTouchEnd);
      track.removeEventListener('touchcancel', onTouchCancel);
      track.removeEventListener('pointerdown', onPointerDown); track.removeEventListener('pointerup', onPointerUp);
      track.removeEventListener('pointercancel', onPointerCancel);
    } catch (_) {}
    try { if (raf) cancelAnimationFrame(raf); } catch (_) {}
  };
  setActive(0);
  /* v182 — 자동 넘김을 멈추고 다시 시작할 수 있는 버튼(접근성: 자동 움직임 제어) */
  const paintPause = () => {
    if (!pauseBtn) return;
    pauseBtn.hidden = !!reduce;
    pauseBtn.setAttribute('aria-pressed', String(!!userPaused));
    pauseBtn.setAttribute('aria-label', userPaused ? '홍보 슬라이드 자동 넘김 다시 시작' : '홍보 슬라이드 자동 넘김 잠시 멈춤');
    pauseBtn.innerHTML = icon(userPaused ? 'play' : 'pause', { size: 18, stroke: 2 });
  };
  const startTimer = () => {
    if (!HERO_AUTOPLAY) return;   /* v221 — 자동 전환 기본 OFF */
    if (reduce || userPaused) return;
    if (heroTimer) { clearInterval(heroTimer); heroTimer = null; }
    heroTimer = setInterval(() => {
      if (document.hidden || userPaused || !inView || heroGateBlock) return;
      if (Date.now() < pausedUntil) return;
      if (el.matches && el.matches(':focus-within')) { pausedUntil = Date.now() + 3000; return; }
      if (!document.body.contains(track)) { stopHeroCarousel(); return; }
      if (!track.clientWidth) return;
      go(idx + 1);
    }, HERO_INTERVAL);
    try { window.__ttHeroCarousel = { index: idx, count: n, autoplay: true, userPaused: false, intervalMs: HERO_INTERVAL }; } catch (_) {}
  };
  window.__ttHeroPauseToggle = () => {
    userPaused = !userPaused;
    paintPause();
    if (userPaused) {
      if (heroTimer) { clearInterval(heroTimer); heroTimer = null; }
      try { window.__ttHeroCarousel = { index: idx, count: n, autoplay: false, userPaused: true, intervalMs: HERO_INTERVAL }; } catch (_) {}
    } else {
      pausedUntil = 0;
      startTimer();
    }
  };
  paintPause();
  if (HERO_AUTOPLAY) startTimer();
  try {
    const mq = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
    if (mq && mq.addEventListener) mq.addEventListener('change', (e) => {
      reduce = e.matches; paintPause();
      if (reduce) { if (heroTimer) { clearInterval(heroTimer); heroTimer = null; } } else startTimer();
    });
  } catch (_) {}
  if (ctx && ctx.onLeave) ctx.onLeave(() => { stopHeroCarousel(); });
}

/* v220 — 홈 프로모 슬라이드는 버튼·링크 없는 텍스트 요약 배너(두 번째 CTA 0). 빠른 찾기 직행(goQuickFind) 제거
   v222 — 선생님 카드 · 분야 칩(홈 안 필터) · 모집 배너 · 보조 상담 링크 */

export function mount(el, ctx) {
  stopHeroCarousel();
  setupHeroCarousel(el, ctx);
  loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'loginKakao') { ctx.openAuth({ intent: 'login' }); setTimeout(() => { const k = document.getElementById('authKakao'); if (k) k.click(); }, 40); }
    else if (act === 'loginPhone') ctx.openAuth({ intent: 'login', mode: 'phone' });
    else if (act === 'kakaoLink') ctx.openAuth({ intent: 'login', mode: 'phone', purpose: 'link' });
    else if (act === 'noti') ctx.sheets.openNotifs(ctx);
    else if (act === 'policy') ctx.sheets.openPolicy(ctx);
    else if (act === 'teacherApply') ctx.sheets.openApply(ctx);
    else if (act === 'hcond') {
      /* v222 — 홈 안에서 분야 칩으로 선생님 카드를 바로 거른다(화면 이동 없이) */
      ctx.state.homeCond = normalizeCond(b.dataset.cond);
      ctx.save();
      ctx.rerender();
    } else if (act === 'hregionAll') {
      ctx.state.homeRegion = 'all';
      ctx.save();
      ctx.rerender();
    } else if (act === 'heropause') { if (window.__ttHeroPauseToggle) window.__ttHeroPauseToggle(); }
    else if (act === 'gofaq') ctx.go('consult', { anchor: 'faq' });
    else if (act === 'my') ctx.go('my');
    else if (act === 'region') ctx.sheets.openRegion(ctx);
    else if (act === 'cond') {
      /* v170 — 홈 상태 탭: 분야 id 정규화 + 이전 검색어·필터에 막히지 않게 비우고, 고른 지역에 맞는 선생님이 없으면 지역 전체로 보여준다 */
      const cond = normalizeCond(b.dataset.cond);
      const f = ctx.state.find;
      /* v176 — 홈에서 고른 지역(homeRegion)을 기준으로 찾기 필터·목록을 함께 맞춘다 */
      const keepRegion = ctx.state.homeRegion || f.region || 'all';
      ctx.state.find = Object.assign({}, f, { cond, region: keepRegion, q: '', favOnly: false, gender: '전체', career: '전체', day: '전체', time: '전체' });
      const regLabel = keepRegion !== 'all' ? ctx.region(keepRegion).label : '';
      const inRegion = PARTNERS.some((p) => (keepRegion === 'all' || p.areas.includes(regLabel)) && (p.field === cond || p.fieldLabel === cond));
      const anywhere = PARTNERS.some((p) => p.field === cond || p.fieldLabel === cond);
      if (keepRegion !== 'all' && !inRegion && anywhere) { ctx.state.find.region = 'all'; ctx.state.homeRegion = 'all'; }
      ctx.state._findCondKeep = true; /* v182 — 홈에서 고른 분야로 들어가는 1회는 찾기 재진입 초기화를 건너뛴다 */
      ctx.save();
      ctx.go('find');
    } else if (act === 'tool') {
      if (b.dataset.kind === 'fall') ctx.sheets.openFallCheck(ctx); else ctx.sheets.openChairCheck(ctx);
    } else if (act === 'pcard') ctx.go(`detail/${b.dataset.id}`, { push: true });
    else if (act === 'find') {
      /* v176 — 홈 '전체 보기'는 지역·찜 필터까지 풀고 전체 선생님(4명)을 보여 준다 */
      ctx.state.homeRegion = 'all';
      ctx.state.homeCond = '전체';
      ctx.state.find = Object.assign({}, ctx.state.find, { cond: '전체', region: 'all', q: '', favOnly: false, showAll: false, gender: '전체', career: '전체', day: '전체', time: '전체' });
      ctx.state._findFavKeep = false;
      ctx.save();
      ctx.go('find');
    }
    else if (act === 'records') { ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }
    else if (act === 'manage') { ctx.state.manageTab = 'schedule'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }
    else if (act === 'book') {
      /* v214 — 심사 중(bookable=false)에는 예약 화면 대신 무료 평가 상담으로 보낸다 */
      if (!ctx.hasBookable()) {
        const pid0 = b.dataset.plan || 'eval';
        ctx.state.consult = Object.assign({}, ctx.state.consult, { planId: pid0, type: pid0 === 'eval' ? '첫 방문 평가' : '가격·이용권', _formOpen211: true });
        ctx.state._consultKeepPlan = true;
        ctx.state._consultKeepForm = true;
        ctx.go('consult', { anchor: 'inquiry' });
        return;
      }
      ctx.bookOrConsult(b.dataset.plan || 'eval');
    } else if (act === 'consult') {
      /* v180 — 히어로의 가격/평가 버튼에서 상담으로 이어질 때도 상품 맥락을 유지한다
         v218 — 40~60대 1탭 단축: 상담 화면에서 이름·연락처 폼을 바로 펼친 채로 문의 앵커로 이동 */
      const pid = b.dataset.plan || 'eval';
      ctx.state.consult = Object.assign({}, ctx.state.consult, { planId: pid, type: '첫 방문 평가', _formOpen211: true });
      ctx.state._consultKeepPlan = true;
      ctx.state._consultKeepForm = true;
      ctx.go('consult', { anchor: 'inquiry' });
    }
  });
}
