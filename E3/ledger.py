"""Post-run cross-check from the independent scalar transitions. No synthesis imports."""
import csv,json
from pathlib import Path
from check import X,E,OBS,NEXT,log
from collections import Counter
assert __debug__
plans=json.loads(Path('alloc.json').read_bytes())
events=[(x,e,z) for x in X for e,(yes,z) in enumerate(NEXT[x]) if yes]
def walk(p):
    costs=Counter()
    groups=Counter()
    for x,e,z in events:
        a=p['s'][x]
        t=p['roots'][a][e]
        depth=0
        while type(t)!=int:
            bit,l,r=t
            t=(l,r)[(z//(2**bit))%2]
            costs[e,'reads']+=1
            depth+=1
        assert t==p['s'][z] and p['decode'][t]==OBS[z]['F']
        costs[e,'stores']+=int(t!=a)
        groups[3 if depth else 0 if a==t else 1 if OBS[x]['F']==OBS[z]['F'] else 2]+=1
    groups[0]+=len(X)*len(E)-len(events)
    assert [groups[i] for i in range(4)]==p['cases']
    return costs

counts={k:walk(p) for k,p in plans.items()}
def check(row):
    k=row['name']
    if k=='expert_split':k='1@25'
    m=row['mix']
    more={'uniform':[],'contact':[12,13,14],'quiet':[15,16,17]}[m]
    w=lambda e:1+7*(e in more)
    R=int(row['R'])
    q=float(row['demand'])
    f=1 if row['mode']=='eager' else q
    if k in plans:
        for key,col in [('reads','probes'),('stores','stores')]:
            work=f*sum(counts[k][e,key]*w(e) for e in E)
            assert float(row[col])==work,(k,col,row[col],work)
    return float(row['shared'])+sum(float(row[j])*cost for j,cost in zip(
        ('cold','dispatch','probes','source','alu','stores','decode'),(1,1,R+1,R,1,1,1)))

rows=list(csv.DictReader(open('costs.csv')))
for a in rows:assert check(a)==float(a['total'])
row=next(a for a in rows if a['name']=='1@25')
try:check(dict(row,probes=int(row['probes'])-1))
except AssertionError as err:print('Rejected underreported repair',err)
else:raise ValueError('missed read')
print('PASS',len(plans)*len(events),'accepted repairs and',len(rows),'price sums')
for mix,more in zip(['uniform','contact','quiet'],[[],[12,13,14],[15,16,17]]):
    shared=sum((1+7*(e in more))*(2+2*ok*(1+(e==12))+2*len(log(x,e,ok)))
               for x in X for e,(ok,z) in enumerate(NEXT[x]))
    assert all(float(r['shared'])==shared for r in rows if r['mix']==mix)
    for R in ['1','8']:
        rr=[r for r in rows if r['R']==R and r['mix']==mix and r['demand']=='1']
        frontier=[]
        for b in (0,2,8):
            best=min((float(r['total']),r['name']) for r in rr if int(r['bits'])<=b)
            if not frontier or best[0]<frontier[-1][1]:frontier.append((b,*best))
        print(mix,R,shared,frontier)
print('PASS log and dispatch costs')
