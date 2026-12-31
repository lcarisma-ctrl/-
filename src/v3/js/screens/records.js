import { icon } from '../icons.js';
import { BRAND, PARTNERS, PLANS, EXERCISE_CHECKS, GOAL_PRESETS, SELF_MOTION, DAY_KO, holidayNameOf, holidayShortOf, monthCalendarHTML, supplyState, SUPPLY_STATE, FREE_EVAL_SENTENCE } from '../data.js';
import { sessionToken, sessionPhone } from '../core/auth.js';
import { live, loadRecords } from '../core/live.js';
import * as store from '../core/store.js';
import { statusChips } from '../core/ui238.js';

export const title = '관리 — 똑똑쌤';

const STATUS_KO = { requested: '예약 요청 · 선생님 확인 대기', confirmed: '예약 확정', canceled: '취소됨', completed: '방문 완료', noshow: '노쇼' };
const SCORE_LABEL = { pain: '통증', motion: '움직임·관절', balance: '균형·보행', adl: '일상동작' };

function tl(cls, ic, title, body, when) {
  return `<div class="tl-item ${cls}"><span class="tl-dot">${icon(ic, { size: 16, stroke: 2 })}</span><div class="tl-body">`
    + `${when ? `<span class="when">${when}</span>` : ''}<b>${title}</b><p>${body}</p></div></div>`;
}
function esc(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function whenOf(ctx, b) {
  const p = PARTNERS.find((x) => x.id === b.partnerId) || PARTNERS[0];
  const plan = PLANS.find((x) => x.id === b.planId) || PLANS[0];
  return `${plan.name} · ${b.dateIso ? `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim() : '일정 확인 중'} · ${p.name}`;
}
function dLabel(iso) {
  const s = String(iso || '').slice(0, 10);
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  return m ? `${Number(m[2])}.${Number(m[3])}` : (s || '');
}
function deltaClass(key, d) {
  if (!d) return '';
  const better = key === 'pain' ? d < 0 : d > 0;
  return better ? 'delta-up' : 'delta-down';
}
/* v184 — 통증 척도 단일 기준: NRS 0(통증 없음)~10(매우 심함). 옛 일지의 1~5(5=없음)는 NRS로 환산한다 */
const NRS_LABEL = '통증 NRS 0(없음)~10(매우 심함)';
function painNrsOf(r) {
  if (!r) return null;
  if (r.painNrs != null && r.painNrs !== '') { const n = Number(r.painNrs); return isFinite(n) ? Math.max(0, Math.min(10, Math.round(n))) : null; }
  if (r.painScale === 'nrs10' && r.pain != null && r.pain !== '') { const n = Number(r.pain); return isFinite(n) ? Math.max(0, Math.min(10, Math.round(n))) : null; }
  if (r.pain != null && r.pain !== '') {
    const n = Number(r.pain);
    if (!isFinite(n)) return null;
    if (n >= 1 && n <= 5) return Math.round((5 - n) * 2.5);
    return Math.max(0, Math.min(10, Math.round(n)));
  }
  return null;
}
function fmtDelta(d) { return d > 0 ? `+${d}` : `${d}`; }

/* ---------- v170 · 날짜별 몸 상태 기록(불편감 0~10 · 움직임 범위 · 메모) ---------- */
function pad2(n) { return (n < 10 ? '0' : '') + n; }
function shiftIso(iso, delta) {
  const d = store.dateFromIso(iso) || new Date();
  d.setDate(d.getDate() + delta);
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
}
/* 기록 탭에서 보고 있는 날짜 — 미래로는 가지 않고, 형식이 깨졌으면 오늘로 */
function recDateOf(ctx) {
  const today = store.isoToday();
  const iso = String(ctx.state.recDate || '');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(iso) || iso > today) return today;
  return iso;
}
function selfLogValue(log) {
  if (!log) return '';
  const bits = [];
  if (log.discomfort != null) bits.push(`불편감 ${Number(log.discomfort)}/10`);
  if (log.motion) { const m = SELF_MOTION.find((x) => x.id === log.motion); bits.push(`움직임 ${m ? m.label : log.motion}`); }
  return bits.join(' · ');
}
function selfLogHas(log) {
  return !!(log && (log.discomfort != null || log.motion || String(log.memo || '').trim()));
}
function syncSelfLogHistory(ctx, date, log) {
  const tools = ctx.state.tools || (ctx.state.tools = {});
  const hist = (tools.history || (tools.history = [])).filter((h) => !(h && h.kind === 'selflog' && h.date === date));
  const value = selfLogValue(log);
  const memo = String((log && log.memo) || '').trim();
  if (value || memo) {
    hist.unshift({ kind: 'selflog', date, label: '몸 상태 기록', value: value || '메모', memo, at: (log && log.at) || new Date().toISOString() });
  }
  tools.history = hist.slice(0, 20);
}
/* v172 — 자가 측정·몸 상태 기록·운동 체크 전에 보이는 안전 안내(짧고 읽기 쉽게 · 비의료 면책 포함) */
function safetyNote() {
  return `<div class="safety-note" id="recSafetyNote" role="note" aria-label="운동 안전 안내">`
    + `<b>${icon('shield', { size: 16, stroke: 2 })}운동 중 꼭 지켜 주세요</b>`
    + '<p>통증·<wbr>어지러움·<wbr>호흡곤란·<wbr>가슴 통증이 생기면 <b>즉시 중단</b>하고 전문의·병원에서 상담받으세요. 응급 상황이면 <b><a class="tel-link" href="tel:119">119</a></b>에 연락해 주세요.</p>'
    + '<p class="sn-fine">이 기록은 진단이 아닌 참고용이고, 똑똑쌤은 의료기관이 아닌 방문 운동·일상 활동 보조 서비스예요.</p>'
    + '</div>';
}

/* v174 — 게스트(비로그인)에게는 자가 측정·몸 상태·오늘의 운동 기록을 기본값·이전 로컬 기록까지 포함해 보여주지 않는다 */
function guestRecordLock() {
  return `<div class="sec" id="guestRecordsLock">`
    + '<div class="sec-head"><div><h3>몸 상태 기록 · 오늘의 운동 · 자가 측정</h3><p>로그인 후 기록을 남길 수 있어요</p></div></div>'
    + '<div class="locked-card"><span class="lock-ic">' + icon('lock', { size: 24, stroke: 2 }) + '</span><h4>로그인 후 기록을 남길 수 있어요</h4>'
    + '<p>몸 상태 기록·오늘의 운동·자가 측정 결과는 로그인한 계정에만 보여드려요. 로그인하지 않은 상태에서는 기본값이나 이 기기에 남은 이전 기록을 표시하지 않아요.</p>'
    + '<div class="lk-btns"><button class="btn soft" type="button" data-act="login">로그인하기</button></div></div>'
    + '</div>';
}

function selfLogSection(ctx) {
  const today = store.isoToday();
  const cur = recDateOf(ctx);
  const logs = ctx.state.selfLogs || (ctx.state.selfLogs = {});
  const log = logs[cur] || {};
  const has = selfLogHas(log);
  const off = store.offsetOfIso(cur);
  const full = ctx.dateLabelIso(cur);
  const dayLabel = full.replace(/^(오늘|내일|모레)\s*/, '');
  const rel = off === 0 ? '오늘' : (off === -1 ? '어제' : `${-(off || 0)}일 전`);
  const dates = [0, -1, -2, -3, -4].map((d) => store.isoOfOffset(d));
  const chips = dates.map((iso, i) => {
    const on = iso === cur;
    const dot = selfLogHas(logs[iso]);
    const t = i === 0 ? '오늘' : (i === 1 ? '어제' : `${Number(iso.slice(5, 7))}.${Number(iso.slice(8, 10))}`);
    return `<button class="sl-datechip" type="button" data-sl-date="${iso}" aria-pressed="${on}" aria-label="${t} 기록 보기">${t}${dot ? '<i aria-hidden="true"></i>' : ''}</button>`;
  }).join('');
  const nums = Array.from({ length: 11 }, (_, n) => `<button type="button" data-disc="${n}" aria-pressed="${log.discomfort != null && Number(log.discomfort) === n}" aria-label="불편감 ${n}점">${n}</button>`).join('');
  const motions = SELF_MOTION.map((m) => `<button type="button" data-motion="${m.id}" aria-pressed="${log.motion === m.id}">${m.label}</button>`).join('');
  return `<div class="sec" id="selfLogBox">
    <div class="sec-head"><div><h3>몸 상태 기록</h3><p>그날 느낀 불편함과 움직임을 가볍게 남겨요</p></div><span class="badge">이 기기에 저장</span></div>
    <div class="card sl-card">
      <p class="sl-safety" id="slSafetyTop" style="margin:0 0 10px">기록 전 통증·<wbr>어지러움·<wbr>호흡곤란·<wbr>가슴 통증이 생기면 즉시 멈추고, 응급 시 <a class="tel-link" href="tel:119">119</a>에 연락하세요.</p>
      <div class="sl-date">
        <button class="sl-nav" type="button" data-act="sl-prev" aria-label="이전 날">${icon('chev-left', { size: 18, stroke: 2 })}</button>
        <div class="sl-day"><b>${dayLabel}</b><span>${rel}${has ? ' · 기록 있음' : ' · 아직 기록 없음'}</span></div>
        <button class="sl-nav" type="button" data-act="sl-next" aria-label="다음 날" ${cur === today ? 'disabled' : ''}>${icon('chev-right', { size: 18, stroke: 2 })}</button>
      </div>
      <div class="sl-dates" role="group" aria-label="최근 날짜">${chips}</div>
      ${has ? `<p class="sl-note">${icon('check', { size: 14, stroke: 3 })}${off === 0 ? '오늘 기록' : '지난 기록'}을 불러왔어요. 고쳐서 다시 저장할 수 있어요.</p>` : ''}
      <p class="sl-label">${off === 0 ? '오늘의 불편감' : '그날의 불편감'} <b>${log.discomfort != null ? log.discomfort : '-'}</b><small>/ 10</small></p>
      <div class="sl-scale" role="group" aria-label="불편감 0부터 10까지">${nums}</div>
      <p class="sl-hint">0은 불편 없음, 10은 많이 불편한 상태예요. 내가 느낀 그대로 골라 주세요.</p>
      <p class="sl-label" style="margin-top:16px">움직임 범위</p>
      <div class="sl-motion" role="group" aria-label="움직임 범위">${motions}</div>
      <div class="field"><label for="slMemo">메모 (선택)</label><textarea id="slMemo" rows="2" maxlength="200" placeholder="예) 계단 내려갈 때 무릎이 조금 불편했어요.">${esc(log.memo || '')}</textarea></div>
      <button class="btn soft sm" type="button" data-act="sl-save">${has ? '수정해서 다시 저장' : '이 날 기록 저장'}</button>
      <p class="sl-hint" style="margin-top:8px">이 기록은 내가 남기는 참고 메모예요. 정확한 평가는 선생님과 함께 확인해요.</p>
    </div>
  </div>`;
}

function chartHtml(assessments) {
  const list = assessments.slice(-6);
  if (!list.length) return '';
  const W = 320; const H = 150; const PL = 26; const PR = 10; const PT = 12; const PB = 22;
  const colors = { pain: '#E8506F', motion: '#1B64DA', balance: '#0D9488', adl: '#B45309' };
  const n = list.length;
  const x = (i) => (n === 1 ? (PL + W - PR) / 2 : PL + (i * (W - PL - PR)) / (n - 1));
  const y = (v) => PT + (1 - Math.max(0, Math.min(10, v)) / 10) * (H - PT - PB);
  let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="회차별 컨디션 점수 변화 그래프">`;
  [0, 5, 10].forEach((v) => {
    svg += `<line x1="${PL}" y1="${y(v)}" x2="${W - PR}" y2="${y(v)}" stroke="#E6ECF5" stroke-width="1"/>`;
    /* v176 — SVG 축 글자도 글자 크기 설정(lg)을 따라 커지도록 상대 크기(em)로 쓴다 */
    svg += `<text x="${PL - 5}" y="${y(v) + 3}" font-size=".6em" fill="#7C8CA3" text-anchor="end">${v}</text>`;
  });
  list.forEach((r, i) => { svg += `<text x="${x(i)}" y="${H - 6}" font-size=".6em" fill="#7C8CA3" text-anchor="middle">${r.phase === 'eval' ? '초기' : `${r.round || i + 1}회`}</text>`; });
  Object.keys(SCORE_LABEL).forEach((k) => {
    const pts = [];
    list.forEach((r, i) => { const v = r.scores && r.scores[k]; if (v != null) pts.push(`${x(i)},${y(v)}`); });
    if (!pts.length) return;
    if (pts.length > 1) svg += `<polyline points="${pts.join(' ')}" fill="none" stroke="${colors[k]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`;
    list.forEach((r, i) => { const v = r.scores && r.scores[k]; if (v != null) svg += `<circle cx="${x(i)}" cy="${y(v)}" r="3.2" fill="${colors[k]}"/>`; });
  });
  svg += '</svg>';
  const legend = Object.keys(SCORE_LABEL).map((k) => `<span><i style="background:${colors[k]}"></i>${SCORE_LABEL[k]}</span>`).join('');
  return `<div class="chart-wrap"><div class="chart-legend">${legend}</div>${svg}</div>`;
}

