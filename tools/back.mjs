// Plays the last moments of the book's last open chapter, closes the end page and photographs the library again. node tools/back.mjs [port]
import { chromium } from 'playwright';
const port = process.argv[2] || 5223, t0 = Date.now(), say = (...a) => console.log(((Date.now() - t0) / 1000).toFixed(0) + 's', ...a);
setTimeout(() => { say('too long'); process.exit(1); }, 112000).unref();
const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } });
p.on('response', r => r.status() >= 400 && say(r.status(), r.url())); p.on('pageerror', e => say('ERR', e.message)); p.on('console', m => m.type() === 'error' && say('console', m.text().slice(0, 200)));
await p.addInitScript(() => setInterval(() => document.querySelector('.home .skip')?.click(), 300)); await p.goto(`http://localhost:${port}/`); const last = await p.evaluate(async () => {
  const bs = await (await fetch('stories/index.json')).json(), ps = bs.find(x => x.parts).parts.filter(x => x.ready), id = ps.at(-1).id, S = await (await fetch(`stories/${id}/story.json`)).json();
  localStorage.setItem('iwasthere.1', JSON.stringify({ at: { [id]: S.beats.length - 4 }, done: Object.fromEntries(ps.slice(0, -1).map(x => [x.id, true])) })); return [id, S.beats.length, ps.length]; });
say('last chapter', last.join(' ')); await p.reload(); await p.waitForSelector('.cover .btn', { timeout: 40000 }); await p.click('.cover .btn'); await p.waitForTimeout(2500); await p.screenshot({ path: 'art/tmp/back-0.png' });
await p.evaluate(() => fetch('stories/index.json').then(r => r.json()).then(bs => { __game.pick(bs.find(x => x.parts)); }));
await p.waitForSelector('.parts button'); await p.waitForTimeout(1300); const l = await p.$$('.parts button'); await l.at(-1).click(); await p.waitForSelector('.cover .go:visible', { timeout: 45000 }); say(await p.textContent('.cover .go')); await p.click('.cover .go');
const end = p.waitForSelector('.sheet .btn', { timeout: 80000 }); await end; await p.waitForTimeout(900); await p.screenshot({ path: 'art/tmp/back-1.png' }); say('end page'); await p.click('.sheet .btn'); await p.waitForTimeout(2500); await p.screenshot({ path: 'art/tmp/back-2.png' });
await p.keyboard.down('KeyS'); await p.waitForTimeout(1200); await p.keyboard.up('KeyS'); await p.waitForTimeout(400); await p.screenshot({ path: 'art/tmp/back-3.png' }); say('back in the library'); await b.close();
