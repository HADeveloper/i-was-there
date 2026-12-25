import '@fontsource/gentium-book-plus/400.css'; import '@fontsource/gentium-book-plus/400-italic.css'; import '@fontsource/im-fell-double-pica/400.css'; import './ui.css';
import * as THREE from 'three';
import { Sound } from './audio';
import { Library, type LibraryBook } from './library';
import { small } from './lite';
import { Player, type Settings } from './story/player';
import { Stage } from './story/stage';
import type { Story } from './story/types';
import { Director, type Staging } from './world/director';
import { foothold, ahead, moments, townFile } from './world/ahead';
import { World } from './world/engine';
import type { Needs } from './world/types';
import { Hud } from './world/hud';
import { home, into, scene } from './frame';
import { canXR, enterXR, readXR } from './world/xr';

const ui = document.getElementById('ui')!, canvas = document.getElementById('view') as HTMLCanvasElement;
const KEY = 'iwasthere.1';
type Part = { id: string; title: string; ref: string; roleLine: string; ready: boolean };
type Shelf = LibraryBook & { ready: boolean; read?: string; parts?: Part[] };
type Save = { done: Record<string, boolean>; at: Record<string, number>; set: Settings; /** scenes of the library already told */ told: Record<string, boolean>; name?: string };
const save: Save = { done: {}, at: {}, told: {}, set: { subs: true, motion: !matchMedia('(prefers-reduced-motion:reduce)').matches, assist: false, vol: 1 } };
try { const s = JSON.parse(localStorage.getItem(KEY) || '{}'); Object.assign(save.done, s.done); Object.assign(save.at, s.at); Object.assign(save.set, s.set); Object.assign(save.told, s.told); save.name = s.name; } catch { /* private window */ }
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(save)); } catch { /* private window */ } };
const h = (html: string, cls = '') => { const d = document.createElement('div'); d.className = cls; d.innerHTML = html; return d; };
const esc = (s: string) => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]!));