function recordsSection(ctx) {
  const u = ctx.user();
  const logged = u.loggedIn;
  const kk = u.kakaoGuest;
  const recs = ctx.serverRecords();
  const err = live.records.error;
  const cachedAt = ctx.state.recordsCache && ctx.state.recordsCache.at;
  const assessments = recs.filter((r) => r.kind === 'assessment').sort((a, b) => String(a.at || '').localeCompare(String(b.at || '')));
  const journals = recs.filter((r) => r.kind === 'journal').sort((a, b) => String(b.at || '').localeCompare(String(a.at || '')));
  const goals = recs.filter((r) => r.kind === 'goal');

  let head = '<div class="sec-head"><div><h3>선생님 기록</h3><p>방문 운동 일지 · 운동 가이드 · 컨디션 체크 · 목표</p></div>'
    + `<button class="more" type="button" data-act="recrefresh">${icon('refresh', { size: 15, stroke: 2 })}새로고침</button></div>`;

  if (!logged) {
    /* v167 — 게스트·미연결 카카오 잠금 문구를 한 기준으로 통일 */
    return `<div class="sec records-srv" id="recordsServer">${head}<div class="locked-card"><span class="lock-ic">${icon('lock', { size: 24, stroke: 2 })}</span><h4>${kk ? '휴대폰 번호를 연결하면 선생님 기록을 볼 수 있어요' : '로그인 후 선생님 기록을 볼 수 있어요'}</h4><p>선생님이 남긴 방문 운동 일지·컨디션 체크·운동 목표와 보호자 리포트가 이곳에 표시돼요.${kk ? ' 카카오 로그인됨 · 휴대폰 번호를 연결하면 이어서 볼 수 있어요.' : ''}</p><div class="lk-btns"><button class="btn soft" type="button" data-act="${kk ? 'kakaolink' : 'login'}">${kk ? '번호 연결하기' : '로그인하기'}</button></div></div></div>`;
  }

  let note = '';
  if (err) {
    const authErr = err === 'auth_required' || err === 'auth_failed';
    note = authErr
      ? '<p class="notice" id="recordsAuthNote" style="margin-bottom:10px">본인확인이 만료돼 선생님 기록을 불러오지 못했어요. 새로고침을 누르면 문자 인증 한 번으로 다시 불러와요.</p>'
      : (cachedAt
        ? `<p class="notice" style="margin-bottom:10px">서버에 연결하지 못해 최근에 받아둔 기록(${dLabel(new Date(cachedAt).toISOString())})만 보여드려요.</p>`
        : '<p class="notice" style="margin-bottom:10px">선생님 기록을 불러오지 못했어요. 잠시 뒤 새로고침을 눌러 주세요.</p>');
  }

  if (!recs.length) {
    return `<div class="sec records-srv" id="recordsServer">${head}${note}`
      + `<div class="empty-state" id="recordsEmpty238"><span class="es-ic" aria-hidden="true">${icon('doc', { size: 22, stroke: 2 })}</span><h3>선생님이 남긴 기록이 아직 없어요</h3><p>방문이 끝나고 선생님이 방문 운동 일지를 남기면 이곳에 표시돼요.</p><button class="btn es-cta" type="button" data-act="recrefresh">새로고침</button></div></div>`;
  }

  /* v238 — 기록 종류 상태 필터 칩 + 개수 (다크 필 = 선택) */
  const rFilter = ['all', 'journal', 'assessment', 'goal'].includes(ctx.state.manageLogFilter) ? ctx.state.manageLogFilter : 'all';
  const logChips = statusChips([
    { key: 'all', label: '전체', count: recs.length, active: rFilter === 'all' },
    { key: 'journal', label: '방문 일지', count: journals.length, active: rFilter === 'journal' },
    { key: 'assessment', label: '컨디션 체크', count: assessments.length, active: rFilter === 'assessment' },
    { key: 'goal', label: '운동 목표', count: goals.length, active: rFilter === 'goal' },
  ], { id: 'manageLogChips238', label: '기록 종류 필터', attr: 'logchip' });

  const items = [];
  // 컨디션 체크 카드 (직전 체크와 점수 비교)
  if (rFilter === 'all' || rFilter === 'assessment') assessments.forEach((r, i) => {
    const prev = i > 0 ? assessments[i - 1] : null;
    const sc = r.scores || {};
    const rows = Object.keys(SCORE_LABEL).map((k) => {
      const v = sc[k]; if (v == null) return '';
      const d = prev && prev.scores && prev.scores[k] != null ? Number(v) - Number(prev.scores[k]) : null;
      return `<dt>${SCORE_LABEL[k]}</dt><dd>${v}/10${d != null && d !== 0 ? ` <span class="${deltaClass(k, d)}">(${fmtDelta(d)})</span>` : ''}</dd>`;
    }).join('');
    items.push(`<div class="rcard" data-record-kind="assessment"><div class="rh"><b>${r.phase === 'eval' ? '첫 컨디션 체크' : `컨디션 체크 ${r.round || ''}회`}</b><span>${esc(dLabel(r.date || r.at))}${r.teacherName ? ` · ${esc(r.teacherName)}` : ''}</span></div>`
      + `<dl class="kv">${rows}</dl>`
      + (r.goals && r.goals.length ? `<div style="display:flex;flex-wrap:wrap;gap:5px;margin-top:9px">${r.goals.map((g) => `<span class="tag">${esc(g)}</span>`).join('')}</div>` : '')
      + (r.memo ? `<p style="margin:8px 0 0;font-size: var(--fs-13);color:var(--sub);line-height:1.6">${esc(r.memo)}</p>` : '')
      + '</div>');
  });
  // 방문 일지
  if (rFilter === 'all' || rFilter === 'journal') journals.forEach((r) => {
    const bits = [];
    const pn = painNrsOf(r);
    if (pn != null) bits.push(`통증 NRS ${pn}/10`);
    if (r.condition != null) bits.push(`컨디션 ${r.condition}/5`);
    items.push(`<div class="rcard" data-record-kind="journal"><div class="rh"><b>방문 운동 일지</b><span>${esc(dLabel(r.visitDate || r.date || r.at))}${r.teacherName ? ` · ${esc(r.teacherName)}` : ''}</span></div>`
      + (bits.length ? `<p style="margin:7px 0 0;font-size: var(--fs-14);font-weight:700;color:var(--blue-d)">${bits.join(' · ')}</p>` : '')
      + (r.activities && r.activities.length ? `<div style="display:flex;flex-wrap:wrap;gap:5px;margin-top:7px">${r.activities.map((a) => `<span class="tag">${esc(a)}</span>`).join('')}</div>` : '')
      + (r.note ? `<p style="margin:8px 0 0;font-size: var(--fs-14);color:var(--ink);line-height:1.65">${esc(r.note)}</p>` : '')
      + (r.nextFocus ? `<p style="margin:6px 0 0;font-size: var(--fs-13);color:var(--sub)">다음 목표 · ${esc(r.nextFocus)}</p>` : '')
      + '</div>');
  });
  // 목표
  if (rFilter === 'all' || rFilter === 'goal') goals.forEach((r) => {
    const g = (r.goals || []).map((x) => `<span class="tag">${esc(x.title)}${x.score != null ? ` · ${x.score}/4` : ''}</span>`).join('');
    items.push(`<div class="rcard" data-record-kind="goal"><div class="rh"><b>운동 목표</b><span>${esc(dLabel(r.date || r.at))}</span></div><div style="display:flex;flex-wrap:wrap;gap:5px;margin-top:8px">${g}</div>${r.memo ? `<p style="margin:8px 0 0;font-size: var(--fs-13);color:var(--sub)">${esc(r.memo)}</p>` : ''}</div>`);
  });

  const chart = assessments.length && (rFilter === 'all' || rFilter === 'assessment') ? `<div class="sec" style="margin-top:18px"><div class="sec-head"><div><h3>회차별 컨디션 변화</h3><p>컨디션 점수(0~10) · 통증은 0이 없음, 10이 매우 심함</p></div></div>${chartHtml(assessments)}</div>` : '';

  const latestGoals = assessments.length && assessments[assessments.length - 1].goals ? assessments[assessments.length - 1].goals : [];
  const goalBox = (rFilter === 'all' && latestGoals.length)
    ? `<div class="card" style="margin-top:12px;padding:15px 16px"><p class="menu-head" style="margin:0 0 8px">운동 목표</p><div style="display:flex;flex-wrap:wrap;gap:6px">${latestGoals.map((g) => `<span class="goal-chip" aria-pressed="true">${esc(g)}</span>`).join('')}</div>`
      + (assessments.length ? `<p class="mini-note">최근 컨디션 점수로 변화를 확인해요 — 통증 ${assessments[assessments.length - 1].scores.pain ?? '-'} → 목표 달성 여부는 선생님과 함께 확인해요.</p>` : '') + '</div>'
    : '';

  // 최근 4주 리포트 (B3/F3) — 서버 기록·예약에서 실제 값만 계산
  const now = Date.now();
  const in28 = (iso) => { const t = new Date(iso || 0).getTime(); return t && now - t <= 28 * 86400000; };
  const j28 = journals.filter((r) => in28(r.at));
  const a28 = assessments.filter((r) => in28(r.at));
  const painVals = j28.map(painNrsOf).filter((v) => v != null);
  const week = j28.length;
  const monthly = (rFilter === 'all' ? `<div class="card" style="margin-top:12px;padding:16px">
    <p class="menu-head" style="margin:0 0 8px">최근 4주 리포트</p>
    <div class="card rows" style="box-shadow:none;border:0;padding:0">
      <div class="row"><span class="k">방문 운동 일지</span><span class="v">${j28.length}회</span></div>
      <div class="row"><span class="k">컨디션 체크</span><span class="v">${a28.length}회</span></div>
      <div class="row"><span class="k">평균 통증 (NRS 0~10)</span><span class="v">${painVals.length ? (painVals.reduce((a, b) => a + b, 0) / painVals.length).toFixed(1) + '/10' : '기록 없음'}</span></div>
    </div>
    <p class="mini-note">${week ? '최근 4주 동안 선생님이 남긴 실제 기록만 요약했어요.' : '최근 4주 동안 남겨진 방문 운동 일지가 아직 없어요.'} 통증은 NRS(0 없음~10 매우 심함) 기준이에요.</p>
  </div>` : '');

  const filterEmpty = !items.length
    ? `<div class="empty-state" id="recordsFilterEmpty238"><span class="es-ic" aria-hidden="true">${icon('doc', { size: 22, stroke: 2 })}</span><h3>이 종류의 기록이 없어요</h3><p>다른 기록 종류를 눌러 보거나 전체 기록을 확인해 보세요.</p><button class="es-link" type="button" data-logchip="all">전체 기록 보기</button></div>`
    : '';

  return `<div class="sec records-srv" id="recordsServer">${head}${note}
    ${logChips}
    <div style="display:flex;gap:7px;margin-bottom:10px;flex-wrap:wrap">
      <button class="btn soft sm" type="button" data-act="report" style="width:auto">보호자 리포트</button>
      <button class="btn line sm" type="button" data-act="today" style="width:auto">오늘의 집 운동·컨디션</button>
      <button class="btn line sm" type="button" data-act="checkin" style="width:auto">도착 체크인</button>
    </div>
    ${filterEmpty}
    ${items.length ? `<div class="ff-list" id="recordsList238">${items.join('')}</div>` : ''}
    ${chart}
    ${goalBox}
    ${monthly}
  </div>`;
}

