"""Post-registration engineering detail only. Instrument a private additional build."""
from lib import *
from price import signature
pin(4)
out=base/'out/e14'
s=(out/'lab14.h').read_text()
src=(out/'uci.cpp').read_text()
hdr=(out/'play.h').read_text()
def buildaux(name,lab,extra=''):
 p=out/name;p.mkdir(exist_ok=True)
 (p/'lab14.h').write_text(lab)
 (p/'play.h').write_text(hdr)
 (p/'uci.cpp').write_text(src)
 sp.run(['clang++','-std=gnu++20','-DMODEL_READY','-O3','-march=native','-IE13','-IE14','-Iengine/v01','-static','-Wl,--no-insert-timestamp,--stack,16777216',p/'uci.cpp','-o',p/'x.exe'],check=True)
 return p/'x.exe'
def control():
 uncached=buildaux('uncached',s.replace('if(e.w==a&&e.b==b)return e.score;', '').replace('e={a,b,score};',''))
 stats=buildaux('counter',s.replace('inline int pawnNet14(U a,U b){','inline int pawnNet14(U a,U b){static thread_local U reads=0,hits=0;reads++;').replace('return e.score;','{hits++;return e.score;}').replace('return score;','if(reads>=1000) {std::cerr<<reads<<" "<<hits<<"\\n";reads=hits=0;}return score;'))
 # A fresh thread each go. Each reported segment ends on a miss.
 seq=book('pilot')[:40];z=[]
 with Client(uncached) as a,Client(binary('H')) as b:
    for c in (a,b):use(c,'H');c.query('startpos','depth 4')
    for t in seq:
        for order in [(a,b),(b,a)]:
            rows=[query(c,t['moves'],'depth 5') for c in order]
            assert signature(rows[0])==signature(rows[1])
            z.append([rows[order.index(c)]['wall'] for c in (a,b)])
 with open(base/'out/count14.txt','w') as log:
    # Redirect the client child process stderr only.
    prev=sp.Popen
    try:
        sp.Popen=lambda *a,**kw:prev(*a,stderr=log,**kw)
        with Client(stats) as c:
            use(c,'H')
            for t in seq:query(c,t['moves'],'depth 5')
    finally:sp.Popen=prev
 segments=[list(map(int,t.split())) for t in (base/'out/count14.txt').read_text().splitlines()]
 save('margin.json',dict(ms=z,segments=segments))
 print('uncached and cached',*[sum(t[j] for t in z) for j in [0,1]],'reads and hits',*[sum(t[j] for t in segments) for j in [0,1]])
if __name__=='__main__':control()
