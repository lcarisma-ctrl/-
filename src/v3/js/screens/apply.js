// 똑똑쌤 v242 — 선생님 지원을 본 앱(390px) 안으로 (뮤즈 20시 지시 P0-2)
//   · 예전: 홈·마이·찾기·게이트에서 시트 → ops.html#screen=partner (넓은 화면) 로 튐 · 보험 안내 2회 · CTA 잘림
//   · 지금: 같은 앱 프레임 안에서 [확정 조건 → 지원서 폼 → 제출] 2단계. 프레임·헤더·색은 본 앱과 동일.
//     지원 첫 화면에 확정 조건 먼저: 회당 70,000원 고정 · 가능한 요일·시간·지역 본인 선택 · 고양 전체 모집
//     보험 안내("활동 시작 전 회사 일괄 가입 예정")는 첫 화면에 딱 1회만.
// v246 — 뮤즈 v245 실검증 반영:
//   · 가능 요일 월~일 7일(일요일 추가)
//   · 주요 분야 선택지 = 찾기 화면 분야 탭과 같은 단일 소스(FIELD_OPTIONS ← CONDS)
//   · 390px 모바일용 소개 블록(함께하면 좋은 점 · 진행 절차) 추가 — 확정 조건·보험 안내는 그대로
// v257 — 임상 경력 구간 칩 → 경력 연수 숫자 입력(careerYears 1~70)으로 교체.
//   · 서버 relay v2.17 이 careerYears(1~70 정수)만 저장·공개하고, 승인 선생님 상세는 careerYears 를 우선 표기한다.
//   · payload 에 careerYears(숫자) 와 career('7년' 문구)를 함께 보낸다(구버전 표시 호환).
import { icon } from '../icons.js';
import { POLICY, won, escHtml, FREE_EVAL_SENTENCE, FIELD_OPTIONS } from '../data.js';
import { api } from '../core/api.js';
import { digits } from '../core/auth.js';

export const title = '선생님 지원 — 똑똑쌤';

const LICENSE_OPTS = ['물리치료사', '작업치료사'];
/* v257 — 경력 연수(숫자 1~70). 서버 relay v2.17 검증 범위와 같은 값. */
const CAREER_MIN = 1;
const CAREER_MAX = 70;
const careerYearsNum = (v) => {
  const t = String(v == null ? '' : v).trim();
  if (!/^\d{1,2}$/.test(t)) return null;
  const n = Number(t);
  return (n >= CAREER_MIN && n <= CAREER_MAX) ? n : null;
};
/* v246 — 찾기 화면의 분야 탭(CONDS)과 같은 단일 소스. value=CONDS.id · 표시=찾기와 같은 라벨 */
const FIELD_OPTS = FIELD_OPTIONS;
const AREA_OPTS = ['고양 덕양구', '고양 일산동구', '고양 일산서구', '파주'];
/* v246 — 일요일 추가(월~일 7일 전부 선택 가능) */
const DAY_OPTS = ['월', '화', '수', '목', '금', '토', '일'];
const TIME_OPTS = ['오전', '오후', '저녁'];

const freshApply = () => ({
  step: 'intro',
  name: '', phone: '', license: '', licenseNo: '', careerYears: '',
  fields: [], districts: [], days: [], times: [],
  intro: '', agree: false,
  busy: false, error: '', appId: '',
});

export function ensureApply(ctx) {
  const s = ctx.state;
  if (!s.apply || typeof s.apply !== 'object') s.apply = freshApply();
  const a = s.apply;
  ['fields', 'districts', 'days', 'times'].forEach((k) => { if (!Array.isArray(a[k])) a[k] = []; });
  /* v257 — 예전 저장값(구간 칩 years)은 쓰지 않는다. careerYears 문자열만 유지. */
  if (typeof a.careerYears !== 'string') a.careerYears = '';
  return a;
}

