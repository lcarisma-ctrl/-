// 똑똑쌤 리뉴얼 — 아이콘 세트 (인라인 SVG, 24px 그리드 / 1.8 stroke)
const S = 'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"';

const PATHS = {
  home: `<path d="M3.5 10.6 12 3.6l8.5 7"/><path d="M5.6 9.3V20a.9.9 0 0 0 .9.9h11a.9.9 0 0 0 .9-.9V9.3"/><path d="M9.6 20.9v-6.2a.6.6 0 0 1 .6-.6h3.6a.6.6 0 0 1 .6.6v6.2"/>`,
  consult: `<path d="M20.5 11.7c0 4.3-3.8 7.7-8.5 7.7-1 0-2-.1-2.9-.4L4.6 21l1.3-4.2a7.3 7.3 0 0 1-2.4-5.1C3.5 7.4 7.3 4 12 4s8.5 3.4 8.5 7.7z"/><circle cx="8.6" cy="11.7" r="1" fill="currentColor" stroke="none"/><circle cx="12" cy="11.7" r="1" fill="currentColor" stroke="none"/><circle cx="15.4" cy="11.7" r="1" fill="currentColor" stroke="none"/>`,
  search: `<circle cx="11" cy="11" r="6.6"/><path d="m20.2 20.2-4.3-4.3"/>`,
  records: `<path d="M3.5 12.5h4l2.4-6.3 4.3 11.6 2.3-5.3h4"/>`,
  my: `<circle cx="12" cy="8.2" r="3.9"/><path d="M4.6 20.3c.8-3.8 3.8-5.9 7.4-5.9s6.6 2.1 7.4 5.9"/>`,
  bell: `<path d="M6.2 10a5.8 5.8 0 0 1 11.6 0c0 4 1.4 5.5 2.1 6.2H4.1c.7-.7 2.1-2.2 2.1-6.2z"/><path d="M10 19.4a2.1 2.1 0 0 0 4 0"/>`,
  'chev-right': `<path d="m9 5.5 6.5 6.5L9 18.5"/>`,
  'chev-left': `<path d="M15.2 5.5 8.7 12l6.5 6.5"/>`,
  'chev-down': `<path d="m5.5 9 6.5 6.5L18.5 9"/>`,
  heart: `<path d="M12 20.3S4.4 15.7 4.4 10.1A4.3 4.3 0 0 1 12 7.4a4.3 4.3 0 0 1 7.6 2.7c0 5.6-7.6 10.2-7.6 10.2z"/>`,
  'heart-fill': `<path d="M12 20.3S4.4 15.7 4.4 10.1A4.3 4.3 0 0 1 12 7.4a4.3 4.3 0 0 1 7.6 2.7c0 5.6-7.6 10.2-7.6 10.2z" fill="currentColor" stroke="currentColor"/>`,
  phone: `<path d="M6.5 3.9h2.6l1.3 3.3-1.8 1.3a12.3 12.3 0 0 0 5.9 5.9l1.3-1.8 3.3 1.3v2.6a2 2 0 0 1-2.2 2A16.3 16.3 0 0 1 4.5 6.1a2 2 0 0 1 2-2.2z"/>`,
  kakao: `<path d="M12 3.6c-5 0-9 3.2-9 7.1 0 2.5 1.5 4.7 3.9 6l-.9 3.3c-.1.3.2.5.5.3l3.9-2.3c.5.1 1 .2 1.6.2 5 0 9-3.2 9-7.1s-4-7.5-9-7.5z" fill="currentColor" stroke="none"/><path d="M7.7 9.2h8.6v1.6h-3.5v5.1h-1.6v-5.1H7.7z" fill="#fff" stroke="none"/>`,
  check: `<path d="m5 12.6 4.5 4.5L19 7.4"/>`,
  shield: `<path d="M12 3.2 5 6v5.4c0 4.3 3 7.6 7 9.4 4-1.8 7-5.1 7-9.4V6z"/><path d="m9 12 2.2 2.2 3.9-4.2"/>`,
  pin: `<path d="M12 21s6.5-5.6 6.5-11a6.5 6.5 0 1 0-13 0c0 5.4 6.5 11 6.5 11z"/><circle cx="12" cy="10" r="2.3"/>`,
  clock: `<circle cx="12" cy="12" r="8.3"/><path d="M12 7.4V12l3.1 1.9"/>`,
  ticket: `<path d="M4 8.5A1.5 1.5 0 0 1 5.5 7h13A1.5 1.5 0 0 1 20 8.5v1.6a1.9 1.9 0 0 0 0 3.8v1.6a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 15.5v-1.6a1.9 1.9 0 0 0 0-3.8z"/><path d="M14 7.2v9.6" stroke-dasharray="2 2.4"/>`,
  receipt: `<path d="M6.2 3.6h11.6v16.8l-1.9-1.2-1.9 1.2-2-1.2-2 1.2-1.9-1.2-1.9 1.2z"/><path d="M9.2 8.3h5.6M9.2 12h5.6"/>`,
  megaphone: `<path d="M4.5 10.3v3.4a1 1 0 0 0 1 1h2.3l7.7 3.9V5.4l-7.7 3.9H5.5a1 1 0 0 0-1 1z"/><path d="M19 9.4a4 4 0 0 1 0 5.2"/><path d="m8.3 14.7 1 4"/>`,
  help: `<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.6a2.5 2.5 0 1 1 3.7 2.2c-.8.4-1.3 1-1.3 1.9"/><circle cx="12" cy="16.9" r=".9" fill="currentColor" stroke="none"/>`,
  doc: `<path d="M7 3.6h7l4 4v12.8H7z"/><path d="M14 3.6v4h4"/><path d="M10 12h5M10 15.5h5"/>`,
  calendar: `<rect x="3.8" y="5.5" width="16.4" height="15" rx="2.6"/><path d="M3.8 10.2h16.4M8 3.4v4M16 3.4v4"/>`,
  /* v175 — 관리 탭 아이콘(캘린더 + 체크) */
  'cal-check': `<rect x="3.8" y="5.5" width="16.4" height="15" rx="2.6"/><path d="M3.8 10.2h16.4M8 3.4v4M16 3.4v4"/><path d="m8.4 14.7 2.3 2.3 4.5-4.6"/>`,
  'user-plus': `<circle cx="10" cy="8.2" r="3.6"/><path d="M3.6 20c.8-3.4 3.3-5.4 6.4-5.4 1 0 2 .2 2.8.5"/><path d="M18.6 13.8v5.4M15.9 16.5h5.4"/>`,
  'arrow-right': `<path d="M5 12h14M13.2 6l6 6-6 6"/>`,
  plus: `<path d="M12 5v14M5 12h14"/>`,
  close: `<path d="m6.2 6.2 11.6 11.6M17.8 6.2 6.2 17.8"/>`,
  sliders: `<path d="M4 7.5h9M18.5 7.5H20M4 16.5h1.5M11 16.5h9"/><circle cx="15.8" cy="7.5" r="2.3"/><circle cx="8.2" cy="16.5" r="2.3"/>`,
  lock: `<rect x="5" y="10.5" width="14" height="9.8" rx="2.4"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>`,
  users: `<circle cx="9" cy="8.4" r="3.3"/><path d="M3 19.6c.7-3 3-4.8 6-4.8s5.3 1.8 6 4.8"/><path d="M15.6 5.5a3.2 3.2 0 0 1 0 5.8M17.5 14.9c1.9.6 3.2 2.2 3.6 4.5"/>`,
  scan: `<path d="M4 8.2V5.6A1.6 1.6 0 0 1 5.6 4h2.6M15.8 4h2.6A1.6 1.6 0 0 1 20 5.6v2.6M20 15.8v2.6a1.6 1.6 0 0 1-1.6 1.6h-2.6M8.2 20H5.6A1.6 1.6 0 0 1 4 18.4v-2.6"/><circle cx="12" cy="8.6" r="1.9"/><path d="M8.3 16.8c.9-2.3 2.1-3.4 3.7-3.4s2.8 1.1 3.7 3.4"/>`,
  grid: `<rect x="4" y="4" width="7" height="7" rx="2"/><rect x="13" y="4" width="7" height="7" rx="2"/><rect x="4" y="13" width="7" height="7" rx="2"/><path d="M16.5 13.8v5.4M13.8 16.5h5.4"/>`,
  quote: `<path d="M9.5 6.5c-3 1-4.5 3-4.5 6v5h5.5v-5.5H7.8c0-1.6.6-2.6 1.7-3.2zM19 6.5c-3 1-4.5 3-4.5 6v5H20v-5.5h-2.7c0-1.6.6-2.6 1.7-3.2z"/>`,
  report: `<path d="M6.5 3.6h11a1 1 0 0 1 1 1v14.8a1 1 0 0 1-1 1h-11a1 1 0 0 1-1-1V4.6a1 1 0 0 1 1-1z"/><path d="M9 16.5v-3.2M12 16.5v-6M15 16.5V9"/>`,
  info: `<circle cx="12" cy="12" r="8.6"/><path d="M12 11v5.2"/><circle cx="12" cy="7.9" r=".9" fill="currentColor" stroke="none"/>`,
  camera: `<path d="M4.2 8.4A1.6 1.6 0 0 1 5.8 6.8h2.1l1.2-1.9h5.8l1.2 1.9h2.1a1.6 1.6 0 0 1 1.6 1.6v9a1.6 1.6 0 0 1-1.6 1.6H5.8a1.6 1.6 0 0 1-1.6-1.6z"/><circle cx="12" cy="12.9" r="3.3"/>`,
  spark: `<path d="M12 3.6c.5 4.5 2.4 6.4 6.9 6.9-4.5.5-6.4 2.4-6.9 6.9-.5-4.5-2.4-6.4-6.9-6.9 4.5-.5 6.4-2.4 6.9-6.9z"/>`,
  wallet: `<path d="M4 7.5A1.8 1.8 0 0 1 5.8 5.7h11.4A1.8 1.8 0 0 1 19 7.5v1H5.8A1.8 1.8 0 0 0 4 10.3z"/><path d="M4 10.3a1.8 1.8 0 0 1 1.8-1.8H19a1 1 0 0 1 1 1v7.8a1.8 1.8 0 0 1-1.8 1.8H5.8A1.8 1.8 0 0 1 4 17.3z"/><circle cx="16" cy="13.8" r="1" fill="currentColor" stroke="none"/>`,
  refresh: `<path d="M20 11.2A8 8 0 0 0 5.7 6.1L4 8"/><path d="M4 4.4V8h3.6"/><path d="M4 12.8a8 8 0 0 0 14.3 5.1L20 16"/><path d="M20 19.6V16h-3.6"/>`,
  verified: `<path d="M12 3.4l2.2 1.6 2.7-.2.9 2.6 2.4 1.2-.9 2.6.9 2.6-2.4 1.2-.9 2.6-2.7-.2L12 20.6l-2.2-1.6-2.7.2-.9-2.6-2.4-1.2.9-2.6-.9-2.6 2.4-1.2.9-2.6 2.7.2z"/><path d="m8.8 12.2 2.2 2.2 4.3-4.6"/>`,
  share: `<path d="M12 15.2V4.2"/><path d="m7.9 8.1 4.1-4.1 4.1 4.1"/><path d="M5 12.6v5.2a1.8 1.8 0 0 0 1.8 1.8h10.4a1.8 1.8 0 0 0 1.8-1.8v-5.2"/>`,
  activity: `<path d="M3.6 12.4h3.3l2.2-5.6 3.9 11 2.2-5.4h5.2"/>`,
  walk: `<circle cx="12.8" cy="4.4" r="1.8"/><path d="M13.2 8.2 9.8 10.9l1.2 4.2-2.1 5"/><path d="m11 15.1 3.2 2.6.7 3.3"/><path d="m13.2 8.2 3.4 2.2 2.4-.7"/>`,
  minus: `<path d="M5 12h14"/>`,
  'check-circle': `<circle cx="12" cy="12" r="8.5"/><path d="m8.4 12.3 2.5 2.5 4.7-5.1"/>`,
  timer: `<circle cx="12" cy="13.2" r="7.6"/><path d="M12 9.2v4l2.6 1.6"/><path d="M9.4 3.4h5.2"/>`,
  // v3 추가 아이콘
  users: `<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>`,
  chat: `<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>`,
  user: `<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>`,
  'check-lg': `<path d="M20 6 9 17l-5-5"/>`,
  x: `<path d="M18 6 6 18M6 6l12 12"/>`,
  'badge-check': `<path d="M3.85 8.62a4 4 0 0 1 4.78-4.77 4 4 0 0 1 6.74 0 4 4 0 0 1 4.78 4.78 4 4 0 0 1 0 6.74 4 4 0 0 1-4.77 4.78 4 4 0 0 1-6.75 0 4 4 0 0 1-4.78-4.77 4 4 0 0 1 0-6.76Z"/><path d="m9 12 2 2 4-4"/>`,
  refund: `<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>`,
  file: `<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4M10 9H8M16 13H8M16 17H8"/>`,
  type: `<path d="M4 7V4h16v3M9 20h6M12 4v16"/>`,
  send: `<path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>`,
  card: `<rect x="2" y="5" width="20" height="14" rx="3"/><path d="M2 10h20"/>`,
  brain: `<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"/>`,
  bone: `<path d="M17 10c.7-.7 1.69 0 2.5 0a2.5 2.5 0 1 0 0-5 .5.5 0 0 1-.5-.5 2.5 2.5 0 1 0-5 0c0 .81.7 1.8 0 2.5l-7 7c-.7.7-1.69 0-2.5 0a2.5 2.5 0 0 0 0 5c.28 0 .5.22.5.5a2.5 2.5 0 1 0 5 0c0-.81-.7-1.8 0-2.5Z"/>`,
  hand: `<path d="M18 11V6.5a1.5 1.5 0 0 0-3 0V11m0-5.5v-2a1.5 1.5 0 0 0-3 0V11m0-7.5a1.5 1.5 0 0 0-3 0V12m6-1a1.5 1.5 0 0 1 3 0v3c0 3.5-2.5 7-7 7s-6-2-7.5-5L2.6 13c-.4-1 .8-2 1.7-1.4L6 13V6.5a1.5 1.5 0 0 1 3 0"/>`,
  speech: `<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/>`,
  baby: `<path d="M9 12h.01M15 12h.01M10 16c.5.3 1.2.5 2 .5s1.5-.2 2-.5"/><path d="M19 6.3a9 9 0 0 1 1.8 3.9 2 2 0 0 1 0 3.6 9 9 0 0 1-17.6 0 2 2 0 0 1 0-3.6A9 9 0 0 1 12 3c2 0 3.5 1.1 3.5 2.5s-.9 2.5-2 2.5c-.8 0-1.5-.4-1.5-1"/>`,
  pause: `<rect x="7" y="5.5" width="3.4" height="13" rx="1"/><rect x="13.6" y="5.5" width="3.4" height="13" rx="1"/>`,
  play: `<path d="M8 5.2v13.6L19 12z"/>`,
};

