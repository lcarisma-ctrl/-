import { icon } from '../icons.js';
import { BRAND, PARTNERS, REGIONS, CONDS, FILTERS, SORTS, SEARCH_SUGGEST, REGION_CENTER, ORTHO_COND, DAY_KO, daysLabel, won, isPartnerBookable, isPartnerApproved, isExamplePartner, EXAMPLE_PARTNERS, realPartners, supplyState, SUPPLY_STATE, normalizeCond, matchPartner, normalizeSearch, isOrthoPartner, isOrthoQuery, zeroSuggestions, avatarHtml, partnerIntroLine223, condLabelOf, partnerBadgeOf, monogramOf } from '../data.js';
import { live, loadReviews, reviewsForTeacher, reviewSummaryOf } from '../core/live.js';
import { emptyState } from '../core/ui238.js';

export const title = '선생님 찾기 — 똑똑쌤';

function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }

function haversine(a, b) {
  const rad = (d) => (d * Math.PI) / 180;
  const R = 6371; const dLat = rad(b.lat - a.lat); const dLng = rad(b.lng - a.lng);
  const x = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(x)));
}
export function distanceKm(ctx, p) {
  const g = ctx.state.gps;
  if (!g || !(g.lat || g.lng)) return null;
  let best = null;
  (p.areas || []).forEach((a) => {
    const c = REGION_CENTER[a];
    if (!c) return;
    const d = haversine({ lat: g.lat, lng: g.lng }, c);
    if (best === null || d < best) best = d;
  });
  return best;
}

/* v170 — 분야(상태) 매칭 단일 기준: CONDS id ↔ PARTNERS.field(또는 표시 라벨)
   v191 — '근골격계·정형외과' 묶음 칩은 전문 분야 '근골격계·수술 후' 선생님을 모은다 */
export function matchesCond(p, cond) {
  const c = normalizeCond(cond);
  if (c === '전체') return true;
  if (c === ORTHO_COND) return isOrthoPartner(p);
  return p.field === c || p.fieldLabel === c;
}

/* v226 — S0 예시 목록: 탭당 1장(전체=A). 첫 뷰포트 단어 ≤55·높이 ≤930 예산에 맞춘다 */
function examplesForCond(cond) {
  const c = normalizeCond(cond);
  if (c === '전체') return EXAMPLE_PARTNERS.filter((p) => p.id === 'A');
  return EXAMPLE_PARTNERS.filter((p) => matchesCond(p, c));
}

/* v225 — 필터 직종(license) 옵션 */
export const LICENSE_OPTIONS = ['전체', '물리치료사', '작업치료사'];

export function filtered(ctx, override) {
  const f = Object.assign({}, ctx.state.find, override || {});
  const cond = normalizeCond(f.cond);
  const state = supplyState();
  const isS0 = state === SUPPLY_STATE.S0;
  const isS2plus = state === SUPPLY_STATE.S2 || state === SUPPLY_STATE.S3;
  const q = (f.q || '').trim();

  /* S0_PRELAUNCH — 목록에는 예시 프로필만(설명 자료). 실제 선생님이 아니므로 예약·찜 대상이 아니다 */
  if (isS0) {
    let list = examplesForCond(cond);
    if (q) list = list.filter((p) => matchPartner(p, q));
    return { list, primary: list, secondary: [], unverified: false, isS0, isS2plus };
  }

  /* S1+ — 승인된 실선생님만(예시 시드 제외). 카운트·정렬·예약 가능도 전부 여기서 파생 */
  let list = realPartners().slice();
  if (isS2plus && f.favOnly) list = list.filter((p) => ctx.state.favs.has(p.id) && isPartnerBookable(p));
  if (f.region !== 'all') { const rl = ctx.region(f.region).label; list = list.filter((p) => p.areas.includes(rl)); }
  if (cond !== '전체') list = list.filter((p) => matchesCond(p, cond));
  if (q) list = list.filter((p) => matchPartner(p, q));
  if (f.license && f.license !== '전체') list = list.filter((p) => String(p.license || '').includes(f.license));
  if (isS2plus && f.day !== '전체') { const dow = ['일', '월', '화', '수', '목', '금', '토'].indexOf(f.day); if (dow >= 0) list = list.filter((p) => p.days.includes(dow)); }
  if (isS2plus && f.time !== '전체') list = list.filter((p) => (p.times || []).includes(f.time));
  if (state === SUPPLY_STATE.S3) {
    if (f.gender !== '전체') list = list.filter((p) => p.gender === f.gender);
    if (f.career !== '전체') list = list.filter((p) => p.career === f.career);
  }
  if (f.sort === 'name') list.sort((a, b) => a.name.localeCompare(b.name, 'ko'));
  if (f.sort === 'distance') {
    const dOf = (p) => { const d = distanceKm(ctx, p); return d === null ? 99999 : d; };
    list.sort((a, b) => dOf(a) - dOf(b));
  }
  /* v191 — 넓은 검색어·정형외과 칩에서는 근골격계 선생님을 1순위로 두고, 다른 분야 선생님은 보조 그룹으로 분리 */
  let primary = list;
  let secondary = [];
  if (list.length > 1 && (cond === ORTHO_COND || isOrthoQuery(q))) {
    const ortho = list.filter((p) => isOrthoPartner(p));
    const rest = list.filter((p) => !isOrthoPartner(p));
    if (ortho.length) { primary = ortho; secondary = rest; }
  }
  return { list: primary.concat(secondary), primary, secondary, unverified: false, isS0, isS2plus };
}

