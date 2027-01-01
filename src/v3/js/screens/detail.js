import { icon } from '../icons.js';
import { BRAND, POLICY, PARTNERS, daysLabel, won, isPartnerBookable, isPartnerApproved, isExamplePartner, REFUND_FULL, normalizeCond, partnerMatchBasis, condLabelOf, RECOVERY_GUIDE, detailGuideFor, consultPrefillFor, avatarHtml, partnerBadgeOf, monogramOf, FREE_EVAL_SENTENCE } from '../data.js';
import { live, loadReviews, reviewsForTeacher, reviewSummaryOf } from '../core/live.js';
import { reviewCardHtml } from './home.js';

function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }

export const title = '선생님 소개 — 똑똑쌤';

const partnerOf = (id) => PARTNERS.find((p) => p.id === id) || PARTNERS[0];
/* v225 — 상세 지역 표기: 고객에게 약속한 상담 가능 지역 한 가지로 쓴다 + 예약 가능일 때만 '바로 예약' */
const DETAIL_REGION = '일산동구·파주';

/* v231 — '이런 분께 맞아요' 체크리스트(분야별 2~3항목 · 진단·치료 표현 없이 일상 말로) */
const FIT_BY_FIELD = {
  '뇌졸중·신경계': ['뇌졸중·뇌손상 후 한쪽 마비가 있어요', '걷기·균형·낙상 예방 운동이 필요해요', '집에서 옷 입기·식사 같은 일상 동작을 다시 연습하고 싶어요'],
  '근골격계·수술 후': ['무릎·어깨·허리 수술 뒤 집에서 재활을 이어가고 싶어요', '관절 움직임과 근력을 다시 올리고 싶어요', '통증 때문에 움직임이 줄어 걱정돼요'],
  '노인·보행 재활': ['걸음이 느려지거나 휘청거려요', '낙상이 걱정돼 근력 운동이 필요해요', '혼자 집 안을 오가는 일이 불편해요'],
  '작업치료·일상생활': ['옷 입기·식사·씻기 같은 일상 동작이 어려워요', '손·팔을 다시 유연하게 쓰고 싶어요', '기억·집중력 같은 인지 기능도 함께 운동하고 싶어요'],
  '언어·연하치료': ['말하기·삼킴이 어려워졌어요', '의사소통과 식사 연습이 필요해요'],
  '소아 재활': ['아이 발달에 맞는 운동이 필요해요', '집에서 놀이처럼 이어가는 재활을 원해요'],
};
function fitItemsOf(p) {
  const f = p.field || p.fieldLabel || '';
  return FIT_BY_FIELD[f] || FIT_BY_FIELD[p.fieldLabel] || ['집에서 1:1 재활 운동을 받고 싶어요', '병원·센터에서 배운 운동을 집에서 이어가고 싶어요'];
}

/* v254 — 승인 선생님 확장 프로필(relay v2.14 /api/teachers/approved):
   핵심 경력 · 주요 교육/이수 · 보유 특허. 값이 비면 섹션 자체를 그리지 않는다(빈 상자·가짜 채움 0).
   · 특허명은 등록번호로 확인된 정확한 명칭만 붙인다 — 모르는 번호는 서버 문구(등록특허 제…호)만 그대로 보여준다.
   · 이름은 서버가 publicNameConsent 를 반영해 내려준 값(name)을 그대로 쓴다. */
