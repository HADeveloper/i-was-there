// The picture shown when someone shares the link. node tools/share.mjs -> public/share.jpg
import { chromium } from 'playwright'; import fs from 'fs';
const f = n => fs.readFileSync(`node_modules/@fontsource/${n}`).toString('base64'), im = fs.readFileSync('art/keys/star.jpg').toString('base64');
const b = await chromium.launch({ channel: 'chrome' }), p = await b.newPage({ viewport: { width: 1200, height: 630 } });
await p.setContent(`<style>@font-face{font-family:F;src:url(data:font/woff2;base64,${f('im-fell-double-pica/files/im-fell-double-pica-latin-400-normal.woff2')})}body{margin:0;width:1200px;height:630px;background:url(data:image/jpeg;base64,${im}) 0 100%/1200px auto;color:#f6ecd8;font-family:F;position:relative}div{position:absolute;left:430px;top:110px;text-shadow:0 2px 24px #000a}h1{font-size:128px;font-weight:400;margin:0;line-height:1}p{font-size:46px;margin:14px 0 0 6px}</style><div><h1>I Was There</h1><p>Walk through the first Christmas</p></div>`);
await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: 'public/share.jpg', type: 'jpeg', quality: 88 }); await b.close();