/* v225 — 선생님 카드 1장(6단위): ①아바타+이름+상태 배지(예시 / 확인 완료 · 예약 준비 중 / 예약 가능)
   ②직종 · 전문 분야 ③지역 ④한 줄 소개 2줄 클램프 ⑤태그 2~3 ⑥쿠폰 1줄 — 하트는 S2(예약 가능)만 */
function card(p, ctx) {
  const example = isExamplePartner(p);
  const bookable = isPartnerBookable(p);
  const approved = isPartnerApproved(p);
  const badge = partnerBadgeOf(p);
  const badgeCls = bookable ? 'is-ok' : (approved ? 'is-wait' : 'is-example');
  const fav = bookable && ctx.state.favs.has(p.id);
  const areas = (p.areas || []).join('·');
  const intro = partnerIntroLine223(p);
  const tags = (p.tags || []).slice(0, 3);
  const fieldLine = `${p.license || ''}·${condLabelOf(p.field) || p.fieldLabel || ''}`;
  const couponTxt = example ? '처음 결제할 때 무료 평가 쿠폰 적용 예정' : '처음 결제할 때 무료 평가 쿠폰 포함';
  const mono = monogramOf(p) === 'OT' ? ' m225--ot' : '';
  /* v231 — 예시 카드: '합류 후 ○·○·○요일 방문 예정' 행(하트·없는 기능 금지)
     v239 — 카드 안 반복 '합류 소식 받기' 버튼 제거: 소식 받기는 찾기 상단 안내 카드의 대표 버튼 1곳으로 단일화(카드는 상세 보기만) */
  const planDays = (p.days || []).map((d) => DAY_KO[d]).filter(Boolean).join('·');
  const planLine = example && planDays
    ? `<span class="fplan231">${icon('calendar', { size: 14, stroke: 2 })}<span>합류 후 ${esc(planDays)}요일 방문 예정</span></span>`
    : '';
  return `
  <div class="fcard223 fcard225${example ? ' is-example' : ''}${bookable ? ' is-bookable' : ''}" data-id="${esc(p.id)}" data-reviewing="${example}">
    <button class="fmain223" type="button" data-act="tcard" data-id="${esc(p.id)}" aria-label="${esc(p.name)} · ${esc(fieldLine)} · ${esc(areas)} · ${esc(badge)} · 상세로 이동">
      ${avatarHtml(p, { cls: `m223 m223-48 fmono223 m225${mono}` })}
      <span class="fbody223">
        <span class="frow1">
          <span class="fname223">${esc(p.name)}</span>
          <span class="fbadge223 ${badgeCls}">${esc(badge)}</span>
        </span>
        <span class="ffield225">${esc(fieldLine)}</span>
        <span class="farea223">${icon('pin', { size: 13, stroke: 2 })}<span>${esc(areas)}</span></span>
        ${planLine}
        <span class="fintro223">${esc(intro)}</span>
        ${tags.length ? `<span class="ftags223">${tags.map((t) => `<span class="ftag223">${esc(t)}</span>`).join('')}</span>` : ''}
        <span class="fcoupon223">${icon('ticket', { size: 14, stroke: 2 })}<span>${esc(couponTxt)}</span></span>
      </span>
    </button>
    ${bookable
    ? `<button class="fheart223" type="button" data-fav="${esc(p.id)}" aria-pressed="${!!fav}" aria-label="${esc(p.name)} ${fav ? '찜 해제' : '찜하기'}">${icon(fav ? 'heart-fill' : 'heart', { size: 22, stroke: 2 })}</button>`
    : ''}
  </div>`;
}

