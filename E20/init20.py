"""Supplementary zero-search worker audit. Independent fixtures. No timing in reconstruction."""
from build20 import build,generate,replace
from util20 import *
import build15,shutil
from contexts import View,file
from formats import model
from random import Random
from statistics import fmean, median

work=O/'init20'
archive=R/'verification/initial'
arms=['H','Additive','Neural','Repeat','Refresh']
labels=[a+'-'+b for a in arms for b in ('native','x64')]
def paths():
    rng=Random(758210668)
    rows=[]
    for j in range(6):
        for depth in [17,26,55,84]*2:
            while True:
                b=chess.Board()
                for i in range(depth):
                    opts=sorted(m.uci() for m in b.legal_moves)
                    if not opts:break
                    b.push_uci(rng.choice(opts))
                if len(b.move_stack)==depth and not b.is_game_over(claim_draw=True):break
            moves=[x.uci() for x in b.move_stack]
            order=rng.sample(labels,len(labels))
            rows.append(dict(id=len(rows),depth=depth,moves=moves,ord=order))
    assert len({board(r['moves']).fen() for r in rows})==48
    return rows
def key(label):
    a=label.split('-')[0]
    return a if a in ('H','Additive') else 'Neural'
def binary(name):
    return work/name/'init.exe'
def args(name):
    z=[binary(name)]
    if key(name)!='H':
        p=file('f00',key(name))
        z.extend([p,model(p).id])
    return z
def compile():
    digests={}
    for name in labels:
        if name.startswith('Repeat'):
            digests[name]=digests[name.replace('Repeat','Neural')]
            continue
        cls=key(name)
        d=work/name
        d.mkdir(exist_ok=True,parents=True)
        flags=[]
        if cls=='H':build15.emit(d,build15.prior)
        else:
            generate(d,'net' if cls=='Neural' else 'add')
            flags=['-DHAS_WEIGHTS','-DBUCKETS=1','-lbcrypt']
            if cls=='Neural':flags+=['-DWIDTH=64','-DEXACT_INPUT','-DPOLICY='+str(int('Refresh' not in name)),'-Wno-unused-parameter']
            else:flags+=['-DTERMS=1']
        h=d/'play.h'
        src=h.read_bytes().decode()
        code='eval.get(path[0].b,0)' if cls=='Neural' else 'eval(path[0].b)'
        check='int probe20(){if(cache.size()!=4092||path[0].b!=job.past.back().b)throw std::logic_error("job");return '+code+';}\n    '
        h.write_bytes(replace(src,'explicit Worker(Job& j)',check+'explicit Worker(Job& j)').encode())
        shutil.copyfile(R/'init20.cpp',d/'init.cpp')
        digests[name]=build(d/'init.cpp',binary(name),*flags,portable=name.endswith('x64'))
    return digests
def command(name):
    return args(name.replace('Repeat','Neural'))
def player(stack,name,expected):
    line=command(name)
    assert sha(line[0])==expected['executables'][name]
    p=sp.Popen(line,text=True,stdin=sp.PIPE,stdout=sp.PIPE)
    def close():
        p.stdin.close()
        assert p.wait(6)==0
    stack.callback(close)
    x=json.loads(p.stdout.readline())
    assert x[0]==(91072 if key(name)=='Neural' else 74008) and x[1]==16 and x[-2:]==[512,16384]
    return p,x
def send(p,moves,mode=0):
    p.stdin.write(str(mode)+' '+' '.join(moves)+'\n')
    p.stdin.flush()
    return json.loads(p.stdout.readline())
def checks(test):
    path=work/'invalid.jn'
    row=bytearray(file('f00','Neural').read_bytes())
    row[-70]^=8
    path.write_bytes(row)
    e,src,id=command('Neural-native')
    bad=sp.run([e,path,id],input='',capture_output=True,text=True)
    assert bad.returncode==2 and bad.stderr.strip()
    receipt={'invalid':bad.stderr.strip(),'columns':{},'roots':[]}
    ref=View('f00')
    with ExitStack() as stack:
        players={}
        for k in labels:
            players[k],receipt['columns'][k]=player(stack,k,test)
        for root in paths():
            expect=ref.all(board(root['moves']))
            for k,p in players.items():
                assert send(p,root['moves'])==[expect[key(k)]]
            receipt['roots'].append(expect)
    return receipt
def plan():
    pin(0)
    inputs=['RootScope.md','init20.py','init20.cpp','anchor.json','lock-evidence.json','build20.py','net.h','linear.h']
    z={'files':{k:sha(R/k) for k in inputs},'executables':compile(),'positions':paths(),
        'models':{k:sha(file('f00',k)) for k in ('Neural','Additive')}}
    z['control']=checks(z)
    put(archive/'plan.json',z)
    print('PASS separate zero-search builds and independent positions',len(z['positions']),len(z['executables']),z['control']['invalid'],sha(archive/'plan.json'))
