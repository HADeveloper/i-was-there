import * as THREE from 'three';

// The things of this story: the mat he lies on, the four ropes, the stone roller. All shaped here, as they bend with what is done to them.
const V = THREE.Vector3;
function cloth(w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d')!); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; }
/** Plaited rushes: over two, under two, with a few darker rows near the ends and a bound edge worn pale. */
const rushes = () => cloth(512, 1024, g => {
  let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; g.fillStyle = '#6d5632'; g.fillRect(0, 0, 512, 1024);
  for (let y = 0; y < 128; y++) for (let x = 0; x < 64; x++) { const over = ((x + y) >> 1) % 2, band = [9, 10, 13, 14, 113, 114, 117, 118].includes(y), k = .78 + r() * .34, c = band ? [112, 66, 38] : [196, 164, 108]; g.fillStyle = `rgb(${c.map(v => Math.min(255, v * k) | 0).join()})`; if (over) g.fillRect(x * 8 - 3, y * 8 + 1, 13, 6); else g.fillRect(x * 8 + 1, y * 8 - 3, 6, 13); g.fillStyle = 'rgba(40,26,10,.28)'; if (over) g.fillRect(x * 8 - 3, y * 8 + 5, 13, 2); else g.fillRect(x * 8 + 5, y * 8 - 3, 2, 13); }
  for (let i = 0; i < 26; i++) { const x = 256 + (r() - .5) * 260, y = 300 + r() * 560, q = 40 + r() * 90, a = g.createRadialGradient(x, y, 0, x, y, q); a.addColorStop(0, `rgba(${r() < .6 ? '60,42,22' : '226,204,156'},.17)`); a.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = a; g.fillRect(0, 0, 512, 1024); }
  for (const x of [0, 494]) { g.fillStyle = '#9a7c4e'; g.fillRect(x, 0, 18, 1024); for (let y = 0; y < 1024; y += 14) { g.fillStyle = r() < .5 ? '#6a4f2c' : '#b5976299'; g.fillRect(x, y, 18, 4); } }
});
const twine = () => cloth(32, 64, g => { g.fillStyle = '#b39a6c'; g.fillRect(0, 0, 32, 64); for (let y = -32; y < 96; y += 10) { g.strokeStyle = 'rgba(66,46,22,.75)'; g.lineWidth = 3; g.beginPath(); g.moveTo(0, y); g.lineTo(32, y + 20); g.stroke(); g.strokeStyle = 'rgba(236,214,166,.5)'; g.lineWidth = 2; g.beginPath(); g.moveTo(0, y + 5); g.lineTo(32, y + 25); g.stroke(); } });
const wool = () => cloth(128, 128, g => { g.fillStyle = '#6f5b49'; g.fillRect(0, 0, 128, 128); for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) { const k = 88 + Math.random() * 46 | 0; g.fillStyle = `rgb(${k + 18},${k},${k - 18})`; if ((x + y) % 2) g.fillRect(x * 4, y * 4 + 1, 5, 2); else g.fillRect(x * 4 + 1, y * 4, 2, 5); } });

/** Undyed wool with a few stripes at the hem, for the blanket over his legs. */
const homespun = () => cloth(256, 256, g => { let s = 11; const r = () => (s = (s * 16807) % 2147483647) / 2147483647; for (let y = 0; y < 128; y++) { const v = y / 128, band = (v > .06 && v < .10) || (v > .13 && v < .15) || (v > .84 && v < .90) || (v > .93 && v < .95), c = band ? [96, 58, 44] : [168, 150, 122]; for (let x = 0; x < 128; x++) { const k = .80 + r() * .26 + ((x + y) % 2 ? .05 : -.05); g.fillStyle = `rgb(${c.map(q => Math.min(255, q * k) | 0).join()})`; g.fillRect(x * 2, y * 2, 2, 2); } } });

