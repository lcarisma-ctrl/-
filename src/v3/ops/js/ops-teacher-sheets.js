/* ==========================================================================
   똑똑쌤 v256 — 선생님 페이지 시트(2단계 허브) + 알림함 · 보호자 리포트: 환자 상세 · 일지 · 평가 · 1:1 메시지 · 고정/정기 스케줄 · 안내
   · 환자 상세 시트: 환자 정보 · 방문 일지 보기/2분 일지 작성 · 평가 눈금 슬라이더 · 고정 스케줄 · 1:1 메시지
   · 저장은 실제 relay API(POST /api/records · POST /api/chat/messages)로만 한다 — 성공 응답을 받았을 때만 반영
   · 고정/정기 스케줄은 서버 API가 없어 이 기기에만 저장한다(정직 안내)
   ========================================================================== */
(function () {
  'use strict';
  var W = window, D = document, OPS = W.OPS;
  if (!OPS) return;
  var esc = OPS.esc, icon = OPS.icon;

  var DAYS = ['월', '화', '수', '목', '금', '토', '일'];
  var TIMES = ['오전', '오후', '저녁'];
  var ACTS = ['걷기', '계단', '일어서기', '옷 입기', '목욕', '식사'];
  var FOCUS = ['근력', '균형', '보행', '일상동작', '가동범위'];
  var SCORES = [
    ['pain', '통증'], ['motion', '움직임'], ['balance', '균형'], ['adl', '일상동작']
  ];

  function backToPatient(patientKey, name) {
    if (!patientKey) return '';
    return '<button class="tp-back" type="button" data-tp-open="patient" data-tp-id="' + esc(patientKey) + '">'
      + icon('chev-left', { size: 16 }) + esc(name || '환자') + ' 상세로</button>';
  }
  function errBox(msg) {
    return '<p class="op-st-err" id="opsSheetErr" role="alert"' + (msg ? '' : ' hidden') + '>' + esc(msg || '') + '</p>';
  }
  function irow(k, vHtml) {
    return '<div class="op-irow"><span class="k">' + esc(k) + '</span><span class="v">' + vHtml + '</span></div>';
  }
  function nameOf(bk) { return (bk && bk.name) || '환자'; }
  function patientKeyOf(bk) { return bk ? OPS.tpPatientKey(bk) : ''; }

  function scoreLabel(k) {
    for (var i = 0; i < SCORES.length; i += 1) if (SCORES[i][0] === k) return SCORES[i][1];
    return k;
  }

  /* ============================ 1) 환자 상세 ============================ */
  function patientSheet(patientKey) {
    var p = OPS.tpPatientByKey(patientKey);
    if (!p) {
      return { title: '환자 상세', html: '<div class="op-empty" style="margin:0"><b>환자 정보를 찾지 못했어요</b><p>목록을 새로고침해 주세요.</p></div>', foot: '' };
    }
    var today = OPS.todayKey();
    var visits = p.bookings.slice().sort(function (a, b) { return String(b.dateIso || b.receivedAt || '').localeCompare(String(a.dateIso || a.receivedAt || '')); });
    var target = null;
    /* 오늘 방문이 있으면 오늘 방문(가장 늦은 시간) → 없으면 가장 가까운 예정 방문 → 없으면 가장 최근 방문 완료 → 없으면 최근 방문 */
    for (var t0 = 0; t0 < visits.length; t0 += 1) {
      var kt = OPS.tpStatusKey(visits[t0]);
      if (String(visits[t0].dateIso || '') === today && (kt === 'confirmed' || kt === 'assigned' || kt === 'completed' || kt === 'done')) {
        if (!target || String(visits[t0].time || '') > String(target.time || '')) target = visits[t0];
      }
    }
    if (!target) {
      for (var i = 0; i < visits.length; i += 1) {
        var k = OPS.tpStatusKey(visits[i]);
        if ((k === 'confirmed' || k === 'assigned') && visits[i].dateIso && String(visits[i].dateIso) >= today) {
          if (!target || String(visits[i].dateIso) + String(visits[i].time || '') < String(target.dateIso) + String(target.time || '')) target = visits[i];
        }
      }
    }
    if (!target) {
      for (var j = 0; j < visits.length; j += 1) { var k2 = OPS.tpStatusKey(visits[j]); if (k2 === 'completed' || k2 === 'done') { target = visits[j]; break; } }
    }
    if (!target) target = visits[0] || null;
    var tid = target ? target.id : '';
    var latest = visits[0] || {};
    var pendingBk = null;
    for (var m = 0; m < visits.length; m += 1) { var k3 = OPS.tpStatusKey(visits[m]); if (k3 === 'received' || k3 === 'contacted' || k3 === 'rescheduled' || k3 === 'requested') { pendingBk = visits[m]; break; } }
    var tKey = OPS.tpStatusKey(target);

    var html = '<div class="op-detail tp-patient">';
    html += '<div class="d-chips">';
    if (p.region) html += '<span class="op-chip is-gray">' + esc(p.region) + '</span>';
    if (p.passName) html += '<span class="op-chip">' + esc(p.passName) + '</span>';
    if (target) { var sm0 = OPS.tpStatusMeta(tKey); html += '<span class="op-status ' + sm0.cls + '">' + esc(sm0.label) + '</span>'; }
    html += '</div>';
    html += '<p class="d-sub">' + esc(p.name) + ' 님 · 방문 ' + p.total + '회 · 완료 ' + p.done + '회</p>';

    if (pendingBk) {
      html += '<div class="tp-acts tp-acts-sheet">'
        + '<button class="tp-btn pri" type="button" data-tp-act="accept" data-id="' + esc(pendingBk.id) + '">' + icon('check', { size: 16 }) + '수락</button>'
        + '<button class="tp-btn" type="button" data-tp-act="reject" data-id="' + esc(pendingBk.id) + '">거절</button>'
        + '</div>';
    }

    html += '<div class="op-info">';
    html += irow('연락처', esc(p.phoneMasked || '—'));
    html += irow('방문 지역', esc(p.region || '—'));
    if (latest.symptoms) html += irow('증상', esc(latest.symptoms));
    html += irow('이용권', esc(p.passName || '—'));
    html += irow('다음 방문', p.next ? esc(OPS.tpShortDay(p.next.dateIso) + ' ' + (p.next.time || '')) : '예정 없음');
    html += '</div>';

    /* 방문 목록 */
    html += '<div class="tp-visits"><h4>방문 기록 (' + visits.length + ')</h4><ul>';
    visits.forEach(function (bk) {
      var k = OPS.tpStatusKey(bk), sm = OPS.tpStatusMeta(k);
      var when = bk.dateIso ? (OPS.tpShortDay(bk.dateIso) + ' ' + (bk.time || '')) : (bk.wishTime || '일정 미정');
      html += '<li><span class="tp-vwhen-t">' + esc(when) + '</span><span class="tp-vpass">' + esc(bk.passName || '') + '</span><span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span></li>';
    });
    html += '</ul></div>';

    /* 2단계 허브 — 일지 · 평가 · 고정 스케줄 · 1:1 메시지 */
    html += '<div class="tp-hub" role="group" aria-label="환자 관리">'
      + '<button class="tp-hubbtn" type="button" data-tp-open="journal-view" data-tp-id="' + esc(tid) + '"' + (tid ? '' : ' disabled') + '><span class="hic">' + icon('doc', { size: 20 }) + '</span><b>일지 보기</b><small>방문 일지 · 평가 기록</small></button>'
      + '<button class="tp-hubbtn is-pri" type="button" data-tp-open="journal" data-tp-id="' + esc(tid) + '"' + (tid ? '' : ' disabled') + '><span class="hic">' + icon('file-check', { size: 20 }) + '</span><b>2분 일지 작성</b><small>통증 · 컨디션 · 수행 동작</small></button>'
      + '<button class="tp-hubbtn" type="button" data-tp-open="eval" data-tp-id="' + esc(tid) + '"' + (tid ? '' : ' disabled') + '><span class="hic">' + icon('chart', { size: 20 }) + '</span><b>평가 눈금</b><small>0~10 슬라이더 · 4개 항목</small></button>'
      + '<button class="tp-hubbtn" type="button" data-tp-open="fixed" data-tp-id="' + esc(patientKey) + '"><span class="hic">' + icon('refresh', { size: 20 }) + '</span><b>고정 스케줄</b><small>매주 같은 요일 · 시간대</small></button>'
      + '<button class="tp-hubbtn" type="button" data-tp-open="chat" data-tp-id="' + esc(tid) + '"' + (tid ? '' : ' disabled') + '><span class="hic">' + icon('chat', { size: 20 }) + '</span><b>1:1 메시지</b><small>확정 예약 대화방</small></button>'
      + '<button class="tp-hubbtn" type="button" data-tp-open="report" data-tp-id="' + esc(patientKey) + '"><span class="hic">' + icon('doc', { size: 20 }) + '</span><b>보호자 리포트</b><small>방문 기록 요약 미리보기</small></button>'
      + '</div>';
    html += '<p class="tp-hint">일지·평가·메시지는 실제 서버에 저장돼요. 고정 스케줄은 서버 연동 준비 중이라 이 기기에만 저장돼요. 보호자 리포트는 실제 기록만 정리한 미리보기예요.</p>';
    html += errBox('');
    html += '</div>';
    return { title: p.name + ' 님', html: html, foot: '' };
  }

  /* ============================ 2) 방문 일지 보기 ============================ */
  function journalViewSheet(bookingId) {
    var bk = OPS.tpFindBooking(bookingId);
    var rec = OPS.tp.records[bookingId];
    var nm = nameOf(bk);
    var pKey = patientKeyOf(bk);
    var html = '<div class="op-detail">' + backToPatient(pKey, nm);
    if (bk) {
      html += '<div class="d-chips"><span class="op-chip">일지</span>'
        + (bk.passName ? '<span class="op-chip is-gray">' + esc(bk.passName) + '</span>' : '')
        + '<span class="op-status ' + OPS.tpStatusMeta(OPS.tpStatusKey(bk)).cls + '">' + esc(OPS.tpStatusMeta(OPS.tpStatusKey(bk)).label) + '</span></div>'
        + '<p class="d-sub">' + esc(bk.dateIso ? OPS.tpDayLabel(bk.dateIso) + ' ' + (bk.time || '') : (bk.wishTime || '일정 미정')) + '</p>';
    }
    if (!rec || (rec.loading && !rec.loaded)) {
      html += '<div class="op-loading" style="margin:8px 0 0"><i></i><i></i><i></i><p>기록을 불러오는 중이에요</p></div>';
    } else if (rec.error && !rec.loaded) {
      html += '<p class="op-st-err" role="alert">' + esc(OPS.tpErrText(rec.error)) + '</p>'
        + '<button class="btn soft sm" type="button" data-tp-act="reload-records" data-id="' + esc(bookingId) + '" style="margin-top:10px">다시 불러오기</button>';
    } else if (!rec.items.length) {
      html += '<div class="op-empty" style="margin:8px 0 0;padding:22px 12px"><div class="e-ic">' + icon('doc', { size: 22 }) + '</div><b>아직 기록이 없어요</b><p>방문 직후 2분 일지를 남기면 여기에 쌓이고 환자 앱 기록 탭에 보여요.</p></div>';
    } else {
      var journals = rec.items.filter(function (r) { return r && r.kind === 'journal'; }).slice().reverse();
      var evals = rec.items.filter(function (r) { return r && r.kind === 'assessment'; }).slice().reverse();
      if (journals.length) {
        html += '<div class="tp-reclist">' + journals.map(function (r) {
          var acts = Array.isArray(r.activities) ? r.activities : [];
          return '<div class="tp-reccard"><div class="tp-rectop"><b>' + esc(OPS.tpShortDay(r.visitDate || r.date || '') || '방문') + ' 일지</b>'
            + '<span class="tp-recmeta">' + (r.pain != null ? '통증 ' + esc(String(r.pain)) + '/5' : '') + (r.condition != null ? (r.pain != null ? ' · ' : '') + '컨디션 ' + esc(String(r.condition)) + '/5' : '') + '</span></div>'
            + (acts.length ? '<div class="tp-rectags">' + acts.map(function (a) { return '<span class="tp-chipbtn is-on" aria-hidden="true">' + esc(a) + '</span>'; }).join('') + '</div>' : '')
            + (r.note ? '<p class="tp-recnote">' + esc(r.note) + '</p>' : '')
            + (r.nextFocus ? '<p class="tp-recsub">다음 포커스 · ' + esc(r.nextFocus) + '</p>' : '')
            + '</div>';
        }).join('') + '</div>';
      }
      if (evals.length) {
        html += '<div class="tp-evallist"><h4>평가 기록</h4>' + evals.map(function (r) {
          var sc = r.scores || {};
          return '<div class="tp-evalcard"><div class="tp-rectop"><b>' + esc(OPS.tpShortDay(r.date || '') || '평가') + (r.phase === 'reeval' || r.phase === 'follow' ? ' 추후 평가' : ' 초기 평가') + '</b></div>'
            + '<div class="tp-scoregrid">' + SCORES.map(function (s) {
              var v = sc[s[0]];
              return '<div class="sc"><span>' + esc(s[1]) + '</span><b>' + (v == null ? '—' : esc(String(v))) + '</b><i>/10</i></div>';
            }).join('') + '</div>'
            + (r.memo ? '<p class="tp-recnote">' + esc(r.memo) + '</p>' : '') + '</div>';
        }).join('') + '</div>';
      }
    }
    html += errBox('');
    html += '</div>';
    var foot = bookingId
      ? '<button class="btn" type="button" data-tp-open="journal" data-tp-id="' + esc(bookingId) + '">' + icon('file-check', { size: 18 }) + '2분 일지 작성</button>'
      : '';
    return { title: nm + ' 방문 일지', html: html, foot: foot };
  }

  /* ============================ 3) 2분 일지 작성 ============================ */
  function chipsRow(kind, values, multi) {
    return values.map(function (v) {
      return '<button class="tp-chipbtn" type="button" data-tp-set="' + kind + '" data-v="' + esc(v) + '" aria-pressed="false">' + esc(v) + '</button>';
    }).join('');
  }
  function journalSheet(bookingId) {
    var bk = OPS.tpFindBooking(bookingId);
    var nm = nameOf(bk);
    var pKey = patientKeyOf(bk);
    var when = bk && bk.dateIso ? (OPS.tpDayLabel(bk.dateIso) + ' ' + (bk.time || '')) : OPS.todayLabel();
    var html = '<div class="op-detail">' + backToPatient(pKey, nm);
    html += '<p class="d-sub">' + esc(nm) + ' 님 · ' + esc(when) + '</p>';
    html += '<div class="tp-form">'
      + '<div class="tp-field"><label id="tpJPainLbl">오늘 통증 <span class="tp-fhint">1(적음)~5(심함)</span></label><div class="tp-chiprow" role="group" aria-labelledby="tpJPainLbl" data-tp-group="pain">' + chipsRow('pain', ['1', '2', '3', '4', '5']) + '</div></div>'
      + '<div class="tp-field"><label id="tpJCondLbl">오늘 컨디션 <span class="tp-fhint">1(나쁨)~5(좋음)</span></label><div class="tp-chiprow" role="group" aria-labelledby="tpJCondLbl" data-tp-group="cond">' + chipsRow('cond', ['1', '2', '3', '4', '5']) + '</div></div>'
      + '<div class="tp-field"><label id="tpJActLbl">주요 수행 동작 <span class="tp-fhint">여러 개 선택</span></label><div class="tp-chiprow" role="group" aria-labelledby="tpJActLbl" data-tp-group="act">' + chipsRow('act', ACTS) + '</div></div>'
      + '<div class="tp-field"><label for="tpJNote">특이사항 한 줄</label><input class="op-input" id="tpJNote" type="text" maxlength="60" placeholder="예: 계단 오를 때 무릎 흔들림" autocomplete="off" enterkeyhint="done"></div>'
      + '<div class="tp-field"><label id="tpJFocusLbl">다음 권장 포커스</label><div class="tp-chiprow" role="group" aria-labelledby="tpJFocusLbl" data-tp-group="focus">' + chipsRow('focus', FOCUS) + '</div></div>'
      + '</div>';
    html += '<p class="tp-hint">저장하면 방문 완료로 처리되고 환자 앱 기록 탭에 바로 보여요. 통증·컨디션을 고르면 저장할 수 있어요.</p>';
    html += errBox('');
    html += '</div>';
    var foot = '<button class="btn" type="button" id="tpJournalSave" data-tp-act="save-journal" data-id="' + esc(bookingId) + '" disabled>일지 저장 · 고객 공유</button>';
    return { title: '2분 일지', html: html, foot: foot };
  }

  function readPressed(group) {
    var body = D.getElementById('opsSheetBody');
    if (!body) return [];
    var els = body.querySelectorAll('[data-tp-set="' + group + '"][aria-pressed="true"]');
    return Array.prototype.slice.call(els).map(function (el) { return el.getAttribute('data-v') || ''; }).filter(Boolean);
  }
  function readPicked(group) {
    var body = D.getElementById('opsSheetBody');
    if (!body) return [];
    var els = body.querySelectorAll('[data-tp-pick="' + group + '"][aria-pressed="true"]');
    return Array.prototype.slice.call(els).map(function (el) { return el.getAttribute('data-v') || ''; }).filter(Boolean);
  }
  OPS.tpReadPressed = readPressed;

  OPS.tpSaveJournal = function (bookingId) {
    if (OPS.tp.busy['journal:' + bookingId]) return;
    var pain = readPressed('pain')[0] || '';
    var cond = readPressed('cond')[0] || '';
    if (!pain || !cond) { OPS.setSheetError('통증과 컨디션을 먼저 골라 주세요.'); return; }
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 서버에는 반영되지 않아요.'); return; }
    var bk = OPS.tpFindBooking(bookingId);
    var noteEl = D.getElementById('tpJNote');
    var today = OPS.todayKey();
    var payload = {
      bookingId: bookingId, kind: 'journal', date: today,
      visitDate: (bk && bk.dateIso) || today,
      pain: Number(pain), condition: Number(cond),
      activities: readPressed('act'), note: String((noteEl && noteEl.value) || '').trim(),
      nextFocus: readPressed('focus')[0] || ''
    };
    OPS.tp.busy['journal:' + bookingId] = true;
    OPS.setSheetError('');
    var btn = D.getElementById('tpJournalSave');
    if (btn) { btn.disabled = true; btn.textContent = '저장 중…'; }
    OPS.tpReq('POST', '/api/records', null, payload).then(function (x) {
      delete OPS.tp.busy['journal:' + bookingId];
      if (x.status === 200 && x.body && x.body.ok === true) {
        if (bk && x.body.booking && x.body.booking.status) bk.status = String(x.body.booking.status);
        OPS.toast('일지를 저장했어요 · 고객 기록에 공유됐어요');
        OPS.tpLoadRecords(bookingId, true).then(function () {
          OPS.openSheet('tp-journal-view', bookingId);
        });
        OPS.tpRender();
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      if (code === 'auth_required') { OPS.closeSheet(); OPS.tpLogout(); return; }
      OPS.setSheetError(OPS.tpErrText(code));
      var b2 = D.getElementById('tpJournalSave');
      if (b2) { b2.disabled = false; b2.textContent = '일지 저장 · 고객 공유'; }
    }).catch(function (err) {
      delete OPS.tp.busy['journal:' + bookingId];
      OPS.setSheetError(OPS.tpErrText((err && err.code) || 'network'));
      var b3 = D.getElementById('tpJournalSave');
      if (b3) { b3.disabled = false; b3.textContent = '일지 저장 · 고객 공유'; }
    });
  };

  /* ============================ 4) 평가 눈금 슬라이더 ============================ */
  function evalSheet(bookingId) {
    var bk = OPS.tpFindBooking(bookingId);
    var nm = nameOf(bk);
    var pKey = patientKeyOf(bk);
    var html = '<div class="op-detail">' + backToPatient(pKey, nm);
    html += '<p class="d-sub">' + esc(nm) + ' 님 · 눈금을 움직여 0~10으로 기록해요</p>';
    html += '<div class="tp-field"><label id="tpEvalPhaseLbl">평가 시점</label><div class="tp-chiprow" role="group" aria-labelledby="tpEvalPhaseLbl">'
      + '<button class="tp-chipbtn" type="button" data-tp-set="phase" data-v="eval" aria-pressed="true">초기 평가</button>'
      + '<button class="tp-chipbtn" type="button" data-tp-set="phase" data-v="follow" aria-pressed="false">추후 평가</button>'
      + '</div></div>';
    html += '<div class="tp-sliders">' + SCORES.map(function (s) {
      return '<div class="tp-slider"><div class="tp-slhead"><label for="tpScore_' + s[0] + '">' + esc(s[1]) + '</label>'
        + '<span class="tp-slval"><b data-tp-scoreval="' + s[0] + '">5</b><i>/10</i></span></div>'
        + '<input id="tpScore_' + s[0] + '" type="range" min="0" max="10" step="1" value="5" data-tp-score="' + s[0] + '" aria-label="' + esc(s[1]) + ' 0에서 10까지">'
        + '<div class="tp-slscale" aria-hidden="true"><span>0</span><span>5</span><span>10</span></div></div>';
    }).join('') + '</div>';
    html += '<div class="tp-field"><label for="tpEvalMemo">메모 <span class="tp-fhint">선택</span></label><input class="op-input" id="tpEvalMemo" type="text" maxlength="100" placeholder="예: 계단 오르내릴 때 무릎 흔들림 줄어듦" autocomplete="off"></div>';
    html += '<p class="tp-hint">저장하면 방문 기록의 평가 기록에 남고 환자 앱 기록 탭에 보여요. 확정된 방문에만 저장할 수 있어요.</p>';
    html += errBox('');
    html += '</div>';
    var foot = '<button class="btn" type="button" id="tpEvalSave" data-tp-act="save-eval" data-id="' + esc(bookingId) + '">평가 저장</button>';
    return { title: '평가 눈금', html: html, foot: foot };
  }

  OPS.tpSaveEval = function (bookingId) {
    if (OPS.tp.busy['eval:' + bookingId]) return;
    var scores = {};
    SCORES.forEach(function (s) {
      var inp = D.getElementById('tpScore_' + s[0]);
      scores[s[0]] = inp ? Number(inp.value) : 0;
    });
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 서버에는 반영되지 않아요.'); return; }
    var phase = readPressed('phase')[0] || 'eval';
    var memoEl = D.getElementById('tpEvalMemo');
    var payload = { bookingId: bookingId, kind: 'assessment', date: OPS.todayKey(), phase: phase, round: 1, scores: scores, memo: String((memoEl && memoEl.value) || '').trim() };
    OPS.tp.busy['eval:' + bookingId] = true;
    OPS.setSheetError('');
    var btn = D.getElementById('tpEvalSave');
    if (btn) { btn.disabled = true; btn.textContent = '저장 중…'; }
    OPS.tpReq('POST', '/api/records', null, payload).then(function (x) {
      delete OPS.tp.busy['eval:' + bookingId];
      if (x.status === 200 && x.body && x.body.ok === true) {
        OPS.toast('평가를 저장했어요');
        OPS.tpLoadRecords(bookingId, true).then(function () { OPS.openSheet('tp-journal-view', bookingId); });
        OPS.tpRender();
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      if (code === 'auth_required') { OPS.closeSheet(); OPS.tpLogout(); return; }
      OPS.setSheetError(OPS.tpErrText(code));
      var b2 = D.getElementById('tpEvalSave');
      if (b2) { b2.disabled = false; b2.textContent = '평가 저장'; }
    }).catch(function (err) {
      delete OPS.tp.busy['eval:' + bookingId];
      OPS.setSheetError(OPS.tpErrText((err && err.code) || 'network'));
      var b3 = D.getElementById('tpEvalSave');
      if (b3) { b3.disabled = false; b3.textContent = '평가 저장'; }
    });
  };

  /* ============================ 5) 1:1 메시지 ============================ */
  function chatSheet(bookingId) {
    var bk = OPS.tpFindBooking(bookingId);
    var cur = OPS.tp.chats[bookingId];
    var nm = nameOf(bk);
    var pKey = patientKeyOf(bk);
    var html = '<div class="op-detail">' + backToPatient(pKey, nm);
    if (bk) {
      html += '<div class="d-chips"><span class="op-chip is-consult">1:1 메시지</span>'
        + (bk.passName ? '<span class="op-chip is-gray">' + esc(bk.passName) + '</span>' : '')
        + '<span class="op-status ' + OPS.tpStatusMeta(OPS.tpStatusKey(bk)).cls + '">' + esc(OPS.tpStatusMeta(OPS.tpStatusKey(bk)).label) + '</span></div>';
    }
    if (!cur || (cur.loading && !cur.loaded)) {
      html += '<div class="op-loading" style="margin:8px 0 0"><i></i><i></i><i></i><p>대화를 불러오는 중이에요</p></div>';
    } else if (cur.error && !cur.loaded) {
      html += '<div class="op-empty" style="margin:8px 0 0;padding:22px 12px"><b>대화를 열지 못했어요</b><p>' + esc(OPS.tpErrText(cur.error)) + '</p></div>'
        + '<button class="btn soft sm" type="button" data-tp-act="reload-chat" data-id="' + esc(bookingId) + '" style="margin-top:10px">다시 불러오기</button>';
    } else if (!cur.msgs.length) {
      html += '<div class="op-empty" style="margin:8px 0 0;padding:22px 12px"><b>아직 대화가 없어요</b><p>첫 메시지를 보내면 환자 앱 대화방에 표시돼요.</p></div>';
    } else {
      html += '<div class="op-thread">' + cur.msgs.map(function (m) {
        var mine = m.from !== 'patient';
        var who = m.from === 'patient' ? '환자' : (m.from === 'teacher' ? '선생님' : (m.from === 'admin' ? '운영팀' : ''));
        return '<div class="op-msg' + (mine ? ' me' : '') + '" data-msg-from="' + esc(m.from || '') + '"><div class="bubble">' + esc(m.text || '') + '</div>'
          + '<span class="stamp">' + esc(who + ' · ' + OPS.fmtAtShort(m.at || '')) + '</span></div>';
      }).join('') + '</div>';
    }
    html += '<div class="op-reply"><input id="tpChatInput" type="text" maxlength="500" placeholder="환자에게 보낼 메시지" aria-label="환자에게 보낼 메시지" autocomplete="off">'
      + '<button type="button" data-tp-act="chat-send" data-id="' + esc(bookingId) + '" aria-label="보내기" disabled>' + icon('send', { size: 21 }) + '</button></div>';
    html += errBox('');
    html += '</div>';
    return { title: nm + ' 1:1 메시지', html: html, foot: '' };
  }

  OPS.tpSendChat = function (bookingId) {
    if (OPS.tp.busy['chat:' + bookingId]) return;
    var inp = D.getElementById('tpChatInput');
    var text = String((inp && inp.value) || '').trim();
    if (!text) return;
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 서버에는 반영되지 않아요.'); return; }
    OPS.tp.busy['chat:' + bookingId] = true;
    OPS.setSheetError('');
    OPS.tpReq('POST', '/api/chat/messages', null, { bookingId: bookingId, text: text }).then(function (x) {
      delete OPS.tp.busy['chat:' + bookingId];
      if (x.status === 200 && x.body && x.body.ok === true) {
        if (inp) inp.value = '';
        OPS.toast('메시지를 보냈어요');
        OPS.tpLoadChat(bookingId, true).then(function () { OPS.renderSheet(); });
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      if (code === 'auth_required') { OPS.closeSheet(); OPS.tpLogout(); return; }
      OPS.setSheetError(OPS.tpErrText(code));
    }).catch(function (err) {
      delete OPS.tp.busy['chat:' + bookingId];
      OPS.setSheetError(OPS.tpErrText((err && err.code) || 'network'));
    });
  };

  /* ============================ 6) 고정 스케줄 ============================ */
  function chipToggleGroup(kind, values, selected) {
    return values.map(function (v) {
      var on = selected.indexOf(v) >= 0;
      return '<button class="tp-chipbtn" type="button" data-tp-pick="' + kind + '" data-v="' + esc(v) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(v) + '</button>';
    }).join('');
  }
  function fixedSheet(patientKey) {
    var p = OPS.tpPatientByKey(patientKey);
    var loc = OPS.tpLocal();
    var cur = loc.fixed[patientKey] || { days: [], times: [] };
    var html = '<div class="op-detail">' + backToPatient(patientKey, p ? p.name : '환자');
    html += '<p class="d-sub">' + esc(p ? p.name + ' 님' : '') + ' · 매주 같은 요일·시간대로 방문을 잡아 두는 스케줄이에요.</p>';
    html += '<div class="tp-field"><label>요일</label><div class="tp-chiprow" role="group" aria-label="고정 요일">' + chipToggleGroup('fday', DAYS, cur.days || []) + '</div></div>';
    html += '<div class="tp-field"><label>시간대</label><div class="tp-chiprow" role="group" aria-label="고정 시간대">' + chipToggleGroup('ftime', TIMES, cur.times || []) + '</div></div>';
    html += '<p class="tp-hint">서버 스케줄 연동 준비 중 · 이 기기에만 저장돼요.</p>' + errBox('');
    html += '</div>';
    var foot = '<button class="btn" type="button" data-tp-act="save-fixed" data-id="' + esc(patientKey) + '">고정 스케줄 저장</button>';
    return { title: '고정 스케줄', html: html, foot: foot };
  }
  function regularSheet() {
    var rg = OPS.tpRegularOf();
    var html = '<div class="op-detail">'
      + '<p class="d-sub">정기 스케줄은 고객 예약 화면에 열리는 요일·시간대예요. 바꾼 내용은 이 기기에 저장돼요.</p>'
      + '<div class="tp-field"><label>요일</label><div class="tp-chiprow" role="group" aria-label="정기 요일">' + chipToggleGroup('rday', DAYS, rg.days || []) + '</div></div>'
      + '<div class="tp-field"><label>시간대</label><div class="tp-chiprow" role="group" aria-label="정기 시간대">' + chipToggleGroup('rtime', TIMES, rg.times || []) + '</div></div>'
      + '<p class="tp-hint">서버 스케줄 연동 준비 중 · 이 기기에만 저장돼요.</p>' + errBox('')
      + '</div>';
    var foot = '<button class="btn" type="button" data-tp-act="save-regular">정기 스케줄 저장</button>';
    return { title: '정기 스케줄 편집', html: html, foot: foot };
  }

  /* ============================ 7-b) v254 · 알림함 ============================
     실데이터 파생 알림만 보여준다 — 새 방문 요청 · 오늘 방문 · 최근 방문 완료 · 저장된 평가 기록.
     서버 푸시·문자·카카오 발송은 연동 전(정직 안내) · 읽음 표시는 이 기기에 저장(ttokttok_tp_local_v253.notifSeen). */
  function notifySheet() {
    var list = OPS.tpNotifications();
    var loc = OPS.tpLocal();
    var seen = loc.notifSeen || {};
    var unread = 0;
    list.forEach(function (x) { if (!seen[x.id]) unread += 1; });
    var html = '<div class="op-detail tp-notify">';
    html += '<p class="d-sub">일정·요청·기록에서 생긴 알림만 모았어요. 문자·카카오 발송은 서버 연동 준비 중이라 이 앱 안에서만 보여요.</p>';
    if (!list.length) {
      html += '<div class="op-empty" style="margin:8px 0 0;padding:22px 12px"><div class="e-ic">' + icon('bell', { size: 22 }) + '</div>'
        + '<b>아직 알림이 없어요</b><p>새 방문 요청·오늘 방문·방문 완료·평가 기록이 생기면 여기에 모아 보여드려요.</p></div>';
    } else {
      html += '<div class="tp-notif-head"><span class="tp-notif-new">' + (unread ? '새 알림 ' + unread + '개' : '모두 확인했어요') + '</span>'
        + '<span class="tp-notif-total">전체 ' + list.length + '건</span></div>';
      html += '<ul class="tp-nlist">' + list.map(function (x) {
        var isNew = !seen[x.id];
        return '<li><button class="tp-nrow' + (isNew ? ' is-new' : '') + '" type="button" data-tp-act="notify-open" data-nid="' + esc(x.id) + '" data-ntype="' + esc(x.openType) + '" data-noid="' + esc(x.openId) + '"'
          + ' aria-label="' + esc((isNew ? '새 알림 · ' : '') + x.title + (x.body ? ' · ' + x.body : '')) + '">'
          + '<span class="tp-nic is-' + esc(x.tone || 'blue') + '" aria-hidden="true">' + icon(x.ic || 'bell', { size: 18 }) + '</span>'
          + '<span class="tp-nbody"><span class="tp-ntop"><b class="tp-ntitle">' + esc(x.title) + '</b>' + (isNew ? '<i class="tp-ndot" aria-hidden="true"></i>' : '') + '</span>'
          + (x.body ? '<span class="tp-nsub">' + esc(x.body) + '</span>' : '')
          + (x.when ? '<span class="tp-nwhen">' + esc(x.when) + '</span>' : '')
          + '</span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button></li>';
      }).join('') + '</ul>';
      html += '<p class="tp-hint">문자·카카오·푸시 알림 발송은 아직 연동 전이에요. 읽음 표시는 이 기기에 저장돼요.</p>';
    }
    html += errBox('');
    html += '</div>';
    var foot = unread ? '<button class="btn soft" type="button" data-tp-act="notify-read-all">모두 읽음으로 표시</button>' : '';
    return { title: '알림함', html: html, foot: foot };
  }

  /* ============================ 7-c) v254 · 방문 리포트(보호자 공유) 미리보기 ============================
     환자의 실제 방문 일지·평가 기록만 정리한다(가짜 기록 0). 복사한 요약을 선생님이 직접 보호자에게 전해요.
     앱이 보호자에게 직접 발송하지는 않는다 — 복사·안내까지만. */
  function ymdDot(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s || ''));
    return m ? (m[1] + '.' + m[2] + '.' + m[3]) : '';
  }
  function reportDataOf(patientKey) {
    var p = OPS.tpPatientByKey(patientKey);
    if (!p) return null;
    var bookings = p.bookings || [];
    var loading = 0, loaded = 0, errN = 0, doneCount = 0;
    var journals = [], assessments = [];
    bookings.forEach(function (bk) {
      if (!bk || !bk.id) return;
      var k = OPS.tpStatusKey(bk);
      if (k === 'completed' || k === 'done') doneCount += 1;
      var rec = OPS.tp.records[bk.id];
      if (!rec) { loading += 1; return; }
      if (rec.loading && !rec.loaded) { loading += 1; return; }
      if (rec.error && !rec.loaded) { errN += 1; return; }
      if (!rec.loaded) { loading += 1; return; }
      loaded += 1;
      (rec.items || []).forEach(function (r) {
        if (!r || typeof r !== 'object') return;
        if (r.kind === 'journal') journals.push({ r: r, bk: bk });
        else if (r.kind === 'assessment') assessments.push({ r: r, bk: bk });
      });
    });
    var dkey = function (x) { return String(x.r.visitDate || x.r.date || x.r.at || ''); };
    journals.sort(function (a, b) { return dkey(b).localeCompare(dkey(a)); });
    assessments.sort(function (a, b) { return String(a.r.date || a.r.at || '').localeCompare(String(b.r.date || b.r.at || '')); });
    var dates = journals.map(dkey).concat(assessments.map(function (x) { return String(x.r.date || x.r.at || ''); })).filter(Boolean).sort();
    return { p: p, bookings: bookings, loading: loading, loaded: loaded, errN: errN, doneCount: doneCount, journals: journals, assessments: assessments, first: dates[0] || '', last: dates[dates.length - 1] || '' };
  }
  function reportTextOf(patientKey) {
    var d = reportDataOf(patientKey);
    if (!d || (!d.journals.length && !d.assessments.length)) return '';
    /* v255 — 카카오톡·문자에 붙여넣었을 때 줄바꿈이 그대로 유지되고 읽기 쉽도록
       짧은 줄 + 빈 줄로 구역을 나눈다(긴 한 줄 나열 0). */
    var lines = [];
    lines.push('[똑똑쌤 방문 리포트 · ' + d.p.name + ' 님]');
    if (d.first || d.last) lines.push('기간 ' + (ymdDot(d.first) || '—') + ' ~ ' + (ymdDot(d.last) || '—'));
    lines.push('');
    lines.push('· 방문 완료 ' + d.doneCount + '회 · 방문 일지 ' + d.journals.length + '건 · 평가 ' + d.assessments.length + '건');
    if (d.journals.length) {
      lines.push('');
      lines.push('[최근 방문 일지]');
      d.journals.slice(0, 5).forEach(function (x) {
        var r = x.r;
        var head = (ymdDot(r.visitDate || r.date || r.at || '') || '방문');
        if (r.pain != null) head += ' · 통증 ' + r.pain + '/5';
        if (r.condition != null) head += ' · 컨디션 ' + r.condition + '/5';
        lines.push('· ' + head);
        if (Array.isArray(r.activities) && r.activities.length) lines.push('  운동 ' + r.activities.join(', '));
        if (r.note) lines.push('  ' + String(r.note).replace(/\s+/g, ' ').trim());
        if (r.nextFocus) lines.push('  다음 포커스 ' + r.nextFocus);
      });
      if (d.journals.length > 5) lines.push('  외 ' + (d.journals.length - 5) + '건');
    }
    if (d.assessments.length) {
      lines.push('');
      lines.push('[평가 눈금 · 10점 만점]');
      d.assessments.slice(-3).forEach(function (x) {
        var r = x.r; var sc = r.scores || {};
        var bits = [];
        SCORES.forEach(function (s) { if (sc[s[0]] != null) bits.push(s[1] + ' ' + sc[s[0]]); });
        var label = (r.phase === 'reeval' || r.phase === 'follow') ? '추후 평가' : '초기 평가';
        lines.push('· ' + label + ' ' + (ymdDot(r.date || r.at || '') || ''));
        if (bits.length) lines.push('  ' + bits.join(' · '));
      });
    }
    lines.push('');
    lines.push('* 실제 방문 기록만 정리했어요. 의료기관의 진단서·처방전이 아니에요.');
    return lines.join('\n');
  }
  OPS.tpReportText = reportTextOf;

  function reportSheet(patientKey) {
    var d = reportDataOf(patientKey);
    if (!d) {
      return { title: '보호자 리포트', html: '<div class="op-empty" style="margin:0"><b>환자 정보를 찾지 못했어요</b><p>목록을 새로고침해 주세요.</p></div>', foot: '' };
    }
    var p = d.p;
    var html = '<div class="op-detail tp-report">' + backToPatient(patientKey, p.name);
    html += '<div class="d-chips"><span class="op-chip is-consult">보호자 공유용 미리보기</span>'
      + (p.passName ? '<span class="op-chip is-gray">' + esc(p.passName) + '</span>' : '') + '</div>';
    html += '<p class="d-sub">' + esc(p.name) + ' 님 · 방문 완료 ' + d.doneCount + '회 · 방문 일지 ' + d.journals.length + '건 · 평가 ' + d.assessments.length + '건</p>';

    if (d.loading > 0) {
      html += '<div class="op-loading" style="margin:8px 0 0"><i></i><i></i><i></i><p>방문 기록을 불러오는 중이에요</p></div>';
      html += errBox('');
      html += '</div>';
      return { title: '보호자 리포트', html: html, foot: '' };
    }

    if (!d.journals.length && !d.assessments.length) {
      if (d.errN) html += '<p class="op-st-err" role="alert">' + esc('일부 방문 기록을 불러오지 못했어요(' + d.errN + '건). 잠시 뒤 다시 시도해 주세요.') + '</p>';
      html += '<div class="op-empty" style="margin:8px 0 0;padding:22px 12px"><div class="e-ic">' + icon('doc', { size: 22 }) + '</div>'
        + '<b>아직 보호자에게 공유할 방문 기록이 없어요</b><p>2분 일지나 평가 눈금을 저장하면 실제 기록만 정리해 보호자 공유용 리포트를 미리 볼 수 있어요.</p></div>';
      html += errBox('');
      html += '</div>';
      return { title: '보호자 리포트', html: html, foot: '' };
    }

    html += '<div class="op-info">';
    html += irow('기간', esc((ymdDot(d.first) || '—') + ' ~ ' + (ymdDot(d.last) || '—')));
    html += irow('방문 완료', esc(d.doneCount + '회'));
    html += irow('방문 일지', esc(d.journals.length + '건'));
    html += irow('평가 기록', esc(d.assessments.length + '건'));
    html += '</div>';

    if (d.assessments.length) {
      var firstA = d.assessments[0].r, lastA = d.assessments[d.assessments.length - 1].r;
      html += '<div class="tp-report-sec"><h4>평가 눈금 (0~10)</h4>';
      html += '<div class="tp-scoregrid">' + SCORES.map(function (s) {
        var fv = firstA.scores ? firstA.scores[s[0]] : null;
        var lv = lastA.scores ? lastA.scores[s[0]] : null;
        var val = lv == null ? '—' : String(lv);
        var delta = (d.assessments.length > 1 && fv != null && lv != null) ? ('<i class="tp-rdelta">첫 ' + esc(String(fv)) + ' → ' + esc(String(lv)) + '</i>') : '';
        return '<div class="sc"><span>' + esc(s[1]) + '</span><b>' + esc(val) + '</b><i>/10</i>' + delta + '</div>';
      }).join('') + '</div>';
      html += '<p class="tp-recsub">' + (lastA.phase === 'reeval' || lastA.phase === 'follow' ? '최근 추후 평가' : '최근 평가') + ' ' + esc(ymdDot(lastA.date || lastA.at || '') || '') + ' 기준' + (d.assessments.length > 1 ? ' · 첫 평가 ' + esc(ymdDot(firstA.date || firstA.at || '') || '') + ' 대비' : '') + '</p>';
      html += '</div>';
    }

    if (d.journals.length) {
      html += '<div class="tp-report-sec"><h4>최근 방문 일지</h4>';
      html += '<div class="tp-reclist">' + d.journals.slice(0, 3).map(function (x) {
        var r = x.r; var acts = Array.isArray(r.activities) ? r.activities : [];
        return '<div class="tp-reccard"><div class="tp-rectop"><b>' + esc(ymdDot(r.visitDate || r.date || r.at || '') || '방문') + ' 일지</b>'
          + '<span class="tp-recmeta">' + (r.pain != null ? '통증 ' + esc(String(r.pain)) + '/5' : '') + (r.condition != null ? (r.pain != null ? ' · ' : '') + '컨디션 ' + esc(String(r.condition)) + '/5' : '') + '</span></div>'
          + (acts.length ? '<div class="tp-rectags">' + acts.map(function (a) { return '<span class="tp-chipbtn is-on" aria-hidden="true">' + esc(a) + '</span>'; }).join('') + '</div>' : '')
          + (r.note ? '<p class="tp-recnote">' + esc(r.note) + '</p>' : '')
          + (r.nextFocus ? '<p class="tp-recsub">다음 포커스 · ' + esc(r.nextFocus) + '</p>' : '') + '</div>';
      }).join('') + '</div>';
      if (d.journals.length > 3) html += '<p class="tp-hint">최근 3건만 표시 · 전체 ' + d.journals.length + '건</p>';
      html += '</div>';
    }

    var lines = reportTextOf(patientKey).split('\n');
    html += '<div class="tp-report-sec"><h4>보호자 공유용 요약 미리보기</h4>'
      + '<div class="tp-report-preview" id="tpReportPreview254">' + lines.map(function (ln) {
        /* v255 — 빈 줄은 카카오톡에 그대로 붙여넣어도 구역이 나뉘도록 간격 줄로 그린다 */
        return ln ? '<p class="rp-line">' + esc(ln) + '</p>' : '<p class="rp-line rp-gap" aria-hidden="true"></p>';
      }).join('') + '</div></div>';
    html += '<p class="tp-hint">복사한 요약을 카카오톡·문자에 붙여넣어 보호자에게 보내 주세요. 앱에서 자동으로 보내지 않아요.</p>';
    if (d.errN) html += '<p class="op-st-err" role="alert">' + esc('일부 방문 기록을 불러오지 못했어요(' + d.errN + '건).') + '</p>';
    html += errBox('');
    html += '</div>';
    var foot = '<button class="btn" type="button" data-tp-act="copy-report" data-id="' + esc(patientKey) + '">' + icon('doc', { size: 18 }) + '보호자 공유용 요약 복사</button>';
    return { title: '보호자 리포트', html: html, foot: foot };
  }

  function copyText254(text, okMsg) {
    if (!text) return;
    var done = function (ok) { OPS.toast(ok ? okMsg : '복사하지 못했어요. 길게 눌러 직접 복사해 주세요'); };
    var legacy = function () {
      try {
        var ta = D.createElement('textarea');
        ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.top = '-1000px'; ta.style.opacity = '0';
        D.body.appendChild(ta); ta.select();
        try { ta.setSelectionRange(0, text.length); } catch (e) {}
        var ok = typeof D.execCommand === 'function' ? D.execCommand('copy') : false;
        D.body.removeChild(ta); return !!ok;
      } catch (e) { return false; }
    };
    try {
      if (W.navigator && W.navigator.clipboard && W.navigator.clipboard.writeText) {
        W.navigator.clipboard.writeText(text).then(function () { done(true); }).catch(function () { done(legacy()); });
        return;
      }
    } catch (e) {}
    done(legacy());
  }

  /* ============================ 7) 안내 · 설정 ============================ */
  function guideSheet() {
    var html = '<div class="op-detail">'
      + '<div class="op-policy"><h3>방문 · 정산 안내</h3><dl>'
      + '<div class="prow"><dt>방문 시간</dt><dd>1회 60분 · 첫 방문 평가 40분<small>평가 결과를 보고 계속할지는 고객이 정해요.</small></dd></div>'
      + '<div class="prow"><dt>취소·환불</dt><dd>방문 24시간 전까지 100% 환불 · 24시간 이내 취소·노쇼는 이용권 1회 차감</dd></div>'
      + '<div class="prow"><dt>회당 단가</dt><dd>고객 결제 90,000원 = 선생님 수당 <b>70,000원</b> + 수수료 20,000원<small>수수료 20,000원에는 운영·결제 5,000원이 포함돼요.</small></dd></div>'
      + '<div class="prow"><dt>정산</dt><dd>회차 완료 <b>D+3</b> 확정 · 월 2회(<b>15일 · 말일</b>) 지급</dd></div>'
      + '<div class="prow"><dt>배상책임보험</dt><dd>회사(똑똑쌤) 일괄 가입 예정 · 활동 시작 전 적용<small>선생님 개인 가입은 필요 없어요.</small></dd></div>'
      + '<div class="prow"><dt>심사</dt><dd>면허·경력·서류 확인 후 승인<small>접수 후 2~3영업일 내에 결과를 알려드려요.</small></dd></div>'
      + '</dl></div>'
      + '<p class="tp-hint">문자·카카오 알림 발송은 서버 연동 준비 중이에요.</p>'
      + '</div>';
    return { title: '공지 · 이용안내', html: html, foot: '' };
  }
  function settingsSheet() {
    var html = '<div class="op-detail">'
      + '<div class="op-menu-card" style="margin:0;padding:2px 14px">'
      + '<button class="op-menu-row" type="button" data-tp-act="clear-local"><span class="mic is-gray" aria-hidden="true">' + icon('refresh', { size: 19 }) + '</span><span class="m-txt"><b>기기에 저장한 일정 초기화</b><span>수락·거절·마감·예외일·정기 스케줄을 지워요</span></span><span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>'
      + '<div class="op-menu-row" style="cursor:default"><span class="mic" aria-hidden="true">' + icon('bell', { size: 19 }) + '</span><span class="m-txt"><b>알림</b><span>문자·카카오 알림은 서버 연동 준비 중</span></span></div>'
      + '<div class="op-menu-row" style="cursor:default"><span class="mic" aria-hidden="true">' + icon('info', { size: 19 }) + '</span><span class="m-txt"><b>앱 정보</b><span>똑똑쌤 선생님 ' + esc(OPS.version) + '</span></span></div>'
      + '</div>'
      + '<p class="tp-hint">환자 앱과 같은 로그인 세션을 써요(ttokttok_auth_session_v1).</p>'
      + errBox('')
      + '</div>';
    return { title: '설정', html: html, foot: '' };
  }

  /* ============================ 시트 디스패치 ============================ */
  OPS.tpSheetModel = function (type, id) {
    if (type === 'tp-patient') return patientSheet(id);
    if (type === 'tp-journal-view') return journalViewSheet(id);
    if (type === 'tp-journal') return journalSheet(id);
    if (type === 'tp-eval') return evalSheet(id);
    if (type === 'tp-chat') return chatSheet(id);
    if (type === 'tp-fixed') return fixedSheet(id);
    if (type === 'tp-regular') return regularSheet();
    if (type === 'tp-notify') return notifySheet();
    if (type === 'tp-report') return reportSheet(id);
    if (type === 'tp-guide') return guideSheet();
    if (type === 'tp-settings') return settingsSheet();
    return { title: '', html: '', foot: '' };
  };

  /* ============================ 시트 입력 바인딩 ============================ */
  function syncJournalBtn() {
    var btn = D.getElementById('tpJournalSave');
    if (!btn) return;
    var ok = !!readPressed('pain')[0] && !!readPressed('cond')[0];
    btn.disabled = !ok || !!OPS.tp.busy['journal:' + btn.getAttribute('data-id')];
  }
  function bindChipButtons(root, multiGroups, singleGroups) {
    var els = root.querySelectorAll('[data-tp-set]');
    Array.prototype.forEach.call(els, function (el) {
      var g = el.getAttribute('data-tp-set');
      var multi = multiGroups.indexOf(g) >= 0;
      var single = singleGroups.indexOf(g) >= 0;
      if (!multi && !single) return;
      el.addEventListener('click', function () {
        if (multi) {
          el.setAttribute('aria-pressed', el.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
        } else {
          Array.prototype.forEach.call(root.querySelectorAll('[data-tp-set="' + g + '"]'), function (x) { x.setAttribute('aria-pressed', 'false'); });
          el.setAttribute('aria-pressed', 'true');
        }
        if (g === 'pain' || g === 'cond') { OPS.setSheetError(''); syncJournalBtn(); }
      });
    });
    var picks = root.querySelectorAll('[data-tp-pick]');
    Array.prototype.forEach.call(picks, function (el) {
      el.addEventListener('click', function () {
        el.setAttribute('aria-pressed', el.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
      });
    });
  }

  OPS.tpBindSheet = function (type) {
    var body = D.getElementById('opsSheetBody');
    if (!body) return;
    if (type === 'tp-journal') {
      bindChipButtons(body, ['act'], ['pain', 'cond', 'focus']);
      syncJournalBtn();
    } else if (type === 'tp-eval') {
      bindChipButtons(body, [], ['phase']);
      var ranges = body.querySelectorAll('input[type="range"][data-tp-score]');
      Array.prototype.forEach.call(ranges, function (inp) {
        var key = inp.getAttribute('data-tp-score');
        var out = body.querySelector('[data-tp-scoreval="' + key + '"]');
        var sync = function () { if (out) out.textContent = String(inp.value); };
        inp.addEventListener('input', sync);
        sync();
      });
    } else if (type === 'tp-chat') {
      var inp2 = D.getElementById('tpChatInput');
      var btn = body.querySelector('[data-tp-act="chat-send"]');
      if (inp2) {
        var syncBtn = function () { if (btn) btn.disabled = !String(inp2.value || '').trim(); };
        inp2.addEventListener('input', syncBtn);
        inp2.addEventListener('keydown', function (e) { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); OPS.tpSendChat(btn ? btn.getAttribute('data-id') : ''); } });
        syncBtn();
      }
    } else if (type === 'tp-fixed' || type === 'tp-regular') {
      bindChipButtons(body, [], []);
    }
  };

  /* ============================ 시트 동작 ============================ */
  OPS.tpSheetAct = function (e, ta, act) {
    if (act === 'copy-report') {
      e.preventDefault();
      var pkey = ta.getAttribute('data-id') || '';
      var txt = reportTextOf(pkey);
      if (!txt) { OPS.toast('복사할 기록이 없어요'); return true; }
      copyText254(txt, '보호자 공유용 요약을 복사했어요. 카카오톡·문자에 붙여넣어 보내 주세요');
      return true;
    }
    if (act === 'reload-records') { e.preventDefault(); OPS.tpLoadRecords(ta.getAttribute('data-id'), true); return true; }
    if (act === 'reload-chat') { e.preventDefault(); OPS.tpLoadChat(ta.getAttribute('data-id'), true).then(function () { OPS.renderSheet(); }); return true; }
    if (act === 'save-journal') { e.preventDefault(); OPS.tpSaveJournal(ta.getAttribute('data-id')); return true; }
    if (act === 'save-eval') { e.preventDefault(); OPS.tpSaveEval(ta.getAttribute('data-id')); return true; }
    if (act === 'chat-send') { e.preventDefault(); OPS.tpSendChat(ta.getAttribute('data-id')); return true; }
    if (act === 'save-regular') {
      e.preventDefault();
      var days = readPicked('rday'), times = readPicked('rtime');
      var loc = OPS.tpLocal();
      loc.regular = { days: days, times: times };
      try { W.localStorage.setItem('ttokttok_tp_local_v253', JSON.stringify(loc)); } catch (e2) {}
      OPS.closeSheet(); OPS.toast('정기 스케줄을 저장했어요 · 이 기기에 저장'); OPS.tpRender();
      return true;
    }
    if (act === 'save-fixed') {
      e.preventDefault();
      var key = ta.getAttribute('data-id');
      var ld = readPicked('fday'), lt = readPicked('ftime');
      var loc2 = OPS.tpLocal();
      loc2.fixed[key] = { days: ld, times: lt };
      try { W.localStorage.setItem('ttokttok_tp_local_v253', JSON.stringify(loc2)); } catch (e3) {}
      OPS.closeSheet(); OPS.toast('고정 스케줄을 저장했어요 · 이 기기에 저장'); OPS.tpRender();
      return true;
    }
    if (act === 'clear-local') {
      e.preventDefault();
      try { W.localStorage.removeItem('ttokttok_tp_local_v253'); } catch (e4) {}
      OPS.tp.local = null;
      OPS.closeSheet(); OPS.toast('기기에 저장한 일정을 초기화했어요'); OPS.tpRender();
      return true;
    }
    return false;
  };
})();
