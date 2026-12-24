// walks the whole loop, opens every book, tries to break out of the room. node tools/library/test_walk.mjs
import { chromium } from 'playwright';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 1000, height: 640 } }); const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
await p.goto(process.env.URL ?? 'http://localhost:5201/library.html?dpr=.5'); await p.waitForFunction(() => window.__lib?.ready, null, { timeout: 90000 });
const out = await p.evaluate(async () => {
  const L = window.__lib, lib = L.lib, r = { legs: [], bad: 0, min: 9 }; L.manual(); lib.post.render = () => {}; lib.enter(); const inside = () => { if (!lib.floor.clear(lib.pos.x, lib.pos.z, .25)) r.bad++; };
  for (const s of lib.stories) { const n = L.log.length; lib.goTo(s.book.id); let t = 0; while (t < 25 && !(lib.near === s && (s.o >= 1 || !s.ready) && !lib.route.length)) { lib.update(1 / 60); inside(); t += 1 / 60; } r.legs.push([s.book.id, +t.toFixed(1), L.log.slice(n).join(' ')]); }
  // blind stumbling with every key for four minutes of game time
  let k = 7; const R = () => (k = (k * 16807) % 2147483647) / 2147483647, K = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ShiftLeft']; let far = 0; const x0 = [9, 9, -9, -9];
  for (let i = 0; i < 480; i++) { lib.input.keys.clear(); for (const c of K) if (R() < .35) lib.input.keys.add(c); for (let j = 0; j < 30; j++) { lib.update(1 / 60); inside(); far = Math.max(far, Math.abs(lib.pos.x)); x0[0] = Math.min(x0[0], lib.pos.x); x0[1] = Math.min(x0[1], lib.pos.z); x0[2] = Math.max(x0[2], lib.pos.x); x0[3] = Math.max(x0[3], lib.pos.z); } } lib.input.keys.clear(); r.extent = x0.map(v => +v.toFixed(2));
  // from every free spot to every book there is a path
  let miss = 0; for (let i = 0; i < 60; i++) { const x = (R() - .5) * 8, z = -R() * 14.4; if (!lib.floor.clear(x, z, .3)) continue; for (const q of lib.stands) if (!lib.floor.path(x, z, q.x, q.z).length) miss++; } r.miss = miss;
  // pick: lean in, callback, come back
  lib.enter('shepherd'); for (let i = 0; i < 200; i++) lib.update(1 / 60); const n = L.log.length; const old = lib.onPick; let got = ''; lib.onPick = q => { got = q.id; }; lib.pick(); let t = 0; while (!got && t < 5) { lib.update(1 / 60); t += 1 / 60; } r.pick = [got, +t.toFixed(2), lib.post.picA]; lib.onPick = old; lib.enter('shepherd'); for (let i = 0; i < 180; i++) lib.update(1 / 60); r.back = [lib.lean === null, lib.post.picA, lib.near?.book.id]; void n; return r;
});
console.log(JSON.stringify(out, null, 1)); 
// real input: keyboard, drag, click on a book
await p.evaluate(() => { window.__lib.lib.enter(); window.__lib.manual(false); window.__lib.log.length = 0; }); await p.waitForTimeout(600); const at = () => p.evaluate(() => { const l = window.__lib.lib; return [l.pos.x, l.pos.z, l.yaw, l.pitch].map(v => +v.toFixed(2)); });
console.log('start', await at()); await p.keyboard.down('w'); await p.waitForTimeout(900); await p.keyboard.up('w'); console.log('after W', await at()); await p.mouse.move(500, 320); await p.mouse.down(); await p.mouse.move(700, 330, { steps: 8 }); await p.mouse.up(); console.log('after drag', await at());
await p.evaluate(() => { const l = window.__lib.lib; l.pos.set(0, 0, -3); l.yaw = 1.2; l.pitch = -.1; l.lookTo = null; }); await p.waitForTimeout(100);
const xy = await p.evaluate(() => { const l = window.__lib.lib, v = l.stories[0].centre().project(l.camera); return [(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]; }); await p.mouse.click(...xy); await p.waitForTimeout(5500); console.log('clicked book', xy.map(Math.round), await at(), await p.evaluate(() => window.__lib.log.join(' | '))); await p.keyboard.press('e'); await p.waitForTimeout(5000); console.log('E', await p.evaluate(() => window.__lib.log.join(' | '))); console.log('errors', errs); await b.close();
