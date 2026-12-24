import * as THREE from 'three';
import type { Shot } from './types';

// Draws one photograph as a place: a mesh pushed out by its depth map, with a second, filled-in layer behind so
// the edges of near things don't tear when you lean. Flames flicker, water moves, dust and rain hang in the air.

const IMG_ASPECT = 16 / 9, FOV_Y = 47, NEAR = 1.6, FAR = 14, MARGIN = 0.1;
const TY = Math.tan(THREE.MathUtils.degToRad(FOV_Y / 2)), TX = TY * IMG_ASPECT;

const NOISE = /* glsl */`
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ return .5*vn(p)+.3*vn(p*2.1+7.)+.2*vn(p*4.3+3.); }`;

const VERT = /* glsl */`
uniform sampler2D dA, dB; uniform float uMix, uLayer, uFlat; varying vec2 vUv; varying float vD;
const float TX=${TX.toFixed(6)}, TY=${TY.toFixed(6)};
void main(){
  vec2 uv = position.xy; vUv = uv; vec2 c = clamp(uv, .002, .998);
  vec2 a = texture2D(dA, c).rg, b = texture2D(dB, c).rg;
  float d = mix(uLayer < .5 ? a.r : a.g, uLayer < .5 ? b.r : b.g, uMix);
  vD = d;
  float z = 1. / mix(1./${FAR.toFixed(1)}, 1./${NEAR.toFixed(1)}, d);
  z = mix(z, 5., uFlat);
  vec3 p = vec3((uv.x*2.-1.)*TX*z, (uv.y*2.-1.)*TY*z, -z);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
}`;

const FRAG = /* glsl */`
precision highp float;
uniform sampler2D cA, cB, bA, bB, mA, mB, uRub, uMouth; uniform vec4 uMouthRect; uniform vec2 uMouthGrid; uniform float uOpen, uBlink, uHasMouth;
uniform float uMix, uLayer, uT, uFire, uWater, uFog, uGlory, uUseRub, uGain, uCloth, uBolt; varying vec2 vUv; varying float vD;
${NOISE}
vec2 mir(vec2 u){ return 1. - abs(1. - mod(u, 2.)); }
vec3 cell(vec2 q, float i){ float col = mod(i, uMouthGrid.x), row = floor(i / uMouthGrid.x);
  return texture2D(uMouth, (vec2(col, uMouthGrid.y - 1. - row) + clamp(q, .004, .996)) / uMouthGrid).rgb; }
void main(){
  vec2 uv = mir(vUv);
  vec4 m = mix(texture2D(mA, uv), texture2D(mB, uv), uMix);   // r flame, g water, b sky, a front edge
  vec2 w = vec2(0.);
  if (uWater > 0.) { float g = m.g * uWater; w += g * .0045 * vec2(vn(vec2(uv.x*18., uv.y*60. - uT*1.1)) - .5, vn(vec2(uv.x*22. + 9., uv.y*70. + uT*.9)) - .5) * 2.; }
  if (uFire > 0.)  { float g = m.r * uFire; w += g * vec2((vn(vec2(uv.x*40., uv.y*28. - uT*4.2)) - .5) * .008, (vn(vec2(uv.x*30.+4., uv.y*22. - uT*5.)) - .5) * .012); }
  if (uCloth > 0.) { w += uCloth * vD * .0011 * vec2(sin(uT*1.7 + uv.y*26. + 4.*vn(uv*6.)), cos(uT*1.3 + uv.x*21.)); }
  vec2 u = clamp(uv + w, .001, .999);
  float k = uMix;
  if (uUseRub > .5) k = smoothstep(.25, .75, texture2D(uRub, u).r + (fbm(u*24.) - .5) * .35);
  else if (k > 0. && k < 1.) k = smoothstep(0., 1., clamp((k * 1.6 - .3) + (fbm(u*7.) - .5) * .8, 0., 1.));
  vec3 a = uLayer < .5 ? texture2D(cA, u).rgb : texture2D(bA, u).rgb;
  vec3 b = uLayer < .5 ? texture2D(cB, u).rgb : texture2D(bB, u).rgb;
  vec3 c = mix(a, b, k);
  if (uLayer < .5 && m.a < .75) discard;
  if (uHasMouth > .5 && uLayer < .5) {
    vec2 q = (uv - uMouthRect.xy) / uMouthRect.zw;
    if (q.x > 0. && q.x < 1. && q.y > 0. && q.y < 1.) {
      float n = uMouthGrid.x - 1., f = clamp(uOpen, 0., 1.) * n, i0 = floor(f);
      vec3 t = mix(cell(q, i0), cell(q, min(i0 + 1., n)), f - i0);
      if (uMouthGrid.y > 1.5 && uBlink > .01) t = mix(t, cell(q, i0 + uMouthGrid.x), smoothstep(0., 1., uBlink));
      float e = smoothstep(0., .14, q.x) * smoothstep(1., .86, q.x) * smoothstep(0., .14, q.y) * smoothstep(1., .86, q.y);
      c = mix(c, t, e);
    }
  }
  float lum = dot(c, vec3(.3, .59, .11));
  if (uFire > 0.) {
    float fl = .55*sin(uT*9.1) * sin(uT*5.3 + 1.7) + .9*(vn(vec2(uT*6., 3.)) - .5) + .5*(vn(vec2(uT*13., 8.)) - .5);
    float warm = smoothstep(.02, .35, c.r - c.b) * smoothstep(.03, .5, lum);
    c *= 1. + uFire * fl * (.16*warm + .035);
    c += m.r * uFire * vec3(.18, .08, .02) * (.5 + fl);
  }
  if (uGlory > 0.) c += uGlory * vec3(1., .93, .78) * (.05 + .16 * smoothstep(.55, 1., lum) * (.75 + .5*fbm(uv*3. + uT*.25)));
  if (uFog > 0.) { float f = fbm(vec2(uv.x*3. - uT*.03, uv.y*4. + uT*.012)) * smoothstep(.75, .1, vD); c = mix(c, vec3(.5,.55,.62) * (.12 + lum*.9), f * .42 * uFog); }
  if (uBolt > 0.) c += uBolt * vec3(.62, .72, .95) * (.10 + 1.1 * lum + .45 * m.b * fbm(uv*vec2(4., 6.) + floor(uT*3.)));
  c *= uGain;
  c += (h21(gl_FragCoord.xy + fract(uT) * 91.7) - .5) * .028;
  gl_FragColor = vec4(c, 1.);
}`;

