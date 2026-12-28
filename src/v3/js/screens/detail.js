import { icon } from '../icons.js';
import { BRAND, POLICY, PARTNERS, daysLabel, won, isPartnerReviewing, isPartnerBookable, isPartnerApproved, REFUND_FULL, normalizeCond, partnerMatchBasis, condLabelOf, RECOVERY_GUIDE, detailGuideFor, consultPrefillFor, avatarHtml } from '../data.js';
import { live, loadReviews, reviewsForTeacher, reviewSummaryOf } from '../core/live.js';
import { reviewCardHtml } from './home.js';

function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }

export const title = '선생님 소개 — 똑똑쌤';

const partnerOf = (id) => PARTNERS.find((p) => p.id === id) || PARTNERS[0];
/* v186 — 상세 화면 지역 표기도 홈·찾기와 같은 문구로 통일(뮤즈 21:00: 상세 '일산동구만' → '일산동구·파주 상담 가능').
   v189 — '심사 중' 반복 정리로 지역 표기에는 심사 문구를 붙이지 않는다(히어로 배지 + '왜 심사 중인가요?'에만).
   선생님별 세부 권역(p.areas)은 찾기·홈의 지역 필터에만 쓰고, 상세 안내는 고객에게 약속한 상담 가능 지역 한 가지로 쓴다. */
const DETAIL_REGION = '일산동구·파주';
/* v189 — '심사 중' 반복 정리: 지역 표기에는 심사 문구를 붙이지 않는다(히어로 배지 + '왜 심사 중인가요?'에만) */
const detailRegionText = (reviewing) => (reviewing ? `${DETAIL_REGION} 상담 가능` : `${DETAIL_REGION} 바로 예약`);

/* v217 — credRow·row 도 값(b·s·v)을 항상 이스케이프한다(승인 선생님 면허 등 외부 문자열이 innerHTML로 샜던 지점) */
function credRow(ic, b, s) {
  return `<div class="cred"><span class="ic">${icon(ic, { size: 20, stroke: 2 })}</span><div><b>${esc(b)}</b><span>${esc(s)}</span></div></div>`;
}
const row = (k, v) => `<div class="row"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span></div>`;