export function icon(name, opts = {}) {
  const { size = 22, cls = '', stroke = 1.8, label = '' } = opts;
  const body = PATHS[name] || '';
  const a11y = label ? `role="img" aria-label="${label}"` : 'aria-hidden="true"';
  return `<svg class="ic ${cls}" width="${size}" height="${size}" viewBox="0 0 24 24" ${S} stroke-width="${stroke}" ${a11y} xmlns="http://www.w3.org/2000/svg">${body}</svg>`;
}

// 파트너 프로필 일러스트 아바타 (실제 인물 사진 아님 — 밝고 따뜻한 블루/크림톤 아바타 카드)
export function bustSVG(cls = 'photo-slot__fig') {
  return `<svg class="${cls}" viewBox="0 0 200 250" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">
    <circle cx="100" cy="106" r="88" fill="#FFFFFF" opacity=".55"/>
    <path d="M24 250c3-49 34-83 76-89 42 6 73 40 76 89z" fill="#5B9CFF"/>
    <path d="M24 250c3-49 34-83 76-89v89z" fill="#4A8DF5" opacity=".75"/>
    <path d="M84 172c4 10 10 19 16 26 6-7 12-16 16-26l-16 34z" fill="#FFFFFF" opacity=".95"/>
    <rect x="88" y="126" width="24" height="40" rx="11" fill="#EFC9AE"/>
    <ellipse cx="100" cy="94" rx="34" ry="38" fill="#F7D9C2"/>
    <circle cx="66" cy="96" r="7" fill="#EFC9AE"/><circle cx="134" cy="96" r="7" fill="#EFC9AE"/>
    <path d="M65 92c-3-33 13-52 35-52s38 19 35 52c-6-20-17-30-35-30s-29 10-35 30z" fill="#22406B"/>
    <path d="M85 97c2.5-3 6.5-3 9 0M106 97c2.5-3 6.5-3 9 0" stroke="#3A5A80" stroke-width="2.6" stroke-linecap="round" fill="none"/>
    <path d="M92 113c4 4.5 12 4.5 16 0" stroke="#C07C62" stroke-width="2.6" stroke-linecap="round" fill="none"/>
    <ellipse cx="79" cy="107" rx="6" ry="3.6" fill="#F2A98C" opacity=".55"/>
    <ellipse cx="121" cy="107" rx="6" ry="3.6" fill="#F2A98C" opacity=".55"/>
    <rect x="124" y="198" width="24" height="28" rx="6" fill="#FFFFFF" opacity=".92"/>
    <rect x="129" y="205" width="14" height="3.4" rx="1.7" fill="#5B9CFF"/>
    <rect x="129" y="213" width="9" height="3.4" rx="1.7" fill="#A9C8F5"/>
  </svg>`;
}
