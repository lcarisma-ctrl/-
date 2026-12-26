import { icon, bustSVG } from '../icons.js';
import { BRAND, PARTNERS, REGIONS, CONDS, FILTERS, SORTS, SEARCH_SUGGEST, REGION_CENTER, ORTHO_COND, daysLabel, won, isPartnerReviewing, partnerVerifyLabel, partnerNextLabel, regionSubOf, normalizeCond, matchPartner, normalizeSearch, isOrthoPartner, isOrthoQuery, zeroSuggestions } from '../data.js';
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

function card(p, ctx, twoCol, q) {
  const reviewing = isPartnerReviewing(p);
  const fav = !reviewing && ctx.state.favs.has(p.id);
  const sum = reviewSummaryOf(reviewsOf(ctx, p));
  const dist = f2(ctx, p);
  /* v182 — 검색어가 이름·분야·태그·지역이 아니라 증상·분야 키워드로 맞은 경우 그 근거를 카드에 한 줄 적는다 */
  const why = (() => {
    const qq = String(q || '').trim();
    if (!qq) return '';
    const toks = qq.toLowerCase().split(/\s+/).map(normalizeSearch).filter(Boolean);
    if (!toks.length) return '';
    const basic = normalizeSearch(`${p.name || ''} ${p.shortName || ''} ${p.field || ''} ${p.fieldLabel || ''} ${p.license || ''} ${(p.tags || []).join(' ')} ${(p.areas || []).join(' ')}`);
    if (toks.every((t) => basic.includes(t))) return '';
    const kwHit = (p.keywords || []).filter((k) => toks.some((t) => normalizeSearch(k).includes(t) || t.includes(normalizeSearch(k))));
    return kwHit.length ? `<div class="search-why">검색어 '${esc(qq)}' 일치 · 증상·분야 키워드 ${kwHit.slice(0, 3).map(esc).join(', ')}</div>` : '';
  })();
  return `
  <article class="tcard" data-act="tcard" data-id="${p.id}" data-reviewing="${reviewing}" role="button" tabindex="0" aria-label="${p.name} 상세 보기">
    <div class="top">
      <span class="ph"><span class="avabox"${twoCol ? '' : ' style="width:72px;height:72px;border-radius:20px"'}>${bustSVG()}</span></span>
      <div class="who">
        <div class="name">${p.name}${!twoCol ? `<span class="badge">${p.license}</span>` : ''}</div>
        <div class="field"><b>${p.fieldLabel}</b><br>${p.areas.join(' · ')} · ${daysLabel(p.days)} 가능</div>
        <div class="verify">${icon('badge-check', { size: 14, stroke: 2 })}${partnerVerifyLabel(p)}</div>
        ${sum.count ? `<div style="margin-top:5px"><span class="rating-badge">별점 ${sum.avgStars} · 후기 ${sum.count}</span></div>` : ''}
        ${why}
      </div>
      ${reviewing
    ? `<button class="heart" type="button" data-fav="${p.id}" aria-pressed="false" aria-disabled="true" aria-label="${p.name} 선생님은 프로필 심사 중이라 찜은 심사 후에 할 수 있어요" style="opacity:.42">${icon('heart', { size: 22, stroke: 2 })}</button>`
    : `<button class="heart" type="button" data-fav="${p.id}" aria-pressed="${!!fav}" aria-label="${p.name} ${fav ? '찜 해제' : '찜하기'}">${icon('heart', { size: 22, stroke: 2 })}</button>`}
    </div>
    ${!twoCol ? `<div class="tags">${p.tags.map((t) => `<span class="tag">${t}</span>`).join('')}</div>` : ''}
    <div class="foot">
      ${reviewing
    ? `<span class="next"><span class="status-pill-review">심사 중 · 상담으로 먼저 문의하기</span>${dist !== null ? `<span class="nx-t" style="font-weight:600">약 ${dist.toFixed(1)}km</span>` : ''}</span>`
    : `<span class="next"><i></i><span class="nx-t">${partnerNextLabel(p)}${dist !== null ? ` · 약 ${dist.toFixed(1)}km` : ''}</span></span>`}
      <span class="price">${won(BRAND.price)}원 <small>/ 60분</small></span>
    </div>
  </article>`;
}
function f2(ctx, p) { const d = distanceKm(ctx, p); return d === null ? null : d; }

