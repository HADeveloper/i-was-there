import '@fontsource/gentium-book-plus/400.css'; import '@fontsource/gentium-book-plus/400-italic.css'; import '@fontsource/im-fell-double-pica/400.css'; import './ui.css';
import * as THREE from 'three';
import { Sound } from './audio';
import { Library, type LibraryBook } from './library';
import { Player, type Settings } from './story/player';
import { Stage } from './story/stage';
import type { Story } from './story/types';

const ui = document.getElementById('ui')!, canvas = document.getElementById('view') as HTMLCanvasElement;
const KEY = 'iwasthere.1';
type Save = { done: Record<string, boolean>; at: Record<string, number>; set: Settings };
const save: Save = { done: {}, at: {}, set: { subs: true, motion: !matchMedia('(prefers-reduced-motion:reduce)').matches, assist: false, vol: 1 } };
try { const s = JSON.parse(localStorage.getItem(KEY) || '{}'); Object.assign(save.done, s.done); Object.assign(save.at, s.at); Object.assign(save.set, s.set); } catch { /* private window */ }
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(save)); } catch { /* private window */ } };
const h = (html: string, cls = '') => { const d = document.createElement('div'); d.className = cls; d.innerHTML = html; return d; };
const esc = (s: string) => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]!));

const r = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
r.setPixelRatio(Math.min(devicePixelRatio, 1.5)); r.outputColorSpace = THREE.LinearSRGBColorSpace;
const snd = new Sound(), stage = new Stage(r); stage.onBolt = () => setTimeout(() => snd.sfx("thunder", .7), 500); stage.motion = save.set.motion ? 1 : .25; snd.volume = save.set.vol;
let lib: Library | null = null, player: Player | null = null, mode: 'title' | 'library' | 'story' = 'title', books: (LibraryBook & { ready: boolean })[] = [];
const libState = { space: r.outputColorSpace as THREE.ColorSpace, tone: r.toneMapping as THREE.ToneMapping, exp: 1 };

const near = h('<h2></h2><p></p>', 'near'), hud = h('<button aria-label="Menu" class="m"><svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>', 'hud');
const cover = h(`<h1>I Was There</h1><p>A library of true stories, and a place for you in each one.</p><div class="load"><i></i></div>`, 'cover'); ui.append(near, hud, cover); hud.hidden = true;

function size() { r.setSize(innerWidth, innerHeight, false); stage.resize(innerWidth, innerHeight); lib?.resize(innerWidth, innerHeight); }
addEventListener('resize', size); size();
addEventListener('pointermove', e => { if (mode === 'story') stage.pointer(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); });
let last = performance.now();
r.setAnimationLoop(() => { const n = performance.now(), dt = Math.min(.05, (n - last) / 1000); last = n; if (menu) return; if (mode === 'story') stage.update(dt); else lib?.update(dt); });

function useLib() { r.outputColorSpace = libState.space; r.toneMapping = libState.tone; r.toneMappingExposure = libState.exp; r.setRenderTarget(null); r.autoClear = true; }
function useStage() { libState.space = r.outputColorSpace as THREE.ColorSpace; libState.tone = r.toneMapping; libState.exp = r.toneMappingExposure; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.shadowMap.autoUpdate = false; }

