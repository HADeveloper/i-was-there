// Plays the start of a chapter with fingers on a phone-sized screen. node tools/touch.mjs [port] [story]
import { chromium, devices } from 'playwright';
const port = process.argv[2] || 5210, story = process.argv[3] || 'shepherd', b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] });
setTimeout(() => { console.log('too long'); process.exit(1); }, 75000).unref();
const cx = await b.newContext({ ...devices['iPhone 15 landscape'], deviceScaleFactor: 2 }), p = await cx.newPage(), errs = new Set(); p.on('pageerror', e => errs.add(e.message)); p.on('console', m => m.type() === 'error' && errs.add(m.text().slice(0, 160)));
let n = 0; const shot = async t => { await p.screenshot({ path: `art/tmp/touch-${++n}.jpg`, type: 'jpeg', quality: 85 }); console.log(n, t); };
const c = await cx.newCDPSession(p), W = 734, H = 343, touch = (type, pts) => c.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
try {
  await p.goto(`http://localhost:${port}/?story=${story}`); await p.tap('.cover .btn', { timeout: 30000 }); await p.waitForSelector('.cover .go:visible', { timeout: 40000 }); await shot('card'); await p.tap('.cover .go'); await p.waitForTimeout(5000); await shot('story');
  const pose = () => p.evaluate(() => { const w = __game.world; return { x: +w.feet.x.toFixed(2), z: +w.feet.z.toFixed(2), gx: +w.gaze.x.toFixed(2), gz: +w.gaze.z.toFixed(2), q: w.quality, tris: w.lens?.last?.tris }; });
  const a = await pose(); await touch('touchStart', [[560, 170]]); for (let i = 1; i <= 12; i++) { await touch('touchMove', [[560 - i * 9, 170]]); await p.waitForTimeout(25); } await touch('touchEnd', []); await p.waitForTimeout(300); const t = await pose();
  await touch('touchStart', [[130, 240]]); await touch('touchMove', [[130, 195]]); await p.waitForTimeout(1300); await shot('walking'); await touch('touchEnd', []); const w = await pose(); console.log('start', a, '\nturned', t, '\nwalked', w);
  for (let i = 0; i < 26; i++) { await p.touchscreen.tap(500, 120); await p.waitForTimeout(450); if (await p.$('.choice button, .choices button')) break; } await shot('later');
  const f = await p.evaluate(() => new Promise(ok => { let n = 0; const s = performance.now(); const g = () => { n++; performance.now() - s > 2500 ? ok(+(n / 2.5).toFixed(1)) : requestAnimationFrame(g); }; g(); })); console.log('frames a second', f);
} catch (e) { console.log('STOPPED', e.message.slice(0, 250)); await shot('stopped'); }
console.log([...errs].join('\n') || 'no errors'); await b.close();
