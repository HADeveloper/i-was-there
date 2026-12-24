// A clean still from inside a story, no words on screen: node tools/still.mjs <story> <beat> <seconds> <out.jpg> [port] [WxH] ["js run over (w,d) before the picture"]
import { chromium } from 'playwright';
const [id, from, secs, out, port = 5210, size = '1920x1080', js = ''] = process.argv.slice(2), [width, height] = size.split('x').map(Number);
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal', '--enable-gpu', '--mute-audio'] }), p = await b.newPage({ viewport: { width, height } }); p.on('pageerror', e => console.log('ERR', e.message));
await p.goto(`http://localhost:${port}/world.html?shot&story=${id}&from=${from}&auto&q=high`); await p.waitForFunction('window.__world?.dir', null, { timeout: 60000 }); await p.addStyleTag({ content: 'body *:not(canvas):not(:has(canvas)) { opacity: 0 !important }' });
await p.waitForTimeout(+secs * 1000); if (js) { await p.evaluate(j => new Function('w', 'd', j)(__world.w, __world.dir), js); await p.waitForTimeout(1200); }
await p.evaluate(() => { const d = __world.dir; if (d?.marker) d.marker.sprite.visible = d.aim.sprite.visible = false; }); await p.screenshot({ path: out, type: 'jpeg', quality: 92, timeout: 45000 }); console.log(out, await p.evaluate(() => __world.beat)); await b.close();
