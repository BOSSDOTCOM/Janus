"""Dev only. Price alternative incremental policies on the selected network before player lock."""
from qualify import *
from parity import *
labels=['Refresh','Eager','Lazy','Auto','Again']
def pilot():
 win=obj('qualification/winners.json')
 k=win['Neural']
 w,b=families[k];m=picked('pilot0',k)
 pin(4)
 exes=[neural(w,b,i) for i in [0,1,2,4,1]]
 assert sha(exes[1])==sha(exes[-1])==sha(pilot_exe(k))
 with ExitStack() as s:
    clients=[s.enter_context(NeuralClient(e,m)) for e in exes]
    roots=list(paths('choice'))[:160]
    r=random.Random(200445)
    data=[]
    for c in clients:
        for p in roots[:7]:ask(c,p,'depth 4')
    ids=list(range(len(roots)))
    r.shuffle(ids)
    for cycle in range(2):
        for i in ids[::1 if cycle==0 else -1]:
            seq=list(range(5))
            random.Random(208100+i).shuffle(seq)
            if cycle:seq.reverse()
            ans=[]
            for j in seq:
                res=ask(clients[j],roots[i],'depth 4')
                if ans:assert sig(res)==sig(ans[-1])
                ans.append(res)
                data.append([i,cycle,labels[j],res['wall'],res['iters'][-1]['n']])
 put('qualification/policies.json',data)
 decide()
def decide():
 data=obj('qualification/policies.json')
 timing={k:sum(row[3] for row in data if row[2]==k) for k in labels}
 # Incremental is required. Keep the registered eager implementation unless a clear advantage.
 a=(timing['Eager']+timing['Again'])/2
 gap=max(.02,abs(timing['Eager']-timing['Again'])/a)
 k=min(['Eager','Lazy','Auto'],key=lambda k:timing[k])
 if timing[k]>a*(1-gap):k='Eager'
 z=dict(ms=timing,minimum=gap,pick={'Eager':1,'Lazy':2,'Auto':4}[k])
 put('qualification/update.json',z);print(z)
if __name__=='__main__':globals()[sys.argv[1]]()
