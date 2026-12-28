import { icon, bustSVG } from '../icons.js';
import { BRAND, PARTNERS, REGIONS, CONDS, FILTERS, SORTS, SEARCH_SUGGEST, REGION_CENTER, ORTHO_COND, daysLabel, won, isPartnerReviewing, isPartnerBookable, isPartnerApproved, partnerVerifyLabel, partnerNextLabel, regionSubOf, normalizeCond, matchPartner, normalizeSearch, isOrthoPartner, isOrthoQuery, zeroSuggestions } from '../data.js';
import { live, loadReviews, reviewsForTeacher, reviewSummaryOf } from '../core/live.js';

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

function reviewsOf(ctx, p) {
  return reviewsForTeacher(ctx.serverReviews(), p);
}

/* v170 — 분야(상태) 매칭 단일 기준: CONDS id ↔ PARTNERS.field(또는 표시 라벨)
   v191 — '근골격계·정형외과' 묶음 칩은 전문 분야 '근골격계·수술 후' 선생님을 모은다 */
export function matchesCond(p, cond) {
  const c = normalizeCond(cond);
  if (c === '전체') return true;
  if (c === ORTHO_COND) return isOrthoPartner(p);
  return p.field === c || p.fieldLabel === c;
}

export function filtered(ctx, override) {
  const f = Object.assign({}, ctx.state.find, override || {});
  const cond = normalizeCond(f.cond);
  let list = PARTNERS.slice();
  if (f.favOnly) list = list.filter((p) => ctx.state.favs.has(p.id) && !isPartnerReviewing(p));
  if (f.region !== 'all') { const rl = ctx.region(f.region).label; list = list.filter((p) => p.areas.includes(rl)); }
  if (cond !== '전체') list = list.filter((p) => matchesCond(p, cond));
  const q = (f.q || '').trim();
  /* v176 — 이름·분야·태그·지역 + keywords(무릎·어깨 등) 정규화 매칭 — 추천 검색어 0건 방지 */
  if (q) list = list.filter((p) => matchPartner(p, q));
  /* v182 — 프로필 심사 중(예시 자리) 선생님의 성별·경력은 공개 전 정보라 필터에 걸지 않는다(심사 완료 선생님이 생기기 전까지 성별·경력 필터는 숨김) */
  const verifiedAny = PARTNERS.some((p) => !isPartnerReviewing(p));
  if (verifiedAny && f.gender !== '전체') list = list.filter((p) => p.gender === f.gender);
  if (verifiedAny && f.career !== '전체') list = list.filter((p) => p.career === f.career);
  if (f.day !== '전체') { const dow = ['일', '월', '화', '수', '목', '금', '토'].indexOf(f.day); if (dow >= 0) list = list.filter((p) => p.days.includes(dow)); }
  if (f.time !== '전체') list = list.filter((p) => (p.times || []).includes(f.time));
  if (f.sort === 'name') list.sort((a, b) => a.name.localeCompare(b.name, 'ko'));
  if (f.sort === 'distance') {
    const dOf = (p) => { const d = distanceKm(ctx, p); return d === null ? 99999 : d; };
    list.sort((a, b) => dOf(a) - dOf(b));
  }
  /* v191 — 넓은 검색어(자세교정·거북목·스포츠재활·도수치료 등)·정형외과 칩에서는
     근골격계·정형외과 전문 선생님을 1순위로 두고, 신경계·보행 등 다른 분야 선생님은 보조 그룹으로 분리한다 */
  let primary = list;
  let secondary = [];
  if (list.length > 1 && (cond === ORTHO_COND || isOrthoQuery(q))) {
    const ortho = list.filter((p) => isOrthoPartner(p));
    const rest = list.filter((p) => !isOrthoPartner(p));
    if (ortho.length) { primary = ortho; secondary = rest; }
  }
  return { list: primary.concat(secondary), primary, secondary, unverified: false };
}

