// Cuts the town the way it is seen. node tools/world/town/split.mjs [folder with world/town, default dist]. Called by tools/ship.mjs; reads town.json + town.bin.gz as they are.
//   far.bin.gz     every house and lane exactly as it is drawn from 42 m (phones 26 m) and beyond: the coarsest copy, with only the points it uses. Every chapter opens 227 m or more from the town, so this is all it needs to begin.
//   <pack>.bin.gz  the full thing by place: hills (Zacharias' house), naz, palace, houses. Each follows when the story gets there, or behind the first scene.
// town.json gains `cut` and its parts gain `p` (pack) with `o` counted inside that pack.
import fs from 'node:fs'; import zlib from 'node:zlib'; import { createHash } from 'node:crypto'; import { MeshoptDecoder as M } from 'three/examples/jsm/libs/meshopt_decoder.module.js'; import { MeshoptEncoder as E } from '../../library/vendor/meshopt_encoder.js';
await E.ready; await M.ready; const T = (process.argv[2] || 'dist') + '/world/town/', J = JSON.parse(fs.readFileSync(T + 'town.json')); if (J.cut) { console.log('town already cut'); process.exit(0); }
const raw = zlib.gunzipSync(fs.readFileSync(T + 'town.bin.gz')); if (raw.length !== J.bytes) throw new Error('town.json and town.bin.gz are not from the same build');
const packOf = c => /hills/.test(c) ? 'hills' : /^r_naz/.test(c) ? 'naz' : /^r_(hall|priv)/.test(c) ? 'palace' : 'houses', S = [8, 4, 4, 4, 4, 4];
const sink = () => { const out = []; let at = 0; return { put(b) { b = Buffer.from(b); const p = (4 - b.length % 4) % 4; out.push(b, Buffer.alloc(p)); const o = [at, b.length]; at += b.length + p; return o; }, save(n) { const d = Buffer.concat(out), gz = zlib.gzipSync(d, { level: 9 }), f = `${n}.bin.gz`; fs.writeFileSync(T + f, gz); console.log(f.padEnd(16), (gz.length / 1e6).toFixed(3), 'MB'); return { bytes: d.length, v: createHash('sha1').update(gz).digest('hex').slice(0, 8) }; } }; };
const read = (r, k, n, st, mode) => { const d = new Uint8Array(n * st); M.decodeGltfBuffer(d, n, st, new Uint8Array(raw.buffer, raw.byteOffset + r.o[k][0], r.o[k][1]), mode); return d; }, far = sink(), F = [];
for (const r of J.parts) {
  if (/^[rd]_/.test(r.chunk)) continue; const l = r.lod.length - 1, n = r.lod[l], d = read(r, 6 + l, n, r.big ? 4 : 2, 'TRIANGLES'), idx = Uint32Array.from(r.big ? new Uint32Array(d.buffer) : new Uint16Array(d.buffer)), map = new Map(); for (let i = 0; i < n; i++) { let v = map.get(idx[i]); if (v === undefined) map.set(idx[i], v = map.size); idx[i] = v; }
  const o = S.map((st, k) => { const a = read(r, k, r.n, st, 'ATTRIBUTES'), q = new Uint8Array(map.size * st); for (const [s, t] of map) q.set(a.subarray(s * st, s * st + st), t * st); return far.put(E.encodeGltfBuffer(q, map.size, st, 'ATTRIBUTES', 0)); }), big = map.size > 65535;
  o.push(far.put(E.encodeGltfBuffer(new Uint8Array((big ? idx : new Uint16Array(idx)).buffer), n, big ? 4 : 2, 'TRIANGLES', 0))); F.push({ ...r, n: map.size, i: n, big, lod: [n], o });
}
const packs = {}; for (const r of J.parts) { const k = r.p = packOf(r.chunk), s = packs[k] ||= sink(); r.o = r.o.map(([a, n]) => s.put(raw.subarray(a, a + n))); }
J.cut = { far: F, packs: { far: far.save('far'), ...Object.fromEntries(Object.entries(packs).map(([k, s]) => [k, s.save(k)])) } }; fs.writeFileSync(T + 'town.json', JSON.stringify(J)); fs.rmSync(T + 'town.bin.gz');
