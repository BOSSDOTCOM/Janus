"""Evaluation of unrestricted decisions. Union nomination costs no one extra analyst effort per move."""
from evidence20 import *
import opinions20 as op
from free20 import OBS,PLAY,roster,go
def basis(x):
 v=x['force'];answers={m:q['answer'] for m,q in v.items()}
 if not all(answers.values()):return {}
 return {m:a['cp'] for m,a in answers.items()}
def rawpool(a):
 z=op.allfree(a)
 for row in op.blocks.read(op.opgroup(a)):
    i=row['i'];q=z[i];p=op.roots(a)[i]
    b=op.board(p['path'])
    leader=row['choice'][0]['free']['best'];m=b.parse_uci(leader)
    rule='checked' if b.is_check() else 'tactical' if b.is_capture(m) or m.promotion else 'quiet'
    yield dict(a=a,i=i,kind=p.get('kind','all'),arms=q['arms'],moves=p.get('moves'),analyst=[r['free']['best'] for r in row['choice']],
          scores=[basis(r) for r in row['choice']],nominees=len(row['choice'][0]['force']),classif=rule,labels=[{m:q['answer'] for m,q in r['force'].items()} for r in row['choice']])
def fetch(z,m,k,f,trial=0):
 key=k if k=='H' or f in ('pilot0','f00') else f+'/'+k
 r=z['arms'][key][m]
 return r[trial] if m=='T' else r
def row(z,m,k,f,s,trial=0):
 v=fetch(z,m,k,f,trial)
 chosen=v['move'];last=v['iters'][-1] if v['iters'] else None
 j=dict(d=last['d'] if last else 0,move=chosen,wall=v['wall'],nodes=last['n'] if last else 0,usetime=last['ms'] if last else None,
     changes=sum(a['pv'][:1]!=b['pv'][:1] for a,b in zip(v['iters'],v['iters'][1:])),fallback=not last,
     agree=chosen==z['analyst'][s],third=int(chosen not in z['moves']) if z['moves'] else None,
     union=len(z['labels'][s]))
 if m!='T':
    for y in ('qnodes','evals','total','hits','retries','completed'):j[y]=v[y]
 y=z['scores'][s]
 if y:
    difference=max(y.values())-y[chosen]
    j.update(uncapped=difference if all(not a['mate'] for a in z['labels'][s].values()) else None,
             forced=y[chosen],best=difference==0,severe=difference>=100,loss=min(300,difference),numTop=sum(v==max(y.values()) for v in y.values()))
 return j
def avg(rows,field):
 v=[r[field] for r in rows if field in r and r[field] is not None]
 return mean(v) if v else None
def arm(entries):
 fields='loss uncapped best severe agree numTop d wall nodes usetime changes third total qnodes evals hits retries completed fallback'.split()
 v={field:avg(entries,field) for field in fields}
 v.update(count=len(entries),scored=sum('loss' in r for r in entries),wd=dist(r['loss'] for r in entries if 'loss' in r),depths=Counter(q['d'] for q in entries))
 return v
def paired(z,m,fits,s,k):
 # All pairs of voters over the same roots. A nominated but unpriced move invalidates that whole row's regret.
 cases=[];usable=[]
 for v in z:
    for f in fits:
        a=row(v,m,'Neural',f,s);b=row(v,m,k,f,s)
        q=((v['a'],v['i']),f,a,b)
        cases.append(q)
        if 'loss' in a:usable.append(q)
 if not z:return {}
 def diff(seq,g):return uncertainty((i,f,g(a,b)) for i,f,a,b in seq)
 out=dict(requests=len(cases),scored=len(usable),different=diff(cases,lambda a,b:a['move']!=b['move']),depth=diff(cases,lambda a,b:a['d']-b['d']),
       severe=diff(usable,lambda a,b:a['severe']-b['severe']),loss=diff(usable,lambda a,b:a['loss']-b['loss']),
       rescued=sum(b['severe'] and not a['severe'] for i,f,a,b in usable),damage=sum(a['severe'] and not b['severe'] for i,f,a,b in usable),
       sign=[sum((a['forced']>b['forced'])-(a['forced']<b['forced'])==s0 for i,f,a,b in usable) for s0 in [1,0,-1]],
       lossTiedDifferent=sum(a['forced']==b['forced'] and a['move']!=b['move'] for i,f,a,b in usable))
 if m!='T':
    out['visits']=ratio([(i,f,a['total'],b['total']) for i,f,a,b in cases])
 if usable:
    u=groups(usable,lambda w:w[0])
    ranked=sorted((mean(t[2]['loss']-t[3]['loss'] for t in g),i) for i,g in u.items())
    out['illustrations']=[ranked[0],ranked[-1]]
    if len(ranked)>1:out['dropOne']=[(out['loss']['mean']*len(ranked)-q[0])/(len(ranked)-1) for q in [ranked[-1],ranked[0]]]
    out['perFit']={fit:mean(a['loss']-b['loss'] for i,f,a,b in g) for fit,g in groups(usable,lambda w:w[1]).items()}
 return out
