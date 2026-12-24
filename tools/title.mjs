// Plays the front door like a person: title, library, the Christmas book, its chapters, into the first story. node tools/title.mjs [port]
import { chromium } from 'playwright';
const port = process.argv[2] || 5221, b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] });
const p = await b.newPage({ viewport: { width: 1280, height: 720 } }), errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text().slice(0, 200))); p.on('requestfailed', q => errs.push('failed ' + q.url().slice(-80)));
setTimeout(() => { console.log("too long"); process.exit(1); }, 70000).unref(); let n = 0; const shot = async t => { await p.screenshot({ path: `art/tmp/title-${++n}.jpg`, quality: 88, type: 'jpeg' }); console.log(n, t, ((Date.now() - t0) / 1000).toFixed(1) + 's'); }, t0 = Date.now();
try {
  await p.goto(`http://localhost:${port}/`); await p.waitForSelector('.cover .btn', { timeout: 40000 }); await p.waitForTimeout(900); await shot('title');
  await p.click('.cover .btn'); await p.waitForTimeout(3500); await shot('library');
  await p.evaluate(() => fetch('stories/index.json').then(r => r.json()).then(bs => { __game.pick(bs.find(x => x.parts)); })); await p.waitForSelector('.parts button'); await p.waitForTimeout(1200); await shot('chapters');
  await p.click('.parts button'); await p.waitForTimeout(700); await shot('loading'); await p.waitForSelector('.cover .go:visible', { timeout: 45000 }); await shot('ready'); await p.click('.cover .go'); await p.waitForTimeout(4500); await shot('story');
} catch (e) { console.log('STOPPED', e.message.slice(0, 200)); await shot('stopped'); }
console.log([...new Set(errs)].join('\n') || 'no errors'); await b.close();