const phoneOk = (v) => /^01[0-9]\d{8,9}$/.test(digits(v));
const formOk = (a) => String(a.name || '').trim().length >= 2 && phoneOk(a.phone) && !!a.license &&
  String(a.licenseNo || '').trim().length >= 4 && careerYearsNum(a.careerYears) !== null && a.fields.length > 0 && a.districts.length > 0 &&
  a.days.length > 0 && a.agree === true;

function chipGroup(kind, opts, selected, optsArg) {
  const sel = selected || [];
  return `<div class="chips apply-chips" role="group" ${optsArg && optsArg.aria ? `aria-label="${escHtml(optsArg.aria)}"` : ''} data-apply-group="${kind}">`
    + opts.map((o) => {
      /* v246 — 선택지가 문자열이거나 {id,label}(분야 = 찾기와 같은 단일 소스) 둘 다 받는다 */
      const val = (o && typeof o === 'object') ? o.id : o;
      const label = (o && typeof o === 'object') ? o.label : o;
      return `<button class="chip" type="button" data-ap-chip="${kind}" data-ap-val="${escHtml(val)}" aria-pressed="${sel.includes(val)}">${escHtml(label)}</button>`;
    }).join('')
    + '</div>';
}

function introHtml(ctx) {
  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="applyBack" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <h1 class="ttl">선생님 지원</h1>
  </div>
  <div class="pad apply-pad" id="applyIntro242">
    <p class="eyebrow">선생님 모집</p>
    <h2 class="apply-h2">똑똑쌤에서 함께할<br>선생님을 찾아요</h2>
    <p class="apply-lead">면허·경력 확인을 마친 물리치료사·작업치료사 선생님만 활동해요.</p>

    <section class="sec" aria-label="확정 조건">
      <div class="sec-head"><h3>확정 조건</h3></div>
      <div class="card apply-cond" id="applyCond242">
        <div class="row"><span class="k">회당 지급</span><span class="v"><b>회당 ${won(POLICY.teacherPayout)}원 고정</b></span></div>
        <div class="row"><span class="k">일정·지역</span><span class="v"><b>가능한 요일·시간·지역 본인 선택</b></span></div>
        <div class="row"><span class="k">모집 지역</span><span class="v"><b>고양 전체 모집</b><small>덕양구·일산동구·일산서구 · 파주</small></span></div>
      </div>
    </section>

    <p class="apply-insure" id="applyInsure242">${icon('shield', { size: 17, stroke: 2 })}<span>배상책임보험은 활동 시작 전 회사 일괄 가입 예정이에요. 선생님 개인 가입은 필요 없어요.</span></p>

    <!-- v246 — 모바일 소개 블록 ① 함께하면 좋은 점(확정 사실만) -->
    <section class="sec" aria-label="함께하면 좋은 점">
      <div class="sec-head"><h3>함께하면 좋은 점</h3></div>
      <div class="card apply-ben246" id="applyBenefit246">
        <div class="ab-row246"><span class="ic" aria-hidden="true">${icon('cal-check', { size: 18, stroke: 2 })}</span><span class="tx"><b>정산은 회차 완료 D+3 확정 · 월 2회 지급</b><small>매월 15일·말일에 지급돼요</small></span></div>
        <div class="ab-row246"><span class="ic" aria-hidden="true">${icon('users', { size: 18, stroke: 2 })}</span><span class="tx"><b>고객 매칭·예약·결제는 똑똑쌤이 맡아요</b><small>선생님은 방문 운동에 집중하면 돼요</small></span></div>
        <div class="ab-row246"><span class="ic" aria-hidden="true">${icon('ticket', { size: 18, stroke: 2 })}</span><span class="tx"><b>수수료는 회당 20,000원, 그 외 비용 없어요</b><small>고객 결제 90,000원 중 70,000원을 지급해요</small></span></div>
      </div>
    </section>

    <!-- v246 — 모바일 소개 블록 ② 진행 절차 3단계 -->
    <section class="sec" aria-label="진행 절차">
      <div class="sec-head"><h3>진행 절차</h3></div>
      <ol class="apply-steps246" id="applySteps246">
        <li><span class="n" aria-hidden="true">1</span><span class="tx"><b>지원서 작성</b><small>이름·면허·가능한 요일과 지역을 남겨요</small></span></li>
        <li><span class="n" aria-hidden="true">2</span><span class="tx"><b>면허·경력 확인</b><small>영업일 기준 2~3일 안에 결과를 알려드려요</small></span></li>
        <li><span class="n" aria-hidden="true">3</span><span class="tx"><b>합류</b><small>확인되면 찾기 화면에 프로필이 공개돼요</small></span></li>
      </ol>
    </section>
  </div>`;
}

function formHtml(ctx) {
  const a = ensureApply(ctx);
  const ok = formOk(a);
  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="applyBack" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <h1 class="ttl">지원서 작성</h1>
  </div>
  <div class="pad apply-pad" id="applyForm242">
    <section class="sec" style="margin-top:4px">
      <div class="sec-head"><div><h3>기본 정보</h3><p>본인 확인에 사용할 정보를 입력해 주세요</p></div></div>
      <div class="field" id="fApName"><label for="apName">이름 <span class="req" aria-hidden="true">*</span></label>
        <input id="apName" type="text" maxlength="20" autocomplete="name" placeholder="예) 홍길동" value="${escHtml(a.name)}"></div>
      <div class="field" id="fApPhone"><label for="apPhone">휴대폰 번호 <span class="req" aria-hidden="true">*</span></label>
        <input id="apPhone" type="tel" inputmode="numeric" maxlength="13" autocomplete="tel" placeholder="010-0000-0000" value="${escHtml(a.phone)}"></div>
    </section>

    <section class="sec">
      <div class="sec-head"><div><h3>면허·경력</h3><p>국가면허 정보와 임상 경력</p></div></div>
      <div class="field"><label>직종·면허 <span class="req" aria-hidden="true">*</span></label>
        ${chipGroup('license', LICENSE_OPTS, a.license ? [a.license] : [])}</div>
      <div class="field" id="fApLicenseNo"><label for="apLicenseNo">면허번호 <span class="req" aria-hidden="true">*</span></label>
        <input id="apLicenseNo" type="text" maxlength="20" autocomplete="off" placeholder="예) 11-2019-004821" value="${escHtml(a.licenseNo)}"></div>
      <div class="field${(String(a.careerYears || '').length > 0 && careerYearsNum(a.careerYears) === null) ? ' invalid' : ''}" id="fApCareerYears"><label for="apCareerYears">경력 연수 <span class="req" aria-hidden="true">*</span> <small>숫자 · 1~70</small></label>
        <div class="ap-years257"><input id="apCareerYears" type="text" inputmode="numeric" maxlength="2" autocomplete="off" placeholder="예) 7" value="${escHtml(a.careerYears)}" aria-describedby="apCareerHint257"><span class="ap-years-unit257" aria-hidden="true">년</span></div>
        <p class="ap-years-hint257" id="apCareerHint257">선생님 임상 경력 연수를 숫자로 입력해 주세요.</p>
        <p class="err" id="apCareerErr257">1~70 사이 숫자로 입력해 주세요</p></div>
      <div class="field"><label>주요 분야 <span class="req" aria-hidden="true">*</span> <small>복수 선택</small></label>
        ${chipGroup('fields', FIELD_OPTS, a.fields)}</div>
    </section>

    <section class="sec">
      <div class="sec-head"><div><h3>활동 조건</h3><p>가능한 지역·요일·시간을 직접 골라 주세요</p></div></div>
      <div class="field"><label>활동 가능 지역 <span class="req" aria-hidden="true">*</span> <small>복수 선택</small></label>
        ${chipGroup('districts', AREA_OPTS, a.districts)}</div>
      <div class="field"><label>가능 요일 <span class="req" aria-hidden="true">*</span> <small>복수 선택</small></label>
        ${chipGroup('days', DAY_OPTS, a.days)}</div>
      <div class="field"><label>가능 시간대 <small>선택 · 복수</small></label>
        ${chipGroup('times', TIME_OPTS, a.times)}</div>
      <div class="field"><label for="apIntro">한 줄 소개 <small>선택 · 40자</small></label>
        <input id="apIntro" type="text" maxlength="40" placeholder="예) 수술 후 첫 3개월을 함께 걷는 물리치료사" value="${escHtml(a.intro)}"></div>
    </section>

    <section class="sec">
      <button class="agree" type="button" id="apAgree" aria-pressed="${a.agree ? 'true' : 'false'}">
        <span class="check">${icon('check', { size: 13, stroke: 3 })}</span>
        <span><span class="req" aria-hidden="true">*</span> 선생님 이용약관·개인정보 수집·이용(자격 심사)에 동의해요
          <small>이름·연락처·면허 정보는 자격 심사와 활동 안내에만 사용해요</small></span>
      </button>
      <p class="notice apply-note242">면허증 사본 등 제출 서류는 접수 후 안내드리는 방법으로 받아요.</p>
      <p class="apply-err" id="applyErr242" role="alert"${a.error ? '' : ' hidden'}>${escHtml(a.error || '')}</p>
    </section>
  </div>`;
}

