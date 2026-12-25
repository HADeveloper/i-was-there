// Makes the built game's files small. node tools/squeeze.mjs [dist]   Run by tools/ship.mjs after the build, before the half-size pictures.
// It starts from the untouched files in public/ every time and writes only into dist/. Slow results are kept by content hash in node_modules/.cache/squeeze.
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import os from 'node:os'; import { createHash } from 'node:crypto'; import { execFileSync } from 'node:child_process'; import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { MeshoptEncoder as E, MeshoptDecoder as M } from 'meshoptimizer';

const P = 'public', D = process.argv[2] && !process.argv[2].startsWith('-') ? process.argv[2] : 'dist', KEEP = 'node_modules/.cache/squeeze', me = import.meta.filename;
const zip = b => zlib.gzipSync(b, { level: 9 });

/** A model: the same points, triangles and pictures, packed again with meshopt's newer codec and gzip on top. Points keep `bits` bits of their size (a third of a millimetre on a person). */
function model(b, name) {
  const jl = b.readUInt32LE(12), J = JSON.parse(b.subarray(20, 20 + jl)), bin = b.subarray(20 + jl + 8), out = [], X = 'EXT_meshopt_compression', use = new Map(); let at = 0, fall = 0;
  const put = d => { const o = at, p = (4 - d.length % 4) % 4; out.push(Buffer.from(d), Buffer.alloc(p)); at += d.length + p; return o; };
  for (const m of J.meshes ?? []) for (const p of m.primitives) { const note = (k, i) => { const a = J.accessors[i]; if (a.bufferView === undefined) return; const u = use.get(a.bufferView) ?? { k, as: [] }; u.as.push(a); if (u.k !== k) u.k = u.k === 'IDX' || k === 'IDX' ? 'mixed' : 'many'; use.set(a.bufferView, u); }; for (const k in p.attributes) note(k, p.attributes[k]); if (p.indices !== undefined) note('IDX', p.indices); for (const t of p.targets ?? []) for (const k in t) note('morph', t[k]); }
  const size = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }, wide = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
  J.bufferViews = (J.bufferViews ?? []).map((v, i) => {
    const x = v.extensions?.[X], u = use.get(i); let d, count, stride, mode = x?.mode, had = x?.filter;
    if (x) { count = x.count; stride = x.byteStride; d = new Uint8Array(count * stride); M.decodeGltfBuffer(d, count, stride, bin.subarray(x.byteOffset ?? 0, (x.byteOffset ?? 0) + x.byteLength), mode, had); }
    else { d = new Uint8Array(bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength)); if (!u || u.k === 'mixed' || u.as.length > 1) return { ...v, buffer: 0, byteOffset: put(d) };      // pictures, bones, and buffers with several things in them stay as they are
      const a = u.as[0]; count = a.count; stride = v.byteStride ?? size[a.componentType] * wide[a.type]; mode = u.k === 'IDX' ? 'TRIANGLES' : 'ATTRIBUTES'; if (stride * count > d.length + 3 || a.byteOffset || (mode === 'ATTRIBUTES' && stride % 4) || (mode === 'TRIANGLES' && count % 3)) return { ...v, buffer: 0, byteOffset: put(d) }; if (d.length < stride * count) { const e = new Uint8Array(stride * count); e.set(d); d = e; } else d = d.subarray(0, stride * count); }
    let filter, e; const fl = u && u.as.every(a => a.componentType === 5126) && mode === 'ATTRIBUTES';
    if (fl) { const F = new Float32Array(d.buffer.slice(d.byteOffset, d.byteOffset + d.byteLength)), bits = u.k === 'POSITION' ? (/^(babe|arms|held|close|staff)/.test(name) ? 15 : 14) : u.k === 'morph' ? 12 : u.k.startsWith('TEXCOORD') ? 13 : 16; filter = 'EXPONENTIAL'; e = E.encodeVertexBufferLevel(E.encodeFilterExp(F, count, stride, bits, 'SharedComponent'), count, stride, 3, 1); }
    else if (had && had !== 'NONE') { d = null; const s = bin.subarray(x.byteOffset ?? 0, (x.byteOffset ?? 0) + x.byteLength), r = new Uint8Array(count * stride); M.decodeVertexBuffer(r, count, stride, s); filter = had; e = E.encodeVertexBufferLevel(r, count, stride, 3, 1); }      // already filtered: only the codec changes
    else if (mode === 'TRIANGLES') e = E.encodeGltfBuffer(d, count, stride, mode, 0); else if (mode === 'ATTRIBUTES') e = E.encodeVertexBufferLevel(d, count, stride, 3, 1); else e = E.encodeGltfBuffer(d, count, stride, mode, 0);
    const y = { buffer: 0, byteOffset: put(e), byteLength: e.length, byteStride: stride, count, mode }; if (filter) y.filter = filter; const w = { buffer: 1, byteOffset: fall, byteLength: count * stride, extensions: { [X]: y } }; if (v.target) w.target = v.target; if (mode === 'ATTRIBUTES') w.byteStride = stride; fall += Math.ceil(count * stride / 4) * 4; return w;
  });
  J.buffers = [{ byteLength: at }, ...(fall ? [{ byteLength: fall, extensions: { [X]: { fallback: true } } }] : [])]; if (fall) { J.extensionsUsed = [...new Set([...(J.extensionsUsed ?? []), X])]; J.extensionsRequired = [...new Set([...(J.extensionsRequired ?? []), X])]; }
  let js = Buffer.from(JSON.stringify(J)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)]); const body = Buffer.concat(out), head = Buffer.alloc(20), bh = Buffer.alloc(8); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(28 + js.length + body.length, 8); head.writeUInt32LE(js.length, 12); head.writeUInt32LE(0x4e4f534a, 16); bh.writeUInt32LE(body.length, 0); bh.writeUInt32LE(0x004e4942, 4);
  return zip(Buffer.concat([head, js, bh, body]));
}