/* v225 — 필터 적용 개수(분야는 밑줄 탭이 표시 → 제외) */
function activeFilterKeys(ctx) {
  const f = ctx.state.find;
  const state = supplyState();
  const isS2plus = state === SUPPLY_STATE.S2 || state === SUPPLY_STATE.S3;
  const isS3 = state === SUPPLY_STATE.S3;
  const isS0 = state === SUPPLY_STATE.S0;
  const keys = [];
  /* v241 — S0 예시 목록은 지역 필터를 쓰지 않으므로(예시 프로필 A=일산동구·파주) 지역 칩을 띄우지 않는다 */
  if (!isS0 && f.region !== 'all') keys.push('region');
  if (f.license && f.license !== '전체') keys.push('license');
  if (isS2plus && f.day !== '전체') keys.push('day');
  if (isS2plus && f.time !== '전체') keys.push('time');
  if (isS3 && f.gender !== '전체') keys.push('gender');
  if (isS3 && f.career !== '전체') keys.push('career');
  return keys;
}

function resultParts(ctx) {
  const f = ctx.state.find;
  f.cond = normalizeCond(f.cond);
  if (!f.license) f.license = '전체';
  const state = supplyState();
  const isS0 = state === SUPPLY_STATE.S0;
  const { list, primary, secondary } = filtered(ctx);
  const qTrim = String(f.q || '').trim();
  const condId = normalizeCond(f.cond);
  const condLabel = condId === '전체' ? '전체 분야' : (condLabelOf(condId) || condId);
  const realCount = realPartners().length;
  const bookableCount = realPartners().filter(isPartnerBookable).length;

  let listHTML = '';

  if (isS0) {
    if (!list.length) {
      if (qTrim) {
        /* v228 — UX-01: S0 검색 0건은 사용자 탓("검색어를 바꿔 보세요") 대신 아직 합류 선생님이 없음을 정직하게 안내하고 상담·소식 받기로 연결 */
        /* v238 — .empty-state 규격: 44pt 아이콘 → 제목 → 안내 → 단일 CTA + 보조 텍스트 링크 */
        listHTML = emptyState({
          id: 'findS0SearchEmpty228', cls: 'empty-box', icon: icon('search', { size: 22, stroke: 2 }),
          title: `'${qTrim}' 검색 결과가 없어요`,
          desc: '지금은 합류 선생님 확인 중이라 검색 결과를 보여드릴 수 없어요. 선생님이 등록되면 찾기 탭에 바로 보여 드려요.',
          cta: { act: 'notify-supply', label: '합류 소식 받기' },
          links: [{ act: 'toconsult', label: '상담 신청하기' }, { act: 'clearq', label: '검색어 지우기' }],
        });
      } else {
        /* 분야 빈 상태 — 예시도 없는 분야(언어·연하·소아 재활): 수요 포착(지역·분야 알림 신청) */
        listHTML = emptyState({
          id: 'findEmptyCond225', cls: 'empty-box', icon: icon('pin', { size: 22, stroke: 2 }),
          title: `${condLabel} 선생님은 아직 없어요`,
          desc: '합류하면 가장 먼저 알려드릴게요',
          cta: { act: 'notify-cond', label: '합류 소식 받기' },
          links: [{ act: 'toconsult', label: '상담 신청하기' }],
        });
      }
    } else {
      /* S0 정직 카드 + 예시 헤더 + 예시 카드(전체 2장 / 분야 1장) — 하트 없음, '심사' 문구 0
         v228 — 상태 1줄 + 상담 신청 동선 추가 */
      const honest = `<section class="find-honest225" id="findHonest225" aria-label="선생님 합류 안내">`
        + '<h3>확인된 선생님이 아직 없어요</h3>'
        + '<p class="find-honest-s0-228" id="findS0Line228">지금은 합류 선생님 확인 중이라 상담 신청·소식 받기만 열려 있어요.</p>'
        + '<button class="btn" type="button" data-act="notify-supply">합류 소식 받기</button>'
        + '<button class="btn soft" type="button" data-act="toconsult">상담 신청하기</button>'
        + '</section>';
      const exHead = '<p class="find-example-head225" id="findExampleHead225">예시 프로필(실제 선생님 아님)</p>';
      listHTML = honest + exHead + `<div class="flist223" id="teacherList">${list.map((p) => card(p, ctx)).join('')}</div>`;
    }
  } else if (!list.length) {
    /* S1+ 빈 상태 */
    if (qTrim) {
      const zeroSugg = zeroSuggestions(qTrim);
      const suggHtml = `<div class="zero-sugg" id="findZeroSugg" aria-label="추천 검색어"><span class="zs-label">이렇게 검색해 보세요</span><div class="zs-chips">${zeroSugg.map((s) => `<button class="sugg-chip" type="button" data-sugg="${esc(s)}">${esc(s)}</button>`).join('')}</div></div>`;
      listHTML = emptyState({
        cls: 'empty-box', icon: icon('search', { size: 22, stroke: 2 }),
        title: `'${qTrim}' 검색 결과가 없어요`,
        desc: "검색어를 바꾸거나 분야를 '전체'로 넓혀 보세요.",
        extra: suggHtml,
        cta: { act: 'clearq', label: '검색어 지우기' },
        links: [{ act: 'resetall', label: '전체 선생님 보기' }],
      });
    } else if (condId !== '전체' && bookableCount === 0) {
      /* S1 (보험 전) — 아직 이 분야 선생님이 없을 때: 수요 포착 */
      listHTML = emptyState({
        id: 'findEmptyCond225', cls: 'empty-box', icon: icon('pin', { size: 22, stroke: 2 }),
        title: `${condLabel} 선생님은 아직 없어요`,
        desc: '합류하면 가장 먼저 알려드릴게요',
        cta: { act: 'notify-cond', label: '합류 소식 받기' },
        links: [{ act: 'toconsult', label: '상담 신청하기' }],
      });
    } else {
      const resetAll = { cond: '전체', region: 'all', q: '', license: '전체', favOnly: false, gender: '전체', career: '전체', day: '전체', time: '전체' };
      const afterReset = filtered(ctx, resetAll).list.length;
      listHTML = emptyState({
        cls: 'empty-box', icon: icon('sliders', { size: 22, stroke: 2 }),
        title: '조건에 맞는 선생님이 없어요',
        desc: '필터를 하나씩 풀어 보세요.',
        cta: afterReset ? { act: 'resetall', label: '필터 초기화' } : { act: 'toconsult', label: '상담 신청하기' },
      });
    }
  } else {
    const shown = f.showAll ? primary : primary.slice(0, 5);
    const secondaryBlock = secondary.length
      ? `<div class="find-secondary" id="findSecondary">`
        + '<div class="sec-head" style="margin-top:22px"><div><h3>다른 분야 선생님도 함께 볼 수 있어요</h3><p>검색어와 관련 있는 다른 분야 선생님이에요</p></div></div>'
        + `<div class="flist223" id="findSecondaryList223">${secondary.map((p) => card(p, ctx)).join('')}</div>`
        + '</div>'
      : '';
    listHTML = `<div class="flist223" id="teacherList">${shown.map((p) => card(p, ctx)).join('')}</div>`
      + (primary.length > 5 && !f.showAll ? `<button class="btn line" type="button" data-act="more" style="margin-top:10px">더 보기 (${primary.length - 5}명)</button>` : '')
      + secondaryBlock;
  }

  /* v225 — 결과 헤더(상태별): S0 합류한 선생님 0명 / S1 선생님 N명 · 확인 완료 / S2 예약할 수 있는 선생님 N명 */
  let countHTML;
  if (isS0) {
    countHTML = '일산동구·파주, 합류한 선생님 <b>0명</b>';
  } else if (state === SUPPLY_STATE.S1) {
    countHTML = `선생님 <b>${list.length}명</b> · 확인 완료`;
  } else if (state === SUPPLY_STATE.S2) {
    countHTML = `예약할 수 있는 선생님 <b>${list.length}명</b>`;
  } else {
    countHTML = secondary.length
      ? `추천 <b>${primary.length}명</b> <small>다른 분야 ${secondary.length}명</small>`
      : `선생님 <b>${list.length}명</b>`;
  }
  const showReset = activeFilterKeys(ctx).length > 0 || condId !== '전체' || !!qTrim || (!!f.favOnly && (state === SUPPLY_STATE.S2 || state === SUPPLY_STATE.S3));
  /* v241 — qEmpty 누락으로 추천·최근 검색어 칩(qEmpty && …)이 절대 뜨지 않던 dead code 복구 */
  return { list, primary, secondary, qTrim, qEmpty: !qTrim, isS0, state, condId, condLabel, listHTML, countHTML, showReset };
}

