"""Post-hoc explanation. Intervene on the first reply alone, refresh everything after it."""
from measure import *
def rerun():
 pin(2)
 records={}
 with ExitStack() as s:
    c=clients(s,['BT'])['BT']
    for a in ('l1','l2'):
        src=sample(a)
        for i,case0 in enumerate(read('results/'+a+'.json')['cases']):
            if not (case0['applicable'] and case0['pred']<0 and case0['reply']):continue
            z=read(f'scan/{a}/{i:03}.json')
            branches=[]
            for h,bt in zip(z['pair']['a'],z['forced']['BT']):
                path=src[i]['moves']+[h['move']]
                old=last(h)['pv'][1];fresh=last(bt)['pv'][1]
                def test(limit):
                    q=last(query(c,path,'depth 2'+limit))
                    assert q['kind']=='cp'
                    return [-q['score'],q['pv']]
                u=test('')
                v=test(' searchmoves '+old)
                w=test(' searchmoves '+fresh)
                assert w[0]==u[0]==last(bt)['score'] and u[0]<=v[0]
                branches.append(dict(move=h['move'],live=u,old=v,fresh=w))
            x,y=branches
            margin=x['old'][0]-y['old'][0]
            records[a+'-'+str(i)]=dict(pred=case0['pred'],live=case0['actual'],fixed=margin,branches=branches)
 put('check/replies.json',records)
 print('changed replies',len(records),'reversals supported by first reply',[(k,r['fixed'],r['live']) for k,r in records.items() if r['fixed']<0 and r['live']>0])
if __name__=='__main__':rerun()
