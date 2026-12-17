from student import *
def mechanism(a):
 w=partial(a);records={};full=action(a,'Full')['trace'];stats=Counter()
 with ExitStack() as s:
    mid=client('mid'+a,s)
    for r,e in zip(data16(a),full):
        assert e['slot']==r['slot']
        v=e['answers']
        if not all(t['x'] for t in v):stats['missing']+=1;continue
        stats['n']+=1
        branches=[]
        for m,old,new in zip(r['moves'],r['old'],v):
            pv=old['it']['pv'];initial=dot(w,old['x']);live=new['it']['score'];fresh0=new['it']['pv']
            changed=pv[1:2]!=fresh0[1:2]
            z=dict(initial=initial,live=live,change=changed,later=pv!=fresh0 and not changed)
            if changed:
                path=r['path']+[m];stats['changedBranches']+=1
                fixed=last(query(mid,path,'depth 2 searchmoves '+pv[1]))
                free=last(query(mid,path,'depth 2'))
                assert -free['score']==live and free['kind']=='cp'
                if fixed['kind']=='cp':assert -fixed['score']>=live
                z.update(fixed=fixed,free=free)
            branches.append(z)
        x,y=branches
        p=x['initial']-y['initial'];l=x['live']-y['live']
        def fix(u):return -u['fixed']['score'] if u['change'] else u['live']
        f=fix(x)-fix(y)
        delta=abs(r['target']-p)-abs(r['target']-l)
        changed=any(t['change'] for t in branches)
        stats['reply']+=changed
        stats['onlyLater']+=not changed and any(t['later'] for t in branches)
        stats['better' if delta>0 else 'worse' if delta<0 else 'same']+=1
        stats['sign']+=(l<0)!=(p<0);stats['firstSign']+=(f<0)!=(l<0)
        stats['row']+=fresh(r,v)['B']!=r['B']
        records[str(r['slot'])]=dict(p=p,l=l,f=f,delta=delta,branches=branches)
 print(a,stats,flush=True)
 f='reply/'+a+'.json'
 out=dict(stats=stats,records=records)
 if (loc/f).exists():
    old=load(f)
    for obj in [old,out]:
        for r in obj['records'].values():
            for v in r['branches']:
                if v['change']:
                    for k in ('fixed','free'):del v[k]['ms']
    assert old==out
 else:save(f,out)
if __name__=='__main__':
 pin(0)
 for a in 'abc':mechanism(a)
