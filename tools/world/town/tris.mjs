// what the triangles in a view are spent on: node tools/world/town/tris.mjs mark@time ...
import { chromium } from 'playwright';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } });
await p.goto(`http://localhost:${process.env.PORT ?? 5212}/world.html?shot&q=${process.env.Q ?? 'high'}&only=${process.env.ONLY ?? 'land,town'}`); await p.waitForFunction(() => window.__world?.ready, null, { timeout: 120000 });
for (const a of process.argv.slice(2)) { const [m, t] = a.split('@');
  console.log(a, await p.evaluate(async ({ m, t }) => { const W = window.__world, w = W.w, wait = () => new Promise(r => setTimeout(r, 500)); W.time(t || 'night'); w.town.doors.guest_door.set(1); W.goto(m); await new Promise(r => setTimeout(r, 2500)); const all = W.stats().tris, out = [];
    for (const o of w.town.group.children) { if (!o.visible) continue; const c = []; o.traverse(q => q.castShadow && c.push(q)); c.forEach(q => q.castShadow = false); await wait(); const s = all - W.stats().tris; o.visible = false; const L = o.layers.mask; o.layers.mask = 0; await wait(); const v = all - W.stats().tris; o.layers.mask = L; o.visible = true; c.forEach(q => q.castShadow = true); if (v > 4000) out.push([o.name, 'shadow', s, 'seen', v - s]); }
    return JSON.stringify({ all, out: out.sort((a, b) => b[2] + b[4] - a[2] - a[4]).slice(0, 18) }, null, 0); }, { m, t })); }
await b.close();
