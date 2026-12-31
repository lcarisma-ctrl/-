/* ==========================================================================
   똑똑쌤 v252 — 선생님 화면 진입 스텁 (#screen=tp-home)
   · 이번 v252에서는 깨지지 않는 v3 선생님 진입 스텁만 둔다 — 5탭(오늘·일정·환자·일지·정산)은 v253에서 전면 재구축.
   · 환자 앱 · 운영 콘솔 전환 버튼만 깔끔하게 연결한다.
   ========================================================================== */
(function () {
  'use strict';
  var OPS = window.OPS;
  if (!OPS) return;
  var icon = OPS.icon;

  OPS.teacherHtml = function () {
    var admin = OPS.isAdmin();
    return '<section class="op-stub" aria-label="선생님 화면">'
      + '<div class="op-bar"><button class="iconbtn" type="button" data-act="teacher-back" aria-label="뒤로">' + icon('chev-left', { size: 23 }) + '</button><h1>선생님 화면</h1></div>'
      + '<div class="op-stub-card">'
      + '<div class="s-ic" aria-hidden="true">' + icon('file-check', { size: 30 }) + '</div>'
      + '<h2>선생님 페이지를 새로 준비하고 있어요</h2>'
      + '<p>오늘 방문 · 일정 · 환자 · 2분 일지 · 정산을 선생님 한 분께 맞춘 새 화면으로 다음 업데이트(v253)에서 열어요.</p>'
      + '<ul class="op-stub-list">'
      + '<li>' + icon('calendar', { size: 18 }) + '오늘 방문 · 이번 주 일정<small>준비 중</small></li>'
      + '<li>' + icon('people', { size: 18 }) + '환자 목록 · 2분 빠른 일지<small>준비 중</small></li>'
      + '<li>' + icon('bank', { size: 18 }) + '회차별 정산 · 지급 예정<small>준비 중</small></li>'
      + '</ul>'
      + '<div class="op-stub-acts">'
      + (admin ? '<a class="btn soft" href="#screen=admin">운영 콘솔 보기</a>' : '')
      + '<a class="btn line" href="index.html?v=252">환자 앱으로 돌아가기</a>'
      + '</div></div>'
      + '<p class="op-stub-note">운영 콘솔과 같은 로그인 세션을 써요. 선생님 로그인은 새 화면과 함께 열려요.</p>'
      + '</section>';
  };
})();
