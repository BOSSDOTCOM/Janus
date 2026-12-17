from buy19 import *
from cross19 import vice
def screen(j):
 pin(2*j+2)
 with ExitStack() as s:
    c=client19(s,'H')
    rows=[]
    for i,z in enumerate(book19('audit')):
        if i%5!=j:continue
        r=collect.screen(c,z)
        k='out' if r['reason']!='ok' else state(r) if zero(r['B']) else 'ordinary'
        rows.append(dict(i=i,r=r,k=k))
    save19('survey/%d.json'%j,rows)
def sample19():
 v=sorted([z for i in range(5) for z in read19('survey/%d.json'%i)],key=lambda z:z['i'])
 rng=random.Random(19532);out=[]
 for k,n in [('state',48),('placement',8),('distinct',16),('ordinary',18)]:
    sample=[z for z in v if z['k']==k]
    for j,z in enumerate(rng.sample(sample,min(n,len(sample)))):
        out.append(dict(z,fifth=j%3==0,enumerate=j<2,vice=j<6))
 rng.shuffle(out);save19('panel.json',out)
def probe(j):
 pin(2*j+2)
 model=read19('policy.json')['model'];policy=read19('winner.json')['policy']
 with ExitStack() as s,teacher() as e:
    c=client19(s,'H')
    for i,z in enumerate(read19('panel.json')):
        file=f'micro/{i:03}.json'
        if i%5!=j or (R/file).exists():continue
        r=z['r'];t=now()
        q=observe(c,r,model['width'])
        act=choose(policy,q['x'],model,random.Random(19327+i).random())
        probes={str(d):intervene(c,r,d,z['enumerate']) for d in ([3,4,5] if z['fifth'] else [3,4])}
        fresh=[]
        for w in r['old']:
            b=board(r['path']+w['it']['pv'][:3])
            fresh.append(dict(fen=b.fen(),repeat=b.is_repetition(2),isolated=last(c.query('fen '+b.fen(),'depth 1'))))
        analyst=independent(e,r,[12000,180000] if z['fifth'] else [12000])
        additional=[vice(board(r['path']+[u])) for u in r['moves']] if z['vice'] else []
        save19(file,dict(observe=q,selected=act,probes=probes,restart=fresh,analyst=analyst,other=additional,ms=1000*(now()-t)))
def recovered(a):
 rows=unpack('core',a,'Revisit')[0]
 return [z for z in rows if z.get('ok') and 'extra' in z]
def follow(j):
 pin(2*j+2);models=read19('models.json')|dict(H=prior);t=now()
 for k,(a,ids) in enumerate(read19('map.json').items()):
    if k%5!=j:continue
    file=f'follow/{a}.json'
    if (R/file).exists():continue
    with ExitStack() as s:
        names=sorted(set([ids['Delete'],ids['Revisit']]))
        cs={m:client19(s,m) for m in names}
        rng=random.Random(1912+j);out=[]
        tasks=[('in',z['i'],z['r']) for z in recovered(a)]+[('panel',i,z['r']) for i,z in enumerate(read19('panel.json'))]
        for group,i,r in tasks:
            trial={}
            for m in rng.sample(names,len(names)):
                c=cs[m]
                item=trial[m]=dict(branch=deep(c,r,3,models[m]),free=search(c,r['path'],3))
                if group=='in':item['live']=query(c,r['path'],'movetime 20')
            out.append([group,i,trial])
        save19(file,out)
    print(a,len(out),round(now()-t,2),flush=True)
if __name__=='__main__':
 if len(sys.argv)==3:globals()[sys.argv[1]](int(sys.argv[2]))
 elif sys.argv[1]=='select':sample19()
 else:
    for op in ['screen','probe','follow']:
        print(stamp(),op,flush=True);parallel16([__file__,op])
        if op=='screen':sample19()