const PATENT_TITLE_BY_NO = {
  '10-2490501': '장애인 재활 지원 시스템 및 그 운용 방법',
};
function patentOf(raw) {
  const s = String(raw == null ? '' : raw).trim();
  if (!s) return null;
  let title = '';
  Object.keys(PATENT_TITLE_BY_NO).forEach((no) => { if (!title && s.indexOf(no) >= 0) title = PATENT_TITLE_BY_NO[no]; });
  return { raw: s, title };
}
/* v254 — 경력 표기: careerYears(숫자) 우선, 없으면 서버 경력 문구('20년' 등)를 '경력 20년'으로 맞춘다. */
function careerLabelOf(p) {
  if (!p) return '';
  const n = Number(p.careerYears);
  if (Number.isFinite(n) && n > 0) return `경력 ${Math.round(n)}년`;
  const c = String(p.career || '').trim();
  if (!c) return '';
  return `경력 ${/^\d+$/.test(c) ? `${c}년` : c}`;
}
function extendedProfileHtml(p, show) {
  if (!show || !p) return '';
  const highlights = Array.isArray(p.careerHighlights) ? p.careerHighlights : [];
  const education = Array.isArray(p.education) ? p.education : [];
  const pat = patentOf(p.patent);
  let out = '';
  if (highlights.length) {
    out += `
    <!-- v254 — 핵심 경력(승인 선생님 확장 프로필 · 빈 값이면 섹션 숨김) -->
    <section class="sec v254-sec" id="detailCareerSec254" aria-labelledby="detailCareerH254">
      <div class="sec-head"><h3 id="detailCareerH254">핵심 경력</h3><span class="v254-count">${highlights.length}개</span></div>
      <ul class="v254-list" id="detailCareerList254">
        ${highlights.map((t) => `<li class="v254-row"><span class="v254-ic" aria-hidden="true">${icon('badge-check', { size: 15 })}</span><span class="v254-t">${esc(t)}</span></li>`).join('')}
      </ul>
    </section>`;
  }
  if (education.length) {
    out += `
    <!-- v254 — 주요 교육/이수 -->
    <section class="sec v254-sec" id="detailEduSec254" aria-labelledby="detailEduH254">
      <div class="sec-head"><h3 id="detailEduH254">주요 교육 · 이수</h3><span class="v254-count">${education.length}개</span></div>
      <ul class="v254-list" id="detailEduList254">
        ${education.map((t) => `<li class="v254-row"><span class="v254-ic is-edu" aria-hidden="true">${icon('check', { size: 14 })}</span><span class="v254-t">${esc(t)}</span></li>`).join('')}
      </ul>
    </section>`;
  }
  if (pat) {
    out += `
    <!-- v254 — 보유 특허 -->
    <section class="sec v254-sec" id="detailPatentSec254" aria-labelledby="detailPatentH254">
      <div class="sec-head"><h3 id="detailPatentH254">보유 특허</h3></div>
      <div class="v254-patent" id="detailPatentCard254">
        <span class="v254-patent-ic" aria-hidden="true">${icon('verified', { size: 22 })}</span>
        <div class="v254-patent-txt">${pat.title ? `<b class="v254-patent-name">「${esc(pat.title)}」</b>` : ''}<span class="v254-patent-no">${esc(pat.raw)}</span></div>
      </div>
    </section>`;
  }
  return out;
}

/* v217 — credRow·row 도 값(b·s·v)을 항상 이스케이프한다(승인 선생님 면허 등 외부 문자열이 innerHTML로 샜던 지점) */
function credRow(ic, b, s) {
  return `<div class="cred"><span class="ic">${icon(ic, { size: 20, stroke: 2 })}</span><div><b>${esc(b)}</b><span>${esc(s)}</span></div></div>`;
}
const row = (k, v) => `<div class="row"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span></div>`;

