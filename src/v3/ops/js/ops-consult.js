/* ==========================================================================
   똑똑쌤 v253 — 운영 콘솔 '상담' 탭
   · 메신저형 문의·상담 목록(원형 아바타 · 이름 · 마지막 메시지 · 시각 · 배지) — 박스 나열 금지
   · 상담 문의(고객센터·전화 문의·예약 오픈 안내·환불 신청) + 확정 예약 1:1 채팅 스레드
   · 탭 → 상세(접수 상세 시트 / 1:1 채팅 시트 — 열람 + 답장 + 상태 변경) · 응대 안내
   ========================================================================== */
(function () {
  'use strict';
  var OPS = window.OPS;
  if (!OPS) return;
  var esc = OPS.esc, icon = OPS.icon;
  var KAKAO_URL = 'https://pf.kakao.com/_RiTxmX/chat';
  var SUPPORT_TEL = '031-919-8577';

  function initialOf(name) {
    var s = String(name || '').replace(/\s+/g, '');
    return s ? s.charAt(0) : '?';
  }
  function ts(iso) {
    var t = Date.parse(String(iso || ''));
    return isNaN(t) ? 0 : t;
  }

  OPS.consultThreads = function () {
    var st = OPS.state;
    var items = st.intake.items || [];
    var threads = [];
    items.forEach(function (it) {
      if (!it || it.kind === 'teacher') return;
      if (!OPS.isConsult(it)) return;
      var src = it.symptoms || it.note || it.wishTime || '';
      var last = OPS.snippet(src, 64);
      if (!last) last = (it.passName || '상담 문의') + (it.region ? ' · ' + it.region : '');
      threads.push({
        type: 'consult', key: it.id, name: it.name || '이름 없음', initial: initialOf(it.name),
        tag: OPS.consultTag(it), tagCls: OPS.isRefund(it) ? 'is-refund' : 'is-consult',
        avCls: OPS.isRefund(it) ? 'is-refund' : '', last: last, at: it.receivedAt || it.updatedAt || '',
        unread: it.status === 'received' ? 1 : 0, status: it.status, item: it
      });
    });
    items.forEach(function (bk) {
      if (!bk || bk.kind === 'teacher' || bk.kind !== 'booking') return;
      if (!(bk.status === 'confirmed' || bk.status === 'completed')) return;
      var ch = OPS.state.chats[bk.id];
      if (!ch || !ch.loaded) return;
      var sum = OPS.chatSummary(bk.id);
      if (!sum) return;
      var lastMsg = sum.last;
      var who = lastMsg.from === 'patient' ? '' : (lastMsg.from === 'admin' ? '운영팀: ' : (lastMsg.from === 'teacher' ? '선생님: ' : ''));
      threads.push({
        type: 'chat', key: bk.id, name: bk.name || '고객', initial: initialOf(bk.name),
        tag: '1:1 채팅', tagCls: 'is-chat', avCls: 'is-chat',
        last: who + OPS.snippet(lastMsg.text, 60), at: lastMsg.at || bk.receivedAt || '',
        unread: sum.unread, status: bk.status, item: bk
      });
    });
    threads.sort(function (a, b) { return ts(b.at) - ts(a.at); });
    return threads;
  };

  OPS.consultHtml = function () {
    var st = OPS.state;
    var items = st.intake.items || [];
    var loading = st.intake.loading && !items.length;
    var err = st.intake.error && !items.length ? st.intake.error : '';
    var threads = OPS.consultThreads();
    var unreadTotal = threads.reduce(function (n, t) { return n + (t.unread || 0); }, 0);
    var sub = loading ? '불러오는 중'
      : (threads.length ? ('문의·상담 ' + threads.length + '개 · 답변 대기 ' + threads.filter(function (t) { return t.unread; }).length + '개') : '고객·선생님 상담과 문의');
    var html = OPS.headHtml('상담', sub, { refresh: true, loading: st.intake.loading });
    html += OPS.demoNoteHtml();
    html += OPS.bannerHtml();

    if (loading) { html += OPS.intakeLoadingHtml(); return html; }
    if (err) { html += OPS.intakeErrorHtml(err); return html; }

    if (!threads.length) {
      html += '<section class="op-sec">'
        + '<div class="op-empty"><div class="e-ic">' + icon('chat', { size: 24 }) + '</div>'
        + '<b>아직 상담·문의가 없어요</b>'
        + '<p>고객이 상담 문의를 남기거나 예약이 확정되어 1:1 대화가 시작되면 여기에 메신저처럼 표시돼요.</p></div></section>';
    } else {
      html += '<section class="op-sec" aria-label="상담·문의 목록">'
        + '<div class="op-msgr">' + threads.map(function (t) {
          var badge = t.unread > 0 ? '<span class="bd" aria-label="답변 대기 ' + t.unread + '건">' + (t.unread > 9 ? '9+' : t.unread) + '</span>' : '';
          return '<button class="op-mrow" type="button" data-open-thread="' + esc(t.key) + '" data-thread-type="' + t.type + '" aria-label="' + esc(t.name + ' ' + t.tag + ' ' + t.last) + '">'
            + '<span class="av ' + t.avCls + '" aria-hidden="true">' + esc(t.initial) + '</span>'
            + '<span class="body"><span class="top"><span class="nm">' + esc(t.name) + '</span><span class="tag ' + t.tagCls + '">' + esc(t.tag) + '</span></span>'
            + '<span class="last">' + esc(t.last || '—') + '</span></span>'
            + '<span class="meta"><span class="time">' + esc(OPS.fmtAtShort(t.at)) + '</span>' + badge + '</span>'
            + '</button>';
        }).join('') + '</div></section>';
    }

    /* 응대 안내 — 카카오 채널 · 응답 안내 */
    html += '<section class="op-sec" aria-label="응대 안내">'
      + '<div class="op-guide"><h3>상담 응대 안내</h3>'
      + '<p>문의는 접수 순서대로 답해요. <b>전화 문의</b>로 접수된 요청은 남긴 번호로 연락해요(월~토 09:00~19:00).</p>'
      + '<p><b>환불</b> 표시가 붙은 문의는 정산 탭에서 결제 내역을 먼저 확인한 뒤 전액 취소를 진행해요.</p>'
      + '<p>확정된 예약의 1:1 채팅은 환자 앱 대화방에 그대로 저장돼요.</p>'
      + '<div class="g-actions">'
      + '<a class="btn soft sm" href="' + KAKAO_URL + '" target="_blank" rel="noopener noreferrer">' + icon('chat', { size: 16 }) + '카카오 채널</a>'
      + '<a class="btn line sm" href="tel:' + SUPPORT_TEL.replace(/[^0-9]/g, '') + '">' + icon('phone', { size: 16 }) + '고객센터 ' + SUPPORT_TEL.slice(-4) + '</a>'
      + '</div></div></section>';
    return html;
  };

  /* ---------- 1:1 채팅 시트 ---------- */
  OPS.chatSheetModel = function (bookingId) {
    var bk = OPS.findIntake(bookingId);
    var ch = OPS.state.chats[bookingId];
    var name = bk ? (bk.name || '고객') : '1:1 채팅';
    var sm = OPS.statusMeta(bk ? bk.status : 'confirmed');
    var digits = OPS.digits(bk && bk.phone ? bk.phone : '');
    var html = '<div class="op-detail">';
    html += '<div class="d-chips"><span class="op-chip is-consult">1:1 채팅</span>'
      + '<span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span>'
      + (bk && bk.passName ? '<span class="op-chip is-gray">' + esc(bk.passName) + '</span>' : '') + '</div>';
    if (bk) {
      html += '<p class="d-sub">' + esc([bk.region, (bk.dateIso ? OPS.fmtDay(bk.dateIso) + ' ' + (bk.time || '') : '')].filter(Boolean).join(' · ')) + ' · ' + esc(bk.id || '') + '</p>';
    }
    if (digits) {
      html += '<div class="op-phone-acts">'
        + '<a class="btn soft" href="tel:' + esc(digits) + '">' + icon('phone', { size: 18 }) + '전화 걸기</a>'
        + '<a class="btn line" href="sms:' + esc(digits) + '">' + icon('mail', { size: 18 }) + '문자 보내기</a>'
        + '</div>';
    }
    /* 스레드 */
    if (!ch || (ch.loading && !ch.msgs.length)) {
      html += '<div class="op-loading" style="margin:8px 0 0"><i></i><i></i><i></i><p>대화를 불러오는 중이에요</p></div>';
    } else if (ch.error && !ch.msgs.length) {
      html += '<p class="op-st-err" role="alert">' + esc(OPS.errText(ch.error)) + '</p>';
    } else if (!ch.msgs.length) {
      html += '<div class="op-empty" style="margin:8px 0 0;padding:22px 12px"><b>아직 대화가 없어요</b><p>첫 메시지를 보내면 환자 앱 1:1 채팅에 표시돼요.</p></div>';
    } else {
      html += '<div class="op-thread">' + ch.msgs.map(function (m) {
        var mine = m.from !== 'patient';
        var who = m.from === 'patient' ? '고객' : (m.from === 'admin' ? '운영팀' : (m.from === 'teacher' ? '선생님' : ''));
        return '<div class="op-msg' + (mine ? ' me' : '') + '" data-msg-from="' + esc(m.from || '') + '"><div class="bubble">' + esc(m.text || '') + '</div>'
          + '<span class="stamp">' + esc(who + ' · ' + OPS.fmtAtShort(m.at || '')) + '</span></div>';
      }).join('') + '</div>';
    }
    /* 답장(환자 앱 1:1 채팅으로 저장) */
    html += '<div class="op-reply"><input id="opsChatReply" type="text" maxlength="500" placeholder="환자에게 보낼 메시지" aria-label="환자에게 보낼 메시지" autocomplete="off">'
      + '<button type="button" data-act="chat-send" data-booking="' + esc(bookingId) + '" aria-label="보내기" disabled>' + icon('send', { size: 21 }) + '</button></div>';
    html += '<p class="op-st-err" id="opsSheetErr" role="alert" hidden></p>';

    /* 상태 변경 */
    if (bk) {
      html += '<div class="op-st-wrap"><h4>상태 변경</h4><div class="op-st-btns">';
      OPS.BOOKING_TARGETS.forEach(function (t) {
        var busy = !!OPS.state.busy['intake:' + bk.id + ':' + t.key];
        var on = String(bk.status) === t.key;
        html += '<button class="op-stbtn' + (t.danger ? ' is-danger' : '') + '" type="button" data-set-status="' + t.key + '" aria-pressed="' + (on ? 'true' : 'false') + '"' + (busy ? ' disabled' : '') + '>' + esc(busy ? '처리 중…' : t.label) + '</button>';
      });
      html += '</div></div>';
    }
    html += '</div>';
    return { title: name, html: html, foot: '' };
  };

  OPS.sendChatReply = function (bookingId) {
    var inp = document.getElementById('opsChatReply');
    var text = String((inp && inp.value) || '').trim();
    if (!text || !bookingId) return;
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 서버에는 반영되지 않아요.'); return; }
    if (OPS.state.busy['chat:' + bookingId]) return;
    OPS.state.busy['chat:' + bookingId] = true;
    OPS.setSheetError('');
    OPS.apiPost('/api/chat/messages', { bookingId: bookingId, text: text }).then(function (x) {
      delete OPS.state.busy['chat:' + bookingId];
      if (x.status === 200 && x.body && x.body.ok === true) {
        if (inp) inp.value = '';
        OPS.auditLog('채팅 답장', bookingId + ' · ' + text.slice(0, 30));
        OPS.loadChat(bookingId, true).then(function () { OPS.renderSheet(); OPS.render(); });
        OPS.toast('메시지를 보냈어요');
      } else {
        var code = (x.body && x.body.error) || ('http_' + x.status);
        OPS.setSheetError(code === 'chat_locked' ? '확정된 예약만 대화할 수 있어요.' : OPS.errText(code));
      }
    }).catch(function (err) {
      delete OPS.state.busy['chat:' + bookingId];
      OPS.setSheetError(OPS.errText((err && err.code) || 'network'));
    });
  };
})();
