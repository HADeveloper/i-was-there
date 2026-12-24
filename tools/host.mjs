// Looks at the heavenly host with nothing else going on: node tools/host.mjs [port] [pitch degrees] [low]
import { chromium } from 'playwright';
const [port = 5210, pitch = 14, low = ''] = process.argv.slice(2), b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal', '--enable-gpu', '--mute-audio'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } });
p.on('pageerror', e => console.log('ERR', e.message)); p.on('console', m => /host|shader|THREE/i.test(m.text()) && console.log(m.text().slice(0, 600)));
await p.goto(`http://localhost:${port}/world.html?shot${low ? '&q=low' : ''}`); await p.waitForFunction('window.__world?.ready', null, { timeout: 45000 });
await p.evaluate(pitch => { const w = __world; w.time('night'); const q = w.w.at(['fold', 0, 0]); w.w.put(q, w.w.placeYaw('fold') + Math.PI, pitch); w.w.people.host(1); }, +pitch); await p.waitForTimeout(9000);
await p.screenshot({ path: 'art/tmp/host.jpg', type: 'jpeg', quality: 90 }); console.log(JSON.stringify(await p.evaluate(() => __world.stats()))); await b.close();
