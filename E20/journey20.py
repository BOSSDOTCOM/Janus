"""Opening the black box from an admitted game to a gradient, model and computation.
This is an audit in a separate executable. It never contributes parameters for play.
"""
from fit20 import *
from formats import NeuralClient,structrow
from launch20 import bundle
W=64
bias=768*W
head=bias+W
intercept=head+W*2
size=intercept+1

def draw(seed,n):
    """Independent initialization and shuffle using an unbounded integer and explicit masks."""
    s=seed
    def random_word():
        nonlocal s
        s^=(s<<13)&(2**64-1)
        s^=s>>7
        s^=(s<<17)&(2**64-1)
        return s>>32
    def F(x):return struct.unpack('f',struct.pack('f',x))[0]
    def symmetric(r):return F(((random_word()//256)*2**-23-1)*F(r))
    init=[symmetric(.047) for i in range(bias)]
    init.extend(F(F(.24)+symmetric(.06)) for i in range(W))
    init.extend(symmetric(.11) for i in range(W*2))
    init.append(0.)
    p=list(range(n))
    for last in range(n-1,0,-1):
        index=random_word()%(last+1)
        p[last],p[index]=p[index],p[last]
    return init,p[:512]

def first_step(folder,trained,source):
    original=(R/'train.cpp').read_bytes().decode()
    def insert(k,s):
        nonlocal original
        assert original.count(k)==1
        original=original.replace(k,s)
    insert('grad+=model.update(lr,decay);','''
            ofstream witness(out+".probe",ios::binary);
            auto take=[&](auto& group){witness.write((char*)group.data(),4*group.size());};
            witness.write((char*)order.data(),n*4);
            take(model.w);
            take(model.g);
            grad+=model.update(lr,decay);
            take(model.m);
            take(model.v);
            take(model.w);
            witness.close();ensure(bool(witness));return;
    ''')
    probe=folder/'probe.cpp';probe.write_bytes(original.encode())
    program=folder/'probe.exe'
    binary=build(probe,program)
    sp.run([program,source,source,str(trained['seed']),'64','1',str(trained['examples']),'12','512',
            str(trained['rate']),'.05',folder/'audit'],check=True)
    data=(folder/'audit.probe').read_bytes()
    assert len(data)==(512+size*5)*4
    return binary,list(struct.unpack_from('<512i',data)),[list(t) for t in struct.iter_unpack('<%df'%size,data[2048:])]

def origin(fit,index,packed):
    # Count admissible examples again from the analyst byte stream rather than trust an index.
    q=iter(replay(fit));query=0;ok=0
    for g in records(fit):
        b=chess.Board()
        for n,m in enumerate(g['moves'],1):
            b.push_uci(m)
            if n not in g['indices']:continue
            r,us=next(q)
            if not r['n']:
                assert r['d']==0 and r['cp']==32767 and r['pv']==['a1a1']
                query+=1
                continue
            t=b.copy()
            for v in r['pv']:t.push_uci(v)
            noisy=b.is_capture(mv:=chess.Move.from_uci(r['pv'][0])) or mv.promotion
            if not (r['d']==0 or noisy or b.is_check() or r['mate'] or abs(r['cp'])>1500):
                if ok==index:
                    assert structrow(b,r['cp'])==packed
                    assert r['pv'] and r['d'] and r['n']
                    block=chunk(fit)/('%04d'%(query//BATCH))
                    assert sha(block/'records.z')==obj(block/'done.json')['sha']
                    rec=dict(id=g['game'],month=g['month'],ply=n,path=g['moves'][:n],
                             fen=b.fen(),result=g['result'],question=query,teacher=r,us=us,source=sha(book(fit)),
                             row=ok,part=query//BATCH,offset=query%BATCH,labelBlock=sha(block/'records.z'),
                             rowSHA=hashlib.sha256(packed).hexdigest())
                    return rec,b
                ok+=1
            query+=1
    raise AssertionError(index)
def backward(packet,init,g):
    # Float64 independent reconstruction from a mover objective, with both board views.
    z=struct.unpack('<32Hhh4B16h',packet)
    def flip(i):
        f,r=i%8,(i//8)%8
        return (i//64+6)%12*64+(7-r)*8+f
    ids=z[:z[34]]
    sides=[ids,list(map(flip,ids))]
    if z[35]:sides.reverse()
    y=z[33]/200+init[-1]
    sums=[[init[bias+i]+math.fsum(init[W*r+i] for r in rows) for i in range(W)] for rows in sides]
    for c,values in enumerate(sums):
        y+=math.fsum(init[head+W*c+i]*max(0,min(1,x))**2 for i,x in enumerate(values))
    s=1/(1+math.exp(-y))
    target=1/(1+math.exp(-z[32]/200))
    d=2/512*(s-target)*s*(1-s)
    g[-1]+=d
    for c,(rows,values) in enumerate(zip(sides,sums,strict=True)):
        for i,x in enumerate(values):
            j=head+W*c+i
            g[j]+=d*max(0,min(1,x))**2
            if 0<x<1:
                t=2*d*x*init[j]
                g[bias+i]+=t
                for r in rows:g[W*r+i]+=t
    return dict(initialCP=y*200,target=target,prob=s,contribution=d,labels=z[32])
def analyze(record,seed,source,fit):
    folder=O/'journey';folder.mkdir(exist_ok=True,parents=True)
    binary,order,(original,g,m,v,w)=first_step(folder,record,source)
    init,expect=draw(seed,record['examples'])
    assert order==expect and init==original
    j=min(order)
    full=[0.]*size
    one=[0.]*size
    with source.open('rb') as stream:
        for idx in order:
            stream.seek(idx*104)
            row=stream.read(104)
            backward(row,init,full)
            if idx==j:
                rec,b=origin(fit,j,row)
                selected=backward(row,init,one)
    error=max(abs(x-y) for x,y in zip(full,g,strict=True))
    assert error<5e-8,error
    # Independent first-step bias correction in real arithmetic, supplied with actual binary32 gradients.
    err=Counter()
    idx=max(range(bias),key=lambda i:abs(one[i]))
    assert one[idx]!=0
    for i,t in enumerate(g):
        lr=.002 if i<head else .006
        decay=.05 if i<bias or head<=i<intercept else 0
        new=init[i]*(1-decay*lr)-lr*t/(abs(t)+1.e-8)
        err['m']=max(err['m'],abs(m[i]-.1*t))
        err['v']=max(err['v'],abs(v[i]-.001*t*t))
        err['step']=max(err['step'],abs(w[i]-new))
    assert err['m']<1.e-8 and err['v']<1.e-10 and err['step']<3.e-7,err
    x=dict(slot=order.index(j),indices=order,init=selected,probe=binary,maxGradient=error,maxUpdate=dict(err),
           parameter=idx,feature=idx//W,unit=idx%W,contribution=one[idx],gradient=g[idx],m=m[idx],v=v[idx],before=init[idx],after=w[idx])
    return rec,x,b

def trace(fit):
    pin(0)
    assert fit in ('f00','pilot0')
    if fit=='f00':assert (R/'lock-evidence.json').exists()
    exe,p,id=bundle(fit,'Neural',True)
    p=Path(p)
    training=obj(p.parent/'done.json')
    stream=O/(fit+'.train')
    assert sha(stream)==obj('derived/'+fit+'.json')['hashes']['train']
    rec,x,b=analyze(training,training['seed'],stream,fit)
    net=model(p)
    param=x['parameter']
    final=floats((p.parent/'reference.bin').read_bytes())[param]
    fixed=net.table[param//64][param%64]
    assert abs(final*1024-fixed)<=.50001
    x.update(final=final,fixed=fixed)
    ev,acc=net.run(b)
    lines=[]
    for native in [False,True]:
        e,p2,d=bundle(fit,'Neural',native)
        assert Path(p2)==p and id==d
        with NeuralClient(e,p) as c:lines.append(sig(ask(c,rec['path'],'depth 4')))
    assert lines[0]==lines[1]
    q=dict(fit=fit,training=sha(p.parent/'done.json'),stream=sha(stream),model=sha(p),payload=id,
           source=rec,step=x,score=ev,accumulators=acc,witness=lines[0])
    put('verification/path-'+fit+'.json',q)
    print('PASS',fit,rec['id'],rec['ply'],rec['row'],x['slot'],x['maxGradient'],x['maxUpdate'],q['witness'][0],flush=True)
if __name__=='__main__':trace(sys.argv[1])
