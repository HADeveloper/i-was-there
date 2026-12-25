// work/raw.{json,bin} (pack.py) and work/seen.bin (seen.mjs) -> public/library/room.glb and room-lite.glb.
// Drops what nobody can see, thins every part as far as the nearest place a visitor can stand allows, then quantises and packs.
// node tools/library/glb.mjs [full] [lite]      OUT=dir to write somewhere else
import fs from 'node:fs'; import zlib from 'node:zlib'; import { MeshoptEncoder as E, MeshoptSimplifier as S } from '../../node_modules/meshoptimizer/index.js';
await E.ready; await S.ready; const here = new URL('.', import.meta.url).pathname, W = here + 'work/', OUT = process.env.OUT ?? here + '../../public/library/';
const prims = JSON.parse(fs.readFileSync(W + 'raw.json')), rb = fs.readFileSync(W + 'raw.bin'), raw = rb.buffer.slice(rb.byteOffset, rb.byteOffset + rb.length), meta = JSON.parse(fs.readFileSync(OUT.includes('public') ? OUT + 'room.json' : here + '../../public/library/room.json'));
const T = prims.reduce((a, p) => a + p.ni / 3, 0); let seen = null; if (fs.existsSync(W + 'seen.bin')) { const b = fs.readFileSync(W + 'seen.bin'); if (b.length === T * 4) seen = new Uint32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); } if (!seen) console.warn('no matching seen.bin: run seen.mjs, nothing hidden is dropped');
// where people stand, on a coarse grid (three.js x,z)
const [bx0, by0, bx1, by1] = meta.bounds, stand = []; for (let x = bx0 + .3; x <= bx1 - .3; x += .2) for (let y = by0 + .3; y <= by1 - .3; y += .2) if (meta.colliders.every(c => Math.hypot(x - Math.max(c[0], Math.min(x, c[2])), y - Math.max(c[1], Math.min(y, c[3]))) > .22)) stand.push([x, -y]);
const reach = (lo, hi) => { let b = 1e9; const dy = Math.max(lo[1] - 1.62, 1.55 - hi[1], 0); for (const [x, z] of stand) { const dx = Math.max(lo[0] - x, x - hi[0], 0), dz = Math.max(lo[2] - z, z - hi[2], 0), d = dx * dx + dz * dz; if (d < b) b = d; } return Math.max(.3, Math.sqrt(b + dy * dy)); };
const near = meta.desks.map(d => [d.p[0], d.p[2], -d.p[1]]);   // the camera sinks to here when a book is opened

/** px: angle of one pixel; tol: how many of them a surface may move; min: a triangle must once have covered this many (of a 2048 px, 90 degree view) */
const MODES = {
  full: { file: 'room.glb', px: 1 / 1000, tol: .35, min: 1, light: .02, nor: .12, tint: .03, merge: false, oct: 8, uv: 16, pos: 16 },
  lite: { file: 'room-lite.glb', px: 1 / 480, tol: +(process.env.TOL ?? 2.2), min: +(process.env.MIN ?? 24), board: +(process.env.BOARD ?? 700), light: .07, nor: .55, tint: .16, merge: true, oct: 6, uv: 14, pos: 14 },
};
function read(p) {
  const n = p.n, g = { n, P: new Float32Array(n * 3), N: new Float32Array(n * 3), U: null, C: null, L: null, D: null, V: null }, a = p.at, get = (q, w, C, s) => { const st = q.st / C.BYTES_PER_ELEMENT, v = new C(raw, q.o, n * st), o = new Float32Array(n * w); for (let i = 0; i < n; i++) for (let k = 0; k < w; k++) o[i * w + k] = v[i * st + k] * s; return o; };
  g.P = get(a.POSITION, 3, Int16Array, p.h / 32767); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) g.P[i * 3 + k] += p.c[k]; g.N = get(a.NORMAL, 3, Int8Array, 1 / 127); g.U = get(a.TEXCOORD_0, 2, Uint16Array, 1 / 65535);
  if (a.COLOR_0) g.C = get(a.COLOR_0, 3, Uint8Array, 1 / 255); if (a._LE) { g.L = get(a._LE, 3, Uint8Array, 1 / 255); g.D = get(a._LD, 3, Uint8Array, 1 / 255); } if (a.TEXCOORD_1) g.V = get(a.TEXCOORD_1, 2, Uint16Array, 1 / 65535); return g;
}
const KEYS = [['P', 3], ['N', 3], ['U', 2], ['C', 3], ['L', 3], ['D', 3], ['V', 2]];
function parts(idx, n) { const r = new Int32Array(n).map((_, i) => i), f = i => { while (r[i] !== i) i = r[i] = r[r[i]]; return i; }; for (let i = 0; i < idx.length; i += 3) { const a = f(idx[i]); r[f(idx[i + 1])] = a; r[f(idx[i + 2])] = f(a); } const m = new Map(), out = []; for (let i = 0; i < idx.length; i += 3) { const k = f(idx[i]); let j = m.get(k); if (j === undefined) { j = out.length; m.set(k, j); out.push([]); } out[j].push(i / 3); } return out; }
const stat = {}; let t0 = 0; for (const p of prims) { p.t0 = t0; t0 += p.ni / 3; }

