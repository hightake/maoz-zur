// Renders the text overlays (1920x1080, transparent) for title / thanks / placeholder / closing.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
const F = 'file://' + path.join(__dirname, 'assets/fonts/');
const css = `@font-face{font-family:Frank;src:url('${F}FrankRuhlLibre-VF.ttf')}
@font-face{font-family:David;src:url('${F}DavidLibre-Regular.ttf')}
html,body{margin:0;background:transparent}
body{width:1920px;height:1080px;position:relative;color:#2a1f16;font-family:Frank,serif}
.box{position:absolute;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}`;
const slides = {
  title: `<div class="box" style="right:1200px;left:40px;top:0;bottom:0">
    <div style="font-size:128px;font-weight:600;line-height:1.1">מעוז צור</div>
    <div style="width:120px;border-top:1.5px solid #8c7a62;margin:28px 0 30px"></div>
    <div style="font-size:38px;line-height:1.55">בנוסח האהוב של סבינו היקר<br>עוד ממונקאטש אינדערהיים</div>
    <div style="font-size:42px;line-height:1.5;margin-top:14px;font-weight:600">ר׳ יונתן בנימין ביינוש שווימר זצ״ל</div>
    <div style="font-size:34px;line-height:1.5;margin-top:32px;color:#5c4d3d">לרגל חידוש החנוכיה, חנוכה תשפ״ז</div></div>`,
  thanks: `<div class="box" style="left:200px;right:200px;top:0;bottom:0">
    <div style="font-size:72px;font-weight:600;margin-bottom:12px">התודה והברכה</div>
    <div style="width:120px;border-top:1.5px solid #8c7a62;margin:18px 0 40px"></div>
    <div style="font-size:50px;line-height:1.65">לנכדו חביבו ר׳ אלטר נפתלי שווימר ובנו היקר חזקי ני״ו<br>ולמשפ׳ זיכרמן<br>על הסיוע בשימור הנוסח בשביל כולנו</div></div>`,
  // "in our time": today's lighting on the renewed menorah - prints are laid by compose.py, this is the text
  placeholder: `<div style="position:absolute;left:40px;width:1200px;top:822px;text-align:center;font-family:Frank;line-height:1.45">
    <div style="font-size:44px;font-weight:600">בנו חביבו הרה״ג ר׳ מנחם מנדל שווימר שליט״א</div>
    <div style="font-size:34px;color:#5c4d3d;margin-top:6px">בהדלקת נרות חנוכה על חנוכיית סבינו היקר, חנוכה תשפ״ז</div></div>
    <div class="box" style="left:1260px;right:40px;top:0;bottom:0"><div style="font-size:100px;font-weight:600;line-height:1.3">בימים ההם<br>בזמן הזה</div></div>`,
  closing: `<div class="box" style="right:900px;left:60px;top:0;bottom:0">
    <div style="font-size:96px;font-weight:600;line-height:1.35">א פריילעכן<br>לעכטיגע חנוכה</div></div>`,
};
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const [k, html] of Object.entries(slides)) {
    const f = path.join(out, k + '.html');   // load from a file so fonts are allowed to load
    fs.writeFileSync(f, `<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>${css}</style></head><body>${html}</body></html>`);
    await p.goto('file://' + f, { waitUntil: 'load' });
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(out, k + '.png'), omitBackground: true });
  }
  await b.close();
})();
