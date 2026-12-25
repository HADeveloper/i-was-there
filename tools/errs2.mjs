// Opens a story and prints any page error with where it came from. node tools/errs2.mjs [port] [story]
import { chromium } from 'playwright';

const port = process.argv[2] || 5220, story = process.argv[3] || 'shepherd';
const b = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--enable-gpu', '--mute-audio'] }), p = await b.newPage();
p.on('pageerror', e => console.log(e.stack.split('\n').slice(0, 8).join('\n')));
await p.goto(`http://localhost:${port}/world.html?shot&story=${story}&from=0&auto&q=high`);
await p.waitForTimeout(15000);
console.log('beat', await p.evaluate(() => window.__world?.beat ?? 'not ready'), await p.evaluate(() => (window.__world?.errors || []).join('; ')));
await b.close();
