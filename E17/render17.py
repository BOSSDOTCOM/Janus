from collect17 import *
def frames(b,pv):
 q=b.copy(stack=False);out=[q.board_fen()]
 for u in pv:
    q.push_uci(u);out.append(q.board_fen())
 return out
def export():
 s=read17('results/survey.json');p=read17('results/prices.json')
 raw={a:packed('time',a,'Axiom')[0] for a in 'abc'}
 groups=defaultdict(list)
 for a,i,key,t,u,h,pr,changed,important in s['sample']:
    g='second' if h!=None and u*h<0 and u*t<0 else 'costly' if important and key!='buy' else 'good' if key=='buy' and changed else 'waste' if key=='buy' else 'quiet'
    groups[g].append([a,i,key,t,u,h,pr,changed,important])
 cases=[]
 for j in range(5):
    for g,grp in sorted(groups.items()):
        if j>=len(grp):continue
        a,i,key,t,u,h,pr,c,w=sorted(grp,key=lambda y:(y[6] if g=='costly' else -abs(cap(y[3])-cap(y[4])),y[0],y[1]))[j]
        row=raw[a][i];r=row['r'];b=board(r['path'])
        f=f'survey/{a}/{i}.jsonl'
        answers=ledger(f)
        def panel(v):
            return [dict(score=x['cp'],pv=x['pv'],d=x['d'],n=x['n'],frames=frames(b,x['pv'])) for x in v]
        high=row['hi'] or [x['value'] for x in answers if x['event']=='answer' and x['n']==60000]
        last=[x['value'] for x in answers if x['event']=='answer' and x['n']==180000]
        cases.append(dict(id=a+str(i),group=g,src=f,path=r['path'],key=key,mover='White' if b.turn else 'Black',moves=[b.san(b.parse_uci(m)) for m in r['moves']],lo=panel(row['lo']),hi=panel(high),extra=panel(last),gaps=[t,u,h],prob=pr,ms=sum(t['ms'] for t in high),rule=row['proof'][1],pred=row['proof'][2][2]))
 db=dict(arms=arms,prices=p,games=read17('results/games.json'),lineup=read17('entrants.json')['matches'],timing=read17('results/inferenceTime.json')['ns'],tests={a:read17('results/'+a+'.json')['summary'] for a in ['test','repeat']},cases=cases,audit=s['summary']['all'],limit=read17('policy.json')['cut']['Axiom'])
 doc=(root17/'page.html').read_text(encoding='utf8').replace('INSERTDB',json.dumps(db,ensure_ascii=True,separators=(',',':'))).encode('utf8')
 out=root17/'Explorer.html'
 if out.exists():assert out.read_bytes()==doc
 else:out.write_bytes(doc)
 print(len(doc),len(cases),list(groups))
if __name__=='__main__':export()
