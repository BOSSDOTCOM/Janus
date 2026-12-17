"""Reconstruct player choices without invoking or requiring the external manager."""
import examine as p
from common16 import *
def verify():
 choice,v=p.nominate()
 entrants=load('entrants.json')
 assert choice==entrants['candidate'] and v==entrants['criteria']
 a=load('map.json')['a'];assert p.simple==entrants['simple']
 assert entrants['matches']==dict(update=[a['Full'],a['Frozen']],adapt=[a['Axiom'],a[p.simple]],parent=[a[choice],'H'])
 for name,blocks in entrants['blocks'].items():
    for j,block in enumerate(blocks):
        for i in range(5):
            cfg=load('config/'+block+'-'+str(i)+'.json')
            slow=name=='slow'
            first=i*24 if slow else j*450+i*90
            assert cfg['slice']==[first,first+(24 if slow else 90)] and cfg['reverse']==bool((i+j)%2)
            assert cfg['cpus']==str(i*2+2) and cfg['concurrency']==1 and cfg['seed']==16091+i+j*5
            assert cfg['models']==entrants['matches']['parent' if slow else name]
            assert cfg['book']=='E16/books/'+('slow' if slow else 'match')+'.json'
            assert cfg['limits']==['tc=0.5+0.006' if slow else 'tc=0.25+0.003']
            fc=str(Path(cfg['manager']))
            assert cfg['pins'][fc]==get('pins.json')[fc]
            for f,h in cfg['pins'].items():
                if f!=fc or Path(f).exists():assert sha(f)==h
 print('selection, controller pin and allocations verified')
if __name__=='__main__':verify()
