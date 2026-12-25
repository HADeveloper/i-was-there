import layout from '../../content/world/judea.json';
import { early, only } from './fetch';
import type { Beat, Story } from '../story/types';
import type { Set as Shot, Staging } from './director';
import type { Needs } from './types';

// What each moment of a story needs, read from its staging. The game opens on the first moment's needs alone; the rest follows in the order the story gets to it.
const FILE: Record<string, string> = { staff: 'staff', child: 'child', lamb: 'held', loaf: 'close', chest: 'close' };
/** The file a thing comes in: `animal:camel` is camel.glb, `prop:waterskin` is props.glb. */
export const thingFile = (t: string) => { const [k, n] = t.split(':'); return k === 'animal' ? n : FILE[n] ?? 'props'; };
const EXTRAS = ['man_a', 'woman_a', 'man_b', 'woman_b', 'traveller_a', 'traveller_b'];

/** A shot on top of what came before it: whoever nobody mentions stays as they were. */
export function onto(past: Shot, s: Shot, home: string): Shot { if (s.place && s.place !== (past.place ?? home)) past = {}; const { tilt: _a, gaze: _b, gazeY: _c, zoom: _d, bare: _e, crouch: _f, pen: _g, ...kept } = past; return { ...kept, ...s, cast: { ...kept.cast, ...s.cast }, animals: { ...kept.animals, ...s.animals }, fires: { ...kept.fires, ...s.fires } }; }

type Places = Record<string, { pos: number[] }>;
/** Roughly where a mark is, before there is a world to ask. */
export function spot(p: unknown, place: string, T: Places): [number, number] | null {
  const A = layout.anchors as Record<string, { x: number; z: number; yaw: number }>, G = layout.gates as unknown as Record<string, number[]>; if (typeof p === 'string') return A[p] ? [A[p].x, A[p].z] : T[p] ? [T[p].pos[0], T[p].pos[2]] : p.startsWith('cap_') ? [A.capernaum.x, A.capernaum.z] : G[p] ? [G[p][0], G[p][1]] : null;
  const a = p as (string | number)[]; if (typeof a?.[0] === 'string') return spot(a[0], place, T); const q = A[place]; if (!q || !a) return spot(place, place, T); const y = q.yaw * Math.PI / 180, c = Math.cos(y), s = Math.sin(y); return [q.x + +a[0] * c + +a[1] * s, q.z - +a[0] * s + +a[1] * c];
}
export function wants(s: Shot, place: string, T: Places): Needs {
  const things = Object.values(s.animals || {}).filter(a => a).map(a => 'animal:' + a!.kind), people = Object.entries(s.cast || {}).filter(c => c[1]).map(c => c[1]!.as ?? c[0]); if (s.carry) { things.push('prop:' + s.carry); if (s.carry !== 'lamb') people.push('arms'); } if (s.child) things.push('prop:child'); if (s.pen) things.push('animal:sheep', 'animal:' + (s.pen.last || 'sheep')); if (s.babe) people.push('babe'); if (s.crowd) people.push(...EXTRAS); if (s.host) people.push('angel');
  return { time: s.time, old: !!s.war, things: [...new Set(things)], people: [...new Set(people)], at: [s.you?.at, s.goal, s.travel?.goal].filter(a => a).map(a => spot(a, s.place ?? place, T)).filter(a => !!a) as [number, number][] };
}
/** Where to pick a story up again: after a walk nobody knows where you stood, so it goes back to the start of that walk. */
export function foothold(S: Story, g: Staging, i: number) {
  const you = (b?: Beat) => !!(b?.to && g.shots[b.to]?.you); if (you(S.beats[i])) return i; let walk = -1; S.beats.slice(0, i).forEach((b, n) => { const s = b.to ? g.shots[b.to] : null; if (!s) return; if (s.you) walk = -1; else if ((s.goal || s.travel) && walk < 0) walk = n; }); return walk < 0 ? i : walk;
}
/** The moments of a story from a beat on, in order. The first is whole: everything standing there when it opens. */
export function moments(S: Story, g: Staging, T: Places, from = 0): Needs[] {
  const ids: string[] = [], eat = (bs?: Beat[]) => bs?.forEach(b => { for (const k of [b.to, b.shot]) if (k && g.shots[k] && ids.at(-1) !== k) ids.push(k); b.options?.forEach(o => eat(o.beats)); b.spots?.forEach(q => eat(q.beats)); });
  let past: Shot = {}, at = ''; for (const b of S.beats.slice(0, from)) if (b.to && g.shots[b.to] && ['shot', 'act', 'walk'].includes(b.t)) past = onto(past, g.shots[at = b.to], g.place); eat(S.beats.slice(from)); if (!at && ids.length) past = g.shots[ids.shift()!];
  let place = past.place ?? g.place; const first = wants(past, place, T), out = [first]; if (g.flock) first.things.push('animal:sheep'); for (const k of ids) { const s = g.shots[k]; place = s.place ?? place; out.push(wants(s, place, T)); } return out;
}

