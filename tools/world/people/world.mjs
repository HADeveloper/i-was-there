// People in the real world: node world.mjs script.js outdir "at=fold&time=glory". The script gets W (the world), THREE-free helpers and snap(name, waitMs).
import { chromium } from 'playwright'; import { readFileSync, mkdirSync } from 'node:fs';
const [, , file, out, query = 'at=fold'] = process.argv; mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--mute-audio'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } });
p.on('console', m => { if (['error', 'log'].includes(m.type()) && !/404|vite/.test(m.text())) console.log(m.text().slice(0, 300)); }); p.on('pageerror', e => console.log('ERR', e.message));
await p.goto(`http://localhost:5213/world.html?shot&${query}`); await p.waitForFunction('window.__world?.ready', null, { timeout: 90000 }); await p.waitForTimeout(1500);
await p.exposeFunction('__snap', async (n, ms) => { await p.waitForTimeout(ms); await p.screenshot({ path: `${out}/${n}.jpg`, type: 'jpeg', quality: 88 }); });
await p.evaluate(`(async () => { const A = window.__world, W = A.w, snap = (n, ms = 400) => window.__snap(n, ms), wait = ms => new Promise(r => setTimeout(r, ms)); ${readFileSync(file, 'utf8')} })()`); await b.close();
