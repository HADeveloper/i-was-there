/** What the body tells the face, every frame. Real faces (face patch with morphs and eyeballs) implement it. */
export interface FacePose { jaw: number; round: number; wide: number; blink: number; smile: number; brow: number; gx: number; gy: number }
export interface FaceDrive { set(p: FacePose): void }
