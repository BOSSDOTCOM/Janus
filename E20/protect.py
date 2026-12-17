"""Unambiguous, auditable assignments. Model paths and UCI arguments are sealed again at player lock."""
from fit20 import *
import matches20 as controller
def player(k,portable=False):
 return R/'players'/(k+('-x64.exe' if portable else '-native.exe'))
def assignments():
 c=contract();se=c['random']
 assert (c['fits'],c['starts'])==(24,200)
 order=runs()
 r=random.Random(se)
 r.shuffle(order)
 rank={x:i for i,x in enumerate(order)}
 result=[]
 for quarter in range(4):
    # Two contrasts in each half. Complement which goes first between halves and fits.
    set0=order[:];r.shuffle(set0)
    for a in set0:
        other='H' if (rank[a]+quarter+quarter//2)%2==0 else 'Additive'
        start=int(a[1:])*200+100*(quarter//2)
        ident='r%03d'%len(result)
        result.append([ident,a,other,start,quarter])
 assert len(result)==96
 assert Counter((a,k) for _,a,k,s,t in result)==Counter({(a,k):2 for a in order for k in ['H','Additive']})
 for k in ['H','Additive']:
    assert sorted(p for _,a,opp,s,t in result if k==opp for p in range(s,s+100))==list(range(4800))
    assert all(sum(t==quarter and k==opp for _,a,opp,s,t in result)==12 for quarter in range(4))
 put('assignment.json',result)
 return result
def launchlist():
 def playerfile(a,k):
    return k,None if k=='H' else (player(k),out(a,k)/'model.jn')
 rows=[(w,a,k,playerfile(a,'Neural'),playerfile(a,k),start) for w,a,k,start,q in assignments()]
 controller.schedule('protected',rows,'games',contract()['random']+200000,20)
 verify()
def verify(offline=False):
 permitted=assignments();s=obj('protected/schedule.json')
 assert len(s)==len(permitted)
 for j,(w,(tag,a,k,start,quarter)) in enumerate(zip(s,permitted)):
    assert w['fit']==a and w['contrast']==k and w['start']==start and w['tag']==tag and w['wave']==j
    for who,m in zip(['Neural',k],w['players'],strict=True):
        assert who==m['kind']
        if who=='H':assert sha(H)==m['exe']
        else:
            proto=out(a,who)/'model.jn'
            assert m['exe']==sha(player(who)) and m['file']==controller.rel(proto)
            assert m['sha']==sha(proto) and m['digest']==model(proto).id
    for l in range(5):
        q=obj(f'protected/config/{tag}-{l}.json')
        assert q['slice']==[start+20*l,start+20*(l+1)]
        assert q['models']==w['players'] and q['reverse']==bool((j+l)%2)
        assert q['cpus']==str(2*l+2) and q['concurrency']==1
        assert q['limits']==['tc=0.5+0.006'] and q['seed']==contract()['random']+200000+5*j+l
        if not offline:controller.identity(q)
def play():
 # Expensive file audit must precede the matches.
 checked('players')
 verify()
 controller.run('protected')
if __name__=='__main__':globals()[sys.argv[1]]()