function resetFindState(ctx) {
  ctx.state.find = { ...ctx.state.find, cond: '전체', region: 'all', q: '', license: '전체', favOnly: false, gender: '전체', career: '전체', day: '전체', time: '전체', showAll: false, condOpen: false };
  ctx.state.homeRegion = 'all';
  ctx.state._findFavKeep = false;
  ctx.save();
  ctx.rerender();
}

export function html(ctx) {
  const f = ctx.state.find;
  f.cond = normalizeCond(f.cond);
  if (!f.license) f.license = '전체';
  const R = resultParts(ctx);
  const { isS0, qEmpty, qTrim, listHTML } = R;
  const recent = (ctx.state.recentSearch || []).map(cleanRecent).filter(Boolean);
  const filterKeys = activeFilterKeys(ctx);
  const AF_LABEL = { region: '지역', license: '직종', gender: '성별', career: '경력', day: '요일', time: '시간대' };
  const AF_VAL = (k) => (k === 'region' ? ctx.region(f.region).label : f[k]);
  const activeFilterChips = filterKeys.map((k) => `<button class="af-chip" type="button" data-fclear="${k}" aria-label="${AF_LABEL[k]} 필터 해제(${esc(AF_VAL(k))})">${AF_LABEL[k]} · ${esc(AF_VAL(k))} ${icon('x', { size: 12, stroke: 2.4 })}</button>`).join('');

  /* v247 — 분야 탐색을 찾기의 핵심으로 승격: 홈에서 빠진 분야 선택을 아이콘+이름 3×2 카드 그리드로 정돈
     · CONDS(= FIELD_OPTIONS) 6개 분야 그대로 · 현재 분야 하이라이트(aria-current=true)
     · 상단 '전체' 토글(초기 활성) · 키보드 좌우/상하 이동 유지 */
  const allOn = f.cond === '전체';
  const allBtn = `<button class="ff-all247${allOn ? ' is-on' : ''}" type="button" data-cond="전체" aria-current="${allOn ? 'true' : 'false'}" aria-label="전체 분야 보기">전체</button>`;
  const condCards = CONDS.map((c) => `<button class="ffield247" type="button" data-cond="${esc(c.id)}" aria-current="${f.cond === c.id ? 'true' : 'false'}" aria-label="${esc(c.label)} · ${esc(c.sub || '')} 분야 보기">`
    + `<span class="ff-ic247" aria-hidden="true">${icon(c.icon, { size: 20, stroke: 2 })}</span>`
    + `<span class="ff-tx247"><b>${esc(c.label)}</b><small>${esc(c.sub || '')}</small></span>`
    + '</button>').join('');

  /* v181 — 추천·최근 검색어는 검색창을 눌렀을 때만 펼쳐 첫 화면 위쪽이 길어지지 않게 한다 */
  /* v241 — S0(예시 프로필 A=뇌졸중·신경계)에서는 실제로 결과가 나오는 검색어만 제안한다 */
  const SUGGEST_S0 = ['뇌졸중', '보행', '균형', '낙상'];
  const suggestPool = isS0 ? SUGGEST_S0 : SEARCH_SUGGEST;
  const qPlaceholder = isS0 ? '예) 뇌졸중, 보행, 균형' : '회전근개, 무릎수술, 허리디스크 등';
  const suggestHtml = qEmpty && (recent.length || suggestPool.length)
    ? `<div class="recent-chips" id="findSuggBox" hidden aria-label="추천·최근 검색어">`
      + recent.slice(0, 4).map((q) => `<button class="sugg-chip" type="button" data-sugg="${esc(q)}">최근 · ${esc(q)}</button>`).join('')
      + suggestPool.map((q) => `<button class="sugg-chip" type="button" data-sugg="${esc(q)}">${esc(q)}</button>`).join('')
      + '</div>' : '';

  const filterBtn = isS0 ? '' : `<button class="iconbtn filter-btn225" type="button" data-act="filter" id="findFilterBtn225" aria-haspopup="dialog" aria-label="필터${filterKeys.length ? `, ${filterKeys.length}개 적용 중` : ''}">${icon('sliders', { size: 22, stroke: 2 })}${filterKeys.length ? `<span class="fbtn-badge225" aria-hidden="true">${filterKeys.length}</span>` : ''}</button>`;

  const noticeTxt = isS0
    ? '지금은 상담만 받아요.'
    : (R.state === SUPPLY_STATE.S1
      ? '확인을 마친 선생님이 있어요. 보험 가입이 끝나면 예약·결제가 열려요.'
      : '예약할 수 있는 선생님이에요.');

  const showRecruit = R.state === SUPPLY_STATE.S0 || R.state === SUPPLY_STATE.S1;

  return `
  <div class="topbar">
    <h1 class="ttl">선생님 찾기</h1>
    <div class="spacer"></div>
    <button class="iconbtn chat-hdr231" type="button" data-act="chatTop" aria-label="상담">${icon('chat', { size: 23, stroke: 2 })}</button>
    ${filterBtn}
  </div>
  <div class="ff240-head" id="findHead240">
    <div class="pad find-pad-search225" style="padding-top:4px">
      <label class="search find-search">${icon('search', { size: 20, stroke: 2 })}
        <input id="findQ" type="search" enterkeyhint="search" placeholder="${qPlaceholder}" aria-label="선생님 검색 — 불편한 곳이나 분야로 찾기" value="${(f.q || '').replace(/"/g, '&quot;')}">
      </label>
      ${suggestHtml}
    </div>
    <nav class="find-fields247" id="findTabs225" role="group" aria-label="전문 분야 선택">
      <div class="ff-head247"><span class="ff-label247">분야로 찾기</span>${allBtn}</div>
      <div class="ff-grid247" id="findFieldGrid247">${condCards}</div>
    </nav>
  </div>
  <!-- v240 풀프레임 — 목록 전체가 한 장의 풀폭 흰 밴드(반경 0 · 8px #F2F4F6 디바이더 · 안쪽 1px #ECEEF1 헤어라인) -->
  <div class="ff240-band ff240-findlist" id="findListBand240">
    ${activeFilterChips ? `<div class="af-row" id="findActiveFilters" aria-label="적용된 필터">${activeFilterChips}</div>` : ''}
    <div class="find-tools225">
      <p class="find-count225" id="findCount">${R.countHTML}</p>
      <button class="sort-btn" type="button" data-act="reset" id="findReset"${R.showReset ? '' : ' hidden'}>초기화</button>
    </div>
    <div id="findResults">${listHTML}</div>
  </div>
  <div class="ff240-band ff240-findfoot" id="findFootBand240">
    <p class="notice find-notice225">${noticeTxt}</p>
    ${showRecruit ? `<button class="qlink225" type="button" data-act="teacherApply" id="findRecruit225" aria-label="이 지역에서 활동할 선생님 지원하기">${icon('user-plus', { size: 15, stroke: 2 })}선생님 지원하기</button>` : ''}
  </div>
  <!-- v216 — 하단 안내문이 탭바에 잘리지 않게 마지막 여백을 더 둔다 -->
  <div class="find-foot-space216" id="findFootSpace216" aria-hidden="true"></div>`;
}

