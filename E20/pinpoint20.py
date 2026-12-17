"""Bounds of a root score as a function of one exact path in a D4 + Q4 tree."""
from suffixvalue20 import *
import build15,build20,inspect20
from formats import model

dest=R/'verification/occurrence'
def executable(k):
    return O/'pinpoint'/k/'audit.exe'
def program(k):
    exe=executable(k);d=exe.parent;d.mkdir(parents=True,exist_ok=True)
    h=d/'play.h'
    opts=[]
    if k=='H':
        build15.emit(d,build15.prior)
        text=inspect20.adapt(h.read_text(),'','H')[0]
    else:
        mode='net' if k=='Neural' else 'add'
        build20.generate(d,mode,True)
        opts=['-DHAS_WEIGHTS','-DBUCKETS=1','-lbcrypt']
        if mode=='net':opts+=['-DWIDTH=64','-DPOLICY=1']
        else:opts+=['-DTERMS=1']
        text=h.read_text()
    if k!='Neural':
        text=build20.replace(text,'int score(const Board& b){','int score(const Board& b,int p){')
        assert text.count('score(board)')==2
        text=text.replace('score(board)','score(board,p)')
    text=build20.replace(text,'struct Stop {};','''struct Stop {};
inline int changeTo,expectedStatic,reads;
inline std::vector<unsigned short> pathCode;''')
    value='eval.get(b,p)' if k=='Neural' else 'eval(b)'
    text=build20.replace(text,'return '+value+';','''int native='''+value+''';
        if(p==int(pathCode.size())&&std::equal(pathCode.begin(),pathCode.end(),trail)){
            if(native!=expectedStatic)throw std::logic_error("wrong static");
            ++reads;
            return changeTo;
        }
        return native;''')
    h.write_bytes(text.encode())
    (d/'main.cpp').write_bytes((R/'pinpoint.cpp').read_bytes())
    return build20.build(d/'main.cpp',exe,*opts)
def encmove(m):
    z=chess.Move.from_uci(m)
    return (z.from_square*64+z.to_square)*8+((z.promotion-1) if z.promotion else 0)
def valid(p,line):
    b=board(p)
    for m in line:b.push_uci(m)
def closed():
    match={}
    for name in obj('verification/local-values.json')['index']:
        for q in read(R/'verification/local'/name):
            match[q['a'],q['i'],q['producer'],q['slot']]=q
    return match
def checkresponse(r,local,reference,q):
    p=history(q['a'],q['i']);p0=q['pv']
    true=q['cp'];sgn=(-1)**len(p0)
    vals=r['values']
    for y,n,v,line in vals:
        assert v>0 and len(line)>0
        valid(p,line)
    z=vals[0]
    assert z[0]==reference['score']
    low,high=sorted((vals[1][0],vals[2][0]))
    assert low==high or (vals[2][0]-vals[1][0])*sgn>0
    def pred(t):return min(high,max(low,t*sgn))
    assert z[0]==pred(true)
    for w in vals[1:]:
        if w[0]!=z[0]:
            assert w[1]>0 and z[1]>0
            if w[3][0]!=z[3][0]:
                assert p0[0] in (w[3][0],z[3][0])
    has=q['labels'][0] and q['labels'][0]['mate'] is None
    if has:
        assert len(vals)==4
        y=q['labels'][0]['cp']
        assert vals[-1][0]==pred(y)
        if local:
            assert local['pv']==p0
            j=movers.index(q['producer'])
            best=max((x[j] for k,x in local['branches'].items() if k!='.'),default=-32000)
            if max(true,best)==max(y,best):assert vals[-1][0]==z[0]
    else:assert len(vals)==3
def compute(force):
    scores=closed()
    union=st.unpack_union()
    ids={}
    for a in ('test','rep'):
        for r in st.blocks.read(st.sets(a,0)):
            arm=next(g for g in r['arms'] if g['d']==4)
            for k in st.PLAY:ids[a,r['i'],k]=arm['final'][k+'-none']
    builds={k:program(k) for k in st.PLAY}
    put('verification/occurrence-code.json',builds)
    rows=[q for q in union if q['a'] in ('test','rep') and q['producer'] in st.PLAY]
    data=groups(rows,lambda q:(q['a'],q['i']//25*25))
    assert len(ids)==1200 and len(data)==16
    charged=Counter()
    index={}
    with ExitStack() as stack:
        engines={}
        for k in st.PLAY:
            opts=[]
            if k!='H':
                f=st.file('f00',k);opts=[f,model(f).id]
            client=sp.Popen([executable(k),*opts],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
            def release(c=client):
                c.stdin.close()
                assert c.wait(15)==0
            stack.callback(release)
            engines[k]=client
        for (a,n),g in sorted(data.items()):
            f=dest/f'{a}-{n:03d}.z'
            if force or not f.exists():
                results=[]
                for q in g:
                    y=q['labels'][0]
                    probe=y['cp'] if y and y['mate'] is None else 32767
                    h=history(a,q['i'])
                    assert board(h+q['pv']).fen()==q['fen']
                    send=[q['cp'],probe,len(q['pv']),*map(encmove,q['pv']),*h]
                    c=engines[q['producer']]
                    c.stdin.write(' '.join(map(str,send))+'\n');c.stdin.flush()
                    msg=c.stdout.readline()
                    assert msg,(a,q['i'],q['producer'],q['pv'])
                    results.append(dict(a=a,i=q['i'],producer=q['producer'],pv=q['pv'],slot=q['slot'],values=json.loads(msg)))
            else:results=read(f)
            for r,q in zip(results,g,strict=True):
                k=q['producer'];x=a,q['i'],k;tag=x+(q['slot'],)
                assert (r['a'],r['i'],r['producer'],r['slot'])==tag
                ref=ids[x];count,cp,pv=ref['leaves'][q['slot']]
                charged[x]+=count
                assert (count,cp,pv)==(q['count'],q['cp'],q['pv']) and r['pv']==pv
                checkresponse(r,scores.get(tag),ref,q)
            put(f,zlib.compress(enc(results),8))
            index[f.name]=dict(sha=sha(f),n=len(g),calls=sum(len(r['values']) for r in results))
            print(f.name,len(g),index[f.name]['calls'],flush=True)
    assert all(charged[k]==v['evals'] for k,v in ids.items())
    put('verification/occurrence.json',dict(index=index,events=sum(charged.values())))
    print('PASS original paid events',sum(charged.values()),'samples',len(rows),'exact solutions',sum(r['calls'] for r in index.values()),flush=True)
if __name__=='__main__':
    guard(False);pin(0)
    assert sys.argv[1:] in (['audit'],['rebuild'])
    compute(sys.argv[1]=='rebuild')