/* v209 — 찾기 카드 3행 스캔 구조 통일 (v222 — 홈 선생님 카드와 같은 톤: 아바타 · 정직 배지('프로필 심사 중') · 첫 결제 무료 평가 쿠폰 적용 예정 칩)
   1행 이름 + 배지 / 2행 분야·지역 / 쿠폰 칩 / (숨김) 3행 가격 + 상담 버튼
   카드 간격 12px · 내부 패딩 12px · 심사 중 '가능 요일' 은 카드에서 숨긴다(예약 가능 오인 방지) */
function card(p, ctx, twoCol, q) {
  const reviewing = isPartnerReviewing(p);
  const fav = !reviewing && ctx.state.favs.has(p.id);
  const dist = f2(ctx, p);
  const tone = (p.tone === 'cream' || p.tone === 'mint') ? p.tone : 'blue';
  const statusTxt = reviewing ? (isPartnerApproved(p) ? '활동 준비 중' : '프로필 심사 중') : '예약 가능';
  const visual = p.photo
    ? `<img src="${esc(p.photo)}" alt="" loading="lazy" decoding="async">`
    : bustSVG('tav222-svg');
  /* v214 — 접근성: 카드 루트의 role=button + 안쪽 버튼 중첩을 없앱다(div + 이름 버튼 + 찜 버튼 + 상담 버튼이 각각 독립 버튼). 심사 중 카드에는 가격을 숨긴다 */
  return `
  <div class="tcard tcard209 tcard222${reviewing ? ' is-reviewing209' : ''}${twoCol ? ' is-two209' : ''}" data-id="${esc(p.id)}" data-reviewing="${reviewing}">
    <span class="tav222 tone-${tone}" aria-hidden="true">${visual}</span>
    <div class="tbody222">
    <div class="tr209 tr209-1">
      <button class="tnamebtn214" type="button" data-act="tcard" data-id="${esc(p.id)}" aria-label="${esc(p.name)} 상세 보기"><span class="tname209">${esc(p.name)}</span></button>
      <span class="tr209-sp"></span>
      ${reviewing
    ? `<button class="heart heart209" type="button" data-fav="${p.id}" aria-pressed="false" disabled aria-label="${esc(p.name)} 선생님은 프로필 심사 중이라 찜은 심사 후에 할 수 있어요" style="opacity:.42">${icon('heart', { size: 22, stroke: 2 })}</button>`
    : `<button class="heart heart209" type="button" data-fav="${p.id}" aria-pressed="${!!fav}" aria-label="${esc(p.name)} ${fav ? '찜 해제' : '찜하기'}">${icon('heart', { size: 22, stroke: 2 })}</button>`}
    </div>
    <div class="tr209 tr209-2"><span class="tmeta209">${esc(p.fieldLabel)} · ${esc(p.areas.join(' · '))}</span></div>
    <div class="tr209 tr209-c222">
      ${reviewing ? `<span class="tbadge209">${statusTxt}</span>` : `<span class="badge">${esc(p.license)} · ${statusTxt}</span>`}
      <span class="cp222">${icon('ticket', { size: 13, stroke: 2 })}<span>첫 결제 무료 평가 쿠폰 <em>${reviewing ? '적용 예정' : '포함'}</em></span></span>
    </div>
    <div class="tr209 tr209-3">
      ${reviewing ? `<span class="tprice214-none">${isPartnerApproved(p) ? '예약 준비 중 · 확인 후 금액 안내' : '확인 후 금액 안내'}</span>` : `<span class="tprice209">${won(BRAND.price)}원 <small>/회</small></span><span class="tchip209">예약 가능</span>`}
      ${dist !== null ? `<span class="tdist209">약 ${dist.toFixed(1)}km</span>` : ''}
      <span class="tr209-sp"></span>
      ${reviewing
    ? `<button class="tbtn209" type="button" data-act="tconsult" data-id="${esc(p.id)}" aria-label="${esc(p.name)} 선생님 상담 신청하기">상담 신청</button>`
    : `<button class="tbtn209" type="button" data-act="tbook" data-id="${esc(p.id)}" aria-label="${esc(p.name)} 선생님 예약하기">예약</button>`}
    </div>
    </div>
  </div>`;
}
function f2(ctx, p) { const d = distanceKm(ctx, p); return d === null ? null : d; }

