"""Disjoint physical learners. No teacher answers from other jobs."""
from rules19 import *
from train import Stream,request
arms=['Shallow','Fresh','Revisit']
def ticket(task,a,k):return R/f'physical/{task}/{a}-{k}.jsonl'
def ledger19(task,a,k):return lines19(ticket(task,a,k))
def unpack(task,a,k):
 rows=[];fs=[]
 for e in ledger19(task,a,k):
    if e['event']=='screen':rows.append(dict(i=e['i'],r=e['r'],answers=[]))
    if e['event']=='result':rows[-1]['extra']=e['data']
    if e['event']=='answer':rows[-1]['answers'].append(e['value'])
    if e['event']=='label':
        z=rows[-1];b=z.get('extra',z['r'])['B']
        z.update(ok=e['ok'],target=e['y'],B=b)
    if e['event']=='fit':fs.append(e)
 return rows,fs
def timed(task,a,k,cpu):
 pin(cpu)
 log=Stream(ticket(task,a,k))
 log.log('begin',task=task,a=a,k=k,cpu=cpu,utc=stamp())
 sample=book19(a);bank=0.;data=[];i=0
 challenger=k not in arms[:2]
 if challenger:
    policy=read19('winner.json')['policy'] if k=='Revisit' else k
    model=read19('policy.json')['model'];rng=random.Random(19121)
    limits=read19('prices.json')
    log.log('policy',name=policy,limits=limits)
 fixed=task=='fixed'
 with ExitStack() as s,teacher() as e:
    c=client19(s,'H')
    log.log('ready',teacher=e.id,settings=[1,16])
    for deadline in ([0] if fixed else [20000] if task=='validation' else [15000,30000,60000]):
        stop=deadline-650
        while i<len(sample) and (fixed or log.t()<stop):
            log.log('inspect',i=i,cut=stop)
            r=collect.screen(c,sample[i])
            log.log('screen',i=i,r=r)
            if r['reason']=='ok':
                start=log.t();B=r['B']
                skip=k!='Shallow' and zero(B)
                if challenger:bank-=log.t()-start
                ask=not skip
                if skip:
                    if challenger:
                        t=log.t();bank+=limits['credit']
                        do=bank>=limits['reserve']
                        log.log('bank',i=i,balance=bank,probe=do,start=t)
                        if do:
                            x=None;u=None
                            if policy not in policies[:2]:
                                log.log('runner',i=i)
                                observation=observe(c,r,model['width']);x=observation['x']
                                log.log('facts',i=i,data=observation)
                            if policy=='Random':u=rng.random()
                            act=choose(policy,x,model,u)
                            log.log('action',i=i,u=u,act=act)
                            if act:
                                res=deep(c,r);B=res['B']
                                log.log('result',i=i,data=res)
                                ask=bool(B and not zero(B))
                    else:log.log('omit',i=i)
                if ask:
                    answers=request(log,e,i,r,12000)
                    ok,y=target('Shallow',answers,None)
                    log.log('label',i=i,ok=ok,y=y)
                    data.append(dict(ok=ok,target=y,B=B))
                if skip and challenger:
                    # Padding for the accounting record itself. Separate actual total cap.
                    debit=log.t()-t+limits['pad']
                    bank-=debit
                    log.log('debit',i=i,debit=debit,left=bank)
            i+=1
        used=log.t();w=collect.fit(data)
        log.log('fit',n=i,retained=sum(u['ok'] for u in data),w=w,at=used,deadline=deadline,exhaust=i==len(sample),bank=bank)
        finish=log.t()
        log.log('saved',finish=finish)
        if not fixed:assert log.t()<deadline and i<len(sample)
 log.log('closed',utc=stamp());log.handle.close()
def plan(task):
 if task=='fixed':
    return [[[task,'p%02d'%(4*h+j),arms[(j+h+u)%2],2*j+2] for j in range(4)] for h in range(3) for u in range(2)]
 if task=='validation':
    order=policies[:];random.Random(1944).shuffle(order)
    return [[[task,'v1',p,2],[task,'v2',q,6]] for p,q in zip(order,order[::-1])]
 order=read19('selection.json')['fits'][:];random.Random(1947).shuffle(order)
 out=[]
 for u in range(3):
    for h in range(6):
        out.append([[task,order[4*h+j],arms[(j+h+(1 if h<3 else -1)*u)%3],2*((j+u)%4+1)] for j in range(4)])
 return out
def launch(task):
 for i,wave in enumerate(plan(task)):
    cmds=[p for p in wave if not ticket(*p[:3]).exists()]
    for p in wave:
        if p not in cmds:assert ledger19(*p[:3])[-1]['event']=='closed'
    if not cmds:continue
    print(stamp(),'begin',i+1,cmds,flush=True);t=now()
    jobs=[sp.Popen([sys.executable,'-B',__file__,'unit',*map(str,p)]) for p in cmds]
    rc=[j.wait() for j in jobs];assert not any(rc),rc
    print(stamp(),'finished',i+1,round(now()-t,3),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='unit':timed(*sys.argv[2:5],int(sys.argv[5]))
 else:launch(sys.argv[1])