const r = new THREE.WebGLRenderer({ canvas, antialias: !small, powerPreference: 'high-performance' });
r.debug.checkShaderErrors = !import.meta.env.PROD;   // asking each shader for its errors makes the picture wait for it
const most = small ? 1.25 : 1.5; r.setPixelRatio(Math.min(devicePixelRatio, most)); r.outputColorSpace = THREE.LinearSRGBColorSpace;
const snd = new Sound(), stage = new Stage(r); stage.onBolt = () => setTimeout(() => snd.sfx("thunder", .7), 500); stage.motion = save.set.motion ? 1 : .25; snd.volume = save.set.vol;
let lib: Library | null = null, player: Player | null = null, mode: 'title' | 'library' | 'story' | 'world' = 'title', books: Shelf[] = [], openBook = '';
// Stories staged in the open world; the rest still play as filmed scenes.
const stagings = import.meta.glob<{ default: Staging }>(['../content/world/*.json', '!../content/world/judea.json', '!../content/world/town-plots.json']), staged = (id: string) => stagings[`../content/world/${id}.json`];
let world: World | null = null, making: Promise<World> | null = null, director: Director | null = null, whud: Hud | null = null, told: (f: number) => void = () => {};
r.xr.enabled = true;
let aim: Needs = { things: [], people: [], at: [] };
/** Builds the world round an opening moment. Asked again for another chapter while it is being built, it turns to that one. */
function getWorld(first: Needs) { Object.assign(aim, first); return making ??= World.create(r, canvas, small ? 'low' : 'high', f => told(f), undefined, aim).then(w => { world = w; w.motion = save.set.motion ? 1 : .25; w.onStep = hard => snd.sfx('footstep', hard ? .5 : .32, .92 + Math.random() * .16); size(); return w; }); }
/** A chapter's words and staging, and what its opening moment needs. */
const chapters = new Map<string, Promise<{ S: Story; g?: { default: Staging } }>>(), chapter = (id: string) => { let p = chapters.get(id); if (!p) { chapters.set(id, p = Promise.all([fetch(`stories/${id}/story.json`).then(x => x.json()) as Promise<Story>, staged(id)?.()]).then(([S, g]) => ({ S, g }))); p.catch(() => chapters.delete(id)); } return p; };
const opening = async (id: string, from: number) => { const [{ S, g }, T] = await Promise.all([chapter(id), townFile()]); return moments(S, g!.default, T.places, from)[0]; };
/** While a menu is up, the next chapter's opening moment is fetched behind it. Not for those who asked to save data. */
function soon(id?: string) { if (!id || !staged(id) || (navigator as { connection?: { saveData?: boolean } }).connection?.saveData) return; chapter(id).then(({ S }) => opening(id, resumes(id, S))).then(n => ahead(n, true, !world, small)).catch(() => {}); }
const resumes = (id: string, S: Story) => { const at = save.at[id] ?? 0; return at > 4 && at < S.beats.length - 3 ? at : 0; };
/** A chapter's first scene: its people in place, lit and drawn, with the curtain down. It is set behind the chapter list or the card, so stepping inside only has to raise the curtain. */
type Act = { d: Director; w: World; raise: () => void; fin: Promise<boolean> };
let act: { id: string; at: number; gone: boolean; one: Act | null; set: Promise<Act> } | null = null;
function prepare(id: string, at: number): Promise<Act> {
  if (act?.id === id && act.at === at) return act.set; drop();
  const me = act = { id, at, gone: false, one: null as Act | null, set: null! as Promise<Act> }, still = () => { if (me.gone) throw new Error('another chapter'); };
  me.set = (async () => {
    const { S, g } = await chapter(id), need = await opening(id, at); still(); void ahead(need, false, true, small); if (world) void world.need(need); const w = await getWorld(need); still();
    behind = true; w.rehearse(); const box = document.createElement('div'); ui.prepend(box); whud = new Hud(box); const d = director = new Director(S, g!.default, w, snd, whud, save.set); let raise = () => {}; d.curtain = new Promise<void>(ok => { raise = ok; }); const there = new Promise<void>(ok => { d.ready = ok; });
    const one = me.one = { d, w, raise, fin: d.run(at, i => { save.at[id] = foothold(S, g!.default, i); keep(); }) }; one.fin.finally(() => box.remove()).catch(() => {}); await Promise.race([there, one.fin]); still(); return one;
  })(); me.set.catch(() => { if (act === me) act = null; }); return me.set;
}
function drop() { if (!act) return; act.gone = true; act.one?.d.stop(); act.one?.raise(); act = null; director = null; behind = false; }
const ready = () => books.filter(b => b.ready).sort((a, b) => +!!b.parts - +!!a.parts);   // the book of chapters first, then the others as they stand on the shelf
const nextUp = () => { const b = ready()[0], p = b?.parts?.filter(p => p.ready); return p ? (p.find(p => !save.done[p.id]) ?? p[0])?.id : b?.id; };
let sharp = 0, calm = 0, patience = 4, tried = false; const beats: number[] = [];
/** Trades sharpness for smoothness when a computer can't keep up, and gives it back when it can. A few hitches (a chapter loading) are not a slow computer, so it goes by the middle frame.
 * A phone starts soft and climbs while it stays smooth.
 * A 60 Hz screen never shows a frame in under 16.7 ms, so holding that pace for a while is the sign to try a sharper picture; each try that fails doubles the wait for the next. */
function pace(dt: number) {
  if (r.xr.isPresenting) return; beats.push(dt); if (beats.length < 45) return; const ms = beats.sort((a, b) => a - b)[22] * 1000; beats.length = 0;
  const top = Math.min(devicePixelRatio, small ? 1.6 : most), start = top; sharp ||= Math.min(top, small ? 1.25 : 1.5); let want = sharp;
  if (ms > 24 || tried && ms > 18) { want = Math.max(.6, sharp - .15); if (tried) patience = Math.min(64, patience * 2); calm = 0; }
  else if (ms < 15) want = Math.min(top, sharp + .1); else if (ms < 18 && sharp < start) { if (++calm >= patience) { want = Math.min(start, sharp + .15); calm = 0; } } else calm = 0;
  tried = want > sharp;
  if (want !== sharp) { sharp = want; r.setPixelRatio(sharp); r.setSize(innerWidth, innerHeight, false); }
}
const libState = { space: r.outputColorSpace as THREE.ColorSpace, tone: r.toneMapping as THREE.ToneMapping, exp: 1 };