/* v207 — 검색 결과 목록·결과 수 라벨·초기화 버튼을 한 함수(단일 렌더 사이클)에서 함께 만든다.
   검색어를 바꾸면 이 하나로 라벨과 목록이 동시에 같은 값으로 갱신된다(이전 값 잔존·깜박임 0). */
/* v214 — 선생님이 8명 미만이면 과잉 필터·정렬·2열 토글을 숨기고 깔끔한 1열 목록만 보여 준다 */
const simpleList214 = () => PARTNERS.length < 8;

function resultParts(ctx) {
  const f = ctx.state.find;
  f.cond = normalizeCond(f.cond);
  const simple214 = simpleList214();
  const { list, primary, secondary } = filtered(ctx);
  const shown = f.showAll ? primary : primary.slice(0, 5);
  const verifiedAny = PARTNERS.some((p) => !isPartnerReviewing(p));
  const activeFilters = Object.keys(FILTERS).filter((k) => (verifiedAny || (k !== 'gender' && k !== 'career')) && f[k] !== '전체').length;
  const hasExtraFilter = ['gender', 'career', 'day', 'time'].some((k) => (verifiedAny || (k !== 'gender' && k !== 'career')) && f[k] !== '전체');
  const regionCondOn = f.region !== 'all' || normalizeCond(f.cond) !== '전체';
  const qTrim = String(f.q || '').trim();
  const qEmpty = !qTrim;

  let listHTML = '';
  const selReg = f.region !== 'all' ? ctx.region(f.region) : null;
  const soonReg = selReg && selReg.status !== 'open' ? selReg : null;
  /* v170 — 지역 필터 때문에 0명이지만 지역을 넓히면 맞는 선생님이 있을 때 한 번에 볼 수 있게
     v181 — 성별·경력·요일·시간 같은 추가 필터가 걸려 0명인 경우를 '지역에 선생님이 없다'로 오안내하지 않는다 */
  const widerByRegion = !hasExtraFilter && !list.length && f.region !== 'all' && filtered(ctx, { region: 'all' }).list.length > 0;
  if (!list.length) {
    /* v176 — 빈 결과 원인별로 정확한 안내(검색어 없음·찜 없음·지역 오픈 전·분야 0명·필터 조합)
       · 오픈 알림 버튼은 오픈 전 지역을 골랐을 때만 — 열린 지역·검색 0건에 엉뚱한 알림 버튼을 붙이지 않는다 */
    const condId = normalizeCond(f.cond);
    let head = '조건에 맞는 선생님이 없어요';
    let msg;
    if (soonReg) {
      head = '아직 예약 오픈 전이에요';
      msg = `${soonReg.label}는 아직 예약 오픈 전이에요. 오픈 알림을 신청하면 예약이 열리는 즉시 알려드려요.`;
    } else if (f.favOnly) {
      head = '찜한 선생님이 없어요';
      msg = '마음에 드는 선생님의 하트를 눌러 찜해 두면 여기서 모아 볼 수 있어요.';
    } else if (qTrim) {
      head = `'${esc(qTrim)}' 검색 결과가 없어요`;
      msg = '다른 검색어로 찾아보거나 필터를 줄여 보세요.';
    } else if (condId === '소아 재활') {
      head = '소아 재활 선생님은 모집 중이에요';
      msg = '소아 재활 선생님은 모집 중이에요. 상담 탭에서 카카오로 문의하거나 전화 문의를 남겨 주세요.';
    } else if (condId !== '전체') {
      head = `${esc(condId)} 선생님이 없어요`;
      msg = widerByRegion
        ? `${ctx.region(f.region).label}에는 이 분야 선생님이 없어요. 다른 지역에는 있어요.`
        : `${esc(condId)} 분야 선생님은 아직 없어요. 상담 탭에서 문의를 남겨 주세요.`;
    } else if (widerByRegion) {
      msg = `${ctx.region(f.region).label}에는 선생님이 없어요. 다른 지역에는 있어요.`;
    } else if (hasExtraFilter) {
      msg = '선택한 필터 조건에 맞는 선생님이 없어요. 필터를 줄여 보거나 필터 초기화를 눌러 주세요.';
    } else {
      msg = '조건에 맞는 선생님이 없어요. 필터를 줄여 보세요.';
    }
    /* v174 — 빈 결과에서 막다른 화면이 되지 않게: 전체 선생님 보기 · (오픈 전 지역만) 오픈 알림 신청하기
       v181 — 빈 결과 안내에서 동작이 같은 '전체 선생님 보기'와 '필터 초기화'를 중복으로 두지 않고 하나만 둔다 */
    const resetAll = { cond: '전체', region: 'all', q: '', favOnly: false, gender: '전체', career: '전체', day: '전체', time: '전체' };
    const afterReset = filtered(ctx, resetAll).list.length;
    const notifyRegionName = soonReg ? soonReg.label : '';
    /* v191 — 0건 화면에는 어떤 검색어든 추천 동의어 제안 칩 3개 + 검색어 초기화 버튼을 항상 둔다 */
    const zeroSugg = qTrim ? zeroSuggestions(qTrim) : [];
    const zeroBlock = qTrim
      ? `<div class="zero-sugg" id="findZeroSugg" aria-label="추천 검색어">`
        + '<span class="zs-label">이렇게 검색해 보세요</span>'
        + `<div class="zs-chips">${zeroSugg.map((s) => `<button class="sugg-chip" type="button" data-sugg="${esc(s)}">${esc(s)}</button>`).join('')}</div>`
        + '</div>'
      : '';
    listHTML = `<div class="empty-box"><h3>${head}</h3><p>${msg}</p>`
      + zeroBlock
      + (qTrim ? '<button class="btn" type="button" data-act="clearq" style="margin-bottom:8px">검색어 초기화</button>' : '')
      + (condId !== '전체' ? '<button class="btn soft" type="button" data-act="toconsult" style="margin-bottom:8px">상담 탭에서 문의하기</button>' : '')
      + (afterReset ? '<button class="btn soft" type="button" data-act="resetall" style="margin-bottom:8px">전체 선생님 보기</button>' : '')
      + (soonReg ? `<button class="btn soft" type="button" data-act="notify" data-notify-region="${notifyRegionName}" style="margin-bottom:8px">${notifyRegionName} 오픈 알림 신청하기</button>` : '')
      + (widerByRegion ? '<button class="btn soft" type="button" data-act="allregion" style="margin-bottom:8px">지역 전체에서 보기</button>' : '')
      + '</div>';
  } else {
    /* v191 — 넓은 검색어·정형외과 칩에서는 근골격계 선생님을 1순위로, 다른 분야는 보조 그룹으로 분리해 보여 준다 */
    const secondaryBlock = secondary.length
      ? `<div class="find-secondary" id="findSecondary">`
        + '<div class="sec-head" style="margin-top:22px"><div><h3>다른 분야 선생님도 함께 볼 수 있어요</h3><p>검색어와 관련 있는 다른 분야 선생님이에요</p></div></div>'
        + `<div class="${(!simple214 && f.twoCol) ? 'two-col' : ''}">${secondary.map((p) => card(p, ctx, !simple214 && !!f.twoCol, f.q)).join('')}</div>`
        + '</div>'
      : '';
    listHTML = `<div class="${(!simple214 && f.twoCol) ? 'two-col' : ''}" id="teacherList">${shown.map((p) => card(p, ctx, !simple214 && !!f.twoCol, f.q)).join('')}</div>`
      + (primary.length > 5 && !f.showAll ? `<button class="btn line" type="button" data-act="more" style="margin-top:10px">더 보기 (${primary.length - 5}명)</button>` : '')
      + secondaryBlock;
  }

  /* v219 — 확인된 선생님이 0명이면 명수를 세어 보여주지 않고 '심사 중인 선생님 예시'로 정직하게 표기 */
  const countHTML = !verifiedAny
    ? '심사 중인 선생님 예시'
    : (secondary.length
      ? `추천 <b>${primary.length}명</b> <small>다른 분야 ${secondary.length}명</small>`
      : `선생님 <b>${list.length}명</b>`);
  const showReset = hasExtraFilter || regionCondOn || !!qTrim || !!f.favOnly;
  return { list, primary, secondary, qTrim, qEmpty, verifiedAny, activeFilters, hasExtraFilter, regionCondOn, listHTML, countHTML, showReset };
}

