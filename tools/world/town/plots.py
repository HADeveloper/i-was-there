"""Lays out Bethlehem: lanes by hand, houses along them, writes content/world/town-plots.json.
yaw is a three.js rotation.y; a house's front (door side) is its local +z, so it faces (sin yaw, cos yaw)."""
import json, math, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
LANES = [
 dict(id='east', w=3.2, pts=[[56,35.0,20],[46,36.4,17.2],[34,38.2,13.7],[24.2,39.8,10.8]]),
 dict(id='wrap', w=2.8, pts=[[24.2,39.8,10.8],[25,40.3,3.5],[17,41.1,-2.2],[6,41.7,-1]]),
 dict(id='square', w=11, pts=[[-4,41.8,0],[4,41.8,0]]),
 dict(id='north', w=2.8, pts=[[0,41.8,-4],[-3,40.7,-17],[-9,38.8,-32],[-12,37.2,-44]]),
 dict(id='west', w=2.8, pts=[[-6,41.8,1],[-20,41.6,3],[-36,40.4,0],[-48,39.0,2],[-60,37.6,4]]),
 dict(id='star', w=2.4, pts=[[-33,40.6,.5],[-33,39.9,-9],[-37,38.9,-19],[-43.5,38.2,-27]]),
 dict(id='south', w=2.8, pts=[[-3,41.7,5],[-7,40.3,16],[-14,38.4,29],[-20,36.8,42]]),
 dict(id='terrace', w=2.4, pts=[[24.2,39.8,10.8],[25,39.0,20],[14,39.4,22.5],[-7,40.3,16]]),
 dict(id='edge', w=2.6, pts=[[25,39.0,20],[29,37.6,31]]),
 dict(id='outside', w=3, pts=[[56,35.0,20],[62,34.8,6],[59,35.4,-10]]),
]
PLOTS = [
 dict(id='guest', x=18.55, z=10.35, w=8.6, d=7.6, yaw=round(math.radians(74),4), y=39.9),
 dict(id='star', x=-45.9, z=-30.1, w=7.0, d=6.2, yaw=round(math.atan2(6.5,8),4), y=38.15),
]
def corners(p, g=0):
    c,s=math.cos(p['yaw']),math.sin(p['yaw']); hw,hd=p['w']/2+g,p['d']/2+g
    return [(p['x']+a*hw*c+b*hd*s, p['z']-a*hw*s+b*hd*c) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
def overlap(A,B):
    for P in (A,B):
        for i in range(4):
            ex,ez=P[(i+1)%4][0]-P[i][0],P[(i+1)%4][1]-P[i][1]; nx,nz=-ez,ex
            a=[x*nx+z*nz for x,z in A]; b=[x*nx+z*nz for x,z in B]
            if max(a)<=min(b) or max(b)<=min(a): return False
    return True
def quads():
    out=[]
    for l in LANES:
        if l['id']=='square': out.append([(-6.5,-5),(6.5,-5),(6.5,5.5),(-6.5,5.5)]); continue
        for a,b in zip(l['pts'],l['pts'][1:]):
            L=math.hypot(b[0]-a[0],b[2]-a[2]); q=dict(x=(a[0]+b[0])/2,z=(a[2]+b[2])/2,w=l['w'],d=L+.6,yaw=math.atan2(b[0]-a[0],b[2]-a[2]))
            out.append(corners(q))
    # keep these open: forecourt of the guest house, the look-out, square
    out.append([(20,3),(27,3),(27,16),(22,16)]); out.append([(26,27),(40,27),(44,48),(24,40)])
    return out
def build(seed):
    r=random.Random(seed); ps=[dict(p) for p in PLOTS]; Q=quads(); n=0
    for l in LANES:
        if l['id'] in('outside','square'): continue
        for side in(1,-1):
            for a,b in zip(l['pts'],l['pts'][1:]):
                L=math.hypot(b[0]-a[0],b[2]-a[2]); ux,uz=(b[0]-a[0])/L,(b[2]-a[2])/L; t=0
                while t<L:
                    w=r.choice([5.6,6.2,6.8,7.4,8.2]); d=r.choice([5.4,6,6.4,7]); gap=r.uniform(.15,.8)
                    nx,nz=side*-uz,side*ux; off=l['w']/2+d/2+gap; m=t+w/2
                    k=max(0,min(1,m/L)); y=a[1]+(b[1]-a[1])*k
                    p=dict(id=f'h{n+1:02d}',x=round(a[0]+ux*m+nx*off,2),z=round(a[2]+uz*m+nz*off,2),w=w,d=d,yaw=round(math.atan2(-nx,-nz)+r.uniform(-.05,.05),4),y=round(y+.05,2),lane=l['id'])
                    P=corners(p,.12)
                    if abs(p['x'])<62 and abs(p['z'])<44 and not any(overlap(P,corners(q)) for q in ps) and not any(overlap(P,q) for q in Q):
                        ps.append(p); n+=1; t+=w+(r.choice([.2,.4,1.4]) if l['id'] in('east','star') else r.choice([.4,2.5,5,8]))
                    else: t+=.4
    return ps
best=None
for s in range(300):
    p=build(s); sc=-abs(len(p)-31)*10+sum(q['w']*q['d'] for q in p)/100
    # reward walls close along the hero lane
    sc+=6*sum(q.get('lane')=='east' for q in p)
    if best is None or sc>best[0]: best=(sc,s,p)
sc,s,ps=best; ps=[p for p in ps if p['id'] not in ('h17','h12','h15','h27','h21','h23','h36','h35','h42','h32','h24')]; ps.append(dict(id='hills',x=-335,z=150,w=19,d=17,yaw=round(math.pi/2,4),y=48))
print(len(ps),'plots seed',s,{l['id']:sum(q.get('lane')==l['id'] for q in ps) for l in LANES})
out=ROOT/'content/world/town-plots.json'
f=lambda o: json.dumps(o,separators=(',',':'))
out.write_text('{"note":"made by tools/world/town/plots.py; metres; front of a plot is its local +z after rotation.y=yaw; y is the floor level; lanes are flat across their width",\n"plots":[\n'+',\n'.join(f(p) for p in ps)+'\n],"lanes":[\n'+',\n'.join(f(l) for l in LANES)+'\n]}\n')
# picture
from PIL import Image, ImageDraw
im=Image.new('RGB',(1300,1000),'white'); dr=ImageDraw.Draw(im); T=lambda x,z:(650+x*10,500+z*10)
for l in LANES: dr.line([T(p[0],p[2]) for p in l['pts']],fill=(200,180,140),width=int(l['w']*10))
for p in ps:
    c=corners(p); dr.polygon([T(*q) for q in c],outline='black',fill=(225,225,215)); dr.line([T(*c[2]),T(*c[3])],fill='red',width=3); dr.text(T(p['x'],p['z']),f"{p['id']}\n{p['y']}",fill='blue')
im.save(sys.argv[1])
