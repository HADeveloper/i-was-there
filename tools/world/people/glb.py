"""Small GLB writer and reader: skinned meshes with morph targets and WebP pictures, nothing else."""
import io, json, struct
import numpy as np

FT = {np.dtype('float32'): 5126, np.dtype('uint16'): 5123, np.dtype('uint8'): 5121, np.dtype('int8'): 5120, np.dtype('uint32'): 5125, np.dtype('int16'): 5122}
KIND = {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4', 16: 'MAT4'}


class Glb:
    def __init__(self):
        self.bin = bytearray(); self.j = {'asset': {'version': '2.0', 'generator': 'i-was-there people'}, 'scene': 0, 'scenes': [{'nodes': []}],
            'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'buffers': [{}], 'materials': [], 'textures': [], 'images': [], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}], 'skins': []}
        self.ext = set()

    def view(self, data, target=None):
        while len(self.bin) % 4: self.bin.append(0)
        v = {'buffer': 0, 'byteOffset': len(self.bin), 'byteLength': len(data)}
        if target: v['target'] = target
        self.bin += data; self.j['bufferViews'].append(v); return len(self.j['bufferViews']) - 1

    def acc(self, a, norm=False, target=34962, bounds=False):
        a = np.ascontiguousarray(a); n = 1 if a.ndim == 1 else a.shape[1]
        if a.ndim > 1 and (a.shape[1] * a.itemsize) % 4 and target == 34962: # pad to 4 bytes a vertex
            pad = 4 // a.itemsize - a.shape[1] % (4 // a.itemsize)
            raw = np.zeros((len(a), a.shape[1] + pad), a.dtype); raw[:, :a.shape[1]] = a; v = self.view(raw.tobytes(), target)
            self.j['bufferViews'][v]['byteStride'] = raw.shape[1] * a.itemsize
        else: v = self.view(a.tobytes(), target)
        d = {'bufferView': v, 'componentType': FT[a.dtype], 'count': len(a), 'type': KIND[n]}
        if norm: d['normalized'] = True
        if bounds: d['min'] = np.atleast_1d(a.min(0)).tolist(); d['max'] = np.atleast_1d(a.max(0)).tolist()
        self.j['accessors'].append(d); return len(self.j['accessors']) - 1

    def image(self, pil, q=82, mime='image/webp'):
        b = io.BytesIO(); pil.save(b, 'WEBP', quality=q, method=6)
        v = self.view(b.getvalue()); self.j['images'].append({'bufferView': v, 'mimeType': mime}); self.ext.add('EXT_texture_webp')
        self.j['textures'].append({'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': len(self.j['images']) - 1}}}); return len(self.j['textures']) - 1

    def material(self, name, tex=None, normal=None, rough=None, colour=(1, 1, 1, 1), roughness=.9, double=True, alpha=None, vc=False):
        m = {'name': name, 'doubleSided': double, 'pbrMetallicRoughness': {'baseColorFactor': list(colour), 'metallicFactor': 0 if rough is None else 1, 'roughnessFactor': roughness}}
        if tex is not None: m['pbrMetallicRoughness']['baseColorTexture'] = {'index': tex}
        if rough is not None: m['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': rough}
        if normal is not None: m['normalTexture'] = {'index': normal}
        if alpha: m['alphaMode'] = alpha
        self.j['materials'].append(m); return len(self.j['materials']) - 1

    def prim(self, V, F, mat, N=None, UV=None, UV2=None, JNT=None, W=None, C=None, morphs=None, extra=None):
        at = {'POSITION': self.acc(V.astype('float32'), bounds=True)}
        if N is not None: at['NORMAL'] = self.acc(np.clip(np.round(N * 127), -127, 127).astype('int8'), norm=True)
        if UV is not None: at['TEXCOORD_0'] = self.acc(UV.astype('float32'))
        if UV2 is not None: at['TEXCOORD_1'] = self.acc(UV2.astype('float32'))
        if C is not None: at['COLOR_0'] = self.acc(np.clip(C * 255, 0, 255).astype('uint8'), norm=True)
        if JNT is not None: at['JOINTS_0'] = self.acc(JNT.astype('uint8')); at['WEIGHTS_0'] = self.acc(W.astype('uint8'), norm=True)
        for k, a in (extra or {}).items(): at[k] = self.acc(a, norm=True) if a.dtype == np.uint8 else self.acc(a.astype('float32'))
        p = {'attributes': at, 'indices': self.acc(F.reshape(-1).astype('uint16' if len(V) < 65535 else 'uint32'), target=34963), 'material': mat}
        if morphs: p['targets'] = [{'POSITION': self.acc(m.astype('float32'), bounds=True)} for m in morphs]
        return p

    def node(self, **k): self.j['nodes'].append(k); return len(self.j['nodes']) - 1

    def save(self, path):
        j = {k: v for k, v in self.j.items() if v or k in ('scene',)}
        if self.ext: j['extensionsUsed'] = sorted(self.ext); j['extensionsRequired'] = sorted(self.ext)
        while len(self.bin) % 4: self.bin.append(0)
        j['buffers'] = [{'byteLength': len(self.bin)}]
        s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
        with open(path, 'wb') as f:
            f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(s) + len(self.bin))); f.write(struct.pack('<II', len(s), 0x4E4F534A)); f.write(s)
            f.write(struct.pack('<II', len(self.bin), 0x004E4942)); f.write(self.bin)
