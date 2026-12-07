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
  // reserved for the photo of today's lighting (son of Zeidi) - a tilted print, caption below
  placeholder: `<div style="position:absolute;left:120px;top:110px;width:1000px;padding:24px 24px 26px;background:#f7f3ea;transform:rotate(-1.2deg);box-shadow:4px 8px 22px rgba(60,40,20,.22)">
    <div style="height:620px;background:#e6ddcc;display:flex;align-items:center;justify-content:center;color:#9a8b76;font-family:David;font-size:34px">כאן תיכנס התמונה</div></div>
    <div style="position:absolute;left:60px;width:1120px;top:830px;text-align:center;font-family:David;font-size:38px;line-height:1.55">בנו חביבו הרה״ג ר׳ מנחם מנדל שווימר שליט״א<br><span style="color:#5c4d3d;font-size:33px">בהדלקת נרות חנוכה על חנוכיית סבינו היקר, חנוכה תשפ״ז</span></div>
    <div class="box" style="left:1180px;right:40px;top:0;bottom:0"><div style="font-size:100px;font-weight:600;line-height:1.3">בימים ההם<br>בזמן הזה</div></div>`,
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
