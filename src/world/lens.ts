import * as THREE from 'three';
import type { Quality } from './types';

// The eye behind the world: soft shade where surfaces meet, glow round flames, and night vision that turns cool and
// colourless in the dark, the way eyes do. Headsets draw straight to the display and skip this.
const vert = 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const depthy = `uniform highp sampler2D tD; uniform vec2 px, nf; uniform mat4 ip; varying vec2 v;
float lin(float d){ return nf.x*nf.y/(nf.y - d*(nf.y - nf.x)); }
float zAt(vec2 u){ return lin(texture2D(tD, u).x); }
vec3 posAt(vec2 u){ u = (floor(u/px + .25) + .5)*px; float z = zAt(u); vec4 q = ip*vec4(u*2.-1., 1., 1.); vec3 r = q.xyz/q.w; return r*(z/-r.z); }`;
const occl = `${depthy} uniform float t; uniform vec2 proj; const float G = 2.39996;
float ign(vec2 p){ return fract(52.9829189*fract(dot(p, vec2(.06711056, .00583715)))); }
void main(){ vec3 p = posAt(v); float z = -p.z; if (z > 120.) { gl_FragColor = vec4(1., z, 0., 1.); return; }
 vec3 l = p - posAt(v - vec2(px.x, 0.)), r = posAt(v + vec2(px.x, 0.)) - p, d = p - posAt(v - vec2(0., px.y)), u = posAt(v + vec2(0., px.y)) - p;
 vec3 n = normalize(cross(abs(l.z) < abs(r.z) ? l : r, abs(d.z) < abs(u.z) ? d : u)); float a = ign(gl_FragCoord.xy)*6.2832, o = 0., w = 0.;
 for (int s = 0; s < 2; s++) { float R = (s == 0 ? .32 : 1.3)*(1. + z*.03); vec2 k = min(vec2(.22), R*proj*.5/z); for (int i = 0; i < 7; i++) { float f = (float(i) + .5)/7., g = float(i + s*7)*G + a; vec2 c = v + vec2(cos(g), sin(g))*k*sqrt(f); vec3 q = posAt(c) - p; float L = length(q) + 1e-4; o += max(0., dot(n, q)/L - .12 - z*.007)*smoothstep(R*1.6, R*.5, L); w += 1.; } }
 gl_FragColor = vec4(mix(1., clamp(1. - o/w*2.4, 0., 1.), smoothstep(46., 14., z)), z, 0., 1.); }`;
const soften = `uniform sampler2D tA; uniform vec2 dir; varying vec2 v; void main(){ vec2 c = texture2D(tA, v).xy; float s = c.x, w = 1.; for (int i = 1; i <= 3; i++) for (int k = -1; k <= 1; k += 2) { vec2 q = texture2D(tA, v + dir*float(i*k)).xy; float g = exp(-float(i*i)*.12)*exp(-abs(q.y - c.y)*12./(.4 + c.y*.25)); s += q.x*g; w += g; } gl_FragColor = vec4(s/w, c.y, 0., 1.); }`;
const down = `uniform sampler2D tA; uniform vec2 px; uniform float cut; varying vec2 v; vec3 g(vec2 o){ vec3 c = texture2D(tA, v + o*px).rgb; if (!(min(c.r, min(c.g, c.b)) >= 0.)) c = vec3(0.); c = min(c, vec3(24.)); return cut > 0. ? c*smoothstep(cut*.5, cut*1.6, max(c.r, max(c.g, c.b))) : c; } void main(){ gl_FragColor = vec4((g(vec2(0.))*4. + g(vec2(-1.)) + g(vec2(1.)) + g(vec2(1., -1.)) + g(vec2(-1., 1.)))/8., 1.); }`;
const up = `uniform sampler2D tA; uniform vec2 px; varying vec2 v; vec3 g(float x, float y){ return texture2D(tA, v + vec2(x, y)*px).rgb; } void main(){ gl_FragColor = vec4((g(-2.,0.) + g(2.,0.) + g(0.,2.) + g(0.,-2.) + (g(-1.,1.) + g(1.,1.) + g(-1.,-1.) + g(1.,-1.))*2.)/12., 1.); }`;
// Phones draw without extra samples; there the stair-steps along edges are smoothed here instead, after T. Lottes' FXAA.
const edges = `uniform vec2 px; float lum(vec3 c){ float l = dot(max(c, vec3(0.)), vec3(.2126, .7152, .0722)); return sqrt(l/(.18 + l)); }
vec3 smooth3(vec2 u){ vec3 m = texture2D(tC, u).rgb; float a = lum(texture2D(tC, u - px).rgb), b = lum(texture2D(tC, u + vec2(px.x, -px.y)).rgb), c = lum(texture2D(tC, u + vec2(-px.x, px.y)).rgb), d = lum(texture2D(tC, u + px).rgb), e = lum(m);
 float lo = min(e, min(min(a, b), min(c, d))), hi = max(e, max(max(a, b), max(c, d))); if (hi - lo < max(.03, hi*.1)) return m;
 vec2 g = vec2(-((a + b) - (c + d)), (a + c) - (b + d)); g = clamp(g/(min(abs(g.x), abs(g.y)) + max((a + b + c + d)*.03, .008)), -8., 8.)*px;
 vec3 p = .5*(texture2D(tC, u - g/6.).rgb + texture2D(tC, u + g/6.).rgb), q = p*.5 + .25*(texture2D(tC, u - g*.5).rgb + texture2D(tC, u + g*.5).rgb); float l = lum(q); return l < lo || l > hi ? p : q; }`;
