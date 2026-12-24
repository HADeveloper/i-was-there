import * as THREE from 'three';
import { Library, type LibraryBook } from './index';
// fake books: the real ones come from the main app
const B: [string, string, string, string, string][] = [
  ['jericho', 'The House on the Wall', 'Joshua 2, 6', 'You are Tirzah, Rahab’s younger sister. Your house is built into the wall of Jericho.', 'Two strangers at the door, and the king’s men behind them.'],
  ['gideon', 'Torches in the Dark', 'Judges 7', 'You are Purah, Gideon’s servant. Three hundred men, and you have counted the other side’s fires.', 'A jar, a torch, a horn, and a valley full of tents.'],
  ['elah', 'The Keeper of the Supplies', '1 Samuel 17', 'You are the keeper of the supplies. A boy has just left his bread and cheese with you.', 'The boy put down his baggage and ran to the battle line.'],
  ['carmel', 'Seven Times', '1 Kings 18', 'You are Elijah’s servant. It has not rained for three years.', 'Twelve jars of water, one fire, and a cloud the size of a hand.'],
  ['jonah', 'The Hold of the Ship', 'Jonah 1', 'You are Dakar, a sailor on the ship to Tarshish. There is a man asleep below.', 'The storm wants one man, and he is asleep in the hold.'],
  ['esther', 'The Messenger', 'Esther 4 to 7', 'You are Hathach, the queen’s attendant. You carry words that could kill her.', 'Every word between them passes through you.'],
  ['hills', 'The Hill Country', 'Luke 1', 'You are a servant in the house of Zacharias. The door is always the first thing you hear.', 'A cousin at the door, and a house that had gone quiet.'],
  ['road', 'No Room', 'Luke 2', 'You keep the door at a crowded house in Bethlehem.', 'Every floor in the house is full, and somebody is knocking.'],
  ['shepherd', 'Keeping Watch by Night', 'Luke 2', 'You are Asa, the youngest shepherd on the hill. It is your first winter on the night watch.', 'The youngest shepherd on the hill, on the night the sky opened.'],
  ['star', 'The Star', 'Matthew 2', 'You lead the camels. The men you work for are following a light.', 'A long road, and one light that will not stay still.'],
  ['roof', 'Through the Roof', 'Mark 2', 'You are one of the four who carried him. The door is blocked, but there is a stair.', 'Four friends, one mat, and somebody else’s roof.'],
  ['loaves', 'Five Loaves', 'John 6', 'You are the boy with the lunch: five barley loaves and two small fish.', 'Everybody is hungry, and you are the one with the basket.'],
  ['joanna', 'The First Day of the Week', 'Luke 23 to 24', 'You are Joanna. You bought the spices before the Sabbath, and you have not slept.', 'The stone was heavy. That was all you talked about on the way.'],
];
const q = new URLSearchParams(location.search), doneN = +(q.get('done') ?? 0), books: LibraryBook[] = B.map(([id, title, ref, roleLine, blurb], i) => ({ id, order: i + 1, title, ref, roleLine, blurb, cover: `/stories/${id}/cover.jpg`, done: i < doneN, ready: !q.has('ready') || q.get('ready')!.split(',').includes(id) }));
const canvas = document.querySelector('canvas')!, r = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: q.has('shot') }); r.setPixelRatio(q.has('dpr') ? +q.get('dpr')! : Math.min(devicePixelRatio, 1.5));
if (q.has('real')) books.splice(0, 99, ...await (await fetch('/stories/index.json')).json());
const lib = new Library(r, books, { reducedMotion: q.has('calm') }), hud = document.querySelector('#hud') as HTMLElement, log: string[] = [];
const size = () => { r.setSize(innerWidth, innerHeight, false); lib.resize(innerWidth, innerHeight); }; addEventListener('resize', size);
lib.onNear = b => { log.push('near ' + (b?.id ?? '-')); hud.textContent = b ? `${b.title}. ${b.ref}. Press E or click the book.` : ''; };
lib.onPick = b => { log.push('pick ' + b.id); lib.leave(); setTimeout(() => lib.enter(b.id), 1200); };
let last = performance.now(), manual = false, cpu = 0; const loop = (n: number) => { requestAnimationFrame(loop); if (manual || !lib.ready) { last = n; return; } const a = performance.now(); lib.update((n - last) / 1000); cpu = cpu * .95 + (performance.now() - a) * .05; last = n; };
size(); hud.textContent = 'Loading'; const t0 = performance.now(); await lib.load(f => { hud.textContent = `Loading ${Math.round(f * 100)}%`; }); hud.textContent = ''; const loadMs = performance.now() - t0; lib.enter(q.get('from') ?? undefined); requestAnimationFrame(loop);
const v = (a: number[]) => new THREE.Vector3(...a);
const dbg = {
  lib, log, THREE, loadMs, ready: true, r,
  /** stop the clock; step(seconds) then moves it by hand */
  manual(on = true) { manual = on; lib.adapt = !on; }, step(s = .016, n = 1) { for (let i = 0; i < n; i++) lib.update(s / n); },
  teleport(id: string, open = true) { lib.enter(id); (lib as unknown as { lean: null }).lean = null; lib.post.picA = 0; lib.post.veil = 0; const s = lib.near!; if (!open) { s.close(); s.o = 0; s.pose(0); } },
  open(id: string, t = 1) { const s = lib.stories.find(k => k.book.id === id)!; s.open(0); s.want = s.o = t; s.pose(t); return s; },
  cam(p: number[] | null, look?: number[]) { if (!p) { lib.free = null; return; } const c = new THREE.PerspectiveCamera(); c.position.copy(v(p)); c.up.set(0, 1, 0); c.lookAt(v(look!)); lib.free = { p: c.position.clone(), q: c.quaternion.clone() }; },
  /** GPU+CPU cost of a frame: draws n frames and waits for the GPU */
  bench(n = 60) { const gl = r.getContext() as WebGL2RenderingContext, px = new Uint8Array(4), w = manual; manual = true; lib.update(.016); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); const a = performance.now(); for (let i = 0; i < n; i++) lib.update(.016); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); const ms = (performance.now() - a) / n; manual = w; return { ms, scale: lib.post.scale, rt: [lib.post.rt.width, lib.post.rt.height], cpu, calls: r.info.render.calls, tris: r.info.render.triangles }; },
};
declare global { interface Window { __lib: typeof dbg } } window.__lib = dbg;
