// 똑똑쌤 v3 (환자 앱) — 정책·표시 데이터 (금액·정책은 대표 확정값 그대로)
/* v214 — 정책 상수 단일화: 환자 앱에서 쓰는 확정 숫자·기간을 POLICY 한 곳에서만 참조한다.
   대표 확정값은 그대로(90,000원 · 900,000원+45,000P · 40분 무료평가 · 24시간 환불 · 30%/12개월 포인트 · 고객 지역 4곳).
   내부 수수료·선생님 수당은 고객 화면에 표시하지 않는다(선생님·관리자 앱 전용). */
export const POLICY = {
  price: 90000,
  pack10: 900000,
  reward: 45000,
  rewardPct: 5,
  pointUsePct: 30,
  pointMonths: 12,
  pointSettleDays: 7,
  evalMin: 40,
  evalValidDays: 30,
  sessionMin: 60,
  passDays: 90,
  refundHours: 24,
  platformFee: 20000,
  teacherPayout: 70000,
  /* v217 — 단체 배상책임보험 실제 계약·적용일 확정 전까지 false.
     보험 계약(적용 개시)이 확인되기 전에는 승인 선생님이 있어도 '보험 가입 완료'·예약·결제를 열지 않는다. */
  insuranceActive: false,
};
export const BRAND = {
  name: '똑똑쌤',
  kakaoId: '_RiTxmX',
  kakaoUrl: 'https://pf.kakao.com/_RiTxmX',
  price: POLICY.price,
  pack10: POLICY.pack10,
  reward: POLICY.reward,
  evalMin: POLICY.evalMin,
  sessionMin: POLICY.sessionMin,
  refund: '방문 24시간 전까지 100% 환불',
  customerRegions: '고양시 일산동구 · 파주시',
  teacherRegions: '고양 전체(덕양·일산서구 포함) · 파주',
  insurance: '회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다',
  disclaimer: '안내되는 영역은 의학적 진단이나 치료가 아닌 1:1 방문 재활 운동·일상 기능 관리입니다.',
  biz: {
    name: '똑똑쌤',
    ceo: '임현수',
    regNo: '225-05-54959',
    mailOrder: '제2026-경기파주-4962호',
    addr: '경기도 파주시 와석순환로515번길 10',
    email: 'lcarisma@naver.com',
  },
};

export const won = (n) => n.toLocaleString('ko-KR');