function thin(p, M) {
  const g = read(p), idx = new Uint32Array(raw, p.idx, p.ni), glass = /glass/.test(p.mat), out = []; let had = 0;
  for (const tr of parts(idx, g.n)) {
    // seen, or closing a gap between seen ones
    const min = M.merge && ((p.mat === 'iron|v' && tr.length !== 64) || (p.mat === 'linen|v' && tr.length > 60)) ? 5 : M.min; let keep = tr; if (seen && !glass) { const s = tr.map(t => seen[p.t0 + t]), used = new Set(); if (M.merge && s.reduce((a, b) => a + b, 0) < min * 2) continue; tr.forEach((t, i) => { if (s[i] >= min) for (let k = 0; k < 3; k++) used.add(idx[t * 3 + k]); }); keep = tr.filter((t, i) => s[i] >= min || [0, 1, 2].every(k => used.has(idx[t * 3 + k]))); }
    if (!keep.length) continue; had += keep.length;
    // a book's boards: only those that show clearly, and none of the 3 mm rims
    if (M.merge && p.mat === 'books|v' && tr.length === 2) { const vs = [...new Set(tr.flatMap(t => [0, 1, 2].map(k => idx[t * 3 + k])))], e = [1, 2, 3].map(j => Math.hypot(...[0, 1, 2].map(k => g.P[vs[j] * 3 + k] - g.P[vs[0] * 3 + k]))); if (Math.min(...e) < .009 || tr.reduce((a, t) => a + (seen?.[p.t0 + t] ?? 99), 0) < M.board) continue; }
    const map = new Map(), vs = [], ix = new Uint32Array(keep.length * 3); keep.forEach((t, i) => { for (let k = 0; k < 3; k++) { const v = idx[t * 3 + k]; let j = map.get(v); if (j === undefined) { j = vs.length; map.set(v, j); vs.push(v); } ix[i * 3 + k] = j; } });
    // on a phone a spine is one quad: its corner normals still bend the light round it
    if (M.merge && p.mat === 'books|v' && tr.length === 32 && new Set(tr.flatMap(t => [0, 1, 2].map(k => idx[t * 3 + k]))).size === 25) {
      const b = Math.min(...tr.flatMap(t => [0, 1, 2].map(k => idx[t * 3 + k]))), at = (i, j) => b + i * 5 + j; if (g.L) for (const i of [0, 4]) for (let k = 0; k < 3; k++) for (const [Q, W2] of [[g.L, 3], [g.D, 3]]) { const lo = Q[at(i, 1) * W2 + k], mid = Q[at(2, 2) * W2 + k], hi = Q[at(i, 3) * W2 + k], s = (mid - (lo + hi) / 2) * .5; Q[at(i, 0) * W2 + k] = lo + s; Q[at(i, 4) * W2 + k] = hi + s; }
      const q = [at(0, 0), at(4, 0), at(4, 4), at(0, 4)], a = idx[tr[0] * 3], e = (u, v) => [0, 1, 2].map(k => g.P[v * 3 + k] - g.P[u * 3 + k]), X = (u, v) => [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], n = X(e(q[0], q[1]), e(q[0], q[3])), m = [0, 1, 2].map(k => g.N[at(2, 2) * 3 + k]); void a;
      out.push([q, n[0] * m[0] + n[1] * m[1] + n[2] * m[2] > 0 ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2]]); continue;
    }
    // scrolls: six sides, and an end that shares their corners
    if (M.merge && p.mat === 'books|v' && (tr.length === 96 || tr.length === 12)) {
      const all = tr.flatMap(t => [0, 1, 2].map(k => idx[t * 3 + k])), b = all.reduce((m, v) => Math.min(m, v), 1e9), nv = new Set(all).size, q = []; if (nv === 65 || nv === 13) {
        const I = [], tri = (x, y, z) => { const e = (u, v) => [0, 1, 2].map(k => g.P[(b + v) * 3 + k] - g.P[(b + u) * 3 + k]), A = e(x, y), B = e(x, z), n = [A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0]], s = [0, 1, 2].reduce((c, k) => c + n[k] * (g.N[(b + x) * 3 + k] + g.N[(b + y) * 3 + k] + g.N[(b + z) * 3 + k]), 0); I.push(...(s > 0 ? [x, y, z] : [x, z, y])); };
        if (nv === 65) { const sd = i => tr.reduce((c, t) => { const v = [0, 1, 2].map(k => ((idx[t * 3 + k] - b) / 5) | 0); return Math.min(...v) >= i && Math.max(...v) <= i + 2 ? c + (seen?.[p.t0 + t] ?? 99) : c; }, 0); for (let i = 0; i < 12; i += 2) if (sd(i) > 60) { const o = i * 5, u = o + 10; tri(o, u, u + 4); tri(o, u + 4, o + 4); } }
        else for (let i = 2; i < 10; i += 2) tri(0, i, i + 2);
        if (I.length) { const m = [...new Set(I)]; out.push([m.map(v => v + b), I.map(v => m.indexOf(v))]); } continue; } void q;
    }
    let r = ix; if (keep.length > 2 && (!glass || M.merge)) {
      const n = vs.length, P = new Float32Array(n * 3), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; vs.forEach((v, i) => { for (let k = 0; k < 3; k++) { const q = P[i * 3 + k] = g.P[v * 3 + k]; lo[k] = Math.min(lo[k], q); hi[k] = Math.max(hi[k], q); } });
      let d = reach(lo, hi); for (const q of near) d = Math.min(d, Math.max(.35, Math.hypot(...[0, 1, 2].map(k => Math.max(lo[k] - q[k], q[k] - hi[k], 0))) + (M.merge ? .5 : .3))); const e = d * M.px * M.tol * (!M.merge ? 1 : p.mat === 'books|v' ? 1.5 : p.at.TEXCOORD_1 ? .9 : (p.mat === 'iron|v' && tr.length === 64) || p.mat === 'reed|v' ? 1.5 : p.mat === 'iron|v' ? .8 : d < 1.3 ? .75 : 1.9), nor = M.merge && p.at.TEXCOORD_1 ? (p.mat === 'flag|0' ? .07 : .28) : M.nor;
      const cols = [['N', 3, e / nor], ['U', 2, 1.2], ['C', 3, e / M.tint], ['L', 3, e / M.light], ['D', 3, e / (M.light * 4)], ['V', 2, 14]].filter(c => g[c[0]]), w = cols.reduce((a, c) => a + c[1], 0), A = new Float32Array(n * w); vs.forEach((v, i) => { let o = i * w; for (const [k, z] of cols) for (let j = 0; j < z; j++) A[o++] = g[k][v * z + j]; });
      r = S.simplifyWithAttributes(ix, P, 3, A, w, cols.flatMap(c => Array(c[1]).fill(c[2])), null, 0, e, ['ErrorAbsolute', ...(M.merge ? ['Prune'] : [])])[0];
    }
    if (r.length) { out.push([vs, r]); stat[p.mat + tr.length] = (stat[p.mat + tr.length] ?? 0) + r.length / 3; }
  }
  // back into one mesh
  const pick = [], ix = []; for (const [vs, r] of out) { const m = new Map(); for (const i of r) { let j = m.get(i); if (j === undefined) { j = pick.length; m.set(i, j); pick.push(vs[i]); } ix.push(j); } }
  const o = { n: pick.length, I: ix, name: p.name, mat: p.mat, had }; for (const [k, w] of KEYS) if (g[k]) { const a = o[k] = new Float32Array(pick.length * w); pick.forEach((v, i) => { for (let j = 0; j < w; j++) a[i * w + j] = g[k][v * w + j]; }); } return o;
}
function join(ms, name) { const o = { n: 0, I: [], name, mat: ms[0].mat }; for (const [k] of KEYS) if (ms[0][k]) { const a = new Float32Array(ms.reduce((s, m) => s + m[k].length, 0)); let at = 0; for (const m of ms) { a.set(m[k], at); at += m[k].length; } o[k] = a; } for (const m of ms) { for (const i of m.I) o.I.push(i + o.n); o.n += m.n; } return o; }
/** split along the room so that what is behind you isn't drawn */
function halves(m) { const z = []; for (let i = 0; i < m.n; i++) z.push(m.P[i * 3 + 2]); const mid = [...z].sort((a, b) => a - b)[m.n >> 1], out = []; for (const s of [0, 1]) { const map = new Map(), pick = [], I = []; for (let t = 0; t < m.I.length; t += 3) { const c = (z[m.I[t]] + z[m.I[t + 1]] + z[m.I[t + 2]]) / 3; if ((c > mid ? 1 : 0) !== s) continue; for (let k = 0; k < 3; k++) { const v = m.I[t + k]; let j = map.get(v); if (j === undefined) { j = pick.length; map.set(v, j); pick.push(v); } I.push(j); } } const o = { n: pick.length, I, name: m.name + s, mat: m.mat }; for (const [k, w] of KEYS) if (m[k]) { const a = o[k] = new Float32Array(pick.length * w); pick.forEach((v, i) => { for (let j = 0; j < w; j++) a[i * w + j] = m[k][v * w + j]; }); } out.push(o); } return out; }