const final = `uniform sampler2D tC, tA, tB; uniform float ao, glow, night, t, veil, grain; uniform vec3 veilC; varying vec2 v;
#ifdef SMOOTH
${edges}
#else
#define smooth3(u) texture2D(tC, u).rgb
#endif
void main(){ vec3 c = smooth3(v); if (!(min(c.r, min(c.g, c.b)) >= 0.)) c = vec3(0.); float o = mix(1., texture2D(tA, v).x, ao), L0 = dot(c, vec3(.2126, .7152, .0722)); o = mix(o, 1., smoothstep(1., 4., L0)*.7); c *= mix(vec3(o*o*.4 + o*.6), vec3(o), .5);
 c += texture2D(tB, v).rgb*glow; float L = dot(c, vec3(.2126, .7152, .0722)); c = mix(c, L*vec3(.62, .86, 1.32), night*.72*(1. - smoothstep(.004, .11, L)));
 vec2 d = (v - .5)*vec2(1.1, 1.); c *= 1. - dot(d, d)*.42; gl_FragColor = vec4(c, 1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 vec3 q = gl_FragColor.rgb; float g = dot(q, vec3(.2126, .7152, .0722)); q = mix(vec3(g), q, 1.16); q = mix(q, q*q*(3. - 2.*q), .22); gl_FragColor.rgb = mix(clamp(q, 0., 1.), veilC, veil);
 float n = fract(sin(dot(gl_FragCoord.xy + fract(t)*61., vec2(12.9898, 78.233)))*43758.5453) - .5; gl_FragColor.rgb += n*grain*(1. - veil); }`;

