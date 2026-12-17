"""Legal replay, checked feature derivation, charge for all histories."""
from collection import *
from formats import structrow
def rows_exe():
 return O/'prepare.exe'
def compile_rows():return build('E20/prepare.cpp',rows_exe())
def prepare(a,archive=True,detailed=None):
 start=clock();f=O/a
 src=f.with_suffix('.history');src.write_bytes(zlib.decompress(book(a).read_bytes()))
 paid=f.with_suffix('.labels')
 n=0;secs=0.;counts=Counter()
 with paid.open('wb') as out:
    for i,g in enumerate(sorted(chunk(a).glob('*/done.json'))):
        q=obj(g);t=g.parent/'records.z'
        assert g.parent.name==f'{i:04}' and sha(t)==q['sha']
        assert q['job']['nodes']==3072 and q['job']['size']==q['check']['n']
        counts.update(q['check']);secs+=q['seconds']
        out.write(zlib.decompress(t.read_bytes()))
        n+=q['check']['n']
 assert n==obj('corpora/'+a+'.json')['n'] and sha(book(a))==obj('corpora/'+a+'.json')['sha']
 if detailed is None:detailed=a[0]!='f'
 x=json.loads(sp.check_output([rows_exe(),src,paid,f]+(['detail'] if detailed else [])))
 assert x['n']==n and x['missing']==counts['missing']
 assert f.with_suffix('.train').stat().st_size==104*x['accepted']
 y=dict(source=sha(src),paid=sha(paid),count=counts,acquire=secs,derived=x,hashes={s:sha(f.with_suffix('.'+s)) for s in ['train','audit','meta']})
 if archive:put('derived/'+a+'.json',y)
 return y,clock()-start
def inspect_rows(a,m=200):
 hist=records(a);resp=replay(a);rng=random.Random(200263)
 n=obj('corpora/'+a+'.json')['n'];selected=set(rng.sample(range(n),m))
 j=0;checksum=hashlib.sha256()
 cnt=0
 for z in hist:
    for i in z['indices']:
        q,_=next(resp)
        if j in selected or a=='sel':
            b=board(z['moves'][:i]);mv=b.copy()
            if q['n']:
                for u in q['pv']:mv.push_uci(u)
            if a[0]!='f':
                with (O/(a+'.audit')).open('rb') as f:f.seek(104*j);assert f.read(104)==structrow(b,q['cp'])
            checksum.update(structrow(b,q['cp']));cnt+=1
        j+=1
 assert j==n
 return dict(tested=cnt,sha=checksum.hexdigest())
if __name__=='__main__':
 compile_rows()
 for a in sys.argv[1:]:
    y,t=prepare(a)
    print(a,y['derived']['accepted'],t,flush=True)
