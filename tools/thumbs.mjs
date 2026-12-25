// Tests the thumbs on a phone: stick, look, both at once, jump by button and by tap, the action button. node tools/thumbs.mjs [port] [portrait]
import { chromium, devices } from 'playwright';

const port = process.argv[2] || 5211, up = process.argv[3] === 'portrait', tag = up ? 'tp' : 'tl';
const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] });
setTimeout(() => { console.log('too long'); process.exit(1); }, 90000).unref();
const cx = await b.newContext({ ...devices[up ? 'iPhone 15' : 'iPhone 15 landscape'], deviceScaleFactor: 2 });
const p = await cx.newPage(), errs = new Set();
p.on('pageerror', e => errs.add(e.message));
const { width: W, height: H } = p.viewportSize(), c = await cx.newCDPSession(p);
const touch = (type, pts) => c.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id = 0]) => ({ x, y, id })) });
const wait = t => p.waitForTimeout(t);
let n = 0;
const shot = async t => { await p.screenshot({ path: `art/tmp/${tag}-${++n}.jpg`, type: 'jpeg', quality: 85 }); console.log(n, t); };
const state = () => p.evaluate(() => {
  const w = __game.world, r = v => +v.toFixed(2);
  return { x: r(w.feet.x), z: r(w.feet.z), yaw: r(w.yaw), pitch: r(w.pitch), hop: r(w.hop), v: r(w.speed) };
});
const words = s => p.evaluate(q => document.querySelector(q)?.innerText.slice(0, 50) || '', s);
const tapWorld = async () => { await touch('touchStart', [[W * .7, H * .3]]); await touch('touchEnd', []); };
const highest = async () => { let top = 0; for (let i = 0; i < 8; i++) { await wait(40); top = Math.max(top, (await state()).hop); } return top; };

try {
  await p.goto(`http://localhost:${port}/`);
  await p.waitForSelector('.cover .btn', { timeout: 40000 }); await p.tap('.cover .btn'); await wait(2500); await shot('library');
  await touch('touchStart', [[W * .2, H * .7]]); await touch('touchMove', [[W * .2, H * .7 - 60]]); await wait(1400); await shot('library, walking'); await touch('touchEnd', []);

  await p.goto(`http://localhost:${port}/?story=shepherd`);
  await p.tap('.cover .btn', { timeout: 30000 }); await p.waitForSelector('.cover .go:visible', { timeout: 40000 }); await p.tap('.cover .go'); await wait(3500); await shot('speech');
  const act = await p.$$('.thumbs .act:visible'), before = await words('.sub');
  if (act[0]) { console.log('button says', await act[0].innerText()); await act[0].tap(); await wait(700); }
  console.log('line', JSON.stringify([before, await words('.sub')]));
  for (let i = 0; i < 6 && !/Go to/.test(await words('.ask')); i++) { await tapWorld(); await wait(600); }

  const y0 = H * .7, y1 = y0 - 130, a = await state();
  await touch('touchStart', [[W * .2, y0]]); await touch('touchMove', [[W * .2, y1]]); await wait(700); const walk = await state();
  await touch('touchStart', [[W * .2, y1], [W * .75, H * .4, 1]]);
  for (let i = 1; i <= 10; i++) { await touch('touchMove', [[W * .2, y1], [W * .75 - i * 6, H * .4 + i, 1]]); await wait(20); }
  const both = await state(); await shot('walking and looking'); await touch('touchEnd', []); await wait(300);
  console.log('start', a); console.log('walk ', walk); console.log('both ', both); console.log('let go, speed', (await state()).v);

  await (await p.$('.thumbs:not([hidden]) .jump')).tap(); console.log('jump by button, metres', await highest()); await wait(500);
  await tapWorld(); console.log('jump by tap, metres', await highest()); await shot('end');
} catch (e) { console.log('STOPPED', e.message.slice(0, 300)); await shot('stopped'); }
console.log([...errs].join('\n') || 'no errors');
await b.close();
