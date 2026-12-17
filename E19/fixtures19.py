from receipts19 import *
from independent19 import interval,check_colors
from strength19 import aggregate
def check_reply(t):
 assert t['played']==t['new']['pv'][0] and t['new']['score']==t['free']['score']
 assert t['fixed']['pv'][0]==t['original']
 if t['rest']:assert t['rest']['pv'][0]!=t['original']
def equal(a,b):
 assert a.epd()==b.epd()
def assertz(B,want):assert zero(B)==want
def mock():
 v=[]
 for j in range(24):
    for i in range(200):
        for b in [True,False]:
            v.append(dict(fit=str(j),index=i,white=b,first=b,point=float((i+int(b)+j)%3==0),reason='ok',lane=0,quarter=0,month=0,half=0,family=i%10))
 o=aggregate('primary',v)
 assert abs(o['ci'][0]-1/3)<1e-10 and sum(o['hist'])==4800
 catch('pseudoreplication',interval,len(v),o['scores'])
 catch('color',check_colors,'Janus','Janus')
 catch('swapped player',identity,binary('H'),sha(player17('aShallow')))
 catch('fixed material',[assertz][0],[100]+[0]*17,False)
 z=read19('case75.json');a=z['screen'];x,y=a['old']
 assert x['it']['score']==y['it']['score']
 catch('equal score changed line',pathcheck,x,y)
 p=z['trials']['4']['replies'][0]
 check_reply(p);catch('false forced defense',check_reply,p|dict(new=p['fixed']))
 b=board(a['path']);c=b.copy();c.castling_rights=0
 catch('false transposition',equal,b,c)
 if (R/'physical/validation').exists():
    for wave in plan('validation'):
        for job in wave:
            if job[2]!='Uniform':continue
            ev=ledger19(*job[:3])
            def mut(kind,change):
                bad=deepcopy(ev);q=next(u for u in bad if u['event']==kind)
                q.update(change);catch(kind,check,*job,bad)
            check(*job,ev);mut('query',dict(leak=125));mut('debit',dict(debit=0));mut('fit',dict(deadline=19000))
            return
if __name__=='__main__':mock()