function todaySection(ctx) {
  const t = ctx.state.tools;
  const today = store.isoToday();
  const checks = (t.checks && t.checks.date === today) ? t.checks.done || {} : {};
  const done = Object.keys(checks).filter((k) => checks[k]).length;
  const tp = (t.todayPain && t.todayPain.date === today) ? t.todayPain : { pain: null, memo: '' };
  const checkRows = EXERCISE_CHECKS.map((label, i) => `<label class="check-row"><input type="checkbox" data-check="${i}" ${checks[i] ? 'checked' : ''}><span>${esc(label)}</span></label>`).join('');
  const painBtns = Array.from({ length: 11 }, (_, n) => `<button class="chip" type="button" data-today-pain="${n}" aria-pressed="${Number(tp.pain) === n}" aria-label="오늘의 통증 NRS ${n}점">${n}</button>`).join('');
  const track = (ctx.state.visitTrack || []).slice(0, 4).map((v) => `<div class="row"><span class="k">${v.type === 'checkin' ? '도착 체크인' : '방문 기록'}</span><span class="v">${new Date(v.at).toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' })}</span></div>`).join('');
  return `<div class="sec" id="todayBox">
    <div class="sec-head"><div><h3>오늘의 집 운동</h3><p>집에서 해 본 오늘의 운동을 체크해요 · 통증·어지러움이 생기면 바로 멈춰요</p></div><span class="badge">${done}/${EXERCISE_CHECKS.length} 완료</span></div>
    <div class="card" style="padding:14px 16px">
      <div class="progress"><span style="width:${(done / EXERCISE_CHECKS.length) * 100}%"></span></div>
      <div class="check-list">${checkRows}</div>
    </div>
    <div class="card" style="padding:14px 16px;margin-top:10px" id="todayPainCard">
      <p class="menu-head" style="margin:0 0 8px">오늘의 통증 (NRS 0~10)</p>
      <div class="chips inline">${painBtns}</div>
      <p class="sl-hint" style="margin-top:6px">0은 통증 없음, 10은 매우 심한 통증이에요. 오늘 느낀 그대로 골라 주세요.</p>
      <div class="field" style="margin:10px 0 0"><label for="todayMemo">오늘 운동 메모</label><textarea id="todayMemo" rows="2" placeholder="예) 계단을 오를 때 무릎이 덜 아팠어요.">${esc(tp.memo || '')}</textarea></div>
      <button class="btn soft sm" type="button" data-act="today-save" style="margin-top:8px">오늘 기록 저장</button>
      ${track ? `<div class="card rows" style="box-shadow:none;border:0;padding:6px 0 0;margin-top:8px">${track}</div>` : ''}
    </div>
  </div>`;
}


/* ==========================================================================
   v175 — 관리 탭: 상단 세그먼트(일정 | 기록)
   · 일정: 다음 방문 카드(일정 변경/예약 취소 바로 노출) · 다가오는 방문 목록 · 지난 방문(완료·취소·노쇼)
   · 기록: 기존 기록 탭 내용(안전 안내 · 몸 상태 · 오늘의 운동 · 방문 일지 · 자가 측정 · 보호자 리포트)
   ========================================================================== */
