"""Independent decomposition of a FEN or opening history."""
from features import *
def desc(b,c):
 t=both(b,c)
 z={}
 for key,m in data('models.json').items():
    v=contributions(t,m['w'],m['terms'])
    z[key]=[sum(v),v]
 def change(x):return [-(x[17]-3)*(6*x[13]+2*x[14]+x[15]),-4*(x[14]-1)*(x[16]-1)]
 v=z['D'][1]+[a-b for a,b in zip(*map(change,t))]
 z['G']=[sum(v),v]
 return dict(fen=b.fen(),raw=t,scores=z)
def make():
 families=[]
 # same white home and rook, progressively change support and access
 for fen in ['4k3/8/8/8/8/8/5PPP/4K2R w K - 0 1','r2qk2r/8/8/8/8/8/5PPP/4K2R w Kkq - 0 1','r2qk2r/8/8/2b5/8/8/5PPP/4K2R w Kkq - 0 1','r2qk2r/8/8/2b5/8/8/5P1P/4K2R w Kkq - 0 1']:
    b=chess.Board(fen)
    assert b.is_valid()
    terms={'base':desc(b,True)}
    for u in ['e1g1','h2h4']:
        b.push_uci(u);terms[u]=desc(b,True);b.pop()
    families.append(terms)
 write('families.json',families)
def aggregate():
 z={}
 for p in (home/'factor').glob('*.json'):
    r=data('factor/'+p.name)
    for k,x in r['probes'].items():
        u=x['move'];sf=r['sf'];b=board(data('castle.json')['Janus'][int(p.stem)]['path'])
        a=desc(b,b.turn)['scores']['B'][0];b.push_uci(u)
        delta=desc(b,not b.turn)['scores']['B'][0]-a
        z.setdefault(k,[]).append([int(u in ['a2a4','h2h4']),int(u in ['e1g1','e1c1']),min(500,max(y['cp'] for y in sf.values())-sf[u]['cp']),x['wall'],x['iters'][-1]['n'],delta])
 print('mask, edge, castle, gap, ms, visits, static delta B')
 for k in sorted(z):
    print(k,*[round((sum if i<2 else st.mean)(a),2) for i,a in enumerate(zip(*z[k]))])
 print('id, move, B value edge/castle, D value edge/castle, pawn coefficients switching D4 from push, D2')
 for p in sorted((home/'back').glob('*.json'),key=lambda p:int(p.stem)):
    t=data('castle.json')['Janus'][int(p.stem)]
    r=data('back/'+p.name)
    z=r['roots']
    def scores(e):return [z[e][u][0]['iters'][-1]['score'] for u in [t['move']]+t['alts']]
    print(p.stem,t['move'],scores('A'),scores('D'),[k for k,v in r['sweep'].items() if v['live']['move']!=t['move']],[k for k,v in r['sweep'].items() if v['reduced']['move']!=t['move']])
if __name__=='__main__':
 if len(sys.argv)>1:
    b=chess.Board(sys.argv[1]);c=b.turn
    for u in ['start']+sys.argv[2:]:
        if u!='start':b.push_uci(u)
        print(u,json.dumps(desc(b,c)))
 else:make();aggregate()