const near = h('<h2></h2><p></p>', 'near'), hud = h('<button aria-label="Menu" class="m"><svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>', 'hud');
const cover = h(`<h1>I Was There</h1><p>A library of true stories, and a place for you in each one.</p><div class="load"><i></i></div>`, 'cover'); ui.append(near, hud, cover); hud.hidden = true;

function size() { r.setSize(innerWidth, innerHeight, false); stage.resize(innerWidth, innerHeight); world?.resize(innerWidth, innerHeight); lib?.resize(innerWidth, innerHeight); }
addEventListener('resize', size); size();
addEventListener('pointermove', e => { if (mode === 'story') stage.pointer(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); });
/** The first scene is being set behind the card; a card or the chapter list hides whatever is drawn. */ let behind = false, shut = false;
let last = performance.now();
r.setAnimationLoop(() => { const n = performance.now(), dt = Math.min(.05, (n - last) / 1000); last = n; if (menu) return; if ((mode === 'world' && director || behind) && world) { readXR(r, world, dt); world.update(dt); director?.update(dt); world.ctl.clear(); world.draw(); if (!behind) pace(dt); } else if (mode === 'story') stage.update(dt); else if (!shut) lib?.update(dt); });

function useLib() { r.outputColorSpace = libState.space; r.toneMapping = libState.tone; r.toneMappingExposure = libState.exp; r.setRenderTarget(null); r.autoClear = true; }
function useStage() { libState.space = r.outputColorSpace as THREE.ColorSpace; libState.tone = r.toneMapping; libState.exp = r.toneMappingExposure; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.shadowMap.autoUpdate = false; }

// A phone keeps only one place in memory at a time, and loads nothing big until it is asked to.
/** Notes what is being opened. If the page dies there, the next visit finds the note and takes the lighter way in. */
const fell = (at: string) => { try { at ? localStorage.setItem(KEY + '.open', at) : localStorage.removeItem(KEY + '.open'); } catch { /* private window */ } };
let plain = small && !!(() => { try { return localStorage.getItem(KEY + '.open'); } catch { return ''; } })();   // it died last time: offer the chapters first
const ways = () => { const a = [['walk', 'Enter the library'], ['list', 'Choose a story']]; return (plain ? a.reverse() : a).map(([k, t], i) => `<button class="btn${i ? ' plain' : ''} ${k}">${t}</button>`).join(''); };
function shelve() {
  lib = new Library(r, books, { reducedMotion: !save.set.motion });
  lib.onNear = b => { near.classList.toggle('on', !!b); if (b) { if (tipped) hush(); near.querySelector('h2')!.textContent = b.title; near.querySelector('p')!.textContent = `${b.ref}. ${(b as Shelf).ready ? (small ? 'Tap the book to step inside.' : 'Press E or click the book to step inside.') : 'This story is still being written.'}`; } };
  lib.onPick = b => { if ((b as Shelf).ready || new URLSearchParams(location.search).has('all')) pick(b as Shelf); else toLibrary(b.id); }; looks(); return lib;
}
/** Builds the library behind a loading bar. */
async function wake() {
  const c = h('<p>Lighting the lamps</p><div class="load"><i></i></div>', 'cover'); ui.append(c); fell('library'); hud.hidden = true;
  books.forEach(b => b.done = !!save.done[b.id]); await shelve().load(f => { (c.querySelector('i') as HTMLElement).style.width = f * 100 + '%'; }); setTimeout(() => fell(''), 5000); step(c);
}
function shed() { if (!lib) return; lib.dispose(); lib = null; r.renderLists.dispose(); }
/** The way in without the library: a title, and the chapters. */
function front() {
  mode = 'title'; hud.hidden = true; near.classList.remove('on'); snd.music('library'); const c = h('<h1>I Was There</h1><p>A library of true stories, and a place for you in each one.</p>' + ways(), 'cover front'); ui.append(c);
  (c.querySelector('.list') as HTMLElement).onclick = async () => { await snd.unlock(); step(c); choose(); }; (c.querySelector('.walk') as HTMLElement).onclick = async () => { await snd.unlock(); step(c); plain = false; toLibrary(); };
}