/* v207 — 최근 검색어 정제: 태그 기호·제어문자 제거, 공백 정리, 길이 24자 제한 */
const RECENT_MAX = 24;
function cleanRecent(s) {
  return String(s == null ? '' : s)
    .replace(/[\u0000-\u001f\u007f]/g, ' ')
    .replace(/[<>]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, RECENT_MAX)
    .trim();
}

function saveRecent(ctx, q) {
  const v = cleanRecent(q);
  if (v.length < 1) return;
  const list = (ctx.state.recentSearch || []).map(cleanRecent).filter((x) => x && x !== v);
  list.unshift(v);
  ctx.state.recentSearch = list.slice(0, 5);
}

/* v207 — 검색어 변경 즉시 결과 수 라벨과 결과 목록을 같은 함수 결과로 함께 갈아 끼운다 */
function applyQueryNow(host, ctx) {
  const R = resultParts(ctx);
  const cnt = host.querySelector('#findCount');
  if (cnt) cnt.innerHTML = R.countHTML;
  const box = host.querySelector('#findResults');
  if (box) box.innerHTML = R.listHTML;
  const rst = host.querySelector('#findReset');
  if (rst) rst.hidden = !R.showReset;
  const sb = host.querySelector('#findSuggBox');
  if (sb) sb.hidden = !!R.qTrim;
  return R;
}