def table(z,m,fits,s,roles):
 return dict(n=len(z),fits=len(fits),roles={k:arm([row(q,m,k,f,s) for q in z for f in fits]) for k in roles},
    against={k:paired(z,m,fits,s,k) for k in roles if k!='Neural'})
def budgets(pan,allfits):
 out={}
 for mode in ['3','4','5','N','T']:
    ready=[q for q in pan if mode in q['arms']['H']]
    r=out[mode]={}
    for s,effort in enumerate(['low','high']):
        p=[q for q in ready if len(q['scores'])>s]
        rec=r[effort]=table(p,mode,allfits,s,PLAY)
        rec['demo']=table(p,mode,allfits[:1],s,OBS)
        if not s:
            rec['strata']={k:table(z,mode,allfits,s,PLAY) for k,z in groups(p,lambda q:q['classif']).items()}
            if any(q['kind']!='all' for q in p):rec['panel']={k:table(z,mode,allfits,s,PLAY) for k,z in groups(p,lambda q:q['kind']).items()}
        else:
            both=[q for q in p if all(q['scores'])]
            rec['sameLow']=table(both,mode,allfits,0,PLAY)
            rec['sameHigh']=table(both,mode,allfits,1,PLAY)
            rec['reversals']={}
            for k in ('H','Additive'):
                diffs=[]
                for q in both:
                    for f in allfits:
                        a,b=[fetch(q,mode,name,f)['move'] for name in ('Neural',k)]
                        if a!=b:diffs.append([v[a]-v[b] for v in q['scores']])
                rec['reversals'][k]=dict(disagree=len(diffs),flip=sum(a*b<0 for a,b in diffs),unclear=sum(a*b==0 for a,b in diffs))
 return out
def repeat(z,demo):
 out={}
 for role in PLAY:
    v=[[row(q,'T',role,demo,0,j) for j in range(3)] for q in z if len(q['arms'][role]['T'])==3]
    if not v:continue
    out[role]=dict(n=len(v),change=sum(len({r['move'] for r in seq})>1 for seq in v),depth=sum(len({r['d'] for r in seq})>1 for seq in v),
       trial=[arm([seq[j] for seq in v]) for j in range(3)])
 return out
def sensitivity(p):
 # Teacher values come from fresh requests. They can reverse across budgets.
 return [dict(total=len(q),missing=sum(not v['scores'][j] for v in q),nominations=dist(v['nominees'] for v in q),
    topDifferent=sum(max(v['scores'][j].values())>v['scores'][j][v['analyst'][j]] for v in q if v['scores'][j]),
    ties=sum(list(v['scores'][j].values()).count(max(v['scores'][j].values()))>1 for v in q if v['scores'][j]),
    freeChange=sum(v['analyst'][0]!=v['analyst'][j] for v in q),
    noAnswer=sum(not x for v in q for x in v['labels'][j].values())) for j in (0,1) for q in [[v for v in p if len(v['scores'])>j]]]
def assess(dev=False):
 pin(0);guard(dev)
 value=[];out={}
 for a in (['choice'] if dev else op.CROSS):value.extend(rawpool(a))
 for group,z in sets(dev,value).items():
    fits=['pilot0'] if dev else op.runs() if group in ['both','test','rep'] else [op.DEMO]
    out[group]=dict(teacher=sensitivity(z),timing=repeat(z,fits[0]),comparisons=budgets(z,fits))
    print('decisions',group,len(z),len(fits),flush=True)
 publish('decisions.json',out,dev)
if __name__=='__main__':assess('trial' in sys.argv)
