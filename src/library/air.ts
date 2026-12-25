import * as THREE from 'three';
import { shared } from './material';

export interface Flame { p: [number, number, number]; s: number; k: string }

/** All flames in one draw: a camera-facing card with a drawn flame and the light it throws into the air. */
export function flames(list: Flame[], night: THREE.Texture | null) {
  void night;
  const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.getAttribute('position'));
  const n = list.length, p = new Float32Array(n * 4), gain = new Float32Array(n * 2);
  list.forEach((f, i) => { p.set([...f.p, f.s], i * 4); gain.set([1, Math.random() * 40], i * 2); });
  g.setAttribute('at', new THREE.InstancedBufferAttribute(p, 4)); const ga = new THREE.InstancedBufferAttribute(gain, 2); ga.setUsage(THREE.DynamicDrawUsage); g.setAttribute('gn', ga); g.instanceCount = n;
  const common = /* glsl */`attribute vec4 at; attribute vec2 gn; varying vec2 vP; varying vec2 vG; uniform float uTime;`;
  const core = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { uTime: shared.uTime },
    vertexShader: common + /* glsl */`void main() { vP = position.xy * 2.; vG = gn; vec3 c = at.xyz; vec3 f = normalize(vec3(cameraPosition.x - c.x, 0., cameraPosition.z - c.z)); vec3 r = vec3(f.z, 0., -f.x);
      float h = at.w * (1. + .12 * (gn.x - 1.)); vec3 w = c + r * position.x * h * .62 + vec3(0., (position.y + .38) * h * 1.15, 0.); gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.); }`,
    fragmentShader: /* glsl */`varying vec2 vP; varying vec2 vG; uniform float uTime;
      float n(vec2 p) { return sin(p.x + sin(p.y * 1.7)) * .5 + sin(p.x * 2.3 - p.y * 1.3 + 1.7) * .25; }
      void main() { float y = vP.y * .5 + .5, t = uTime + vG.y; float x = vP.x + n(vec2(t * 3.1, t * 1.3 - y * 2.4)) * .20 * y * y;
        float top = .93 + .05 * n(vec2(t * 5., vG.y)); float yy = y / top; float w = .50 * pow(clamp(yy, 0., 1.), .42) * pow(clamp(1. - yy, 0., 1.), .72) * 1.55;
        float d = abs(x) / max(w, .001); float a = smoothstep(1., .72, d) * step(yy, 1.) * smoothstep(0., .05, y);
        float in1 = smoothstep(1.05, .0, d); vec3 c = mix(vec3(1., .30, .05) * 5., vec3(1., .66, .27) * 17., in1 * smoothstep(.04, .35, y));
        c = mix(c, vec3(.10, .22, .9) * 1.2, smoothstep(.20, .02, y) * .75); float dark = smoothstep(.22, .0, length(vec2(x * 1.6, (y - .13)))) ; c *= 1. - dark * .75;
        a *= mix(.55, 1., smoothstep(.05, .3, y)); gl_FragColor = vec4(c * a * vG.x, a * .85); }`,
  });
  const halo = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, depthTest: true, blending: THREE.AdditiveBlending, uniforms: { uTime: shared.uTime },
    vertexShader: common + /* glsl */`void main() { vP = position.xy * 2.; vG = gn; vec4 v = viewMatrix * vec4(at.xyz + vec3(0., .018, 0.), 1.); float s = at.w * 15.; v.xyz += normalize(-v.xyz) * .07; v.xy += position.xy * s; gl_Position = projectionMatrix * v; }`,
    fragmentShader: /* glsl */`varying vec2 vP; varying vec2 vG; void main() { float r = length(vP), k = max(0., 1. - r); float g = k * k * (.010 / (r * r + .02) + .05); gl_FragColor = vec4(vec3(1., .56, .22) * g * .55 * vG.x, 1.); }`,
  });
  const a = new THREE.Mesh(g, core), b = new THREE.Mesh(g, halo); a.frustumCulled = b.frustumCulled = false; a.renderOrder = 6; b.renderOrder = 7;
  const grp = new THREE.Group(); grp.add(a, b); return { group: grp, gain: ga };
}

