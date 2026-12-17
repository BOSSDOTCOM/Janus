from student import *
def turn(path,ms):
 b=board(path);line=[]
 for u in [None]+ms:
    san=''
    if u:
        m=b.parse_uci(u);san=b.san(m);b.push(m)
    line.append([''.join((b.piece_at(j).symbol() if b.piece_at(j) else '.') for j in chess.SQUARES_180),san,u])
 return line
def lesson(a):
 echo=load('echo/'+a+'.json')
 out=[]
 logs={e['slot']:e for e in action(a,'Axiom')['trace']}
 full={e['slot']:e for e in action(a,'Full')['trace']}
 mid=load('reply/'+a+'.json')['records']
 for r in data16(a):
    i=r['slot'];s=str(i)
    if i not in logs or s not in echo:continue
    e=logs[i];w=mid[s];b=board(r['path'])
    m=e['j'];done=all(e['answers'])
    def san(u):return b.san(b.parse_uci(u))
    moves=[san(u) for u in r['moves']]
    choices={k:san(t['pv'][0]) for k,t in echo[s]['q'].items()}
    lines=[]
    for t,u in enumerate(r['old']):
        v=full[i]['answers'][t]
        lines.append([turn(r['path'],q['it']['pv']) for q in (u,v)])
    benefit=w['delta'];diff=w['branches'][m]['change']
    kind='Stopped' if not done else 'Closer' if benefit>0 else 'Farther' if benefit<0 else 'Unchanged'
    out.append(dict(a=a,i=i,game=r['game'],white=b.turn,target=r['target'],gap=r['gap'],branches=w['branches'],moves=moves,p=w['p'],l=w['l'],fixed=w['f'],gain=benefit,
      cost=echo[s]['price'],spent=e['elapsed'],first=e['answers'][m]['ms'],sig=e['signal'],rank=e['priority'],j=m,lines=lines,choices=choices,kind=kind,defense=diff))
 return out
def bundle():
 examples=[];bill={}
 for a in 'abc':
    rows=lesson(a)
    for kind in ['Closer','Farther','Unchanged','Stopped']:
        group=[r for r in rows if r['kind']==kind]
        examples+=sorted(group,key=lambda r:(not r['defense'],r['choices']['Axiom']==r['choices'][simple],-abs(r['gain']),r['i']))[:6]
    t=load('training/'+a+'.json');bill[a]=dict(bill=t['bill'],extra=t['more'],arms={})
    for k in ['Frozen','More','Full','Low','Axiom','High',simple,'Ridge','Uniform','Shuffle']:
        v=t['results'][k]
        arm=bill[a]['arms'][k]=dict(extras={j:v.get(j,0) for j in ['ms','queries','startup','compile','extra']})
        if 'queries' in v:
            e=action(a,k)['trace']
            arm.update(touched=len(e),done=sum(all(z['answers']) for z in e))
 results={k:load('results/'+k+'.json')['contrasts'] for k in ['test','repeat']}
 return dict(examples=examples,bill=bill,results=results,matches=load('results/games.json'),simple=simple)
if __name__=='__main__':
 doc=(loc/'screen.html').read_text(encoding='utf8').replace('/*ARCHIVE*/',json.dumps(bundle(),separators=(',',':'),ensure_ascii=True)).encode()
 p=loc/'Explorer.html'
 if p.exists():assert doc==p.read_bytes()
 else:p.write_bytes(doc)
 print('explorer',len(doc),sha(p))
