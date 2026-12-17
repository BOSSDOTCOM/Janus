from features import *
from explain import desc
def embed(arm,i):
 t=data(arm+'.json')['records_selected'][i]
 b=board(t['moves']);r=data(f'scan/{arm}/{i}.json')
 c=b.turn
 o={'root':desc(b,c)}
 for m in r['labels']['40000']['forced']:
    b.push_uci(m);o[m]=desc(b,c);b.pop()
 return dict(boards=o,opening=' '.join(t['moves']),**r)
def render():
 z=dict(names=names,models=data('models.json'),effects=data('effects.json'),positions={},back={},front={},matches=data('tournaments.json'),families=data('families.json'),games=[])
 for arm,n in [('test',64),('rep',50)]:
    for i in range(n):z['positions'][arm+' '+str(i)]=embed(arm,i)
    z['front'][arm]=data(arm+'40000.json')
 for p in sorted((home/'back').glob('*.json')):
    i=p.stem;v=data('back/'+i+'.json')
    t=data('castle.json')['Janus'][int(i)]
    z['back'][i]=dict(t=t,roots=v['roots'],sweep=[r['live']['move'] for r in v['sweep'].values()],labels=data('first/'+i+'.json')['100000'])
 _,g=gameset(home/'games/main')
 for j,r in enumerate(g):
    b=chess.Board();a=[b.board_fen()];moves=[]
    for m in r['moves']:
        moves.append(b.san(b.parse_uci(m)))
        b.push_uci(m);a.append(b.board_fen())
    z['games'].append(dict(id=j+1,white=r['white'],result=r['score'],opening=r['index'],start=r['start'],boards=a,moves=moves,reason=r['reason']))
 html=(home/'view.in').read_text('utf8').replace('DATAHERE',json.dumps(z,separators=(',',':')).replace('</','<\\/'))
 p=home/'Explorer.html'
 if '--verify' in sys.argv:assert p.read_bytes()==html.encode()
 else:p.write_bytes(html.encode())
if __name__=='__main__':render()