const X = 'KHR_meshopt_compression';
function write(ms, M) {
  const g = { asset: { version: '2.0', generator: 'tools/library' }, extensionsUsed: ['KHR_mesh_quantization', X], extensionsRequired: ['KHR_mesh_quantization', X], scene: 0, scenes: [{ nodes: [] }], nodes: [], meshes: [], materials: [], accessors: [], bufferViews: [], buffers: [{ byteLength: 0 }, { byteLength: 0, extensions: { [X]: { fallback: true } } }] }, chunks = [], mats = new Map(), size = {}; let at = 0, fall = 0;
  const view = (tag, data, count, stride, mode, filter) => { const enc = Buffer.from(mode === 'ATTRIBUTES' ? E.encodeVertexBufferLevel(data, count, stride, 3, 1) : E.encodeGltfBuffer(data, count, stride, mode)), len = count * stride, pad = (4 - enc.length % 4) % 4; size[tag] = (size[tag] ?? 0) + enc.length; g.bufferViews.push({ buffer: 1, byteOffset: fall, byteLength: len, ...(mode === 'ATTRIBUTES' ? { byteStride: stride } : {}), extensions: { [X]: { buffer: 0, byteOffset: at, byteLength: enc.length, byteStride: stride, count, mode, ...(filter ? { filter } : {}) } } }); chunks.push(enc, Buffer.alloc(pad)); at += enc.length + pad; fall += len + (4 - len % 4) % 4; return g.bufferViews.length - 1; };
  for (const m of ms) {
    if (!m.I.length) continue; const idx = new Uint32Array(m.I), [remap, n] = E.reorderMesh(idx, true, true), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < m.n; i++) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], m.P[i * 3 + k]); hi[k] = Math.max(hi[k], m.P[i * 3 + k]); }
    const c = lo.map((v, k) => (v + hi[k]) / 2), h = Math.max(...lo.map((v, k) => hi[k] - v)) / 2 + 1e-4, put = (src, w, C, st, f) => { const o = new C(n * st); for (let i = 0; i < m.n; i++) { const t = remap[i]; if (t !== 0xffffffff) for (let k = 0; k < w; k++) o[t * st + k] = f(src[i * w + k], k); } return o; }, attributes = {}, cl = (v, a) => Math.max(0, Math.min(a, Math.round(v)));
    const add = (k, tag, a, st, ct, ty, filter, extra = {}) => { g.accessors.push({ bufferView: view(tag, new Uint8Array(a.buffer, a.byteOffset, a.byteLength), n, st, 'ATTRIBUTES', filter), componentType: ct, normalized: true, count: n, type: ty, ...extra }); attributes[k] = g.accessors.length - 1; };
    const bk = m.mat === 'books|v', q = 2 ** (16 - M.pos), uq = 2 ** (16 - M.uv), byte = b => v => { const s = 2 ** (8 - b); return s === 1 ? cl(v * 255, 255) : cl(Math.round(cl(v * 255, 255) / s) * s, 255); };
    add('POSITION', 'pos', put(m.P, 3, Int16Array, 4, (v, k) => Math.max(-32767, Math.min(32767, Math.round((v - c[k]) / h * 32767 / q) * q))), 8, 5122, 'VEC3', null, { min: [-32767, -32767, -32767], max: [32767, 32767, 32767] });
    { const N = put(m.N, 3, Float32Array, 4, v => v); for (let i = 0; i < n; i++) { const l = Math.hypot(N[i * 4], N[i * 4 + 1], N[i * 4 + 2]) || 1; for (let k = 0; k < 3; k++) N[i * 4 + k] /= l; N[i * 4 + 3] = 1; } add('NORMAL', 'nor', E.encodeFilterOct(N, n, 4, M.oct), 4, 5120, 'VEC3', 'OCTAHEDRAL'); }
    add('TEXCOORD_0', 'uv', put(m.U, 2, Uint16Array, 2, v => cl(Math.round(cl(v * 65535, 65535) / uq) * uq, 65535)), 4, 5123, 'VEC2'); if (m.C) add('COLOR_0', 'tint', put(m.C, 3, Uint8Array, 4, byte(M.merge ? 7 : 8)), 4, 5121, 'VEC3');
    if (m.V) add('TEXCOORD_1', 'uv1', put(m.V, 2, Uint16Array, 2, v => cl(v * 65535, 65535)), 4, 5123, 'VEC2'); if (m.L) { add('_LE', 'light', put(m.L, 3, Uint8Array, 4, byte(M.merge ? bk ? 6 : 7 : 8)), 4, 5121, 'VEC3'); add('_LD', 'dir', put(m.D, 3, Uint8Array, 4, byte(M.merge ? bk ? 4 : 5 : 7)), 4, 5121, 'VEC3'); }
    const small = n < 65536, ib = small ? new Uint8Array(new Uint16Array(idx).buffer) : new Uint8Array(idx.buffer); g.accessors.push({ bufferView: view('idx', ib, idx.length, small ? 2 : 4, 'TRIANGLES'), componentType: small ? 5123 : 5125, count: idx.length, type: 'SCALAR' });
    if (!mats.has(m.mat)) { mats.set(m.mat, g.materials.length); g.materials.push({ name: m.mat }); } g.meshes.push({ name: m.name, primitives: [{ attributes, indices: g.accessors.length - 1, material: mats.get(m.mat) }] }); g.nodes.push({ mesh: g.meshes.length - 1, translation: c, scale: [h, h, h] }); g.scenes[0].nodes.push(g.nodes.length - 1);
  }
  g.buffers[0].byteLength = at; g.buffers[1].byteLength = fall; let js = Buffer.from(JSON.stringify(g)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)]); const bin = Buffer.concat(chunks), h = Buffer.alloc(12), c = (l, t) => { const x = Buffer.alloc(8); x.writeUInt32LE(l, 0); x.writeUInt32LE(t, 4); return x; }; h.writeUInt32LE(0x46546C67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + js.length + bin.length, 8);
  // gzip takes another quarter off and hosts don't compress .glb; index.ts unpacks it
  const glb = Buffer.concat([h, c(js.length, 0x4E4F534A), js, c(bin.length, 0x004E4942), bin]), gz = zlib.gzipSync(glb, { level: 9, memLevel: 9 }); fs.writeFileSync(OUT + M.file, gz); console.log(M.file, (gz.length / 1e6).toFixed(2), 'MB, unzipped', (glb.length / 1e6).toFixed(2), 'json', js.length, 'raw', (fall / 1e6).toFixed(1), 'MB, draws', g.meshes.length, 'tris', ms.reduce((a, m) => a + m.I.length / 3, 0), 'verts', ms.reduce((a, m) => a + m.n, 0), Object.entries(size).map(([k, v]) => k + ' ' + (v / 1e6).toFixed(2)).join(', '));
}
for (const k of process.argv.length > 2 ? process.argv.slice(2) : ['full', 'lite']) {
  const M = MODES[k]; let ms = prims.map(p => thin(p, M)).filter(m => m.I.length); const by = {}; for (const m of ms) { const b = by[m.mat] ??= [0, 0]; b[0] += m.had; b[1] += m.I.length / 3; }
  if (M.merge) { const G = new Map(); for (const m of ms) (G.get(m.mat) ?? G.set(m.mat, []).get(m.mat)).push(m); ms = [...G].flatMap(([k, l]) => { const j = join(l, k); return j.I.length > 20000 ? halves(j) : [j]; }); }
  console.log(Object.entries(by).sort((a, b) => b[1][1] - a[1][1]).map(([k, v]) => `${k} ${v[0]}>${v[1]}`).join('  ')); write(ms, M);
}
if (process.env.STAT) console.log(Object.entries(stat).sort((a, b) => b[1] - a[1]).slice(0, 40).map(x => x.join(' ')).join(', '));
