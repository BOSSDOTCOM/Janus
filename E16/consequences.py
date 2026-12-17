"""Exploratory examples from the already trained players on their own lessons."""
from student import *
def trace(a):
 idx=load('map.json')[a];w=partial(a)
 z={k:{v['slot']:v for v in action(a,k)['trace']} for k in ['Full','Axiom',simple]}
 mid=load('reply/'+a+'.json')['records']
 data=data16(a)
 report={}
 with ExitStack() as s:
    agents={k:client(m,s) for k,m in [('H','H')]+[(k,idx[k]) for k in ['Frozen','Full','Axiom',simple,'More']]}
    for r in data:
        i=r['slot']
        if str(i) not in mid:continue
        v=mid[str(i)];stat={}
        for k in ['Axiom',simple]:
            e=z[k].get(i)
            stat[k]=[sum(t['ms'] for t in e['answers'] if t),e['j'],bool(all(e['answers']))] if e else [0,None,False]
        q={k:last(query(c,r['path'],'depth 3')) for k,c in agents.items()}
        report[str(i)]=dict(price=stat,q=q)
 save('echo/'+a+'.json',report)
if __name__=='__main__':
 pin(0)
 for a in 'abc':trace(a)
