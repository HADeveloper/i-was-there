import * as THREE from 'three';
import { small } from '../lite';

const V = /* glsl */`varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;
const quadGeo = new THREE.PlaneGeometry(2, 2);
const mat = (frag: string, uniforms: Record<string, THREE.IUniform>) => new THREE.ShaderMaterial({ vertexShader: V, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false });

const DOWN = /* glsl */`uniform sampler2D t; uniform vec2 px; uniform float first; varying vec2 vUv;
vec3 s(vec2 o) { vec3 c = min(texture2D(t, vUv + o * px).rgb, vec3(60.)); if (first > .5) { float l = max(c.r, max(c.g, c.b)); c *= smoothstep(.5, 2.2, l) / (1. + l * .06); } return c; }
void main() { gl_FragColor = vec4((s(vec2(0.)) * 4. + s(vec2(-1., -1.)) + s(vec2(1., -1.)) + s(vec2(-1., 1.)) + s(vec2(1., 1.))) / 8., 1.); }`;
const UP = /* glsl */`uniform sampler2D t, b; uniform vec2 px; uniform float k; varying vec2 vUv;
vec3 s(vec2 o) { return texture2D(t, vUv + o * px).rgb; }
void main() { vec3 c = (s(vec2(-1., 0.)) + s(vec2(1., 0.)) + s(vec2(0., -1.)) + s(vec2(0., 1.))) * 2. + s(vec2(-1., -1.)) + s(vec2(1., -1.)) + s(vec2(-1., 1.)) + s(vec2(1., 1.)); gl_FragColor = vec4(texture2D(b, vUv).rgb + c / 12. * k, 1.); }`;
const FINAL = /* glsl */`uniform sampler2D t, b, pic; uniform float expo, bloom, time, veil, picA, picAspect, aspect, grain; varying vec2 vUv;
// AgX (Troy Sobotka), Benjamin Wrensch's fit, with a little print contrast
vec3 agxC(vec3 x) { vec3 x2 = x * x, x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232; }
vec3 agx(vec3 c) {
  const mat3 I = mat3(.842479062253094, .0423282422610123, .0423756549057051, .0784335999999992, .878468636469772, .0784336, .0792237451477643, .0791661274605434, .879142973793104);
  const mat3 O = mat3(1.19687900512017, -.0528968517574562, -.0529716355144438, -.0980208811401368, 1.15190312990417, -.0980434501171241, -.0990297440797205, -.0989611768448433, 1.15107367264116);
  c = I * max(c, 0.); c = clamp(log2(max(c, 1e-10)), -12.47393, 4.026069); c = (c + 12.47393) / 16.5; c = agxC(c);
  float l = dot(c, vec3(.2126, .7152, .0722)); c = pow(max(c, 0.), vec3(1.16)); l = dot(c, vec3(.2126, .7152, .0722)); c = l + 1.22 * (c - l);
  return O * c; }
float h(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {
  vec2 d = vUv - .5; float r2 = dot(d, d);
  vec3 c = texture2D(t, vUv).rgb;
  c = mix(c, texture2D(b, vUv).rgb, 0.) + texture2D(b, vUv).rgb * bloom;
  c *= expo * (1. - r2 * .85); c = agx(c);
  float g = h(gl_FragCoord.xy + fract(time) * 617.) + h(gl_FragCoord.xy + 91.7 + fract(time) * 311.) - 1.;
  float l = dot(c, vec3(.3, .6, .1)); c += g * grain * (.35 + sqrt(max(l, 0.)) * (1. - l));
  if (picA > 0.) { vec2 u = vUv - .5; if (aspect > picAspect) u.y *= picAspect / aspect; else u.x *= aspect / picAspect; c = mix(c, texture2D(pic, u + .5).rgb, picA); }
  gl_FragColor = vec4(c * (1. - veil) + (h(gl_FragCoord.xy) - .5) / 255., 1.);
}`;

export class Post {
  rt!: THREE.WebGLRenderTarget; scale = 1; veil = 1; picA = 0;
  private mips: THREE.WebGLRenderTarget[] = []; private ups: THREE.WebGLRenderTarget[] = [];
  private cam = new THREE.OrthographicCamera(); private mesh = new THREE.Mesh(quadGeo); private scene = new THREE.Scene();
  private down = mat(DOWN, { t: { value: null }, px: { value: new THREE.Vector2() }, first: { value: 0 } });
  private up = mat(UP, { t: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 1 } });
  final = mat(FINAL, { t: { value: null }, b: { value: null }, pic: { value: null }, expo: { value: 2.5 }, bloom: { value: .09 }, time: { value: 0 }, veil: { value: 0 }, picA: { value: 0 }, picAspect: { value: 1.6 }, aspect: { value: 1.6 }, grain: { value: .05 } });
  private W = 1; private H = 1;
  constructor(private r: THREE.WebGLRenderer) { this.mesh.frustumCulled = false; this.scene.add(this.mesh); }

  /** w,h in device pixels of the canvas */
  size(w: number, h: number) { this.W = w; this.H = h; this.build(); }
  setScale(s: number) { s = Math.min(1, Math.max(.5, s)); if (Math.abs(s - this.scale) > .01) { this.scale = s; this.build(); } }
  private build() {
    this.free(); const w = Math.max(2, Math.round(this.W * this.scale)), h = Math.max(2, Math.round(this.H * this.scale));
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: small ? 2 : 4, depthBuffer: true, generateMipmaps: false });
    let a = w, b = h; for (let i = 0; i < 6; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); const o = { type: THREE.HalfFloatType, depthBuffer: false }; this.mips.push(new THREE.WebGLRenderTarget(a, b, o)); this.ups.push(new THREE.WebGLRenderTarget(a, b, o)); }
  }
  private pass(m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget | null) { this.mesh.material = m; this.r.setRenderTarget(to); this.r.render(this.scene, this.cam); }
  render(scene: THREE.Scene, cam: THREE.Camera, time: number) {
    const r = this.r, prev = r.autoClear; r.autoClear = true; r.setRenderTarget(this.rt); r.render(scene, cam);
    let src = this.rt.texture;
    this.mips.forEach((m, i) => { const u = this.down.uniforms; u.t.value = src; u.px.value.set(1 / (i ? this.mips[i - 1].width : this.rt.width), 1 / (i ? this.mips[i - 1].height : this.rt.height)); u.first.value = i ? 0 : 1; this.pass(this.down, m); src = m.texture; });
    for (let i = this.mips.length - 2; i >= 0; i--) { const u = this.up.uniforms; u.t.value = src; u.b.value = this.mips[i].texture; u.px.value.set(1 / this.mips[i + 1].width, 1 / this.mips[i + 1].height); u.k.value = 1.0; this.pass(this.up, this.ups[i]); src = this.ups[i].texture; }
    const f = this.final.uniforms; f.t.value = this.rt.texture; f.b.value = src; f.time.value = time; f.veil.value = this.veil; f.picA.value = f.pic.value ? this.picA : 0; f.aspect.value = this.W / this.H;
    this.pass(this.final, null); r.autoClear = prev;
  }
  free() { this.rt?.dispose(); this.mips.forEach(m => m.dispose()); this.ups.forEach(m => m.dispose()); this.mips = []; this.ups = []; }
  dispose() { this.free(); this.down.dispose(); this.up.dispose(); this.final.dispose(); }
}
