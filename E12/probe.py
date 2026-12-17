"""Prospective position diagnostics. Run alone, from repository root."""
from plan import *
from observe import Client,sample,validate,pin,chess,now
import random
def main():
 pin(4)
 rng=random.Random(12011)
 opts={'On':{},'Off':dict(Entries=0),'Strict':dict(Memory='Strict'),'Small':dict(Entries=1024),'Skip':dict(Schedule='Skip'),'Material':dict(Evaluation='Material'),'Twin':{},'Extra':{}}
 with Client() as c,open('E12/probes.jsonl','x') as f:
    c.query('startpos','depth 5')
    for i in range(170,192):
        pos,b=sample(i)
        for stage,go in [('depth','depth 5'),('node','nodes 50000'),('time','movetime 20')]:
            names=list(opts) if stage=='depth' else ['On','Off','Strict','Skip','Extra','Material']
            if stage=='depth':names.remove('Extra')
            else:names.remove('Skip')
            if stage=='node':names.remove('Extra')
            rng.shuffle(names)
            for rep in range(3):
                for name in (names[::-1] if rep==1 else names):
                    if rep==2 and stage=='time':continue
                    cfg=dict(Entries=4092,Memory='Conditional',Evaluation='Positional',Schedule='Sequential',Diagnostics=str(rep==2).lower())
                    cfg.update(opts[name]);c.set(**cfg)
                    r=c.query(pos,go if name!='Extra' else 'movetime 21')
                    validate(b,r)
                    assert r['iters'],(stage,name,r)
                    if rep==2 and stage=='node':assert r['total']==50000
                    print(json.dumps(dict(i=i,stage=stage,rep=rep,method=name,**r)),file=f,flush=True)
        # A separate detailed pass at the same clock to observe incomplete work.
        for name in ['On','Off','Strict','Extra']:
            c.set(Evaluation='Positional',Diagnostics='true',Memory='Strict' if name=='Strict' else 'Conditional',Entries=0 if name=='Off' else 4092)
            r=c.query(pos,'movetime 21' if name=='Extra' else 'movetime 20')
            validate(b,r)
            print(json.dumps(dict(i=i,stage='time',rep=2,method=name,**r)),file=f,flush=True)
        print('root',i,flush=True)
if __name__=='__main__':main()
