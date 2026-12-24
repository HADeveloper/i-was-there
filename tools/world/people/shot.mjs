// Runs a small script in the people workbench and saves pictures. node shot.mjs script.js outdir [query]
// The script is the body of an async function (P, snap): await snap('name') saves a picture; sheets are made by snapping several times.
import { chromium } from 'playwright'; import { readFileSync, mkdirSync } from 'node:fs';
const [, , file, out, query = ''] = process.argv; mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: +(process.env.W ?? 1280), height: +(process.env.H ?? 720) } });
p.on('console', m => { if (m.type() !== 'debug' && !/vite|GL Driver/.test(m.text())) console.log(m.text()); }); p.on('pageerror', e => console.log('ERR', e.message));
await p.goto(`http://localhost:5213/people.html?shot&${query}`); await p.waitForFunction(() => document.title === 'ready', null, { timeout: 60000 });
await p.exposeFunction('__snap', async n => { const d = await p.evaluate(() => document.querySelector('canvas').toDataURL('image/jpeg', .9)); (await import('node:fs')).writeFileSync(`${out}/${n}.jpg`, Buffer.from(d.split(',')[1], 'base64')); });
await p.evaluate(`(async () => { const P = window.P, snap = async n => { P.draw(); await window.__snap(n); }; ${readFileSync(file, 'utf8')} })()`); await b.close();
