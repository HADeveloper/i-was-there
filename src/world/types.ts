import type * as THREE from 'three';
export type Time = 'night' | 'glory' | 'predawn' | 'dawn' | 'day' | 'gold' | 'dusk' | 'dark';
export type Quality = 'low' | 'mid' | 'high';
export interface Part { group: THREE.Group; update(dt: number, t: number, cam: THREE.Camera): void; dispose?(): void }
export type Solid = { x: number; z: number; w: number; d: number; yaw: number; y0: number; y1: number; r?: undefined } | { x: number; z: number; r: number; y0: number; y1: number };
export type Floor2 = { x: number; z: number; w: number; d: number; yaw: number; y: number; slope?: number };
export interface Light { pos: THREE.Vector3; set(level: number): void; remove(): void }
export interface Lights { add(pos: THREE.Vector3, colour: number, watts: number, flicker?: number, range?: number): Light }
export interface Land extends Part {
  height(x: number, z: number): number; setTime(t: Time, seconds?: number): void;
  fire(pos: THREE.Vector3, size?: number): { set(level: number): void; remove(): void }; solids: Solid[];
}
export interface Town extends Part {
  solids: Solid[]; floors: Floor2[]; places: Record<string, { pos: [number, number, number]; yaw: number }>;
  doors: Record<string, { set(open: number): void; pos: THREE.Vector3 }>; lamps: Record<string, { set(level: number): void }>; setTime(t: Time): void;
  /** everything within sight of a doorstep there */ need?(x: number, z: number): Promise<void>; /** all that is still to come, one thing after another, or only the distant view of the town */ rest?(far?: boolean): Promise<void>;
  /** fetches a village of its own ('capernaum') and raises it */ visit?(place: string): Promise<void>; /** set by the world: new walls and floors that came after the start */ grow?(solids: Solid[], floors: Floor2[]): void;
}
/** What one moment of a story needs: `animal:donkey`, `prop:waterskin`, who is there, and where you stand. */
export interface Needs { /** a story from before the town was built */ old?: boolean; things: string[]; people: string[]; at: [number, number][]; time?: Time }
/** What each part's create function is given. */
/** base: where the site's files start; use `${ctx.base}world/land/...`. */
export interface Ctx { renderer: THREE.WebGLRenderer; quality: Quality; lights: Lights; base: string; /** the moment the story opens on, all else may follow; without it everything is loaded first */ first?: Needs }
export type Pose = 'stand' | 'sit' | 'sit_ground' | 'kneel' | 'bow' | 'lie' | 'awe' | 'shield' | 'lean_staff' | 'hold' | 'work' | 'cradle' | 'sit_cradle' | 'write';
export interface Person extends Part {
  id: string; pose(p: Pose, seconds?: number): void; walkTo(path: [number, number][], speed?: number): Promise<void>;
  face(target: THREE.Vector3 | number | null): void;          // turns the body and head; a number is a yaw
  look(target: THREE.Vector3 | null): void;                   // eyes and head only
  mouth(open: number): void;                                  // 0..1, from the voice's loudness, every frame while speaking
  gesture(name: 'nod' | 'shake' | 'point' | 'beckon' | 'laugh' | 'shrug' | 'open_hands'): void;
  light(level: number): void;                                 // the angel's own light, 0 for everyone else
}