/** the glass bowl of a hanging lamp: amber oil with the flame in it */
export const lampGlass = () => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { ...shared },
  vertexShader: /* glsl */`attribute vec3 color; varying vec3 vN, vW; varying float vH; varying float vGn; uniform vec3 uLampPos[10]; uniform float uLampGain[10];
    void main() { vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); vH = color.x * 2.5; vGn = 1.; for (int i = 0; i < 10; i++) { vec3 d = uLampPos[i] - vW; if (dot(d, d) < .1) vGn = uLampGain[i]; } gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: /* glsl */`varying vec3 vN, vW; varying float vH; varying float vGn; void main() { vec3 V = normalize(cameraPosition - vW); float f = 1. - abs(dot(normalize(vN), V)); float oil = smoothstep(.62, .56, vH);
    float men = exp(-pow((vH - .60) / .022, 2.)); vec3 c = vec3(1., .47, .12) * oil * (.10 + .34 * pow(vH, 1.5) + .30 * f * f) + vec3(1., .66, .34) * (.028 + .42 * pow(f, 3.)) + vec3(1., .72, .4) * men * .55; float a = .10 + oil * .34 + .35 * f * f * f;
    gl_FragColor = vec4(c * vGn, a); }`,
});

/** leaded window: old glass bends the night behind it, pane by pane */
export const windowGlass = (night: THREE.Texture) => new THREE.ShaderMaterial({
  uniforms: { t: { value: night }, uTime: shared.uTime },
  vertexShader: /* glsl */`varying vec2 vUv; varying vec3 vW; void main() { vUv = uv * 8.; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
  fragmentShader: /* glsl */`uniform sampler2D t; varying vec2 vUv; varying vec3 vW;
    float h(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 43758.5); }
    void main() { vec2 a = vec2(vW.y + vW.x * 1.55, vW.y - vW.x * 1.55) / .2945; vec2 id = floor(a); vec2 k = vec2(h(id), h(id + 7.3)) - .5;
      vec3 d = normalize(vW - cameraPosition); d.xy += min(.6, 1.3 / distance(vW, cameraPosition)) * (k * .035 + .007 * vec2(sin(vW.y * 31. + vW.x * 13.), sin(vW.x * 37. - vW.y * 9.)));
      vec2 u = vec2(d.x / -d.z * .75 + .5, d.y / -d.z * .90 + .44); vec3 c = texture2D(t, clamp(u, .01, .99)).rgb; c *= c; c *= vec3(.86, .97, 1.1) * (.86 + .28 * h(id + 3.1));
      c = c * 2.3 + vec3(.005, .009, .018); gl_FragColor = vec4(c, 1.); }`,
});

