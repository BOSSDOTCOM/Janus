from common import *
def extract():
 _,games=gameset(base/'E12/matches/primary')
 report={}
 for name in ['Janus','Vice']:
    opening=later=0
    first=[]
    for i,g in enumerate(games):
        b=chess.Board()
        seen=False
        for j,u in enumerate(g['moves']):
            m=chess.Move.from_uci(u)
            if b.turn==(g['white']==name):
                if b.is_castling(m):
                    if j<g['start']:opening+=1
                    else:later+=1
                if j>=g['start'] and not seen:
                    alts=[x.uci() for x in b.generate_castling_moves()]
                    if alts:
                        first.append(dict(game=i,index=g['index'],path=g['moves'][:j],opening=j==g['start'],alts=alts,move=u,result=g['score']))
                        seen=True
            b.push(m)
    report[name]=first
    print(name,opening,len(first),sum(z['move'] in z['alts'] for z in first),later)
    a=[z for z in first if z['opening']]
    print(len(a),sum(z['move'] in z['alts'] for z in a),sum(z['move'] in ['a2a4','h2h4'] for z in a))
 assert {tuple(z['path']) for z in report['Janus'] if z['opening']}=={tuple(z['path']) for z in report['Vice'] if z['opening']}
 write('castle.json',report)
 return report['Janus']
if __name__=='__main__':
 pin(4)
 cases=extract()
 if '--extract' in sys.argv:quit()
 with Client() as c,teacher() as e:
    for i,t in enumerate(cases):
        if (home/f'first/{i}.json').exists():continue
        b=board(t['path'])
        z={}
        if t['opening']:
            for name in ['Material','Positional']:
                c.set(Evaluation=name)
                z[name]=query(c,t['path'],'depth 6')
        for n in [20000,100000]:
            z[str(n)]={m:label(e,b,n,m) for m in sorted(set(t['alts']+[t['move']]))}
        write(f'first/{i}.json',z)
        print(i,flush=True)