const MANAGE_STATUS_CLS = { requested: 'requested', confirmed: 'confirmed', canceled: 'none', completed: 'confirmed', noshow: 'none' };
function manageTabOf(ctx) { return ctx.state.manageTab === 'logs' ? 'logs' : 'schedule'; }
/* v177 — 관리 > 일정 월간 달력: 보이는 달(YYYY-MM) · 고른 날짜(YYYY-MM-DD) */
function mcalYmOf(v) { return /^\d{4}-(0[1-9]|1[0-2])$/.test(String(v || '')) ? String(v) : ''; }
function mcalShiftYm(ym, n) {
  const [y, m] = String(ym).split('-').map(Number);
  const d = new Date(y, m - 1 + n, 1);
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}`;
}
function isIsoDate(s) { return /^\d{4}-\d{2}-\d{2}$/.test(String(s || '')); }
function managePill(b) {
  return `<span class="status-pill status-pill--${MANAGE_STATUS_CLS[b.status] || 'requested'}" data-status-pill="${b.status}"><i></i>${STATUS_KO[b.status] || b.status}</span>`;
}
function scheduleHtml(ctx) {
  const u = ctx.user();
  if (!u.loggedIn) {
    const kk = u.kakaoGuest;
    return `<div class="sec" id="manageSchedule">
      <div class="locked-card" id="manageGuestLock">
        <span class="lock-ic">${icon('lock', { size: 24, stroke: 2 })}</span>
        <h4>${kk ? '휴대폰 번호를 연결하면 방문 일정을 볼 수 있어요' : '로그인 후 방문 일정을 볼 수 있어요'}</h4>
        <p>다음 방문 날짜·시간·선생님과 예약 상태를 확인하고, 일정 변경·예약 취소까지 이 화면에서 바로 할 수 있어요.</p>
        <div class="lk-btns">
          <button class="btn soft" type="button" data-act="${kk ? 'kakaolink' : 'login'}">${kk ? '번호 연결하기' : '로그인하기'}</button>
          <button class="btn line" type="button" data-act="find" style="margin-top:8px">선생님 찾기</button>
        </div>
      </div>
    </div>`;
  }
  const list = (ctx.state.bookings || []).filter((b) => b && b.id);
  const isUp = (b) => b.status === 'requested' || b.status === 'confirmed';
  const whenOf = (b) => (b.dateIso ? `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim() : '일정 확인 중');
  /* v213 — 다음 방문·다가오는 방문은 같은 원장의 upcomingVisits213(과거·경과 제외) 한 곳에서 파생 */
  const up = store.upcomingVisits213(ctx.state);
  const next = store.nextVisit213(ctx.state);
  const past = list.filter((b) => !isUp(b))
    .sort((a, b) => String(b.updatedAt || b.dateIso || '').localeCompare(String(a.updatedAt || a.dateIso || '')))
    .slice(0, 12);
  const actions = (b) => `<div class="bk-acts" style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:11px">
      <button class="btn line sm" type="button" data-mchg="${esc(b.id)}">일정 변경</button>
      <button class="btn line sm" type="button" data-mcan="${esc(b.id)}" style="color:var(--red)">예약 취소</button>
    </div>`;
  const nextCard = next ? (() => {
    const np = ctx.partner(next.partnerId);
    const nplan = ctx.plan(next.planId);
    return `<div class="next-card" id="manageNextCard">
      <p class="eyebrow">다음 방문</p>
      <h3>${whenOf(next)}<br>${ctx.teacherSubject(np)} 방문해요</h3>
      <p>${nplan.name}${next.addr ? ` · ${esc(next.addr)}` : ''}</p>
      <p style="margin-top:-6px">${managePill(next)}</p>
      <div class="btns">
        <button class="btn soft" type="button" data-mchg="${esc(next.id)}">${icon('calendar', { size: 17, stroke: 2 })}일정 변경</button>
        <button class="btn line" type="button" data-mcan="${esc(next.id)}" style="color:var(--red)">예약 취소</button>
      </div>
      <button class="btn line" type="button" data-act="msync" style="margin-top:8px;width:100%">예약 상태 새로고침</button>
    </div>`;
  })() : '';
  /* v226 — 관리 일정 빈 상태: 달력 카드와 폭·토큰 동일(.card) · '신규 가입 시 40분 무료 평가 쿠폰' 정합 */
  const supplySt = supplyState();
  const emptyCard = !next ? `<div class="next-card empty-card226" id="manageEmptyCard">
      <p class="eyebrow">${supplySt === SUPPLY_STATE.S1 ? '예약 준비 중' : '신규 가입 무료 평가 쿠폰'}</p>
      ${supplySt === SUPPLY_STATE.S0
    ? `<h3>아직 방문 일정이 없어요</h3>
      <p>${FREE_EVAL_SENTENCE} 선생님이 합류하면 첫 방문 평가 40분으로 진행돼요. 평가 결과를 보고 계속할지 결정하시면 돼요.</p>
      <button class="btn" type="button" data-act="notify">합류 소식 받기</button>
      <button class="es-link" type="button" data-act="consult" style="margin-top:10px">상담 문의</button>`
    : (supplySt === SUPPLY_STATE.S1
      ? `<h3>예약이 열리면 여기에 보여요</h3>
      <p>확인을 마친 선생님이 있어요. 보험 가입이 끝나면 예약·결제가 열려요. ${FREE_EVAL_SENTENCE}</p>
      <button class="btn" type="button" data-act="notify">합류 소식 받기</button>`
      : `<h3>아직 예약이 없어요</h3>
      <p>${FREE_EVAL_SENTENCE} 평가 결과를 보고 계속할지 결정하시면 돼요. 강요하지 않습니다.</p>
      <button class="btn" type="button" data-act="book">무료 평가 요청하기</button>
      <button class="es-link" type="button" data-act="find" style="margin-top:10px">선생님 찾기</button>`)}
    </div>` : '';
  /* v238 — 상태 필터 칩 + 개수 (다크 필 = 선택) · 풀프레임 헤어라인 행 */
  const bkFilter = ['all', 'upcoming', 'done', 'canceled'].includes(ctx.state.manageBkFilter) ? ctx.state.manageBkFilter : 'all';
  const cntUp = list.filter(isUp).length;
  const cntDone = list.filter((b) => b.status === 'completed').length;
  const cntCancel = list.filter((b) => b.status === 'canceled' || b.status === 'noshow').length;
  const chipRow = list.length ? `<div class="ff-pad">${statusChips([
    { key: 'all', label: '전체', count: list.length, active: bkFilter === 'all' },
    { key: 'upcoming', label: '예정', count: cntUp, active: bkFilter === 'upcoming' },
    { key: 'done', label: '완료', count: cntDone, active: bkFilter === 'done' },
    { key: 'canceled', label: '취소·노쇼', count: cntCancel, active: bkFilter === 'canceled' },
  ], { id: 'manageBkChips238', label: '방문 상태 필터', attr: 'bkchip' })}</div>` : '';
  const bkRow = (b) => {
    const bp = ctx.partner(b.partnerId);
    const bplan = ctx.plan(b.planId);
    const isOpen = b.status === 'requested' || b.status === 'confirmed';
    return `<div class="ff-row" data-manage-bk="${esc(b.id)}">
      <div class="ff-top"><b class="ff-title">${bplan.name}</b>${managePill(b)}</div>
      <p class="ff-meta">${whenOf(b)}<br>${ctx.teacherLabel(bp)}${b.addr ? ` · ${esc(b.addr)}` : ''}</p>
      ${isOpen ? actions(b) : ''}
    </div>`;
  };
  const fMeta = { upcoming: ['예정된 방문', '예약 요청·확정된 방문을 날짜순으로 보여드려요'], done: ['완료된 방문', '방문을 마친 예약이에요'], canceled: ['취소·노쇼', '취소·노쇼로 기록된 예약이에요'] }[bkFilter];
  let fRows = [];
  if (bkFilter === 'upcoming') fRows = list.filter(isUp).slice().sort((a, b) => `${a.dateIso || ''} ${a.time || ''}`.localeCompare(`${b.dateIso || ''} ${b.time || ''}`));
  else if (bkFilter === 'done') fRows = list.filter((b) => b.status === 'completed').slice().sort((a, b) => String(b.dateIso || b.updatedAt || '').localeCompare(String(a.dateIso || a.updatedAt || '')));
  else if (bkFilter === 'canceled') fRows = list.filter((b) => b.status === 'canceled' || b.status === 'noshow').slice().sort((a, b) => String(b.dateIso || b.updatedAt || '').localeCompare(String(a.dateIso || a.updatedAt || '')));
  const filteredView = bkFilter === 'all' ? '' : `<div class="ff-pad"><div class="sec-head" style="margin-top:14px"><div><h3>${fMeta[0]}</h3><p>${fMeta[1]}</p></div></div></div>`
    + (fRows.length
      ? `<div class="ff-list" id="manageBkList238">${fRows.map(bkRow).join('')}</div>`
      : `<div class="empty-state" id="manageBkFilterEmpty238"><span class="es-ic" aria-hidden="true">${icon('calendar', { size: 22, stroke: 2 })}</span><h3>${fMeta[0]} 내역이 없어요</h3><p>다른 상태를 눌러 보거나 전체 내역을 확인해 보세요.</p><button class="es-link" type="button" data-bkchip="all">전체 내역 보기</button></div>`);
  /* v241 — '다음 방문' 카드와 같은 방문이 '다가오는 방문' 목록에 또 나오지 않게 next 를 제외한다 */
  const upRest = up.filter((b) => !next || b.id !== next.id);
  const upRows = upRest.map(bkRow).join('');
  const pastRows = past.map(bkRow).join('');
  /* v177 — 상단 월간 달력: 방문 있는 날 상태 점 · 공휴일 라벨(차단하지 않음) · 날짜 클릭 시 그날 일정 필터 카드 */
  const todayIso = store.isoToday();
  const todayYm = todayIso.slice(0, 7);
  const calYm = mcalYmOf(ctx.state.manageCal) || todayYm;
  const calSel = isIsoDate(ctx.state.manageCalDate) ? String(ctx.state.manageCalDate) : '';
  const byDate = {};
  list.forEach((b) => { const iso = String(b.dateIso || '').slice(0, 10); if (isIsoDate(iso)) (byDate[iso] || (byDate[iso] = [])).push(b); });
  const calY = Number(calYm.slice(0, 4)); const calM = Number(calYm.slice(5, 7)) - 1;
  const calHtml = monthCalendarHTML({
    y: calY, m: calM, today: todayIso, selected: calSel, ns: 'manage', id: 'manageCal', titleId: 'manageCalTitle', ariaLabel: '방문 일정 월간 달력',
    legend: [{ cls: 'is-up', label: '예정·확정' }, { cls: 'is-done', label: '완료' }, { cls: 'is-off', label: '취소·노쇼' }, { cls: 'is-hol', label: '공휴일' }],
    cellOf: (iso, d) => {
      const bs = byDate[iso] || [];
      const hol = holidayNameOf(iso);
      const dots = [];
      if (bs.some((b) => b.status === 'requested' || b.status === 'confirmed')) dots.push('is-up');
      if (bs.some((b) => b.status === 'completed')) dots.push('is-done');
      if (bs.some((b) => b.status === 'canceled' || b.status === 'noshow')) dots.push('is-off');
      const bits = [`${d.getMonth() + 1}월 ${d.getDate()}일 ${DAY_KO[d.getDay()]}요일`];
      if (hol) bits.push(`공휴일 ${hol}`);
      bits.push(bs.length ? `방문 ${bs.length}건` : '방문 없음');
      return { dots, cls: hol ? 'is-hol' : '', holiday: hol, state: bs.length ? 'has' : 'none', tag: hol ? holidayShortOf(iso) : '', tagCls: 'is-hol', aria: bits.join(', ') };
    },
  });
  const calCard = `<div class="card mcal-card" id="manageCalCard">${calHtml}</div>`;
  const selDate = calSel ? store.dateFromIso(calSel) : null;
  const selHol = calSel ? holidayNameOf(calSel) : '';
  const dayList = calSel ? (byDate[calSel] || []).slice().sort((a, b) => String(a.time || '').localeCompare(String(b.time || ''))) : [];
  const dayCard = selDate ? `<div class="day-band" id="manageDayCard" aria-live="polite">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px">
        <p class="eyebrow" style="margin:0;font-size: var(--fs-13);font-weight:700;letter-spacing:.06em;color:var(--blue-d)">${selDate.getMonth() + 1}월 ${selDate.getDate()}일 방문 일정</p>
        <button class="btn line sm" type="button" data-mcal-all style="width:auto;min-height:36px;padding:0 12px">전체 보기</button>
      </div>
      <p class="mini-note" style="margin:5px 0 0">${DAY_KO[selDate.getDay()]}요일${selHol ? ` · 공휴일 ${esc(selHol)} — 선생님이 가능하면 방문할 수 있어요` : ''}${dayList.length ? ` · ${dayList.length}건` : ''}</p>
      ${dayList.length ? dayList.map((b) => {
        const bp = ctx.partner(b.partnerId); const bplan = ctx.plan(b.planId);
        const act = b.status === 'requested' || b.status === 'confirmed';
        return `<div class="card" style="box-shadow:none;border:1px solid var(--line);padding:13px 14px;margin-top:9px" data-manage-day-bk="${esc(b.id)}">
          <div style="display:flex;justify-content:space-between;gap:8px;align-items:center"><b style="font-size: var(--fs-15);color:var(--ink-title)">${bplan.name}${b.time ? ` · ${esc(b.time)}` : ''}</b>${managePill(b)}</div>
          <p style="margin-top:6px;font-size: var(--fs-14);color:var(--sub);line-height:1.6">${ctx.teacherLabel(bp)}${b.addr ? ` · ${esc(b.addr)}` : ''}</p>
          ${act ? actions(b) : ''}
        </div>`;
      }).join('') : '<p class="mini-note" style="margin:8px 0 0">이 날은 방문 일정이 없어요.</p>'}
    </div>` : '';
  return `<div class="sec" id="manageSchedule">
    ${chipRow}
    ${bkFilter !== 'all' ? filteredView : `${calCard}
    ${calSel ? dayCard : `${nextCard}${emptyCard}
    ${upRest.length ? `<div class="sec-head ff-sec-head"><div><h3>다가오는 방문</h3><p>예정된 방문을 한눈에 볼 수 있어요</p></div></div><div class="ff-list" id="manageUpList238">${upRows}</div>` : ''}
    ${past.length ? `<div class="sec" id="managePast"><div class="sec-head ff-sec-head"><div><h3>지난 방문</h3><p>완료·취소·노쇼 내역까지 모두 보여드려요</p></div></div><div class="ff-list" id="managePastList238">${pastRows}</div>
    </div>` : ''}`}`}
  </div>`;
}