/* v215 — 공용 HTML 이스케이프(텍스트·속성 공용). 따옴표까지 막아 저장형 XSS sink 를 한 곳으로 모은다. */
export function escHtml(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\"/g, '&quot;').replace(/'/g, '&#39;'); }
export const escA = escHtml;

/* v184 — 취소·환불 한 줄 기준(상세·약관·FAQ·정책 시트에서 같은 문장만 쓴다) */
export const REFUND_FULL = '방문 24시간 전까지 100% 환불 · 24시간 이내 취소·노쇼는 이용권 1회가 차감돼요.';

/* 예약 상태값 — 환자 앱 · 선생님 앱 · 관리자 앱이 그대로 공유하는 기준값
   none      : 무료 평가 신청 전 (기본) — 선생님 채팅 잠김, 카카오·전화 문의만
   requested : 예약 요청 보냄 · 선생님 확인 대기 — 선생님 채팅 잠김 유지
   confirmed : 예약 확정 — 선생님 1:1 채팅 열림 */
export const RESERVATION_STATUS = {
  none: { id: 'none', label: '무료 평가 신청 전', chatOpen: false },
  requested: { id: 'requested', label: '예약 요청 · 선생님 확인 대기', chatOpen: false },
  confirmed: { id: 'confirmed', label: '예약 확정', chatOpen: true },
  completed: { id: 'completed', label: '방문 완료', chatOpen: true },
  canceled: { id: 'canceled', label: '취소됨', chatOpen: false },
  noshow: { id: 'noshow', label: '노쇼', chatOpen: false },
};
export const reservationStatusOf = (id) => RESERVATION_STATUS[id] || RESERVATION_STATUS.none;

// 홈 히어로 아래 3칸 신뢰 바 — v209: 상태 연동(심사 완료·보험 계약 전에는 미래형, 승인 완료 선생님이 생기면 완료형)
// (trustItems()는 hasBookablePartner 정의 아래에 있다)

// 홈 "어떤 재활이 필요하세요?" — 상태별 진입 6종 (v3)
// v170 · 몸 상태 기록 — 움직임 범위 3단 (진단·처방 표현 없이 일상 느낌만)
export const SELF_MOTION = [
  { id: 'limited', label: '제한됨' },
  { id: 'normal', label: '보통' },
  { id: 'easy', label: '편안함' },
];
export const SELF_MOTION_LABEL = { limited: '제한됨', normal: '보통', easy: '편안함' };

// 분야(상태) 키 정규화 — 저장된 값이 화면 라벨('수술 후 재활')이어도 CONDS id('근골격계·수술 후')로 맞춘다
export const CONDS = [
  { id: '뇌졸중·신경계', label: '뇌졸중·신경계', icon: 'brain', sub: '편측 회복' },
  { id: '근골격계·수술 후', label: '수술 후 재활', icon: 'bone', sub: '무릎·어깨' },
  { id: '노인·보행 재활', label: '보행·낙상 예방', icon: 'walk', sub: '걷기·균형' },
  { id: '작업치료·일상생활', label: '일상생활 동작', icon: 'hand', sub: '손·팔 기능' },
  { id: '언어·연하치료', label: '언어·연하', icon: 'speech', sub: '말·삼킴' },
  { id: '소아 재활', label: '소아 재활', icon: 'baby', sub: '성장·발달' },
];
/* v191 — 찾기 '근골격계·정형외과' 묶음 칩: 전문 분야 '근골격계·수술 후' 선생님을 1순위로 모은다 */
export const ORTHO_COND = '근골격계·정형외과';
/* v246 — 선생님 지원 폼의 '주요 분야' 선택지 = 찾기 화면의 분야 탭(CONDS)과 같은 단일 소스.
   value 는 CONDS.id(저장·매칭 기준값), label 은 찾기 탭에 보이는 라벨 그대로다. */
export const FIELD_OPTIONS = CONDS.map((c) => ({ id: c.id, label: c.label }));
export const isOrthoPartner = (p) => !!p && (p.field === '근골격계·수술 후' || p.fieldLabel === '근골격계·수술 후');
export const normalizeCond = (v) => {
  const s = String(v == null ? '' : v).trim();
  if (!s || s === '전체' || s === '전체 분야') return '전체';
  if (s === ORTHO_COND) return ORTHO_COND;
  if (CONDS.some((c) => c.id === s)) return s;
  const byLabel = CONDS.find((c) => c.label === s);
  if (byLabel) return byLabel.id;
  return s;
};

// 지역 — 고객 매칭은 일산동구·파주, 덕양·일산서구는 오픈 준비 중
export const REGIONS = [
  { id: 'all', label: '전체 지역', short: '전체', pill: '전체 지역', status: 'open' },
  { id: 'ilsandong', label: '일산동구', sub: '바로 예약', short: '일산동구', pill: '일산동구 바로 예약', status: 'open' },
  { id: 'paju', label: '파주', sub: '바로 예약', short: '파주', pill: '파주 바로 예약', status: 'open' },
  { id: 'deogyang', label: '덕양구', sub: '알림 신청', short: '덕양구', pill: '덕양구 알림 신청', status: 'soon' },
  { id: 'ilsanseo', label: '일산서구', sub: '알림 신청', short: '일산서구', pill: '일산서구 알림 신청', status: 'soon' },
];

// 파트너 슬롯 — 실제 선생님 프로필이 아니라 동일 톤 심사 후 공개될 자리입니다(실명·후기 지어내지 않음).
/* v225 — 시드 4개(A~D)는 실제 선생님이 아니라 형식만 보여 주는 '예시'다(example:true).
   S0(지원·승인 0명)에서만 목록에 남고, 승인 선생님이 1명이라도 생기면(S1+) 목록에서 사라진다.
   카운트·정렬·예약 가능 판정은 승인 선생님(approved:true && example!==true)만 센다. */
export const PARTNERS = [
  {
    id: 'A', name: '물리치료사 선생님', shortName: '물리치료사 선생님',
    example: true,
    license: '물리치료사',
    field: '뇌졸중·신경계', fieldLabel: '뇌졸중·신경계',
    areas: ['일산동구', '파주'], days: [1, 3, 5],
    tags: ['보행 훈련', '균형'],
    /* v176 — 추천 검색어(무릎·어깨 등)가 0건이 되지 않도록 분야·증상 키워드를 함께 검색한다 */
    keywords: ['뇌졸중', '신경계', '편마비', '마비', '보행', '균형', '낙상', '일상동작'],
    status: '예시',
    tone: 'blue',
    gender: '여성', career: '10년 이상', times: ['오전', '오후'],
  },
  {
    id: 'B', name: '물리치료사 선생님', shortName: '물리치료사 선생님',
    example: true,
    license: '물리치료사',
    field: '근골격계·수술 후', fieldLabel: '근골격계·수술 후',
    areas: ['일산동구'], days: [2, 4, 6],
    tags: ['관절 가동', '보행 보조', '통증 관리'],
    /* v184 — '수술 후 재활'·'무릎수술'·'전방십자인대' 같은 실제 검색어가 0건이 되지 않게 분야·증상 낱말을 보강 */
    /* v191 — 정형외과 검색 동의어 사전(SEARCH_SYNONYMS)이 잇는 '신체 부위·분야' 앵커 */
    keywords: ['무릎', '어깨', '허리', '목', '척추', '발목', '발', '손목', '팔', '고관절', '골절', '관절', '수술', '정형', '통증', '근력', '보행', '자세', '무릎수술', '수술후재활', '전방십자인대', '십자인대', '반월상연골', '인공관절'],
    status: '예시',
    tone: 'cream',
    gender: '남성', career: '5–9년', times: ['오후', '저녁'],
  },
  {
    id: 'C', name: '물리치료사 선생님', shortName: '물리치료사 선생님',
    example: true,
    license: '물리치료사',
    field: '노인·보행 재활', fieldLabel: '노인·보행 재활',
    areas: ['파주'], days: [1, 2, 4],
    tags: ['낙상 예방', '하지 근력', '자세 교정'],
    keywords: ['노인', '어르신', '보행', '낙상', '근력', '자세', '무릎', '관절', '하지'],
    status: '예시',
    tone: 'mint',
    gender: '여성', career: '10년 이상', times: ['오전', '오후'],
  },
  {
    id: 'D', name: '작업치료사 선생님', shortName: '작업치료사 선생님',
    example: true,
    license: '작업치료사',
    field: '작업치료·일상생활', fieldLabel: '작업치료·일상생활',
    areas: ['일산동구', '파주'], days: [1, 3, 6],
    tags: ['일상 동작', '상지 기능', '인지 운동'],
    keywords: ['작업치료', '일상생활', '일상동작', '상지', '어깨', '손', '팔', '인지', '운동'],
    status: '예시',
    tone: 'blue',
    gender: '남성', career: '5–9년', times: ['오후'],
  },
];

/* ==========================================================================
   v210 — 승인된 파트너 동적 연동 계층
   ─ 서버(POST /api/intake/teacher → 운영자 승인 /api/intake/status approved)가 승인한 선생님을
     GET /api/teachers/approved 에서 읽어 고객 앱 목록(PARTNERS) 앞에 반영한다.
   ─ 응답이 비었거나 실패하면 기존 PARTNERS 시드(프로필 심사 중)를 그대로 둔다(충돌 없음).
   ─ 승인 파트너 id 는 'live-' 접두사로 시드 id(A~D)와 겹치지 않는다.
   ========================================================================== */
export const PARTNER_API_BASE = 'https://49-247-132-133.sslip.io';
const LIVE_PARTNER_PREFIX = 'live-';
const LIVE_FIELD_ALIASES = {
  '정형·통증': '근골격계·수술 후', '허리·디스크': '근골격계·수술 후', '어깨·목': '근골격계·수술 후',
  '무릎·관절': '근골격계·수술 후', '스포츠 재활': '근골격계·수술 후', '스포츠재활': '근골격계·수술 후',
  '뇌졸중·신경계': '뇌졸중·신경계', '노인·보행 재활': '노인·보행 재활', '작업치료·일상생활': '작업치료·일상생활',
  '언어·연하': '언어·연하치료', '소아 재활': '소아 재활',
};
/* v217 — 표준 분야 taxonomy: 지원서 선택지 6종(정형·통증 / 허리·디스크 / 어깨·목 / 무릎·관절 / 스포츠 재활 / 뇌졸중·신경계 등)과
   환자 6카테고리(CONDS)·검색어(근골격계·정형외과, 무릎수술 등)를 1:1~N으로 잇는다.
   예전처럼 '·'를 먼저 잘라 '정형·통증'을 '정형'으로 뭉개지 않는다. */
const LIVE_FIELD_TAXONOMY = [
  { re: /정형|통증|허리|디스크|어깨|목|무릎|관절|스포츠|근골격|수술\s*후|정형외과/, id: '근골격계·수술 후' },
  { re: /뇌졸중|신경계|편마비|파킨슨|뇌병변/, id: '뇌졸중·신경계' },
  { re: /노인|보행|낙상|어르신|낙상\s*예방/, id: '노인·보행 재활' },
  { re: /작업치료|일상생활|일상\s*동작|인지/, id: '작업치료·일상생활' },
  { re: /언어|연하/, id: '언어·연하치료' },
  { re: /소아/, id: '소아 재활' },
];
export function livePartnerFieldOf(raw) {
  const whole = String(raw == null ? '' : raw).replace(/<[^>]*>/g, '').replace(/[<>]/g, '').trim();
  if (!whole) return '근골격계·수술 후';
  /* ① 원문 전체(자르기 전)로 먼저 매칭 */
  if (CONDS.some((c) => c.id === whole)) return whole;
  const byLabelWhole = CONDS.find((c) => c.label === whole);
  if (byLabelWhole) return byLabelWhole.id;
  if (LIVE_FIELD_ALIASES[whole]) return LIVE_FIELD_ALIASES[whole];
  if (whole === ORTHO_COND || whole === '근골격계') return '근골격계·수술 후';
  /* ② 구분자로 나눈 조각별 taxonomy 대조 */
  const parts = whole.split(/[,·/|]+/).map((x) => x.trim()).filter(Boolean);
  for (const p of parts) {
    if (LIVE_FIELD_ALIASES[p]) return LIVE_FIELD_ALIASES[p];
    if (CONDS.some((c) => c.id === p)) return p;
    const bl = CONDS.find((c) => c.label === p);
    if (bl) return bl.id;
    if (p === ORTHO_COND) return '근골격계·수술 후';
    const hitP = LIVE_FIELD_TAXONOMY.find((t) => t.re.test(p));
    if (hitP) return hitP.id;
  }
  /* ③ 전체 문장에 분야 낱말이 있으면 taxonomy */
  const hitWhole = LIVE_FIELD_TAXONOMY.find((t) => t.re.test(whole));
  return hitWhole ? hitWhole.id : (parts[0] || '근골격계·수술 후');
}
const LIVE_AREA_ALIASES = { '고양시 일산동구': '일산동구', '고양시 일산서구': '일산서구', '고양시 덕양구': '덕양구', '파주시': '파주', '일산동구': '일산동구', '일산서구': '일산서구', '덕양구': '덕양구', '파주': '파주' };
/* v217 — 외부(서버 승인 행)에서 내려오는 모든 문자열을 렌더 전에 정화한다: 태그 제거·제어문자 제거·길이 제한 */
function cleanPartnerText(v, max) {
  return String(v == null ? '' : v).replace(/<[^>]*>/g, '').replace(/[<>]/g, '').replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max || 80);
}
/* v217 — 이미지·서류 URL 화이트리스트: https: 또는 상대 경로(/…)만. javascript:/data:/// 호스트는 버린다 */
function safePartnerUrl(v, max) {
  const s = String(v == null ? '' : v).trim();
  if (!s) return '';
  if (/^https:\/\/[^\s"'<>]+$/i.test(s)) return s.slice(0, max || 300);
  if (/^\/(?!\/)[^\s"'<>]*$/.test(s)) return s.slice(0, max || 300);
  return '';
}
function livePartnerAreasOf(r) {
  const out = [];
  const src = [].concat(Array.isArray(r && r.districts) ? r.districts : [], r && r.region ? [r.region] : []);
  src.forEach((x) => {
    const s = cleanPartnerText(x, 30);
    if (!s) return;
    let hit = LIVE_AREA_ALIASES[s] || '';
    if (!hit) {
      if (/일산동구/.test(s)) hit = '일산동구';
      else if (/일산서구/.test(s)) hit = '일산서구';
      else if (/덕양/.test(s)) hit = '덕양구';
      else if (/파주/.test(s)) hit = '파주';
    }
    if (hit && !out.includes(hit)) out.push(hit);
  });
  return out.length ? out : ['일산동구'];
}
function livePartnerDaysOf(r) {
  const src = Array.isArray(r && r.days) ? r.days : [];
  const out = [];
  src.forEach((d) => {
    let idx = -1;
    if (typeof d === 'number') idx = d;
    else {
      const s = String(d || '').replace(/요일$/, '').trim();
      idx = DAY_KO.indexOf(s);
    }
    if (idx >= 0 && idx <= 6 && !out.includes(idx)) out.push(idx);
  });
  return out.length ? out.sort((a, b) => a - b) : [1, 3];
}
export const FIELD_SEARCH_KEYWORDS = {
  '근골격계·수술 후': ['무릎', '어깨', '허리', '목', '척추', '발목', '손목', '고관절', '골절', '관절', '수술', '정형', '통증', '근력', '보행', '자세', '무릎수술', '수술후재활', '전방십자인대', '십자인대', '반월상연골', '인공관절', '회전근개', '허리디스크'],
  '뇌졸중·신경계': ['뇌졸중', '신경계', '편마비', '마비', '보행', '균형', '낙상', '일상동작'],
  '노인·보행 재활': ['노인', '어르신', '보행', '낙상', '근력', '자세', '무릎', '관절'],
  '작업치료·일상생활': ['작업치료', '일상생활', '일상동작', '상지', '손', '팔', '인지'],
  '언어·연하치료': ['언어', '연하', '삼킴'],
  '소아 재활': ['소아', '아동', '발달'],
};
/* 서버 공개 행(/api/teachers/approved) → 고객 앱 파트너 카드 모델
   v217 — 저장형 XSS 차단: 모든 문자열을 정화(cleanPartnerText)하고 URL은 https/상대경로만 허용한다.
   v217 — 보험·면허 상태를 선생님별로 분리: licenseVerified / insuranceCovered / bookable.
          POLICY.insuranceActive === false 인 동안에는 승인 선생님이 있어도 bookable 은 항상 false다. */
export function partnerFromApprovedServer(r) {
  if (!r || !r.id) return null;
  const masked = cleanPartnerText(r.name, 20);
  const license = cleanPartnerText(r.license, 20) || '물리치료사';
  const fieldRaw = cleanPartnerText(r.field, 40);
  const field = livePartnerFieldOf(fieldRaw);
  /* v217 — 화면 표시도 표준 taxonomy 대표 카테고리로 통일(지원서 원문 '정형·통증'은 검색 앵커로만 남긴다). 예전엔 '·'로 잘려 '정형'이 됐다 */
  const fieldLabel = field;
  const areas = livePartnerAreasOf(r);
  const days = livePartnerDaysOf(r);
  const verifiedIn = (r.verified && typeof r.verified === 'object') ? r.verified : {};
  const licenseVerified = r.licenseVerified === true || verifiedIn.license === 'verified' || verifiedIn.license === true;
  const careerVerified = r.careerVerified === true || verifiedIn.career === 'verified' || verifiedIn.career === true;
  const identityVerified = r.identityVerified === true || verifiedIn.identity === 'verified' || verifiedIn.identity === true;
  const insuranceCovered = r.insuranceCovered === true || r.insuranceChecked === true;
  const bookableFlag = r.bookable === true;
  const bookable = bookableFlag && POLICY.insuranceActive === true && licenseVerified === true && insuranceCovered === true;
  /* v254 — 승인 선생님 확장 프로필(relay v2.14): 핵심 경력 · 교육 이수 · 보유 특허 · 실명 공개 동의
     · 배열/문자열 모두 cleanPartnerText 로 정화하고 상한(경력 8 · 교육 30 · 특허 80자)을 서버와 같게 둔다.
     · publicNameConsent 는 서버가 공개 이름(name)에 이미 반영한다(동의한 행만 실명, 아니면 마스킹).
       응답에 플래그가 있으면 그대로 보관해 두고 화면은 서버가 내려준 name 만 쓴다. */
  const listOfApproved = (v, maxItems, maxLen) => (Array.isArray(v) ? v : [])
    .map((x) => cleanPartnerText(x, maxLen)).filter(Boolean).slice(0, maxItems);
  const careerHighlights = listOfApproved(r.careerHighlights, 8, 80);
  const education = listOfApproved(r.education, 30, 120);
  const patent = cleanPartnerText(r.patent, 80);
  const publicNameConsent = r.publicNameConsent === true || String(r.publicNameConsent == null ? '' : r.publicNameConsent).trim().toLowerCase() === 'true';
  /* v254 — 경력 연수(careerYears)가 숫자로 있으면 그것을 쓰고, 없으면 서버가 내려준 경력 문구(career, 예: '20년')를 쓴다. */
  const careerYearsN = Number(r.careerYears);
  const careerYears = (Number.isFinite(careerYearsN) && careerYearsN > 0 && careerYearsN <= 70) ? Math.round(careerYearsN) : null;
  const tags = [license, fieldLabel].filter(Boolean).slice(0, 3);
  const kw = [];
  const addKw = (s) => { const t = cleanPartnerText(s, 30); if (t && kw.length < 40 && !kw.includes(t)) kw.push(t); };
  [fieldLabel, field, fieldRaw, license, cleanPartnerText(r.intro, 160)].forEach((s) => String(s || '').split(/[\s,·/]+/).forEach(addKw));
  CONDS.forEach((c) => { if (c.id === field || c.label === fieldLabel) addKw(c.id); });
  /* v217 — 표준 분야 taxonomy 별 검색 앵커(무릎수술·허리디스크·회전근개 등 환자 검색어가 승인 선생님에게도 닿게) */
  (FIELD_SEARCH_KEYWORDS[field] || []).forEach(addKw);
  return {
    id: LIVE_PARTNER_PREFIX + String(r.id).replace(/[^A-Za-z0-9_-]/g, '').slice(0, 40),
    serverId: String(r.id).replace(/[^A-Za-z0-9_-]/g, '').slice(0, 40),
    name: masked ? masked + ' 선생님' : '승인 선생님',
    shortName: masked ? masked + ' 선생님' : '승인 선생님',
    license,
    field, fieldLabel,
    areas, days,
    tags,
    keywords: kw,
    status: bookable ? '활동 중' : '활동 준비 중',
    approved: true,
    bookable,
    licenseVerified,
    careerVerified,
    identityVerified,
    insuranceCovered,
    tone: ['blue', 'cream', 'mint'][String(r.id).length % 3],
    gender: '',
    career: cleanPartnerText(r.career, 30),
    careerYears,
    times: Array.isArray(r.times) ? r.times.map((t) => cleanPartnerText(t, 12)).filter(Boolean).slice(0, 5) : ['오전', '오후'],
    intro: cleanPartnerText(r.intro, 160),
    photo: safePartnerUrl(r.photo, 300),
    cert: safePartnerUrl(r.cert, 300),
    verified: { identity: identityVerified, license: licenseVerified, career: careerVerified },
    insuranceChecked: insuranceCovered,
    licenseYear: (Number.isFinite(Number(r.licenseYear)) && Number(r.licenseYear) > 1900) ? Number(r.licenseYear) : null,
    licenseMasked: cleanPartnerText(r.licenseMasked, 20),
    careerHighlights,
    education,
    patent,
    publicNameConsent,
  };
}
/* 승인 목록을 PARTNERS 앞에 반영(기존 live 항목은 교체). 추가된 수를 돌려준다. */
export function applyApprovedPartners(list) {
  const rows = Array.isArray(list) ? list : [];
  for (let i = PARTNERS.length - 1; i >= 0; i -= 1) {
    if (String(PARTNERS[i] && PARTNERS[i].id || '').indexOf(LIVE_PARTNER_PREFIX) === 0) PARTNERS.splice(i, 1);
  }
  const seen = new Set(PARTNERS.map((p) => p.id));
  const mapped = rows.map(partnerFromApprovedServer).filter(Boolean);
  let added = 0;
  for (let i = mapped.length - 1; i >= 0; i -= 1) {
    const p = mapped[i];
    if (seen.has(p.id)) continue;
    seen.add(p.id); PARTNERS.unshift(p); added += 1;
  }
  return added;
}
/* 서버 승인 파트너 조회 — 실패·빈 응답이면 아무것도 바꾸지 않는다(시드 유지). */
export function refreshApprovedPartners() {
  if (typeof fetch !== 'function') return Promise.resolve(0);
  let timer = null;
  try {
    const ctl = (typeof AbortController === 'function') ? new AbortController() : null;
    if (ctl) timer = setTimeout(() => { try { ctl.abort(); } catch (_) {} }, 4000);
    return fetch(PARTNER_API_BASE + '/api/teachers/approved', { method: 'GET', cache: 'no-store', signal: ctl ? ctl.signal : undefined })
      .then((r) => (r && r.ok ? r.json() : null))
      .then((d) => {
        if (timer) clearTimeout(timer);
        if (!d || d.ok !== true || !Array.isArray(d.items)) {
          try { window.__ttPartnerSyncState = { ok: false, count: 0, total: 0, status: r && r.status, at: Date.now() }; window.__ttPartnerSyncSettled = true; } catch (_) {}
          return 0;
        }
        const n = applyApprovedPartners(d.items);
        try { window.__ttPartnerSyncState = { ok: true, count: n, total: d.items.length, at: Date.now() }; window.__ttPartnerSyncSettled = true; } catch (_) {}
        return n;
      })
      .catch(() => { if (timer) clearTimeout(timer); try { window.__ttPartnerSyncState = { ok: false, count: 0, total: 0, at: Date.now() }; window.__ttPartnerSyncSettled = true; } catch (_) {} return 0; });
  } catch (_) { return Promise.resolve(0); }
}

/* v176 — 선생님 검색 매칭 단일 기준.
   이름·분야·면허·태그·지역 + keywords(무릎·어깨 등 증상)를 공백 무시·소문자로 정규화해
   여러 낱말이면 모두 포함될 때만 맞춘다. 추천 검색어(무릎·어깨)가 0건이 되지 않게 한다. */
export const normalizeSearch = (v) => String(v == null ? '' : v).toLowerCase().replace(/\s+/g, '');
/* v184 — 분야 라벨('수술 후 재활' 등 CONDS.label)도 검색 대상에 넣는다(field 는 '근골격계·수술 후'만 들어 있었음) */
export const condLabelOf = (id) => {
  if (id === ORTHO_COND) return ORTHO_COND;
  const c = CONDS.find((x) => x.id === id || x.label === id);
  return c ? c.label : '';
};
export function partnerSearchText(p) {
  if (!p) return '';
  return `${p.name || ''} ${p.shortName || ''} ${p.field || ''} ${p.fieldLabel || ''} ${condLabelOf(p.field)} ${p.license || ''} ${(p.tags || []).join(' ')} ${(p.areas || []).join(' ')} ${(p.keywords || []).join(' ')}`;
}
/* v191 — 검색 동의어 사전 7그룹 (젊은 정형외과·생활형 운동 검색어).
   진단·치료가 아니라 '몸 부위·전문 분야' 앵커로만 잇는다: 동의어 → 실제 프로필의 부위·분야 낱말이 모두 있을 때만 인정한다. */
export const SEARCH_SYNONYM_GROUPS = [
  { id: 'shoulder', label: '어깨', terms: ['회전근개', '오십견', '유착성관절낭염', '어깨충돌', '석회성건염'] },
  { id: 'spine', label: '척추', terms: ['허리디스크', '목디스크', '디스크', '협착', '척추측만', '측만증', '허리통증', '목통증'] },
  { id: 'knee', label: '무릎', terms: ['무릎수술', '인공관절', '전방십자인대', 'ACL', '십자인대', '반월상연골', '후방십자인대', 'PCL'] },
  { id: 'foot', label: '발목·발', terms: ['족저근막염', '발목염좌', '발목', '아킬레스', '아킬레스건'] },
  { id: 'arm', label: '팔·손목', terms: ['테니스엘보', '골프엘보', '엘보', '손목터널', '손목'] },
  { id: 'hip', label: '고관절·골절', terms: ['고관절', '골절', '고관절수술'] },
  { id: 'life', label: '생활형·운동', terms: ['스포츠재활', '도수치료', '거북목', '자세교정', '체형교정', '재활운동'] },
];
/* 동의어(소문자 정규화 키) → 실제 프로필에서 모두 있어야 할 앵커 낱말 */
export const SEARCH_SYNONYMS = {
  /* 어깨 */
  회전근개: ['어깨'], 오십견: ['어깨'], 유착성관절낭염: ['어깨'], 어깨충돌: ['어깨'], 석회성건염: ['어깨'],
  /* 척추 */
  허리디스크: ['허리'], 목디스크: ['목'], 디스크: ['척추'], 협착: ['척추'], 척추측만: ['척추'], 측만증: ['척추'], 허리통증: ['허리'], 목통증: ['목'],
  /* 무릎 */
  무릎수술: ['무릎', '수술'], 인공관절: ['무릎', '수술'], 전방십자인대: ['무릎', '수술'], acl: ['무릎', '수술'], 십자인대: ['무릎', '수술'],
  반월상연골: ['무릎', '수술'], 후방십자인대: ['무릎', '수술'], pcl: ['무릎', '수술'],
  /* 발목·발 */
  족저근막염: ['발'], 발목염좌: ['발목'], 발목: ['발목'], 아킬레스: ['발목'], 아킬레스건: ['발목'],
  /* 팔·손목 */
  테니스엘보: ['팔'], 골프엘보: ['팔'], 엘보: ['팔'], 손목터널: ['손목'], 손목: ['손목'],
  /* 고관절·골절 */
  고관절: ['고관절'], 골절: ['골절'], 고관절수술: ['고관절', '수술'],
  /* 생활형·운동 — 넓은 검색어: 근골격계·정형외과 선생님 1순위, 다른 분야는 보조 그룹 */
  스포츠재활: ['근골격'], 도수치료: ['근골격'], 거북목: ['척추', '목'], 자세교정: ['근골격'], 체형교정: ['근골격'], 재활운동: ['근골격'],
};
/* v184 호환 — 예전 별칭 이름으로도 같은 사전을 읽는다 */
export const SEARCH_ALIASES = SEARCH_SYNONYMS;
/* 넓은 검색어 — 근골격계·정형외과 선생님을 1순위로 두고 신경계·보행 등 다른 분야는 보조 그룹으로 분리 */
export const WIDE_SEARCH_TERMS = ['스포츠재활', '도수치료', '거북목', '자세교정', '체형교정', '재활운동'];
/* 정형외과·근골격계 맥락의 낱말 — 이 낱말로 검색하면 근골격계 선생님을 1순위로 세운다 */
export const ORTHO_PLAIN_TERMS = ['어깨', '무릎', '허리', '목', '척추', '발', '발목', '손목', '팔', '고관절', '골절', '관절', '정형', '정형외과', '근골격', '근골격계', '통증', '수술', '수술후', '재활'];
export function isOrthoQuery(q) {
  const toks = String(q == null ? '' : q).toLowerCase().split(/\s+/).map(normalizeSearch).filter(Boolean);
  if (!toks.length) return false;
  return toks.some((t) => Object.prototype.hasOwnProperty.call(SEARCH_SYNONYMS, t) || ORTHO_PLAIN_TERMS.includes(t));
}
export function searchTokenHit(t, hay) {
  if (hay.includes(t)) return true;
  const al = SEARCH_SYNONYMS[t];
  return !!(al && al.every((x) => hay.includes(x)));
}
export function matchPartner(p, q) {
  const tokens = String(q == null ? '' : q).toLowerCase().split(/\s+/).map(normalizeSearch).filter(Boolean);
  if (!tokens.length) return true;
  const hay = normalizeSearch(partnerSearchText(p));
  return tokens.every((t) => searchTokenHit(t, hay));
}
/* v191 — 0건 화면의 추천 동의어 제안 칩 3개: 같은 그룹의 다른 검색어를 먼저, 모자라면 대표 정형외과 검색어로 채운다 */
export const ZERO_SUGGEST_FALLBACK = ['회전근개', '무릎수술', '허리디스크'];
export function zeroSuggestions(q) {
  const t = normalizeSearch(q);
  const group = SEARCH_SYNONYM_GROUPS.find((g) => g.terms.some((x) => normalizeSearch(x) === t));
  const out = [];
  if (group) group.terms.forEach((x) => { if (out.length < 3 && normalizeSearch(x) !== t && !out.includes(x)) out.push(x); });
  ZERO_SUGGEST_FALLBACK.forEach((x) => { if (out.length < 3 && normalizeSearch(x) !== t && !out.includes(x)) out.push(x); });
  return out.slice(0, 3);
}
/* v184 — 상세 화면 '매칭 근거': 실제 프로필 태그·전문 분야와 검색어·선택 분야가 맞는 지점만 골라 돌려준다 */
export function partnerMatchBasis(p, q, cond) {
  if (!p) return { field: '', label: '', tags: [], q: '', kw: [], tagHits: [] };
  const c = normalizeCond(cond);
  const qq = String(q == null ? '' : q).trim();
  const toks = qq ? qq.toLowerCase().split(/\s+/).map(normalizeSearch).filter(Boolean) : [];
  const tags = Array.isArray(p.tags) ? p.tags.slice() : [];
  const tagHits = [];
  const kw = [];
  if (toks.length) {
    tags.forEach((t) => { const nt = normalizeSearch(t); if (toks.some((x) => nt.includes(x) || x.includes(nt) || searchTokenHit(x, nt))) tagHits.push(t); });
    (p.keywords || []).forEach((k) => { const nk = normalizeSearch(k); if (toks.some((x) => nk.includes(x) || x.includes(nk) || searchTokenHit(x, nk))) kw.push(k); });
  }
  const fieldHit = c !== '전체' && (c === ORTHO_COND ? isOrthoPartner(p) : (p.field === c || p.fieldLabel === c));
  return { field: p.fieldLabel || p.field || '', label: c !== '전체' ? condLabelOf(c) : '', fieldHit, tags, q: qq, kw: kw.filter((k) => !tagHits.includes(k)), tagHits };
}

/* v167 — 프로필 심사 중(서류·경력 검증 · 보험 가입 준비 중) 선생님은 예약·결제를 막고 상담만 받는다.
   확정 원칙: 심사 중에는 예약·결제 차단, 상담만 가능. 검증·보험 완료로 오인되는 문구를 쓰지 않는다. */
/* v217 — 예약 개방(bookable) 단일 기준.
   승인 선생님이 있어도 ①서버가 예약 개방을 명시(bookable) ②보험 계약 활성(POLICY.insuranceActive)
   ③면허 확인(licenseVerified) ④보험 확인(insuranceCovered) 이 모두 참일 때만 예약·결제가 열린다.
   하나라도 아니면 '프로필 심사 중'(미래형)으로 취급해 예약·결제를 잠근다. */
export const isPartnerApproved = (p) => !!(p && p.approved === true && p.example !== true);
/* v225 — 예시 프로필(시드 A~D). 실제 선생님이 아니므로 예약·결제·찜 대상이 아니다 */
export const isExamplePartner = (p) => !!(p && p.example === true);
export const EXAMPLE_PARTNERS = PARTNERS.filter((p) => p.example === true);
/* v225 — 승인된 실선생님만 센다(예시 시드와 섞어 세던 버그 수정) */
export const realPartners = () => PARTNERS.filter((p) => p.approved === true && p.example !== true);
export const isPartnerBookable = (p) => !!(p && p.approved === true && p.example !== true && p.bookable === true
  && POLICY.insuranceActive === true && p.licenseVerified === true && p.insuranceCovered === true);
/* v167 정의(심사 중·미공개 자리)를 v217에서 확장: 예약 개방 조건을 하나라도 못 채우면 심사 중으로 본다 */
export const isPartnerReviewing = (p) => !isPartnerBookable(p);
/* v225 — 공급 상태 단일 소스(S0~S3): 홈·찾기·상세·관리·상담 문구·버튼이 모두 여기서 파생한다.
   S0_PRELAUNCH 지원·승인 0명 · S1_WAITING 승인 1명+ 보험 전 · S2_LIVE 예약 가능 1명+ · S3_SCALE 예약 가능 8명+ */
export const SUPPLY_STATE = { S0: 'S0_PRELAUNCH', S1: 'S1_WAITING', S2: 'S2_LIVE', S3: 'S3_SCALE' };
export function supplyState() {
  const real = realPartners();
  const bookable = real.filter(isPartnerBookable);
  if (bookable.length >= 8) return SUPPLY_STATE.S3;
  if (bookable.length >= 1) return SUPPLY_STATE.S2;
  if (real.length >= 1) return SUPPLY_STATE.S1;
  return SUPPLY_STATE.S0;
}
/* 선생님 카드·상세 공통 상태 배지 — 예시 / 확인 완료 · 예약 준비 중 / 예약 가능 (고객 화면에서 '심사' 단어를 쓰지 않는다) */
export const partnerBadgeOf = (p) => {
  if (isPartnerBookable(p)) return '예약 가능';
  if (isPartnerApproved(p)) return '확인 완료 · 예약 준비 중';
  /* v231 — 앰버 '예시 · 합류 전' 배지(수석 디자이너 5인 검수 추천) */
  return '예시 · 합류 전';
};
/* 선생님 카드·상세 공통 신뢰 표기 — v217: 완료형은 면허 확인·보험 가입이 실제로 확인됐을 때만 */
export const partnerVerifyLabel = (p) => {
  if (isPartnerBookable(p)) return '면허 검증 · 배상책임보험 가입';
  if (isPartnerApproved(p) && p.licenseVerified === true) return '면허 검증 완료 · 보험 가입 예정';
  if (isPartnerApproved(p)) return '면허 확인 완료 · 보험 가입 예정';
  return '예시 프로필';
};
/* v209 → v217 — 홈 3칸 신뢰 칩: 면허는 승인 선생님의 licenseVerified, 보험은 POLICY.insuranceActive 와 선생님별 insuranceCovered 로 분리.
   보험이 미계약(insuranceActive=false)이면 승인 선생님이 있어도 '보험 가입 후 활동'(가입 예정) 미래형을 유지한다. */
export const trustItems = () => {
  const real = realPartners();
  const licenseOk = real.some((p) => p.licenseVerified === true);
  const insuranceOk = POLICY.insuranceActive === true && real.some((p) => p.licenseVerified === true && p.insuranceCovered === true);
  /* v230 — 홈 히어로 신뢰 칩 3개가 360~430px 한 줄에 들어가도록 칩 라벨만 짧게.
     뜻은 title(툴팁)·aria-label·sub 에 그대로 남긴다(면허 확인 후 등록 / 보험 가입 예정 / 24시간 전 100% 환불). */
  return [
    { id: 'license', icon: 'badge-check', title: licenseOk ? '면허 확인 완료' : '면허 확인 후 등록', chip: licenseOk ? '면허 확인 완료' : '면허 확인', sub: licenseOk ? '국가면허·경력 확인 완료' : '국가면허·경력 확인 후 공개' },
    { id: 'insurance', icon: 'shield', title: insuranceOk ? '보험 가입 완료' : '보험 가입 예정', chip: insuranceOk ? '보험 완료' : '보험 예정', sub: insuranceOk ? '회사 일괄 가입' : '활동 시작 전 회사 일괄 가입' },
    { id: 'refund', icon: 'refund', title: '24시간 전 100% 환불', chip: '24시간 전 환불', sub: '방문 24시간 전까지 전액 환불' },
  ];
};
/* v209 — 이전 이름 호환이 필요하면 hasBookablePartner 정의 뒤에서 호출한다(초기화 순서 주의) */
export const partnerNextLabel = (p) => {
  if (isPartnerBookable(p)) return '예약 요청 가능';
  if (isPartnerApproved(p)) return '예약 준비 중 · 상담 문의 가능';
  return '예시 · 상담 문의 가능';
};
/* v168 · 예약 가능한 선생님이 1명도 없으면 지역 안내는 '바로 예약' 대신 '상담 가능'으로 쓴다.
   대표님 결정: 공휴일은 프리랜서 선생님 자율 — 공휴일 일괄 차단 없음(booking.js dateStateOf) */
export const hasBookablePartner = () => PARTNERS.some(isPartnerBookable);
export const regionSubOf = (r) => {
  if (!r) return '';
  if (r.status !== 'open') return r.sub || '';
  if (!r.sub) return '';
  return hasBookablePartner() ? '바로 예약' : '상담 가능';
};
export const regionPillOf = (r) => {
  if (!r) return '';
  if (r.status !== 'open') return r.pill || '';
  return hasBookablePartner() ? (r.pill || `${r.label} 바로 예약`) : `${r.label} · 상담 가능`;
};
export const REGION_SHEET_LEAD = () => (hasBookablePartner()
  ? '일산동구·파주에서 예약·방문을 하고 있어요. 덕양구·일산서구는 예약 오픈 안내를 신청해 주세요.'
  : '일산동구·파주에서 상담을 받고 있어요. 확인을 마친 선생님이 합류하면 예약·방문이 열려요. 덕양구·일산서구는 예약 오픈 안내를 신청해 주세요.');
export const REGION_FAQ_ANSWER = () => (hasBookablePartner()
  ? '고양시 일산동구·파주시에서 예약·방문을 하고 있어요. 덕양구·일산서구는 예약 오픈 안내를 신청하시면 열리는 즉시 알려드립니다.'
  : '고양시 일산동구·파주시에서 상담을 받고 있어요. 확인을 마친 선생님이 합류하면 예약·방문이 열려요. 덕양구·일산서구는 예약 오픈 안내를 신청하시면 열리는 즉시 알려드립니다.');
export const REGION_NOTICE_BODY = () => (hasBookablePartner()
  ? '일산동구·파주에서 예약·방문을 하고 있어요. 덕양구·일산서구는 예약 오픈 안내를 남겨 주시면 예약이 열리는 즉시 알려드려요.'
  : '일산동구·파주에서 상담을 받고 있어요. 확인을 마친 선생님이 합류하면 예약·방문이 열려요. 덕양구·일산서구는 예약 오픈 안내를 남겨 주시면 예약이 열리는 즉시 알려드려요.');

/* v167 — 게스트 정책 한 기준(둘러보기 게스트 · 미연결 카카오 · 완전 로그인)
   · 둘러보기/미연결 카카오: 홈·찾기·상세·상담 문의는 열림, 선생님 기록·예약 상태 새로고침은 로그인(또는 번호 연결) 후
   · 예약 요청: 마지막 단계에서 휴대폰 본인확인(1회) 후 전송 · 1:1 채팅은 예약 확정 후 */
export const GUEST_POLICY = {
  guest: '로그인하면 예약 상태·이용권·선생님 기록이 이 기기와 서버에 이어져요. 예약은 마지막 단계에서 휴대폰 본인확인(1회) 후 요청돼요. 1:1 채팅은 예약 확정 후 열려요.',
  kakao: '카카오 로그인됨 · 휴대폰 번호를 연결하면 예약 상태·이용권·선생님 기록이 이어져요. 예약은 마지막 단계에서 본인확인(1회) 후 요청돼요.',
};

/* v167 — 한국 법정 공휴일·대체공휴일 (2026~2027 · 관공서의 공휴일에 관한 규정 · 월력요항 기준)
   2026년부터 노동절(5/1)·제헌절(7/17)도 공휴일. 설·추석 연휴는 일요일과 겹칠 때만 대체공휴일. */
export const KR_HOLIDAYS = {
  '2026-01-01': '신정',
  '2026-02-16': '설날 연휴', '2026-02-17': '설날', '2026-02-18': '설날 연휴',
  '2026-03-01': '삼일절', '2026-03-02': '삼일절 대체공휴일',
  '2026-05-01': '노동절', '2026-05-05': '어린이날',
  '2026-05-24': '부처님오신날', '2026-05-25': '부처님오신날 대체공휴일',
  '2026-06-03': '지방선거일', '2026-06-06': '현충일', '2026-07-17': '제헌절',
  '2026-08-15': '광복절', '2026-08-17': '광복절 대체공휴일',
  '2026-09-24': '추석 연휴', '2026-09-25': '추석', '2026-09-26': '추석 연휴',
  '2026-10-03': '개천절', '2026-10-05': '개천절 대체공휴일', '2026-10-09': '한글날',
  '2026-12-25': '성탄절',
  '2027-01-01': '신정',
  '2027-02-06': '설날 연휴', '2027-02-07': '설날', '2027-02-08': '설날 연휴', '2027-02-09': '설날 대체공휴일',
  '2027-03-01': '삼일절',
  '2027-05-01': '노동절', '2027-05-03': '노동절 대체공휴일', '2027-05-05': '어린이날', '2027-05-13': '부처님오신날',
  '2027-06-06': '현충일', '2027-07-17': '제헌절', '2027-07-19': '제헌절 대체공휴일',
  '2027-08-15': '광복절', '2027-08-16': '광복절 대체공휴일',
  '2027-09-14': '추석 연휴', '2027-09-15': '추석', '2027-09-16': '추석 연휴',
  '2027-10-03': '개천절', '2027-10-04': '개천절 대체공휴일', '2027-10-09': '한글날', '2027-10-11': '한글날 대체공휴일',
  '2027-12-25': '성탄절', '2027-12-27': '성탄절 대체공휴일',
};
export const holidayNameOf = (iso) => KR_HOLIDAYS[String(iso || '').slice(0, 10)] || '';
/* v177 — 달력 칸에 들어가는 짧은 공휴일 이름 (4글자 안 · '성탄절'·'설날' 등) */
export const holidayShortOf = (iso) => {
  const h = holidayNameOf(iso);
  if (!h) return '';
  return h.replace(/ 대체공휴일$/, '').replace(/ 연휴$/, '').replace('부처님오신날', '부처님').slice(0, 4);
};

export const DAY_KO = ['일', '월', '화', '수', '목', '금', '토'];

/* v177 — 월간 달력 공통 마크업 (관리 일정 · 예약 날짜 선택 · 일정 변경 시트)
   o = { y, m(0~11), today, selected, ns, id, titleId, ariaLabel, legend:[{cls,label}],
         cellOf(iso, date) -> { disabled, cls, dots:[class], tag, tagCls, state, holiday, aria, attrs } }
   이전 달·다음 달·오늘 버튼과 일~토 7열 월간 그리드를 그린다. 클릭·월 이동은 각 화면이
   [data-mcal-ns] 와 [data-mcal-nav] · [data-mcal-today] · [data-mcal-day] 로 처리한다. */
export function monthCalendarHTML(o) {
  const escA = (v) => String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const y = Number(o.y);
  const m = Number(o.m);
  const p2 = (n) => (n < 10 ? '0' : '') + n;
  const ns = escA(o.ns || 'mcal');
  const today = o.today || '';
  const sel = o.selected || '';
  const cellOf = o.cellOf || (() => ({}));
  const first = new Date(y, m, 1).getDay();
  const dim = new Date(y, m + 1, 0).getDate();
  const rows = Math.ceil((first + dim) / 7);
  let h = `<div class="mcal" id="${escA(o.id || 'mcal')}" data-mcal-ns="${ns}" data-ym="${y}-${p2(m + 1)}">`;
  h += '<div class="mcal-head">'
    + `<button class="mcal-nav" type="button" data-mcal-nav="-1" data-mcal-ns="${ns}" aria-label="이전 달"><svg class="ic" width="22" height="22" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none" aria-hidden="true"><path d="M15.2 5.5 8.7 12l6.5 6.5"/></svg></button>`
    + `<b class="mcal-title" id="${escA(o.titleId || 'mcalTitle')}" aria-live="polite">${y}년 ${m + 1}월</b>`
    + `<button class="mcal-nav" type="button" data-mcal-nav="1" data-mcal-ns="${ns}" aria-label="다음 달"><svg class="ic" width="22" height="22" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none" aria-hidden="true"><path d="m9 5.5 6.5 6.5L9 18.5"/></svg></button>`
    + `<button class="mcal-todaybtn" type="button" data-mcal-today data-mcal-ns="${ns}">오늘</button>`
    + '</div>';
  h += '<div class="mcal-week" aria-hidden="true"><span class="is-sun">일</span><span>월</span><span>화</span><span>수</span><span>목</span><span>금</span><span class="is-sat">토</span></div>';
  h += `<div class="mcal-grid" role="grid" aria-label="${escA(o.ariaLabel || `${y}년 ${m + 1}월 달력`)}">`;
  for (let r = 0; r < rows; r += 1) {
    h += '<div class="mcal-row" role="row">';
    for (let c = 0; c < 7; c += 1) {
      const idx = r * 7 + c;
      const day = idx - first + 1;
      if (day < 1 || day > dim) { h += '<div class="mcal-cell is-out" role="gridcell" aria-disabled="true"></div>'; continue; }
      const iso = `${y}-${p2(m + 1)}-${p2(day)}`;
      const d = new Date(y, m, day);
      const st = cellOf(iso, d) || {};
      const disabled = !!st.disabled;
      const cls = ['mcal-cell'];
      if (c === 0) cls.push('is-sun');
      if (c === 6) cls.push('is-sat');
      if (iso === today) cls.push('is-today');
      if (iso === sel) cls.push('is-sel');
      if (st.cls) cls.push(st.cls);
      if (disabled) cls.push('is-disabled');
      const attrBits = [];
      if (st.state) attrBits.push(`data-state="${escA(st.state)}"`);
      if (st.holiday) attrBits.push(`data-holiday="${escA(st.holiday)}"`);
      if (st.attrs) Object.keys(st.attrs).forEach((k) => attrBits.push(`${escA(k)}="${escA(st.attrs[k])}"`));
      const dots = (st.dots || []).map((x) => `<i class="${escA(x)}"></i>`).join('');
      h += `<button class="${cls.join(' ')}" type="button" role="gridcell" data-mcal-day="${iso}" data-mcal-ns="${ns}"`
        + ` aria-pressed="${iso === sel}" aria-label="${escA(st.aria || `${m + 1}월 ${day}일`)}"`
        + `${disabled ? ' disabled aria-disabled="true"' : ''}${attrBits.length ? ' ' + attrBits.join(' ') : ''}>`
        + `<span class="mcal-num">${day}</span>`
        + `<span class="mcal-dots" aria-hidden="true">${dots}</span>`
        + (st.tag ? `<span class="mcal-tag${st.tagCls ? ' ' + escA(st.tagCls) : ''}" aria-hidden="true">${escA(st.tag)}</span>` : '')
        + '</button>';
    }
    h += '</div>';
  }
  h += '</div>';
  if (o.legend && o.legend.length) {
    h += '<div class="mcal-legend">' + o.legend.map((x) => `<span><i class="mcal-key ${escA(x.cls || '')}"></i>${escA(x.label)}</span>`).join('') + '</div>';
  }
  h += '</div>';
  return h;
}
export const daysLabel = (days) => days.map((d) => DAY_KO[d]).join('·');

// 필터 칩 옵션 — 성별·경력·요일·시간대 (성별·경력 값은 검증 후 공개)
export const FILTERS = {
  gender: { label: '선생님 성별', options: ['전체', '여성', '남성'] },
  career: { label: '경력', options: ['전체', '5–9년', '10년 이상'] },
  day: { label: '가능 요일', options: ['전체', '월', '화', '수', '목', '금', '토'] },
  time: { label: '선호 시간대', options: ['전체', '오전', '오후', '저녁'] },
};

export const SORTS = [
  { id: 'recommend', label: '추천순' },
  { id: 'distance', label: '거리순' },
  { id: 'name', label: '가나다순' },
];

/* 지역 중심 좌표 — 내 주변(거리순) 계산용 (일산동구청·파주시청 근처) */
export const REGION_CENTER = {
  일산동구: { lat: 37.6584, lng: 126.7700 },
  파주: { lat: 37.7230, lng: 126.7646 },
};

// 예약 2단계 — 상품 (금액·혜택은 확정값)
export const PLANS = [
  /* v233 — 무료 평가 상품명 정본: '첫 방문 무료 평가 40분' (짧은 문맥은 '무료 평가') */
  { id: 'eval', passId: 'eval', name: '첫 방문 무료 평가 40분', badge: '', badgeCls: '', price: 0, free: true,
    meta: '예약 확정 후 30일 · 움직임·근력·균형 평가 · 목표 상담', note: '휴대폰 번호 기준 1회' },
  { id: 'once', passId: 'p1', name: '방문 재활 1회', badge: '', badgeCls: '', price: POLICY.price, free: false,
    meta: `60분 · 맞춤 운동 1회 · 유효기간 ${POLICY.passDays}일`, note: '' },
  { id: 'pack', passId: 'p10', name: '10회 이용권', badge: `${POLICY.reward.toLocaleString('ko-KR')}P 적립`, badgeCls: '', price: POLICY.pack10, free: false,
    meta: `60분 × 10회 · 유효기간 ${POLICY.passDays}일`, note: `회당 ${POLICY.price.toLocaleString('ko-KR')}원` },
];

export const TIMES = ['오전 9:00', '오전 10:00', '오전 11:30', '오후 1:00', '오후 2:30', '오후 4:00', '오후 5:30', '오후 7:00'];

export const PAYS = [
  { id: '카드 결제', icon: 'card' },
  { id: '카카오페이', icon: 'chat' },
  { id: '네이버페이', icon: 'file' },
];

// 상담 문의 유형 · 통화 희망 시간
export const INQ_TYPES = ['첫 방문 평가', '가격·이용권', '지역·방문 가능 여부', '선생님 관련', '일정 변경·취소', '환불 신청', '기타'];

/* v180 — 가격 버튼(홈 가격표 · 히어로 · 이용권 · 상세 · 예약)에서 상담으로 이어질 때 선택한 상품·금액 맥락을 잃지 않는다 */
export const CONSULT_PLAN_LABEL = (id) => {
  if (id === 'eval') return '첫 방문 평가(40분 무료)';
  if (id === 'once') return `방문 재활 1회(${won(BRAND.price)}원)`;
  if (id === 'pack') return `10회 이용권(${won(BRAND.pack10)}원 · 회당 ${won(BRAND.price)}원)`;
  if (id === 'pass') return '이용권 사용 예약';
  return '';
};
export const consultTypeForPlan = (id) => (id === 'eval' || !id ? '첫 방문 평가' : '가격·이용권');

/* v242 — 무료 평가 정의 단일 문장(뮤즈 20시 지시 P0-1): 쿠폰·0원 상품·상담 신청으로 갈라져 있던 문구를 이 한 문장으로 통일한다. */
export const FREE_EVAL_SENTENCE = '신규 가입 시 무료 평가 쿠폰이 적용돼요.';
/* v242 — 상담 맥락 요약 칩(분야·프로그램·가격)의 단일 기준값. 모든 상담 진입점이 같은 칩을 보여 준다. */
export const CONSULT_PROGRAM = (id) => {
  const pid = ['eval', 'once', 'pack', 'pass'].includes(String(id || '')) ? String(id) : 'eval';
  if (pid === 'pass') return { id: pid, name: '이용권 사용 예약', price: '이용권 1회 차감' };
  if (pid === 'once') return { id: pid, name: '방문 재활 1회', price: `${won(POLICY.price)}원 · 60분` };
  if (pid === 'pack') return { id: pid, name: '10회 이용권', price: `${won(POLICY.pack10)}원 · 회당 ${won(POLICY.price)}원` };
  return { id: pid, name: '첫 방문 무료 평가 40분', price: '무료 쿠폰' };
};
export const INQ_TIMES = ['아무 때나 괜찮아요', '오전이 좋아요', '오후가 좋아요', '저녁이 좋아요'];

/* v191 — 상담 폼 선택(Optional) 참고 항목: 비의료 운동 상담 수준. 하나도 고르지 않아도 문의할 수 있다.
   진단명·수술일 필수 입력이나 파일 업로드는 두지 않는다. */
export const CONSULT_PARTS = ['어깨', '무릎', '허리', '목', '발목', '팔', '기타'];
export const CONSULT_PHASES = ['선택 안 함', '1개월 미만', '1~3개월', '3개월 이상', '수술 없음'];
export const CONSULT_DOCTOR_OPTIONS = ['선택 안 함', '있음 · 메모로 간단히 공유', '없음'];
export const CONSULT_GOALS = ['통증 관리', '움직임 개선', '일상 복귀', '스포츠 복귀'];
/* 검색어 → 상담 문의 문구 자동 프리필 (검색 → 상세 → 상담 맥락 유지) */
export const consultPrefillFor = (q) => {
  const t = String(q == null ? '' : q).trim();
  return t ? `[${t}] 수술 후 회복 운동 상담을 원해요.` : '';
};

/* v192 — 보호자 대리 신청('가족이 대신 신청') 선택지·필수 동의 문구 */
export const PROXY_RELATIONS = ['자녀', '배우자', '형제·자매', '기타'];
export const PROXY_AGE_BANDS = ['60대 미만', '60대', '70대', '80대 이상'];
export const PROXY_TARGET_REGIONS = ['일산동구', '파주', '덕양구', '일산서구', '기타 지역'];
export const PROXY_CONSENT_TEXT = '방문 대상자 본인의 동의를 받았거나, 의사표시가 어려운 경우 법정대리인/보호자로서 신청함을 확인해요.';

/* v192 — 보호자 리포트 공유 대상 선택(본인 / 보호자 / 본인·보호자 함께) */
export const REPORT_TARGETS = [
  { id: 'self', label: '본인', note: '본인이 기록을 확인하는 용도예요.' },
  { id: 'guardian', label: '보호자', note: '가족·보호자에게 전달하는 요약이에요.' },
  { id: 'both', label: '본인·보호자 함께', note: '본인 확인과 보호자 공유에 함께 쓰는 요약이에요.' },
];
export const reportTargetOf = (id) => REPORT_TARGETS.find((t) => t.id === id) || REPORT_TARGETS[1];
export const REPORT_TARGET_LABEL = (id) => reportTargetOf(id).label;
/* v192 — 고객센터 대표번호(처리방침·긴급 안전 안내·마이·상담 안내 공통 표기) */
export const SUPPORT_TEL = '031-919-8577';

/* v191 — 선생님 상세 '수술 후 운동·회복 일반 안내' (비의료 운동·회복 관리 참고 안내)
   진단·처방·치료 효과를 말하지 않고, 담당 의사 안내를 따르도록 안내한다. */
export const RECOVERY_GUIDE = {
  title: '수술 후 운동·회복 일반 안내',
  lead: '수술 후 회복은 개인 상태와 담당 의사 안내에 따라 달라요. 아래는 일반적인 참고 안내예요.',
  stages: ['초기 안정기', '가동·기초 근력', '일상·스포츠 복귀'],
  stageNote: '단계는 사람마다 달라요. 통증과 움직임에 맞춰 천천히 조정해요.',
  frequency: '주 1~2회 방문을 예시로 안내해요. 개인 상태에 따라 조정돼요.',
  cautions: [
    '담당 의사가 정한 제한 사항을 지켜 주세요.',
    '체중부하·보조기 착용 여부를 담당 의사에게 확인해 주세요.',
    '통증이 심해지거나 부종·어지럼이 있으면 바로 중단하고 진료를 받아 주세요.',
  ],
  prepare: [
    '지금 착용 중인 보조기',
    '담당 의사 안내 메모(있다면 선택으로 공유)',
    '편한 운동복',
  ],
  notice: '의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.',
};

/* v218 — 상세 '재활 운동 안내'를 분야에 맞게: 뇌졸중·신경계/작업치료/노인·보행에 '수술 후' 문구가 붙지 않게 한다 */
export function detailGuideFor(p) {
  const label = String((p && (p.fieldLabel || p.field)) || '');
  const isNeuro = /뇌졸중|신경|파킨슨/.test(label);
  const isOt = /작업치료|일상생활/.test(label);
  const isSenior = /노인|보행/.test(label);
  if (isNeuro || isOt || isSenior) {
    const title = isOt ? '집에서 이어가는 일상생활 재활 안내' : (isNeuro ? '집에서 이어가는 신경계 재활 안내' : '집에서 이어가는 보행·근력 재활 안내');
    const lead = isNeuro
      ? '회복 속도와 남은 기능은 사람마다 크게 달라요. 아래는 집에서 이어가는 운동의 일반적인 참고 안내예요.'
      : (isOt ? '일상에서 손을 더 쓰고, 옮기고, 씻고, 입는 동작을 스스로 해 내는 것이 목표예요. 아래는 일반적인 참고 안내예요.'
        : '넘어지지 않고 걷고 일어서는 힘을 유지하는 것이 목표예요. 아래는 일반적인 참고 안내예요.');
    return Object.assign({}, RECOVERY_GUIDE, {
      title,
      lead,
      stages: isOt ? ['기본 동작 확인', '집 안 동작 연습', '일상 적용'] : (isNeuro ? ['안정과 자세', '기능 회복 연습', '일상 동작 적용'] : ['균형 확인', '근력·보행 연습', '일상 보행 유지']),
      cautions: [
        '담당 의사가 정한 제한 사항을 지켜 주세요.',
        isNeuro ? '어지럼·갑작스러운 마비나 말이 어눌해지면 바로 멈추고 진료를 받아 주세요.' : '보조기·보행 보조 도구 사용 여부를 담당 의사에게 확인해 주세요.',
        '통증이 심해지거나 부종·어지럼이 있으면 바로 중단하고 진료를 받아 주세요.',
      ],
    });
  }
  return RECOVERY_GUIDE;
}

// 알림 설정 (기기 저장 · ops.html 알림함과 같은 기준)
export const NOTIF_PREFS = [
  { id: 'booking', label: '예약 알림', desc: '예약 요청·확정·일정 변경·취소 상태 안내' },
  { id: 'chat', label: '선생님 채팅 알림', desc: '예약 확정 후 담당 선생님 메시지 안내' },
  { id: 'promo', label: '혜택·이용권 알림', desc: '이용권·포인트·오픈 지역 소식' },
];

// 이용 안내 (v158 guideSheet 계승)
export const GUIDE_STEPS = [
  ['01', '방문 예약', '날짜·시간과 담당 선생님을 고르면 예약 요청이 끝나요. 궁금한 점은 먼저 카카오 채널이나 전화 문의로 물어보세요.'],
  ['02', '집에서 1:1 평가', '선생님이 움직임·근력·균형과 집 안 동선을 직접 확인해요. 첫 방문 평가는 휴대폰 번호당 1회 무료예요.'],
  ['03', '맞춤 재활 시작', '방문마다 한 운동과 반응이 기록으로 쌓여요. 10회 이용권을 모두 마치면 45,000P를 적립해 드려요.'],
];
export const GUIDE_PREP = [
  ['편한 복장', '움직이기 편한 옷과 미끄러지지 않는 양말'],
  ['실내 공간 2m', '누워서 다리를 펼 수 있는 자리를 비워 주세요'],
  ['진단서·복약 메모', '없으면 말씀만 해 주셔도 돼요'],
];

// 긴급 연락 · 안전 안내 (v158 safetySheet 계승)
export const SAFETY_ITEMS = [
  ['이런 때는 바로 <a class="tel-link" href="tel:119">119</a>', '가슴 통증, 호흡 곤란, 의식 저하, 갑작스러운 마비·말이 어눌해짐, 큰 낙상이 있으면 운동을 멈추고 먼저 <a class="tel-link" href="tel:119">119</a>에 연락해 주세요.'],
  ['낙상 · 응급 대응', '넘어졌을 때는 바로 일으키지 말고 통증·움직임을 먼저 살피고, 머리를 부딪혔거나 걷지 못하면 의료기관 진료를 받으세요.'],
  ['고위험 고객 기준', '뇌졸중·파킨슨·골다공증·최근 수술 이력이 있으면 운동 강도와 자세를 낮춰 진행하고, 어지럼증·통증이 4점 이상이면 바로 멈춥니다.'],
  ['하지 않는 일', '똑똑쌤은 의료기관이 아니며 진단·처방·치료를 대신하지 않습니다. 약물 조절이나 병원 치료의 중단을 권하지 않습니다.'],
  /* v192 — 고객센터 번호 표기 통일(tel: 링크) */
  ['고객센터 연락처', '긴급 상황의 신고·진료가 먼저예요. 방문 변경·사고 접수 같은 안전 관련 문의는 고객센터 <a class="tel-link" href="tel:031-919-8577">031-919-8577</a>로 연락해 주세요.'],
];

export const FAQ = [
  { cat: '이용방법', q: '전화 상담은 안 되나요?', a: '전화 상담은 운영하지 않아요. 대부분의 문의는 카카오 채널로 가장 빠르게 답해 드리고, 통화가 필요한 내용은 상담팀 대화방에서 ‘전화로 답변받기’로 번호를 남겨 주시면 똑똑쌤 상담팀이 확인한 뒤 직접 전화드립니다. 방문 변경·사고 접수 같은 안전 관련 연락만 고객센터 031-919-8577로 받아요.' },
  { cat: '이용방법', q: '선생님과 직접 이야기할 수 있나요?', a: '네. 예약이 확정되면 앱 안 선생님 상담으로 담당 선생님과 직접 이야기해요. 예약 확정 전에는 카카오 채널이나 상담팀 대화방의 상담 신청으로 먼저 물어보세요. 개인 전화번호는 주고받지 않습니다.' },
  { cat: '가격·이용권', q: '첫 방문 평가는 정말 무료인가요?', a: '네. 신규 가입 시 무료 평가 쿠폰이 적용돼요(휴대폰 번호 기준 1회). 예약 확정 후 30일 이내에 40분 동안 움직임·근력·균형을 평가하고 목표를 상담합니다. 평가 후 계속할지는 본인이나 가족이 결정하시면 돼요.' },
  { cat: '이용방법', q: '어떤 준비물이 필요한가요?', a: '따로 준비하실 건 없어요. 편한 옷차림이면 충분하고, 운동 도구는 선생님이 가져갑니다. 의자 하나와 누울 공간만 있으면 돼요.' },
  { cat: '지역', q: '우리 지역도 방문하나요?', a: '고양시 일산동구·파주시를 서비스 지역으로 준비하고 있어요. 선생님 프로필 심사가 끝나면 예약·방문이 열려요. 덕양구·일산서구는 예약 오픈 안내를 신청하시면 열리는 즉시 알려드립니다.' },
  { cat: '가격·이용권', q: '가격이 궁금해요', a: '신규 가입 시 무료 평가 쿠폰(첫 방문 40분, 예약 확정 후 30일 이내)이 적용돼요. 방문 재활은 60분 90,000원이에요. 10회 이용권은 900,000원이고 10회를 모두 완주해 결제가 확정된 뒤 7일 뒤에 45,000P가 적립돼요(이용권 결제에 최대 30% 사용, 적립일로부터 12개월 유효). 방문 24시간 전까지 100% 환불돼요.' },
  { cat: '가격·이용권', q: '방문 재활 1회 금액에는 추가 비용이 있나요?', a: '회당 90,000원(VAT 포함) 외에 고객이 따로 내는 비용은 없어요. 이동비·주차비도 0원이고, 10회 이용권도 회당 90,000원으로 같아요.' },
  { cat: '가격·이용권', q: '포인트는 어떻게 적립되고 쓰나요?', a: '10회 이용권(900,000원)으로 10회 방문을 모두 완주하면 결제가 확정된 날로부터 7일 뒤에 45,000P(결제액의 5%)가 적립돼요. 1P=1원으로 이용권 결제에 결제액의 최대 30%까지 쓸 수 있고, 적립일로부터 12개월 뒤 소멸돼요(소멸 30일 전 안내). 현금으로 환급되지는 않아요.' },
  { cat: '취소·환불', q: '환불·취소는 어떻게 되나요?', a: '방문 24시간 전까지는 100% 환불돼요. 24시간 이내 취소·노쇼는 이용권 1회가 차감돼요. 선생님 사정으로 취소되면 전액 환불 또는 일정 변경을 선택하실 수 있어요.' },
  /* v192 — 보호자·동석·신원·리포트 FAQ 4종 (검색어 보호자·동석·신원·리포트가 0건이 되지 않게) */
  { cat: '이용방법', q: '가족·보호자가 어르신을 대신해 신청할 수 있나요?', a: '네. 자녀·배우자 등 가족·보호자가 어르신 대신 상담과 방문 신청을 남길 수 있어요. 상담팀 대화방의 상담 신청에서 ‘가족이 대신 신청’을 켜면 보호자 정보와 방문 대상자 정보를 나눠 적고, 방문 대상자 본인의 동의를 받았거나 의사표시가 어려운 경우 법정대리인·보호자로서 신청함을 확인해 주세요. 대리 신청도 진단·처방을 대신하지 않는 방문 운동·회복 관리 상담이에요.' },
  { cat: '이용방법', q: '방문 운동 때 가족·보호자가 함께 있어도 되나요?', a: '네. 방문 운동 때 가족·보호자 동석이 가능해요. 함께 계실 때는 운동 공간 2m를 비워 두고, 대상자 상태를 함께 알려 주시면 도움이 돼요. 동석을 원하시면 문의 내용에 미리 적어 주시면 선생님이 방문 전에 확인해요.' },
  { cat: '이용방법', q: '방문 당일 선생님 신원은 어떻게 확인하나요?', a: '방문하는 선생님은 앱의 선생님 소개 화면에서 프로필 사진·실명·국가면허(물리치료사·작업치료사) 배지와 경력 검증 표시를 확인할 수 있어요. 확인을 마친 선생님만 방문해요. 앱에 표시된 신원과 다른 사람이면 문을 열지 말고 카카오 채널이나 상담팀 대화방으로 알려 주세요.' },
  { cat: '이용방법', q: '가족 리포트는 어떻게 받고 철회하나요?', a: '방문 후 선생님이 남긴 방문 운동 일지와 자가 측정 기록을 보호자 리포트로 정리해 가족에게 공유할 수 있어요. 마이 탭의 ‘가족과 기록 공유’에서 공유 대상(본인·보호자·본인·보호자 함께)을 골라 요약을 복사해 보내면 되고, 보내지 않거나 공유를 그만두면 언제든 철회돼요. 공유한 요약은 30일 뒤 만료돼요.' },
];

/* v168 · 지역 FAQ·공지 본문은 활동 중 선생님 유무에 따라 달라진다(읽을 때 계산하는 getter) */
(function () {
  const faq = FAQ.find((f) => f.q === '우리 지역도 방문하나요?');
  if (faq) Object.defineProperty(faq, 'a', { get() { return REGION_FAQ_ANSWER(); }, enumerable: true, configurable: true });
})();

// 1분 자가 측정 — 낙상 위험 체크 (5문항 × 3지선다, 0~10점)
export const FALL_Q = [
  { q: '지난 1년 동안 넘어진 적이 있나요?', opts: [['없어요', 0], ['1번 있어요', 1], ['2번 이상 있어요', 2]] },
  { q: '의자에서 일어날 때 팔로 밀어야 하나요?', opts: [['팔 없이 일어나요', 0], ['가끔 팔을 써요', 1], ['항상 팔로 밀어요', 2]] },
  { q: '집 안에서 벽이나 가구를 짚고 걷나요?', opts: [['짚지 않아요', 0], ['가끔 짚어요', 1], ['자주 짚어요', 2]] },
  { q: '어지럼증을 자주 느끼나요?', opts: [['거의 없어요', 0], ['가끔 있어요', 1], ['자주 있어요', 2]] },
  { q: '계단을 오르내릴 때 난간이 꼭 필요한가요?', opts: [['필요 없어요', 0], ['있으면 편해요', 1], ['꼭 필요해요', 2]] },
];
export const FALL_LEVELS = [
  { max: 2, name: '낮음', desc: '지금처럼 근력을 유지하는 게 중요해요. 무료 평가에서 현재 상태를 정확히 확인해 보세요.' },
  { max: 5, name: '보통', desc: '낙상 위험이 조금씩 커지고 있어요. 하지 근력과 균형 훈련으로 충분히 낮출 수 있습니다.' },
  { max: 99, name: '높음', desc: '낙상 위험이 높은 편이에요. 집 안 동선 점검과 근력·균형 훈련을 서둘러 시작하시길 권합니다.' },
];

export const CHAIR = {
  seconds: 30,
  guide: '등받이 없는 의자에 앉아 30초 동안 완전히 일어났다 앉는 횟수를 셉니다. 일어날 때마다 화면의 버튼(또는 동그라미)을 한 손으로 누르며 세요. 어지럽거나 아프면 바로 멈추세요.',
  judge: (n) => (n >= 15 ? '하지 근력이 좋은 편이에요. 지금 수준을 유지하는 운동을 이어가세요.'
    : n >= 10 ? '평균 수준이에요. 조금만 더 훈련하면 계단과 외출이 훨씬 편해집니다.'
      : n >= 6 ? '하지 근력이 약한 편이에요. 낙상 예방을 위해 근력 훈련을 권합니다.'
        : '하지 근력이 많이 약해요. 무료 평가에서 안전한 운동 방법부터 확인하세요.'),
};

export const CHAT_QUICK = ['방문 시간 변경이 가능할까요?', '준비물이 있나요?', '통증이 있어요', '오늘 운동은 어떻게 하면 좋을까요?'];

/* ==========================================================================
   v161 — v158 에 있던 기능 복원용 공통 데이터
   ========================================================================== */
// 처음 안내(튜토리얼) — v158 튜토리얼 5단계를 v3 5탭에 맞춰 안내
export const TUTORIAL_STEPS = [
  { tab: '홈', icon: 'home', title: '홈에서 시작해요', body: '어떤 재활이 필요한지 고르면 맞는 선생님을 보여드리고, 1분 자가 측정으로 지금 상태를 숫자로 확인할 수 있어요.' },
  { tab: '찾기', icon: 'users', title: '선생님을 비교해요', body: '면허·경력 검증이 끝난 물리치료사·작업치료사만 활동해요. 이름·분야 검색과 지역·분야 필터로 찾고, 찜해 둘 수 있어요.' },
  { tab: '예약', icon: 'calendar', title: '날짜만 고르면 예약 요청', body: '신규 가입 시 무료 평가 쿠폰이 적용돼요. 1회 90,000원 · 10회 이용권 900,000원(완주 시 45,000P)이며, 예약·결제는 선생님 공개 후 열립니다. 지금은 상담만 받아요.' },
  { tab: '관리', icon: 'cal-check', title: '관리에서 일정과 기록을 한눈에', body: '관리 탭 위쪽에서 일정 | 기록을 오가요. 다음 방문 일정 변경·취소와 방문 운동 일지·평가·목표·자가 측정 기록을 보고, 보호자 리포트로 가족과 공유해요.' },
  { tab: '상담', icon: 'chat', title: '예약 확정 후 1:1 채팅', body: '예약이 확정되면 담당 선생님과 앱에서 직접 이야기해요. 확정 전에는 카카오 채널이나 상담 신청을 이용해 주세요.' },
];

// 쿠폰함·쿠폰 코드 (기기 저장 · v174)
// v174 — 쿠폰 코드 문자열을 앱 소스에 그대로 두지 않는다(화면·소스 공개 방지).
//   입력한 코드를 FNV-1a 32bit 해시로 바꿔 발급 쿠폰을 찾는다. 등록 동작은 이전과 같다.
const COUPON_DEFS_BY_HASH = {
  f67afdd3: { title: '환영 쿠폰', desc: '첫 예약에 5,000원 할인', amount: 5000 },
  '767ac161': { title: '똑똑쌤 체험 쿠폰', desc: '예약에 5,000원 할인', amount: 5000 },
};
export function couponCodeHash(raw) {
  const s = String(raw == null ? '' : raw).trim().toUpperCase().replace(/\s+/g, '');
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i += 1) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return ('0000000' + h.toString(16)).slice(-8);
}
export function couponDefOf(code) {
  const key = couponCodeHash(code);
  return Object.prototype.hasOwnProperty.call(COUPON_DEFS_BY_HASH, key) ? COUPON_DEFS_BY_HASH[key] : null;
}

// 방문 전 전자 동의서 5항목 — 필수 3 · 선택 2 (v158 consentSheet 계승)
export const CONSENT_ITEMS = [
  { key: 'service', required: true, title: '방문재활 서비스 안내 확인', body: '똑똑쌤은 의료기관이 아니며 진단·처방·치료를 대신하지 않는 1:1 방문 재활 운동·일상 기능 관리 서비스입니다.' },
  { key: 'safety', required: true, title: '안전·응급 대응 안내 확인', body: '운동 중 통증이 심하거나 어지럼증·가슴 통증·호흡 곤란이 있으면 바로 멈추고, 응급 상황이면 119에 연락합니다.' },
  { key: 'privacy', required: true, title: '개인정보 수집·이용 동의', body: '이름·휴대폰 번호·방문 주소·예약·상담 내역은 방문 일정 확인과 방문재활 안내에만 씁니다. 자가 측정·몸 상태 기록(불편감·움직임 범위·컨디션 등)은 이용자 참고 기록과 리포트에 쓰며, 카카오 로그인 시 닉네임·카카오 회원번호는 계정 연결에만 씁니다. 수술·진단 종류·시기·의사 주의사항 같은 건강 정보(민감정보)는 선택 입력이며 별도 선택 동의를 한 경우에만 처리해요(개인정보 처리방침 v1.2 · 2026.12.26 시행).' },
  { key: 'photo', required: false, title: '사진·방문 운동 일지 활용 동의', body: '선생님이 남긴 방문 운동 일지·운동 사진을 고객 화면에서 보고 가족과 공유할 수 있어요.' },
  { key: 'share', required: false, title: '보호자 리포트 공유 동의', body: '재평가 결과와 회차별 변화를 선택한 보호자에게 요약해 공유할 수 있어요.' },
];

// 불편한 곳(증상) 선택 — D6
export const SYMPTOMS = ['통증', '움직임 제한', '근력 저하', '보행 불편', '낙상 불안', '일상동작 어려움', '부종', '기타'];

// 예약 안심 옵션 — D13
export const SAFE_OPTIONS = [
  { key: 'observe', title: '실시간 참관 희망', badge: '추후 오픈 예정', desc: '영상 중계가 열리면 먼저 안내드려요. 지금은 희망만 등록해요.' },
  { key: 'recordShare', title: '방문 운동 일지·사진 공유 동의', badge: '매 회차 공유', desc: '선생님이 남긴 방문 운동 일지·사진·다음 계획을 고객 화면에서 봐요.' },
];

// 병원 통원 vs 똑똑쌤 (B6)
export const COMPARE_ROWS = [
  ['이동비', '교통·주차', '0원'],
  ['대기', '등록·대기', '없음'],
  ['동행', '고객 동행', '부담 없음'],
  ['평가 공유', '구두 설명', '매회 앱으로'],
  ['관리', '종이 제공', '관리 탭·리포트'],
];

// 알림 문구 미리보기 (G13 · 실제 발송 없음)
export const NOTIF_TEMPLATES = [
  { id: 'booking_received', label: '예약 요청', title: '[똑똑쌤] 예약 요청이 도착했어요', body: '[똑똑쌤] 예약 요청이 도착했어요. 담당 선생님 배정 후 다시 안내드려요.' },
  { id: 'booking_confirmed', label: '예약 확정', title: '[똑똑쌤] 예약 확정', body: '[똑똑쌤] 예약이 확정됐어요. 앱에서 담당 선생님과 채팅할 수 있어요.' },
  { id: 'booking_changed', label: '일정 변경', title: '[똑똑쌤] 일정 변경', body: '[똑똑쌤] 요청하신 일정으로 변경·확인 요청드려요. 앱에서 상태를 확인해 주세요.' },
  { id: 'visit_done', label: '방문 완료', title: '[똑똑쌤] 방문 완료', body: '[똑똑쌤] 오늘 방문 운동 일지가 관리 탭 기록에 올라왔어요.' },
];

// 후기 태그 (F9)
export const REVIEW_TAGS = ['친절해요', '꼼꼼해요', '설명이 쉬워요', '시간 약속을 잘 지켜요', '믿음이 가요'];

// 목표 프리셋 (F5 · v158 GOALS)
export const GOAL_PRESETS = ['혼자 서기', '화장실 가기', '계단 오르기', '산책 30분', '옷 입기', '식사하기'];

// 오늘의 운동 체크리스트 템플릿 (F7 · v158)
export const EXERCISE_CHECKS = ['앉은 자세에서 일어서기 10회 × 3세트', '발목 펌핑 20회 (다리 가볍게)', '지팡이 보행 10m × 2회', '무릎 펴기 15회 × 2세트', '어깨 움직임 운동 10분'];

// 보통 진료 과목·검색 추천어 (C2 · v191 젊은 정형외과 수요 단어 포함)
export const SEARCH_SUGGEST = ['회전근개', '무릎수술', '허리디스크', '어깨', '무릎', '뇌졸중', '보행'];

// 글자 크기 3단 (루트 폰트 스케일) — v229: 기본을 md 로 올려 sm 은 '작게' 옵션, md 가 '기본'
export const FONT_SCALES = [
  { id: 'sm', label: '작게' },
  { id: 'md', label: '기본' },
  { id: 'lg', label: '아주 크게' },
];

export const REPORT_ITEMS = [
  { k: '평가 기준', v: '움직임 · 근력 · 균형' },
  { k: '방문 운동 일지', v: '운동 내용 · 반응 · 다음 목표' },
  { k: '자가 측정', v: '측정 후 표시' },
  { k: '다음 계획', v: '재평가 결과에 따라 안내' },
];

// 공지사항 — 상시 안내(실제 고지).
export const NOTICES = [
  { pin: true, date: '2026.12.27', title: '첫 방문 평가는 휴대폰 번호당 1회 무료예요', body: '40분 동안 움직임·근력·균형과 집 안 동선을 살펴보고 목표를 함께 정해요. 예약 확정 후 30일 이내에 받을 수 있고, 이미 평가를 받으셨다면 방문 재활 1회(90,000원)부터 시작합니다.' },
  { pin: true, date: '2026.12.27', title: '방문 24시간 전까지 100% 환불', body: '방문 24시간 전까지는 전액 환불돼요. 24시간 이내 취소·노쇼는 이용권 1회가 차감돼요. 선생님 사정으로 취소되면 전액 환불 또는 일정 변경을 고르실 수 있어요.' },
  /* v212 — 계약·심사 전에는 현재형으로 단정하지 않는다: 결제는 심사 완료 후 오픈 예정(미래형) */
  { pin: true, date: '2026.12.27', title: '결제 수단 안내 · 예약이 열리면 이용할 수 있어요', body: '지금은 상담만 받고 있어요. 선생님이 합류하고 결제가 열리면 토스페이먼츠로 안전하게 결제하실 수 있어요. 현대카드는 카드사 심사 중으로, 국민·하나·BC·신한·삼성·롯데·농협·우리카드, 계좌이체, 간편결제(카카오·토스·네이버페이)를 이용하실 수 있어요.' },
  { pin: false, date: '2026.12.27', title: '10회 이용권 유효기간 90일 · 완주 시 45,000P', body: '10회 이용권(900,000원)은 결제일로부터 90일 안에 10회를 모두 마치면 45,000P를 적립해 드려요. 적립은 10회 완주·결제 확정 후 7일 뒤에 되고, 이용권 결제에 결제액의 최대 30%까지 쓸 수 있으며, 적립일로부터 12개월 뒤 소멸해요. 1회 이용권도 결제일로부터 90일 안에 방문을 완료해 주세요.' },
  { pin: false, date: '2026.12.27', title: '배상책임보험 · 가입 예정', body: '회사(똑똑쌤)가 일괄 가입할 예정이며, 보험 가입 후 활동을 시작합니다. 선생님 개인 가입은 필요 없어요.' },
  { pin: false, date: '2026.12.27', title: '덕양구·일산서구는 준비 중', body: '일산동구·파주에서 상담을 받고 있어요. 확인을 마친 선생님이 합류하면 예약·방문이 열려요. 덕양구·일산서구는 예약 오픈 안내를 남겨 주시면 예약이 열리는 즉시 알려드려요.' },
];

/* v168 · 지역 공지 본문도 활동 중 선생님 유무에 따라 달라진다 */
(function () {
  const notice = NOTICES.find((n) => n.title === '덕양구·일산서구는 준비 중');
  if (notice) Object.defineProperty(notice, 'body', { get() { return REGION_NOTICE_BODY(); }, enumerable: true, configurable: true });
})();

// 약관 요약 (이용약관 · 개인정보 처리방침 · 결제·환불)
export const TERMS = [
  { k: '서비스', v: '똑똑쌤은 물리치료사·작업치료사 국가면허와 경력을 확인하는 절차를 거친 선생님이 가정으로 방문해 1:1 재활 운동을 돕는 서비스예요. 의료기관이 아니며 진단·치료를 대신하지 않아요.' },
  { k: '이용 금액', v: '신규 가입 무료 평가 쿠폰(첫 방문 40분 · 신규 가입 시 적용 · 휴대폰 번호 기준 1회 · 예약 확정 후 30일 이내) · 방문 재활 1회 60분 90,000원(VAT 포함) · 10회 이용권 900,000원(VAT 포함, 완주 시 45,000P). 고객이 따로 더 내는 비용은 없어요.' },
  { k: '유효기간', v: '1회 이용권·10회 이용권은 결제일로부터 90일 이내에 사용해요. 신규 가입 무료 평가 쿠폰은 예약 확정 후 30일 이내에 사용할 수 있어요.' },
  { k: '포인트', v: '10회 이용권을 모두 완주해 결제가 확정된 날로부터 7일 뒤 결제액의 5%(45,000P)를 1P=1원으로 적립해요. 포인트는 이용권 결제에 결제액의 최대 30%까지 사용할 수 있고, 적립일로부터 12개월 뒤 소멸돼요(소멸 30일 전 안내). 현금 환급은 되지 않아요.' },
  { k: '취소·환불', v: '방문 24시간 전까지 100% 환불. 24시간 이내 취소·노쇼는 이용권 1회가 차감돼요. 선생님 사정으로 취소되면 전액 환불 또는 일정 변경.' },
  { k: '개인정보', v: '이름·휴대폰 번호·방문 주소·예약·상담 내역과 자가 측정·몸 상태 기록(불편감·움직임 범위·컨디션·낙상 위험·30초 의자 일어나기)은 예약 확인·방문 안내·운동 기록에만 사용해요. 수술·진단 종류, 시기, 의사 주의사항 같은 건강 정보(민감정보)는 선택 입력이며 별도 선택 동의를 한 경우에만 받아요 — 동의하지 않아도 상담·예약을 이용할 수 있어요. 가족 리포트 수신·공유 동의는 앱 내 설정 또는 고객센터 031-919-8577로 언제든 철회할 수 있어요. 개인정보 처리방침 v1.2(2026.12.26 시행)에서 전문을 확인할 수 있어요.' },
  { k: '고객센터', v: '가격·결제·환불·일정 문의는 카카오톡 채널 또는 상담팀 대화방의 상담 신청으로 받아요. 전화 상담은 운영하지 않으며, 문의를 남기시면 똑똑쌤 상담팀이 확인 후 전화드립니다.' },
];

/* ==========================================================================
   v223 — 절제된 타이포 모노그램 아바타 (유아틱 캐릭터 일러스트 전면 제거)
   · 사진(photo)이 있으면 원형 실사, 없으면 직종 머리글자 PT(물리치료사)/OT(작업치료사)
   · 볼 터치·만화 얼굴·파스텔 배경 0 — 병원/헬스케어 프로필 수준의 차분한 슬레이트
   ========================================================================== */
export function monogramOf(p) {
  const lic = String((p && p.license) || '');
  return /작업\s*치료/.test(lic) ? 'OT' : 'PT';
}
export function avatarHtml(p, opts) {
  const cls = (opts && opts.cls) || 'm223';
  const photo = (p && p.photo) ? String(p.photo) : '';
  const inner = photo
    ? `<img class="mimg223" src="${escHtml(photo)}" alt="" loading="lazy" decoding="async">`
    : `<span class="mtxt223">${monogramOf(p)}</span>`;
  return `<span class="${escHtml(cls)}" aria-hidden="true">${inner}</span>`;
}
/* 찾기 리스트 카드 한 줄 소개 — 승인 선생님은 실제 intro, 심사 중 자리는 분야 기준 안내 문구(가짜 경력 0) */
/* v226 — 카드 소개 1줄(≤18자)로 압축(01 §5-2-1 ‘소개 1줄’) */
export const FIELD_INTRO223 = {
  '뇌졸중·신경계': '보행·균형 회복 운동',
  '근골격계·수술 후': '수술 후 관절·근력 회복 운동',
  '노인·보행 재활': '보행·낙상 예방 운동 함께해요',
  '작업치료·일상생활': '일상 동작·상지 기능 회복 운동',
  '언어·연하치료': '언어·연하 회복 운동 함께해요',
  '소아 재활': '아이 발달에 맞춘 재활 운동',
};
export function partnerIntroLine223(p) {
  const intro = String((p && p.intro) || '').replace(/\s+/g, ' ').trim();
  if (intro) return intro.length > 58 ? intro.slice(0, 56) + '…' : intro;
  const f = (p && (p.field || p.fieldLabel)) || '';
  return FIELD_INTRO223[f] || '집으로 방문해 1:1 재활 운동을 함께해요';
}
