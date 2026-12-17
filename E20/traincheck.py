"""Independent Python calculus against compiled gradient; old smoke games only."""
from formats import *
from examples import compile_rows
def floats(x):return list(struct.unpack('<%df'%(len(x)//4),x))
def sigm(x):return 1/(1+math.exp(-x))
def check_grad(buckets,W,pts,q):
 L=(768*(1 if buckets==1 else 5)+3)*W+1
 assert len(q)==L*2
 par=q[:L];g=q[L:]
 def calculate(w):
    gg=[0.]*L;loss=0;zero=0
    for b,cp in pts:
        wx=list(rows(b,buckets))[::1 if b.turn else -1]
        py=[]
        zz=material(b)/200+w[-1]
        for role,ids in enumerate(wx):
            hidden=[w[L-1-3*W+j] for j in range(W)]
            for k in ids:
                for j in range(W):
                    hidden[j]+=w[(k%768)*W+j]
                    if buckets>1:hidden[j]+=w[(k+768)*W+j]*.5
            off=L-1-(2-role)*W
            zz+=sum(w[off+j]*max(0,min(1,x))**2 for j,x in enumerate(hidden))
            py.append((ids,hidden,off))
        v=sigm(zz);d=v-sigm(cp/200)
        loss+=d*d/len(pts)
        a=2*d*v*(1-v)/len(pts)
        gg[-1]+=a
        for ids,hidden,off in py:
            for j,x in enumerate(hidden):
                gg[off+j]+=a*max(0,min(1,x))**2
                if not 0<x<1:continue
                dz=2*x*a*w[off+j]
                gg[L-1-3*W+j]+=dz
                for k in ids:
                    gg[(k%768)*W+j]+=dz
                    if buckets>1:gg[(k+768)*W+j]+=.5*dz
    return loss,gg
 loss,analytic=calculate(par)
 err=max(abs(u-v) for u,v in zip(g,analytic))
 assert err<3e-7
 idx=[L-1,L-1-3*W,L-11,*sorted(range((L-1)-3*W),key=lambda i:-abs(g[i]))[:4]]
 diffs=[]
 for i in idx:
    p=par.copy()
    p[i]+=.00001;upper=calculate(p)[0];p[i]-=.00002;lower=calculate(p)[0]
    dx=(upper-lower)/.00002
    diffs.append([i,g[i],analytic[i],dx]);assert abs(dx-analytic[i])<1.e-7
 return dict(error=err,loss=loss,finite=diffs,components=L)
def audit_export(m,d):
 # Check every folded float against deployed integers.
 w=floats(d.read_bytes())
 net=Model(m)
 assert len(w)==len(net.table)*net.w+1
 def roundAway(x):
    # C++ float * int is a binary32 product, including at a half step.
    x=struct.unpack('<f',struct.pack('<f',x))[0]
    return (-1 if x<0 else 1)*math.floor(abs(x)+.5)
 for i,row in enumerate(net.table):
    for j,x in enumerate(row):assert roundAway(w[i*net.w+j]*(1600 if i>=len(net.table)-2 else 1024))==x
 assert roundAway(w[-1]*1600)==net.intercept
def run():
 pin(0)
 train=O/'train.exe';build('E20/train.cpp',train)
 pts=[(board(p),q['cp']) for p,q in obj('smoke/queries.json') if abs(q['cp'])<450][:12]
 assert len(pts)==12
 small=O/'fixture.bin';small.write_bytes(b''.join(structrow(b,c) for b,c in pts))
 report={}
 for b,w in [(1,32),(4,64)]:
    dest=O/f'grad{b}'
    args=[train,small,small,'98',str(w),str(b),'12','4','6','.002','.05',dest,'0','1','grad']
    sp.run(args,check=True)
    report[f'gradient{b}']=check_grad(b,w,pts,floats(dest.with_suffix('.grad').read_bytes()))
 def invoke(name,b,w,steps,begin=0,end=0):
    p=O/name
    c=[train,small,small,'6523',str(w),str(b),'12',str(steps),'12','.003','.04',p,str(begin),str(end or steps)]
    q=list(map(json.loads,sp.check_output(c,text=True).splitlines()))
    out=O/(name+'-'+str(end or steps))
    j=out.with_suffix('.jn')
    export(out.with_suffix('.raw'),j)
    audit_export(j,out.with_suffix('.float'))
    return q,j
 q,m=invoke('overfit',1,32,240)
 assert q[-1]['valid']<q[0]['valid']*.02 and q[-1]['valid']<.0001
 report['tiny']=dict(start=q[0]['valid'],end=q[-1]['valid'],startMAE=q[0]['mae'],endMAE=q[-1]['mae'],sha=sha(m))
 for b,w in [(1,32),(1,64),(4,64)]:
    q,m=invoke('all',b,w,11)
    invoke('restart',b,w,11,0,4);t,u=invoke('restart',b,w,11,4,11)
    assert sha(m)==sha(u) and sha(O/'all.e11')==sha(O/'restart.e11')
    x=Model(m)
    for a,c in pts:
        assert list(rows(a,b))==list(rows(a.mirror(),b))[::-1]
        assert x.run(a)[0]==x.run(a.mirror())[0]
        assert material(a)==material(a.mirror())
    report[f'resume{b}.{w}']=dict(model=sha(u),state=sha(O/'all.e11'),loss=q[-1]['valid'])
 for s in range(64):
    for c in (True,False):
        for k in range(1,7):
            b=chess.Board.empty();b.set_piece_at(s,chess.Piece(k,c))
            for p,idx in enumerate(rows(b,1)):
                n=idx[0]
                assert (n%64^(56*p),1+n//64%6,bool(1-(n//384^p)))==(s,k,c)
 report['mapping']=64*2*6*2
 put('checks/trainer.json',report)
 print(report['tiny'],report['gradient1']['error'],report['gradient4']['error'],flush=True)
if __name__=='__main__':run()