/** The library: quantized data with bits nobody can see set to rest, so the codec finds them. */
function room(b) {
  const jl = b.readUInt32LE(12), J = JSON.parse(b.subarray(20, 20 + jl)), bin = Buffer.from(b.subarray(20 + jl + 8)), X = 'EXT_meshopt_compression', cut = new Map();
  for (const m of J.meshes) for (const p of m.primitives) for (const k in p.attributes) cut.set(J.accessors[p.attributes[k]].bufferView, k); const parts = [], big = new Map(); let at = 0;
  for (const q of J.nodes) if (q.mesh !== undefined) for (const p of J.meshes[q.mesh].primitives) { const v = J.accessors[p.attributes.POSITION].bufferView; big.set(v, Math.max(big.get(v) ?? 0, ...(q.scale ?? [1]))); }
  J.bufferViews.forEach((v, i) => { const x = v.extensions?.[X]; if (!x) throw new Error('room.glb: a buffer without meshopt'); const k = cut.get(i); let e = bin.subarray(x.byteOffset ?? 0, (x.byteOffset ?? 0) + x.byteLength);
    if (k) { const d = new Uint8Array(x.count * x.byteStride); M.decodeGltfBuffer(d, x.count, x.byteStride, e, x.mode, x.filter); const wide = k === 'POSITION' || k.startsWith('TEXCOORD'), T = k === 'NORMAL' ? Int8Array : wide ? (k === 'POSITION' ? Int16Array : Uint16Array) : Uint8Array, a = new T(d.buffer), step = k === 'POSITION' ? 2 ** Math.max(0, Math.floor(Math.log2(.0004 * 32767 / big.get(i)))) : { TEXCOORD_0: 8, TEXCOORD_1: 8, COLOR_0: 2, NORMAL: 2, _LE: 2, _LD: 2 }[k] ?? 1, top = k === 'NORMAL' ? 127 : wide ? (k === 'POSITION' ? 32767 : 65535) : 255; if (step > 1) for (let j = 0; j < a.length; j++) { const r = Math.round(a[j] / step) * step; a[j] = Math.abs(a[j]) === top ? a[j] : Math.max(-(top - top % step), Math.min(r, top - top % step)); } e = E.encodeVertexBufferLevel(d, x.count, x.byteStride, 3, 1); }
    x.byteOffset = at; x.byteLength = e.length; const pad = (4 - e.length % 4) % 4; parts.push(Buffer.from(e), Buffer.alloc(pad)); at += e.length + pad; });
  const main = J.bufferViews[0].extensions[X].buffer; J.buffers[main].byteLength = at; let js = Buffer.from(JSON.stringify(J)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)]); const body = Buffer.concat(parts), head = Buffer.alloc(20), bh = Buffer.alloc(8); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(28 + js.length + body.length, 8); head.writeUInt32LE(js.length, 12); head.writeUInt32LE(0x4e4f534a, 16); bh.writeUInt32LE(body.length, 0); bh.writeUInt32LE(0x004e4942, 4);
  return zip(Buffer.concat([head, js, bh, body]));
}

/** What each file in public/ becomes in dist/: [source, targets, how]. */
const jobs = () => [['library/room.glb', ['library/room.glb'], 'room'], ...['world/people', 'world/things'].flatMap(d => fs.readdirSync(`${P}/${d}`).filter(f => f.endsWith('.glb')).map(f => [`${d}/${f}`, [`${d}/${f}`], 'model']))];
async function run([src, to, how]) {
  const b = fs.readFileSync(`${P}/${src}`), id = createHash('sha256').update(how).update(b).update(fs.readFileSync(me));
  const key = id.digest('hex').slice(0, 24), at = i => `${KEEP}/${key}-${i}`; let done = to.every((_, i) => fs.existsSync(at(i)));
  if (!done) {
    const out = [how === 'room' ? room(b) : model(b, path.basename(src))];
    fs.mkdirSync(KEEP, { recursive: true }); out.forEach((o, i) => { fs.writeFileSync(at(i) + '.tmp' + process.pid, o); fs.renameSync(at(i) + '.tmp' + process.pid, at(i)); });
  }
  let n = 0; to.forEach((t, i) => { const g = `${D}/${t}`; fs.mkdirSync(path.dirname(g), { recursive: true }); fs.copyFileSync(at(i), g); n += fs.statSync(g).size; }); return [src, b.length, n];
}

await E.ready; await M.ready;
if (!isMainThread) { for (const j of workerData) parentPort.postMessage(await run(j)); }
else {
  const all = jobs().sort((a, b) => fs.statSync(`${P}/${b[0]}`).size - fs.statSync(`${P}/${a[0]}`).size), W = Array.from({ length: Math.min(4, os.cpus().length) }, () => []); all.forEach((j, i) => W[i % W.length].push(j)); const res = [];
  await Promise.all(W.map(w => new Promise((ok, no) => new Worker(me, { workerData: w, argv: [D] }).on('message', m => res.push(m)).on('error', no).on('exit', c => c ? no(new Error('squeeze failed')) : ok()))));
  res.sort((a, b) => b[1] - a[1]); if (process.argv.includes('-v')) for (const [f, a, b] of res) console.log((a / 1e6).toFixed(2).padStart(7), (b / 1e6).toFixed(2).padStart(6), f); console.log(`squeezed ${res.length} files: ${(res.reduce((s, r) => s + r[1], 0) / 1e6).toFixed(1)} MB to ${(res.reduce((s, r) => s + r[2], 0) / 1e6).toFixed(1)} MB`);
}
