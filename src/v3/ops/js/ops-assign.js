/* ==========================================================================
   똑똑쌤 v253 — 운영 콘솔 '배정' 탭 + 접수 상세 시트
   · GET /api/intake/list?limit=100 (예약·문의 + 선생님 지원서)
   · POST /api/intake/status {kind, id, status} — 상태 변경(즉시 로컬 반영 후 재동기화)
   · 균등 분할 세그먼트: 전체 · 대기 · 확정 / 얕은 카드 → 탭 시 상세 바텀시트
   ========================================================================== */
(function () {
  'use strict';
  var OPS = window.OPS;
  if (!OPS) return;
  var esc = OPS.esc, icon = OPS.icon;

  function snippet(s, max) {
    var t = String(s || '').replace(/^\[[^\]]{1,16}\]\s*/, '').replace(/\s+/g, ' ').trim();
    if (t.length > (max || 44)) t = t.slice(0, (max || 44) - 1) + '…';
    return t;
  }
  OPS.snippet = snippet;

  OPS.intakeLine = function (it) {
    if (!it) return '';
    var bits = [];
    if (it.kind === 'teacher') {
      if (it.field) bits.push(it.field);
      /* v257 — careerYears(1~70 숫자) 우선, 없으면 career 문구 */
      var ct = OPS.careerTxt(it);
      if (ct) bits.push('경력 ' + ct);
      if (it.license) bits.push(String(it.license) + (it.licenseYear ? ' ' + it.licenseYear + '년' : ''));
      var ds = Array.isArray(it.districts) && it.districts.length ? it.districts : (it.region ? [it.region] : []);
      if (ds.length) bits.push(ds.slice(0, 2).join('·'));
      return bits.join(' · ');
    }
    if (it.passName) bits.push(it.passName);
    if (it.region) bits.push(it.region);
    var sn = snippet(it.symptoms || it.note || '', 40);
    if (sn) bits.push(sn);
    return bits.join(' · ');
  };

  OPS.intakeRowHtml = function (it) {
    if (!it) return '';
    var kc = OPS.kindChip(it);
    var sm = OPS.statusMeta(it.status);
    var at = it.receivedAt || it.updatedAt || '';
    return '<button class="op-row" type="button" data-open-intake="' + esc(it.id || '') + '" aria-label="' + esc((it.name || '') + ' ' + kc.label + ' ' + sm.label + ' 상세 보기') + '">'
      + '<span class="r-top"><span class="op-chip ' + kc.cls + '">' + esc(kc.label) + '</span>'
      + '<span class="r-name">' + esc(it.name || '이름 없음') + '</span>'
      + '<span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span></span>'
      + '<span class="r-line">' + esc(OPS.intakeLine(it) || '—') + '</span>'
      + '<span class="r-meta"><span>' + esc(OPS.fmtAtShort(at)) + '</span><span class="dot" aria-hidden="true"></span><span class="id">' + esc(it.id || '') + '</span></span>'
      + '</button>';
  };

  function segMatch(it, seg) {
    if (seg === 'all') return true;
    if (seg === 'wait') return OPS.isWaitStatus(it.status);
    if (seg === 'done') return OPS.isDoneStatus(it.status);
    return true;
  }

  OPS.assignHtml = function () {
    var st = OPS.state;
    var items = st.intake.items || [];
    var bookings = items.filter(function (it) { return it.kind !== 'teacher'; });
    var teachers = items.filter(function (it) { return it.kind === 'teacher'; });
    var cntAll = items.length;
    var cntWait = items.filter(function (it) { return OPS.isWaitStatus(it.status); }).length;
    var cntDone = items.filter(function (it) { return OPS.isDoneStatus(it.status); }).length;
    var seg = st.segAssign;
    if (['all', 'wait', 'done'].indexOf(seg) === -1) seg = 'all';
    var sub = items.length
      ? ('예약·문의 ' + bookings.length + '건 · 선생님 지원 ' + teachers.length + '건')
      : (st.intake.loading ? '불러오는 중' : '접수된 예약·문의와 선생님 지원');
    var html = OPS.headHtml('배정', sub, { refresh: true, loading: st.intake.loading });
    html += OPS.demoNoteHtml();
    html += OPS.bannerHtml();

    if (st.intake.loading && !items.length) { html += OPS.intakeLoadingHtml(); return html; }
    if (st.intake.error && !items.length) { html += OPS.intakeErrorHtml(st.intake.error); return html; }

    html += '<div class="op-seg" role="tablist" aria-label="배정 상태">'
      + segBtn('all', '전체', cntAll, seg) + segBtn('wait', '대기', cntWait, seg) + segBtn('done', '확정', cntDone, seg)
      + '</div>';

    var tItems = teachers.filter(function (it) { return segMatch(it, seg); });
    var bItems = bookings.filter(function (it) { return segMatch(it, seg); });

    if (!tItems.length && !bItems.length) {
      var et = seg === 'wait' ? '대기 중인 예약·문의가 없어요' : (seg === 'done' ? '확정된 예약이 없어요' : '아직 접수된 예약·문의가 없어요');
      var es = seg === 'wait' ? '새 예약·문의·선생님 지원이 들어오면 대기로 표시돼요.' : (seg === 'done' ? '선생님 배정과 확정을 마치면 여기에 모여요.' : '고객이 앱에서 예약·문의를 남기면 배정 탭에 표시돼요.');
      html += '<section class="op-sec"><div class="op-empty"><div class="e-ic">' + icon('calendar', { size: 24 }) + '</div><b>' + et + '</b><p>' + es + '</p></div></section>';
      return html;
    }
    if (st.intake.error) {
      html += '<div class="op-banner" role="alert">' + icon('alert', { size: 18 }) + '<span>새로고침하지 못했어요. ' + esc(OPS.errText(st.intake.error)) + '</span><button type="button" data-act="refresh">다시 시도</button></div>';
    }
    if (tItems.length) {
      html += '<section class="op-sec" aria-label="선생님 지원 심사">'
        + '<div class="op-sec-label"><span>선생님 지원 심사</span><span class="cnt">' + tItems.length + '건</span></div>'
        + '<div class="op-list">' + tItems.map(OPS.intakeRowHtml).join('') + '</div></section>';
    }
    if (bItems.length) {
      html += '<section class="op-sec" aria-label="예약·문의">'
        + '<div class="op-sec-label"><span>예약 · 문의</span><span class="cnt">' + bItems.length + '건</span></div>'
        + '<div class="op-list">' + bItems.map(OPS.intakeRowHtml).join('') + '</div></section>';
    }
    return html;
  };

  function segBtn(key, label, n, cur) {
    return '<button type="button" role="tab" data-seg-assign="' + key + '" aria-selected="' + (cur === key ? 'true' : 'false') + '">' + esc(label) + '<small>' + n + '</small></button>';
  }

  /* ---------- 접수 상세 시트 ---------- */
  function irow(k, vHtml) {
    return '<div class="op-irow"><span class="k">' + esc(k) + '</span><span class="v">' + vHtml + '</span></div>';
  }

  OPS.intakeSheetModel = function (id) {
    var it = OPS.findIntake(id);
    if (!it) return { title: '접수 상세', html: '<div class="op-empty" style="margin:0"><b>접수 건을 찾지 못했어요</b><p>목록을 새로고침해 주세요.</p></div>', foot: '' };
    var kc = OPS.kindChip(it);
    var sm = OPS.statusMeta(it.status);
    var digits = OPS.digits(it.phone || '');
    var phoneTxt = digits ? OPS.fmtPhone(digits) : (it.phoneMasked || '연락처 없음');
    var isT = it.kind === 'teacher';
    var html = '<div class="op-detail">';
    html += '<div class="d-chips"><span class="op-chip ' + kc.cls + '">' + esc(kc.label) + '</span>'
      + (it.passName && !isT ? '<span class="op-chip is-gray">' + esc(it.passName) + '</span>' : '')
      + '<span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span></div>';
    html += '<p class="d-sub">' + esc(OPS.fmtAtFull(it.receivedAt || it.updatedAt)) + ' 접수 · ' + esc(it.id || '') + '</p>';

    if (digits) {
      html += '<div class="op-phone-acts">'
        + '<a class="btn soft" href="tel:' + esc(digits) + '">' + icon('phone', { size: 18 }) + '전화 걸기</a>'
        + '<a class="btn line" href="sms:' + esc(digits) + '">' + icon('mail', { size: 18 }) + '문자 보내기</a>'
        + '</div>';
    }

    html += '<div class="op-info">';
    html += irow('연락처', esc(phoneTxt) + (it.phoneMasked && digits ? '<span class="sub">' + esc(it.phoneMasked) + '</span>' : ''));
    if (isT) {
      if (it.field) html += irow('분야', esc(it.field));
      /* v257 — 경력은 careerYears(숫자) 우선 표시 */
      var ct = OPS.careerTxt(it);
      if (ct) html += irow('경력', esc(ct));
      if (it.license) html += irow('면허', esc(String(it.license) + (it.licenseYear ? ' · ' + it.licenseYear + '년 취득' : '')) + (it.licenseNo ? '<span class="sub">면허번호 ' + esc(it.licenseNo) + '</span>' : ''));
      var ds = Array.isArray(it.districts) && it.districts.length ? it.districts.join(', ') : (it.region || '');
      if (ds) html += irow('활동 지역', esc(ds));
      if (Array.isArray(it.days) && it.days.length) html += irow('가능 요일', esc(it.days.join(' · ')) + (Array.isArray(it.times) && it.times.length ? '<span class="sub">' + esc(it.times.join(' · ')) + '</span>' : ''));
      if (Array.isArray(it.docs) && it.docs.length) html += irow('제출 서류', esc(it.docs.join(', ')) + '<span class="sub">' + it.docs.length + '종</span>');
      if (it.intro) html += irow('소개', esc(it.intro));
      if (it.transport) html += irow('이동 수단', esc(it.transport));
    } else {
      var when = [it.dateIso ? OPS.fmtDay(it.dateIso) + (it.time ? ' ' + it.time : '') : '', it.wishTime || ''].filter(Boolean).join(' · ');
      if (when) html += irow(it.dateIso ? '방문 일정' : '희망 일정', esc(when));
      if (it.region) html += irow('지역', esc(it.region));
      if (it.symptoms) html += irow('증상', esc(snippet(it.symptoms, 400)));
      if (it.note && String(it.note).trim() && String(it.note).trim() !== String(it.symptoms || '').trim()) html += irow('메모', esc(it.note));
      if (it.passName) html += irow('이용권', esc(it.passName));
      if (it.teacher) html += irow('배정 선생님', esc(it.teacher));
      if (it.memo) html += irow('운영 메모', esc(it.memo));
      if (it.localNo) html += irow('앱 예약번호', esc(it.localNo));
    }
    html += '</div>';

    /* 상태 변경 */
    var targets = isT ? OPS.TEACHER_TARGETS : OPS.BOOKING_TARGETS;
    html += '<div class="op-st-wrap"><h4>상태 변경</h4><div class="op-st-btns">';
    targets.forEach(function (t) {
      var busy = !!OPS.state.busy['intake:' + it.id + ':' + t.key];
      var on = String(it.status) === t.key;
      html += '<button class="op-stbtn' + (t.danger ? ' is-danger' : '') + '" type="button" data-set-status="' + t.key + '" aria-pressed="' + (on ? 'true' : 'false') + '"' + (busy ? ' disabled' : '') + '>' + esc(busy ? '처리 중…' : t.label) + '</button>';
    });
    html += '</div><p class="op-st-err" id="opsSheetErr" role="alert" hidden></p></div>';

    /* 이력 */
    var hist = Array.isArray(it.history) ? it.history.slice(-4).reverse() : [];
    if (hist.length) {
      html += '<div class="op-hist"><h4>처리 이력</h4><ul>' + hist.map(function (h) {
        var lbl = OPS.statusMeta(h.status).label;
        return '<li><time>' + esc(OPS.fmtAtShort(h.at)) + '</time><span>' + esc(lbl) + (h.by === 'customer' ? ' · 고객' : (h.by === 'admin' ? ' · 운영' : '')) + '</span></li>';
      }).join('') + '</ul></div>';
    }
    html += '</div>';
    return { title: it.name || '접수 상세', html: html, foot: '' };
  };
})();
