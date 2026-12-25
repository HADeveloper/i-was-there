import { TextureLoader, type Texture } from 'three';
import type { GLTF, GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { lite } from '../lite';

// Files asked for before anyone can use them wait here, still packed, for the one loader that will; so nothing is fetched twice, whatever the browser keeps.
const held = new Map<string, Promise<ArrayBuffer>>(), stop = new Map<string, AbortController>(), asked = new Set<string>();
const get = async (u: string, calm = false, signal?: AbortSignal) => { const r = await fetch(u, { priority: calm ? 'low' : 'auto', signal }); if (!r.ok) throw new Error('missing ' + u); return r.arrayBuffer(); };
/** Asks for a file now, once. `keep` holds it for its loader; without it the browser's own cache does, and no memory is used. */
export function early(url: string, calm: boolean, keep: boolean): Promise<unknown> {
  const u = lite(url); if (asked.has(u)) return held.get(u)?.catch(() => {}) ?? Promise.resolve(); asked.add(u);
  const c = new AbortController(), p = get(u, calm, c.signal); if (keep) { held.set(u, p); stop.set(u, c); } return p.then(() => {}, () => { asked.delete(u); if (held.get(u) === p) held.delete(u); });
}
/** The file, handed over if it is here or on its way, fetched if not. */
export function take(url: string): Promise<ArrayBuffer> { const u = lite(url), p = held.get(u); asked.add(u); if (!p) return get(u); held.delete(u); stop.delete(u); return p.catch(() => get(u)); }
/** Models go out zipped from the built game and plain in dev. */
const unzip = (b: ArrayBuffer) => { const h = new Uint8Array(b, 0, 2); return h[0] === 0x1f && h[1] === 0x8b ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b; };
export const glb = (l: GLTFLoader, url: string): Promise<GLTF> => take(url).then(unzip).then(b => l.parseAsync(b, url.replace(/[^/]*$/, '')));
export async function picture(url: string): Promise<Texture> { if (!held.has(lite(url))) return new TextureLoader().loadAsync(url); const o = URL.createObjectURL(new Blob([await take(url)])); try { return await new TextureLoader().loadAsync(o); } finally { URL.revokeObjectURL(o); } }
/** The player chose another chapter: whatever was asked for early and is not in this list is called off. */
export function only(urls: string[]) { const want = new Set(urls.map(lite)); for (const u of [...held.keys()]) if (!want.has(u)) { held.delete(u); asked.delete(u); stop.get(u)?.abort(); stop.delete(u); } }