/* v181 — 기록이 어떻게 보이는지 미리 볼 수 있는 '예시' 미리보기(실제 기록이 아님을 분명히 표시) */
function recordSampleHTML() {
  return `<div class="rec-sample" id="recSamplePreview" aria-label="기록 예시 미리보기">
    <span class="rs-tag">예시 미리보기 · 실제 기록 아님</span>
    <div style="display:flex;justify-content:space-between;gap:8px"><b style="font-size: var(--fs-14);color: var(--ink)">방문 운동 일지</b><span style="font-size: var(--fs-13);color:var(--faint)">예) 12.20 · 선생님</span></div>
    <p>통증 NRS 3/10 <span class="rs-scale">(0 없음~10 매우 심함)</span> · 컨디션 4/5 <span class="rs-scale">(5점 기준)</span></p>
    <p>보행 훈련 20분 · 균형 운동 10분<br>다음 목표 · 계단 오르내리기</p>
    <div style="display:flex;justify-content:space-between;gap:8px;margin-top:10px"><b style="font-size: var(--fs-14);color: var(--ink)">몸 상태 기록</b><span style="font-size: var(--fs-13);color:var(--faint)">예) 오늘</span></div>
    <p>불편감 3/10 <span class="rs-scale">(0~10)</span> · 움직임 조금 제한</p>
  </div>`;
}