/** A scene with the people of the library. `once`: told a single time. */
async function tell(id: string, once = false) { if (once && save.told[id]) return; if (await scene(id, ui, snd, save.set, { name: save.name ?? '', keep: n => { save.name = n; keep(); } })) { save.told[id] = true; keep(); } }
/** Said once, on the first visit: how to walk. Gone as soon as you stand at a book. */
let tipped = false; const tip = h(`<span>Walk to a book to open its story</span><small>${small ? 'Left thumb walks, right thumb looks' : 'W A S D to walk, drag to look, or click where you want to go'}</small>`, 'ask'), hush = () => { tip.classList.remove('on'); setTimeout(() => tip.remove(), 600); };
async function toLibrary(from?: string) {
  mode = 'library'; behind = shut = false; if (r.xr.isPresenting) await r.xr.getSession()?.end(); const hello = plain && !lib?.ready ? null : tell('welcome', true); if (!lib?.ready) { if (plain) return front(); await wake(); } await hello; useLib(); r.setPixelRatio(Math.min(devicePixelRatio, most)); size(); lib!.enter(from); hud.hidden = false; snd.ambience(['library']); snd.music('library'); canvas.focus(); if (!tipped) { tipped = true; ui.append(tip); setTimeout(() => tip.classList.add('on'), 1500); setTimeout(hush, 11000); }
}
const step = (e: HTMLElement) => { e.classList.add('gone'); setTimeout(() => e.remove(), 1000); };
/** The stories as a plain list, for those who don't walk to them. */
async function choose() {
  const all = ready(); if (all.length < 2) return pick(all[0]); hud.hidden = true;
  const list = h(`<div class="card"><h2>Choose a story</h2><ol class="parts${all.length > 4 ? " many" : ""}">${all.map((b, i) => `<li><button data-i="${i}"><b>${esc(b.title)}</b><span>${esc(b.ref)}${save.done[b.id] ? ', finished' : b.parts ? `, ${b.parts.filter(p => p.ready).length} chapters` : ''}</span></button></li>`).join('')}</ol><div class="row" style="justify-content:center"><button class="btn plain back">Back</button></div></div>`, 'cover'); ui.append(list); const bs = [...list.querySelectorAll<HTMLButtonElement>('.parts button')]; bs[0].focus();
  const i = await new Promise<number>(ok => { bs.forEach((x, i) => x.onclick = () => ok(i)); (list.querySelector('.back') as HTMLElement).onclick = () => ok(-1); }); step(list); if (i < 0) return front(); return pick(all[i]);
}
/** Takes a book off its stand: one story, or a book of chapters played one after another. */
async function pick(b: Shelf) {
  near.classList.remove('on'); lib?.leave(); snd.music('none'); hud.hidden = true; openBook = b.id;
  const parts = b.parts?.filter(p => p.ready); if (!parts) {
    // What sends you in is told while the place itself is being set out behind it.
    if (!((save.at[b.id] ?? 0) > 4)) { await snd.unlock(); if (small) shed(); shut = true; if (staged(b.id)) prepare(b.id, 0).catch(() => {}); await tell(b.id + '.before'); snd.music('none'); snd.ambience([]); }
    const S = await play(b.id); if (S) await finish(b, [S]); return;
  }
  const next = Math.max(0, parts.findIndex(p => !save.done[p.id])), begun = parts.some(p => save.done[p.id] || save.at[p.id]);
  if (!begun) { await snd.unlock(); if (small) shed(); shut = true; if (staged(parts[0].id)) prepare(parts[0].id, 0).catch(() => {}); await tell(b.id + '.before'); snd.music('none'); snd.ambience([]); }
  const list = h(`<div class="card"><h2>${esc(b.title)}</h2><p>${esc(b.roleLine)}</p><ol class="parts">${parts.map((p, i) => `<li><button data-i="${i}"><b>${esc(p.title)}</b><span>${esc(p.ref)}${save.done[p.id] ? ', finished' : ''}</span></button></li>`).join('')}</ol><div class="row" style="justify-content:center"><button class="btn plain back">Back to the library</button></div></div>`, 'cover'); ui.append(list);
  const bs = [...list.querySelectorAll<HTMLButtonElement>('.parts button')]; bs[begun ? next : 0].focus();
  // While the list is read, the likeliest chapter's world is built behind it.
  shut = true; if (small) shed(); const up = parts[begun ? next : 0].id; if (staged(up)) chapter(up).then(({ S }) => { if (shut && !act) return prepare(up, resumes(up, S)); }).catch(() => {});
  const from = await new Promise<number>(ok => { bs.forEach((x, i) => x.onclick = () => ok(i)); (list.querySelector('.back') as HTMLElement).onclick = () => ok(-1); });
  await snd.unlock(); step(list); if (from < 0) { drop(); await toLibrary(b.id); return; }
  const seen: Story[] = []; for (let i = from; i < parts.length; i++) { const S = await play(parts[i].id, undefined, parts.length > 1 ? `Chapter ${i + 1} of ${parts.length}` : '', parts[i + 1]?.id); if (!S) return; seen.push(S); }
  await finish(b, seen);
}
/** Plays one story or chapter. Resolves with it when finished, or null when the player leaves. */
async function play(id: string, fromBeat?: number, nth = '', next?: string): Promise<Story | null> {
  const inWorld = staged(id), { S } = await chapter(id); if (small && inWorld !== undefined) { shed(); fell('world'); } if (!inWorld) { useStage(); mode = 'story'; stage.reset(); stage.base = `stories/${id}`; stage.shots = S.shots; }
  const saved = fromBeat ?? save.at[id] ?? 0, resume = saved > 4 && saved < S.beats.length - 3 && fromBeat === undefined;
  const card = h(`<div class="card">${nth ? `<p>${nth}</p>` : ''}<h2>${esc(S.title)}</h2><p>${esc(S.place)}, ${esc(S.era)}</p><p class="who">${esc(S.role.line)}</p><div class="row" style="justify-content:center">${resume ? '<button class="btn go">Go on from where you were</button><button class="btn plain re">Start again</button>' : '<button class="btn go">Put your hand on the page</button>'}</div></div>`, 'cover'); ui.append(card); hud.hidden = true;
  if (!inWorld) stage.tex(S.beats.find(b => b.t === 'shot')!.to!).catch(() => {});
  const at = resume || fromBeat !== undefined ? saved : 0, row = card.querySelector('.row') as HTMLElement; if (inWorld !== undefined) { shut = true; row.style.display = 'none'; const bar = h('<i></i>', 'load'); row.before(bar); told = f => { (bar.firstChild as HTMLElement).style.width = f * 100 + '%'; }; await prepare(id, at); bar.remove(); row.style.display = 'flex'; }
  const start = await new Promise<number>(ok => { const go = card.querySelector('.go') as HTMLButtonElement; go.onclick = () => ok(resume ? saved : 0); const re = card.querySelector('.re') as HTMLButtonElement | null; if (re) re.onclick = () => ok(0); go.focus(); if (fromBeat !== undefined) ok(fromBeat); });
  if (inWorld !== undefined) {
    await snd.unlock(); const one = act?.id === id && act.at === start ? act.one! : await prepare(id, start), w = one.w; act = null; behind = false; mode = 'world'; w.enter(); looks(); setTimeout(() => fell(''), 8000); if (!small) w.ctl.lock(); if (fromBeat === undefined) await into(ui, snd, save.set.motion); step(card); hud.hidden = false; ui.append(hud); one.d.whole = () => soon(next); one.raise();
    const fin = await one.fin; one.d.stop(); director = null; w.leave(); if (!fin) return null; save.done[id] = true; save.at[id] = 0; keep(); return S;
  }
  await snd.unlock(); step(card); hud.hidden = false; player = new Player(S, stage, snd, save.set, ui); ui.append(hud);
  const fin = await player.run(start, i => { save.at[id] = i; keep(); }); player.stop(); player = null; if (!fin) return null;
  save.done[id] = true; save.at[id] = 0; keep(); stage.veilTo(1, .5); return S;
}
async function finish(b: Shelf, seen: Story[]) {
  if (!b.parts || (b.parts.every(p => save.done[p.id]))) { save.done[b.id] = true; keep(); lib?.setDone(b.id); }
  const whole = !b.parts || b.parts.every(p => save.done[p.id]); if (whole) await tell(b.id + '.after');
  await ending(seen, b.read ?? seen[0].read); const n = books.filter(x => save.done[x.id]).length; if (whole) { if (n >= books.length) await tell('book.10', true); else if (n >= 5) await tell('book.5', true); else await tell('book.1', true); } snd.hush(); await toLibrary(b.id);
}
function ending(all: Story[], read: string) {
  hud.hidden = true; const li = (k: 'scripture' | 'imagined') => all.map(S => (all.length > 1 ? `<h4>${esc(S.title)}</h4>` : '') + `<ul>${S.end[k].map(x => `<li>${esc(x)}</li>`).join('')}</ul>`).join('');
  const s = h(`<div><h2>You were there</h2><div class="two"><section><h3>What Scripture says</h3>${li('scripture')}</section><section><h3>What we imagined</h3>${li('imagined')}</section></div><p class="q">${esc(all[all.length - 1].end.ask)}</p><p>Read it for yourself: ${esc(read)}. Quoted words are from the King James Version.</p><div class="row"><button class="btn">Back to the library</button></div></div>`, 'sheet panel'); ui.append(s); requestAnimationFrame(() => s.classList.add('on'));
  return new Promise<void>(ok => { const b = s.querySelector('button')!; b.focus({ preventScroll: true }); b.onclick = () => { s.classList.remove('on'); setTimeout(() => s.remove(), 500); hud.hidden = false; ok(); }; });
}
const looks = () => { const k = save.set.look ?? 1; if (world) world.ctl.scale = k; if (lib?.input) lib.input.thumbs.scale = k; };
let menu: HTMLElement | null = null;
function openMenu() {
  if (home.on) return home.skip(); if (menu || mode === 'title') return; const playing = mode === 'story' || mode === 'world'; player?.pause(true); if (mode === 'world') { world!.ctl.stop(); snd.ctx.suspend(); } const s = save.set, box = (k: 'subs' | 'motion' | 'assist', t: string) => `<label>${t}<input type="checkbox" data-k="${k}" ${s[k] ? 'checked' : ''}></label>`;
  menu = h(`<div><h2>${playing ? 'Paused' : 'The library'}</h2><label>Volume<input type="range" min="0" max="1" step=".05" value="${s.vol}"></label><label>Look speed<input type="range" class="look" min=".4" max="2" step=".1" value="${s.look ?? 1}"></label>${box('subs', 'Subtitles')}${box('motion', 'Camera movement')}${box('assist', 'Easier actions, and show what to look for at once')}<div class="row"><button class="btn back">Go on</button>${mode === 'world' && canXR.yes ? '<button class="btn plain vr">Put on a headset</button>' : ''}${playing ? '<button class="btn plain out">Leave the story</button>' : ''}</div></div>`, 'sheet menu panel'); ui.append(menu); const m = menu; requestAnimationFrame(() => m.classList.add('on'));
  m.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach(i => i.onchange = () => { save.set[i.dataset.k as 'subs'] = i.checked; stage.motion = save.set.motion ? 1 : .25; if (world) world.motion = stage.motion; if (whud) whud.subs = save.set.subs; keep(); });
  (m.querySelector('input[type=range]') as HTMLInputElement).oninput = e => { snd.volume = save.set.vol = +(e.target as HTMLInputElement).value; keep(); };
  (m.querySelector('.look') as HTMLInputElement).oninput = e => { save.set.look = +(e.target as HTMLInputElement).value; looks(); keep(); };
  const vr = m.querySelector('.vr') as HTMLElement | null; if (vr) vr.onclick = async () => { await enterXR(r).catch(console.warn); closeMenu(); };
  (m.querySelector('.back') as HTMLElement).onclick = () => { closeMenu(); if (mode === 'world' && !small) world!.ctl.lock(); }; const o = m.querySelector('.out') as HTMLElement | null; if (o) o.onclick = () => { closeMenu(); player?.stop(); director?.stop(); snd.hush(); toLibrary(openBook); }; (m.querySelector('.back') as HTMLElement).focus();
}
function closeMenu() { menu?.remove(); menu = null; player?.pause(false); if (mode === 'world') { world!.ctl.start(); snd.ctx.resume(); } last = performance.now(); }
hud.querySelector('button')!.onclick = () => (menu ? closeMenu() : openMenu());
addEventListener('keydown', e => { if (e.code === 'Escape' || (e.code === 'KeyP' && !e.repeat)) { menu ? closeMenu() : openMenu(); } });

