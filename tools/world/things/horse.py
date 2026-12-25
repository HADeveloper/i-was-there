"""A small bay horse of the kind that drew the chariots of Israel (1 Kings 18:44): the donkey of animals.py with a longer arched neck, a finer head, short ears, a full tail and a horse's colours, a quarter bigger in the game.
blender -b --factory-startup -P tools/world/things/horse.py   ->  public/world/things/horse.glb"""
import os, sys, math
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import animals as A
# the neck and head go up and a little forward; everything behind the withers stays
def up(y, z):
    k = max(0, min(1, (z - .30) / .34)); k = k * k * (3 - 2 * k); return y + .125 * k, z + .035 * k
D = A.KINDS["donkey"]
for n in ("neck1", "neck2", "head", "nose", "jaw", "chin", "ear", "eartip"): p, x, y, z, r = D[n]; q = up(y, z) if n in ("neck1", "neck2") else (y + .125, z + .035); D[n] = (p, x, *q, r)
D["eartip"] = ("ear", .082, 1.452, .652, .012); D["nose"] = ("head", 0, .985, .945, .055); D["jaw"] = ("head", 0, 1.185, .738, .06); D["chin"] = ("jaw", 0, .968, .888, .04)
T = A.TRUNK["donkey"]; T[1] = [(x, *up(y, z), r * (1.10 if i < 2 else 1.02), w) for i, (x, y, z, r, w) in enumerate(T[1])]; T[3] = [(x, *up(y, z), r * 1.15, w) for x, y, z, r, w in T[3]]
A.EAR["donkey"] = (.50, .04, (.35, .0, 1)); A.LOD["donkey"] = (16000, 4200, 1000)
s = open(H + "/rig.py").read(); s = s.replace("K = a[0]; src", "K = 'donkey'; src")
def sub(a, b):
    global s
    assert a in s, a[:60]; s = s.replace(a, b)
sub("donkey=(.150,.120,.095)", "donkey=(.150,.066,.030)"); sub("donkey=(.40,.35,.28)", "donkey=(.105,.046,.024)"); sub("dict(donkey=.45, ox=.75)", "dict(donkey=.0, ox=.75)")
sub("mx(np.maximum(back, cross) * .82, (.035, .027, .021)); mx(ss(mane, .075, .045)", "mx(ss(V[:, 1], .50, .34) * .92, (.018, .013, .011)); mx(ss(mane, .085, .050)"); sub("mx(bars * .42, (.05, .038, .030))", "pass")
sub("mx(ss(t, .52, .88) * hd * .92, (.040, .032, .027))", "mx(ss(t, .72, 1.02) * hd * .80, (.030, .022, .018)); mx(ss(np.abs(a_) + .5 * np.abs(t - .28), .13, .07) * hd * ss(b_, .02, .12), (.42, .36, .30))")
sub("tuft = ss(V[:, 1], .62, .50) * (V[:, 2] < -.60) * (np.abs(V[:, 0]) < .05)", "tuft = ss(V[:, 1], .98, .88) * (V[:, 2] < -.585) * (np.abs(V[:, 0]) < .09) * ss(-V[:, 2], .585, .615)"); sub('if K == "donkey" and not src:', "if False:"); sub('o.name = o.data.name = f"{K}_{i}"', 'o.name = o.data.name = f"horse_{i}"'); sub("things/{K}.glb", "things/horse.glb")
# the tail: a fall of hair to the hocks, thick as an arm
A.KINDS["donkey"]["tail1"] = ("hips", 0, .95, -.605, .045); A.KINDS["donkey"]["tail2"] = ("tail1", 0, .70, -.690, .056); A.KINDS["donkey"]["tailtip"] = ("tail2", 0, .36, -.690, .040)
sys.argv = [*sys.argv, '--', 'donkey']; g = dict(globals()); g["__file__"] = H + "/rig.py"; exec(compile(s, H + "/rig.py", "exec"), g)
