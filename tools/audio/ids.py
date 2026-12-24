"""Walk content/stories and list every sound id with the moments it plays in."""
import json, glob, os, sys
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
def walk():
    out={'sfx':{},'music':{},'amb':{}}
    def add(k,i,m):
        if i and i!='none': out[k].setdefault(i,[]).append(m)
    files=sorted(glob.glob(os.path.join(R,'content/stories/*.json')))
    files.sort(key=lambda f:(0 if 'shepherd' in f else 1,f))
    for f in files:
        d=json.load(open(f)); s=d['id']; add('music',d.get('music'),(s,'opening'))
        for n,sh in d['shots'].items():
            for a in sh.get('amb') or []: add('amb',a,(s,n+': '+(sh.get('prompt') or sh.get('edit') or '')[:110]))
        last=['']
        def go(bs):
            for b in bs:
                t=b.get('t') or b.get('beat') or b.get('type') or next(iter(b))
                txt=b.get('text') or b.get('ask')
                for k in ('sfx',):
                    if t==k: add('sfx',b.get('id'),(s,'after: '+last[0]))
                    elif b.get(k): add('sfx',b[k],(s,f"{t} {b.get('kind','')}: {txt}"))
                if t=='music': add('music',b.get('id'),(s,'after: '+last[0]))
                if txt: last[0]=f"[{b.get('who',t)}] {txt}"[:120]
                for o in b.get('options') or []: go(o.get('beats') or [])
                for o in b.get('spots') or []: go(o.get('beats') or [])
        go(d['beats'])
    return out
if __name__=='__main__':
    w=walk()
    for k in w:
        print(f'## {k} {len(w[k])}')
        for i,m in w[k].items(): print(i,'|',len(m)); [print('    ',a,'-',b) for a,b in m[:3 if k!='music' else 4]]