function doneHtml(ctx) {
  const a = ensureApply(ctx);
  return `
  <div class="topbar">
    <h1 class="ttl">선생님 지원</h1>
  </div>
  <div class="pad apply-pad" id="applyDone242">
    <section class="card apply-done">
      <span class="apply-done-ic" aria-hidden="true">${icon('check-lg', { size: 28, stroke: 2.6 })}</span>
      <h3>지원서를 접수했어요</h3>
      <p>영업일 기준 2~3일 안에 결과를 알려드려요.${a.appId ? `<br>접수번호 ${escHtml(a.appId)}` : ''}</p>
      <button class="btn" type="button" data-act="applyHome">홈으로 돌아가기</button>
    </section>
  </div>`;
}

export function html(ctx) {
  const a = ensureApply(ctx);
  if (a.step === 'form') return formHtml(ctx);
  if (a.step === 'done') return doneHtml(ctx);
  return introHtml(ctx);
}

export function mount(el, ctx) {
  const a = ensureApply(ctx);
  const syncSubmit = () => {
    const btn = document.getElementById('applySubmit242');
    if (!btn) return;
    const ok = formOk(a) && !a.busy;
    btn.disabled = !ok;
    btn.setAttribute('aria-disabled', ok ? 'false' : 'true');
    const hint = document.getElementById('applyHint242');
    if (hint) hint.hidden = ok || a.busy;
  };
  const paintBar = () => {
    if (a.step === 'intro') {
      ctx.setFixed(`<div class="cta-bar apply-bar242"><button class="btn" type="button" id="applyStart242" data-act="applyStart">지원서 작성하기</button></div>`);
    } else if (a.step === 'form') {
      ctx.setFixed(`<div class="cta-bar apply-bar242"><p class="apply-hint242" id="applyHint242"${formOk(a) ? ' hidden' : ''}>필수 항목을 모두 채우면 제출할 수 있어요</p><button class="btn" type="button" id="applySubmit242" data-act="applySubmit" ${formOk(a) && !a.busy ? '' : 'disabled aria-disabled="true"'}>${a.busy ? '접수 중…' : '지원서 제출하기'}</button></div>`);
    } else {
      ctx.setFixed('');
    }
  };
  paintBar();

  const goForm = () => {
    a.step = 'form'; a.error = ''; ctx.save(); ctx.rerender();
    try { const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = 0; } catch (_) {}
  };
  const submitForm = () => {
    if (a.busy) return;
    if (!formOk(a)) {
      a.error = '필수 항목을 모두 채워 주세요.';
      ctx.save(); ctx.rerender();
      return;
    }
    a.busy = true; a.error = '';
    ctx.rerender();
    const cy = careerYearsNum(a.careerYears);
    const payload = {
      name: a.name.trim().slice(0, 20), phone: digits(a.phone),
      region: a.districts.join('·'), field: a.fields.join(', '), fields: a.fields.slice(),
      career: cy === null ? '' : `${cy}년`, careerYears: cy,
      wishTime: a.days.join('·'), license: a.license, licenseNo: a.licenseNo.trim().slice(0, 20),
      licenseYear: '', docs: [], districts: a.districts.slice(), days: a.days.slice(), times: a.times.slice(),
      intro: a.intro.trim().slice(0, 40), transport: '',
      note: [`앱 지원 · 회당 ${won(POLICY.teacherPayout)}원 고정 확인`, a.times.length ? `시간대 ${a.times.join('·')}` : '', '서류는 접수 후 제출 안내'].filter(Boolean).join(' · '),
      source: 'app-apply',
    };
    api.intakeTeacher(payload).then((d) => {
      a.busy = false; a.step = 'done'; a.appId = (d && d.id) || '';
      ctx.save(); ctx.rerender();
      try { const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = 0; } catch (_) {}
    }).catch(() => {
      a.busy = false; a.error = '지금은 접수가 되지 않았어요. 잠시 뒤 다시 제출해 주세요.';
      ctx.save(); ctx.rerender();
    });
  };
  /* 고정 CTA 바(#fixed)는 화면 호스트 밖이라 버튼에 직접 연결한다 */
  const startBtn = document.getElementById('applyStart242');
  if (startBtn) startBtn.addEventListener('click', goForm);
  const submitBtn = document.getElementById('applySubmit242');
  if (submitBtn) submitBtn.addEventListener('click', submitForm);

  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (b) {
      const act = b.dataset.act;
      if (act === 'applyBack') {
        if (a.step === 'form') { a.step = 'intro'; a.error = ''; ctx.save(); ctx.rerender(); }
        else ctx.back('home');
        return;
      }
      if (act === 'applyStart') { goForm(); return; }
      if (act === 'applyHome') { a.step = 'intro'; ctx.save(); ctx.go('home'); return; }
      if (act === 'applySubmit') { submitForm(); return; }
      return;
    }
    const chip = e.target.closest('[data-ap-chip]');
    if (chip) {
      const kind = chip.dataset.apChip; const val = chip.dataset.apVal;
      if (kind === 'license') {
        if (a[kind] === val) a[kind] = ''; else a[kind] = val;
      } else {
        const arr = Array.isArray(a[kind]) ? a[kind] : (a[kind] = []);
        const i = arr.indexOf(val);
        if (i >= 0) arr.splice(i, 1); else arr.push(val);
      }
      a.error = '';
      ctx.save(); ctx.rerender();
    }
  });

  el.addEventListener('input', (e) => {
    const t = e.target;
    if (!t || !t.id) return;
    if (t.id === 'apName') a.name = t.value;
    else if (t.id === 'apPhone') {
      const d = digits(t.value).slice(0, 11);
      a.phone = d.length > 7 ? `${d.slice(0, 3)}-${d.slice(3, 7)}-${d.slice(7)}` : (d.length > 3 ? `${d.slice(0, 3)}-${d.slice(3)}` : d);
      t.value = a.phone;
    } else if (t.id === 'apLicenseNo') a.licenseNo = t.value;
    else if (t.id === 'apCareerYears') {
      const d = digits(t.value).slice(0, 2);
      a.careerYears = d;
      if (t.value !== d) t.value = d;
      /* v257 — 1~70 밖 숫자(0, 71~99)는 입력 중에 바로 표시한다 */
      const fld = document.getElementById('fApCareerYears');
      const bad = d.length > 0 && careerYearsNum(d) === null;
      if (fld) fld.classList.toggle('invalid', bad);
      if (bad) a.error = '';
    } else if (t.id === 'apIntro') a.intro = t.value;
    ctx.save();
    syncSubmit();
  });

  el.addEventListener('click', (e) => {
    const ag = e.target.closest('#apAgree');
    if (!ag) return;
    a.agree = !a.agree;
    ag.setAttribute('aria-pressed', String(a.agree));
    ctx.save();
    syncSubmit();
  });
}
