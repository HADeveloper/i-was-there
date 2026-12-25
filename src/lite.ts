import { DefaultLoadingManager, ImageBitmapLoader, ImageLoader } from 'three';

/** A phone or tablet: little graphics memory, and a crash if it runs out. `?phone` pretends to be one. */
export const small = matchMedia('(pointer:coarse)').matches || new URLSearchParams(location.search).has('phone');
/** Phones get every picture at half size, a quarter of the memory; ship.mjs makes them in lite/. */
export const lite = (u: string) => !small || !import.meta.env.PROD || 'packs' in window || !/^(?!.*\blite\/).*\b(library|world)\/.*\.(webp|jpg)$/.test(u) || /splat|leaves|\/things\//.test(u) ? u : u.replace(/^(.*?)((?:library|world)\/)/, '$1lite/$2');
DefaultLoadingManager.setURLModifier(lite);

/** The pictures packed inside models (each person's clothes and face) come at full size, so on a phone they are scaled down as they open: 1024 a side at most. */
const MOST = 1024, fit = (w: number, h: number) => { const k = Math.min(1, MOST / Math.max(w, h)); return k < 1 ? [Math.round(w * k), Math.round(h * k)] as const : null; };
if (small) {
  const B = ImageBitmapLoader.prototype, I = ImageLoader.prototype, bload = B.load, iload = I.load;
  B.load = function (url, ok, prog, no) {
    return bload.call(this, url, !ok || !url.startsWith('blob:') ? ok : b => {
      const s = fit(b.width, b.height); if (!s) return ok(b);
      createImageBitmap(b, { resizeWidth: s[0], resizeHeight: s[1], resizeQuality: 'high', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }).then(q => { b.close(); return q; }, () => b).then(ok);
    }, prog, no);
  };
  // Older iPhones open them this way.
  I.load = function (url, ok, prog, no) {
    return iload.call(this, url, !ok || !url.startsWith('blob:') ? ok : im => {
      const s = fit(im.naturalWidth, im.naturalHeight); if (!s) return ok(im); const c = document.createElement('canvas'); [c.width, c.height] = s; const x = c.getContext('2d'); if (!x) return ok(im);
      x.imageSmoothingQuality = 'high'; x.drawImage(im, 0, 0, c.width, c.height); ok(c as unknown as HTMLImageElement);
    }, prog, no);
  };
}
