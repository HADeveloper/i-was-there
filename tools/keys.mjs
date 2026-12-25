// Tests walking on a computer: keys, Shift, Space, the view easing round on keys alone, the mouse, P for the menu. node tools/keys.mjs [port]
import { chromium } from 'playwright';

const port = process.argv[2] || 5220;
const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] });
setTimeout(() => { console.log('too long'); process.exit(1); }, 90000).unref();
const p = await b.newPage({ viewport: { width: 1280, height: 720 } }), wait = t => p.waitForTimeout(t);
p.on('pageerror', e => console.log('ERR', e.message));
const state = () => p.evaluate(() => { const w = __game.world, r = v => +v.toFixed(2); return { x: r(w.feet.x), z: r(w.feet.z), yaw: r(w.yaw), hop: r(w.hop), v: r(w.speed), locked: w.ctl.locked }; });
const words = s => p.evaluate(q => document.querySelector(q)?.innerText.slice(0, 60) || '', s);
await p.goto(`http://localhost:${port}/?story=shepherd`);
await p.click('.cover .btn', { timeout: 30000 }); await p.waitForSelector('.cover .go:visible', { timeout: 40000 }); await p.click('.cover .go'); await wait(3000);
console.log('thumbs shown on a computer:', await p.$$eval('.thumbs:not([hidden])', e => e.length));
for (let i = 0; i < 6 && !/Go to/.test(await words('.ask')); i++) { await p.keyboard.press('Space'); await wait(700); }
console.log('after Space through the talk:', JSON.stringify(await words('.ask')));
let top = 0; await p.keyboard.press('Space'); for (let i = 0; i < 8; i++) { await wait(40); top = Math.max(top, (await state()).hop); } console.log('Space jumps, metres', top);
await p.evaluate(() => { document.exitPointerLock(); __game.world.ctl.lock = () => {}; }); await wait(300);
if (await p.$('.menu')) { await p.click('.menu .back'); await wait(300); }
await p.evaluate(() => { const w = __game.world; w.put(w.at([30, 20], 'fold'), 0); w.ctl.lookedAt = -9e9; }); await wait(300);
const a = await state(); await p.keyboard.down('KeyW'); await wait(1000); const f = await state(); await p.keyboard.down('ShiftLeft'); await wait(1000); const r = await state(); await p.keyboard.up('ShiftLeft'); await p.keyboard.up('KeyW');
await p.keyboard.down('KeyD'); await wait(1600); const s = await state(); await p.keyboard.up('KeyD'); await wait(300);
console.log('from', a); console.log('walk', f); console.log('run ', r); console.log('side', s); console.log('let go', (await state()).v);
await p.keyboard.press('KeyP'); await wait(500); console.log('P opens', JSON.stringify(await words('.menu h2')), 'look speed', await p.$$eval('.menu .look', e => e.length)); await p.screenshot({ path: 'art/tmp/keys-menu.jpg', type: 'jpeg' });
await b.close();
