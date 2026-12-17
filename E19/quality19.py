from buy19 import *
from contrasts import loss
def roots(a):
 return [dict(game=z['r']['game'],moves=z['r']['path']) for z in read19('panel.json')] if a=='panel' else book19(a)
def observations(a):return [read19(f'quality/{a}/{i:03}.json') for i in range(len(roots(a)))]
def measure(a,j):
 pin(j*2+2);val=a=='validation';sample=roots(a)
 rng=random.Random(1931+j)
 pool=sorted(list(read19(('v' if val else '')+'models.json'))+['H'])
 rng.shuffle(pool)
 data={i:dict(game=r['game'],q={},elapsed=0.) for i,r in enumerate(sample) if i%5==j and not (R/f'quality/{a}/{i:03}.json').exists()}
 for start in range(0,len(pool),16):
    ms=pool[start:start+16]
    with ExitStack() as s:
        cl={m:client19(s,m) for m in ms}
        for i,v in data.items():
            t=now();path=sample[i]['moves']
            opts=['20','3']+(['again'] if i%5==i%7 or i%6==0 else [])
            for mode in opts:
                for m in rng.sample(ms,len(ms)):
                    v['q'].setdefault(m,{})[mode]=query(cl[m],path,'depth 3' if mode=='3' else 'movetime 20')
            v['elapsed']+=now()-t
 with teacher() as e:
    for i,v in data.items():
        b=board(sample[i]['moves'])
        moves={q['move'] for u in v['q'].values() for q in u.values()}
        if a=='panel':moves.update(read19('panel.json')[i]['r']['moves'])
        t=now()
        v['labels']=forced(e,b,moves,[60000,180000] if not val and i%6==0 else [60000])
        v['teacher']=now()-t
        save19(f'quality/{a}/{i:03}.json',v)
def validate_policy():
 ids=read19('vmap.json');v=observations('validation')
 out={k:[stats.mean(loss(z,z['q'][w[k]]['20']['move']) for z in v) for w in ids.values()] for k in policies}
 candidates=[k for k,y in out.items() if all(b-a>=5 for a,b in zip(y,out['Uniform']))]
 chosen=min(candidates,key=lambda k:sum(out[k])) if candidates else 'Uniform'
 print(out,chosen,flush=True)
 save19('winner.json',dict(policy=chosen,validation=out))
if __name__=='__main__':
 if sys.argv[1]=='lane':measure(sys.argv[2],int(sys.argv[3]))
 elif sys.argv[1]=='select':validate_policy()
 else:
    for a in sys.argv[1:]:
        print(stamp(),a,flush=True);parallel16([__file__,'lane',a])