// Fetching ------------------------------------------------------------------------------------------------------
const base = './world/';
type TownFile = { v: string; places: Places; rooms: Record<string, number[]>; floors: { x: number; z: number; y: number }[]; parts: { p?: string; chunk: string; mat: string; box: number[][] }[]; cut?: { packs: Record<string, { v: string }>; far: { mat: string }[] } };
let town: Promise<TownFile> | null = null;
/** The town's list of parts, read once for everybody. */
export const townFile = (again = false): Promise<TownFile> => town = again || !town ? fetch(base + 'town/town.json', { cache: 'no-cache' }).then(r => r.json() as Promise<TownFile>).catch(e => { town = null; throw e; }) : town;
/** the packs of the town with anything of theirs within `r` metres */
/** Capernaum is a village of its own with its own list; nobody else fetches it. */
let cap: Promise<TownFile> | null = null;
export const capFile = (again = false): Promise<TownFile> => cap = again || !cap ? fetch(base + 'town/capernaum.json', { cache: 'no-cache' }).then(r => r.json() as Promise<TownFile>).catch(e => { cap = null; throw e; }) : cap;
export const atCap = (at: [number, number][]) => at.some(([x, z]) => Math.hypot(x + 440, z + 315) < 200);
export const round = (D: TownFile, [x, z]: [number, number], r = 70) => D.cut ? [...new Set(D.parts.filter(p => Math.hypot(Math.max(p.box[0][0] - x, 0, x - p.box[1][0]), Math.max(p.box[0][2] - z, 0, z - p.box[1][2])) < r).map(p => p.p!))] : [];
export const LAYERS = ['soil', 'grass', 'rock', 'gravel', 'grit', 'bark', 'drystone', 'dirt'];
export const SAME: Record<string, string> = { bronze: 'limestone', ashlar: 'limestone' };
export const FOLD: [number, number] = [215, 185];
/** Phones draw no house beyond 260 m, and by day no lamp shines: then the distant town is not seen at all from the first scene, and may follow. From Capernaum nobody sees it, and in Gideon's day it is not built. */
export const blind = (D: TownFile, n: Needs, low: boolean) => !!D.cut && (atCap(n.at) || n.old || low && n.time === 'day' && n.at.length > 0 && !n.at.some(a => round(D, a, 268).some(k => k === 'houses')));
/** Everything an opening moment needs, asked for at once instead of one stage after another. `calm`: while a menu is up. `keep`: a loader will take these soon; otherwise they only go to the browser's cache. */
let turn = 0;
export async function ahead(n: Needs, calm: boolean, keep: boolean, low: boolean) {
  if (!import.meta.env.PROD || 'packs' in window) return; const mine = ++turn; void import('./land'); void import('./town'); void import('./people'); void import('./things'); const L = base + 'land/', P = base + 'people/', G = base + 'things/', T = base + 'town/', list = townFile();
  const ground = ['land.json', 'height.bin.gz', 'splat.webp', 'tex/leaves.webp', ...LAYERS.flatMap(k => [`tex/${k}_c.webp`, `tex/${k}_n.webp`]), ...(n.at.some(([x, z]) => Math.hypot(x - FOLD[0], z - FOLD[1]) < 150) ? ['cave.bin'] : [])].map(f => L + f);
  const D = await list; if (mine !== turn) return; const near = [...new Set(n.at.flatMap(a => round(D, a)))], far = !blind(D, n, low), town = D.cut ? [...(far ? ['far'] : []), ...near].map(k => `${T}${k}.bin.gz?v=${D.cut!.packs[k].v}`) : [];
  if (D.cut) for (const m of new Set([...(far ? D.cut.far : []), ...D.parts.filter(p => near.includes(p.p!))].map(p => SAME[p.mat] || p.mat))) if (m !== 'glow' && m !== 'dark') town.push(`${T}${m}.webp`, `${T}${m}_n.webp`);
  if (atCap(n.at)) { const C = await capFile(); if (mine !== turn) return; town.push(`${T}capernaum.bin.gz?v=${C.v}`); for (const m of new Set(C.parts.map(p => SAME[p.mat] || p.mat))) if (m !== 'glow' && m !== 'dark') town.push(`${T}${m}.webp`, `${T}${m}_n.webp`); }
  const rest = [...town, P + 'index.json', G + 'hair.webp', G + 'curls.webp', ...n.things.map(t => `${G}${thingFile(t)}.glb`)], people = n.people.map(p => `${P}${p}.glb`); if (keep) only([...ground, ...rest, ...people]);
  for (const g of [ground, rest, people]) if (mine === turn) await Promise.all(g.map(u => early(u, calm, keep)));      // the ground first: it is built while the rest is on its way
}
/** People on their way: only fetched, so they cost no memory until they are on stage. */
export const people = (ids: string[]) => Promise.all(import.meta.env.PROD && !('packs' in window) ? ids.map(p => early(`${base}people/${p}.glb`, true, false)) : []);