def verify(j,z,m):
    assert j['block']==m and j['plan']==sha(archive/'plan.json') and j['wall']>=0 and j['pid']>0
    for i,item in enumerate(j['data']):
        a=m*8+i
        assert item['i']==a
        seq=z['positions'][a]['ord']
        assert [x[0] for x in item['samples']]==seq+seq[::-1]
        for k,r in item['samples']:
            assert r[0]==z['control']['roots'][a][key(k)] and len(r)==4
            assert all(len(v)==3 and min(v)>0 for v in r[1:3])
            assert (r[3]>0)==k.startswith(('Neural','Repeat'))
    assert len(j['data'])==8
def collect():
    # A fresh Git HEAD is required for the separate setup protocol.
    pin(4)
    assert (R/'verification/witness.json').exists()
    z=obj(archive/'plan.json')
    at=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
    for k,h in list(z['files'].items())+[('verification/initial/plan.json',sha(archive/'plan.json'))]:
        assert sha(R/k)==h
        if k in ('RootScope.md','init20.py','init20.cpp','verification/initial/plan.json'):
            assert sp.check_output(['git','show',at+':E20/'+k])==(R/k).read_bytes()
    for k,t in z['models'].items():assert sha(file('f00',k))==t
    begin=clock()
    if not all(command(k)[0].exists() for k in labels):raise RuntimeError('generate executable set before measurement')
    todo=[]
    for m in range(6):
        target=archive/f'block-{m}.json'
        if target.exists():verify(obj(target),z,m)
        else:todo.append(m)
    if not todo:
        print('all worker blocks closed')
        return
    assert not list(archive.glob('*.part'))
    with ExitStack() as stack:
        c={}
        for k in labels:
            c[k],h=player(stack,k,z)
            assert h==z['control']['columns'][k]
            send(c[k],['c2c4','b7b6','g1f3'],1)
        for m in todo:
            started=clock()
            tag=archive/f'block-{m}.part'
            a=dict(block=m,plan=sha(archive/'plan.json'),at=at,pid=os.getpid(),time=utc(),data=[])
            with tag.open('xb') as p:
                p.write(enc(a)+b'\n');p.flush()
                for i in range(8*m,8*m+8):
                    row=z['positions'][i]
                    obj0={'i':i,'samples':[]}
                    for turn,order in enumerate((row['ord'],row['ord'][::-1]),1):
                        for k in order:
                            assert clock()-begin<120
                            q=send(c[k],row['moves'],turn)
                            p.write(enc([i,k,q])+b'\n');p.flush()
                            obj0['samples'].append([k,q])
                    a['data'].append(obj0)
            a.update(end=utc(),wall=clock()-started,raw=sha(tag))
            verify(a,z,m)
            tag.rename(archive/f'block-{m}.raw')
            put(archive/f'block-{m}.json',a)
            print('closed setup-only block',m,a['end'],a['wall'],flush=True)
    print('PASS collection wall',clock()-begin)
def verify_all():
    pin(0)
    z=obj(archive/'plan.json')
    data=defaultdict(list)
    walls=[]
    for m in range(6):
        j=obj(archive/f'block-{m}.json')
        verify(j,z,m)
        b=archive/f'block-{m}.raw'
        assert sha(b)==j['raw']
        assert [json.loads(line) for line in b.read_bytes().splitlines()[1:]]==[[v['i'],k,q] for v in j['data'] for k,q in v['samples']]
        walls.append(j['wall'])
        for v in j['data']:
            for seq,(k,row) in enumerate(v['samples']):
                on,off=(row[1],row[2]) if seq<10 else (row[2],row[1])
                data[k].append([*(s/512 for s in on+off),row[3]/16384])
    def stats0(v):
        def means(xs):return list(map(fmean,zip(*xs)))
        return {'mean':means(v),'median':list(map(median,zip(*v))),'first':means(v[::2]),'second':means(v[1::2])}
    assert list(sorted(data))==sorted(labels) and all(len(x)==96 for x in data.values())
    results={k:stats0(data[k]) for k in labels}
    put('results/setup.json',dict(measures=results,blockWall=walls))
    for k in labels:print(k,*[round(f,2) for f in results[k]['mean']])
    print('PASS 48 setups per arm x 2 rotations, sum of block seconds',sum(walls))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        assert arg in ('plan','collect','verify_all')
        globals()[arg]()