function logsHtml(ctx) {
  const loggedIn = ctx.user().loggedIn;
  /* v180 — 게스트에게는 로그인 안내를 한 번만 깔끔하게 보여준다(중복 카드·안전 안내로 3화면 늘어나던 것 축소)
     v181 — 홍보 배너를 맨 앞에 두지 않고 잠금 안내(내 기록 자리)를 먼저 보여준다 */
  if (!loggedIn) {
    const kk = ctx.user().kakaoGuest;
    return `<div id="recBody">
      <div class="pad" style="padding-top:16px">
        <div class="locked-card" id="guestRecordsLock">
          <span class="lock-ic">${icon('lock', { size: 24, stroke: 2 })}</span>
          <h4>${kk ? '휴대폰 번호를 연결하면 선생님 기록을 볼 수 있어요' : '로그인 후 기록을 볼 수 있어요'}</h4>
          <p>선생님이 남긴 방문 운동 일지·컨디션 체크·목표와 보호자 리포트가 이곳에 표시돼요.${kk ? ' 카카오 로그인됨 · 휴대폰 번호를 연결하면 이어서 볼 수 있어요.' : ' 예시나 가짜 기록은 실제 기록처럼 보여드리지 않아요. 기록이 어떻게 쌓이는지는 아래 예시로 안내해요.'}</p>
          <div class="lk-btns">
            <button class="btn soft" type="button" data-act="${kk ? 'kakaolink' : 'login'}">${kk ? '번호 연결하기' : '로그인하기'}</button>
            <button class="btn line" type="button" data-act="find" style="margin-top:8px">선생님 먼저 보기</button>
          </div>
        </div>
        <details class="rec-guide-details" id="guestLogsGuideMore" style="margin-top:14px">
          <summary>기록은 이렇게 쌓여요</summary>
          <div class="timeline" style="padding-top:14px">
            ${tl('now', 'badge-check', '1. 운동 가이드', '움직임·근력·균형 상태와 목표를 함께 정해 운동 가이드를 만들어요.', '무료 평가에서 시작')}
            ${tl('', 'activity', '2. 방문 운동 일지', '방문마다 한 운동, 반응, 다음 목표를 선생님이 남겨요.', '')}
            ${tl('', 'timer', '3. 컨디션 체크', '일정 회차 뒤 같은 기준으로 다시 측정해 변화를 확인해요.', '')}
            ${tl('', 'users', '4. 보호자 리포트', '변화와 다음 계획을 정리해 가족과 공유해요.', '')}
          </div>
          ${recordSampleHTML()}
        </details>
      </div>
    </div>`;
  }
  /* v173 — 예약 타임라인은 로그인한 계정의 화면에만 보여준다(게스트·번호 미연결 카카오에는 이전 예약 정보를 남기지 않는다) */
  const bookings = loggedIn ? (ctx.state.bookings || []).slice().sort((a, b) => String(b.createdAt || '').localeCompare(String(a.createdAt || ''))) : [];
  const active = bookings.find((b) => b && b.id === ctx.state.reservation.id && (b.status === 'requested' || b.status === 'confirmed')) || null;
  const completed = bookings.filter((b) => b && b.status === 'completed');
  const r = ctx.state.reservation;
  const t = ctx.state.tools;
  const has = bookings.length > 0;
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];

  const hasTools = !!(t.fall || t.chair);
  const heroTitle = has ? `${ctx.teacherAnd(p)}<br>운동 기록이 시작됐어요` : '운동의 변화,<br>기록으로 확인하세요';
  const heroSub = has
    ? (active && active.status === 'confirmed'
      ? '예약이 확정됐어요. 방문 후 선생님이 남기는 방문 운동 일지와 자가 측정이 이곳에 쌓입니다.'
      : (active
        ? '예약 요청을 보냈어요. 일정이 확정되고 방문이 끝나면 기록이 이곳에 쌓입니다.'
        : (completed.length
          ? '선생님이 남긴 방문 운동 일지와 자가 측정이 이곳에 쌓입니다.'
          : '예약 요청을 보냈어요. 일정이 확정되고 방문이 끝나면 기록이 이곳에 쌓입니다.')))
    : '첫 무료 평가를 받으면 운동 가이드가 이곳에 첫 기록으로 남아요. 가짜 기록은 만들지 않습니다.';
  /* v181 — 기록 홍보 배너는 내 기록(예약·자가 측정)이 있을 때만 맨 위에 둔다. 없으면 빈 상태 안내부터 시작 */
  const showHero = has || hasTools;

  let body = '';
  if (has || t.fall || t.chair) {
    const items = [];
    if (active) {
      items.push(tl('done', 'check', '예약 요청 완료', whenOf(ctx, active), active.status === 'confirmed' ? '예약 확정' : '선생님 확인 대기'));
      if (active.status === 'confirmed') items.push(tl('now', 'badge-check', '예약 확정', `${ctx.teacherSubject(ctx.partner(active.partnerId))} 방문을 준비하고 있어요. 선생님 상담이 열려 있어요.`, ctx.dateLabelIso(active.dateIso)));
      else items.push(tl('now', 'timer', '선생님 확인 대기', '일정이 확정되면 상태가 바뀌고 선생님 상담이 열려요.', ''));
    }
    const doneShown = completed.slice(0, 5);
    doneShown.forEach((b) => items.push(tl('done', 'activity', '방문 완료', whenOf(ctx, b), ctx.dateLabelIso(b.dateIso))));
    const canceled = bookings.filter((b) => b && (b.status === 'canceled' || b.status === 'noshow')).slice(0, 3);
    canceled.forEach((b) => items.push(tl('', 'info', b.status === 'noshow' ? '노쇼 처리' : '예약 취소', whenOf(ctx, b), ctx.dateLabelIso(b.dateIso))));
    if (!doneShown.length) items.push(tl('', 'activity', '방문 운동 일지', '방문이 끝나면 선생님이 남기는 방문 운동 일지가 여기에 쌓여요.', ''));
    const doneTotal = completed.length;
    const measureCount = ((t.history || []).filter((x) => x && (x.kind === 'fall' || x.kind === 'chair')).length) || ((t.fall || t.chair) ? 1 : 0);
    items.push(tl('', 'users', '보호자 리포트', doneTotal || measureCount
      ? `지금까지 방문 ${doneTotal}건 · 자가 측정 ${measureCount}회 기록을 리포트로 가족과 공유할 수 있어요.`
      : '컨디션 변화 리포트를 가족과 공유할 수 있어요.', ''));

    body = `<div class="card" style="padding:22px 20px 6px"><div class="timeline">${items.join('')}</div></div>`
      + '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px">'
      + `<button class="btn soft" type="button" data-act="chat">${icon(ctx.chatOpen() ? 'chat' : 'lock', { size: 18, stroke: 2 })}선생님 상담</button>`
      + '<button class="btn line" type="button" data-act="report">리포트 미리보기</button></div>';
  } else {
    body = `<div class="rec-empty empty-state" id="recEmpty238"><span class="es-ic" aria-hidden="true">${icon('activity', { size: 22, stroke: 2 })}</span><h3>아직 기록이 없어요</h3>`
      + '<p>무료 평가부터 시작하면 운동 가이드, 방문 운동 일지, 컨디션 체크가 이 순서대로 쌓입니다.</p>'
      + `<button class="btn es-cta" type="button" data-act="book">${ctx.hasBookable() ? '무료 평가 요청하기' : '상담 신청하기'}</button>`
      + '<button class="es-link" type="button" data-act="find">선생님 먼저 보기</button></div>'
      + '<div class="sec"><div class="sec-head" style="padding:0 20px"><div><h3>기록은 이렇게 쌓여요</h3><p>무료 평가부터 방문·리포트까지 이 순서로 남아요</p></div></div>'
      + '<div class="card" style="padding:22px 20px 6px"><div class="timeline">'
      + tl('now', 'badge-check', '1. 운동 가이드', '움직임·근력·균형 상태와 목표를 함께 정해 운동 가이드를 만들어요.', '무료 평가에서 시작')
      + tl('', 'activity', '2. 방문 운동 일지', '방문마다 한 운동, 반응, 다음 목표를 선생님이 남겨요.', '')
      + tl('', 'timer', '3. 컨디션 체크 (0~10)', '일정 회차 뒤 같은 기준으로 다시 측정해 변화를 확인해요.', '')
      + tl('', 'users', '4. 보호자 리포트', '변화와 다음 계획을 정리해 가족과 공유해요.', '')
      + '</div>' + recordSampleHTML() + '</div></div>';
  }

  const hist = (t.history || []).slice(0, 5).map((h) => {
    const d = new Date(h.at);
    const day = isNaN(d.getTime()) ? '' : `${d.getMonth() + 1}.${d.getDate()}`;
    return `<div class="card rows" style="margin-bottom:8px"><div class="row"><span class="k">${h.label}${day ? ` · ${day}` : ''}</span><span class="v">${h.value}</span></div></div>`;
  }).join('');

  return `
  ${showHero ? `<div class="rec-hero">
    <p class="eyebrow">운동 가이드 → 방문 운동 일지 → 컨디션 체크 → 보호자 리포트</p>
    <h2>${heroTitle}</h2>
    <p>${heroSub}</p>
  </div>` : ''}
  <div class="pad" style="padding-top:${showHero ? 26 : 16}px">
    <div id="recBody">${body}</div>
    ${safetyNote()}
    ${loggedIn ? selfLogSection(ctx) : guestRecordLock()}
    ${recordsSection(ctx)}
    ${loggedIn ? todaySection(ctx) : ''}
    ${loggedIn ? `<div class="sec">
      <div class="sec-head"><div><h3>내 자가 측정</h3><p>홈에서 측정한 결과가 여기에 쌓여요</p></div></div>
      <p class="sl-safety" id="metricSafetyNote" style="margin:0 0 10px">측정 전 통증·<wbr>어지러움·<wbr>호흡곤란이 있으면 즉시 중단하고, 응급 시 <a class="tel-link" href="tel:119">119</a>에 연락하세요.</p>
      <div class="metric-row">
        <button class="metric" type="button" data-act="fall"><span>낙상 위험 체크</span><b>${t.fall || '아직 측정 전'}</b><small>지금 측정하기</small></button>
        <button class="metric" type="button" data-act="chair"><span>30초 의자 일어나기</span><b>${t.chair || '아직 측정 전'}</b><small>지금 측정하기</small></button>
      </div>
      ${hist}
      <p class="notice" style="margin-top:14px">자가 측정은 진단이 아니에요. 측정 중 통증·<wbr>어지러움·<wbr>호흡곤란이 생기면 즉시 중단하고 응급 시 <a class="tel-link" href="tel:119">119</a>에 연락하세요. 측정 결과는 무료 평가 때 선생님과 함께 해석하면 정확합니다.</p>
    </div>` : ''}
  </div>`;
}

/* v203 — 게스트 관리 화면: 일정·기록 두 탭에 같은 '로그인 후 …' 잠금 카드가 반복되던 것을 하나로 합친다.
   기록 탭에서는 '기록은 이렇게 쌓여요' 접이식 예시 미리보기만 아래에 붙인다(로그인 안내는 한 번만). */
