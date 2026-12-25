// Opens the Christmas book, photographs its list of chapters, starts one, and names every file that is missing. node tools/chapters.mjs [port] [chapter number]
import { chromium } from 'playwright';
const port = process.argv[2] || 5222, nth = +(process.argv[3] || 1);
setTimeout(() => { console.log('too long'); process.exit(1); }, 70000).unref();
const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } });
p.on('response', r => r.status() >= 400 && console.log(r.status(), r.url())); p.on('pageerror', e => console.log('ERR', e.message));
await p.addInitScript(() => setInterval(() => document.querySelector('.home .skip')?.click(), 300)); await p.goto(`http://localhost:${port}/`); await p.waitForSelector('.cover .btn', { timeout: 40000 }); await p.click('.cover .btn'); await p.waitForTimeout(2500);
await p.evaluate(() => fetch('stories/index.json').then(r => r.json()).then(bs => { __game.pick(bs.find(x => x.parts)); }));
await p.waitForSelector('.parts button'); await p.waitForTimeout(1300); await p.screenshot({ path: 'art/tmp/parts.png' });
const l = await p.$$('.parts button'); console.log(l.length, 'chapters'); await l[nth - 1].click(); await p.waitForSelector('.cover .go:visible', { timeout: 45000 }); await p.click('.cover .go'); await p.waitForTimeout(6000); await p.screenshot({ path: 'art/tmp/part-open.png' }); await b.close();
