"""Post-freeze evidence check only. No imports from the learner."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,hashlib,json

def audit(task):
    machine=json.loads(Path(task+'.json').read_text())
    plans=json.loads(Path(task+'.plans').read_text())
    y=json.loads(Path(task+'.input').read_text(encoding='utf-8-sig'))
    n=machine['n']
    assert y==machine['y']
    cells=defaultdict(set)
    for x,v in enumerate(y):
        for i in range(n):
            cells[v,i].add(y[x^(1<<i)])
    out={'cells':[[v,i,sorted(values)] for (v,i),values in sorted(cells.items())],'frontier':[]}
    for p in plans['policies']:
        s=p['summary']
        dec=dict(zip(s,y))
        assert all(dec[k]==v for k,v in zip(s,y))
        hist=Counter()
        tries=0
        for x,k in enumerate(s):
            for i in range(n):
                z=x^(1<<i)
                t=p['roots'][k][i]
                used=set()
                while type(t)==list:
                    j,a,b=t
                    assert j not in used and 0<=j<n
                    used.add(j)
                    t=b if (z//(2**j))%2 else a
                assert t==s[z] and dec[t]==y[z]
                hist[len(used)]+=1
                tries+=len(used)
        r=next(r for r in plans['records'] if r[0]==p['label'])
        assert (tries,max(hist))==tuple(r[3:5])
        out['frontier'].append([r,hist])
    print(task,out['frontier'])
    Path(task+'.audit').write_text(json.dumps(out,indent=1))

if __name__=='__main__':
    for line in Path('freeze.txt').read_text().splitlines()[1:]:
        digest,name=line.split()
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest().upper()==digest
    for task in sys.argv[1:]:
        audit(task)
