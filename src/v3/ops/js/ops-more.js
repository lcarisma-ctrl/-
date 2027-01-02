/* ==========================================================================
   똑똑쌤 v253 — 운영 콘솔 '더보기' 탭 + 하위 화면
   · 선생님 관리(승인 목록 · 등급·인증 배지 · 활동 지역 · 정기 스케줄 등록 현황)
   · 지역별 신청·모집 현황 · 후기 검수 · 공지사항 · 운영 지표 · 알림·문자 템플릿
   · 운영 스태프 · 정산 대장·포인트 원장 · 검증 도구 · 설정·역할 전환
   · 실서버 API 가 없는 항목은 '등록된 내역 없음' · '서버 연동 준비 중' 으로 정직하게 표시한다.
   ========================================================================== */
(function () {
  'use strict';
  var OPS = window.OPS;
  if (!OPS) return;
  var esc = OPS.esc, icon = OPS.icon;
  var NOTICE_KEY = 'ttokttok_ops_notices_v253';

  /* ---------- 공통 조각 ---------- */
  function subBar(title, sub) {
    return '<div class="op-bar"><button class="iconbtn" type="button" data-act="sub-back" aria-label="뒤로">' + icon('chev-left', { size: 23 }) + '</button><h1>' + esc(title) + '</h1></div>'
      + (sub ? '<p class="op-barsub">' + esc(sub) + '</p>' : '') + '<!--OPSSUB-->';
  }
  function secLabel(label, cnt) {
    return '<div class="op-sec-label"><span>' + esc(label) + '</span>' + (cnt != null ? '<span class="cnt">' + esc(String(cnt)) + '</span>' : '') + '</div>';
  }
  function emptyBox(ic, title, sub) {
    return '<div class="op-empty"><div class="e-ic">' + icon(ic, { size: 24 }) + '</div><b>' + esc(title) + '</b>' + (sub ? '<p>' + esc(sub) + '</p>' : '') + '</div>';
  }
  function noticeBox(html) {
    return '<div class="op-softbox">' + html + '</div>';
  }
  function infoCard(title, lines) {
    return '<div class="op-policy"><h3>' + esc(title) + '</h3><dl>' + lines.map(function (l) {
      return '<div class="prow"><dt>' + esc(l[0]) + '</dt><dd>' + l[1] + '</dd></div>';
    }).join('') + '</dl></div>';
  }
  OPS.emptyBox = emptyBox;

  function hasIntakeData() { return OPS.state.intake.loaded && !OPS.state.intake.error; }

  /* ---------- 지역 집계 ---------- */
  OPS.regionStats = function () {
    var st = OPS.state, items = st.intake.items || [];
    var map = {};
    function add(reg, key, n) {
      var r = String(reg || '').replace(/\s+/g, ' ').trim();
      if (!r) return;
      if (!map[r]) map[r] = { region: r, requests: 0, consults: 0, done: 0, teachers: 0, teacherNames: [] };
      map[r][key] += (n == null ? 1 : n);
    }
    items.forEach(function (it) {
      if (!it || it.kind !== 'booking') return;
      add(it.region, OPS.isConsult(it) ? 'consults' : 'requests');
      if (it.status === 'completed' || it.status === 'confirmed') add(it.region, 'done');
    });
    (st.teachers.items || []).forEach(function (t) {
      var ds = Array.isArray(t.districts) && t.districts.length ? t.districts : (t.region ? [t.region] : []);
      ds.forEach(function (d) { add(d, 'teachers'); });
    });
    var list = Object.keys(map).map(function (k) { return map[k]; });
    list.sort(function (a, b) { return (b.requests + b.consults) - (a.requests + a.consults) || b.teachers - a.teachers; });
    return list;
  };

  /* ---------- 더보기 탭 ---------- */
  OPS.moreHtml = function () {
    var st = OPS.state, d = OPS.derived();
    var html = OPS.headHtml('더보기', '운영 도구 · 선생님 관리 · 설정');
    html += OPS.demoNoteHtml();
    html += OPS.bannerHtml();

    var approvedTxt = st.teachers.loaded ? ('승인 ' + (st.teachers.items || []).length + '명') : (st.teachers.loading ? '불러오는 중' : '—');
    var teacherVal = approvedTxt + (hasIntakeData() ? ' · 심사 ' + d.pendingTeachers.length + '명' : '');
    var regions = hasIntakeData() ? OPS.regionStats().length : null;
    var reviewVal = st.reviews.loaded ? ('검수 대기 ' + d.reviewsPending.length + '건') : (st.reviews.loading ? '불러오는 중' : '—');
    var staffVal = st.staff.loaded ? ('스태프 ' + ((st.staff.items || []).filter(function (s) { return s && s.active; }).length) + '명') : '목록 보기';
    var rp = d.reviewsPending.length;
    var completedN = (st.intake.items || []).filter(function (it) { return it && it.kind === 'booking' && (it.status === 'completed' || it.status === 'done'); }).length;
    var completedVal = hasIntakeData() ? ('방문 완료 ' + completedN + '건') : '—';

    html += '<section class="op-sec" aria-label="운영 도구">'
      + secLabel('운영 도구')
      + '<div class="op-menu-card">'
      + OPS.menuRow('teacher', 'people', '선생님 관리', '승인 목록 · 등급·인증 배지 · 활동 지역 · 정기 스케줄', teacherVal, (d.pendingTeachers.length ? 'is-warn' : ''))
      + OPS.menuRow('region', 'pin', '지역별 신청 · 모집 현황', '지역별 신청 수 · 승인 선생님 활동 지역', regions != null ? (regions + '개 지역') : '—', '')
      + OPS.menuRow('reviews', 'star', '후기 검수', '방문 완료 후기 승인 · 거절', reviewVal, (rp ? 'is-warn' : ''))
      + OPS.menuRow('notice', 'megaphone', '공지사항 · 알림함', '운영 공지 남기기 · 오늘 리마인드 미리보기', '이 기기', '')
      + OPS.menuRow('metrics', 'chart', '운영 지표', '예약 진행 단계 · 매출 · 지역 수요', '', '')
      + OPS.menuRow('templates', 'bell', '알림 · 문자 템플릿', '문자 12종 · 카카오 알림톡 7종(검수 중)', '', '')
      + OPS.menuRow('staff', 'shield', '운영 스태프', '공동 관리자 목록 · 추가 · 권한 해제', staffVal, '')
      + OPS.menuRow('records', 'doc', '환자 기록 · 리포트', '방문 완료 예약 · 기록·리포트 공유 상태', completedVal, '')
      + OPS.menuRow('tools', 'wrench', '검증 도구', '연결 상태 · 운영 데이터 백업 · 감사 로그', '', '')
      + '</div></section>';

    html += '<section class="op-sec" aria-label="설정">'
      + secLabel('설정')
      + '<div class="op-menu-card">'
      + OPS.menuRow('settings', 'swap', '설정 · 역할 전환', '환자 · 선생님 · 운영 화면 전환 · 관리자 세션', '', '')
      + '</div></section>';

    html += '<section class="op-sec" aria-label="바로 가기">'
      + secLabel('바로 가기')
      + '<div class="op-menu-card">'
      + '<a class="op-menu-row" href="index.html?v=257"><span class="mic is-gray" aria-hidden="true">' + icon('home', { size: 19 }) + '</span><span class="m-txt"><b>환자 앱으로 돌아가기</b><span>똑똑쌤 환자·보호자 앱</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></a>'
      + '<a class="op-menu-row" href="#screen=tp-home"><span class="mic is-green" aria-hidden="true">' + icon('user', { size: 19 }) + '</span><span class="m-txt"><b>선생님 화면 보기</b><span>선생님 페이지 · 오늘·일정·환자·정산</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></a>'
      + '<button class="op-menu-row is-danger" type="button" data-act="logout"><span class="mic is-gray" aria-hidden="true">' + icon('logout', { size: 19 }) + '</span><span class="m-txt"><b>로그아웃</b><span>환자 앱과 같은 로그인 세션을 함께 지워요</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>'
      + '</div></section>';

    html += '<footer class="op-foot"><p class="ver">똑똑쌤 운영콘솔 ' + OPS.version + '</p>'
      + '<p class="note">똑똑쌤은 의료기관이 아니에요. 안내되는 영역은 의학적 진단·치료가 아닌 1:1 방문 재활 운동·일상 기능 관리예요.</p></footer>';
    return html;
  };

  /* ---------- 하위 화면 디스패치 ---------- */
  OPS.SUBS = ['teacher', 'region', 'reviews', 'notice', 'metrics', 'templates', 'staff', 'ledger', 'records', 'tools', 'settings'];
  OPS.subHtml = function (sub) {
    var html = '';
    if (sub === 'teacher') html = subTeacher();
    else if (sub === 'region') html = subRegion();
    else if (sub === 'reviews') html = subReviews();
    else if (sub === 'notice') html = subNotice();
    else if (sub === 'metrics') html = subMetrics();
    else if (sub === 'templates') html = subTemplates();
    else if (sub === 'staff') html = subStaff();
    else if (sub === 'ledger') html = subLedger();
    else if (sub === 'records') html = subRecords();
    else if (sub === 'tools') html = subTools();
    else if (sub === 'settings') html = subSettings();
    return String(html).replace('<!--OPSSUB-->', OPS.bannerHtml() + OPS.demoNoteHtml());
  };

  /* ---------- 1. 선생님 관리 ---------- */
  function subTeacher() {
    var st = OPS.state, d = OPS.derived();
    var ts = st.teachers;
    var tIntakes = (st.intake.items || []).filter(function (it) { return it && it.kind === 'teacher'; });
    var pending = tIntakes.filter(function (it) { return OPS.isWaitStatus(it.status); });
    var rejected = tIntakes.filter(function (it) { return it.status === 'rejected'; });
    var approvedTxt = ts.loaded ? String((ts.items || []).length) : (ts.loading ? '—' : '—');
    var html = subBar('선생님 관리', '승인 목록 · 등급·인증 배지 · 활동 지역 · 정기 스케줄');
    html += '<section class="op-sec" aria-label="선생님 요약"><div class="op-sum-card">'
      + '<div class="s-top"><b>선생님 현황</b>' + (ts.error ? '<span class="op-pill is-warn">목록 미연결</span>' : '<span class="op-pill is-blue">실서버 기준</span>') + '</div>'
      + '<div class="op-sum-grid">'
      + '<div class="c"><span>승인</span><b class="' + (ts.loaded && ts.items.length ? 'is-done' : 'is-zero') + '">' + esc(approvedTxt) + '명</b></div>'
      + '<div class="c"><span>심사 대기</span><b class="' + (pending.length ? 'is-done' : 'is-zero') + '">' + (hasIntakeData() ? pending.length + '명' : '—') + '</b></div>'
      + '<div class="c"><span>반려</span><b class="' + (rejected.length ? '' : 'is-zero') + '">' + (hasIntakeData() ? rejected.length + '명' : '—') + '</b></div>'
      + '</div></div></section>';

    /* 승인된 선생님 목록 (/api/teachers/approved) */
    html += '<section class="op-sec" aria-label="승인된 선생님">' + secLabel('승인된 선생님', ts.loaded ? (ts.items || []).length + '명' : '');
    if (ts.loading && !ts.items.length) html += '<div class="op-loading"><i></i><i></i><i></i><p>승인된 선생님을 불러오는 중이에요</p></div>';
    else if (ts.error && !ts.items.length) html += '<div class="op-error"><div class="e-ic">' + icon('alert', { size: 22 }) + '</div><b>승인 선생님 목록을 불러오지 못했어요</b><p>' + esc(OPS.errText(ts.error)) + '</p><button class="btn" type="button" data-act="reload-teachers">다시 시도</button></div>';
    else if (!ts.items.length) html += emptyBox('people', '승인된 선생님이 아직 없어요', '지원서를 승인하면 고객 앱 목록과 여기에 함께 표시돼요.');
    else {
      html += '<div class="op-list">' + ts.items.map(function (t) {
        var badges = [];
        if (t.licenseVerified === true || (t.verified && t.verified.license === 'verified')) badges.push('면허 확인');
        if (t.careerVerified === true || (t.verified && t.verified.career === 'verified')) badges.push('경력 확인');
        if (t.insuranceChecked === true || t.insuranceCovered === true) badges.push('보험 확인');
        if (t.grade && ({ standard: '일반 등급', verified: '인증 등급', master: '마스터 등급' })[String(t.grade)]) badges.push(({ standard: '일반 등급', verified: '인증 등급', master: '마스터 등급' })[String(t.grade)]);
        var ds = Array.isArray(t.districts) && t.districts.length ? t.districts.join('·') : (t.region || '');
        var ct = OPS.careerTxt(t);
        var line1 = [t.field, ct ? '경력 ' + ct : '', t.license].filter(Boolean).join(' · ');
        var line2 = [ds, Array.isArray(t.days) && t.days.length ? t.days.join('·') + '요일' : ''].filter(Boolean).join(' · ');
        return '<button class="op-row" type="button" data-open-teacher="' + esc(t.id || '') + '">'
          + '<span class="r-top"><span class="op-chip is-teacher">승인</span><span class="r-name">' + esc(t.name || '승인 선생님') + '</span>'
          + '<span class="op-status ' + (t.bookable === true ? 'is-done' : 'is-wait') + '">' + (t.bookable === true ? '예약 가능' : '활동 준비 중') + '</span></span>'
          + '<span class="r-line">' + esc(line1 || '—') + '</span>'
          + '<span class="r-meta"><span>' + esc(line2 || '활동 지역 미입력') + '</span></span>'
          + (badges.length ? '<span class="op-badges">' + badges.map(function (b) { return '<span class="op-pill is-gray">' + esc(b) + '</span>'; }).join('') + '</span>' : '')
          + '</button>';
      }).join('') + '</div>';
    }
    html += '</section>';

    /* 지원서 심사 (접수 → 승인·반려) */
    html += '<section class="op-sec" aria-label="지원서 심사">' + secLabel('지원서 심사', hasIntakeData() ? tIntakes.length + '건' : '');
    if (!hasIntakeData()) html += noticeBox('<b>지원서 목록을 불러올 수 없어요</b><p>배정 탭에서 접수 목록을 다시 불러와 주세요.</p>');
    else if (!tIntakes.length) html += emptyBox('file-check', '접수된 지원서가 없어요', '선생님이 지원서를 내면 여기와 배정 탭에 표시돼요.');
    else html += '<div class="op-list">' + tIntakes.slice(0, 8).map(OPS.intakeRowHtml).join('') + '</div>';
    html += '</section>';

    /* 활동 지역 — 승인된 선생님이 활동하는 지역만 */
    var regions = OPS.regionStats().filter(function (r) { return r.teachers > 0; });
    html += '<section class="op-sec" aria-label="활동 지역">' + secLabel('활동 지역', regions.length ? regions.length + '곳' : '');
    if (!regions.length) html += noticeBox('<b>표시할 활동 지역이 없어요</b><p>승인된 선생님이 활동 지역을 등록하면 여기에 모여요.</p>');
    else html += '<div class="op-pills">' + regions.slice(0, 12).map(function (r) {
      return '<span class="op-pill is-blue">' + esc(r.region) + ' · 선생님 ' + r.teachers + '명</span>';
    }).join('') + '</div>';
    html += '</section>';

    /* 정기 스케줄 등록 현황 — 서버 연동 준비 중(정직) */
    html += '<section class="op-sec" aria-label="정기 스케줄 등록 현황">' + secLabel('정기 스케줄 등록 현황')
      + noticeBox('<b>서버 연동 준비 중이에요</b><p>선생님이 선생님 앱에서 등록한 주간 반복 스케줄(요일·시간)이 이곳에 표시돼요. 지금은 등록된 정기 스케줄 내역이 없어요.</p>')
      + '</section>';

    /* 등급 · 인증 배지 기준(고정 정책) */
    html += '<section class="op-sec" aria-label="등급 기준">'
      + infoCard('등급 · 인증 배지 기준', [
        ['일반', '경력·활동 확인 후 기본 배정<small>회당 수당 70,000원</small>'],
        ['인증', '똑똑쌤 표준 평가·치료 교육 이수 + 경력 확인 · 상위 노출 우대<small>회당 수당 70,000원</small>'],
        ['마스터', '인증 조건 + 재방문·완주율 상위 · 최상위 노출 우대 · 우수 치료사 인센티브<small>회당 수당 70,000원 · 월 50,000원 인센티브</small>']
      ]) + '<div style="margin-top:10px">' + noticeBox('<b>대표 프로필 · 수당 파라미터 변경</b><p>고객 앱에 노출되는 대표 프로필과 요금·수당 파라미터 편집은 서버 설정 연동 준비 중이에요. 지금은 확정된 기준만 보여요.</p>') + '</div></section>';
    return html;
  }

  /* ---------- 2. 지역별 신청·모집 현황 ---------- */
  function subRegion() {
    var st = OPS.state;
    var list = hasIntakeData() ? OPS.regionStats() : [];
    var totalReq = list.reduce(function (n, r) { return n + r.requests + r.consults; }, 0);
    var demand = list.filter(function (r) { return (r.requests + r.consults) > 0; }).length;
    var need = list.filter(function (r) { return (r.requests + r.consults) > 0 && r.teachers === 0; }).length;
    var html = subBar('지역별 신청 · 모집 현황', '고객 예약·문의 지역과 승인 선생님 활동 지역을 기준으로 집계해요');
    html += '<section class="op-sec"><div class="op-sum-card"><div class="s-top"><b>지역 현황</b>'
      + (st.intake.error ? '<span class="op-pill is-warn">미연결</span>' : '<span class="op-pill is-blue">불러온 데이터 기준</span>') + '</div>'
      + '<div class="op-sum-grid">'
      + '<div class="c"><span>신청 있는 지역</span><b class="' + (demand ? 'is-done' : 'is-zero') + '">' + (hasIntakeData() ? demand + '곳' : '—') + '</b></div>'
      + '<div class="c"><span>예약·문의</span><b class="' + (totalReq ? '' : 'is-zero') + '">' + (hasIntakeData() ? totalReq + '건' : '—') + '</b></div>'
      + '<div class="c"><span>선생님 없는 지역</span><b class="' + (need ? 'is-done' : 'is-zero') + '">' + (hasIntakeData() ? need + '곳' : '—') + '</b></div>'
      + '</div></div></section>';
    if (!hasIntakeData()) { html += '<section class="op-sec">' + OPS.intakeErrorHtml(st.intake.error || 'network') + '</section>'; return html; }
    if (!list.length) {
      html += '<section class="op-sec">' + emptyBox('pin', '지역별 신청 내역이 없어요', '고객 예약·문의가 들어오면 지역별로 모여요.') + '</section>';
      return html;
    }
    html += '<section class="op-sec" aria-label="지역 목록">' + secLabel('지역 목록', list.length + '곳')
      + '<div class="op-list">' + list.map(function (r) {
        var sm = r.teachers > 0 ? { cls: 'is-done', label: '활동 선생님 ' + r.teachers + '명' } : { cls: 'is-wait', label: '모집 필요' };
        return '<div class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip is-gray">지역</span><span class="r-name">' + esc(r.region) + '</span><span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span></span>'
          + '<span class="r-line">예약 ' + r.requests + '건 · 상담·문의 ' + r.consults + '건 · 확정·방문 ' + r.done + '건</span></div>';
      }).join('') + '</div></section>';
    return html;
  }

  /* ---------- 3. 후기 검수 ---------- */
  OPS.setReviewStatus = function (id, status) {
    var key = 'review:' + id + ':' + status;
    if (OPS.state.busy[key]) return;
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 서버에는 반영되지 않아요.'); return; }
    OPS.state.busy[key] = true;
    OPS.render();
    OPS.apiPost('/api/reviews/status', { id: id, status: status }).then(function (x) {
      delete OPS.state.busy[key];
      if (x.status === 200 && x.body && x.body.ok === true) {
        (OPS.state.reviews.items || []).forEach(function (r) { if (r && r.id === id) r.status = status; });
        OPS.auditLog('후기 검수', id + ' · ' + ({ approved: '승인', rejected: '거절', pending: '대기' })[status]);
        OPS.toast('후기 상태를 바꿨어요 · ' + ({ approved: '승인', rejected: '거절', pending: '대기' })[status]);
        OPS.render();
      } else {
        OPS.toast(OPS.errText((x.body && x.body.error) || ('http_' + x.status)));
        OPS.render();
      }
    }).catch(function (err) { delete OPS.state.busy[key]; OPS.toast(OPS.errText((err && err.code) || 'network')); OPS.render(); });
  };

  function subReviews() {
    var st = OPS.state, rs = st.reviews;
    var seg = st.segReviews || 'wait';
    var items = rs.items || [];
    var cnt = { wait: 0, approved: 0, rejected: 0 };
    items.forEach(function (r) { var s = r.status || 'pending'; if (s === 'pending') cnt.wait += 1; else if (s === 'approved') cnt.approved += 1; else if (s === 'rejected') cnt.rejected += 1; });
    var html = subBar('후기 검수', '방문 완료 환자가 남긴 후기예요. 승인해야 환자 앱 선생님 소개에 표시돼요.');
    html += '<div class="op-seg" role="tablist" aria-label="후기 상태">'
      + '<button type="button" role="tab" data-seg-reviews="wait" aria-selected="' + (seg === 'wait') + '">대기<small>' + cnt.wait + '</small></button>'
      + '<button type="button" role="tab" data-seg-reviews="approved" aria-selected="' + (seg === 'approved') + '">승인<small>' + cnt.approved + '</small></button>'
      + '<button type="button" role="tab" data-seg-reviews="rejected" aria-selected="' + (seg === 'rejected') + '">거절<small>' + cnt.rejected + '</small></button>'
      + '</div>';
    if (rs.loading && !items.length) { html += '<section class="op-sec"><div class="op-loading"><i></i><i></i><i></i><p>후기를 불러오는 중이에요</p></div></section>'; return html; }
    if (rs.error && !items.length) {
      html += '<section class="op-sec"><div class="op-error"><div class="e-ic">' + icon('alert', { size: 22 }) + '</div><b>후기를 불러오지 못했어요</b><p>' + esc(OPS.errText(rs.error)) + '</p><button class="btn" type="button" data-act="reload-reviews">다시 시도</button></div></section>';
      return html;
    }
    var want = seg === 'wait' ? 'pending' : seg;
    var list = items.filter(function (r) { return (r.status || 'pending') === want; });
    if (!list.length) {
      html += '<section class="op-sec">' + emptyBox('star', seg === 'wait' ? '검수 대기 후기가 없어요' : (seg === 'approved' ? '승인한 후기가 없어요' : '거절한 후기가 없어요'), '방문 완료 환자가 후기를 남기면 여기에 표시돼요.') + '</section>';
      return html;
    }
    html += '<section class="op-sec" aria-label="후기 목록">' + secLabel('후기', list.length + '건') + '<div class="op-list">' + list.map(function (r) {
      var stars = '★'.repeat(Math.max(0, Math.min(5, Number(r.stars) || 0))) + '☆'.repeat(Math.max(0, 5 - Math.max(0, Math.min(5, Number(r.stars) || 0))));
      var busyA = !!OPS.state.busy['review:' + r.id + ':approved'];
      var busyR = !!OPS.state.busy['review:' + r.id + ':rejected'];
      return '<article class="op-row" style="cursor:default">'
        + '<span class="r-top"><span class="op-chip is-teacher">후기</span><span class="r-name">' + esc(r.maskedName || '환자') + '</span>'
        + '<span class="op-status ' + (r.status === 'approved' ? 'is-done' : (r.status === 'rejected' ? 'is-off' : 'is-wait')) + '">' + ({ approved: '승인', rejected: '거절', pending: '검수 대기' })[r.status || 'pending'] + '</span></span>'
        + '<span class="r-line" style="white-space:normal;display:block;color:var(--warn-ink);font-weight:700">' + esc(stars) + ' <span style="color:var(--cap);font-weight:600">· ' + esc(r.teacherName || '선생님 미지정') + '</span></span>'
        + '<span class="r-line" style="white-space:normal;display:block;color:var(--ink)">' + esc(r.text || '') + '</span>'
        + (Array.isArray(r.tags) && r.tags.length ? '<span class="r-meta"><span>#' + r.tags.map(esc).join(' #') + '</span></span>' : '')
        + '<span class="r-meta"><span>' + esc(OPS.fmtAtShort(r.at || '')) + '</span></span>'
        + '<span class="op-st-btns" style="margin-top:10px">'
        + '<button class="op-stbtn" type="button" data-review-set="approved" data-review-id="' + esc(r.id) + '" aria-pressed="' + (r.status === 'approved') + '"' + (busyA ? ' disabled' : '') + '>' + (busyA ? '처리 중…' : '승인') + '</button>'
        + '<button class="op-stbtn is-danger" type="button" data-review-set="rejected" data-review-id="' + esc(r.id) + '" aria-pressed="' + (r.status === 'rejected') + '"' + (busyR ? ' disabled' : '') + '>' + (busyR ? '처리 중…' : '거절') + '</button>'
        + (r.status && r.status !== 'pending' ? '<button class="op-stbtn" type="button" data-review-set="pending" data-review-id="' + esc(r.id) + '">대기로</button>' : '')
        + '</span></article>';
    }).join('') + '</div></section>';
    return html;
  }

  /* ---------- 4. 공지사항 · 알림함 ---------- */
  function readNotices() { try { var a = JSON.parse(window.localStorage.getItem(NOTICE_KEY) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; } }
  function writeNotices(a) { try { window.localStorage.setItem(NOTICE_KEY, JSON.stringify(a.slice(0, 30))); } catch (e) {} }
  OPS.saveNotice = function (title, body, audience) {
    var t = String(title || '').trim(), b = String(body || '').trim();
    if (t.length < 2) { OPS.toast('공지 제목을 2자 이상 적어 주세요.'); return false; }
    if (b.length < 2) { OPS.toast('공지 내용을 적어 주세요.'); return false; }
    var list = readNotices();
    list.unshift({ id: 'NT' + Date.now(), title: t.slice(0, 40), body: b.slice(0, 300), audience: audience || 'all', at: new Date().toISOString() });
    writeNotices(list);
    OPS.auditLog('공지 남김', t.slice(0, 30));
    OPS.render();
    OPS.toast('이 기기의 알림함에 공지를 남겼어요');
    return true;
  };
  OPS.deleteNotice = function (id) {
    writeNotices(readNotices().filter(function (n) { return n.id !== id; }));
    OPS.render();
    OPS.toast('공지를 지웠어요');
  };

  function subNotice() {
    var list = readNotices();
    var html = subBar('공지사항 · 알림함', '운영 공지를 이 기기에 남겨요. 실제 발송(문자·알림톡·앱 푸시)은 서버 연동 준비 중이에요.');
    html += '<section class="op-sec"><div class="op-softbox"><b>서버 발송 연동 준비 중</b><p>지금 남긴 공지는 이 기기에만 저장돼요. 고객·선생님 알림함으로 보내는 기능은 서버 발송 연동과 함께 열려요.</p></div></section>';
    html += '<section class="op-sec" aria-label="공지 쓰기"><div class="op-formcard">'
      + '<div class="op-field"><label for="opsNoticeTitle">제목</label><input id="opsNoticeTitle" type="text" maxlength="40" placeholder="예: 12월 방문 일정 안내"></div>'
      + '<div class="op-field"><label for="opsNoticeBody">내용</label><textarea id="opsNoticeBody" maxlength="300" placeholder="고객·선생님께 알릴 내용을 적어 주세요."></textarea></div>'
      + '<div class="op-field"><label for="opsNoticeAud">받는 사람</label><select id="opsNoticeAud"><option value="all">전체</option><option value="customer">고객</option><option value="teacher">선생님</option></select></div>'
      + '<button class="btn" type="button" data-act="notice-save" style="margin-top:12px;min-height:48px;border-radius:14px;font-weight:700">이 기기의 알림함에 남기기</button>'
      + '</div></section>';
    html += '<section class="op-sec" aria-label="남긴 공지">' + secLabel('남긴 공지', list.length + '건');
    if (!list.length) html += emptyBox('megaphone', '아직 남긴 공지가 없어요', '운영 공지를 남기면 여기에 쌓여요.');
    else html += '<div class="op-list">' + list.map(function (n) {
      return '<article class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip is-gray">' + esc(({ all: '전체', customer: '고객', teacher: '선생님' })[n.audience] || '전체') + '</span><span class="r-name">' + esc(n.title) + '</span></span>'
        + '<span class="r-line" style="white-space:normal;display:block">' + esc(n.body) + '</span>'
        + '<span class="r-meta"><span>' + esc(OPS.fmtAtShort(n.at)) + '</span><span class="dot" aria-hidden="true"></span><span>이 기기</span><button class="op-linkbtn" type="button" data-notice-del="' + esc(n.id) + '">지우기</button></span></article>';
    }).join('') + '</div>';
    html += '</section>';
    html += '<section class="op-sec" aria-label="오늘 리마인드 미리보기">' + secLabel('오늘 리마인드 미리보기')
      + noticeBox('<b>문자·알림톡 발송 연동 준비 중이에요</b><p>방문 D-1 안내 · 4주 재평가 · 최근 변경·취소 · 정산 확정·지급 예정 리마인드 문구는 발송 연동과 함께 이곳에 미리보기로 표시돼요.</p>')
      + '</section>';
    return html;
  }

  /* ---------- 5. 운영 지표 ---------- */
  function subMetrics() {
    var st = OPS.state;
    var d = OPS.derived();
    var bookings = d.bookings;
    var funnel = [
      ['접수', bookings.length],
      ['배정 완료', bookings.filter(function (b) { return ['assigned', 'confirmed', 'completed'].indexOf(b.status) >= 0; }).length],
      ['확정', bookings.filter(function (b) { return ['confirmed', 'completed'].indexOf(b.status) >= 0; }).length],
      ['방문 완료', bookings.filter(function (b) { return b.status === 'completed'; }).length]
    ];
    var maxN = Math.max.apply(null, funnel.map(function (f) { return f[1]; }).concat([1]));
    var html = subBar('운영 지표', '불러온 접수·결제 내역으로만 계산해요. 기간 필터·전환율 리포트는 서버 집계 연동 준비 중이에요.');
    if (!hasIntakeData()) { html += '<section class="op-sec">' + OPS.intakeErrorHtml(st.intake.error || 'network') + '</section>'; return html; }
    html += '<section class="op-sec" aria-label="예약 진행 단계"><div class="op-policy"><h3>예약 진행 단계</h3>'
      + '<dl>' + funnel.map(function (f) {
        return '<div class="prow"><dt>' + esc(f[0]) + '</dt><dd><b>' + f[1] + '건</b><span class="op-bar-track"><i style="width:' + Math.round((f[1] / maxN) * 100) + '%"></i></span></dd></div>';
      }).join('') + '</dl></div></section>';
    html += '<section class="op-sec" aria-label="매출">'
      + infoCard('결제 · 매출', [
        ['결제완료', '<b>' + (st.orders.loaded ? OPS.won(d.doneOrdersSum) + ' · ' + d.doneOrders.length + '건' : '—') + '</b>' + (st.orders.error ? '<small>결제 내역을 불러오지 못했어요</small>' : '<small>취소 전 결제 금액 합계</small>')],
        ['취소', st.orders.loaded ? (d.canceledOrders.length + '건') : '—'],
        ['오늘 결제', st.orders.loaded ? (d.todayOrdersDone.length + '건 · ' + OPS.won(d.todayOrdersSum)) : '—']
      ]) + '</section>';
    var regions = OPS.regionStats().filter(function (r) { return (r.requests + r.consults) > 0; }).slice(0, 5);
    html += '<section class="op-sec" aria-label="지역 수요">' + secLabel('지역 수요 상위', regions.length ? regions.length + '곳' : '')
      + (regions.length ? '<div class="op-list">' + regions.map(function (r) {
        return '<div class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip is-gray">지역</span><span class="r-name">' + esc(r.region) + '</span><span class="op-status ' + (r.teachers ? 'is-done' : 'is-wait') + '">' + (r.teachers ? '선생님 ' + r.teachers + '명' : '모집 필요') + '</span></span>'
          + '<span class="r-line">예약 ' + r.requests + '건 · 상담·문의 ' + r.consults + '건</span></div>';
      }).join('') + '</div>' : emptyBox('chart', '지역 수요가 아직 없어요', '예약·문의가 들어오면 지역별로 집계돼요.')) + '</section>';
    return html;
  }

  /* ---------- 6. 알림 · 문자 템플릿 ---------- */
  var SMS_LIST = [
    ['예약 접수(고객)', '고객'], ['선생님 배정(고객)', '고객'], ['방문 확정(고객)', '고객'], ['방문 확정(선생님)', '선생님'],
    ['일정 변경(고객)', '고객'], ['예약 취소(고객)', '고객'], ['채팅 알림(상대)', '상대'], ['신규 예약(관리자)', '운영'],
    ['선생님 심사 신청(관리자)', '운영'], ['취소 요청(관리자)', '운영'], ['방문 전날 안내(고객)', '고객'], ['상담 답변 등록(고객)', '고객']
  ];
  var TALK_LIST = [
    ['예약 접수', '예약이 접수될 때'], ['예약 확정', '예약이 확정될 때'], ['예약 변경', '일정이 바뀔 때'], ['예약 취소', '예약이 취소될 때'],
    ['방문 전날 안내', '방문 하루 전'], ['상담 답변 등록', '상담 답변이 등록될 때'], ['관리자 신규 접수', '새 접수·심사 신청이 들어올 때']
  ];
  function subTemplates() {
    var html = subBar('알림 · 문자 템플릿', '문자 12종 · 카카오 알림톡 7종. 실제 발송 연동은 서버 설정에 따라 이뤄져요.');
    html += '<section class="op-sec"><div class="op-softbox"><b>발송 상태</b><p>문자·알림톡 문안은 서버가 발송 시점에 채워 보내요. 카카오 알림톡 7종은 템플릿 검수가 끝나기 전까지 발송하지 않아요.</p></div></section>';
    html += '<section class="op-sec" aria-label="문자 12종">' + secLabel('보내는 문자 12종', '12종') + '<div class="op-list">' + SMS_LIST.map(function (s, i) {
      return '<div class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip is-gray">SMS ' + (i + 1) + '</span><span class="r-name">' + esc(s[0]) + '</span><span class="op-status is-blue">' + esc(s[1]) + '</span></span></div>';
    }).join('') + '</div></section>';
    html += '<section class="op-sec" aria-label="카카오 알림톡 7종">' + secLabel('카카오 알림톡 7종 (검수 중)', '7종') + '<div class="op-list">' + TALK_LIST.map(function (t, i) {
      return '<div class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip is-consult">알림톡 ' + (i + 1) + '</span><span class="r-name">' + esc(t[0]) + '</span><span class="op-status is-wait">검수 중</span></span><span class="r-line">' + esc(t[1]) + '</span></div>';
    }).join('') + '</div></section>';
    return html;
  }

  /* ---------- 7. 운영 스태프 ---------- */
  function subStaff() {
    var st = OPS.state, ss = st.staff;
    var owner = ss.owner || (ss.loaded ? { name: '대표', roleLabel: '대표', owner: true, active: true } : null);
    var staff = (ss.items || []);
    var activeN = staff.filter(function (s) { return s && s.active === true; }).length;
    var html = subBar('운영 스태프', '대표(오너)가 공동 관리자를 추가하면 그 번호로 로그인할 때 운영 콘솔이 열려요. 추가·해제는 대표만 할 수 있어요.');
    html += '<section class="op-sec"><div class="op-sum-card"><div class="s-top"><b>스태프 현황</b>'
      + (ss.error ? '<span class="op-pill is-warn">미연결</span>' : (ss.loaded ? '<span class="op-pill is-blue">실서버 기준</span>' : '<span class="op-pill is-gray">불러오는 중</span>')) + '</div>'
      + '<div class="op-sum-grid" style="grid-template-columns:repeat(2,minmax(0,1fr))">'
      + '<div class="c"><span>오너</span><b class="is-done">' + (ss.loaded ? ((ss.summary && ss.summary.ownerCount) || 1) : (ss.loading ? '—' : '—')) + '명</b></div>'
      + '<div class="c"><span>스태프</span><b class="' + (ss.loaded && activeN ? 'is-done' : 'is-zero') + '">' + (ss.loaded ? activeN + '명' : '—') + '</b></div>'
      + '</div></div></section>';
    if (ss.loading && !ss.loaded) { html += '<section class="op-sec"><div class="op-loading"><i></i><i></i><i></i><p>스태프 목록을 불러오는 중이에요</p></div></section>'; return html; }
    if (ss.error && !ss.loaded) {
      html += '<section class="op-sec"><div class="op-error"><div class="e-ic">' + icon('alert', { size: 22 }) + '</div><b>스태프 목록을 불러오지 못했어요</b><p>' + esc(OPS.errText(ss.error)) + '</p><button class="btn" type="button" data-act="reload-staff">다시 시도</button></div></section>';
      return html;
    }
    if (!ss.loaded) { html += '<section class="op-sec"><div class="op-loading"><i></i><i></i><i></i><p>스태프 목록을 불러오는 중이에요</p></div></section>'; return html; }
    html += '<section class="op-sec" aria-label="스태프 목록">' + secLabel('관리자 목록', (owner ? 1 : 0) + activeN + '명') + '<div class="op-list">';
    if (owner) {
      html += '<div class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip">오너</span><span class="r-name">' + esc(owner.name || '대표') + '</span><span class="op-status is-done">삭제 불가</span></span>'
        + '<span class="r-line">' + esc([owner.phoneMasked, owner.roleLabel || '대표', '오너'].filter(Boolean).join(' · ')) + '</span></div>';
    }
    staff.forEach(function (s) {
      var active = s && s.active === true;
      html += '<div class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip ' + (active ? 'is-teacher' : 'is-gray') + '">스태프</span><span class="r-name">' + esc((s && s.name) || '') + '</span>'
        + '<span class="op-status ' + (active ? 'is-done' : 'is-off') + '">' + (active ? '활성' : '해제됨') + '</span></span>'
        + '<span class="r-line">' + esc([s && s.phoneMasked, s && s.roleLabel, s && s.addedAt ? '추가 ' + OPS.fmtAtShort(s.addedAt) : ''].filter(Boolean).join(' · ')) + '</span>'
        + (active ? '<span class="op-st-btns" style="margin-top:10px"><button class="op-stbtn is-danger" type="button" data-staff-remove="' + esc(s.id || s.phone || '') + '">권한 해제</button></span>' : '')
        + '</div>';
    });
    html += '</div></section>';
    html += '<div class="op-pad" style="margin-top:12px"><button class="btn soft" type="button" data-act="staff-add" style="min-height:48px;border-radius:14px;font-weight:700">' + icon('plus', { size: 18 }) + '스태프 추가</button></div>';
    return html;
  }

  OPS.staffAddSubmit = function () {
    var nameEl = document.getElementById('opsStaffName');
    var phoneEl = document.getElementById('opsStaffPhone');
    var roleEl = document.getElementById('opsStaffRole');
    var name = String((nameEl && nameEl.value) || '').trim();
    var phone = OPS.normPhone((phoneEl && phoneEl.value) || '');
    var role = String((roleEl && roleEl.value) || '운영 스태프');
    if (name.length < 2) { OPS.setSheetError('이름을 2자 이상 적어 주세요.'); return; }
    if (!/^01[0-9]{8,9}$/.test(phone)) { OPS.setSheetError('전화번호를 다시 확인해 주세요.'); return; }
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 서버에는 반영되지 않아요.'); return; }
    if (OPS.state.busy['staff-add']) return;
    OPS.state.busy['staff-add'] = true;
    OPS.setSheetError('');
    var btn = document.getElementById('opsStaffAddSubmit');
    if (btn) { btn.disabled = true; btn.textContent = '추가하는 중…'; }
    OPS.apiPost('/api/admin/staff', { name: name, phone: phone, roleLabel: role }).then(function (x) {
      delete OPS.state.busy['staff-add'];
      if (x.status === 200 && x.body && x.body.ok === true) {
        OPS.auditLog('스태프 추가', name + ' · ' + role);
        OPS.closeSheet();
        OPS.toast('스태프를 추가했어요 · ' + name);
        OPS.loadStaff(true);
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      var msg = code === 'owner_only' || code === 'forbidden' ? '대표만 스태프를 추가할 수 있어요.'
        : code === 'already_exists' || code === 'duplicate' ? '이미 등록된 번호예요.'
          : OPS.errText(code);
      OPS.setSheetError(msg);
      if (btn) { btn.disabled = false; btn.textContent = '스태프 추가'; }
    }).catch(function (err) {
      delete OPS.state.busy['staff-add'];
      OPS.setSheetError(OPS.errText((err && err.code) || 'network'));
      if (btn) { btn.disabled = false; btn.textContent = '스태프 추가'; }
    });
  };

  OPS.staffRemoveConfirm = function (id) {
    var s = (OPS.state.staff.items || []).filter(function (x) { return x && (x.id === id || x.phone === id); })[0];
    if (!s) { OPS.setSheetError(OPS.errText('not_found')); return; }
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 서버에는 반영되지 않아요.'); return; }
    if (OPS.state.busy['staff-rm:' + id]) return;
    OPS.state.busy['staff-rm:' + id] = true;
    OPS.setSheetError('');
    var btn = document.getElementById('opsStaffRemoveConfirm');
    if (btn) { btn.disabled = true; btn.textContent = '해제하는 중…'; }
    OPS.apiDelete('/api/admin/staff', { id: s.id || id, phone: s.phone || undefined }).then(function (x) {
      delete OPS.state.busy['staff-rm:' + id];
      if (x.status === 200 && x.body && x.body.ok === true) {
        OPS.auditLog('스태프 권한 해제', (s.name || '') + ' · ' + id);
        OPS.closeSheet();
        OPS.toast('스태프 권한을 해제했어요 · ' + (s.name || ''));
        OPS.loadStaff(true);
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      OPS.setSheetError(code === 'owner_only' || code === 'forbidden' ? '대표만 스태프 권한을 해제할 수 있어요.' : OPS.errText(code));
      if (btn) { btn.disabled = false; btn.textContent = '권한 해제'; }
    }).catch(function (err) {
      delete OPS.state.busy['staff-rm:' + id];
      OPS.setSheetError(OPS.errText((err && err.code) || 'network'));
      if (btn) { btn.disabled = false; btn.textContent = '권한 해제'; }
    });
  };

  /* ---------- 8. 정산 대장 · 포인트 원장 ---------- */
  function subLedger() {
    var st = OPS.state, ps = st.points;
    var html = subBar('정산 대장 · 포인트 원장', '회차 완료 D+3 정산 확정 · 월 2회(15일·말일) 지급 기준');
    html += '<section class="op-sec">' + secLabel('정산 대장')
      + noticeBox('<b>서버 정산 원장 연동 준비 중이에요</b><p>지급 예정·정산 대기 회차는 서버 정산 원장과 연결되면 여기에 표시돼요. 지금은 표시할 정산 내역이 없어요.</p>')
      + '<div style="margin-top:10px">' + noticeBox('<b>예치금 대사 · 전자 위탁계약</b><p>선생님 적립액 100% 예치 원칙 대사와 전자 위탁계약 서명·보관 현황은 서버 연동 준비 중이에요.</p>') + '</div>'
      + '</section>';
    html += '<section class="op-sec">' + secLabel('포인트 원장', ps.loaded ? ((ps.ledger || []).length + '건') : '')
      + (ps.loading && !ps.loaded ? '<div class="op-loading"><i></i><i></i><i></i><p>포인트 원장을 불러오는 중이에요</p></div>'
        : ps.error ? '<div class="op-error"><div class="e-ic">' + icon('alert', { size: 22 }) + '</div><b>포인트 원장을 불러오지 못했어요</b><p>' + esc(OPS.errText(ps.error)) + '</p><button class="btn" type="button" data-act="reload-points">다시 시도</button></div>'
          : (ps.ledger || []).length ? ('<div class="op-sum-card" style="margin-bottom:10px"><div class="s-top"><b>포인트 잔액</b><span class="op-pill is-blue">실서버 기준</span></div>'
            + '<div class="op-osum" style="margin-top:10px"><div class="row big"><span>합계 잔액</span><b>' + esc((Number(ps.balance) || 0).toLocaleString('ko-KR')) + 'P</b></div></div></div>'
            + '<div class="op-list">' + ps.ledger.slice().reverse().slice(0, 30).map(function (p) {
              var amt = Number(p.amount) || 0;
              return '<div class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip ' + (amt >= 0 ? 'is-teacher' : 'is-refund') + '">' + esc(p.type === 'adjust' ? '조정' : (amt >= 0 ? '적립' : '사용')) + '</span><span class="r-name">' + esc((amt >= 0 ? '+' : '') + (amt).toLocaleString('ko-KR') + 'P') + '</span><span class="op-status is-gray">' + esc(OPS.fmtAtShort(p.at || '')) + '</span></span>'
                + '<span class="r-line">' + esc([p.reason, p.note].filter(Boolean).join(' · ') || '—') + '</span></div>';
            }).join('') + '</div>')
            : emptyBox('star', '포인트 내역이 없어요', '이용권 결제 적립·평가 보너스·조정 내역이 여기에 쌓여요.'));
    html += '</section>';
    html += OPS.policyCardHtml();
    return html;
  }

  /* ---------- 9. 검증 도구 ---------- */
  OPS.exportBackup = function () {
    var st = OPS.state;
    var data = {
      app: 'ttokttok-ops', version: OPS.version, exportedAt: new Date().toISOString(),
      intake: st.intake.items || [], orders: st.orders.items || [],
      staff: { owner: st.staff.owner, items: st.staff.items || [] },
      teachers: st.teachers.items || [], reviews: st.reviews.items || []
    };
    try {
      var blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = 'ttokttok-ops-backup-' + OPS.todayKey().replace(/-/g, '') + '.json';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { try { URL.revokeObjectURL(url); } catch (e) {} }, 2000);
      OPS.auditLog('백업 내려받기', '접수 ' + (st.intake.items || []).length + ' · 주문 ' + (st.orders.items || []).length + '건');
      OPS.toast('운영 데이터 백업 파일을 만들었어요');
    } catch (e) { OPS.toast('백업 파일을 만들지 못했어요'); }
  };
  OPS.clearAudit = function () {
    try { window.localStorage.removeItem(OPS.KEYS.audit); } catch (e) {}
    OPS.state.audit = [];
    OPS.render();
    OPS.toast('이 기기의 감사 로그를 비웠어요');
  };

  function subRecords() {
    var st = OPS.state;
    var items = (st.intake.items || []).filter(function (it) { return it && it.kind === 'booking' && (it.status === 'completed' || it.status === 'done'); });
    var html = subBar('환자 기록 · 리포트', '방문 완료 예약의 기록·평가·리포트 공유 상태를 한곳에서 봐요');
    html += '<section class="op-sec"><div class="op-softbox"><b>서버 기록 연동 준비 중이에요</b><p>환자 기록(2분 일지·평가·목표·리포트 공유 상태) 조회와 내보내기는 서버 기록 연동과 권한 확인·감사 로그 기록 뒤에 열려요. 지금은 방문 완료된 예약만 확인할 수 있어요.</p></div></section>';
    html += '<section class="op-sec">' + secLabel('방문 완료 예약', items.length + '건');
    if (!hasIntakeData()) html += noticeBox('<b>접수 목록을 불러올 수 없어요</b><p>배정 탭에서 접수 목록을 다시 불러와 주세요.</p>');
    else if (!items.length) html += emptyBox('doc', '방문 완료된 예약이 없어요', '방문 완료 처리된 예약이 생기면 여기에 표시돼요.');
    else html += '<div class="op-list">' + items.slice(0, 12).map(OPS.intakeRowHtml).join('') + '</div>';
    html += '</section>';
    return html;
  }

  function subTools() {
    var st = OPS.state, hs = st.health;
    var adm = OPS.adminSession();
    var adminTxt = adm ? ('관리자 세션 · ' + (adm.trust_until ? OPS.fmtAtFull(new Date(Number(adm.trust_until) * 1000).toISOString()) + '까지' : '유효')) : (OPS.isDemo() ? '시연 모드' : '세션 없음');
    var html = subBar('검증 도구', '연결 상태 · 운영 데이터 백업 · 이 기기 감사 로그');
    html += '<section class="op-sec">' + secLabel('서버 연결 상태')
      + (hs.loading && !hs.loaded ? '<div class="op-loading"><i></i><i></i><i></i><p>서버 상태를 확인하는 중이에요</p></div>'
        : hs.error ? '<div class="op-error"><div class="e-ic">' + icon('alert', { size: 22 }) + '</div><b>서버 상태를 확인하지 못했어요</b><p>' + esc(OPS.errText(hs.error)) + '</p><button class="btn" type="button" data-act="reload-health">다시 시도</button></div>'
          : infoCard('중계 서버', [
            ['상태', OPS.isDemo() ? '<b>시연 모드</b><small>실제 서버에 연결하지 않아요</small>' : ('<b>연결됨</b><small>버전 ' + esc(hs.data && hs.data.version || '—') + ' · ' + esc(hs.data && hs.data.time || '') + '</small>')],
            ['결제', hs.data && hs.data.pay && hs.data.pay.enabled ? '<b>사용 중</b><small>토스페이먼츠 키 설정됨</small>' : '<b>꺼짐</b><small>결제 설정이 확인되지 않았어요</small>'],
            ['문자', '<b>' + esc(String((hs.data && hs.data.today_sent) != null ? hs.data.today_sent : 0)) + ' / ' + esc(String((hs.data && hs.data.daily_cap) != null ? hs.data.daily_cap : 0)) + '</b><small>오늘 발송 / 하루 한도</small>']
          ]))
      + '</section>';
    html += '<section class="op-sec">' + secLabel('운영 데이터 백업')
      + '<div class="op-policy"><h3>이 기기로 내려받기</h3><p class="op-pnote">불러온 접수 ' + (st.intake.items || []).length + '건 · 결제 ' + (st.orders.items || []).length + '건 · 선생님 ' + (st.teachers.items || []).length + '명 · 후기 ' + (st.reviews.items || []).length + '건을 JSON 파일 하나로 내려받아요.</p>'
      + '<button class="btn soft" type="button" data-act="export-json" style="margin-top:12px;min-height:48px;border-radius:14px;font-weight:700">' + icon('download', { size: 18 }) + '운영 데이터 백업(JSON)</button></div></section>';
    html += '<section class="op-sec">' + secLabel('이 기기 감사 로그')
      + '<div class="op-softbox"><b>' + esc(adminTxt) + '</b><p>상태 변경·환불·스태프 변경 같은 운영 조치를 이 기기에 최근 60건까지 기록해요.</p></div>';
    var logs = OPS.readAudit();
    if (!logs.length) html += '<div style="margin-top:10px">' + emptyBox('doc', '아직 기록이 없어요', '상태 변경·환불 같은 조치를 하면 여기에 남아요.') + '</div>';
    else html += '<div class="op-list" style="margin-top:10px">' + logs.slice(0, 12).map(function (l) {
      return '<div class="op-row" style="cursor:default"><span class="r-top"><span class="op-chip is-gray">' + esc(l.action) + '</span><span class="op-status is-gray">' + esc(OPS.fmtAtShort(l.at)) + '</span></span><span class="r-line" style="white-space:normal;display:block">' + esc(l.detail) + '</span></div>';
    }).join('') + '</div>';
    if (logs.length) html += '<div class="op-pad" style="margin-top:10px"><button class="btn line" type="button" data-act="audit-clear" style="min-height:46px;border-radius:14px;font-weight:700">이 기기의 감사 로그 비우기</button></div>';
    html += '</section>';
    html += '<section class="op-sec">' + secLabel('환자 앱 점검') + '<div class="op-menu-card">'
      + '<a class="op-menu-row" href="index.html?v=257"><span class="mic is-gray" aria-hidden="true">' + icon('home', { size: 19 }) + '</span><span class="m-txt"><b>환자 앱 홈 미리보기</b><span>홈 상태 카드 · 로딩 표시는 환자 앱에서 확인해요</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></a>'
      + '</div></section>';
    return html;
  }

  /* ---------- 10. 설정 · 역할 전환 ---------- */
  function subSettings() {
    var adm = OPS.adminSession();
    var phone = adm && adm.phone ? OPS.fmtPhone(adm.phone) : '';
    var html = subBar('설정 · 역할 전환', '환자 앱과 같은 로그인 세션을 써요(ttokttok_auth_session_v1 · ttokttok_admin_session_v1)');
    html += '<section class="op-sec">' + secLabel('역할 전환')
      + '<div class="op-roleswitch" role="tablist" aria-label="역할 전환">'
      + '<a role="tab" aria-selected="false" href="index.html?v=257">' + icon('user', { size: 18 }) + '<span>환자</span></a>'
      + '<a role="tab" aria-selected="false" href="#screen=tp-home">' + icon('file-check', { size: 18 }) + '<span>선생님</span></a>'
      + '<button role="tab" aria-selected="true" type="button" disabled>' + icon('shield', { size: 18 }) + '<span>운영</span></button>'
      + '</div>'
      + '<p style="margin:8px 24px 0;font-size:var(--fs-12);font-weight:var(--fw-sb);color:var(--cap)">지금은 운영(관리자) 화면이에요. 환자·선생님 화면으로 옮겨도 로그인은 그대로 유지돼요.</p>'
      + '</section>';
    html += '<section class="op-sec">' + secLabel('관리자 세션') + '<div class="op-menu-card">'
      + '<div class="op-menu-row" style="cursor:default"><span class="mic" aria-hidden="true">' + icon('shield', { size: 19 }) + '</span><span class="m-txt"><b>관리자 인증</b><span>' + esc(phone ? phone + ' · 로그인됨' : (OPS.isDemo() ? '시연 모드' : '세션 확인 필요')) + '</span></span>'
      + '<span class="val">' + (adm && adm.trust_until ? esc(OPS.fmtAtFull(new Date(Number(adm.trust_until) * 1000).toISOString()).slice(0, 10) + '까지') : (OPS.isDemo() ? '시연' : '—')) + '</span></div>'
      + '<button class="op-menu-row" type="button" data-act="refresh"><span class="mic is-gray" aria-hidden="true">' + icon('refresh', { size: 19 }) + '</span><span class="m-txt"><b>데이터 새로고침</b><span>접수·결제·후기·선생님 목록을 다시 불러와요</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>'
      + '<button class="op-menu-row is-danger" type="button" data-act="logout"><span class="mic is-gray" aria-hidden="true">' + icon('logout', { size: 19 }) + '</span><span class="m-txt"><b>로그아웃</b><span>환자 앱과 같은 로그인 세션을 함께 지워요</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>'
      + '</div></section>';
    html += '<footer class="op-foot"><p class="ver">똑똑쌤 운영콘솔 ' + OPS.version + '</p>'
      + '<p class="note">똑똑쌤 · 대표 임현수 · 사업자등록번호 225-05-54959 · 통신판매업 신고 제2026-경기파주-4962호</p></footer>';
    return html;
  }

  /* ---------- 시트 모델: 승인 선생님 상세 · 스태프 추가/해제 ---------- */
  OPS.approvedTeacherSheetModel = function (id) {
    var t = (OPS.state.teachers.items || []).filter(function (x) { return x && String(x.id) === String(id); })[0];
    if (!t) return { title: '선생님 상세', html: '<div class="op-empty" style="margin:0"><b>선생님을 찾지 못했어요</b></div>', foot: '' };
    var ds = Array.isArray(t.districts) && t.districts.length ? t.districts.join(', ') : (t.region || '—');
    function r(k, v) { return '<div class="op-irow"><span class="k">' + esc(k) + '</span><span class="v">' + v + '</span></div>'; }
    var html = '<div class="op-detail"><div class="d-chips"><span class="op-chip is-teacher">승인 선생님</span>'
      + '<span class="op-status ' + (t.bookable === true ? 'is-done' : 'is-wait') + '">' + (t.bookable === true ? '예약 가능' : '활동 준비 중') + '</span></div>'
      + '<p class="d-sub">' + esc(t.id || '') + '</p><div class="op-info">'
      + r('이름', esc(t.name || '승인 선생님'))
      + r('면허', esc(t.license || '—'))
      + r('분야', esc(t.field || '—'))
      + r('경력', esc(OPS.careerTxt(t) || '—'))
      + r('활동 지역', esc(ds))
      + r('가능 요일', esc(Array.isArray(t.days) && t.days.length ? t.days.join(' · ') : '—'))
      + r('소개', esc(t.intro || '—'))
      + r('확인 상태', [t.licenseVerified ? '면허 확인' : '', t.careerVerified ? '경력 확인' : '', (t.insuranceChecked || t.insuranceCovered) ? '보험 확인' : ''].filter(Boolean).join(' · ') || '확인 정보 없음')
      + '</div></div>';
    return { title: t.name || '승인 선생님', html: html, foot: '' };
  };

  OPS.staffAddSheetModel = function () {
    var html = '<div class="op-detail">'
      + '<p class="d-sub">추가한 번호로 문자 인증을 하면 운영 콘솔이 열려요. 대표(오너)만 추가할 수 있어요.</p>'
      + '<div class="op-field" style="margin-top:14px"><label for="opsStaffName">이름</label><input id="opsStaffName" type="text" maxlength="20" placeholder="예: 김하늘" autocomplete="off"></div>'
      + '<div class="op-field"><label for="opsStaffPhone">휴대폰 번호</label><input id="opsStaffPhone" type="tel" inputmode="numeric" maxlength="13" placeholder="010-0000-0000" autocomplete="off"></div>'
      + '<div class="op-field"><label for="opsStaffRole">역할</label><select id="opsStaffRole"><option value="운영 스태프">운영 스태프</option><option value="CS·배정">CS·배정</option><option value="정산">정산</option></select></div>'
      + '<p class="op-st-err" id="opsSheetErr" role="alert" hidden></p></div>';
    var foot = '<button class="btn" type="button" id="opsStaffAddSubmit" data-act="staff-add-submit">스태프 추가</button>';
    return { title: '스태프 추가', html: html, foot: foot };
  };

  OPS.staffRemoveSheetModel = function (id) {
    var s = (OPS.state.staff.items || []).filter(function (x) { return x && (x.id === id || x.phone === id); })[0];
    if (!s) return { title: '스태프 권한 해제', html: '<div class="op-empty" style="margin:0"><b>스태프를 찾지 못했어요</b></div>', foot: '' };
    var html = '<div class="op-detail"><div class="op-warnbox"><b>' + icon('alert', { size: 18 }) + '스태프 권한을 해제할까요?</b>'
      + '<p>' + esc(s.name || '') + ' 님은 이 번호로 더 이상 운영 콘솔에 로그인할 수 없어요. 다시 추가하면 권한이 돌아와요.</p></div>'
      + '<div class="op-osum"><div class="row"><span>이름</span><b>' + esc(s.name || '—') + '</b></div><div class="row"><span>번호</span><b>' + esc(s.phoneMasked || '—') + '</b></div><div class="row"><span>역할</span><b>' + esc(s.roleLabel || '—') + '</b></div></div>'
      + '<p class="op-st-err" id="opsSheetErr" role="alert" hidden></p></div>';
    var foot = '<button class="btn danger" type="button" id="opsStaffRemoveConfirm" data-act="staff-remove-confirm" data-staff="' + esc(id) + '">권한 해제</button>';
    return { title: '스태프 권한 해제', html: html, foot: foot };
  };
})();
