import type * as THREE from 'three';
import type { Sound } from '../audio';
import type { Beat, Story } from '../story/types';
import type { World } from './engine';
import type { Hud, Marker } from './hud';
import type { Person } from './types';

// What one story does that no other does (a man carried on a mat, a roof dug open). It lives in its own folder, is fetched with its story, and gets a word in at a few points of the director's work.

/** What the director lends it. */
export interface Hand {
  w: World; snd: Sound; hud: Hud; marker: Marker; S: Story; /** the beat the story opens on */ from: number;
  /** is this one moved by the story's own code just now */ mine(id: string): boolean;
  /** every frame until it gives something other than undefined; ends with an error when the story is left */ until<T>(f: (dt: number) => T | undefined): Promise<T>;
}
export interface Own {
  /** the staging to use when a shot comes up: the same shot twice may be two scenes; '' changes nothing on stage */ which?(k: string, how: string): string;
  /** the scene is set, the curtain still down if there is one */ stage?(how: string, cut: boolean): void;
  before?(b: Beat): Promise<void> | void;
  /** takes over an act; the talk goes on meanwhile */ act?(b: Beat): Promise<void> | undefined;
  /** how an act is done, when the usual words do not fit: with keys, by touch */ hint?(kind: string): [string, string] | undefined;
  /** your hands at work, 0 to 1 */ hands?(kind: string, p: number): void;
  /** where '#name' is */ point?(name: string): THREE.Vector3;
  /** where to look when this one speaks, if he is not simply standing there */ face?(who: Person): THREE.Vector3 | null;
  /** something that moves and draws the eye while nobody speaks */ see?: THREE.Vector3 | null;
  /** how near the picture is, when it is not what the staging says */ zoom?: number;
  update(dt: number): void; stop(): void;
}
export const OWN: Record<string, () => Promise<(h: Hand) => Own | Promise<Own>>> = { elah: () => import('./war/elah').then(m => m.elah), loaves: () => import('./loaves').then(m => m.loaves), roof: () => import('./roof').then(m => m.roof), jonah: () => import('./jonah').then(m => m.jonah), jericho: () => import('./war/jericho').then(m => m.jericho), carmel: () => import('./war/carmel').then(m => m.carmel), esther: () => import('./esther').then(m => m.esther), joanna: () => import('./joanna').then(m => m.joanna) };
