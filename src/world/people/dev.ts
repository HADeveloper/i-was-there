/** Workbench for the people part: a fire, some ground, and whoever the address asks for. Driven by tools/world/people/shot.mjs. */
import * as THREE from 'three';
import { createPeople } from './index';
import type { Ctx, Land } from '../types';
const q = new URLSearchParams(location.search), renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(innerWidth, innerHeight); renderer.setPixelRatio(1); renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.25; renderer.shadowMap.enabled = true; document.body.append(renderer.domElement);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, .05, 4000); scene.background = new THREE.Color(0x0a0f1c);
const day = q.get('time') === 'day', slope = +(q.get('slope') ?? 0), height = (x: number, z: number) => slope * (Math.sin(x * .7) * .3 + z * .12);
const gg = new THREE.PlaneGeometry(60, 60, 120, 120).rotateX(-Math.PI / 2); { const p = gg.attributes.position as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) p.setY(i, height(p.getX(i), p.getZ(i))); gg.computeVertexNormals(); }
const c = document.createElement('canvas'); c.width = c.height = 512; const x2 = c.getContext('2d')!; x2.fillStyle = '#6d6252'; x2.fillRect(0, 0, 512, 512); for (let i = 0; i < 9000; i++) { x2.fillStyle = `rgba(${Math.random() < .5 ? '40,34,26' : '150,138,116'},.25)`; x2.fillRect(Math.random() * 512, Math.random() * 512, 3, 2); }
const gt = new THREE.CanvasTexture(c); gt.wrapS = gt.wrapT = THREE.RepeatWrapping; gt.repeat.set(20, 20); gt.colorSpace = THREE.SRGBColorSpace;
const floor = new THREE.Mesh(gg, new THREE.MeshStandardMaterial({ map: gt, roughness: 1 })); floor.receiveShadow = true; scene.add(floor);
scene.add(new THREE.HemisphereLight(day ? 0xbcd0ff : 0x5a6f9c, day ? 0x8a7a60 : 0x2a241c, day ? 1.6 : .55));
const sun = new THREE.DirectionalLight(day ? 0xfff0d8 : 0xa8bee8, day ? 3.2 : .8); sun.position.set(-6, 9, 5); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, far: 30 }); sun.shadow.bias = -.0004; sun.shadow.normalBias = .02; scene.add(sun);
const fire = new THREE.PointLight(0xff9a4a, day ? 0 : 26, 0, 2); fire.position.set(.9, .55, 1.2); scene.add(fire);
const lights = { add(pos: THREE.Vector3, colour: number, watts: number, _f = 0, range = 20) { const l = new THREE.PointLight(colour, watts, range); scene.add(l); return { pos: l.position.copy(pos), set(v: number) { l.intensity = watts * v; }, remove() { l.removeFromParent(); } }; } };
const people = await createPeople({ renderer, quality: 'high', lights, base: '/' } as Ctx, { height } as unknown as Land); scene.add(people.group);
let t = 0, auto = !q.has('shot'); cam.position.set(0, 1.45, 4); cam.lookAt(0, 1, 0);
const step = (dt: number) => { t += dt; people.update(dt, t, cam); for (const e of extra) e.update(dt, t, cam); }, extra: { update(dt: number, t: number, c: THREE.Camera): void }[] = [];
Object.assign(window, { P: { THREE, scene, cam, people, fire, sun, extra, step, renderer, run(s: number, each?: (t: number) => void) { for (let i = 0; i < s * 60; i++) { each?.(i / 60); step(1 / 60); } }, draw() { cam.updateMatrixWorld(); renderer.render(scene, cam); return { calls: renderer.info.render.calls, tris: renderer.info.render.triangles }; }, view(a: number[], b: number[], fov = 50) { cam.fov = fov; cam.updateProjectionMatrix(); cam.position.set(a[0]!, a[1]!, a[2]!); cam.lookAt(b[0]!, b[1]!, b[2]!); } } });
if (q.get('ids')) q.get('ids')!.split(',').forEach((id, i) => people.add(id, [(i - 1) * 1.2, 0], Math.PI));
let last = performance.now(); (function loop() { requestAnimationFrame(loop); const n = performance.now(); if (auto) { step((n - last) / 1000); renderer.render(scene, cam); } last = n; })();
document.title = 'ready';