const loader = new THREE.TextureLoader();
export type ShotTex = { c: THREE.Texture; b: THREE.Texture; d: THREE.Texture; m: THREE.Texture; mouth?: THREE.Texture };

function points(n: number, frag: string, size: number, seedBox: [number, number, number], additive = true) {
  const g = new THREE.BufferGeometry(), p = new Float32Array(n * 3), s = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) { p.set([(Math.random() - .5) * seedBox[0], (Math.random() - .5) * seedBox[1], -1.2 - Math.random() * seedBox[2]], i * 3); s.set([Math.random(), Math.random()], i * 2); }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('s', new THREE.BufferAttribute(s, 2));
  const m = new THREE.ShaderMaterial({
    uniforms: { uT: { value: 0 }, uA: { value: 0 }, uPx: { value: 1 }, uBox: { value: new THREE.Vector3(...seedBox) } }, transparent: true, depthWrite: false, depthTest: false,
    blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
    vertexShader: `uniform float uT,uPx; uniform vec3 uBox; attribute vec2 s; varying vec2 vS; varying float vZ; ${NOISE}
      void main(){ vec3 p=position; vS=s; ${frag} vec4 v=modelViewMatrix*vec4(p,1.); vZ=-v.z; gl_Position=projectionMatrix*v; gl_PointSize=uPx*${size.toFixed(1)}*(.4+s.x)/max(.4,vZ); }`,
    fragmentShader: `uniform float uA,uT; varying vec2 vS; varying float vZ; void main(){ vec2 q=gl_PointCoord-.5; float r=length(q); COLOR }`
  });
  const o = new THREE.Points(g, m); o.frustumCulled = false; return o;
}
const WRAP = 'p=mod(p+uBox*.5, uBox)-uBox*.5;';
function makeAir() {
  const mk = (o: THREE.Points, color: string) => { const m = o.material as THREE.ShaderMaterial; m.fragmentShader = m.fragmentShader.replace('COLOR', color); return o; };
  const xyz = 'float z=p.z; p.z=0.; ';
  return {
    dust: mk(points(260, xyz + `p.x+=uT*(.03+.05*s.y)+.2*sin(uT*.3+s.x*40.); p.y+=.12*sin(uT*.23+s.y*50.)-uT*.012; ${WRAP} p.z=z;`, 9, [7, 4, 5]), 'gl_FragColor=vec4(vec3(1.,.86,.64)*uA*smoothstep(.5,.05,r)*(.18+.2*sin(uT*.8+vS.x*60.)),1.);'),
    embers: mk(points(70, xyz + `p.x+=.35*sin(uT*.9+s.x*40.)+.2*s.y*uT*.3; p.y+=uT*(.35+.5*s.y); ${WRAP} p.z=z;`, 8, [4, 4, 3]), 'gl_FragColor=vec4(vec3(1.,.45,.12)*uA*smoothstep(.5,.0,r)*(.5+.5*sin(uT*9.+vS.x*80.)),1.);'),
    rain: mk(points(1500, xyz + `p.x-=uT*1.6; p.y-=uT*(7.+3.*s.y); ${WRAP} p.z=z;`, 60, [9, 6, 6]), 'float l=smoothstep(.035,.0,abs(q.x+q.y*.18))*smoothstep(.5,.1,abs(q.y)); gl_FragColor=vec4(vec3(.65,.75,.9)*l*uA*.28,1.);'),
    spray: mk(points(420, xyz + `p.x+=uT*(2.+2.*s.y); p.y+=.5*sin(uT*2.+s.x*30.)-uT*.6; ${WRAP} p.z=z;`, 16, [9, 6, 5]), 'gl_FragColor=vec4(vec3(.75,.85,.95)*uA*smoothstep(.5,.0,r)*.22,1.);'),
    motes: mk(points(240, xyz + `p.x+=.3*sin(uT*.4+s.x*40.); p.y+=uT*(.05+.1*s.y); ${WRAP} p.z=z;`, 12, [7, 4, 5]), 'gl_FragColor=vec4(vec3(1.,.93,.75)*uA*smoothstep(.5,.0,r)*(.35+.3*sin(uT*1.3+vS.y*70.)),1.);'),
    chaff: mk(points(160, xyz + `p.x+=uT*(.5+.9*s.y); p.y+=.3*sin(uT*1.4+s.x*30.)-uT*.1; ${WRAP} p.z=z;`, 11, [8, 4.5, 5]), 'gl_FragColor=vec4(vec3(.85,.7,.45)*uA*smoothstep(.5,.2,r)*.35,1.);')
  } as Record<string, THREE.Points>;
}

