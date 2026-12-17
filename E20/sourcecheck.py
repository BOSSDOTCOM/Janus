"""Stream every complete source history through an independently implemented identity census."""
from fit20 import *
def census():
 t=clock()
 for k,(n,h) in obj('data/legacy.json').items():assert sha(O/f'{k}.txt')==h
 e=O/'lineage.exe'
 build('E20/sourcecheck.cpp',e)
 labels=['sel','choice','qual','test','rep','games','switch','pilot0','pilot1']+runs()
 with (O/'lineage.txt').open('wb') as out:
    p=sp.Popen([e,O],stdin=sp.PIPE,stdout=out)
    try:
        for a in labels:
            f=book(a);assert sha(f)==obj('corpora/'+a+'.json')['sha']
            p.stdin.write(('@'+a+'\n').encode())
            p.stdin.write(zlib.decompress(f.read_bytes()))
    finally:
        p.stdin.close()
        assert p.wait()==0
 docs=defaultdict(dict)
 for line in (O/'lineage.txt').read_text().splitlines():
    a,k,v=line.split('\t');docs[a][k]=int(v)
 for a in labels:
    g=obj('corpora/'+a+'.json')
    assert docs[a]['games']==g['games'] and docs[a]['questions']==g['n']
 def aggregate(names):
    h=Counter()
    for k in names:h.update(docs[k])
    return h
 docs['fit_all']=aggregate(runs())
 docs['held']=aggregate(labels[:7])
 docs['pilot']=aggregate(labels[7:9])
 print('Verified',docs['summary'],round(clock()-t,2),flush=True)
 put('verification/population.json',docs)
def independent():
 # Reconstruct original reservations using the raw bitmask roles.
 import hashlib
 for f in R.glob('lock-*.json'):
    for a,x in obj(f)['entries'].items():assert sha(R/a)==x,(f,a)
 print('digests checked')
if __name__=='__main__':pin(0);globals()[sys.argv[1]]()