export function html(ctx) {
  const f = ctx.state.find;
  f.cond = normalizeCond(f.cond);
  const R = resultParts(ctx);
  const { verifiedAny, activeFilters, qEmpty, qTrim, listHTML } = R;
  const recent = (ctx.state.recentSearch || []).map(cleanRecent).filter(Boolean);

  /* v168 · 활동 중 선생님이 없으면 지역 칩의 '바로 예약'을 '상담 가능'으로 바꿔 보여 준다 */
  /* v208 — 지역 칩 라벨+값 경계에 공백 문자와 CSS gap을 함께 둔다(렌더 textContent·innerText 붙음 0) */
  const regionChips = REGIONS.map((r) => { const sub = regionSubOf(r); return `<button class="chip" type="button" data-region="${r.id}" aria-pressed="${f.region === r.id}">${r.label}${sub ? ` <small>${sub}</small>` : ''}</button>`; }).join('');
  /* v191 — 분야 칩에 '근골격계·정형외과' 묶음 칩을 신설(전문 분야 '근골격계·수술 후' 선생님을 1순위로) */
  /* v208 — '아주 크게'에서 분야 칩이 2~3줄로 늘어나 첫 카드 가격·CTA가 탭바에 가리던 문제:
     v200의 접기 대신 가로 스크롤 1줄로 모든 칩을 보여 준다(CSS: html[data-font-scale="lg"] .chips.cond-chips) */
  const condList = [{ id: '전체', label: '전체 분야' }, { id: ORTHO_COND, label: ORTHO_COND }, ...CONDS];
  const condChips = condList.map((c) => `<button class="chip" type="button" data-cond="${c.id}" aria-pressed="${f.cond === c.id}">${c.label}</button>`).join('');
  /* v182 — 걸어 둔 추가 필터(성별·경력·요일·시간대)를 화면에 보여 주고 하나씩 해제 */
  const AF_LABEL = { gender: '성별', career: '경력', day: '요일', time: '시간대' };
  const activeFilterChips = Object.keys(AF_LABEL).filter((k) => (verifiedAny || (k !== 'gender' && k !== 'career')) && f[k] !== '전체')
    .map((k) => `<button class="af-chip" type="button" data-fclear="${k}" aria-label="${AF_LABEL[k]} 필터 해제(${esc(f[k])})">${AF_LABEL[k]} · ${esc(f[k])} ${icon('x', { size: 12, stroke: 2.4 })}</button>`).join('');

  const sortLabel = (SORTS.find((s) => s.id === f.sort) || SORTS[0]).label;
  /* v211 — 찾기 필터 1줄+접힘: 분야 칩은 토글로 접어 두고, 지역 칩과 함께 한 줄에 둔다(첫 선생님 카드 상단 240px 이내) */
  const condOpen211 = !!f.condOpen;
  const condNow211 = f.cond && f.cond !== '전체' ? f.cond : '전체 분야';
  const simple214 = simpleList214();

  /* v181 — 추천·최근 검색어는 검색창을 눌렀을 때만 펼쳐 첫 화면 위쪽이 길어지지 않게 한다 */
  const suggestHtml = qEmpty && (recent.length || SEARCH_SUGGEST.length)
    ? `<div class="recent-chips" id="findSuggBox" hidden aria-label="추천·최근 검색어">`
      + recent.slice(0, 4).map((q) => `<button class="sugg-chip" type="button" data-sugg="${esc(q)}">최근 · ${esc(q)}</button>`).join('')
      + SEARCH_SUGGEST.map((q) => `<button class="sugg-chip" type="button" data-sugg="${esc(q)}">${esc(q)}</button>`).join('')
      + '</div>' : '';

  /* v189 — '심사 중' 반복 정리: 안내는 화면 위쪽 한 문장으로, 카드에는 하단 앰버 배지 한 곳만 */
  const allReviewing = !ctx.hasBookable();
  const topNotice = allReviewing
    ? '<p class="notice find-review-notice" id="findReviewNotice" style="margin:2px 0 10px">지금은 확인 중인 선생님만 있어요. 상담을 남기면 확인되는 대로 먼저 안내해 드려요.</p>'
    : '';

  return `
  <div class="topbar">
    <span class="ttl">선생님 찾기</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="gps" aria-label="내 주변 거리순 정렬" aria-pressed="${f.sort === 'distance'}" style="${f.sort === 'distance' ? 'color:var(--blue-d)' : ''}">${icon('pin', { size: 22, stroke: 2 })}</button>
    <button class="iconbtn" type="button" data-act="favonly" aria-label="찜한 선생님만 보기" aria-pressed="${!!f.favOnly}" style="${f.favOnly ? 'color:var(--red)' : ''}">${icon('heart', { size: 23, stroke: 2 })}</button>
  </div>
  <div class="pad" style="padding-top:6px">
    <label class="search find-search">${icon('search', { size: 20, stroke: 2 })}
      <input id="findQ" type="search" enterkeyhint="search" placeholder="회전근개, 무릎수술, 허리디스크 등" aria-label="선생님 검색" value="${(f.q || '').replace(/"/g, '&quot;')}" list="findSugg161">
      <datalist id="findSugg161">${SEARCH_SUGGEST.map((q) => `<option value="${esc(q)}"></option>`).join('')}</datalist>
    </label>
    ${suggestHtml}
    <div class="find-filterline211" id="findFilterLine211">
      ${simple214 ? '' : `<button class="fchip211${f.cond !== '전체' ? ' is-on' : ''}${condOpen211 ? ' is-open' : ''}" type="button" id="findCondToggle211" data-act="condtoggle" aria-expanded="${condOpen211 ? 'true' : 'false'}" aria-controls="findCondChips">
        ${icon('sliders', { size: 14, stroke: 2 })}<span class="fchip-t">분야 · ${esc(condNow211)}</span><span class="fchip-c">${condOpen211 ? '접기' : '펼치기'}</span>
      </button>`}
      <div class="chips region-chips" role="group" aria-label="지역 선택">${regionChips}</div>
    </div>
    ${simple214 ? '' : `<div class="chips cond-chips" id="findCondChips" role="group" aria-label="분야 선택"${condOpen211 ? '' : ' hidden'}>${condChips}</div>`}
    ${activeFilterChips ? `<div class="af-row" id="findActiveFilters" aria-label="적용된 필터">${activeFilterChips}</div>` : ''}
    <div class="find-tools">
      <span class="result-count" id="findCount">${R.countHTML}</span>
      <button class="sort-btn" type="button" data-act="reset" id="findReset"${R.showReset ? '' : ' hidden'}>초기화</button>
      ${simple214 ? '' : `<button class="filter-btn" type="button" data-act="filter">${icon('sliders', { size: 16, stroke: 2 })}필터${activeFilters ? `<span class="cnt">${activeFilters}</span>` : ''}</button>
      <button class="sort-btn" type="button" data-act="sort">${sortLabel}${icon('chev-down', { size: 15, stroke: 2 })}</button>
      <button class="sort-btn" type="button" data-act="view" aria-pressed="${!!f.twoCol}" aria-label="${f.twoCol ? '2열로 보는 중 · 눌러서 1열로 보기' : '1열로 보는 중 · 눌러서 2열로 보기'}">${f.twoCol ? '2열' : '1열'}</button>`}
    </div>
    <div id="findResults">${listHTML}</div>
    ${topNotice}
    <p class="notice" style="margin-top:18px">${ctx.hasBookable()
      ? '선생님 프로필 심사가 끝나면 일산동구·파주에서 예약·방문이 열려요. 지금은 상담을 먼저 받아요. 덕양구·일산서구는 오픈 알림을 신청하면 예약이 열리는 즉시 알려드립니다.'
      : '지금은 상담만 받아요. 확인이 끝나면 일산동구·파주에서 예약·방문이 열리고, 덕양구·일산서구는 열리면 알려드려요.'}</p>
    <!-- v216 — 하단 안내문이 탭바에 잘리지 않게 마지막 여백을 더 둔다 -->
    <div class="find-foot-space216" id="findFootSpace216" aria-hidden="true"></div>
  </div>`;
}

