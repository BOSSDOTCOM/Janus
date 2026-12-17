"""Pilot and shared integer verification, preserving real analyst discrepancies."""
from validation import *
from parity import *
from formats import rows
def tracefit(name,inst,base='sel'):
 x=model(inst)
 u=(R/'pilot'/inst.parent.name/'selection.bin').read_bytes()
 raws=struct.iter_unpack('<fii',u)
 meta=(O/(base+'.meta')).read_bytes()
 paths0=paths(base)
 digest=hashlib.sha256();n=0;stats0=Counter()
 first=[]; mx=0
 for i,((flt,reported,cp),p) in enumerate(zip(raws,paths0,strict=True)):
    if i%89!=17:continue
    b=board(p)
    score,_=x.run(b);assert score==reported
    rev,_=x.run(b.mirror());assert rev==reported
    mx=max(abs(flt-reported),mx)
    n+=1;digest.update(struct.pack('<ii',reported,rev))
    a,bf=rows(b,1)
    assert sorted(((k+384)%768)^56 for k in a)==bf
    for group in rows(b,4):stats0.update(group)
    if len(first)<2:first.append([i,len(p),score,flt,cp])
 return dict(n=n,covered=len(stats0),max=mx,hash=digest.hexdigest(),first=first)
def coverage(a):
 # Count actual view exposures, including deployed king-conditioned row numbers.
 t=(O/(a+'.train')).read_bytes()
 out=[]
 from formats import group
 for b in [1,4]:
    n=[0]*(768*b)
    for row in struct.iter_unpack('<32Hhh4B16h',t):
        q0=group(row[36],b)*768
        q1=group(row[37]^56,b)*768
        for id in row[:row[34]]:
            n[q0+id]+=1;n[q1+((id+384 if id<384 else id-384)^56)]+=1
    sh=hashlib.sha256(struct.pack('<%di'%len(n),*n)).hexdigest()
    out.append(dict(b=b,n=len(n),active=sum(x>0 for x in n),under50=sum(0<x<50 for x in n),counts=n,digest=sh))
 return out
def pilot():
 t=clock();pin(0)
 data={}
 for a in ['pilot0','pilot1']:
    data[a]=dict(exposures=coverage(a),test={k:tracefit(k,picked(a,k)) for k in families})
    print('player',a,[{k:x[k] for k in ['b','active','under50']} for x in data[a]['exposures']],flush=True)
 put('checks/preflight.json',data)
 print('audit',clock()-t,flush=True)
def teacher():
 pin(4)
 observations=[]
 for a in ['sel','pilot0','pilot1']:
    t=clock()
    data=[]
    with Analyst() as e:
        for i,(p,(q,us)) in enumerate(zip(paths(a),replay(a))):
            if i%17!=3:continue
            u=e.answer(position(p),3072)
            deep=e.answer(position(p),24000)
            data.append(dict(i=i,p=p,old=q,fresh=u,strong=deep))
            if len(data)==128:break
    put('checks/teacher-'+a+'.json',dict(seconds=clock()-t,data=data))
    print(a,len(data),sum(z['old']==z['fresh'] for z in data),flush=True)
if __name__=='__main__':globals()[sys.argv[1]]()
