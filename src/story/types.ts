export type Beat = {
  t: string; to?: string; how?: string; who?: string; text?: string; src?: string; shot?: string; ask?: string; mood?: string;
  options?: { text: string; beats: Beat[] }[]; need?: number; spots?: Spot[]; at?: string; xy?: [number, number]; r?: number;
  kind?: string; n?: number; s?: number; sfx?: string; id?: string; set?: string[]; many?: boolean; a?: string; d?: number;
};
export type Spot = { id: string; at: string; xy?: [number, number]; r?: number; text?: string; beats?: Beat[] };
export type Mouth = { x: number; y: number; w: number; h: number; cols: number; rows: number; open: number; file: string };
export type Shot = { fx?: string[]; amb?: string[]; talk?: string; mouth?: Mouth; prompt?: string; from?: string };
export type Story = {
  id: string; order: number; title: string; ref: string; read: string; place: string; era: string; blurb: string; music?: string;
  role: { name: string; line: string; src?: string };
  cast: Record<string, { name: string; imagined?: boolean }>;
  shots: Record<string, Shot>; beats: Beat[];
  end: { scripture: string[]; imagined: string[]; ask: string };
};