export class Lens {
  private main!: THREE.WebGLRenderTarget; private a!: THREE.WebGLRenderTarget; private b!: THREE.WebGLRenderTarget; private mips: THREE.WebGLRenderTarget[] = []; private ups: THREE.WebGLRenderTarget[] = [];
  private w = 0; private h = 0; private quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); private sc = new THREE.Scene(); private cam = new THREE.Camera(); private m: Record<'occl' | 'soften' | 'down' | 'up' | 'final', THREE.ShaderMaterial>; private white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
  night = 0;
  constructor(private r: THREE.WebGLRenderer, private quality: Quality) {
    const mk = (fragmentShader: string, u: Record<string, unknown>, o: THREE.ShaderMaterialParameters = {}) => new THREE.ShaderMaterial({ vertexShader: vert, fragmentShader, uniforms: Object.fromEntries(Object.entries(u).map(([k, value]) => [k, { value }])), depthTest: false, depthWrite: false, toneMapped: false, ...o }), V = () => new THREE.Vector2();
    this.m = { occl: mk(occl, { tD: null, px: V(), nf: V(), ip: new THREE.Matrix4(), t: 0, proj: V() }), soften: mk(soften, { tA: null, dir: V() }), down: mk(down, { tA: null, px: V(), cut: 0 }), up: mk(up, { tA: null, px: V() }, { blending: THREE.AdditiveBlending }), final: mk(final, { tC: null, tA: null, tB: null, px: V(), ao: .85, glow: .06, night: 0, t: 0, veil: 0, veilC: new THREE.Color(0), grain: .016 }, { toneMapped: true, defines: quality === 'low' ? { SMOOTH: 1 } : {} }) };
    this.quad.frustumCulled = false; this.sc.add(this.quad); this.white.needsUpdate = true;
  }
  private fit() {
    const s = this.r.getDrawingBufferSize(new THREE.Vector2()), w = Math.max(2, s.x), h = Math.max(2, s.y); if (w === this.w && h === this.h) return; this.drop(); this.w = w; this.h = h;
    const half = { type: THREE.HalfFloatType, depthBuffer: false }, depthTexture = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); this.main = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: this.quality === 'low' ? 0 : 4, depthTexture });
    const n = { ...half, minFilter: THREE.NearestFilter, magFilter: THREE.LinearFilter } as const; this.a = new THREE.WebGLRenderTarget(w >> 1, h >> 1, n); this.b = new THREE.WebGLRenderTarget(w >> 1, h >> 1, n);
    for (let i = 1; i <= 6; i++) this.mips.push(new THREE.WebGLRenderTarget(Math.max(2, w >> i), Math.max(2, h >> i), half));
  }
  /** what the world is drawn on; shaders made ready with it set are the ones the drawing will ask for */
  get target() { this.fit(); return this.main; }
  /** starts its own shaders cooking, for World.cook */
  cook() { const r = this.r, was = r.getRenderTarget(), t = this.target; for (const [k, m] of Object.entries(this.m)) { if (this.quality === 'low' && (k === 'occl' || k === 'soften')) continue; this.quad.material = m; r.setRenderTarget(k === 'final' ? null : t); r.compile(this.sc, this.cam); } r.setRenderTarget(was); }
  drop() { if (!this.w) return; this.main.depthTexture?.dispose(); [this.main, this.a, this.b, ...this.mips].forEach(t => t.dispose()); this.mips = []; this.w = 0; }
  private pass(m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget | null, u: Record<string, unknown> = {}) { for (const k in u) { const q = m.uniforms[k]; const v = u[k] as never; if (q.value?.isVector2) q.value.copy(v); else q.value = v; } this.quad.material = m; this.r.setRenderTarget(to); this.r.render(this.sc, this.cam); }
  draw(scene: THREE.Scene, cam: THREE.PerspectiveCamera, t: number, veil: number, veilC: THREE.Color) {
    const r = this.r; this.fit(); r.setRenderTarget(this.main); r.render(scene, cam); const calls = r.info.render.calls, tris = r.info.render.triangles, auto = r.autoClear, V = (x: number, y: number) => new THREE.Vector2(x, y); r.autoClear = false; const M = this.m, low = this.quality === 'low';
    if (!low) { const p = V(1 / this.a.width, 1 / this.a.height); this.pass(M.occl, this.a, { tD: this.main.depthTexture, px: V(1 / this.w, 1 / this.h), nf: V(cam.near, cam.far), ip: cam.projectionMatrixInverse, proj: V(cam.projectionMatrix.elements[0], cam.projectionMatrix.elements[5]) }); this.pass(M.soften, this.b, { tA: this.a.texture, dir: V(p.x, 0) }); this.pass(M.soften, this.a, { tA: this.b.texture, dir: V(0, p.y) }); }
    let src: THREE.Texture = this.main.texture, sw = this.w, sh = this.h; this.mips.forEach((q, i) => { this.pass(M.down, q, { tA: src, px: V(1 / sw, 1 / sh), cut: i ? 0 : .9 }); src = q.texture; sw = q.width; sh = q.height; });
    for (let i = this.mips.length - 1; i > 0; i--) { const q = this.mips[i]; this.pass(M.up, this.mips[i - 1], { tA: q.texture, px: V(.5 / q.width, .5 / q.height) }); }
    this.pass(M.final, null, { tC: this.main.texture, tA: low ? this.white : this.a.texture, tB: this.mips[0].texture, px: V(1 / this.w, 1 / this.h), night: this.night, t, veil, veilC }); r.autoClear = auto; this.last = { calls, tris };
  }
  last = { calls: 0, tris: 0 };
}