/** half its width, half its length */
export const WIDE = .40, LONG = .95;
const NU = 12, NV = 26, CU = 22, CV = 26;
/** u runs from his right to his left, v from his head to his feet. Corners in the order head right, head left, feet right, feet left. */
export class Mat {
  group = new THREE.Group(); corners = [new V(), new V(), new V(), new V()]; sag = 0; /** the bundle under his shoulders */ pillow: THREE.Mesh; roll: THREE.Group; /** the blanket from his waist to his feet, and how far he has pushed it down */ cover: THREE.Mesh; push = 0;
  private sheet: THREE.Mesh; private pos: Float32Array; private bump = new Float32Array((NU + 1) * (NV + 1));
  constructor() {
    const t = rushes(), g = new THREE.PlaneGeometry(1, 1, NU, NV), m = new THREE.MeshStandardMaterial({ map: t, bumpMap: t, bumpScale: 2.2, roughness: .92, side: THREE.DoubleSide }); this.pos = g.attributes.position.array as Float32Array;
    this.sheet = new THREE.Mesh(g, m); this.sheet.castShadow = this.sheet.receiveShadow = true; this.sheet.frustumCulled = false; for (let i = 0; i < this.bump.length; i++) this.bump[i] = Math.sin(i * 12.99) * .004 + Math.sin((i % (NU + 1)) * 1.3) * .004;
    const w = wool(); w.repeat.set(3, 2); this.pillow = new THREE.Mesh(new THREE.CapsuleGeometry(.10, .34, 6, 14).rotateZ(Math.PI / 2).scale(1, .82, 1.25), new THREE.MeshStandardMaterial({ map: w, bumpMap: w, bumpScale: 2, roughness: .95 })); this.pillow.castShadow = this.pillow.receiveShadow = true;
    // rolled up, as a man carries his bed: turns of rush seen at the ends, tied with a cord
    this.roll = new THREE.Group(); const q = t.clone(); q.repeat.set(1.6, .8); q.needsUpdate = true; const pr: THREE.Vector2[] = []; for (let i = 0; i <= 6; i++) pr.push(new THREE.Vector2(.088 + (i % 2) * .004, -.40 + i * .8 / 6)); const tube = new THREE.Mesh(new THREE.LatheGeometry(pr, 20), new THREE.MeshStandardMaterial({ map: q, bumpMap: q, bumpScale: 2, roughness: .92 })), ends = new THREE.MeshStandardMaterial({ map: cloth(128, 128, c => { c.fillStyle = '#5b452a'; c.fillRect(0, 0, 128, 128); c.lineWidth = 3.4; for (let k = 0; k < 2; k++) { c.strokeStyle = k ? '#8d7146' : '#c9a970'; c.beginPath(); for (let a = 0; a < 44; a += .1) c.lineTo(64 + Math.cos(a + k * .7) * a * 1.42, 64 + Math.sin(a + k * .7) * a * 1.42); c.stroke(); } }), roughness: .95 });
    this.roll.add(tube); for (const s of [-1, 1]) { const e = new THREE.Mesh(new THREE.CircleGeometry(.09, 20).rotateX(s > 0 ? -Math.PI / 2 : Math.PI / 2), ends); e.position.y = s * .397; this.roll.add(e); const c = new THREE.Mesh(new THREE.TorusGeometry(.093, .008, 5, 18).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ map: twine(), roughness: .9 })); c.position.y = s * .22; this.roll.add(c); } this.roll.traverse(o => { o.castShadow = o.receiveShadow = true; }); this.roll.visible = false;
    const h = homespun(); this.cover = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, CU, CV), new THREE.MeshStandardMaterial({ map: h, bumpMap: h, bumpScale: 1.6, roughness: .97, side: THREE.DoubleSide })); this.cover.castShadow = this.cover.receiveShadow = true; this.cover.frustumCulled = false;
    this.group.add(this.sheet, this.pillow, this.roll, this.cover);
  }
  /** Lays it out between its corners, as deep in the middle as `sag`; what lies on it presses a trough down its length. */
  shape() {
    const [a, b, c, d] = this.corners, p = this.pos, q = new V(), e = new V(); let i = 0;
    for (let y = 0; y <= NV; y++) { const v = y / NV, end = Math.pow(Math.abs(2 * v - 1), 7); for (let x = 0; x <= NU; x++, i++) { const u = x / NU, s = 1 - (2 * u - 1) ** 2, k = 1 - Math.pow(Math.abs(2 * u - 1), 2.6); q.lerpVectors(a, b, u); e.lerpVectors(c, d, u); q.lerp(e, v); q.y -= this.sag * (k * (1 - end * .55) + (1 - s) * (1 - (2 * v - 1) ** 2) * .42); p[i * 3] = q.x; p[i * 3 + 1] = q.y + this.bump[i]; p[i * 3 + 2] = q.z; } }
    const g = this.sheet.geometry; g.attributes.position.needsUpdate = true; g.computeVertexNormals();
  }
  /** The blanket: up over his hips, thighs, knees and toes, and down to the mat on either side. */
  drape() {
    const [a, b, c, d] = this.corners, p = (this.cover.geometry.attributes.position.array as Float32Array), q = new V(), e = new V(), m = (x: number, y: number, k: number) => x + (y - x) * k, V0 = m(.32, .80, this.push), V1 = 1.015, half = Math.min(WIDE, a.distanceTo(b) / 2 + .03); let i = 0;
    for (let y = 0; y <= CV; y++) { const k = y / CV, v = m(V0, V1, k), top = v < .56 ? m(.362, .27, Math.min(1, (v - .32) / .22)) : v < .76 ? m(.27, .205, (v - .56) / .20) : v < .90 ? m(.205, .16, (v - .76) / .14) : v < .955 ? m(.16, .285, ((v - .90) / .055) ** 1.4) : m(.285, .02, Math.min(1, (v - .955) / .04)), wide = v < .56 ? m(.335, .29, (v - .32) / .24) : v < .90 ? m(.29, .20, (v - .56) / .34) : .20;
      for (let x = 0; x <= CU; x++, i++) { const u = (x / CU - .5) * 1.86, X = Math.abs(u) * half, crease = Math.sin(v * 31 + u * 5.2) * Math.sin(u * 9 + v * 7) * .008 + this.push * Math.sin(k * 19 + u * 3) * .030, body = X < wide ? top * Math.pow(1 - (X / wide) ** 2.6, .6) : 0, legs = v > .60 && v < .93 ? -.055 * Math.exp(-((X / .045) ** 2)) : 0, U = .5 + u / 2;
        q.lerpVectors(a, b, U); e.lerpVectors(c, d, U); q.lerp(e, v); const s = 1 - (2 * U - 1) ** 2, end = Math.pow(Math.abs(2 * v - 1), 7), sheet = q.y - this.sag * ((1 - Math.pow(Math.abs(2 * U - 1), 2.6)) * (1 - end * .55) + (1 - s) * (1 - (2 * v - 1) ** 2) * .42), bed = q.y - this.sag;
        p[i * 3] = q.x; p[i * 3 + 1] = Math.max(sheet + .017 + Math.max(0, crease), body > 0 ? bed + .012 + body + legs + crease + (y === 0 ? -.012 : 0) + this.push * .05 : -1e3); p[i * 3 + 2] = q.z; } }
    this.cover.geometry.attributes.position.needsUpdate = true; this.cover.geometry.computeVertexNormals();
  }
  set flat(on: boolean) { this.sheet.visible = this.pillow.visible = this.cover.visible = on; }
  /** the height of its middle */
  middle(out = new V()) { out.set(0, 0, 0); for (const c of this.corners) out.addScaledVector(c, .25); out.y -= this.sag; return out; }
}

