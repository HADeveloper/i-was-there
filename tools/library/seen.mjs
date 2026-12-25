// Which triangles can ever be seen? Draws triangle ids in all directions from every place a visitor can stand (and from the
// path the camera takes into each book), and writes the most pixels each one ever covered to work/seen.bin.
// tools/turn.sh node tools/library/seen.mjs   (after pack.py wrote work/raw.*; then run glb.mjs again)
import { chromium } from 'playwright'; import fs from 'node:fs';
const W = new URL('./work/', import.meta.url).pathname, meta = JSON.parse(fs.readFileSync(new URL('../../public/library/room.json', import.meta.url))), STEP = +(process.env.STEP ?? .3), N = 2048;
const [bx0, by0, bx1, by1] = meta.bounds, R = .25, eyes = []; const V = (x, y, z) => [x, z, -y];
const clear = (x, y) => x > bx0 + R && x < bx1 - R && y > by0 + R && y < by1 - R && meta.colliders.every(c => { const dx = x - Math.max(c[0], Math.min(x, c[2])), dy = y - Math.max(c[1], Math.min(y, c[3])); return dx * dx + dy * dy >= R * R; });
let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
for (let x = bx0; x < bx1; x += STEP) for (let y = by0; y < by1; y += STEP) for (let k = 0; k < 6; k++) { const a = x + rnd() * STEP, b = y + rnd() * STEP; if (clear(a, b)) { eyes.push(V(a, b, 1.565 + rnd() * .06)); break; } }
for (const b of meta.boundsEdge ?? []) eyes.push(b);
for (const d of meta.desks) { // at the book: standing, backed off (tall screens), and on the way into the page
  const S = [d.stand[0], d.stand[1], 1.6], C = d.p; for (const [ox, oy] of [[0, 0], [.4, 0], [-.4, 0], [0, .4], [0, -.4]]) for (const t of [0, .35, .7, 1.1]) { const e = [S[0] + ox, S[1] + oy, 1.6], v = [C[0] - e[0], C[1] - e[1], C[2] - e[2]], l = Math.hypot(...v); eyes.push(V(e[0] - v[0] / l * t, e[1] - v[1] / l * t, e[2] - v[2] / l * t)); }
  const n = [Math.sin(d.yaw) * Math.sin(d.tilt), -Math.cos(d.yaw) * Math.sin(d.tilt), Math.cos(d.tilt)]; for (const h of [.18, .3, .45, .65, .85]) for (const [i, j] of [[0, 0], [.14, 0], [-.14, 0]]) eyes.push(V(C[0] + n[0] * h + i * Math.cos(d.yaw), C[1] + n[1] * h + i * Math.sin(d.yaw), C[2] + n[2] * h + j));
  for (const t of [.25, .5, .75]) eyes.push(V(S[0] + (C[0] + n[0] * .55 - S[0]) * t, S[1] + (C[1] + n[1] * .55 - S[1]) * t, S[2] + (C[2] + n[2] * .55 - S[2]) * t));
}
console.log('viewpoints', eyes.length);
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] }), p = await b.newPage(); p.on('console', m => console.log(m.text())); p.on('pageerror', e => console.log('pageerror', e.message));
await p.route('http://seen.test/**', r => { const f = new URL(r.request().url()).pathname; r.fulfill(f === '/' ? { contentType: 'text/html', body: '<canvas></canvas>' } : { body: fs.readFileSync(W + f.slice(1)) }); }); await p.goto('http://seen.test/');
await p.evaluate(async N => {
  const prims = await (await fetch('/raw.json')).json(), raw = await (await fetch('/raw.bin')).arrayBuffer(), gl = document.querySelector('canvas').getContext('webgl2', { antialias: false }); let T = 0; for (const q of prims) T += q.ni / 3;
  const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(x)); return x; }, P = gl.createProgram();
  gl.attachShader(P, sh(gl.VERTEX_SHADER, `#version 300 es
in vec3 p; uniform mat4 m; uniform vec4 c; uniform int o; flat out uint id; void main() { id = uint(o + gl_VertexID / 3 + 1); gl_Position = m * vec4(p * c.w + c.xyz, 1.); }`)); gl.attachShader(P, sh(gl.FRAGMENT_SHADER, `#version 300 es
precision highp float; flat in uint id; out vec4 f; void main() { f = vec4(float(id & 255u), float((id >> 8) & 255u), float((id >> 16) & 255u), 255.) / 255.; }`)); gl.linkProgram(P); gl.useProgram(P);
  const U = n => gl.getUniformLocation(P, n), um = U('m'), uc = U('c'), uo = U('o'), D = []; let o = 0;
  for (const q of prims) { const ix = new Uint32Array(raw, q.idx, q.ni), st = q.at.POSITION, src = new Int16Array(raw, st.o, q.n * 4), v = new Float32Array(q.ni * 3); for (let i = 0; i < q.ni; i++) for (let k = 0; k < 3; k++) v[i * 3 + k] = src[ix[i] * 4 + k] / 32767;
    if (!/glass/.test(q.mat)) { const a = gl.createVertexArray(); gl.bindVertexArray(a); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); D.push([a, [...q.c, q.h], o, q.ni]); } o += q.ni / 3; }
  const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); const c = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, c); gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, N, N); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, c); const d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT32F, N, N); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d);
  gl.viewport(0, 0, N, N); gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.clearColor(0, 0, 0, 0);
  const F = [[[0, 0, -1], [0, 1, 0]], [[0, 0, 1], [0, 1, 0]], [[1, 0, 0], [0, 1, 0]], [[-1, 0, 0], [0, 1, 0]], [[0, 1, 0], [0, 0, 1]], [[0, -1, 0], [0, 0, -1]]], px = new Uint32Array(N * N), py = new Uint8Array(px.buffer), best = new Uint32Array(T + 1), cnt = new Uint32Array(T + 1);
  const X = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dt = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  window.go = es => { for (const e of es) for (const [f, u] of F) { const r = X(f, u), n = .02, z = 60, A = -(z + n) / (z - n), B = -2 * z * n / (z - n), k = [-f[0], -f[1], -f[2]], tx = -dt(r, e), ty = -dt(u, e), tz = -dt(k, e);
    gl.uniformMatrix4fv(um, false, [r[0], u[0], A * k[0], -k[0], r[1], u[1], A * k[1], -k[1], r[2], u[2], A * k[2], -k[2], tx, ty, A * tz + B, -tz]); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    for (const [a, q, s, m] of D) { gl.bindVertexArray(a); gl.uniform4fv(uc, q); gl.uniform1i(uo, s); gl.drawArrays(gl.TRIANGLES, 0, m); }
    gl.readPixels(0, 0, N, N, gl.RGBA, gl.UNSIGNED_BYTE, py); cnt.fill(0); for (let i = 0; i < px.length; i++) cnt[px[i] & 0xffffff]++; for (let i = 1; i <= T; i++) if (cnt[i] > best[i]) best[i] = cnt[i]; } let n = 0; for (let i = 1; i <= T; i++) if (best[i]) n++; return n; };
  window.out = () => { let s = ''; const b = new Uint8Array(best.buffer, 4); for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); }; console.log('triangles', T, 'gl error', gl.getError());
}, N);
const t0 = Date.now(); for (let i = eyes.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [eyes[i], eyes[j]] = [eyes[j], eyes[i]]; }
for (let i = 0; i < eyes.length; i += 20) { const n = await p.evaluate(e => window.go(e), eyes.slice(i, i + 20)); if (i % 100 === 0) console.log(i, 'seen', n, ((Date.now() - t0) / 1000).toFixed(0) + 's'); }
fs.writeFileSync(W + 'seen.bin', Buffer.from(await p.evaluate(() => window.out()), 'base64')); await b.close(); console.log('done', ((Date.now() - t0) / 1000).toFixed(0) + 's');
