"""Shows a talking face from a portrait alone, on the stand-in's skeleton: try_face.py portrait.png id"""
import sys, json, os, numpy as np
from PIL import Image
import skel, head
from glb import Glb
src, id_ = sys.argv[1:3]; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'); im = Image.open(src).convert('RGB')
L = dict(hip=[.095, .92, 0], knee=[.1, .49, .015], ankle=[.1, .085, -.02], neck=[0, 1.47, -.02], head=[0, 1.565, .0], jaw=[0, 1.62, .01], chin=[0, 1.535, .09], top=[0, 1.78, 0], shoulder=[.185, 1.42, -.01], elbow=[.33, 1.165, -.01], wrist=[.445, .955, .02], knuckle=[.49, .872, .03], tip=[.53, .79, .035], hem=.1, rad=[.19, .29], gap=[[.15, 1.55], [.20, 1.27], [.36, .7]])
M = head.from_portrait(im, z=.075, y=1.655); f = head.build(im, M); V, F = f['V'], f['F']; g = Glb(); m = g.material('face', tex=g.image(f['tex'], 88), roughness=.6)
J = np.zeros((len(V), 4)); J[:, 0] = skel.IDX['head']; W = np.zeros((len(V), 4)); W[:, 0] = 255
p = g.prim(V, F, m, N=head.normals(V, F), UV=f['UV'], JNT=J, W=W, morphs=f['T'], extra={'_K': f['K'], '_E': f['E']}); root, sk = skel.add_skeleton(g, skel.joints(L)); g.j['meshes'].append({'name': 'face', 'primitives': [p], 'extras': {'targetNames': head.TARGETS}}); g.j['scenes'][0]['nodes'] = [root, g.node(name='face', mesh=0, skin=sk)]
g.save(f'{R}/public/world/people/{id_}.glb'); f['tex'].save(sys.argv[3]) if len(sys.argv) > 3 else 0; print(len(V), len(F), f['jawdrop'], os.path.getsize(f'{R}/public/world/people/{id_}.glb'), f['eyes'])
