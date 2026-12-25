// Plays the last beats of a chapter on a phone-sized screen and says how long the next chapter's card takes: node tools/endof.mjs <story> [port] [seconds] [beats from the end]   STAY=1 plays from where the player stands. A long hold needs press.mjs
import { chromium, devices } from 'playwright';
const [id, port = 5227, secs = 50, back = 5] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] });
const p = await (await b.newContext({ ...devices['iPhone 15'] })).newPage();
p.on('pageerror', e => console.log('ERR', e.message));
p.on('response', r => { if (r.status() === 404) console.log('404', r.url()); });
const S = await (await fetch(`http://localhost:${port}/stories/${id}/story.json`)).json();
await p.addInitScript(([k, n]) => localStorage.setItem('iwasthere.1', JSON.stringify({ at: { [k]: n }, done: {} })), [id, S.beats.length - back]);
await p.addInitScript(() => setInterval(() => document.querySelector('.home .skip')?.click(), 300)); await p.goto(`http://localhost:${port}/`);
await p.click('.cover .list');
// With more than one story ready, a list of stories comes before Christmas's list of chapters.
const nth = ['hills', 'road', 'shepherd', 'star'].indexOf(id), rows = p.locator('.cover:not(.gone) .parts button');
await p.waitForSelector('.parts button'); await p.waitForTimeout(1000);
const book = rows.filter({ hasText: nth < 0 ? S.title : 'The First Christmas' });
if (await book.count()) { await book.first().click(); await p.waitForTimeout(1500); }
if (nth >= 0) await rows.nth(nth).click();
await p.waitForSelector('.cover .go:visible', { timeout: 60000 });
await p.click('.cover .go');
const t0 = Date.now(), now = () => ((Date.now() - t0) / 1000).toFixed(1);
let last = '';
while (Date.now() - t0 < secs * 1000) {
  const s = await p.evaluate(stay => {
    const g = window.__game, d = g.director;
    const w = g.world;
    if (d?.nexts) d.skip = true;
    else if (d?.marker?.on) w.put(d.marker.pos.clone(), w.yaw);
    else if (d?.hud?.choosing) w.ctl.pick = 1;
    else if (d?.aim?.on) { const q = d.aim.pos; if (!stay && w.head.distanceTo(q) > 2.2) { const v = q.clone(); v.x += 1.2; w.put(v, w.yaw); } const h = w.head; w.yaw = Math.atan2(h.x - q.x, h.z - q.z); w.pitch = Math.atan2(q.y - h.y, Math.hypot(q.x - h.x, q.z - h.z)); w.ctl.use = w.ctl.held = true; w.ctl.stroke = .3; }
    return JSON.stringify([g.mode, d?.S.id, g.save.at, !!d?.nexts, d?.marker?.on, d?.aim?.on, d?.hud?.choosing, document.getElementById('ui').innerText.replace(/\s+/g, ' ').slice(0, 130)]);
  }, !!process.env.STAY);
  if (s !== last) console.log(now(), last = s);
  if (s.includes('You were there')) { console.log(now(), 'end page'); break; }
  if (Date.now() - t0 > 4000 && await p.$('.cover .go:visible')) { console.log(now(), 'next card'); break; }
  await p.waitForTimeout(100);
}
await p.screenshot({ path: `art/tmp/end-${id}.jpg`, type: 'jpeg' });
await b.close();
process.exit(0);
