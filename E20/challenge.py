"""E20 preflight adversaries. All flawed variants are scratch-only."""
from parity import *
from build20 import replace,generate
def legal(c,u,go):
 r=c.query('fen '+u,go);validate(chess.Board(u),r);return r
def score(r):
 v=r['iters'][-1];return v['kind'],v['score']
def stress_queries(exes,path,n=12,stops=True):
 history=[z['moves'] for z in obj('../E19/books/dev.json')['records_selected'][:n]]
 out=[];sign=[]
 with ExitStack() as s:
    cs=[s.enter_context(NeuralClient(f,path)) for f in exes]
    for c in cs:c.set(Diagnostics='true')
    def compare(q):
        v=[sig(r)+[r[key] for key in ['total','completed','evals','qnodes','probes','hits','writes','replay','retries']] for r in q]
        assert all(t==v[0] for t in v),v[0:2]
        return v[0]
    for i,p in enumerate(history):
        for limit in ['depth '+str(4 if i<3 else 3),'nodes '+str(18419+i*991)]:
            a=[ask(c,p,limit) for c in cs]
            v=compare(a)
            for it in a[0]['iters']:
                if it['kind']!='cp':continue
                z=board(p+it['pv'])
                if not z.is_game_over(claim_draw=True):
                    cp=cs[0].model.run(z)[0]
                    assert cp*(-1 if len(it['pv'])%2 else 1)==it['score']
            out.append(v)
        if i<4 and stops:
            for c in cs:
                c.send('go infinite');c.send('isready');c.until('readyok')
                if i%2:time.sleep(.003)
                c.send('stop');ans=c.until('bestmove')[-1].split()[1]
                assert board(p).parse_uci(ans)
                c.send('ucinewgame');c.ready()
            assert compare([ask(c,p,'depth 4' if i<3 else 'depth 3') for c in cs])==out[-2]
    fixtures=['7k/8/8/8/8/8/P7/6K1 w - - 0 1','7k/8/8/8/8/8/P7/6K1 b - - 0 1',
    'k7/8/8/8/8/8/8/5RK1 w - - 99 1','r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1','4k3/8/8/2Pp4/8/8/8/3K4 w - d6 0 20']
    for i,x in enumerate(fixtures):
        sign.append(compare([legal(c,x,'depth '+str(8 if i<2 else 48 if i==2 else 4)) for c in cs]))
    for p in ['g1f3 g8f6 f3g1 f6g8 '.split()*2,'g1f3 g8f6 f3g1 f6g8'.split(),[],*history[:3]]:
        v=[]
        for cap,m in [(0,'Strict'),(1,'Conditional'),(4092,'Strict'),(4092,'Conditional')]:
            for c in cs:c.set(Entries=cap,Memory=m)
            obs=[ask(c,p,'depth 4') for c in cs];compare(obs)
            v.append(score(obs[0]))
        assert len(set(v))==1
        if len(p)==8:assert v[0]==('cp',0)
    return dict(cases=len(out)+len(sign),sum_hits=sum(v[-4] for v in out),signatures=hashlib.sha256(enc([out,sign])).hexdigest())
def corrupt(e,p):
 path=O/'defect.jn'
 x=p.read_bytes()
 h=list(struct.unpack('<12i',x[:48]))
 codes={}
 def fails(k,data,extra=[]):
    path.write_bytes(data)
    run=sp.run([e,path,*extra],input=b'uci\nquit\n',capture_output=True,timeout=12)
    assert run.returncode and b'uciok' not in run.stdout,k
    codes[k]=[run.returncode,run.stderr.decode().strip()]
 def seal(q):return q+hashlib.sha256(q).hexdigest().encode()
 assert sp.run([e,O/'nonexistent.jn'],capture_output=True).returncode==2
 fails('truncated',x[:-1]);fails('appended',x+b'x');fails('digest',x[:55]+bytes([x[55]^8])+x[56:])
 fails('weight overflow',seal(x[:48]+b'\xff\x7f'+x[50:-64]))
 fails('expected other',x,['0'*64])
 for i in [1,2,3,5,6,7,8,9,10,11]:
    y=h[:];y[i]+=100000
    fails('field'+str(i),seal(struct.pack('<12i',*y)+x[48:-64]))
 return codes
def mutations(path):
 c=O/'mutants';c.mkdir(exist_ok=True)
 cpp=(R/'parity.cpp').read_text().replace('#include "linear.h"','')
 cpp=replace(cpp,'int main(int argc,char** argv){','int check(int argc,char** argv){')
 cpp=cpp[:cpp.rfind('}')]+'''return 0;}
int main(int n,char** v){try{return check(n,v);}catch(const std::exception& e){std::cerr<<e.what();return 3;}}
'''
 (c/'test.cpp').write_text(replace(cpp,'State t;','static State t{};'))
 a=corpus(3)
 x=Model(path);assert x.b==4
 raw='\n'.join(s for s,b in a)+'\n'
 reports={}
 for name,orig,error in [('correct','void step','void step'),
   ('perspective','a[a^stm]','a[1^a^stm]'),
   ('stale sibling','int c=b.side;','if(m.from==6)return;int c=b.side;'),
   ('missing castle','if(m.special==2)','if(false)'),
   ('missed king region','if(g!=bucket(b,p))','if(false)'),
   ('rounding','(z<0?-32768:32768)','0')]:
    (c/'net.h').write_text(replace((R/'net.h').read_text(),orig,error))
    e=c/'parity.exe';build(c/'test.cpp',e,'-lbcrypt')
    r=sp.run([e,str(x.w),'4',path,'all'],input=raw,capture_output=True,text=True)
    reports[name]=[r.returncode,r.stderr.strip()]
    assert r.returncode==(0 if name=='correct' else 3),reports
 return reports
def collision(path):
 x=Model(path);d=O/'collide'
 generate(d)
 h=(d/'play.h').read_text()
 h=replace(h,'frame.hash%cache.size()','0').replace('hash>>55','hash>>55 & 0')
 trials=[]
 for fault in [False,True]:
    s=replace(h,'int j=0;','return true;int j=0;') if fault else h
    (d/'play.h').write_text(s);e=d/'test.exe'
    build(d/'uci.cpp',e,f'-DWIDTH={x.w}',f'-DBUCKETS={x.b}','-DPOLICY=1','-lbcrypt')
    count=0
    with NeuralClient(e,path) as c:
        for z in obj('../E19/books/dev.json')['records_selected'][:12]:
            c.set(Entries=0)
            r=ask(c,z['moves'],'depth 4')
            c.set(Entries=1)
            try:
                u=ask(c,z['moves'],'depth 4')
                if score(u)!=score(r):count+=1
            except AssertionError:
                if not fault:raise
                count+=1
    assert bool(count)==fault,(fault,count)
    trials.append(count)
 return trials
def run():
 pin(0)
 # Labeled with the old smoke inputs, independent of the developmental selection stream.
 small=O/'fixture.bin';p=O/'trialK'
 r,m,f=runfit('old','N64K',3224,.002,10,p,source=small,valid=small)
 tr=static_test(corpus(),m,True)
 print('K state',tr,flush=True)
 executables=[neural(64,4,i) for i in [0,1,2,3,4]]+[neural(64,4,portable=True)]
 q=stress_queries(executables,m)
 print('search',q,flush=True)
 bad=corrupt(executables[1],m)
 proof=collision(m);print('collision',proof,flush=True)
 faults=mutations(m);print('mutations',faults,flush=True)
 put('checks/adversary.json',dict(model=sha(m),state=tr,search=q,corrupt=bad,forced=proof,faults=faults))
if __name__=='__main__':run()
