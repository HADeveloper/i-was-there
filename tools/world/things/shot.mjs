// Looks at animals and props in the world page. node tools/world/things/shot.mjs <row|walk|lie|flock|held|props|down|staff> [--kind sheep] [--time day] [--only things] [--dist 3]
import { chromium } from 'playwright'; import fs from 'fs';
const a = process.argv.slice(2), what = a[0] || 'row', o = (k, d) => { const i = a.indexOf('--' + k); return i < 0 ? d : a[i + 1]; }, out = 'art/tmp/things'; fs.mkdirSync(out, { recursive: true }); const kind = o('kind', 'sheep'), dist = +o('dist', 3), only = o('only', 'things');
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal', '--enable-gpu', '--mute-audio'] }), p = await b.newPage({ viewport: { width: +o('w', 1280), height: +o('h', 720) } }), log = []; p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|404/.test(m.text())) log.push(m.text().slice(0, 700)); }); p.on('pageerror', e => log.push('ERR ' + e.message));
await p.addInitScript(() => { window.WebSocket = class extends EventTarget { constructor() { super(); this.readyState = 0; } send() {} close() {} }; });                       // no reloads while others are editing
await p.goto(`http://localhost:5214/world.html?shot&only=${only}&time=${o('time', 'day')}&at=${o('at', '330,-262,0,-.12')}&q=${o('q', 'high')}&level=${o('level', '1')}`, { timeout: 100000, waitUntil: 'commit' }); await p.waitForFunction('window.__world?.ready', null, { timeout: 90000 });
const shot = async n => { await p.screenshot({ path: `${out}/${what}-${n}.jpg`, type: 'jpeg', quality: 88 }); };
await p.evaluate(({ what, kind, dist }) => {
  const w = __world.w, T = w.things, f = w.feet, at = (dx, dz) => [f.x + dx, f.z - dz], K = ['lamb', 'sheep', 'goat', 'donkey', 'ox', 'camel']; window.zoo = [];
  if (what === 'row') { let x = -5.6; for (const k of K) { zoo.push(T.animal(k, at(x, 6.2 + (k === 'camel' ? 1 : 0)), -1.1)); x += { lamb: 1.3, sheep: 1.7, goat: 1.9, donkey: 2.4, ox: 3, camel: 3 }[k]; } }
  if (what === 'walk') { const n = T.animal(kind, at(-dist * .7, dist), -Math.PI / 2); zoo.push(n); n.walkTo([at(dist * 4, dist)]); }
  if (what === 'run') { const n = T.animal(kind, at(-dist * 2, dist), -Math.PI / 2); zoo.push(n); n.walkTo([at(dist * 6, dist)], 2.6); }
  if (what === 'lie') ['stand', 'graze', 'lie', 'sleep'].forEach((q, i) => { const n = T.animal(kind, at((i - 1.5) * dist * .55, dist), -1.2); n.pose('stand'); n.pose(q); zoo.push(n); });
  if (what === 'down') { const n = T.animal(kind, at(0, dist), -1.4); zoo.push(n); setTimeout(() => n.pose('lie'), 100); }
  if (what === 'flock') { window.fl = T.flock(at(0, 7), 26, 6); setTimeout(() => fl.alert(true), 6000); }
  if (what === 'heads') K.forEach((k, i) => { const n = T.animal(k, at((i - 2.5) * .9 * (k === 'camel' ? 1.3 : 1), k === 'lamb' || k === 'sheep' ? 1.5 : 2.6), Math.PI + .7); zoo.push(n); });
  if (what === 'one') [0, 1, 2].forEach(i => { const n = T.animal(kind, at((i - 1) * dist * .8, dist + (i === 1 ? .2 : 0)), [-1.45, Math.PI + .5, 2.2][i]); n.pose(i === 2 ? 'lie' : 'stand'); zoo.push(n); });
  if (what === 'fire') { const [x, z] = at(0, dist); w.land.fire(w.camera.position.clone().set(x, w.land.height(x, z), z), 1).set(+(new URLSearchParams(location.search).get('level') ?? 1)); }
  if (what === 'held') { const h = T.prop('lamb'); h.position.set(.02, -.165, -.56); w.held.add(h); }
  if (what === 'close') kind.split(',').forEach((k, i, l) => { const o = T.prop(k); o.position.set((i - (l.length - 1) / 2) * .34, k === 'child' ? -.34 : -.16, -dist); o.rotation.set(+(window.tip = .3), .5 * (i % 2 ? -1 : 1), 0); if (l.length === 1) o.rotation.set(k === 'child' ? 0 : .5, k === 'child' ? +tip : 0, 0); w.held.add(o); });
  if (what === 'staff') { const o = T.prop('staff'); o.position.set(.36, -1.12, -.62); o.rotation.set(-.10, 0, .07); w.held.add(o); const q = T.prop('staff'), [x, z] = at(-.5, dist); q.position.set(x, w.land.height(x, z), z); w.scene.add(q); }
  if (what === 'props') T.ids.forEach((k, i) => { const o = T.prop(k); const [x, z] = at((i % 8 - 3.5) * .62, 2.1 + (i >> 3) * .9); o.position.set(x, w.land.height(x, z), z); w.scene.add(o); });
}, { what, kind, dist });
const N = +o('n', what === 'walk' || what === 'run' || what === 'down' ? 6 : what === 'flock' ? 3 : 1), gap = +o('gap', what === 'walk' ? 350 : what === 'run' ? 160 : what === 'down' ? 700 : 4000); await p.waitForTimeout(+o('wait', what === 'lie' ? 6000 : 1500)); for (let i = 0; i < N; i++) { await shot(i); await p.waitForTimeout(gap); }
console.log(JSON.stringify(await p.evaluate(() => __world.stats())), [...new Set(log)].slice(0, 6).join('\n')); await b.close();