// Escape gives the mouse back; that is also how you pause.
document.addEventListener('pointerlockchange', () => { if (mode === 'world' && !document.pointerLockElement && director && !whud?.choosing && !menu && !document.hidden) openMenu(); });

(async () => {
  const bar = cover.querySelector('i')!; books = (await (await fetch('stories/index.json')).json()).map((b: Shelf) => ({ ...b, done: !!save.done[b.id] }));
  const q = new URLSearchParams(location.search), direct = q.get('story');
  if (!small) { const l = shelve(); if (!direct) await l.load(f => { bar.style.width = f * 100 + '%'; }); else l.load(() => {}).catch(() => {}); }
  cover.querySelector('.load')!.remove(); if (small) cover.classList.add('front'); const go = h(`${small && !direct ? ways() : `<button class="btn">${direct && small ? 'Step inside' : 'Enter the library'}</button>`}<small>Best with headphones</small>`); cover.append(go);
  (window as unknown as Record<string, unknown>).__game = { get world() { return world; }, get director() { return director; }, stage, snd, save, pick, get player() { return player; }, get mode() { return mode; } };
  const enter = async () => { await snd.unlock(); cover.classList.add('gone'); if (!direct) return plain ? choose() : toLibrary();
    const book = books.find(b => b.id === direct); if (book?.parts) return pick(book);
    const home = book ?? books.find(b => b.parts?.some(p => p.id === direct)); near.classList.remove('on'); lib?.leave(); openBook = home?.id ?? direct;
    const S = await play(direct, q.has('beat') ? +q.get('beat')! : undefined); if (S) { await ending([S], S.read); snd.hush(); await toLibrary(openBook); } };
  go.querySelector('button')!.onclick = enter; go.querySelector('button')!.focus(); for (const k of ['walk', 'list']) { const w = go.querySelector('.' + k) as HTMLElement | null; if (w) w.onclick = () => { plain = k === 'list'; enter(); }; } if (!direct && lib) { useLib(); mode = 'library'; (lib as Library).enter(); (lib as Library).leave(); cover.classList.add('see'); } if (!direct) soon(nextUp()); if (q.has('auto')) enter();
})().catch(e => { console.error(e); cover.querySelector('p')!.textContent = 'The library didn’t load. Check your connection and reload the page.'; });
