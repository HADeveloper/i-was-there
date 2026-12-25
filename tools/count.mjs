// Counts the sheep in by finger on a phone-sized screen, tapping only while a sheep stands at the gap. node tools/count.mjs [port] [beat]
import { chromium, devices } from 'playwright';
const port = process.argv[2] || 5223, from = process.argv[3] || 0, b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] });
setTimeout(() => { console.log('too long'); process.exit(1); }, 100000).unref();
const p = await (await b.newContext({ ...devices['iPhone 15 landscape'] })).newPage(); p.on('pageerror', e => console.log('ERR', e.message));
await p.goto(`http://localhost:${port}/?story=shepherd`); await p.tap('.cover .btn', { timeout: 30000 }); await p.waitForSelector('.cover .go:visible', { timeout: 40000 }); await p.tap('.cover .go');
const ask = () => p.evaluate(() => { const w = __game.world, d = w.dir || __game.dir || __game.play?.dir || __game.director || {}, a = d.aim, m = d.marker; return { ask: document.querySelector('.ask, .goal, .say')?.innerText || '', kind: a?.kind, on: a?.on, keys: d.aim ? 0 : Object.keys(__game).join(), m: m && { x: m.pos?.x, z: m.pos?.z, on: m.on } }; });
let last = ''; const t0 = Date.now(); let shots = 0;
while (Date.now() - t0 < 85000) { const s = await ask(), k = JSON.stringify(s); if (k !== last) { console.log(((Date.now() - t0) / 1000).toFixed(1), k.slice(0, 220)); last = k; }
  if (/gap in the wall|Go to/.test(s.ask) && s.m?.x) await p.evaluate(m => { __game.world.feet.x = m.x; __game.world.feet.z = m.z; }, s.m);
  else if (s.on || !/count|Count/.test(s.ask)) await p.touchscreen.tap(500, 120);
  if (/ount/.test(s.ask) && shots < 1) { shots++; await p.waitForTimeout(500); await p.screenshot({ path: 'art/tmp/count.jpg', type: 'jpeg' }); }
  await p.waitForTimeout(250); }
await b.close();
