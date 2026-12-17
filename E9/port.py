import subprocess as sp,sys,csv,hashlib,statistics
from pathlib import Path
assert __debug__
out=Path('../out/e9')
out.mkdir(parents=True,exist_ok=True)
def compile(name,src,args):
 exe=out/(name+'.exe')
 sp.run(['clang++','-O3','-std=c++20','-I../engine',*args,src,'-o',exe],check=True)
 print(name,exe.stat().st_size,hashlib.sha256(exe.read_bytes()).hexdigest(),flush=True)
 return exe
def read(name):
 with open(name) as f:return list(csv.DictReader(f))
paths={}
for arm in ['test','replica','stress','train']:
 for row in Path(('' if arm!='train' else '../E8/')+'data/'+arm+'.txt').read_text().splitlines():
    group,k,fen,path=row.split('|');paths[k]=path
if 'time' not in sys.argv:
 inputs=[];answers=[]
 for f in ['stress4']+[arm+tag for arm in ['test','replica'] for tag in ['4','5','6','alt','q0','q2']]:
    for r in read('raw/'+f+'.csv'):
        if r['method']=='8':
            inputs.append(' '.join([r[x] for x in ('game','d','qdepth','eval')]+[paths[r['game']]]))
            answers.append(' '.join(r[x] for x in ('game','value','n','pv')))
 for flags in [['-DCORE_PORTABLE'],['-march=native']]:
    exe=compile('port','port.cpp',flags)
    result=sp.check_output([exe],input='\n'.join(inputs)+'\n',text=True,timeout=160).splitlines()
    assert len(result)==len(answers)
    for i,(a,b) in enumerate(zip(result,answers)):assert a.strip()==b.strip(),(i,a,b)
    print(flags,len(result),'verified',flush=True)
    cli=compile('janus-proof','../engine/prove.cpp',flags)
    print(sp.check_output([cli,'4','r3k2r/pppqbppp/2npbn2/1B2p1B1/4P3/P2P3P/1PP2PP1/RN1QK1NR w KQkq - 5 8'],text=True))
else:
 train={}
 for row in read('survey/train5.csv'):train.setdefault(row['game'],{})[row['method']]=row
 stdin=''.join(' '.join([g,r['0']['value'],r['0']['n'],r['8']['n'],paths[g]])+'\n' for g,r in list(train.items())[:32])
 for i,flags in enumerate([[],['-falign-functions=64','-falign-loops=32']]):
    exe=compile('compact'+str(i),'port.cpp',['-DCOMPARE','-march=native',*flags])
    f=f'raw/compact{i}.csv'
    with open(f,'xb') as t:sp.run([exe],input=stdin.encode(),stdout=t,check=True,timeout=120)
    data=read(f)
    for kind in ('AA','AB'):
        pairs=[[sum(int(x['ns']) for x in data if x['round']==str(j) and x['kind']==kind and x['label']==l)/2e6 for l in 'AB'] for j in range(4)]
        changes=[100*(1-b/a) for a,b in pairs]
        print(i,kind,*map(statistics.median,zip(*pairs)),statistics.median(changes),statistics.median(map(abs,changes)),flush=True)