const RING = 6, STEP = 22;
/** Up to four ropes in one draw. Each runs through the points it is given and hangs a little between them. */
export class Ropes {
  mesh: THREE.Mesh; private pos: Float32Array; private nor: Float32Array; private n = 4;
  constructor(r = .0125) {
    const g = new THREE.BufferGeometry(), N = this.n * (STEP + 1) * (RING + 1), uv = new Float32Array(N * 2), ix: number[] = []; this.pos = new Float32Array(N * 3); this.nor = new Float32Array(N * 3); this.r = r;
    for (let k = 0; k < this.n; k++) for (let i = 0; i <= STEP; i++) for (let j = 0; j <= RING; j++) { const a = (k * (STEP + 1) + i) * (RING + 1) + j; uv[a * 2] = j / RING; uv[a * 2 + 1] = i * 2.2; if (i < STEP && j < RING) { const b = a + RING + 1; ix.push(a, b, a + 1, a + 1, b, b + 1); } }
    g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.nor, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(ix); const t = twine(); this.mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: t, bumpMap: t, bumpScale: 1.5, roughness: .9, side: THREE.DoubleSide })); this.mesh.frustumCulled = false; this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.visible = false;
  }
  private r: number;
  set(k: number, pts: THREE.Vector3[], slack = 0) {
    const L = pts.slice(1).map((p, i) => p.distanceTo(pts[i])), all = L.reduce((a, b) => a + b, 0) || 1, at = (t: number, o: THREE.Vector3) => { let d = t * all; for (let i = 0; i < L.length; i++) { if (d <= L[i] || i === L.length - 1) { const u = Math.min(1, d / (L[i] || 1)); o.lerpVectors(pts[i], pts[i + 1], u); o.y -= slack * Math.min(1, L[i]) * 4 * u * (1 - u); return o; } d -= L[i]; } return o; };
    const p = new V(), q = new V(), d = new V(), s = new V(), u = new V(); for (let i = 0; i <= STEP; i++) { at(i / STEP, p); at(Math.min(1, i / STEP + .02), q); at(Math.max(0, i / STEP - .02), d); d.subVectors(q, d).normalize(); s.set(d.z, 0, -d.x); if (s.lengthSq() < 1e-4) s.set(1, 0, 0); s.normalize(); u.crossVectors(d, s); for (let j = 0; j <= RING; j++) { const a = j / RING * Math.PI * 2, c = Math.cos(a), n = Math.sin(a), o = ((k * (STEP + 1) + i) * (RING + 1) + j) * 3; for (let m = 0; m < 3; m++) { const v = s.getComponent(m) * c + u.getComponent(m) * n; this.nor[o + m] = v; this.pos[o + m] = p.getComponent(m) + v * this.r; } } }
    const g = this.mesh.geometry; g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true;
  }
}
/** The stone every roof keeps, to press the mud flat after rain. Lies along x. */
export function roller() {
  const o = new THREE.Group(), pr: THREE.Vector2[] = [new THREE.Vector2(0, -.31)]; for (let i = 0; i <= 10; i++) pr.push(new THREE.Vector2(.138 + Math.sin(i * 2.3) * .004 - (i % 10 ? 0 : .014), -.31 + i * .062)); pr.push(new THREE.Vector2(0, .31));
  const stone = cloth(256, 128, g => { g.fillStyle = '#8f887c'; g.fillRect(0, 0, 256, 128); for (let i = 0; i < 2600; i++) { const k = 96 + Math.random() * 90 | 0; g.fillStyle = `rgba(${k},${k - 5},${k - 14},.5)`; g.fillRect(Math.random() * 256, Math.random() * 128, 1 + Math.random() * 3, 1 + Math.random() * 2); } }), s = new THREE.Mesh(new THREE.LatheGeometry(pr, 26).rotateZ(Math.PI / 2), new THREE.MeshStandardMaterial({ map: stone, bumpMap: stone, bumpScale: 5, roughness: .95 })), a = new THREE.Mesh(new THREE.CylinderGeometry(.017, .02, .92, 8).rotateZ(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x6b4d30, roughness: .85 }));
  o.add(s, a); o.traverse(m => { m.castShadow = m.receiveShadow = true; }); return o;
}
