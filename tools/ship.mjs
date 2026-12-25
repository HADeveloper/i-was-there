// Builds the game and leaves only what players need in dist/. node tools/ship.mjs [--no-build]  dist-pack/ is the same game in a few files.
import { execFile, execSync } from 'child_process'; import fs from 'fs'; import path from 'path';
if (!process.argv.includes('--no-build')) execSync('npx tsc --noEmit && npx vite build', { stdio: 'pipe' });
const D = 'dist', walk = d => fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]);
const index = JSON.parse(fs.readFileSync(`${D}/stories/index.json`)), all = index.flatMap(b => b.parts || [b]), stage = id => `content/world/${id}.json`;
// A story still being built carries "draft": true at the top of its content/world file: it plays here, and players neither see nor download it.
const draft = new Set(all.map(p => p.id).filter(id => fs.existsSync(stage(id)) && JSON.parse(fs.readFileSync(stage(id), 'utf8')).draft === true)), staged = new Set(all.map(p => p.id).filter(id => fs.existsSync(stage(id)) && !draft.has(id)));
for (const b of index) { for (const p of b.parts || []) p.ready = !draft.has(p.id) && (p.ready || staged.has(p.id)); if (b.parts) b.ready = b.parts.some(p => p.ready); else b.ready = staged.has(b.id); } fs.writeFileSync(`${D}/stories/index.json`, JSON.stringify(index)); console.log(`stories: ${[...staged].join(', ')}${draft.size ? `; drafts left out: ${[...draft].join(', ')}` : ''}`);
// Sounds that no staged story and no code names stay home: they belong to stories still being made.
const said = [...walk('src'), 'content/world/judea.json', ...[...staged].flatMap(id => [`content/world/${id}.json`, `${D}/stories/${id}/story.json`])].map(f => fs.readFileSync(f, 'utf8')).join('\n'), used = id => new RegExp(`\\b${id}\\b`).test(said) || new RegExp(`\\b${id.replace(/[-_]?\d+$/, '')}\\b`).test(said);
for (const f of walk(D)) {
  const r = path.relative(D, f), s = r.split('/'); let out = /\.woff$/.test(r) || /\.DS_Store|\.map$/.test(r);
  if (s[0] === 'stories' && s.length > 2 && !(staged.has(s[1]) && (/story\.json$|\.mp3$/.test(r))) && s[2] !== 'cover.jpg') out = true;
  if (s[0] === 'audio' && s.length === 3 && !used(s[2].replace(/\.\w+$/, ''))) out = true;
  if (/-(cyrillic|greek|vietnamese)[-\w]*\.woff2$/.test(r)) out = true;
  if (out) fs.rmSync(f);
}
// Models go out packed tighter; public/ keeps the full files.
console.log(execSync('node tools/squeeze.mjs dist').toString().trim());
// The town is cut the way it is seen: a chapter opens on the distant copy, and the doorstep detail follows.
execSync('node tools/world/town/split.mjs dist', { stdio: 'inherit' });
// Phones get every picture at half size (src/lite.ts asks for them in lite/): a quarter of the graphics memory.
const pics = walk(D).map(f => path.relative(D, f)).filter(r => /^(library|world)\/.*\.(webp|jpg)$/.test(r) && !/splat|leaves|\/things\//.test(r)), todo = pics.map(r => () => new Promise((ok, no) => { fs.mkdirSync(path.dirname(`${D}/lite/${r}`), { recursive: true }); const big = /lm\d|env/.test(r) ? 1024 : 512; execFile('magick', [`${D}/${r}`, '-filter', 'triangle', '-resize', '50%', '-resize', `${big * 2}x${big * 2}>`, '-quality', '84', `${D}/lite/${r}`], e => e ? no(e) : ok()); }));
await Promise.all([0, 1, 2, 3].map(async () => { while (todo.length) await todo.pop()(); }));
// Pictures stay as they are; models and data share a .bin, and spoken lines or sounds follow one another in one .mp3.
// One folder for ordinary hosting (dist/), and one of a few packs for places that take few files (dist-pack/).
const fl = walk(D).map(f => ({ r: path.relative(D, f), n: fs.statSync(f).size })).filter(x => !x.r.startsWith('lite/')), P = 'dist-pack'; fs.rmSync(P, { recursive: true, force: true }); fs.mkdirSync(P + '/assets', { recursive: true });
const type = r => ({ json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', mp3: 'audio/mpeg', glb: 'model/gltf-binary' })[r.split('.').pop()] || 'application/octet-stream';
const group = r => /^library|audio\/(music|amb)\/library|^stories\/[^/]+$/.test(r) ? 'library' : /^world\//.test(r) ? 'world-' + r.split('/')[1] : /^audio/.test(r) ? 'sound' : /^stories\//.test(r) ? 'story-' + r.split('/')[1] : null, groups = {};
for (const x of fl) { const img = /\.(webp|jpg|png)$/.test(x.r), g = img ? null : group(x.r); if (img) { fs.mkdirSync(path.dirname(`${P}/${x.r}`), { recursive: true }); fs.copyFileSync(`${D}/${x.r}`, `${P}/${x.r}`); } else if (g) (groups[g + (/\.mp3$/.test(x.r) ? '.mp3' : '.bin')] ||= []).push(x); else if (!(/\.woff2$/.test(x.r) && !/-latin-\d/.test(x.r)) && x.r !== 'index.html') fs.mkdirSync(path.dirname(`${P}/${x.r}`), { recursive: true }), fs.copyFileSync(`${D}/${x.r}`, `${P}/${x.r}`); }
const packs = []; for (const [g, xs] of Object.entries(groups)) { xs.sort((a, b) => (/json$/.test(b.r) - /json$/.test(a.r)) || a.n - b.n); let part = [], size = 0, k = 1; const flush = () => { if (!part.length) return; const url = g.replace('.', k > 1 ? `-${k}.` : '.'); k++; fs.writeFileSync(`${P}/${url}`, Buffer.concat(part.map(x => fs.readFileSync(`${D}/${x.r}`)))); packs.push({ url, files: part.map(x => [x.r, x.n, type(x.r)]) }); part = []; size = 0; }; for (const x of xs) { if (size + x.n > 30e6) flush(); part.push(x); size += x.n; } flush(); }
fs.writeFileSync(`${P}/packs.js`, fs.readFileSync('tools/pack-runtime.js', 'utf8').replace('/*PACKS*/[]', () => JSON.stringify(packs)));
fs.writeFileSync(`${P}/index.html`, fs.readFileSync(`${D}/index.html`, 'utf8').replace(/<script type="module"/, '<script src="./packs.js"></script><script type="module"').replace(/ crossorigin/g, ''));
const out = walk(P).map(f => ({ f: path.relative(P, f), n: fs.statSync(f).size })); console.log(`dist: ${fl.length} files, ${(fl.reduce((a, x) => a + x.n, 0) / 1e6).toFixed(1)} MB; dist-pack: ${out.length} files`); for (const x of out) console.log((x.n / 1e6).toFixed(2).padStart(7), x.f);
// Hosting: hashed code is kept for good, everything else is checked again after an hour.
fs.writeFileSync(`${D}/vercel.json`, JSON.stringify({ headers: [{ source: '/assets/(.*)', headers: [{ key: 'Cache-Control', value: 'public, max-age=31536000, immutable' }] }, { source: '/(library|world|audio|stories)/(.*)', headers: [{ key: 'Cache-Control', value: 'public, max-age=3600, stale-while-revalidate=86400' }] }, { source: '/(.*)', headers: [{ key: 'X-Content-Type-Options', value: 'nosniff' }, { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' }] }] }, null, 1));
