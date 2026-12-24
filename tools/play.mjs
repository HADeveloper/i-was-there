// Plays a story from start to finish in a real browser, by keyboard, and photographs every scene and action.
// node tools/play.mjs shepherd [--slow] [--w 1440 --h 900] [--touch] [--from 0]   (needs `npm run dev`, or --url)
// --split 3 plays three stretches at once, each in its own browser, so a whole story is checked in about half a minute.
import { chromium } from 'playwright'; import fs from 'node:fs'; import { spawn } from 'node:child_process';
const a = process.argv.slice(2), id = a[0], opt = (k, d) => { const i = a.indexOf('--' + k); return i < 0 ? d : a[i + 1]?.startsWith('--') || a[i + 1] === undefined ? true : a[i + 1]; };
const url = opt('url', 'http://localhost:5199/'), part = opt('part', ''), out = `art/tmp/play/${id}${part && '-' + part}`, until = +opt('until', 1e9);
if (opt('split', 0)) {
  const n = +opt('split'), N = JSON.parse(fs.readFileSync(`public/stories/${id}/story.json`)).beats.length, keep = a.filter((x, i) => x !== '--split' && a[i - 1] !== '--split');
  const codes = await Promise.all([...Array(n)].map((_, i) => new Promise(r => spawn('node', ['tools/play.mjs', ...keep, '--part', i + 1, '--from', Math.floor(N * i / n), ...(i < n - 1 ? ['--until', Math.floor(N * (i + 1) / n)] : [])], { stdio: 'inherit' }).on('exit', r))));
  process.exit(codes.some(Boolean) ? 1 : 0);
}
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--mute-audio'] });
const p = await b.newPage({ viewport: { width: +opt('w', 1280), height: +opt('h', 720) }, deviceScaleFactor: 1, hasTouch: !!opt('touch', false) });
const errs = []; p.on('pageerror', e => errs.push('page: ' + e.message)); p.on('console', m => m.type() === 'error' && errs.push('console: ' + m.text())); p.on('response', r => r.status() >= 400 && errs.push(r.status() + ' ' + r.url()));
await p.goto(`${url}?story=${id}&auto&beat=${opt('from', 0)}`); const t0 = Date.now(), max = +opt('max', 240) * 1000; let shot = '', n = 0, ring = '', stuck = 0, sig = '', reached = false;
const snap = async s => { await p.screenshot({ path: `${out}/${String(n++).padStart(2, '0')}-${s}.jpg`, type: 'jpeg', quality: 80 }); };
while (Date.now() - t0 < max) {
  const s = await p.evaluate(() => ({ shot: window.__game?.stage.current, ring: document.querySelector('.ring:not(.done)')?.className || '', prog: document.querySelector('.ring:not(.done)')?.style.getPropertyValue('--p') || '', choice: document.querySelectorAll('.panel.choice.on button').length, spot: document.querySelectorAll('.spot').length, sub: document.querySelector('.sub.on')?.textContent || '', end: !!document.querySelector('.sheet'), beat: window.__game?.save.at[location.search.match(/story=(\w+)/)?.[1]] }));
  const k = JSON.stringify(s); if (k === sig) { if (++stuck > 160) { errs.push('stuck: ' + k); await snap('stuck'); break; } } else { stuck = 0; sig = k; }
  if (s.beat >= until) { reached = true; break; }
  if (s.end) { await p.waitForTimeout(700); await snap('end'); break; }
  if (s.shot && s.shot !== shot) { shot = s.shot; await p.waitForTimeout(1100); await snap(shot); continue; }
  if (s.ring) { const kind = s.ring.split(' ')[1]; if (ring !== s.shot + kind) { ring = s.shot + kind; await p.waitForTimeout(500); await snap(`act-${kind}`); }
    if (['hold', 'pour', 'blow', 'steady'].includes(kind)) { await p.keyboard.down('Space'); await p.waitForTimeout(400); if (!(await p.locator('.ring:not(.done)').count())) await p.keyboard.up('Space'); continue; }
    await p.keyboard.press(kind === 'rub' ? 'ArrowLeft' : kind === 'pull' ? 'ArrowDown' : 'Space'); await p.waitForTimeout(170); continue; }
  await p.keyboard.up('Space').catch(() => {});
  if (s.choice) { await p.waitForTimeout(350); if (n < 99) await snap('choice'); await p.locator('.panel.choice button').nth(Math.floor(Math.random() * s.choice)).click(); await p.waitForTimeout(350); continue; }
  if (s.spot) { await p.waitForTimeout(500); await snap('look'); await p.evaluate(() => document.querySelector('.spot').click()); await p.waitForTimeout(250); continue; }
  if (s.sub) { await p.waitForTimeout(opt('slow', false) ? 1500 : 300); await p.keyboard.press('ArrowRight'); }
  await p.waitForTimeout(110);
}
const end = reached || await p.locator('.sheet').count(); console.log(`${id}${part && ' part ' + part}: ${end ? 'finished' : 'DID NOT FINISH'} in ${((Date.now() - t0) / 1000).toFixed(0)}s, ${n} pictures in ${out}`); [...new Set(errs)].slice(0, 12).forEach(e => console.log('  ' + e));
await b.close(); process.exit(end && !errs.length ? 0 : 1);