/* v207 — 최근 검색어 정제: 태그 기호·제어문자 제거, 공백 정리, 길이 24자 제한.
   '평가/상담' 같은 슬래시·중간점 등 일반 기호는 그대로 둔다. */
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
  if (sb && R.qTrim) sb.hidden = true;
  return R;
}

export function mount(el, ctx) {
  loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
  const q0 = el.querySelector('#findQ');
  const q = q0;
  if (q) {
    q.addEventListener('input', () => {
      ctx.state.find.q = q.value;
      ctx.state.find.showAll = false;
      clearTimeout(mount._t); mount._t = null;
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
      /* v182 — 프로필 심사 중(예시 자리) 선생님은 찜 대상이 아니다(찜 목록도 시드 데이터로 채우지 않는다) */
      if (fp && isPartnerReviewing(fp)) { ctx.toast('프로필 심사가 끝나면 실제 선생님을 찜할 수 있어요'); return; }
      if (ctx.state.favs.has(id)) { ctx.state.favs.delete(id); ctx.toast('찜을 해제했어요'); }
      else { ctx.state.favs.add(id); ctx.toast('찜한 선생님에 담았어요'); }
      ctx.save();
      ctx.rerender();
      return;
    }
    const act = e.target.closest('[data-act]');
    if (act) {
      const a = act.dataset.act;
      if (a === 'favonly') { ctx.state.find.favOnly = !ctx.state.find.favOnly; ctx.rerender(); }
      else if (a === 'condtoggle') { ctx.state.find.condOpen = !ctx.state.find.condOpen; ctx.rerender(); }
      else if (a === 'filter') ctx.sheets.openFilter(ctx);
      else if (a === 'sort') ctx.sheets.openSort(ctx);
      else if (a === 'view') { ctx.state.find.twoCol = !ctx.state.find.twoCol; ctx.save(); ctx.rerender(); }
      else if (a === 'more') { ctx.state.find.showAll = true; ctx.rerender(); }
      else if (a === 'gps') {
        if (!navigator.geolocation) { ctx.toast('이 기기에서는 위치를 사용할 수 없어요'); return; }
        ctx.toast('내 위치를 확인하고 있어요');
        navigator.geolocation.getCurrentPosition((pos) => {
          ctx.state.gps = { lat: pos.coords.latitude, lng: pos.coords.longitude, at: Date.now() };
          ctx.state.find.sort = 'distance';
          ctx.save();
          ctx.rerender();
          ctx.toast('가까운 지역 순으로 정렬했어요');
        }, () => { ctx.toast('위치 권한을 허용하면 거리순으로 볼 수 있어요'); }, { enableHighAccuracy: false, timeout: 8000, maximumAge: 60000 });
      } else if (a === 'reset') {
        /* v176 — 필터 초기화는 지역·홈 선택까지 '전체 지역'으로 함께 맞춘다 */
        ctx.state.find = { ...ctx.state.find, cond: '전체', region: 'all', q: '', favOnly: false, gender: '전체', career: '전체', day: '전체', time: '전체', showAll: false, condOpen: false };
        ctx.state.homeRegion = 'all';
        ctx.state._findFavKeep = false;
        ctx.save();
        ctx.rerender();
      } else if (a === 'allregion') {
        ctx.state.find.region = 'all';
        ctx.state.find.q = '';
        ctx.state.find.showAll = false;
        ctx.state.homeRegion = 'all';
        ctx.save();
        ctx.rerender();
        ctx.toast('지역 전체에서 보여드려요');
      } else if (a === 'resetall') {
        /* v176 — favOnly까지 확실히 꺼서 전체 4명이 보이게 · 홈 지역 선택도 전체 지역으로 동기화 */
        ctx.state.find = { ...ctx.state.find, cond: '전체', region: 'all', q: '', favOnly: false, gender: '전체', career: '전체', day: '전체', time: '전체', showAll: false, condOpen: false };
        ctx.state.homeRegion = 'all';
        ctx.state._findFavKeep = false;
        ctx.save();
        ctx.rerender();
        ctx.toast('전체 선생님을 보여드려요');
      } else if (a === 'clearq') {
        /* v191 — 0건 화면의 '검색어 초기화': 검색어만 비우고 지역·분야 필터는 그대로 둔다 */
        ctx.state.find.q = '';
        ctx.state.find.showAll = false;
        ctx.save();
        ctx.rerender();
      } else if (a === 'notify') {
        const rn = act.dataset.notifyRegion || '';
        const r = ctx.state.find.region !== 'all' ? ctx.region(ctx.state.find.region) : null;
        if (rn) ctx.sheets.openNotify(ctx, rn);
        else if (r) ctx.sheets.openNotify(ctx, r.label);
      } else if (a === 'tconsult') {
        /* v209 — 카드 우하단 44px 상담 버튼: 선생님 맥락을 유지한 채 상담 문의로 바로 이동 */
        const p = PARTNERS.find((x) => x.id === act.dataset.id);
        if (!p) return;
        ctx.state.consult.teacherId = p.id;
        ctx.state.consult.planId = '';
        ctx.state._consultKeepTeacher = true;
        ctx.save();
        ctx.go('consult', { push: true });
      } else if (a === 'tbook') {
        /* v217 — '예약' 버튼은 실제로 예약 화면(booking/{id})으로 간다(상세로만 가던 동선·문구 불일치 해소).
           예약 가능(bookable)이 아니면 상담 화면으로 보낸다. */
        const p = PARTNERS.find((x) => x.id === act.dataset.id);
        if (!p) return;
        if (!isPartnerBookable(p)) {
          ctx.state.consult.teacherId = p.id;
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
      } else if (a === 'toconsult') {
        ctx.go('consult');
      }
      return;
    }
    const fclr = e.target.closest('[data-fclear]');
    if (fclr) {
      ctx.state.find[fclr.dataset.fclear] = '전체';
      ctx.state.find.showAll = false;
      ctx.save();
      ctx.rerender();
      return;
    }
    const chip = e.target.closest('[data-region],[data-cond]');
    if (chip) {
      /* v174 — 지역·분야를 새로 고르면 이전 검색어가 남아 빈 결과가 되지 않게 검색어를 비운다 */
      ctx.state.find.q = '';
      ctx.state.find.showAll = false;
      if (chip.dataset.region) {
        /* v176 — 열린 지역(전체 지역 포함)은 홈 지역 선택과 같은 값으로 동기화한다.
           오픈 전 지역(덕양구·일산서구)은 오픈 알림 신청 대상일 뿐 활성 지역(homeRegion)을 바꾸지 않는다. */
        ctx.state.find.region = chip.dataset.region;
        const rr176 = ctx.region(chip.dataset.region);
        if (rr176 && rr176.status === 'open') ctx.state.homeRegion = chip.dataset.region;
        ctx.state._findFavKeep = false;
      }
      if (chip.dataset.cond) {
        /* v170 — 분야 id 정규화 + 고른 지역에 이 분야 선생님이 없으면 지역 전체로 넓혀 0명에 막히지 않게 */
        const nextCond = normalizeCond(chip.dataset.cond);
        ctx.state.find.cond = nextCond;
        ctx.state.find.condOpen = false;
        if (ctx.state.find.region !== 'all' && !filtered(ctx).list.length && filtered(ctx, { region: 'all', q: '', favOnly: false }).list.length) {
          ctx.state.find.region = 'all';
          ctx.state.homeRegion = 'all';
          ctx.toast('이 분야 선생님은 다른 지역에 있어요. 지역 전체로 보여드려요');
        }
      }
      ctx.save();
      ctx.rerender();
    }
  });

  /* v214 — 카드 루트가 더 이상 role=button 이 아니므로 키보드 처리도 이름 버튼(button) 기본 동작을 그대로 쓴다 */
}
