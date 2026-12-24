// Runs a chapter from a beat and prints what an expression gives, every second. node tools/probe.mjs <story> <beat> <seconds> "<expression over w (world) and d (director)>" [port]
import { chromium } from 'playwright';
const [story, from, secs, expr, port = 5210] = process.argv.slice(2), b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] }), p = await b.newPage({ viewport: { width: 960, height: 540 } }); p.on('pageerror', e => console.log('ERR', e.message)); p.on('console', m => ['error', 'warning'].includes(m.type()) && !/404/.test(m.text()) && console.log(m.text().slice(0, 200)));
await p.goto(`http://localhost:${port}/world.html?story=${story}&from=${from}&auto`); await p.waitForFunction('window.__world?.ready', null, { timeout: 40000 });
for (let i = 0; i < +secs; i++) { await p.waitForTimeout(1000); console.log(i + 1, JSON.stringify(await p.evaluate(e => { const w = __world.w, d = __world.dir; try { return eval(e); } catch (x) { return String(x); } }, expr))); }
await b.close();
