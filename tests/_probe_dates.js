const fs = require('fs'), path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const dom = new JSDOM(HTML, { runScripts: 'dangerously', url: 'https://ttokttok.test/?auth=demo&intro=0&skipTutorial=1', virtualConsole: new VirtualConsole(), pretendToBeVisual: true });
const w = dom.window, d = w.document;

function badDateText(root) {
  const out = [];
  const skip = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT']);
  const walk = (el) => {
    if (skip.has(el.tagName)) return;
    if (el.closest && el.closest('.sprite, svg, .bar-lab, .settle-chart, .dday-badge, .date-chip, .week-chip')) return;
    if (el.closest && el.closest('.sheet-backdrop:not(.is-open), .backdrop:not(.is-open), .gate:not(.is-open), [hidden]')) return;
    const own = Array.from(el.childNodes).filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ').replace(/\s+/g, ' ').trim();
    if (own) {
      const md = own.match(/(?<![\d.])(\d{1,2})\.(\d{2})(?![\d.])(?!\s*\()/g) || [];
      md.forEach((s) => {
        const [mo, da] = s.split('.').map(Number);
        if (mo < 1 || mo > 12 || da < 1 || da > 31) return;
        const i = own.indexOf(s);
        const before = own.slice(0, i);
        if (before.split('(').length > before.split(')').length) return;
        if (/\d{1,2}\.\d{1,2}\s*~/.test(own) || /~\s*\d{1,2}\.\d{1,2}/.test(own)) return;
        out.push({ s, own: own.slice(0, 40), html: el.outerHTML.slice(0, 200) });
      });
    }
    Array.from(el.children).forEach(walk);
  };
  walk(root);
  return out;
}

(async () => {
  const until = Date.now() + 15000; while (!w.__ttokttokBooted && Date.now() < until) await sleep(20);
  await sleep(600);
  d.querySelector('[data-login="customer"]') && d.querySelector('[data-login="customer"]').click();
  await sleep(800);
  const bad = badDateText(d.querySelector('#screen-home') || d.body);
  console.log('count', bad.length);
  bad.slice(0, 8).forEach((x) => console.log(x.s, '|', x.own, '|', x.html));
  process.exit(0);
})();
