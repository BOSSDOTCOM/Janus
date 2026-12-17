"""Contrast a reported PV endpoint with one uniformly sampled score event. Positive control only."""
import pinpoint20 as edge
from evidence20 import *
def emit(c,k,ask,q,far,a,i):
    pv=q['pv'];sign=(-1)**len(pv)
    h=edge.history(a,i)
    item=edge.st.evaluate_endpoint(edge.board(h),pv,ask)
    assert item['score'][k]==q['score'],(a,i,k,pv,item['score'][k],q['score'])
    row=dict(a=a,i=i,k=k,who=far,root=q['score'],pv=pv,flag=item['tag'])
    if item['tag']!='static':return row
    orig=q['score']*sign
    other=item['score'][far]*sign
    assert abs(other)<=26000 and abs(orig)<=26000
    path=[orig,other,len(pv),*map(edge.encmove,pv),*h]
    c.stdin.write(' '.join(map(str,path))+'\n');c.stdin.flush()
    v=json.loads(c.stdout.readline())
    z,l,r,y=v
    for s,t,num,line in v:edge.valid(h,line)
    low,high=sorted((l[0],r[0]))
    assert low<=q['score']<=high and (r[0]-l[0])*sign>=0
    assert z[0]==q['score']==min(high,max(low,sign*orig))
    assert y[0]==min(high,max(low,sign*other))
    if y[0]!=z[0]:assert z[1]>0 and y[1]>0
    if y[0]!=z[0] and y[3][0]!=z[3][0]:assert pv[0] in [z[3][0],y[3][0]]
    row.update(unchanged=orig==other,reached=z[1]>0,active=low<high,strict=y[0]!=z[0] and y[3][0]!=z[3][0],
        owner=z[3][0]==pv[0],endpoint=z[3]==pv,low=low,high=high,orig=orig,alternate=other,answers=v,
        change=y[0]!=z[0],action=y[3][0]!=z[3][0],line=z[3]!=y[3],frozen=sign*other,transmitted=abs(z[0]-y[0]),attempted=abs(orig-other))
    assert row['transmitted']<=row['attempted']
    return row
def collection():
    req=obj('verification/occurrence-code.json')
    score=edge.View()
    with ExitStack() as stack:
        engines={}
        for k in edge.st.PLAY:
            exe=edge.executable(k)
            assert sha(exe)==req[k]
            opts=[]
            if k!='H':
                path=edge.st.file('f00',k);opts=[path,edge.model(path).id]
            c=engines[k]=sp.Popen([exe,*opts],text=True,stdin=sp.PIPE,stdout=sp.PIPE)
            def end(u=c):
                u.stdin.close()
                assert u.wait(8)==0
            stack.callback(end)
        for a in ('test','rep'):
            for record in edge.st.blocks.read(edge.st.sets(a,0)):
                i=record['i']
                data=next(r['final'] for r in record['arms'] if r['d']==4)
                for k,c in engines.items():
                    own=data[k+'-none']
                    far='Neural' if k!='Neural' else 'H'
                    q=emit(c,k,score,own,far,a,i)
                    full=data[far+'-none']
                    if q['flag']=='static':
                        m1=q['answers'][0][3][0];m2=q['answers'][3][3][0]
                        dest=full['pv'][0]
                        q.update(fullValue=full['score'],full=dest,diff=dest!=m1,
                            catch=dest==m2 and m1!=m2,third=m2!=dest and m2!=m1,fullAgreementBroken=dest==m1 and dest!=m2,
                            wholeSame=q['answers'][3][0]==full['score'])
                    yield q
def summary(g):
    static=[v for v in g if v['flag']=='static']
    d=dict(n=len(g),static=len(static),states=Counter(v['flag'] for v in g))
    for f in 'owner reached endpoint unchanged active strict action change line diff catch third fullAgreementBroken wholeSame attempted transmitted'.split():
        d[f]=sum(v[f] for v in static)
    d['actionWhileDisagreeing']=sum(v['diff'] and v['action'] for v in static)
    d['onLineActive']=sum(v['endpoint'] and v['active'] for v in static)
    return d
def run():
    pin(0);guard(False)
    entries=list(collection())
    assert len(entries)==1200
    detail=groups(entries,lambda x:x['k'])
    per={k:summary(g) for k,g in detail.items()}
    for k,s in per.items():print(k,s,flush=True)
    publish('pvcheck.z',entries)
    publish('pvcheck.json',dict(all=summary(entries),per=per,
        era={k:summary(g) for k,g in groups(entries,lambda x:x['a']).items()}))
    print('PASS endpoint projections',len(entries))
if __name__=='__main__':run()
