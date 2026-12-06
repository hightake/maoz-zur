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
  title: `<div class="box" style="right:1210px;left:50px;top:0;bottom:0">
    <div style="font-size:132px;font-weight:600;line-height:1.1">מעוז צור</div>
    <div style="width:120px;border-top:1.5px solid #8c7a62;margin:30px 0 34px"></div>
    <div style="font-size:42px;line-height:1.55">בנוסח האהוב של סבינו היקר<br>ר׳ יונתן בנימין ביינוש זצ״ל</div>
    <div style="font-size:34px;line-height:1.5;margin-top:34px;color:#5c4d3d">לרגל חידוש החנוכיה, חנוכה תשפ״ז</div></div>`,
  thanks: `<div class="box" style="left:260px;right:260px;top:0;bottom:0">
    <div style="font-size:30px;color:#7a6a58;letter-spacing:.06em;margin-bottom:34px">תודות</div>
    <div style="font-size:52px;line-height:1.6">תודות לנכדו חביבו ר׳ אלתר נפתלי שווימר ני״ו ובניו שיחי׳<br>על הסיוע בשימור הנוסח בשביל כולנו.</div></div>`,
  placeholder: `<div class="box" style="left:300px;right:300px;top:0;bottom:0">
    <div style="font-size:40px;color:#8a7b69;line-height:1.6">כאן ייכנסו תמונות החנוכיה<br><span style="font-size:32px">לפני ואחרי החידוש</span></div></div>`,
  closing: `<div class="box" style="right:900px;left:60px;top:0;bottom:0">
    <div style="font-size:96px;font-weight:600;line-height:1.35">א פריילעכן<br>לעכטיגע חנוכה</div></div>`,
};
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const [k, html] of Object.entries(slides)) {
    await p.setContent(`<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><style>${css}</style></head><body>${html}</body></html>`, { waitUntil: 'load' });
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(out, k + '.png'), omitBackground: true });
  }
  await b.close();
})();