function guestManagePane203(ctx, seg) {
  const kk = ctx.user().kakaoGuest;
  const guide = seg === 'logs' ? `
        <details class="rec-guide-details" id="guestLogsGuideMore" style="margin-top:14px">
          <summary>기록은 이렇게 쌓여요</summary>
          <div class="timeline" style="padding-top:14px">
            ${tl('now', 'badge-check', '1. 운동 가이드', '움직임·근력·균형 상태와 목표를 함께 정해 운동 가이드를 만들어요.', '무료 평가에서 시작')}
            ${tl('', 'activity', '2. 방문 운동 일지', '방문마다 한 운동, 반응, 다음 목표를 선생님이 남겨요.', '')}
            ${tl('', 'timer', '3. 컨디션 체크', '일정 회차 뒤 같은 기준으로 다시 측정해 변화를 확인해요.', '')}
            ${tl('', 'users', '4. 보호자 리포트', '변화와 다음 계획을 정리해 가족과 공유해요.', '')}
          </div>
          ${recordSampleHTML()}
        </details>` : '';
  /* v242 — 뮤즈 P0-5: 비로그인/0건 상태를 상태 설명 + 다음 행동 1개 + 무료 평가 쿠폰 안내로 정돈 */
  return `<div class="pad" id="manageGuestPane" role="tabpanel" aria-labelledby="${seg === 'schedule' ? 'msegSchedule' : 'msegLogs'}" tabindex="0" style="padding-top:16px">
        <div class="locked-card" id="manageGuestLock">
          <span class="lock-ic">${icon('lock', { size: 24, stroke: 2 })}</span>
          <h4>${kk ? '휴대폰 번호를 연결하면 일정·기록을 볼 수 있어요' : '로그인 후 일정·기록을 볼 수 있어요'}</h4>
          <p>${kk ? '카카오 로그인됨 · 휴대폰 번호를 연결하면 방문 일정과 선생님 기록을 이어서 볼 수 있어요.' : '방문 일정·선생님 기록·보호자 리포트는 로그인한 계정에만 보여드려요. 예시나 가짜 기록은 실제 기록처럼 보여드리지 않아요.'}</p>
          <div class="lk-btns">
            <button class="btn soft" type="button" data-act="${kk ? 'kakaolink' : 'login'}">${kk ? '번호 연결하기' : '로그인하기'}</button>
          </div>
        </div>
        <section class="manage-eval242" id="manageEvalCard242" aria-label="무료 평가 쿠폰 안내">
          <p class="eyebrow">신규 가입 무료 평가 쿠폰</p>
          <h3>처음이라면 무료 평가부터 시작해요</h3>
          <p>${FREE_EVAL_SENTENCE} 휴대폰 번호 기준 1회예요. 평가 결과를 보고 계속할지 결정하시면 돼요.</p>
        </section>${guide}
      </div>`;
}

/* v175 — 관리 탭 껍데기: 제목 + 상단 세그먼트(일정 | 기록) */
export function html(ctx) {
  const seg = manageTabOf(ctx);
  const onS = seg === 'schedule' ? 'true' : 'false';
  const onL = seg === 'logs' ? 'true' : 'false';
  const guest = !ctx.user().loggedIn;
  /* v203 — 게스트에게는 '가족 공유'가 클릭 후에야 로그인 모달이 뜨는 혼동을 없애기 위해 처음부터 잠금 표기를 붙인다 */
  const sharePill = guest
    ? `<button class="share-pill share-pill--text is-locked" type="button" data-act="share" aria-label="가족 공유 · 로그인 후 이용" data-guest-lock203="1">${icon('lock', { size: 16, stroke: 2 })}<span>가족 공유</span></button>`
    : `<button class="share-pill share-pill--text" type="button" data-act="share" aria-label="가족과 기록 공유">${icon('share', { size: 18, stroke: 2 })}<span>가족 공유</span></button>`;
  const ctrlS = guest ? 'manageGuestPane' : 'manageSchedulePane';
  const ctrlL = guest ? 'manageGuestPane' : 'manageLogsPane';
  return `
  <div class="topbar">
    <h1 class="ttl">관리</h1>
    <div class="spacer"></div>
    <button class="iconbtn chat-hdr231" type="button" data-act="chatTop" aria-label="상담">${icon('chat', { size: 23, stroke: 2 })}</button>
    ${sharePill}
  </div>
  <div class="mseg" id="manageSeg" role="tablist" aria-label="관리 보기">
    <button type="button" role="tab" id="msegSchedule" data-mseg="schedule" aria-selected="${onS}" aria-controls="${ctrlS}" tabindex="${onS === 'true' ? '0' : '-1'}">일정</button>
    <button type="button" role="tab" id="msegLogs" data-mseg="logs" aria-selected="${onL}" aria-controls="${ctrlL}" tabindex="${onL === 'true' ? '0' : '-1'}">기록</button>
  </div>
  ${guest
    ? guestManagePane203(ctx, seg)
    : (seg === 'schedule'
      ? `<div class="pad" id="manageSchedulePane" role="tabpanel" aria-labelledby="msegSchedule" tabindex="0" style="padding-top:16px">${scheduleHtml(ctx)}</div>`
      : `<div id="manageLogsPane" role="tabpanel" aria-labelledby="msegLogs" tabindex="0">${logsHtml(ctx)}</div>`)}`;
}