function syncTabs(host, cond) {
  host.querySelectorAll('#findTabs225 [data-cond]').forEach((b) => {
    b.setAttribute('aria-current', b.dataset.cond === cond ? 'true' : 'false');
  });
}

export function mount(el, ctx) {
  loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
  const q = el.querySelector('#findQ');
  if (q) {
    q.addEventListener('input', () => {
      ctx.state.find.q = q.value;
      ctx.state.find.showAll = false;
      applyQueryNow(el, ctx);
    });
    q.addEventListener('change', () => {
      if ((q.value || '').trim().length >= 2) { saveRecent(ctx, q.value); ctx.save(); }
    });
    const suggBox = el.querySelector('#findSuggBox');
    if (suggBox) {
      q.addEventListener('focus', () => { suggBox.hidden = false; });
      q.addEventListener('blur', () => { setTimeout(() => { if (document.activeElement !== q) suggBox.hidden = true; }, 180); });
    }
  }

  /* v247 — 분야 카드 그리드 키보드 이동(좌우/상하 · 선택 즉시 이동 + 새 활성 카드로 포커스) */
  const tabsNav = el.querySelector('#findTabs225');
  if (tabsNav) {
    tabsNav.addEventListener('keydown', (e) => {
      if (!['ArrowRight', 'ArrowLeft', 'ArrowDown', 'ArrowUp'].includes(e.key)) return;
      const btns = Array.from(tabsNav.querySelectorAll('[data-cond]'));
      const cur = btns.findIndex((b) => b.getAttribute('aria-current') === 'true');
      if (cur < 0) return;
      e.preventDefault();
      /* DOM 순서: [전체, 6분야 카드 6개] — 좌우 ±1 · 상하 ±3 (전체 칸은 1칸으로 취급) */
      let dir = e.key === 'ArrowRight' ? 1 : (e.key === 'ArrowLeft' ? -1 : (e.key === 'ArrowDown' ? 3 : -3));
      let idx = ((cur + dir) % btns.length + btns.length) % btns.length;
      const next = btns[idx];
      ctx.state.find.cond = normalizeCond(next.dataset.cond);
      ctx.state.find.q = '';
      ctx.state.find.showAll = false;
      ctx.save();
      ctx.rerender();
      setTimeout(() => {
        const again = document.querySelector(`#findTabs225 [data-cond="${ctx.state.find.cond}"]`);
        if (again) { try { again.focus({ preventScroll: true }); again.scrollIntoView({ inline: 'nearest', block: 'nearest' }); } catch (_) {} }
      }, 30);
    });
  }

  el.addEventListener('click', (e) => {
    const sug = e.target.closest('[data-sugg]');
    if (sug) {
      ctx.state.find.q = sug.dataset.sugg;
      saveRecent(ctx, sug.dataset.sugg);
      ctx.save();
      ctx.rerender();
      return;
    }
    const fav = e.target.closest('[data-fav]');
    if (fav) {
      e.stopPropagation();
      const id = fav.dataset.fav;
      const fp = PARTNERS.find((x) => x.id === id);
      /* v225 — 찜은 예약 가능(S2) 선생님만 */
      if (!fp || !isPartnerBookable(fp)) { ctx.toast('예약이 열리면 실제 선생님을 찜할 수 있어요'); return; }
      if (ctx.state.favs.has(id)) { ctx.state.favs.delete(id); ctx.toast('찜을 해제했어요'); }
      else { ctx.state.favs.add(id); ctx.toast('찜한 선생님에 담았어요'); }
      ctx.save();
      ctx.rerender();
      return;
    }
    const act = e.target.closest('[data-act]');
    if (act) {
      const a = act.dataset.act;
      if (a === 'filter') ctx.sheets.openFilter(ctx);
      else if (a === 'more') { ctx.state.find.showAll = true; ctx.rerender(); }
      else if (a === 'reset' || a === 'resetall') resetFindState(ctx);
      else if (a === 'clearq') {
        ctx.state.find.q = '';
        ctx.state.find.showAll = false;
        ctx.save();
        ctx.rerender();
      } else if (a === 'notify-supply' || a === 'notify-cond') {
        const st = supplyState();
        const condId = normalizeCond(ctx.state.find.cond);
        const label = condId === '전체' ? '전체 분야' : (condLabelOf(condId) || condId);
        ctx.sheets.openSupplyNotify(ctx, {
          source: a === 'notify-supply' ? 'supply-notice' : 'cond-notice',
          field: label,
          region: '일산동구·파주',
          state: st,
        });
      } else if (a === 'teacherApply') ctx.sheets.openApply(ctx);
      else if (a === 'toconsult') {
        /* v228 — UX-04: '상담 신청하기'·'상담 신청하기'는 상담팀 방 + 상담 폼으로 직행
           v235 — 보고 있던 분야(조건) 맥락을 상담으로 승계한다(전체면 비움) */
        const cdCtx = normalizeCond((ctx.state.find || {}).cond);
        const flCtx = cdCtx === '전체' ? '' : (condLabelOf(cdCtx) || '');
        ctx.state.consult = Object.assign({}, ctx.state.consult, { _formOpen211: true, fieldCtx: flCtx });
        ctx.state._consultKeepForm = true;
        ctx.state._consultKeepField = true;
        ctx.save();
        ctx.go('consult', { anchor: 'inquiry' });
      }
      else if (a === 'tconsult') {
        const p = PARTNERS.find((x) => x.id === act.dataset.id);
        if (!p) return;
        const pfC = condLabelOf(p.field) || p.fieldLabel || '';
        ctx.state.consult.teacherId = p.id;
        ctx.state.consult.planId = '';
        ctx.state.consult.fieldCtx = pfC;
        ctx.state._consultKeepField = !!pfC;
        ctx.state._consultKeepTeacher = true;
        ctx.save();
        ctx.go('consult', { push: true });
      } else if (a === 'tnotify') {
        /* v231 — 예시 카드 개별 '합류하면 알려받기' → 기존 S0 사전 알림 시트(example-notice) */
        const p = PARTNERS.find((x) => x.id === act.dataset.id);
        if (!p) return;
        if (ctx.sheets && typeof ctx.sheets.openTeacherNotify === 'function') ctx.sheets.openTeacherNotify(ctx, p);
      } else if (a === 'tbook') {
        const p = PARTNERS.find((x) => x.id === act.dataset.id);
        if (!p) return;
        if (!isPartnerBookable(p)) {
          const pfB = condLabelOf(p.field) || p.fieldLabel || '';
          const pend = ['eval', 'once', 'pack', 'pass'].includes(String(ctx.state._pendingBookPlan || '')) ? ctx.state._pendingBookPlan : '';
          ctx.state.consult.teacherId = p.id;
          ctx.state.consult.fieldCtx = pfB;
          ctx.state._consultKeepField = !!pfB;
          ctx.state.consult.planId = pend;
          ctx.state._consultKeepPlan = !!pend;
          ctx.state._consultKeepTeacher = true;
          ctx.save();
          ctx.go('consult', { push: true });
          return;
        }
        ctx.state.booking = { ...ctx.state.booking, partnerId: p.id, product: ctx.state._pendingBookPlan || 'eval', step: 1, dateIso: '', time: null, agree: false };
        ctx.state._pendingBookPlan = '';
        ctx.go(`booking/${p.id}`, { push: true });
      } else if (a === 'tcard') {
        const p = PARTNERS.find((x) => x.id === act.dataset.id);
        if (p && q && q.value) { saveRecent(ctx, q.value); ctx.save(); }
        ctx.go(`detail/${act.dataset.id}`, { push: true });
      }
      return;
    }
    const fclr = e.target.closest('[data-fclear]');
    if (fclr) {
      const k = fclr.dataset.fclear;
      if (k === 'region') { ctx.state.find.region = 'all'; ctx.state.homeRegion = 'all'; }
      else ctx.state.find[k] = '전체';
      ctx.state.find.showAll = false;
      ctx.save();
      ctx.rerender();
      return;
    }
    const tab = e.target.closest('#findTabs225 [data-cond]');
    if (tab) {
      /* v225 — 밑줄 탭: 분야 전환(검색어 비움) · 활성 인디케이터 이동 */
      ctx.state.find.cond = normalizeCond(tab.dataset.cond);
      ctx.state.find.q = '';
      ctx.state.find.showAll = false;
      ctx.save();
      ctx.rerender();
      setTimeout(() => {
        const on = document.querySelector('#findTabs225 [aria-current="true"]');
        if (on) { try { on.scrollIntoView({ inline: 'nearest', block: 'nearest' }); } catch (_) {} }
      }, 30);
    }
  });
}
