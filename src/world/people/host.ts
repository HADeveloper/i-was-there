/** The heavenly host: thousands of far-off figures of light, tier behind tier into the depth of the sky. One draw call.
 * The figures are pictures of our own angel in four attitudes, taken once when first asked for. */
import * as THREE from 'three';
import type { Pose } from '../types';
import type { Rig } from './rig';

const POSES: Pose[] = ['stand', 'awe', 'hold', 'stand'];
export class Host {
  group = new THREE.Group(); private want = 0; private now = 0; private mat: THREE.ShaderMaterial | null = null; private busy = false;
  constructor(private renderer: THREE.WebGLRenderer, private angel: () => Promise<Rig>, private n: number) { this.group.name = 'host'; this.group.visible = false; }
  set(level: number) { this.want = Math.min(1, Math.max(0, level)); if (level > 0 && !this.mat && !this.busy) { this.busy = true; void this.build(); } }
  private async portrait() {
    const S = 256, rt = new THREE.WebGLRenderTarget(S * 2, S, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, type: THREE.HalfFloatType, samples: 4 }), sc = new THREE.Scene(), cam = new THREE.OrthographicCamera(-.5, .5, 2.04, -.0, .1, 10); rt.texture.anisotropy = 4;
    sc.add(new THREE.HemisphereLight(0xffffff, 0xd8b070, 1.5)); const d = new THREE.DirectionalLight(0xfff0d0, 3.4); d.position.set(.6, 2.4, 2); sc.add(d); cam.position.set(0, 0, 4);
    const r = this.renderer, old = r.getRenderTarget(), ac = r.autoClear, cc = r.getClearColor(new THREE.Color()), ca = r.getClearAlpha(), tm = r.toneMapping, xr = r.xr.enabled, sh = r.shadowMap.autoUpdate; const a = await this.angel(); a.light(0); sc.add(a.group);
    r.toneMapping = THREE.NoToneMapping; r.xr.enabled = false; r.shadowMap.autoUpdate = false; r.setRenderTarget(rt); r.setClearColor(0, 0); r.clear(); r.autoClear = false;
    POSES.forEach((p, i) => { a.place([0, 0], Math.PI + (i === 3 ? .7 : i === 1 ? -.35 : 0), 0); a.pose(p, 0); a.update(.016, i, null); if (i === 0) a.gesture('open_hands'); for (let k = 0; k < (i ? 6 : 60); k++) a.update(1 / 60, k / 60, null); rt.viewport.set(i * S / 2, 0, S / 2, S); r.setRenderTarget(rt); r.render(sc, cam); });
    rt.viewport.set(0, 0, S * 2, S); r.setRenderTarget(old); r.autoClear = ac; r.setClearColor(cc, ca); r.toneMapping = tm; r.xr.enabled = xr; r.shadowMap.autoUpdate = sh; return rt.texture;
  }
  private async build() {
    const tex = await this.portrait(), g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, 0, 0, .5, 0, 0, .5, 1, 0, -.5, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, at: number[] = [], pr: number[] = [];
    // tiers: each one a ring of the sky, higher and further than the last, swept a little like the arms of a galaxy
    const tiers = 64; let left = this.n;
    for (let i = 0; i < tiers && left > 0; i++) {
      const u = i / (tiers - 1), R = 95 * Math.pow(24, Math.pow(u, 1.15)), el0 = .16 + 1.32 * Math.pow(u, .8), count = Math.min(left, Math.round(this.n / tiers * (.55 + 1.5 * Math.sin(Math.PI * Math.pow(u, .8)) + .8 * u) * Math.max(.12, Math.min(1, (1.03 - u) * 5)) + 10)); left -= count;
      for (let k = 0; k < count; k++) {
        const s = (k + .5 + (rnd() - .5) * (.5 + u * 2)) / count, a = s * Math.PI * 2 + u * 2.1, sweep = Math.sin(a * 2 + u * 9) * .055 + Math.sin(a * 5 - u * 14) * .016, arm = .5 + .5 * Math.cos(a * 2 - u * 5.2); if (rnd() > .22 + .78 * arm) continue;
        const el = el0 + sweep + (rnd() - .5) * (.01 + u * .035), r = R * (1 + (rnd() - .5) * .05); at.push(Math.sin(a) * Math.cos(el) * r, Math.sin(el) * r, Math.cos(a) * Math.cos(el) * r); pr.push(Math.floor(rnd() * 4), .85 + rnd() * .3, rnd(), (.3 + .7 * arm) * (.45 + 1.1 * rnd() * rnd()));
      }
    }
    g.setAttribute('iAt', new THREE.InstancedBufferAttribute(new Float32Array(at), 3)); g.setAttribute('iP', new THREE.InstancedBufferAttribute(new Float32Array(pr), 4)); g.instanceCount = at.length / 3;
    this.mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, uniforms: { map: { value: tex }, k: { value: 0 }, t: { value: 0 } },
      vertexShader: `attribute vec3 iAt; attribute vec4 iP; uniform float k, t; varying vec2 vU; varying float vA, vFar; varying vec3 vC;
        void main() { float d = length(iAt), el = asin(iAt.y / d) / 1.57; vec3 f = normalize(iAt), side = normalize(cross(vec3(0., 1., 0.), f)), up = mix(vec3(0., 1., 0.), normalize(cross(f, side)), .75);
          float far = smoothstep(150., 1300., d), h = max(3.4 * iP.y, d * mix(.0165, .0052, far) * iP.y), in0 = smoothstep(0., .35, k * 1.35 - (1. - el) * .0 - iP.z * .25 - far * .75), bob = sin(t * (.5 + iP.z) + iP.z * 40.) * .05;
          vec3 p = iAt + side * position.x * h * .5 * -1. + up * (position.y - .5 + bob) * h; vU = vec2((iP.x + uv0().x) / 4., position.y); vFar = far; vA = in0 * iP.w * mix(1.15, .8, far) * (.86 + .14 * sin(t * (1. + iP.z * 2.) + iP.z * 60.)); vC = mix(vec3(1., .84, .58), vec3(1., .66, .3), clamp(far * .75 + iP.z * .25, 0., 1.));
          gl_Position = projectionMatrix * viewMatrix * vec4(p + (modelMatrix * vec4(0., 0., 0., 1.)).xyz, 1.); }`.replace('uv0().x', '(position.x + .5)'),
      fragmentShader: `uniform sampler2D map; varying vec2 vU; varying float vA, vFar; varying vec3 vC;
        void main() { vec4 c = texture2D(map, vU); vec2 q = vec2((fract(vU.x * 4.) - .5) * 1.5, vU.y - .55); float halo = exp(-dot(q, q) * 7.) * .3 * smoothstep(.75, .3, length(q)); vec3 l = c.rgb * c.rgb * .8 + c.a * .1; gl_FragColor = vec4((l + halo) * vC * vA, 1.); 
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        }`,
    });
    const m = new THREE.Mesh(g, this.mat); m.frustumCulled = false; m.renderOrder = 5; this.group.add(m);
    // the light between them, thickest along the arms
    const haze = new THREE.Mesh(new THREE.SphereGeometry(2600, 48, 24, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.ShaderMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, uniforms: this.mat.uniforms,
      vertexShader: 'varying vec3 vP; void main() { vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform float k, t; varying vec3 vP; float h(vec3 p) { return fract(sin(dot(p, vec3(12.99, 78.23, 37.7))) * 43758.5); }
        float n(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h(i), h(i + vec3(1, 0, 0)), f.x), mix(h(i + vec3(0, 1, 0)), h(i + vec3(1, 1, 0)), f.x), f.y), mix(mix(h(i + vec3(0, 0, 1)), h(i + vec3(1, 0, 1)), f.x), mix(h(i + vec3(0, 1, 1)), h(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
        void main() { vec3 d = normalize(vP); float el = asin(d.y), u = pow(clamp((el - .1) / 1.3, 0., 1.), 1.25), a = atan(d.x, d.z), arm = mix(.5 + .5 * cos(a * 2. - u * 5.2), .5, smoothstep(.7, .97, u)), c = n(d * 6. + t * .01) * .6 + n(d * 15.) * .3 + n(d * 34.) * .15;
          float g = (.18 + .82 * arm * arm) * smoothstep(.02, .3, el) * (.35 + c) * k; gl_FragColor = vec4(mix(vec3(1., .62, .26), vec3(1., .8, .5), u) * g * .085 + vec3(1., .74, .4) * pow(u, 4.) * k * .13 + h(d * 900.) * .003 * k, 1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        }` })); haze.frustumCulled = false; haze.renderOrder = 4; this.group.add(haze);
  }
  update(dt: number, t: number, cam: THREE.Camera) {
    this.now += (this.want - this.now) * (1 - Math.exp(-dt * .9)); this.group.visible = !!this.mat && (this.now > .004 || this.want > 0); if (!this.mat || !this.group.visible) return;
    cam.getWorldPosition(this.group.position); this.group.position.y -= 2; this.mat.uniforms.k!.value = this.now; this.mat.uniforms.t!.value = t;
  }
}