export function mount(el, ctx) {
  if (sessionToken()) {
    loadRecords(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) { /* 새 기록이 있으면 다시 그린다 */ ctx.rerenderSoon(); } });
  }
  /* v170 — 몸 상태 기록 조작 중에는 보던 위치를 유지한다(render 가 맨 위로 올리는 것을 되돌림)
     v181 — 기록 새로고침·체크·도착 체크인·오늘 컨디션처럼 '보던 화면에서 바뀌는' 동작도 같은 기준으로 위치 유지 */
  const rerenderKeep = () => {
    const sc = document.getElementById('scroll');
    const top = sc ? sc.scrollTop : 0;
    ctx.rerender();
    if (sc) sc.scrollTop = top;
  };
  el.addEventListener('change', (e) => {
    const t = e.target;
    if (t && t.dataset && t.dataset.check != null) {
      const today = store.isoToday();
      const tools = ctx.state.tools;
      const cur = (tools.checks && tools.checks.date === today) ? tools.checks : (tools.checks = { date: today, done: {} });
      cur.done[t.dataset.check] = !!t.checked;
      ctx.save();
      rerenderKeep();
    }
  });
  /* v181 — 세그먼트(일정 | 기록) 키보드 접근성: 좌우 화살표·Home·End로 탭을 옮기고 초점도 함께 옮긴다 */
  const clearRecordsDeepHash = () => {
    try { if (/^#\/records(\/|\?)/.test(location.hash)) history.replaceState(null, '', location.pathname + location.search + '#/records'); } catch (_) {}
  };
  const segEl = el.querySelector('#manageSeg');
  /* v238 — 상태 필터 칩 좌우 키보드 이동 */
  el.querySelectorAll('.status-chips').forEach((box) => {
    box.addEventListener('keydown', (e) => {
      const keys = ['ArrowLeft', 'ArrowRight', 'Home', 'End'];
      if (!keys.includes(e.key)) return;
      const btns = Array.from(box.querySelectorAll('[role="tab"]'));
      if (!btns.length) return;
      const curI = btns.findIndex((b) => b.getAttribute('aria-selected') === 'true');
      let nextI = curI < 0 ? 0 : curI;
      if (e.key === 'ArrowLeft') nextI = (curI - 1 + btns.length) % btns.length;
      else if (e.key === 'ArrowRight') nextI = (curI + 1) % btns.length;
      else if (e.key === 'Home') nextI = 0;
      else if (e.key === 'End') nextI = btns.length - 1;
      e.preventDefault();
      const b = btns[nextI];
      if (b) b.click();
      setTimeout(() => {
        const id = box.id;
        const again = document.querySelector(`#${id} [role="tab"][aria-selected="true"]`);
        if (again) { try { again.focus({ preventScroll: true }); } catch (_) {} }
      }, 30);
    });
  });
  if (segEl) {
    segEl.addEventListener('keydown', (e) => {
      const keys = ['ArrowLeft', 'ArrowRight', 'Home', 'End'];
      if (!keys.includes(e.key)) return;
      const btns = Array.from(segEl.querySelectorAll('[data-mseg]'));
      const curI = btns.findIndex((b) => b.getAttribute('aria-selected') === 'true');
      let nextI = curI < 0 ? 0 : curI;
      if (e.key === 'ArrowLeft') nextI = (curI - 1 + btns.length) % btns.length;
      else if (e.key === 'ArrowRight') nextI = (curI + 1) % btns.length;
      else if (e.key === 'Home') nextI = 0;
      else if (e.key === 'End') nextI = btns.length - 1;
      const want = btns[nextI] && btns[nextI].dataset.mseg === 'logs' ? 'logs' : 'schedule';
      e.preventDefault();
      if (manageTabOf(ctx) !== want) {
        ctx.state.manageTab = want;
        clearRecordsDeepHash();
        ctx.save();
        ctx.rerender();
        const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = 0;
      }
      const fresh = document.getElementById(want === 'logs' ? 'msegLogs' : 'msegSchedule');
      if (fresh) { try { fresh.focus(); } catch (_) {} }
    });
  }
  /* v170 — 몸 상태 기록: 날짜 이동 · 불편감 0~10 · 움직임 범위 · 저장/수정 */
  const writeLog = (cur, patch) => {
    const logs = ctx.state.selfLogs || (ctx.state.selfLogs = {});
    const log = Object.assign({ discomfort: null, motion: '', memo: '' }, logs[cur] || {});
    Object.assign(log, patch || {});
    log.updatedAt = new Date().toISOString();
    logs[cur] = log;
    ctx.save();
    rerenderKeep();
  };
  el.addEventListener('input', (e) => {
    if (e.target && e.target.id === 'todayMemo') {
      const today = store.isoToday();
      const tools = ctx.state.tools;
      tools.todayPain = Object.assign({ date: today, pain: null, memo: '' }, tools.todayPain && tools.todayPain.date === today ? tools.todayPain : {}, { memo: e.target.value });
    }
  });
  el.addEventListener('click', (e) => {
    /* v238 — 상태 필터 칩(일정 · 기록) — 선택 시 다크 필 + 목록 필터 */
    const bkchip = e.target.closest('[data-bkchip]');
    if (bkchip) {
      const k = bkchip.dataset.bkchip;
      if (['all', 'upcoming', 'done', 'canceled'].includes(k)) {
        ctx.state.manageBkFilter = k;
        ctx.state.manageCalDate = '';
        ctx.save();
        rerenderKeep();
      }
      return;
    }
    const logchip = e.target.closest('[data-logchip]');
    if (logchip) {
      const k = logchip.dataset.logchip;
      if (['all', 'journal', 'assessment', 'goal'].includes(k)) {
        ctx.state.manageLogFilter = k;
        ctx.save();
        rerenderKeep();
      }
      return;
    }
    /* v175 — 관리 상단 세그먼트(일정 | 기록) · 일정 카드의 일정 변경/예약 취소 */
    const segBtn = e.target.closest('[data-mseg]');
    if (segBtn) {
      const v = segBtn.dataset.mseg === 'logs' ? 'logs' : 'schedule';
      if (manageTabOf(ctx) !== v) {
        ctx.state.manageTab = v; clearRecordsDeepHash(); ctx.save(); ctx.rerender();
        const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = 0;
      }
      return;
    }
    /* v177 — 관리 > 일정 월간 달력: 이전/다음 달 · 오늘 · 날짜 선택(다시 누르면 해제) · 전체 보기 */
    const mcalEl = e.target.closest('[data-mcal-ns="manage"]');
    if (mcalEl) {
      const today = store.isoToday();
      const curYm = mcalYmOf(ctx.state.manageCal) || today.slice(0, 7);
      if (mcalEl.hasAttribute('data-mcal-nav')) {
        const ny = mcalShiftYm(curYm, Number(mcalEl.getAttribute('data-mcal-nav')) || 0);
        ctx.state.manageCal = ny;
        ctx.state.manageCalDate = ny === today.slice(0, 7) ? today : '';
        ctx.save(); rerenderKeep(); return;
      }
      if (mcalEl.hasAttribute('data-mcal-today')) {
        ctx.state.manageCal = today.slice(0, 7);
        ctx.state.manageCalDate = today;
        ctx.save(); rerenderKeep(); return;
      }
      const day = mcalEl.getAttribute('data-mcal-day');
      if (day) {
        ctx.state.manageCal = day.slice(0, 7);
        ctx.state.manageCalDate = ctx.state.manageCalDate === day ? '' : day;
        ctx.save(); rerenderKeep(); return;
      }
    }
    const mcalAll = e.target.closest('[data-mcal-all]');
    if (mcalAll) { ctx.state.manageCalDate = ''; ctx.save(); rerenderKeep(); return; }
    const mchg = e.target.closest('[data-mchg]');
    if (mchg) { ctx.sheets.openManage(ctx, mchg.getAttribute('data-mchg')); return; }
    const mcan = e.target.closest('[data-mcan]');
    if (mcan) { ctx.sheets.openManage(ctx, mcan.getAttribute('data-mcan'), { cancel: true }); return; }
    /* v170 — 몸 상태 기록 조작 (날짜 칩 · 이전/다음 날 · 불편감 · 움직임 범위) */
    const dchip = e.target.closest('[data-sl-date]');
    if (dchip) { ctx.state.recDate = dchip.dataset.slDate; ctx.save(); rerenderKeep(); return; }
    const disc = e.target.closest('[data-disc]');
    if (disc) {
      const cur = recDateOf(ctx);
      const memoEl = document.getElementById('slMemo');
      writeLog(cur, { discomfort: Number(disc.dataset.disc), ...(memoEl ? { memo: String(memoEl.value || '').trim().slice(0, 200) } : {}) });
      return;
    }
    const mot = e.target.closest('[data-motion]');
    if (mot) {
      const cur = recDateOf(ctx);
      const memoEl = document.getElementById('slMemo');
      writeLog(cur, { motion: mot.dataset.motion, ...(memoEl ? { memo: String(memoEl.value || '').trim().slice(0, 200) } : {}) });
      return;
    }
    const pain = e.target.closest('[data-today-pain]');
    if (pain) {
      const today = store.isoToday();
      const tools = ctx.state.tools;
      tools.todayPain = Object.assign({ date: today, pain: null, memo: '' }, tools.todayPain && tools.todayPain.date === today ? tools.todayPain : {}, { pain: Number(pain.dataset.todayPain) });
      ctx.save();
      rerenderKeep();
      return;
    }
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'sl-prev') {
      ctx.state.recDate = shiftIso(recDateOf(ctx), -1);
      ctx.save();
      rerenderKeep();
      return;
    }
    if (a === 'sl-next') {
      const today = store.isoToday();
      const next = shiftIso(recDateOf(ctx), 1);
      if (next <= today) { ctx.state.recDate = next; ctx.save(); rerenderKeep(); }
      return;
    }
    if (a === 'sl-save') {
      const cur = recDateOf(ctx);
      const logs = ctx.state.selfLogs || (ctx.state.selfLogs = {});
      const log = Object.assign({ discomfort: null, motion: '', memo: '' }, logs[cur] || {});
      log.memo = String((document.getElementById('slMemo') || {}).value || '').trim().slice(0, 200);
      if (!selfLogHas(log)) { ctx.toast('불편감이나 움직임 범위를 먼저 골라 주세요'); return; }
      log.at = new Date().toISOString();
      logs[cur] = log;
      syncSelfLogHistory(ctx, cur, log);
      ctx.state.recDate = cur;
      ctx.save();
      ctx.toast(cur === store.isoToday() ? '오늘 몸 상태 기록을 저장했어요' : `${Number(cur.slice(5, 7))}.${Number(cur.slice(8, 10))} 몸 상태 기록을 저장했어요`);
      rerenderKeep();
      return;
    }
    if (a === 'share') ctx.sheets.openReport(ctx);
    else if (a === 'notify') ctx.sheets.openSupplyNotify(ctx, { source: 'supply-notice', field: '전체 분야', region: '일산동구·파주' });
    else if (a === 'consult') ctx.go('consult');
    else if (a === 'book') {
      ctx.bookOrConsult('eval');
    } else if (a === 'find') ctx.go('find');
    else if (a === 'kakaolink') ctx.openAuth({ intent: 'login', mode: 'phone', purpose: 'link' });
    else if (a === 'chat') {
      if (ctx.chatOpen()) ctx.go('chat');
      else ctx.sheets.openLockedChat(ctx);
    } else if (a === 'report') ctx.sheets.openReport(ctx);
    else if (a === 'fall') ctx.sheets.openFallCheck(ctx);
    else if (a === 'chair') ctx.sheets.openChairCheck(ctx);
    else if (a === 'recrefresh') {
      if (!sessionToken()) { ctx.openAuth({ intent: 'login' }); return; }
      loadRecords(ctx, true).then((r) => {
        if (r && !r.ok && (r.error === 'auth_required' || r.error === 'auth_failed')) {
          /* v173 — 서버 토큰(30분) 만료 401이면 재인증 후 같은 새로고침을 이어간다 */
          ctx.openAuth({ intent: 'login', mode: 'phone', phone: sessionPhone(), purpose: 'reauth', onVerified: () => { try { b.click(); } catch (_) {} } });
          ctx.toast('본인확인이 만료됐어요. 문자 인증 한 번만 다시 해 주세요');
          return;
        }
        ctx.toast(r && r.ok && !r.loading ? (r.records && r.records.length ? '선생님 기록을 새로 불러왔어요' : '새로 올라온 기록이 없어요') : (r && r.loading ? '기록을 불러오는 중이에요' : '기록을 불러오지 못했어요. 인터넷 연결을 확인해 주세요'));
        rerenderKeep();
      });
    } else if (a === 'today') {
      const t = document.getElementById('todayBox'); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } else if (a === 'today-save') {
      const today = store.isoToday();
      const tools = ctx.state.tools;
      const cur = Object.assign({ date: today, pain: null, memo: '' }, tools.todayPain && tools.todayPain.date === today ? tools.todayPain : {});
      cur.memo = String((document.getElementById('todayMemo') || {}).value || '').trim().slice(0, 200);
      tools.todayPain = cur;
      /* v168 · 오늘의 컨디션(1~5)을 최근 컨디션 기록에도 남긴다 — 보호자 리포트·공유 리포트에 실제 값으로 반영 */
      if (cur.pain != null) {
        const hist = (tools.history || (tools.history = [])).filter((h) => !(h && h.kind === 'condition' && String(h.at || '').slice(0, 10) === today));
        hist.unshift({ kind: 'condition', label: '오늘의 통증', value: `NRS ${cur.pain}/10`, memo: cur.memo || '', at: new Date().toISOString() });
        tools.history = hist.slice(0, 20);
      }
      ctx.save();
      ctx.toast('오늘의 집 운동·통증 기록을 이 기기에 저장했어요');
    } else if (a === 'checkin') {
      const bk = (ctx.state.bookings || []).find((x) => x && x.id === ctx.state.reservation.id && (x.status === 'confirmed' || x.status === 'completed'));
      if (!bk) { ctx.toast('확정된 예약이 있을 때 도착 체크인을 할 수 있어요'); return; }
      ctx.state.visitTrack = [{ type: 'checkin', at: new Date().toISOString(), bookingId: bk.id }, ...(ctx.state.visitTrack || [])].slice(0, 20);
      ctx.save();
      ctx.toast('도착 체크인을 기록했어요 (이 기기에 저장)');
      rerenderKeep();
    } else if (a === 'login') ctx.openAuth({ intent: 'login' });
    else if (a === 'msync') ctx.syncMine(true);
  });
}
