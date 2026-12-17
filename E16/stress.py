"""Post-lock challenges. No changes to selected players, stopping or tests."""
from student import *
from examine import observations,loss
def review():
 out={}
 for a in 'abc':
    records=load('reply/'+a+'.json')['records']
    ref={v['slot']:v['answers'] for v in action(a,'Full')['trace']}
    w=partial(a)
    table={};samples=rows16(a)
    for k in ['Axiom',simple,'Ridge','Shuffle','Uniform','Full']:
        masks=defaultdict(list)
        for e in action(a,k)['trace']:
            i=e['slot'];q=records[str(i)]
            delta=q['delta'];p,l=q['p'],q['l']
            mask='paid' if all(e['answers']) else 'left'
            masks[mask].append([delta,consequences(samples[i],ref[i],w),p<0 and l>=0,p>=0 and l<0,q['f']!=l])
        table[k]={}
        for key,res in masks.items():
            table[k][key]=[len(res),sum(x[0]!=0 for x in res),*[sum(z) for z in zip(*res)]]
    pairs=defaultdict(list)
    for s,q in records.items():
        i=int(s)
        if q['p']>=0 or q['l']==0:continue
        pairs[(samples[i]['gap'],q['p'])].append([i,q['f'],q['l'],q['delta']])
    out[a]=dict(effect=table,twins=[[list(k),v] for k,v in pairs.items() if min(t[2] for t in v)<0<max(t[2] for t in v)])
 for group in ['test','repeat']:
    t=observations(group);ids=load('map.json')
    y={}
    for k in ['Full','Axiom','Frozen','Instability','More','Ridge','Shuffle','Uniform','High','Low','BF','BB','QF','QB','H']:
        models=[v.get(k,k) for v in ids.values()]
        x=[st.mean(loss(z,z['q'][m]['20']['move']) for m in models) for z in t]
        y[k]=[st.mean(x),st.mean(sorted(x)[-16:]),sum(a>=100 for a in x)]
    lines=[]
    for i,r in enumerate(t):
        moves=r['q'];p=moves['H']['20']['move'];q=moves['aFull']['20']['move']
        v=lambda j:loss(r,p,j)-loss(r,q,j)
        lines.append([i,p,q,v(60000),v(150000) if i%6==0 else None])
    out[group]=dict(risk=y,outliers=sorted(lines,key=lambda x:-abs(x[3]))[:10])
 save('results/stress.json',out)
if __name__=='__main__':review()
