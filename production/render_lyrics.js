// Renders the lyrics panel (480x1080, transparent) for every verse x highlight state.
// usage: node render_lyrics.js OUT_DIR
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
const data = JSON.parse(fs.readFileSync(path.join(__dirname, 'lyrics.json'), 'utf8'));
const F = 'file://' + path.join(__dirname, 'assets/fonts/');

function rnd(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
// pencil stroke: slightly uneven baseline, tapering ends, light graphite
function pencil(w, seed) {
  const r = rnd(seed * 7919 + 13); const pts = []; const n = 14;
  for (let i = 0; i <= n; i++) pts.push([i * w / n, 4 + (r() - .5) * 2.2 + Math.sin(i / n * Math.PI) * 1.2]);
  let d = `M${pts[0][0]},${pts[0][1]}`;
  for (let i = 1; i < pts.length; i++) { const [x, y] = pts[i], [px, py] = pts[i - 1]; d += ` Q${px},${py} ${(x + px) / 2},${(y + py) / 2}`; }
  return d;
}
function verseHtml(v, active) {
  const lines = v.lines.map((ln, li) => {
    const rows = ln.map((t, ri) => {
      let txt = t;
      if (li === 0 && ri === 0) txt = t.replace(/^(\S[֑-ׇ]*)/, '<span class="cap">$1</span>');
      const on = li === active;
      return `<div class="row r${ri}"><span class="t">${txt}${on ? `<svg class="u" data-seed="${li * 2 + ri + 1}"></svg>` : ''}</span></div>`;
    }).join('');
    return `<div class="line">${rows}</div>`;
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
  .cap{font-weight:700;font-size:1.5em;line-height:0;}
  svg.u{position:absolute;left:-4px;right:-4px;bottom:-2px;height:9px;overflow:visible}
  </style></head><body><div class="page">
  <div class="head">מָעוֹז צוּר</div>
  <div class="num">${v.num}</div>${lines}</div>
  <script>
  ${rnd.toString()} ${pencil.toString()}
  document.querySelectorAll('svg.u').forEach(s=>{const w=s.parentElement.offsetWidth+8;
    s.setAttribute('viewBox','0 0 '+w+' 9');s.setAttribute('width',w);
    s.innerHTML='<path d="'+pencil(w,+s.dataset.seed)+'" fill="none" stroke="#5b5148" stroke-opacity=".62" stroke-width="2.3" stroke-linecap="round"/>';});
  </script></body></html>`;
}
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 480, height: 1080 } });
  for (let vi = 0; vi < data.verses.length; vi++) for (let a = -1; a < 4; a++) {
    await p.setContent(verseHtml(data.verses[vi], a), { waitUntil: 'load' });
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(out, `v${vi}_${a < 0 ? 'n' : a}.png`), omitBackground: true });
  }
  await b.close();
})();