export function html(ctx, id) {
  const p = partnerOf(id);
  /* v225 — 상태 3종: 예시(S0: example:true) / 확인 완료 · 예약 준비 중(S1: approved, 보험 전) / 예약 가능(S2: bookable) */
  const example = isExamplePartner(p) || (!isPartnerApproved(p) && !isPartnerBookable(p));
  const approved = isPartnerApproved(p);
  const bookable = isPartnerBookable(p);
  const preparing = approved && !bookable;
  const badge = partnerBadgeOf(p);
  const badgeCls = bookable ? 'is-ok' : (preparing ? 'is-wait' : 'is-example');
  const revs = reviewsForTeacher(ctx.serverReviews(), p);
  const rsum = reviewSummaryOf(revs);
  const fieldDisp = condLabelOf(p.field) || p.fieldLabel;
  const intro = example
    ? ''
    : `${esc(fieldDisp)} 분야의 ${esc(p.license)} 선생님이 ${DETAIL_REGION}에서 집으로 방문해 1:1 운동을 함께해요.${p.intro ? ` ${esc(p.intro)}` : ''}`;
  const licenseOk = p.licenseVerified === true;
  const careerOk = p.careerVerified === true;
  const insOk = POLICY.insuranceActive === true && p.insuranceCovered === true;
  const verifyLicense = licenseOk ? '국가면허 확인 완료' : '면허 확인 후 공개';
  const verifyIns = insOk ? '배상책임보험 가입 완료 · 회사 일괄 가입' : '보험 가입 예정 · 활동 시작 전 적용';
  const verifyCareer = careerOk ? '경력 확인 완료' : '경력 확인 후 공개';
  const verifyEdu = (p.verified && p.verified.education === 'verified') ? '교육 이수 확인 완료' : '교육 이수 내역은 확인 후 공개';

  const headMeta = `${p.license} · ${(example ? '' : (careerLabelOf(p) ? careerLabelOf(p) + ' · ' : ''))}${fieldDisp} · ${DETAIL_REGION}${bookable ? ' 바로 예약' : ''}`;
  const fitItems = fitItemsOf(p);

  /* 가용 박스 — '지금 할 수 있어요' 양성 우선 · 아직 안 되는 것은 '예약·결제' 시점형으로만 */
  const availBox = bookable
    ? `<section class="avail-box214" id="detailAvailBox214" aria-label="지금 할 수 있는 것">
    <div class="ab-row ab-ok214"><b>지금 할 수 있어요</b><span>예약·결제를 지금 바로 할 수 있어요</span></div>
  </section>`
    : `<section class="avail-box214" id="detailAvailBox214" aria-label="지금 할 수 있는 것">
    <div class="ab-row ab-ok214"><b>지금 할 수 있어요</b><span>상담 신청 (카카오톡 · 상담팀 대화방)</span></div>
    <div class="ab-row ab-wait214"><b>예약·결제</b><span>${example ? '선생님 합류 후 열려요' : '보험 가입 후 열려요'}</span></div>
  </section>`;

  const regionNote = bookable
    ? '일산동구·파주 바로 예약. 덕양구·일산서구는 예약 오픈 안내를 받아 보세요.'
    : (preparing
      ? '일산동구·파주 상담 가능 · 보험 가입 후 예약이 열려요'
      : '일산동구·파주 상담 가능 · 합류하면 예약이 열려요');

  const whyBlock = example
    ? ''
    : (preparing
      ? `<div><details class="why-review" id="detailWhyReview"><summary>언제 예약할 수 있나요?</summary><p>${licenseOk ? '면허 확인은 마쳤어요.' : '면허 확인 후 프로필이 공개돼요.'} 회사 배상책임보험 가입(활동 시작 전 적용)이 확인되면 예약·결제가 열려요. 지금은 무료 평가 상담과 오픈 소식을 받을 수 있어요.</p></details></div>`
      : '');

  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <h1 class="ttl">선생님 소개</h1>
    <div class="spacer"></div>
    <button class="share-pill" type="button" data-act="share" aria-label="선생님 소개 공유">${icon('share', { size: 18, stroke: 2 })}<span>공유</span></button>
  </div>

  <!-- v233 — Airbnb식 프로필 카드: 아바타·이름·배지 중앙 정렬 -->
  <section class="detail-head214 detail-head223 detail-head225 detail-head233" aria-label="선생님 기본 정보">
    ${avatarHtml(p, { cls: `m223 m223-56 m225${monogramOf(p) === 'OT' ? ' m225--ot' : ''}` })}
    <div class="dh-body">
      <span class="badge223 ${badgeCls}">${esc(badge)}</span>
      <h2>${esc(p.name)}</h2>
      <p>${esc(headMeta)}</p>
    </div>
  </section>

  ${example ? '<p class="detail-example-note225" id="detailExampleNote225">프로필 예시예요 · 실제 선생님이 아니에요</p>' : ''}

  ${availBox}

  <div class="pad">
    <!-- v233 — 혜택과 비용: 공개 가격 3값 + 신규 가입 쿠폰 + 상담 진입 (영수증형 목록) -->
    <section class="sec detail-benefits233" id="detailBenefits233" aria-label="혜택과 비용">
      <div class="sec-head"><h3>혜택과 비용</h3></div>
      <p class="detail-coupon222" id="detailCoupon222">${icon('ticket', { size: 16, stroke: 2 })}<span><b>${FREE_EVAL_SENTENCE}</b>${bookable ? '' : ' 예약·결제가 열리면 적용돼요.'}</span></p>
      <div class="stat-line214" id="detailStatLine225">
        <span><b>쿠폰</b> 신규 가입 무료 평가 40분</span>
        <span><b>${won(BRAND.price)}원</b> 방문 재활 1회 60분</span>
        <span><b>${won(BRAND.pack10)}원</b> 10회 이용권</span>
      </div>
      ${whyBlock}
      <!-- v246 — 뮤즈 id 911: 가격 카드 안 '상담 신청하기' 제거(하단 고정 CTA 하나로 통일 — S0 '합류 소식 받기') -->
    </section>

    <!-- v231 · v233 — '이런 분께 맞아요' 체크리스트 -->
    <section class="sec" id="detailFitSec231">
      <div class="sec-head"><h3>이런 분께 맞아요</h3></div>
      <ul class="fit-list231" id="detailFitList231">
        ${fitItems.map((t) => `<li><span class="fit-ic" aria-hidden="true">${icon('check', { size: 13, stroke: 3 })}</span><span>${esc(t)}</span></li>`).join('')}
      </ul>
    </section>

    <!-- v233 — 신뢰와 안전: 면허 확인 · 보험 예정 · 개인정보 보호 · 24시간 전 환불 -->
    <section class="sec" id="detailTrust233" aria-label="신뢰와 안전">
      <div class="sec-head"><h3>신뢰와 안전</h3></div>
      <div class="card trust-card233">
        ${credRow('badge-check', `${p.license} 국가면허`, verifyLicense)}
        ${example ? '' : credRow('users', '임상 경력', verifyCareer)}
        ${example ? '' : credRow('file', '전문 교육 이수', verifyEdu)}
        ${credRow('shield', '배상책임보험', verifyIns)}
        ${credRow('lock', '개인정보 · 건강정보 보호', '예약·방문 안내에 필요한 정보만 다뤄요')}
        ${credRow('refund', '방문 24시간 전 100% 환불', '이후 취소·노쇼는 이용권 1회 차감')}
      </div>
    </section>

    ${example ? '' : `<div class="sec" id="detailIntroSec233">
      <div class="sec-head"><h3>소개</h3></div>
      <p class="detail-intro">${intro}</p>
      <div class="tags" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:17px">${p.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>
      <p class="notice" style="margin-top:14px">* ${esc(BRAND.disclaimer)}</p>
    </div>`}

    ${extendedProfileHtml(p, !example)}

    <div class="sec">
      <div class="sec-head"><div><h3>방문 후기</h3><p>실제 방문 후기에만 남겨요</p></div></div>
      ${revs.length
    ? `<div class="card" style="padding:14px 16px;margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;gap:10px"><b style="font-size: var(--fs-16);color: var(--ink)">별점 ${rsum.avgStars} / 5</b><span style="font-size: var(--fs-13);color:var(--sub);font-weight:700">후기 ${rsum.count}개 · 운영 확인 완료</span></div>`
      + revs.slice(0, 5).map(reviewCardHtml).join('')
    : `<div class="rec-empty">
        <h3>아직 후기가 없어요</h3>
        <p>실제 방문을 마친 분의 후기만 올려요. 가짜 후기는 넣지 않아요.</p>
      </div>`}
    </div>

    <div class="sec">
      <div class="sec-head"><h3>방문 안내</h3></div>
      <div class="card rows">
        ${row('방문 지역', bookable ? `${DETAIL_REGION} 바로 예약` : DETAIL_REGION)}
        ${row('가능한 요일', example ? '상담 시 확인' : `${daysLabel(p.days)}요일`)}
        ${row('가장 빠른 일정', bookable ? '예약 화면에서 날짜 선택' : (example ? '선생님 합류 후 안내' : '예약 오픈 후 안내'))}
        ${row('신규 가입 쿠폰', '무료 평가 40분 · 신규 가입 시 적용 · 휴대폰 번호 기준 1회')}
        ${bookable ? `${row('방문 재활', `60분 · ${won(BRAND.price)}원`)}
        ${row('10회 이용권', `${won(BRAND.pack10)}원 · 완주·결제 확정 7일 뒤 ${won(BRAND.reward)}P 적립`)}
        ${row('포인트', '이용권 결제에 최대 30% 사용 · 적립 후 12개월 유효')}` : ''}
        ${row('취소·환불', REFUND_FULL)}
      </div>
      <p class="notice" id="detailRegionNotice" style="margin-top:10px">${esc(regionNote)}</p>
    </div>

    <div class="sec" id="detailRecoverySec">
      ${(() => { const g = detailGuideFor(p); return `<details class="why-review recovery-guide" id="detailRecoveryGuide">
        <summary>${esc(g.title)}</summary>
        <p class="rg-lead">${esc(g.lead)}</p>
        <div class="rg-row"><span class="rg-k">단계 예시</span><div class="rg-v"><div class="rg-steps">${g.stages.map((s, i) => `${i ? '<span class="rg-arrow" aria-hidden="true">→</span>' : ''}<span class="rg-step">${esc(s)}</span>`).join('')}</div><p style="margin:7px 0 0">${esc(g.stageNote)}</p></div></div>
        <div class="rg-row"><span class="rg-k">권장 빈도</span><p class="rg-v">${esc(g.frequency)}</p></div>
        <div class="rg-row"><span class="rg-k">주의·중단</span><ul class="rg-list rg-v">${g.cautions.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
        <div class="rg-row"><span class="rg-k">첫 방문 준비물</span><ul class="rg-list rg-v">${g.prepare.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
        <p class="rg-notice" id="detailRecoveryNotice">${esc(g.notice)}</p>
      </details>`; })()}
    </div>

    <div class="sec" id="detailRecordsSec">
      <details class="why-review detail-records226" id="detailRecords226">
        <summary>기록으로 이어져요</summary>
        <div class="card rec-card226">
          ${credRow('activity', '평가 → 방문 운동 일지', '첫 평가 결과와 회차별 운동·반응이 관리 탭 기록에 방문 운동 일지로 쌓여요')}
          ${credRow('chat', '선생님 상담', '예약이 확정되면 방문 전 궁금한 점부터 방문 후 운동 질문까지 선생님과 앱에서 직접 이야기해요')}
          ${credRow('users', '보호자 리포트', '재평가 때 변화를 정리해 가족과 공유할 수 있어요')}
        </div>
      </details>
    </div>

    <p class="notice" style="margin-top:18px">${example
      ? '예시 화면이에요. 실제 선생님 프로필은 면허·경력을 확인한 정보만 올라와요.'
      : (bookable ? '선생님 프로필은 면허·경력 검증을 마친 정보만 표시해요.' : '면허·경력 확인을 마친 정보만 표시해요. 보험 가입·활동 시작 후 예약이 열려요.')}</p>
  </div>`;
}

export function mount(el, ctx, id) {
  loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
  const p = partnerOf(id);
  const example = isExamplePartner(p) || (!isPartnerApproved(p) && !isPartnerBookable(p));
  const bookable = isPartnerBookable(p);
  const fav0 = bookable && ctx.state.favs.has(p.id);

  /* v225 — 하단 고정 CTA 3상태
     · v247 — 대표님 지시(2026-12-31 10:49) "예약하기로 통일": 버튼 이름은 모든 상태에서 '예약하기'
     · 예약 가능(S2): 하트 + 채팅 + '이 선생님으로 예약하기'(booking/{id}) + 쿠폰 서브라인
     · 예시(S0)·준비 중(S1): 하트 없음 · '예약하기' — 탭하면 정직하게 합류 전/예약 오픈 안내 시트(가짜 예약·가짜 선생님 0).
       서브라인으로 '합류 후/보험 가입 후 예약할 수 있어요'를 분명히 적고, 본문 가용 박스에도 같은 안내를 유지한다. */
  let fixedHtml;
  if (bookable) {
    fixedHtml = `<div class="cta-bar detail-bar209"><div class="detail-cta">
    <button class="heartbtn" type="button" data-act="fav" aria-pressed="${fav0}" aria-label="${fav0 ? '찜 해제' : '찜하기'}">${icon(fav0 ? 'heart-fill' : 'heart', { size: 23, stroke: 2 })}</button>
    <button class="btn line" type="button" data-act="chat" aria-label="선생님 상담">${icon('chat', { size: 20, stroke: 2 })}</button>
    <button class="btn start-btn222" type="button" data-act="book"><span>이 선생님으로 예약하기</span><small>신규 가입 시 무료 평가 쿠폰이 적용돼요</small></button>
  </div></div>`;
  } else {
    const sub = example ? '선생님 합류 후 예약할 수 있어요' : '보험 가입 후 예약할 수 있어요';
    fixedHtml = `<div class="cta-bar detail-bar209"><div class="detail-cta is-two">
    <button class="btn start-btn222" type="button" data-act="start"><span>예약하기</span><small>${sub}</small></button>
  </div></div>`;
  }
  ctx.setFixed(fixedHtml);

  /* v191 — 검색 → 상세 → 상담 맥락 유지: 찾기 검색어를 상담 맥락(칩)으로 넘긴다.
     v242 — 뮤즈 P0-4: 상담 폼에 예시/샘플값을 미리 채우지 않는다(placeholder만 유지). 검색어는 맥락 칩·‘문구 넣기’로만 쓴다. */
  const goConsult = () => {
    const qctx = String((ctx.state.find && ctx.state.find.q) || '').trim();
    const c0 = ctx.state.consult;
    const prevQ = String(c0.contextQ || '');
    const prevPrefill = prevQ ? consultPrefillFor(prevQ) : '';
    if (prevQ && String(c0.body || '').trim() === prevPrefill) {
      c0.body = '';
      c0._bodyPrefill = false;
    }
    c0.contextQ = qctx;
    ctx.state._consultKeepQ = !!qctx;
    ctx.state.consult.teacherId = p.id;
    /* v242 — 상담 맥락 요약 칩(분야·프로그램·가격)을 모든 진입점에서 유지한다.
       상세에서 오면 선생님의 분야를, 가격표에서 상품을 고른 뒤라면 그 상품(_pendingBookPlan)을 맥락으로 승계한다. */
    const pf = condLabelOf(p.field) || p.fieldLabel || '';
    ctx.state.consult.fieldCtx = pf;
    ctx.state._consultKeepField = !!pf;
    const pendPlan = ctx.state._pendingBookPlan || '';
    ctx.state.consult.planId = pendPlan;
    ctx.state._consultKeepPlan = !!pendPlan;
    ctx.state._consultKeepTeacher = true;
    /* v241 — 홈 CTA 와 동일하게 상담 폼을 펼친 채 연다(접힌 채 열리던 불일치 해소) */
    ctx.state.consult._formOpen211 = true;
    ctx.state._consultKeepForm = true;
    ctx.go('consult', { push: true });
  };
  const startWithTeacher = () => {
    if (!isPartnerBookable(p)) {
      if (ctx.sheets && typeof ctx.sheets.openTeacherNotify === 'function') ctx.sheets.openTeacherNotify(ctx, p);
      else ctx.toast('예약이 열리면 가장 먼저 알려드릴게요');
      return;
    }
    /* v242 — 뮤즈 P0-1: 홈 가격표에서 10회권 등 상품을 고른 뒤(_pendingBookPlan) 상세로 오면
       '이 선생님으로 예약하기'가 무료 평가(eval)로 초기화되던 버그를 막는다. 선택 상품을 그대로 유지한다. */
    const pendPlan = ['eval', 'once', 'pack', 'pass'].includes(String(ctx.state._pendingBookPlan || ''))
      ? ctx.state._pendingBookPlan
      : (['eval', 'once', 'pack', 'pass'].includes(String(ctx.state.booking && ctx.state.booking.product)) ? ctx.state.booking.product : 'eval');
    ctx.state._pendingBookPlan = '';
    ctx.state.booking = { ...ctx.state.booking, partnerId: p.id, step: 1, product: pendPlan, dateIso: '', time: null, agree: false };
    ctx.go(`booking/${p.id}`, { push: true });
  };

  const bar = document.querySelector('#fixed .detail-cta');
  bar?.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'fav') {
      if (!isPartnerBookable(p)) { ctx.toast('예약이 열리면 실제 선생님을 찜할 수 있어요'); return; }
      const on = !ctx.state.favs.has(p.id);
      if (on) ctx.state.favs.add(p.id); else ctx.state.favs.delete(p.id);
      ctx.save();
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', String(on));
      b.setAttribute('aria-label', on ? '찜 해제' : '찜하기');
      b.innerHTML = icon(on ? 'heart-fill' : 'heart', { size: 23, stroke: 2 });
      ctx.toast(on ? '찜한 선생님에 담았어요' : '찜을 해제했어요');
    } else if (act === 'start' || act === 'book') {
      startWithTeacher();
    } else if (act === 'consult') {
      goConsult();
    } else if (act === 'chat') {
      if (ctx.chatOpen() && ctx.state.reservation.partnerId === p.id) ctx.go('chat', { push: true });
      else if (ctx.chatOpen()) ctx.go('chat', { push: true });
      else ctx.sheets.openLockedChat(ctx, p);
    }
  });

  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    if (b.dataset.act === 'back') ctx.back('find');
    else if (b.dataset.act === 'consult') goConsult();
    else if (b.dataset.act === 'share') {
      const text = `똑똑쌤 ${p.name} 선생님 소개\n${location.href}`;
      if (ctx.sheets && ctx.sheets.copyText) ctx.sheets.copyText(ctx, text, '선생님 소개 주소를 복사했어요. 붙여넣어 보내 주세요');
      else ctx.toast('선생님 소개 주소를 복사하지 못했어요');
    }
  });
}
