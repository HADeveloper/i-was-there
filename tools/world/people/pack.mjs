// Makes a person's file small: points in a good order, numbers cut to what the eye needs, then meshopt. node pack.mjs file.glb [...]
import { readFileSync, writeFileSync } from 'node:fs'; import { MeshoptEncoder as M } from 'meshoptimizer/encoder'; await M.ready;
const COMP = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }, NUM = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const BITS = { POSITION: 14, TEXCOORD_0: 13, _K: 12, _E: 13, _S: 13, morph: 10 };
for (const file of process.argv.slice(2)) {
  const b = readFileSync(file), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n).toString()), bin = b.subarray(28 + n); if (j.extensionsUsed?.includes('EXT_meshopt_compression')) continue;
  const read = i => { const a = j.accessors[i], v = j.bufferViews[a.bufferView], s = COMP[a.componentType] * NUM[a.type], st = v.byteStride ?? s, w = Math.ceil(s / 4) * 4, o = Buffer.alloc(a.count * w); for (let k = 0; k < a.count; k++) bin.copy(o, k * w, v.byteOffset + k * st, v.byteOffset + k * st + s); return { a, w, o }; };
  const plan = new Map();      // accessor -> { data, stride, filter bits or index }
  for (const m of j.meshes) for (const p of m.primitives) {
    const ia = j.accessors[p.indices], iv = j.bufferViews[ia.bufferView], raw = bin.subarray(iv.byteOffset, iv.byteOffset + iv.byteLength), ix = new Uint32Array(ia.count); for (let k = 0; k < ia.count; k++) ix[k] = ia.componentType === 5125 ? raw.readUInt32LE(k * 4) : raw.readUInt16LE(k * 2);
    const [map, count] = M.reorderMesh(ix, true, true), all = [...Object.entries(p.attributes), ...(p.targets ?? []).map(t => ['morph', t.POSITION])];
    for (const [name, i] of all) { const { a, w, o } = read(i), d = Buffer.alloc(count * w); for (let k = 0; k < a.count; k++) if (map[k] !== 0xffffffff) o.copy(d, map[k] * w, k * w, k * w + w); a.count = count; plan.set(i, { d, w, count, bits: a.componentType === 5126 ? BITS[name] ?? 14 : 0 }); }
    const d = Buffer.alloc(ix.length * 2); if (count > 65535) throw Error('too many points'); ix.forEach((v, k) => d.writeUInt16LE(v, k * 2)); ia.componentType = 5123; plan.set(p.indices, { d, w: 2, count: ix.length, index: true });
  }
  const views = [], parts = []; let at = 0, soft = 0; const put = d => { const o = at; parts.push(d, Buffer.alloc(-d.length & 3)); at += d.length + (-d.length & 3); return o; };
  j.accessors.forEach((a, i) => { const q = plan.get(i); if (!q) { const v = j.bufferViews[a.bufferView]; views.push({ buffer: 0, byteOffset: put(bin.subarray(v.byteOffset, v.byteOffset + v.byteLength)), byteLength: v.byteLength }); a.bufferView = views.length - 1; return; }
    const src = q.bits ? M.encodeFilterExp(new Float32Array(q.d.buffer.slice(q.d.byteOffset, q.d.byteOffset + q.d.length)), q.count, q.w, q.bits, q.w === 4 ? 'Separate' : 'SharedVector') : new Uint8Array(q.d), mode = q.index ? 'TRIANGLES' : 'ATTRIBUTES', e = Buffer.from(M.encodeGltfBuffer(src, q.count, q.w, mode, 0)), len = q.count * q.w;
    const v = { buffer: 1, byteOffset: soft, byteLength: len, target: q.index ? 34963 : 34962, extensions: { EXT_meshopt_compression: { buffer: 0, byteOffset: put(e), byteLength: e.length, byteStride: q.w, count: q.count, mode, ...(q.bits ? { filter: 'EXPONENTIAL' } : {}) } } }; if (!q.index) v.byteStride = q.w; soft += len + (-len & 3); views.push(v); a.bufferView = views.length - 1; });
  for (const im of j.images ?? []) { const v = j.bufferViews[im.bufferView]; views.push({ buffer: 0, byteOffset: put(bin.subarray(v.byteOffset, v.byteOffset + v.byteLength)), byteLength: v.byteLength }); im.bufferView = views.length - 1; }
  j.bufferViews = views; j.buffers = [{ byteLength: at }, { byteLength: soft, extensions: { EXT_meshopt_compression: { fallback: true } } }]; for (const k of ['extensionsUsed', 'extensionsRequired']) j[k] = [...new Set([...(j[k] ?? []), 'EXT_meshopt_compression'])];
  let s = Buffer.from(JSON.stringify(j)); s = Buffer.concat([s, Buffer.alloc(-s.length & 3, 32)]); const h = Buffer.alloc(20), t = Buffer.alloc(8); h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + s.length + at, 8); h.writeUInt32LE(s.length, 12); h.writeUInt32LE(0x4e4f534a, 16); t.writeUInt32LE(at, 0); t.writeUInt32LE(0x004e4942, 4); writeFileSync(file, Buffer.concat([h, s, t, ...parts]));
  console.log('packed', file.split('/').pop(), (b.length / 1e6).toFixed(2), '->', ((28 + s.length + at) / 1e6).toFixed(2), 'MB');
}