export function html(ctx, id) {
  const p = partnerOf(id);
  /* v217 — 상태 3축 분리: placeholder(프로필 심사 중 자리) / 승인됐지만 예약 준비 중 / 예약 가능(bookable) */
  const placeholder = !isPartnerApproved(p);
  const bookable = isPartnerBookable(p);
  const reviewing = !bookable;
  const revs = reviewsForTeacher(ctx.serverReviews(), p);
  const rsum = reviewSummaryOf(revs);
  const intro = placeholder
    ? '선생님 확인이 끝나면 전문 분야와 소개가 여기에 보여요.'
    : `${esc(p.fieldLabel)} 분야의 ${esc(p.license)} 선생님이 ${DETAIL_REGION}에서 집으로 방문해 1:1 운동을 함께해요.${p.intro ? ` ${esc(p.intro)}` : ''}`;
  /* v217 — 신뢰 문구 시점 정합: 면허는 선생님별 licenseVerified, 보험은 POLICY.insuranceActive && insuranceCovered 일 때만 완료형 */
  const licenseOk = p.licenseVerified === true;
  const careerOk = p.careerVerified === true;
  const insOk = POLICY.insuranceActive === true && p.insuranceCovered === true;
  const verifyLicense = licenseOk ? '국가면허 확인 완료' : '면허 확인 후 공개';
  const verifyIns = insOk ? '배상책임보험 가입 완료 · 회사 일괄 가입' : '보험 가입 예정 · 활동 시작 전 적용';
  const verifyCareer = careerOk ? '경력 확인 완료' : '경력 확인 후 공개';
  const verifyEdu = (p.verified && p.verified.education === 'verified') ? '교육 이수 확인 완료' : '교육 이수 내역은 확인 후 공개';
  const availOk = bookable ? '무료 평가 상담 · 예약 · 결제' : (placeholder ? '무료 평가 상담 (카카오톡 · 전화 문의)' : '무료 평가 상담 (카카오톡 · 전화 문의)');
  const availWait = bookable
    ? '없어요 — 지금 바로 예약할 수 있어요'
    : (placeholder ? '예약·결제 (선생님 확인 후 열려요)' : '예약·결제 (보험 가입·활동 시작 후 열려요)');
  const regionNote = bookable
    ? '일산동구·파주 바로 예약 가능. 덕양구·일산서구는 오픈 알림을 신청할 수 있어요.'
    : (placeholder
      ? '일산동구·파주 상담 가능. 프로필 심사가 끝나면 예약이 열려요. 덕양구·일산서구는 오픈 알림을 신청할 수 있어요.'
      : '일산동구·파주 상담 가능. 보험 가입·활동 시작 후 예약이 열려요. 덕양구·일산서구는 오픈 알림을 신청할 수 있어요.');
  /* v214 — 상세 압축: 392px 히어로 → 140px 컴팩트 헤더(아바타 64 · 이름 겹침 0) + 가능/준비 중 1박스 + 가격은 예약 가능 전까지 비노출 */
  /* v223 — 상세 히어로: 유아틱 일러스트 제거 → 깔끔한 화이트/슬레이트 카드 + 56px 원형 모노그램(PT/OT · 승인 선생님은 원형 실사)
     + 직종·전문 분야·지역 + 정직 상태 배지(프로필 심사 중 / 활동 준비 중 / 예약 가능) */
  const statusTxt223 = bookable ? '예약 가능' : (placeholder ? '프로필 심사 중' : '활동 준비 중');
  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <span class="ttl">선생님 소개</span>
    <div class="spacer"></div>
    <button class="share-pill" type="button" data-act="share" aria-label="선생님 소개 공유">${icon('share', { size: 18, stroke: 2 })}<span>공유</span></button>
  </div>

  <section class="detail-head214 detail-head223" aria-label="선생님 기본 정보">
    ${avatarHtml(p, { cls: 'm223 m223-56' })}
    <div class="dh-body">
      <span class="badge223 ${reviewing ? 'is-wait' : 'is-ok'}">${esc(statusTxt223)}</span>
      <h2>${esc(p.name)}</h2>
      <p>${esc(p.license)} · ${esc(p.fieldLabel)} · ${esc(detailRegionText(reviewing))}</p>
    </div>
  </section>

  <section class="avail-box214" id="detailAvailBox214" aria-label="지금 가능한 것과 준비 중인 것">
    <div class="ab-row ab-ok214"><b>지금 할 수 있는 것</b><span>${esc(availOk)}</span></div>
    <div class="ab-row ab-wait214"><b>아직 안 되는 것</b><span>${esc(availWait)}</span></div>
  </section>

  <!-- v222 — 첫 결제 시 40분 무료 평가 쿠폰 안내(결제 오픈 전에는 '열리면 적용'으로 정직하게) -->
  <p class="detail-coupon222" id="detailCoupon222">${icon('ticket', { size: 16, stroke: 2 })}<span><b>첫 결제 시 40분 무료 평가 쿠폰</b>${bookable ? ' 포함' : ' · 예약·결제가 열리면 적용돼요'}</span></p>

  <div class="stat-line214">
    <span><b>무료</b> 첫 방문 평가 40분</span>
    ${bookable ? `<span><b>${won(BRAND.price)}원</b> 1회 60분</span><span><b>${won(BRAND.pack10)}원</b> 10회 이용권</span>` : `<span>${placeholder ? '이용 금액은 확인 후 안내' : '예약 준비 중 · 이용 금액은 확인 후 안내'}</span>`}
  </div>

  ${placeholder ? `<div style="padding:0 20px"><details class="why-review" id="detailWhyReview"><summary>왜 아직 예약이 안 되나요?</summary><p>선생님의 면허 원본·경력 서류를 확인하는 동안이에요. 면허가 확인되면 프로필이 공개되고, 배상책임보험 가입(활동 시작 전 적용)을 마치면 활동을 시작해요. 지금은 상담으로 먼저 문의하시면 심사 완료 후 우선 안내드려요.</p></details></div>`
    : (bookable ? '' : `<div style="padding:0 20px"><details class="why-review" id="detailWhyReview"><summary>언제 예약할 수 있나요?</summary><p>${licenseOk ? '면허 확인은 마쳤어요.' : '면허 확인 후 프로필이 공개돼요.'} 회사 배상책임보험 가입(활동 시작 전 적용)이 확인되면 이 화면에서 예약·결제가 열려요. 배상책임보험은 아직 가입 예정이며, 지금은 무료 평가 상담을 먼저 받아요.</p></details></div>`)}

  <div class="pad">
    ${reviewing ? `<button class="consult-link222 detail-consult222" type="button" data-act="consult">${icon('chat', { size: 16, stroke: 2 })}상담으로 먼저 문의하기</button>` : ''}
    ${placeholder ? '' : `<div class="sec" style="margin-top:22px">
      <div class="sec-head"><h3>소개</h3></div>
      <p class="detail-intro">${intro}</p>
      <div class="tags" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:17px">${p.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>
      <p class="notice" style="margin-top:14px">* ${esc(BRAND.disclaimer)}</p>
    </div>`}

    ${placeholder ? '' : `<div class="sec">
      <div class="sec-head"><h3>자격과 검증</h3></div>
      <div class="card">
        ${credRow('badge-check', `${p.license} 국가면허`, verifyLicense)}
        ${credRow('shield', '신원 · 배상책임보험', verifyIns)}
        ${credRow('users', '임상 경력', verifyCareer)}
        ${credRow('file', '전문 교육 이수', verifyEdu)}
      </div>
    </div>`}

    <div class="sec">
      <div class="sec-head"><div><h3>방문 후기</h3><p>실제 방문 후기에만 남겨요</p></div></div>
      ${revs.length
    ? `<div class="card" style="padding:14px 16px;margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;gap:10px"><b style="font-size:1rem;color:var(--navy)">별점 ${rsum.avgStars} / 5</b><span style="font-size:.82rem;color:var(--sub);font-weight:700">후기 ${rsum.count}개 · 운영 확인 완료</span></div>`
      + revs.slice(0, 5).map(reviewCardHtml).join('')
    : `<div class="rec-empty">
        <h3>첫 방문 후기가 곧 쌓여요</h3>
        <p>실제 방문을 마친 분의 후기만 올라와요.</p>
      </div>`}
    </div>

    <div class="sec">
      <div class="sec-head"><h3>방문 안내</h3></div>
      <div class="card rows">
        ${row('방문 지역', detailRegionText(reviewing))}
        ${row('가능한 요일', placeholder ? '희망 요일 상담 시 확인' : `${daysLabel(p.days)}요일`)}
        ${row('가장 빠른 일정', bookable ? '예약 화면에서 날짜 선택' : '상담 후 안내')}
        ${row('첫 방문 평가', '첫 결제 시 40분 무료 평가 쿠폰 포함 · 휴대폰 번호 기준 1회')}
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

    <div class="sec">
      <div class="sec-head"><h3>기록으로 이어져요</h3></div>
      <div class="card">
        ${credRow('activity', '평가 → 방문 운동 일지', '첫 평가 결과와 회차별 운동·반응이 관리 탭 기록에 방문 운동 일지로 쌓여요')}
        ${credRow('chat', '선생님 채팅', '예약이 확정되면 방문 전 궁금한 점부터 방문 후 운동 질문까지 선생님과 앱에서 직접 이야기해요')}
        ${credRow('users', '보호자 리포트', '재평가 때 변화를 정리해 가족과 공유할 수 있어요')}
      </div>
    </div>

    <p class="notice" style="margin-top:18px">${placeholder ? '선생님 프로필은 면허·경력 검증이 끝나면 검증된 사진과 정보로 표시돼요.' : (bookable ? '선생님 프로필은 면허·경력 검증을 마친 정보만 표시해요.' : '면허·경력 확인을 마친 정보만 표시해요. 보험 가입·활동 시작 후 예약이 열려요.')}</p>
  </div>`;
}

export function mount(el, ctx, id) {
  loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
  const p = partnerOf(id);
  const bookable = isPartnerBookable(p);
  const reviewing = !bookable;
  const fav0 = bookable && ctx.state.favs.has(p.id);
  const chatOpen = ctx.chatOpen();

  /* v222 — 주 버튼은 '이 선생님으로 시작하기 (첫 결제 무료 평가 쿠폰)'
     · 예약 가능(bookable): 해당 선생님 booking/{id}(상품 eval — 첫 방문 무료 평가) 로 이동
     · 심사 중(reviewing): 실결제·실예약 차단 유지 — 클릭 시 '면허·보험 확인 후 예약·결제가 열려요 · 오픈 알림 신청' 시트로 정직 안내 */
  const startLabel = '<span>이 선생님으로 시작하기</span><small>첫 결제 무료 평가 쿠폰</small>';
  ctx.setFixed(`<div class="cta-bar detail-bar209"><div class="detail-cta${reviewing ? ' is-two' : ''}">
    <button class="heartbtn" type="button" data-act="fav" aria-pressed="${fav0}"${reviewing ? ' disabled' : ''} aria-label="${reviewing ? '프로필 심사 중이라 찜은 심사 후에 할 수 있어요' : (fav0 ? '찜 해제' : '찜하기')}">${icon(fav0 ? 'heart-fill' : 'heart', { size: 23, stroke: 2 })}</button>
    ${reviewing
    ? `<button class="btn start-btn222" type="button" data-act="start">${startLabel}</button>`
    : `<button class="btn line" type="button" data-act="chat" aria-label="선생님 채팅">${icon(chatOpen ? 'chat' : 'lock', { size: 20, stroke: 2 })}</button>
    <button class="btn start-btn222" type="button" data-act="book">${startLabel}</button>`}
  </div>${reviewing ? '<p class="detail-fav-note209" id="detailFavNote209">선생님 확인 후 찜할 수 있어요</p>' : ''}</div>`);

  /* v191 — 검색 → 상세 → 상담 맥락 유지: 찾기 검색어를 상담 문의 문구에 자동 프리필한다
     v192 — 기존 문의 본문이 이미 있으면 절대 덮어쓰지 않는다(데이터 유실 방지) */
  const goConsult = () => {
    const qctx = String((ctx.state.find && ctx.state.find.q) || '').trim();
    const c0 = ctx.state.consult;
    const prevQ = String(c0.contextQ || '');
    const prevPrefill = prevQ ? consultPrefillFor(prevQ) : '';
    const curBody = String(c0.body || '');
    if (qctx) {
      if (!curBody.trim()) { c0.body = consultPrefillFor(qctx); c0._bodyPrefill = true; }
      else if (curBody.trim() === consultPrefillFor(qctx)) { c0._bodyPrefill = true; }
      else { c0._bodyPrefill = false; }
    } else if (prevQ && curBody.trim() === prevPrefill) {
      /* 검색 맥락이 사라지고 본문이 그 프리필뿐이면 비운다(v191 동작 유지) — 사용자가 쓴 본문은 건드리지 않는다 */
      c0.body = '';
      c0._bodyPrefill = false;
    }
    c0.contextQ = qctx;
    ctx.state._consultKeepQ = !!qctx;
    ctx.state.consult.teacherId = p.id;
    ctx.state.consult.planId = '';
    ctx.state._consultKeepTeacher = true;
    ctx.go('consult', { push: true });
  };
  /* v222 — '이 선생님으로 시작하기': 예약 가능이면 그 선생님 booking/{id}(product eval) · 심사 중이면 정직 안내 시트 */
  const startWithTeacher = () => {
    if (!isPartnerBookable(p)) {
      if (ctx.sheets && typeof ctx.sheets.openTeacherNotify === 'function') ctx.sheets.openTeacherNotify(ctx, p);
      else ctx.toast('면허·보험 확인 후 예약·결제가 열려요 · 오픈 알림 신청');
      return;
    }
    ctx.state.booking = { ...ctx.state.booking, partnerId: p.id, step: 1, product: 'eval', dateIso: '', time: null, agree: false };
    ctx.go(`booking/${p.id}`, { push: true });
  };

  const bar = document.querySelector('#fixed .detail-cta');
  bar?.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'fav') {
      /* v217 — 예약 가능(bookable) 선생님만 찜 대상 */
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
      else ctx.sheets.openLockedChat(ctx);
    }
  });

  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    if (b.dataset.act === 'back') ctx.back('find');
    else if (b.dataset.act === 'consult') goConsult();
    else if (b.dataset.act === 'share') {
      /* v182 — 다른 공유 버튼과 같은 방식(복사 실패 시 대체 복사, 실제 성공했을 때만 성공 안내)으로 통일 */
      const text = `똑똑쌤 ${p.name} 선생님 소개\n${location.href}`;
      if (ctx.sheets && ctx.sheets.copyText) ctx.sheets.copyText(ctx, text, '선생님 소개 주소를 복사했어요. 붙여넣어 보내 주세요');
      else ctx.toast('선생님 소개 주소를 복사하지 못했어요');
    }
  });
}
