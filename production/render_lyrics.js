// Renders the lyrics panel (480x1080, transparent) for every verse x highlight state.
// usage: node render_lyrics.js OUT_DIR [STYLE]
//   STYLE = marker (soft highlighter behind the line) | fade (other lines pale) | ink (line in red-brown ink)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
const STYLE = process.argv[3] || 'marker';
const data = JSON.parse(fs.readFileSync(path.join(__dirname, 'lyrics.json'), 'utf8'));
const F = 'file://' + path.join(__dirname, 'assets/fonts/');

function rnd(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
// a highlighter swipe: a band with slightly uneven edges, like a real marker stroke
function swipe(w, h, seed) {
  const r = rnd(seed * 7919 + 13), n = 10, top = [], bot = [];
  for (let i = 0; i <= n; i++) { const x = i * w / n; top.push([x, 2 + (r() - .5) * 3]); bot.push([x, h - 2 + (r() - .5) * 3]); }
  let d = `M${top[0][0]},${top[0][1]}`; top.slice(1).forEach(p => d += ` L${p[0]},${p[1]}`);
  d += ` Q${w + 4},${h / 2} ${bot[n][0]},${bot[n][1]}`;
  bot.reverse().slice(1).forEach(p => d += ` L${p[0]},${p[1]}`);
  return d + ` Q-4,${h / 2} ${top[0][0]},${top[0][1]} Z`;
}
function verseHtml(v, active) {
  const lines = v.lines.map((ln, li) => {
    const on = li === active;
    const rows = ln.map((t, ri) => {
      let txt = t;
      if (li === 0 && ri === 0) txt = t.replace(/^(\S[֑-ׇ]*)/, '<span class="cap">$1</span>');
      const mk = on && STYLE === 'marker' ? `<svg class="m" data-seed="${li * 2 + ri + 1}"></svg>` : '';
      return `<div class="row r${ri}"><span class="t">${mk}<span class="w">${txt}</span></span></div>`;
    }).join('');
    const cls = active < 0 ? '' : on ? ' on' : ' off';
    return `<div class="line${cls}">${rows}</div>`;
  }).join('');
  return `<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>
  @font-face{font-family:David;src:url('${F}DavidLibre-Regular.ttf')}
  @font-face{font-family:David;font-weight:700;src:url('${F}DavidLibre-Bold.ttf')}
  @font-face{font-family:Frank;src:url('${F}FrankRuhlLibre-VF.ttf')}
  html,body{margin:0;background:transparent}
  body{width:480px;height:1080px;position:relative;color:#2a1f16;font-family:David,serif}
  .page{position:absolute;right:30px;left:14px;top:50%;transform:translateY(-50%)}
  .head{font-family:Frank;font-size:25px;color:#7a6a58;text-align:center;letter-spacing:.04em;padding-bottom:10px;border-bottom:1px solid #b9a98f;margin-bottom:34px}
  .num{font-size:30px;color:#7a6a58;margin-bottom:10px}
  .line{margin-bottom:26px}
  .row{font-size:44px;line-height:1.42;white-space:nowrap}
  .r1{padding-right:40px}
  .t{position:relative;display:inline-block}
  .w{position:relative}
  .cap{font-weight:700;font-size:1.5em;line-height:0;}
  svg.m{position:absolute;left:-8px;right:-8px;top:8px;bottom:2px;overflow:visible}
  ${STYLE === 'fade' ? '.line.off{color:#b3a593}' : ''}
  ${STYLE === 'ink' ? '.line.on{color:#8a2a17}' : ''}
  </style></head><body><div class="page">
  <div class="head">מָעוֹז צוּר</div>
  <div class="num">${v.num}</div>${lines}</div>
  <script>
  ${rnd.toString()} ${swipe.toString()}
  document.querySelectorAll('svg.m').forEach(s=>{const w=s.parentElement.offsetWidth+16,h=s.parentElement.offsetHeight-10;
    s.setAttribute('viewBox','0 0 '+w+' '+h);s.setAttribute('width',w);s.setAttribute('height',h);
    s.innerHTML='<path d="'+swipe(w,h,+s.dataset.seed)+'" fill="#ecd27e" fill-opacity=".62"/>';});
  </script></body></html>`;
}
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 480, height: 1080 } });
  for (let vi = 0; vi < data.verses.length; vi++) for (let a = -1; a < data.verses[vi].lines.length; a++) {
    await p.setContent(verseHtml(data.verses[vi], a), { waitUntil: 'load' });
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(out, `v${vi}_${a < 0 ? 'n' : a}.png`), omitBackground: true });
  }
  await b.close();
})();