export class Stage {
  scene = new THREE.Scene(); cam = new THREE.PerspectiveCamera(40, 1, .05, 100);
  private overScene = new THREE.Scene(); private overCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private front: THREE.Mesh; private back: THREE.Mesh; private mats: THREE.ShaderMaterial[];
  private rt: THREE.WebGLRenderTarget; private over: THREE.ShaderMaterial; private air = makeAir(); private airOn: Record<string, number> = {};
  private cache = new Map<string, Promise<ShotTex>>(); private t = 0; private w = 1; private h = 1;
  private look = new THREE.Vector2(); private lookT = new THREE.Vector2(); private dolly = 0; private bob = 0; private focus: [number, number] | null = null; private focusK = 0;
  private fxT = { fire: 0, water: 0, fog: 0, glory: 0, cloth: 0 }; private shake = 0; private snap = 0; private snapDur = 1; private veil = 1; private veilT = 1; private veilRate = 2; private veilCol = new THREE.Color(0);
  private rubCanvas = document.createElement('canvas'); private rubTex: THREE.CanvasTexture; private tweens: ((dt: number) => boolean)[] = [];
  current = ''; base = ''; motion = 1; shots: Record<string, Shot> = {}; open = 0; private blinkT = 3; private openS = 0;

  constructor(private r: THREE.WebGLRenderer) {
    this.rubCanvas.width = 256; this.rubCanvas.height = 144; this.rubTex = new THREE.CanvasTexture(this.rubCanvas);
    const nx = 384, ny = 216, g = new THREE.PlaneGeometry(1 + 2 * MARGIN, 1 + 2 * MARGIN, nx, ny); g.translate(.5, .5, 0);
    const blank = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); blank.needsUpdate = true;
    const u = { dA: { value: blank }, dB: { value: blank }, cA: { value: blank }, cB: { value: blank }, bA: { value: blank }, bB: { value: blank }, mA: { value: blank }, mB: { value: blank },
      uRub: { value: this.rubTex }, uMouth: { value: blank }, uMouthRect: { value: new THREE.Vector4() }, uMouthGrid: { value: new THREE.Vector2(1, 1) }, uOpen: { value: 0 }, uBlink: { value: 0 }, uHasMouth: { value: 0 },
      uMix: { value: 0 }, uT: { value: 0 }, uFire: { value: 0 }, uWater: { value: 0 }, uFog: { value: 0 }, uGlory: { value: 0 }, uCloth: { value: 0 }, uUseRub: { value: 0 }, uGain: { value: 1 }, uBolt: { value: 0 }, uFlat: { value: 0 } };
    const mk = (layer: number) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...u, uLayer: { value: layer } } });
    this.mats = [mk(0), mk(1)];
    this.front = new THREE.Mesh(g, this.mats[0]); this.back = new THREE.Mesh(g, this.mats[1]);
    this.back.renderOrder = 0; this.front.renderOrder = 1; this.front.frustumCulled = this.back.frustumCulled = false;
    this.scene.add(this.back, this.front);
    for (const [k, o] of Object.entries(this.air)) { o.renderOrder = 5; o.visible = false; this.airOn[k] = 0; this.scene.add(o); }
    this.rt = new THREE.WebGLRenderTarget(4, 4);
    this.over = new THREE.ShaderMaterial({ transparent: true, depthTest: false, uniforms: { tS: { value: this.rt.texture }, uS: { value: 0 }, uV: { value: 1 }, uC: { value: this.veilCol }, uZ: { value: 0 } },
      vertexShader: 'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }',
      fragmentShader: `uniform sampler2D tS; uniform float uS,uV,uZ; uniform vec3 uC; varying vec2 v; void main(){
        vec2 q=(v-.5)*(1.-uZ*.25)+.5; vec3 s=texture2D(tS,q).rgb; float a=uS; vec3 c=s;
        a = a + uV*(1.-a); c = mix(s*uS/max(a,1e-4)*(1.-uV), uC, uV/max(a,1e-4)); gl_FragColor=vec4(mix(s,uC,uV), max(uS,uV)); }` });
    const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.over); q.frustumCulled = false; this.overScene.add(q);
  }
  get u() { return this.mats[0].uniforms; }

  tex(k: string): Promise<ShotTex> {
    let p = this.cache.get(k);
    if (!p) {
      const L = async (f: string, srgb: boolean) => { const t = await loader.loadAsync(`${this.base}/${f}`); t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = srgb; t.minFilter = srgb ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.anisotropy = 4; this.r.initTexture(t); return t; };
      const mo = this.shots[k]?.mouth;
      p = Promise.all([L(`${k}.jpg`, true), L(`${k}.bg.jpg`, false), L(`${k}.d.png`, false), L(`${k}.m.png`, false), mo ? L(mo.file, false) : Promise.resolve(undefined)]).then(([c, b, d, m, mouth]) => ({ c: c!, b: b!, d: d!, m: m!, mouth }));
      p.catch(() => this.cache.delete(k)); this.cache.set(k, p);
    }
    return p;
  }
  /** Keep only the given shots in memory. */
  keep(ks: Set<string>) { for (const [k, p] of this.cache) if (!ks.has(k) && k !== this.current) { this.cache.delete(k); p.then(t => Object.values(t).forEach(x => x?.dispose())).catch(() => {}); } }

  private setSide(s: 'A' | 'B', t: ShotTex) { const u = this.u; u['c' + s].value = t.c; u['b' + s].value = t.b; u['d' + s].value = t.d; u['m' + s].value = t.m; }
  private applyFx(fx: string[] = []) {
    const has = (k: string) => fx.includes(k);
    this.fxT = { fire: has('fire') ? 1 : has('lamp') ? .55 : has('torches') ? .9 : 0, water: has('water') ? 1 : has('storm') ? 2 : 0, fog: has('mist') || has('fog') ? 1 : has('smoke') ? .8 : 0, glory: has('glory') ? 1 : 0, cloth: has('wind') || has('storm') ? 1.4 : .5 };
    for (const k in this.air) this.airOn[k] = has(k) || (k === 'spray' && has('storm')) || (k === 'rain' && has('storm')) || (k === 'embers' && (has('fire') || has('torches'))) || (k === 'dust' && (has('sun') || has('lamp'))) || (k === 'chaff' && has('wind')) ? 1 : 0;
    this.bolts = has('lightning'); this.boltT = Math.min(this.boltT, 2.5);
    this.rock = has('sea') || has('storm') ? (has('storm') ? 1 : .35) : 0;
  }
  private bolts = false; private boltT = 2; private boltA = 0; onBolt?: () => void; private rock = 0; private rockS = 0;
  /** One flash of lightning with a single echo: two pulses at most, to stay safe for photosensitive players. */
  bolt() { this.boltA = 1; this.boltT = 5 + Math.random() * 8; this.onBolt?.(); }
  setFx(fx: string[]) { this.applyFx(fx); }

  private grab() { this.r.setRenderTarget(this.rt); this.r.render(this.scene, this.cam); this.r.setRenderTarget(null); }
  private setMouth(k: string, t: ShotTex) {
    const m = this.shots[k]?.mouth, u = this.u; u.uHasMouth.value = m && t.mouth ? 1 : 0;
    if (m && t.mouth) { u.uMouth.value = t.mouth; u.uMouthRect.value.set(m.x, 1 - m.y - m.h, m.w, m.h); u.uMouthGrid.value.set(m.cols, m.rows); }
  }
  async show(k: string, how = 'cut') {
    const t = await this.tex(k); if (how === 'keep') { this.finishMix(k, t); return; }
    const first = !this.current;
    if (how === 'walk' && !first) { this.dollyTo(1.5, 1.3, true); await this.wait(1.05); }
    if (how === 'fade' || first) { this.veilCol.set(0); this.veilRate = 1.6; this.veilT = 1; if (!first) await this.wait(.7); this.veil = 1; }
    if (how === 'flash') { this.veilCol.set(0xfff6e0); this.veilRate = 9; this.veilT = 1; await this.wait(.16); this.veil = 1; }
    if (how === 'cut' || how === 'walk' || how === 'turn') { this.grab(); this.snap = 1; this.snapDur = how === 'cut' ? .3 : .9; }
    this.finishMix(k, t); this.dolly = how === 'walk' ? -.55 : how === 'turn' ? 0 : -.12; this.dollyTo(0, how === 'walk' ? 2.4 : 5);
    if (how === 'turn') { this.look.x = -1; }
    this.focus = null; this.veilT = 0; this.veilRate = how === 'flash' ? .55 : 1.3; this.applyFx(this.shots[k]?.fx);
  }
  private finishMix(k: string, t: ShotTex) { this.current = k; this.setSide('A', t); this.setSide('B', t); this.u.uMix.value = 0; this.u.uUseRub.value = 0; this.setMouth(k, t); if (this.shots[k]) this.applyFx(this.shots[k].fx); }
  /** Prepare a before/after pair: mix(p) or paint(x, y) moves from this picture to that one. */
  async pair(k: string, rub = false) {
    const t = await this.tex(k); this.setSide('B', t); this.u.uMix.value = 0; this.u.uUseRub.value = rub ? 1 : 0;
    const c = this.rubCanvas.getContext('2d')!; c.fillStyle = '#000'; c.fillRect(0, 0, 256, 144); this.rubTex.needsUpdate = true;
  }
  mix(p: number) { this.u.uMix.value = p; }
  paint(x: number, y: number, r = .1) {
    const c = this.rubCanvas.getContext('2d')!, g = c.createRadialGradient(x * 256, y * 144, 0, x * 256, y * 144, r * 256);
    g.addColorStop(0, 'rgba(255,255,255,.5)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 256, 144); this.rubTex.needsUpdate = true;
  }
  paintAll(p: number) { const c = this.rubCanvas.getContext('2d')!; c.fillStyle = `rgba(255,255,255,${p})`; c.fillRect(0, 0, 256, 144); this.rubTex.needsUpdate = true; }

  /** Move the camera in (positive) or out over some seconds; a push eases in, a settle eases out. */
  private dollyTo(to: number, dur: number, easeIn = false) {
    const s = this.dolly; let t = 0;
    this.dollyStep = dt => { t = Math.min(1, t + dt / dur); this.dolly = s + (to - s) * (easeIn ? t * t : 1 - Math.pow(1 - t, 3)); if (easeIn) this.bob = Math.max(this.bob, 1); if (t >= 1) this.dollyStep = null; };
  }
  private dollyStep: ((dt: number) => void) | null = null;
  veilTo(v: number, rate = 1, col = 0) { this.veilCol.set(col); this.veilT = v; this.veilRate = rate; }
  jolt(a = 1) { this.shake = Math.max(this.shake, a); }
  walkBob() { this.bob = 1; }
  lean(xy: [number, number] | null, k = 1) { this.focus = xy; this.focusK = k; }
  pointer(nx: number, ny: number) { this.lookT.set(nx, ny); }
  wait(s: number) { return new Promise<void>(res => { let t = 0; this.tweens.push(dt => { t += dt; if (t >= s) { res(); return false; } return true; }); }); }

  /** Picture coordinates (0..1, y down) to screen pixels, and back. */
  toScreen(x: number, y: number): [number, number] {
    const t = this.u.dA.value as THREE.Texture; const z = 5; void t;
    const v = new THREE.Vector3((x * 2 - 1) * TX * z, ((1 - y) * 2 - 1) * TY * z, -z).project(this.cam);
    return [(v.x + 1) / 2 * this.w, (1 - v.y) / 2 * this.h];
  }
  toPicture(px: number, py: number): [number, number] {
    const v = new THREE.Vector3(px / this.w * 2 - 1, 1 - py / this.h * 2, .5).unproject(this.cam).sub(this.cam.position); v.multiplyScalar(5 / -v.z).add(this.cam.position);
    return [(v.x / (TX * 5) + 1) / 2, 1 - (v.y / (TY * 5) + 1) / 2];
  }
  resize(w: number, h: number) {
    this.w = w; this.h = h; const dpr = this.r.getPixelRatio(); this.rt.setSize(Math.round(w * dpr), Math.round(h * dpr));
    const asp = w / h; this.cam.aspect = asp;
    // Fit so the picture always overfills the window; tall windows see a slice and can look further to each side.
    const ty = Math.min(TY, TX / asp) * .9; this.cam.fov = THREE.MathUtils.radToDeg(2 * Math.atan(ty)); this.cam.updateProjectionMatrix();
    for (const o of Object.values(this.air)) (o.material as THREE.ShaderMaterial).uniforms.uPx.value = dpr * h / 900 * 2;
  }
  update(dt: number) {
    this.t += dt; const u = this.u, t = this.t; u.uT.value = t;
    this.tweens = this.tweens.filter(f => f(dt)); this.dollyStep?.(dt);
    const k = 1 - Math.exp(-dt * 2.6); this.look.lerp(this.lookT, k); this.bob = Math.max(0, this.bob - dt * .9); this.shake = Math.max(0, this.shake - dt * 1.4);
    const ez = (n: 'Fire' | 'Water' | 'Fog' | 'Glory' | 'Cloth', v: number) => { u['u' + n].value += (v - u['u' + n].value) * (1 - Math.exp(-dt * 1.8)); };
    ez('Fire', this.fxT.fire); ez('Water', this.fxT.water); ez('Fog', this.fxT.fog); ez('Glory', this.fxT.glory); ez('Cloth', this.fxT.cloth * this.motion);
    if (this.bolts && (this.boltT -= dt) < 0) this.bolt();
    this.boltA = Math.max(0, this.boltA - dt * 1.5);
    u.uBolt.value = this.boltA * this.boltA * (this.motion < 1 ? .25 : this.boltA > .62 && this.boltA < .76 ? .3 : 1);
    this.rockS += (this.rock - this.rockS) * k;
    // Mouth and eyes
    this.openS += (this.open - this.openS) * (1 - Math.exp(-dt * 22)); u.uOpen.value = this.openS;
    this.blinkT -= dt; if (this.blinkT < -.16) this.blinkT = 2 + Math.random() * 4; u.uBlink.value = this.blinkT < 0 ? Math.sin(Math.PI * Math.min(1, -this.blinkT / .16)) : 0;
    // Camera: breathing, a little parallax with the pointer, a longer look where the picture is wider than the window
    const mo = this.motion, ty = Math.tan(THREE.MathUtils.degToRad(this.cam.fov / 2)), tx = ty * this.cam.aspect;
    const maxYaw = Math.max(0, Math.atan(TX * 1.02) - Math.atan(tx)), maxPit = Math.max(0, Math.atan(TY * 1.02) - Math.atan(ty));
    const fx = this.focus ? (this.focus[0] * 2 - 1) : 0, fy = this.focus ? (1 - this.focus[1] * 2) : 0, fk = this.focus ? .55 * this.focusK : 0;
    const lx = THREE.MathUtils.clamp(this.look.x * (1 - fk * .5) + fx * fk, -1, 1), ly = THREE.MathUtils.clamp(this.look.y * (1 - fk * .5) + fy * fk, -1, 1);
    const br = Math.sin(t * 1.15), st = this.bob * mo;
    this.cam.position.set(lx * .11 * mo + Math.sin(t * .43) * .012 * mo + st * Math.sin(t * 7.2) * .035 + this.rockS * Math.sin(t * .7) * .06 * mo,
      ly * .06 * mo + br * .009 * mo + st * -Math.abs(Math.sin(t * 7.2)) * .05 + this.rockS * Math.sin(t * .9 + 1) * .05 * mo, -this.dolly * (mo * .8 + .2) - fk * .16);
    const s = this.shake * this.shake * mo;
    this.cam.rotation.set(ly * maxPit + br * .0016 * mo + s * (Math.random() - .5) * .03, -lx * maxYaw + s * (Math.random() - .5) * .03, this.rockS * Math.sin(t * .62) * .035 * mo + s * (Math.random() - .5) * .02, 'YXZ');
    this.cam.updateMatrixWorld();
    for (const [n, o] of Object.entries(this.air)) { const m = (o.material as THREE.ShaderMaterial).uniforms; m.uT.value = t; m.uA.value += (this.airOn[n] - m.uA.value) * k; o.visible = m.uA.value > .01; }
    this.snap = Math.max(0, this.snap - dt / this.snapDur); const dv = this.veilT - this.veil; this.veil += Math.sign(dv) * Math.min(Math.abs(dv), dt * this.veilRate);
    this.over.uniforms.uS.value = this.snap * this.snap * (3 - 2 * this.snap); this.over.uniforms.uV.value = this.veil; this.over.uniforms.uZ.value = this.snapDur > .5 ? 1 - this.snap : 0;
    this.r.autoClear = true; this.r.render(this.scene, this.cam);
    if (this.snap > 0 || this.veil > 0) { this.r.autoClear = false; this.r.render(this.overScene, this.overCam); this.r.autoClear = true; }
  }
  reset() { this.keep(new Set()); this.current = ''; this.veil = this.veilT = 1; this.tweens = []; this.dollyStep = null; this.open = 0; this.focus = null; }
}