/** moonlight standing in the dusty air: the slanted prism under the window, marched in a few steps */
export function moonbeam(w: { hw: number; z0: number; z1: number; y: number }, dir: THREE.Vector3) {
  const L = 9.5, g = new THREE.BufferGeometry(), c: number[] = [];
  for (const k of [0, L]) for (const [x, y] of [[-w.hw, w.z0], [w.hw, w.z0], [w.hw, w.z1], [-w.hw, w.z1]]) c.push(x + dir.x * k, y + dir.y * k, -w.y + dir.z * k);
  g.setAttribute('position', new THREE.Float32BufferAttribute(c, 3)); g.setIndex([0, 1, 2, 0, 2, 3, 5, 4, 7, 5, 7, 6, 4, 0, 3, 4, 3, 7, 1, 5, 6, 1, 6, 2, 3, 2, 6, 3, 6, 7, 4, 5, 1, 4, 1, 0]);
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.BackSide, depthTest: false, blending: THREE.AdditiveBlending,
    uniforms: { uTime: shared.uTime, D: { value: dir }, W: { value: new THREE.Vector4(w.hw, w.z0, w.z1, -w.y) }, uK: { value: 1 } },
    vertexShader: /* glsl */`varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */`uniform vec3 D; uniform vec4 W; uniform float uTime, uK; varying vec3 vW;
      float h(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      float nz(vec3 p) { return .5 + .25 * sin(p.x * 2.1 + sin(p.y * 1.7 + uTime * .11)) + .25 * sin(p.z * 1.9 - p.y * 2.3 + uTime * .07); }
      void main() { vec3 o = cameraPosition, r = normalize(vW - o); float far = length(vW - o); if (r.y < 0.) far = min(far, -o.y / r.y);
        // clip to the table's footprint so the shaft doesn't glow through it
        float near = 0.; vec3 e = o; // enter the prism: solve in sheared space
        vec3 so = vec3(o.xy - D.xy / D.z * (o.z - W.w), o.z), sr = vec3(r.xy - D.xy / D.z * r.z, r.z);
        vec3 a = (vec3(-W.x, W.y, -99.) - so) / sr, b = (vec3(W.x, W.z, W.w * -0. + -1.) - so) / sr; vec3 mn = min(a, b), mx = max(a, b); near = max(0., max(mn.x, mn.y)); far = min(far, min(mx.x, mx.y));
        if (far <= near) discard; const int N = 14; float s = (far - near) / float(N), j = h(gl_FragCoord.xy), sum = 0.;
        for (int i = 0; i < N; i++) { vec3 p = o + r * (near + s * (float(i) + j)); float k = (p.z - W.w) / D.z; if (k < 0.) continue; vec2 q = p.xy - D.xy * k;
          float sf = .02 + k * .012; float m = smoothstep(0., sf, W.x - abs(q.x)) * smoothstep(0., sf, q.y - W.y) * smoothstep(0., sf, W.z - q.y); m *= 1. - (1. - smoothstep(.03, .05 + sf, abs(q.x))) * .8; float ty = mix(W.y, W.z, .62); m *= 1. - (1. - smoothstep(.03, .05 + sf, abs(q.y - ty))) * .8;
          sum += m * exp(-k * .22) * nz(p * .8) ; }
        gl_FragColor = vec4(vec3(.36, .55, 1.) * sum * s * .052 * uK, 1.); }`,
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 4; return mesh;
}

export function dust(n: number, dir: THREE.Vector3, w: { hw: number; z0: number; z1: number; y: number }) {
  const g = new THREE.BufferGeometry(), p = new Float32Array(n * 3), s = new Float32Array(n);
  for (let i = 0; i < n; i++) { p.set([(Math.random() - .5) * 8.4, Math.random() * 3.6 + .15, -Math.random() * 14.4], i * 3); s[i] = Math.random(); }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('sd', new THREE.BufferAttribute(s, 1));
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...shared, uPx: { value: 900 }, D: { value: dir }, W: { value: new THREE.Vector4(w.hw, w.z0, w.z1, -w.y) } },
    vertexShader: /* glsl */`attribute float sd; uniform float uTime, uPx; uniform vec3 uLampPos[10]; uniform vec3 uTable, uGlowPos, uGlowCol, D; uniform vec4 W; varying vec3 vC;
      void main() { vec3 p = position; float t = uTime * .05 + sd * 60.; p += vec3(sin(t * 1.3 + sd * 9.), sin(t + sd * 23.) * .8, cos(t * 1.1 + sd * 5.)) * .28; p.y = mod(p.y - uTime * .006 * (.4 + sd), 3.7) + .1;
        float l = 0.; for (int i = 0; i < 10; i++) { vec3 d = uLampPos[i] - p; l += 1. / (dot(d, d) * 9. + .3); } { vec3 d = uTable - p; l += .8 / (dot(d, d) * 7. + .4); }
        vec3 c = vec3(1., .6, .28) * l * .55; { vec3 d = uGlowPos - p; c += uGlowCol * .5 / (dot(d, d) * 8. + .1); }
        float k = (p.z - W.w) / D.z; vec2 q = p.xy - D.xy * k; float b = step(0., k) * smoothstep(0., .08, W.x - abs(q.x)) * smoothstep(0., .08, q.y - W.y) * smoothstep(0., .08, W.z - q.y); c += vec3(.4, .6, 1.) * b * exp(-k * .16) * .55;
        vec4 v = viewMatrix * vec4(p, 1.); float z = -v.z; float sz = uPx * (.0016 + .0022 * sd * sd) / z; float f = min(1., sz / 1.4); vC = c * f * f * smoothstep(.25, .8, z) * (.6 + .4 * sin(uTime * (.4 + sd) + sd * 40.)); gl_PointSize = max(sz, 1.4); gl_Position = projectionMatrix * v; }`,
    fragmentShader: /* glsl */`varying vec3 vC; void main() { vec2 q = gl_PointCoord * 2. - 1.; float a = max(0., 1. - dot(q, q)); gl_FragColor = vec4(vC * a * a * .5, 1.); }`,
  });
  const o = new THREE.Points(g, m); o.frustumCulled = false; o.renderOrder = 5; return o;
}
