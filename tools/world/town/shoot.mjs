// node tools/world/town/shoot.mjs NAME@x,z,yaw[,pitch[,y]]@time ... | NAME@mark@time   -> tools/world/town/shots/NAME.png   env DOORS=guest_door:1,star_door:1 LAMPS= EYE=1.45 Q=high
import { chromium } from 'playwright'; import fs from 'node:fs';
const D = new URL('./shots/', import.meta.url).pathname; fs.mkdirSync(D, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } }); const seen = new Set();
p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !seen.has(m.text())) { seen.add(m.text()); console.log(m.type(), m.text().slice(0, 900)); } }); p.on('pageerror', e => console.log('pageerror', e.message));
await p.goto(`http://localhost:${process.env.PORT ?? 5212}/world.html?shot&q=${process.env.Q ?? 'high'}&only=${process.env.ONLY ?? 'land,town'}`); await p.waitForFunction(() => window.__world?.ready, null, { timeout: 120000 });
for (const a of process.argv.slice(2)) { const [n, at, time] = a.split('@');
  const s = await p.evaluate(async ({ at, time, doors }) => { const W = window.__world, w = W.w; for (const [k, v] of doors) w.town.doors[k]?.set(+v); W.time(time || 'night'); if (/^-?[\d.]+,/.test(at)) { const q = at.split(',').map(Number); W.goto(q[0], q[1], q[2] || 0, q[3] || 0); if (q[4] !== undefined) { const V = w.feet.clone(); V.set(q[0], q[4], q[1]); w.put(V, (q[2] || 0) * Math.PI / 180, q[3] || 0); } } else { const [m, dy, pi] = at.split(':'); W.goto(m, 0, w.placeYaw(m) + (dy ? dy * Math.PI / 180 : 0), +(pi || 0)); } await new Promise(r => setTimeout(r, 2600)); return JSON.stringify(W.stats()); }, { at, time, doors: (process.env.DOORS || '').split(',').filter(Boolean).map(x => x.split(':')) });
  await p.screenshot({ path: D + n + '.png' }); console.log(n, s); }
await b.close();