/* v207 — 검색 결과 목록·결과 수 라벨·초기화 버튼을 한 함수(단일 렌더 사이클)에서 함께 만든다.
   검색어를 바꾸면 이 하나로 라벨과 목록이 동시에 같은 값으로 갱신된다(이전 값 잔존·깜박임 0). */
function resultParts(ctx) {
  const f = ctx.state.find;
  f.cond = normalizeCond(f.cond);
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
        + `<div class="${f.twoCol ? 'two-col' : ''}">${secondary.map((p) => card(p, ctx, !!f.twoCol, f.q)).join('')}</div>`
        + '</div>'
      : '';
    listHTML = `<div class="${f.twoCol ? 'two-col' : ''}" id="teacherList">${shown.map((p) => card(p, ctx, !!f.twoCol, f.q)).join('')}</div>`
      + (primary.length > 5 && !f.showAll ? `<button class="btn line" type="button" data-act="more" style="margin-top:10px">더 보기 (${primary.length - 5}명)</button>` : '')
      + secondaryBlock;
  }

  const countHTML = secondary.length
    ? `추천 <b>${primary.length}명</b><small>다른 분야 ${secondary.length}명</small>`
    : `선생님 <b>${list.length}명</b>`;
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
  const regionChips = REGIONS.map((r) => { const sub = regionSubOf(r); return `<button class="chip" type="button" data-region="${r.id}" aria-pressed="${f.region === r.id}">${r.label}${sub ? `<small>${sub}</small>` : ''}</button>`; }).join('');
  /* v191 — 분야 칩에 '근골격계·정형외과' 묶음 칩을 신설(전문 분야 '근골격계·수술 후' 선생님을 1순위로) */
  /* v200 — 글자 '아주 크게'에서 분야 칩이 3줄을 차지해 첫 화면 선생님 카드가 0개가 되던 문제:
     앞 4개만 먼저 보이고 '분야 더보기'로 펼친다(기본/크게는 그대로 전체 노출) */
  const COND_FOLD_N = 2;
  const condList = [{ id: '전체', label: '전체 분야' }, { id: ORTHO_COND, label: ORTHO_COND }, ...CONDS];
  const condLg = (() => { try { return document.documentElement.getAttribute('data-font-scale') === 'lg'; } catch (_) { return false; } })();
  const condSelIdx = condList.findIndex((c) => c.id === f.cond);
  const condFolded = condLg && !f.condOpen && condSelIdx < COND_FOLD_N;
  const condChips = condList.map((c, i) => `<button class="chip" type="button" data-cond="${c.id}" aria-pressed="${f.cond === c.id}"${condFolded && i >= COND_FOLD_N ? ' hidden' : ''}>${c.label}</button>`).join('')
    + (condLg ? `<button class="chip cond-more" type="button" data-act="condmore" aria-expanded="${condFolded ? 'false' : 'true'}" aria-label="${condFolded ? '분야 필터 더보기' : '분야 필터 접기'}">${condFolded ? `더보기 (${condList.length - COND_FOLD_N})` : '접기'}</button>` : '');
  /* v182 — 걸어 둔 추가 필터(성별·경력·요일·시간대)를 화면에 보여 주고 하나씩 해제 */
  const AF_LABEL = { gender: '성별', career: '경력', day: '요일', time: '시간대' };
  const activeFilterChips = Object.keys(AF_LABEL).filter((k) => (verifiedAny || (k !== 'gender' && k !== 'career')) && f[k] !== '전체')
    .map((k) => `<button class="af-chip" type="button" data-fclear="${k}" aria-label="${AF_LABEL[k]} 필터 해제(${esc(f[k])})">${AF_LABEL[k]} · ${esc(f[k])} ${icon('x', { size: 12, stroke: 2.4 })}</button>`).join('');

  const sortLabel = (SORTS.find((s) => s.id === f.sort) || SORTS[0]).label;

  /* v181 — 추천·최근 검색어는 검색창을 눌렀을 때만 펼쳐 첫 화면 위쪽이 길어지지 않게 한다 */
  const suggestHtml = qEmpty && (recent.length || SEARCH_SUGGEST.length)
    ? `<div class="recent-chips" id="findSuggBox" hidden aria-label="추천·최근 검색어">`
      + recent.slice(0, 4).map((q) => `<button class="sugg-chip" type="button" data-sugg="${esc(q)}">최근 · ${esc(q)}</button>`).join('')
      + SEARCH_SUGGEST.map((q) => `<button class="sugg-chip" type="button" data-sugg="${esc(q)}">${esc(q)}</button>`).join('')
      + '</div>' : '';

  /* v189 — '심사 중' 반복 정리: 안내는 화면 위쪽 한 문장으로, 카드에는 하단 앰버 배지 한 곳만 */
  const allReviewing = !ctx.hasBookable();
  const topNotice = allReviewing
    ? '<p class="notice find-review-notice" id="findReviewNotice" style="margin:2px 0 10px">지금은 심사 중인 선생님만 있어요. 상담으로 문의하시면 심사 완료 후 우선 안내드려요.</p>'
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
    <div style="height:14px"></div>
    <div class="chips region-chips" role="group" aria-label="지역 선택">${regionChips}</div>
    <div class="chips cond-chips${condFolded ? ' is-folded' : ''}" id="findCondChips" role="group" aria-label="분야 선택" style="margin-top:2px">${condChips}</div>
    ${activeFilterChips ? `<div class="af-row" id="findActiveFilters" aria-label="적용된 필터">${activeFilterChips}</div>` : ''}
    ${topNotice}
    <div class="find-tools">
      <span class="result-count" id="findCount">${R.countHTML}</span>
      <button class="sort-btn" type="button" data-act="reset" id="findReset"${R.showReset ? '' : ' hidden'}>초기화</button>
      <button class="filter-btn" type="button" data-act="filter">${icon('sliders', { size: 16, stroke: 2 })}필터${activeFilters ? `<span class="cnt">${activeFilters}</span>` : ''}</button>
      <button class="sort-btn" type="button" data-act="sort">${sortLabel}${icon('chev-down', { size: 15, stroke: 2 })}</button>
      <button class="sort-btn" type="button" data-act="view" aria-pressed="${!!f.twoCol}" aria-label="${f.twoCol ? '2열로 보는 중 · 눌러서 1열로 보기' : '1열로 보는 중 · 눌러서 2열로 보기'}">${f.twoCol ? '2열' : '1열'}</button>
    </div>
    <div id="findResults">${listHTML}</div>
    <p class="notice" style="margin-top:18px">${ctx.hasBookable()
      ? '일산동구·파주는 바로 예약할 수 있어요. 덕양구·일산서구는 오픈 알림을 신청하면 예약이 열리는 즉시 알려드립니다. 선생님 프로필은 면허·경력 검증이 끝나면 실제 정보로 표시돼요.'
      : '일산동구·파주 상담 가능. 덕양구·일산서구는 오픈 알림을 신청할 수 있어요.'}</p>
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
  const q = el.querySelector('#findQ');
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
      else if (a === 'filter') ctx.sheets.openFilter(ctx);
      else if (a === 'sort') ctx.sheets.openSort(ctx);
      else if (a === 'view') { ctx.state.find.twoCol = !ctx.state.find.twoCol; ctx.save(); ctx.rerender(); }
      else if (a === 'more') { ctx.state.find.showAll = true; ctx.rerender(); }
      else if (a === 'condmore') {
        /* v200 — 아주 크게: 분야 칩 접기/펼치기 */
        ctx.state.find.condOpen = !ctx.state.find.condOpen;
        ctx.rerender();
      }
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
      } else if (a === 'tcard') {
        const p = PARTNERS.find((x) => x.id === act.dataset.id);
        if (p && q && q.value) { saveRecent(ctx, q.value); ctx.save(); }
        ctx.go(`detail/${act.dataset.id}`, { push: true });
      } else if (a === 'toconsult') {
        ctx.go('consult', { anchor: 'inquiry' });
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
        /* v200 — 아주 크게에서 접힌 뒤 고른 분야가 첫 4개 밖이면 펼친 상태를 유지하고, 첫 4개 안이면 다시 접는다 */
        const pickIdx = [{ id: '전체' }, { id: ORTHO_COND }, ...CONDS].findIndex((c) => c.id === nextCond);
        ctx.state.find.condOpen = pickIdx >= 2;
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

  el.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const c = e.target.closest('.tcard');
    if (c) { e.preventDefault(); c.click(); }
  });
}
