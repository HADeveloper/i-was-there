// work/town.raw.bin + work/town.raw.json -> public/world/town/town.bin (meshopt streams) + town.json. Run by build.py.
import fs from 'node:fs'; import { MeshoptEncoder as E } from '../../library/vendor/meshopt_encoder.js';
await E.ready; const W = new URL('./work/', import.meta.url).pathname, OUT = new URL('../../../public/world/town/', import.meta.url).pathname, J = JSON.parse(fs.readFileSync(W + 'town.raw.json')), raw = fs.readFileSync(W + 'town.raw.bin'), S = [8, 4, 4, 4, 4, 4]; const out = []; let at = 0;
const put = b => { b = Buffer.from(b); const p = (4 - b.length % 4) % 4; out.push(b, Buffer.alloc(p)); const o = [at, b.length]; at += b.length + p; return o; };
for (const r of J.parts) {
  const idx = r.big ? new Uint32Array(raw.buffer.slice(raw.byteOffset + r.o[6], raw.byteOffset + r.o[6] + r.i * 4)) : Uint32Array.from(new Uint16Array(raw.buffer.slice(raw.byteOffset + r.o[6], raw.byteOffset + r.o[6] + r.i * 2)));
  const [remap, n] = E.reorderMesh(idx, true, true), o = []; for (let k = 0; k < 6; k++) { const st = S[k], src = new Uint8Array(raw.buffer, raw.byteOffset + r.o[k], r.n * st), d = new Uint8Array(n * st); for (let i = 0; i < r.n; i++) { const t = remap[i]; if (t !== 0xffffffff) d.set(src.subarray(i * st, i * st + st), t * st); } o.push(put(E.encodeGltfBuffer(d, n, st, 'ATTRIBUTES', 0))); }
  r.big = n > 65535; o.push(put(E.encodeGltfBuffer(r.big ? new Uint8Array(idx.buffer) : new Uint8Array(new Uint16Array(idx).buffer), r.i, r.big ? 4 : 2, 'TRIANGLES', 0))); r.o = o; r.n = n;
}
J.v = Date.now().toString(36); J.bytes = at; fs.writeFileSync(OUT + 'town.bin.tmp', Buffer.concat(out)); fs.writeFileSync(OUT + 'town.json.tmp', JSON.stringify(J)); fs.renameSync(OUT + 'town.bin.tmp', OUT + 'town.bin'); fs.renameSync(OUT + 'town.json.tmp', OUT + 'town.json');
console.log('packed', (at / 1e6).toFixed(2), 'MB,', J.parts.reduce((a, p) => a + p.n, 0), 'verts,', J.parts.reduce((a, p) => a + p.i / 3, 0), 'tris');