async function toLibrary(from?: string) {
  mode = 'library'; useLib(); lib!.enter(from); hud.hidden = false; snd.ambience(['library']); snd.music('library'); canvas.focus();
}
async function openStory(id: string, fromBeat?: number) {
  near.classList.remove('on'); lib!.leave(); snd.music('none'); const S: Story = await (await fetch(`stories/${id}/story.json`)).json();
  useStage(); mode = 'story'; stage.reset(); stage.base = `stories/${id}`; stage.shots = S.shots;
  const saved = fromBeat ?? save.at[id] ?? 0, resume = saved > 4 && saved < S.beats.length - 3 && fromBeat === undefined;
  const card = h(`<div class="card"><h2>${esc(S.title)}</h2><p>${esc(S.place)}, ${esc(S.era)}</p><p class="who">${esc(S.role.line)}</p><div class="row" style="justify-content:center">${resume ? '<button class="btn go">Go on from where you were</button><button class="btn plain re">Start again</button>' : '<button class="btn go">Step inside</button>'}</div></div>`, 'cover'); ui.append(card); hud.hidden = true;
  const first = S.beats.find(b => b.t === 'shot')!; stage.tex(first.to!).catch(() => {});
  const start = await new Promise<number>(ok => { const go = card.querySelector('.go') as HTMLButtonElement; go.onclick = () => ok(saved); const re = card.querySelector('.re') as HTMLButtonElement | null; if (re) re.onclick = () => ok(0); go.focus(); if (fromBeat !== undefined) ok(fromBeat); });
  await snd.unlock(); card.classList.add('gone'); setTimeout(() => card.remove(), 1000); hud.hidden = false;
  player = new Player(S, stage, snd, save.set, ui); ui.append(hud);
  const fin = await player.run(start, i => { save.at[id] = i; keep(); }); player.stop(); player = null; if (!fin) return;
  save.done[id] = true; save.at[id] = 0; keep(); lib!.setDone(id); stage.veilTo(1, .5); await ending(S); snd.hush(); await toLibrary(id);
}
function ending(S: Story) {
  hud.hidden = true; const li = (a: string[]) => a.map(x => `<li>${esc(x)}</li>`).join('');
  const s = h(`<div><h2>You were there</h2><div class="two"><section><h3>What Scripture says</h3><ul>${li(S.end.scripture)}</ul></section><section><h3>What we imagined</h3><ul>${li(S.end.imagined)}</ul></section></div><p class="q">${esc(S.end.ask)}</p><p>Read it for yourself: ${esc(S.read)}. Quoted words are from the Berean Standard Bible.</p><div class="row"><button class="btn">Back to the library</button></div></div>`, 'sheet panel'); ui.append(s); requestAnimationFrame(() => s.classList.add('on'));
  return new Promise<void>(ok => { const b = s.querySelector('button')!; b.focus({ preventScroll: true }); b.onclick = () => { s.classList.remove('on'); setTimeout(() => s.remove(), 500); hud.hidden = false; ok(); }; });
}
let menu: HTMLElement | null = null;
function openMenu() {
  if (menu || mode === 'title') return; player?.pause(true); const s = save.set, box = (k: 'subs' | 'motion' | 'assist', t: string) => `<label>${t}<input type="checkbox" data-k="${k}" ${s[k] ? 'checked' : ''}></label>`;
  menu = h(`<div><h2>${mode === 'story' ? 'Paused' : 'The library'}</h2><label>Volume<input type="range" min="0" max="1" step=".05" value="${s.vol}"></label>${box('subs', 'Subtitles')}${box('motion', 'Camera movement')}${box('assist', 'Easier actions, and show what to look for at once')}<div class="row"><button class="btn back">Go on</button>${mode === 'story' ? '<button class="btn plain out">Leave the story</button>' : ''}</div></div>`, 'sheet menu panel'); ui.append(menu); const m = menu; requestAnimationFrame(() => m.classList.add('on'));
  m.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach(i => i.onchange = () => { save.set[i.dataset.k as 'subs'] = i.checked; stage.motion = save.set.motion ? 1 : .25; keep(); });
  (m.querySelector('input[type=range]') as HTMLInputElement).oninput = e => { snd.volume = save.set.vol = +(e.target as HTMLInputElement).value; keep(); };
  (m.querySelector('.back') as HTMLElement).onclick = closeMenu; const o = m.querySelector('.out') as HTMLElement | null; if (o) o.onclick = () => { closeMenu(); const id = stage.base.split('/')[1]; player?.stop(); snd.hush(); toLibrary(id); }; (m.querySelector('.back') as HTMLElement).focus();
}
function closeMenu() { menu?.remove(); menu = null; player?.pause(false); last = performance.now(); }
hud.querySelector('button')!.onclick = () => (menu ? closeMenu() : openMenu());
addEventListener('keydown', e => { if (e.code === 'Escape') { menu ? closeMenu() : openMenu(); } });

(async () => {
  const bar = cover.querySelector('i')!; books = (await (await fetch('stories/index.json')).json()).map((b: LibraryBook) => ({ ...b, done: !!save.done[b.id] }));
  lib = new Library(r, books, { reducedMotion: !save.set.motion });
  const q = new URLSearchParams(location.search), direct = q.get('story');
  if (!direct) await lib.load(f => { bar.style.width = f * 100 + '%'; }); else lib.load(() => {}).catch(() => {});
  lib.onNear = b => { near.classList.toggle('on', !!b); if (b) { near.querySelector('h2')!.textContent = b.title; near.querySelector('p')!.textContent = `${b.ref}. ${(b as typeof books[0]).ready ? (matchMedia('(pointer:coarse)').matches ? 'Tap the book to step inside.' : 'Press E or click the book to step inside.') : 'This story is still being written.'}`; } };
  lib.onPick = b => { if ((b as typeof books[0]).ready || q.has('all')) openStory(b.id); else toLibrary(b.id); };
  cover.querySelector('.load')!.remove(); const go = h('<button class="btn">Enter the library</button><small>Best with headphones</small>'); cover.append(go);
  (window as unknown as Record<string, unknown>).__game = { stage, snd, save, openStory, get player() { return player; }, get mode() { return mode; } };
  const enter = async () => { await snd.unlock(); cover.classList.add('gone'); if (direct) return openStory(direct, q.has('beat') ? +q.get('beat')! : undefined); toLibrary(); };
  go.querySelector('button')!.onclick = enter; go.querySelector('button')!.focus(); if (!direct) { useLib(); mode = 'library'; lib.enter(); lib.leave(); cover.classList.add('see'); mode = 'library'; } if (q.has('auto')) enter();
})().catch(e => { console.error(e); cover.querySelector('p')!.textContent = 'The library didn’t load. Check your connection and reload the page.'; });
