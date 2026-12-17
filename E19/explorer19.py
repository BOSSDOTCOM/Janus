from buy19 import *
def frames(p,seq):
 b=board(p);q=[]
 for i in [None]+seq:
    san='Root'
    if i:
        m=b.parse_uci(i);san=b.san(m);b.push(m)
    q.append(dict(san=san,s=''.join(b.piece_at(j).symbol() if b.piece_at(j) else '.' for j in chess.SQUARES),key=b.epd(),move=i))
 return q
def view(p,pvs,w,back,time,free,note):
 traces=[frames(p,v) for v in pvs];xs=[facts(board(p+s),board(p).turn) for s in pvs]
 return dict(lines=traces,b=back,cost=time,free=free,note=note,xs=xs,w=w)
def data():
 def result(name):return read19('results/'+name+'.json')
 cases={}
 for i in [75,1119]:
    z=read19(f'case{i}.json');r=z['screen'];p=r['path'];table={}
    for d,t in z['trials'].items():
        for label,k in [('Free defense','free'),('Old defense','fixed')]+([('Force …f5','f6f5'),('Force …Bg7','f8g7')] if i==75 else []):
            old=t['roots']['old']
            if k=='free':
                lines=[x['it']['pv'] for x in old];ms=t['roots']['ms'];v=[cp(x['it']) for x in old]
            else:
                pair=[(q[k] if k=='fixed' else q['all'][k]) for q in t['replies']]
                lines=[[m]+q['pv'] for m,q in zip(r['moves'],pair)];ms=sum(q['elapsed'] for q in pair);v=[-cp(q) for q in pair]
            free=t['unrestricted']['pv'][0]
            note='H • D'+d+' • Q4 · mover cp. Restricted defense scores come from re-rooting. The free decision remains unrestricted.'
            table['D'+d+' · '+label]=view(p,lines,prior,v,ms,free,note)
    if i==75:
        for label,k in [('Best reply','free'),('…Nc6','b8c6'),('…Qb4','c5b4'),('…f5','f6f5'),('…Bg7','f8g7')]:
            refs=read19('cross.json');q=[refs[m]['free'] if k=='free' else refs[m]['replies'][k]['black'] for m in r['moves']]
            table['SF · '+label]=view(p,[[m]+v['pv'] for m,v in zip(r['moves'],q)],prior,[-v['cp'] for v in q],sum(v['ms'] for v in q),'—','Stockfish 19 • 1.2M nodes after White moves. White scores. Features below are H at the ends of the analyst lines, independent of the analyst scores.')
    cases['10. O-O or Nc3?' if i==75 else '18. A later White choice']=dict(table=table,ref=f'case{i}.json + cross.json',text='At D3 the routes merge. Try D4, then the analyst’s …f5.' if i==75 else 'Switch to D5. Black keeps …Rc8, but White finds other continuations.')
 ids=read19('map.json');models=read19('models.json')
 for z in read19('extremes.json'):
    t=z['t'];a=t['a'];i=t['i']
    if (a,i) not in [('f14',1210),('f09',1345),('f22',53),('f11',1402)]:continue
    table={};r=z['r'];p=r['path']
    trial=next(v for group,j,v in read19('follow/'+a+'.json') if j==i and group==t['group'])
    g=z['teacher']['600000']['forced'];delta=g[t['best']]['cp']-g[t['other']]['cp']
    for label in ['Revisit','Delete']:
        m=ids[a][label];v=trial[m];u=v['branch']
        table[label+' · D3']=view(p,[x['it']['pv'] for x in u['old']],models[m],[cp(x['it']) for x in u['old']],u['ms'],v['free']['pv'][0],f'Unrestricted 20 ms choice {t[label][2]}. D3 scores are for the original mover. Group deletion holds the rest of the purchased prefix fixed.')
    cases[a+' · '+str(i)+' · '+{1210:'D3 rescue',1345:'Teacher flips',53:'Held-out gain',1402:'D3 damage'}[i]]=dict(table=table,ref='extremes.json + follow/'+a+'.json',text=f"Selected after observing {t['group']} outcomes. 12k analyst favored {t['best']}. Its 600k edge over {t['other']} is {delta:+} cp. Negative means reversal.")
 checks=read19('corechecks.json');s=result('strength')['primary']
 fits=[]
 for a,score in zip(s['fits'],s['scores']):
    x=[checks[a+k]['check'][-1] for k in arms]
    fits.append([a,100*score,*[j['count']['all'] for j in x],x[-1]['count'].get('zeroUsed',0),(x[-1]['charged']+x[-1]['screen'])/1000])
 return dict(cases=cases,names=names,fits=fits,ci=s['ci'],wdl=s['wdl'],bins=s['hist'],elo=s['elo'],boot=s['bootstrap'],cost=read19('coresummary.json'),fixed=read19('fixedAnalysis.json')['saving'],survive=result('survival')['count'],quality={a:result(a)['20_60000'] for a in ['test','repeat','panel']})
if __name__=='__main__':
 doc=(R/'view.html').read_text(encoding='utf8').replace('__PAYLOAD__',json.dumps(data(),ensure_ascii=True,separators=(',',':'))).encode()
 p=R/'Explorer.html'
 if p.exists():assert p.read_bytes()==doc
 else:p.write_bytes(doc)
