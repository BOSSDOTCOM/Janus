"""Offline structural checks and an SVG summary. Run from E8 with python -B forensic/check.py."""
from pathlib import Path
from collections import defaultdict
import csv,sys,os
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,'../../E4/chess/chess-1.11.2')
import chess
assert __debug__ and chess.__version__=='1.11.2'
def rows(file):
    with open(file) as f:return list(csv.DictReader(f))
def index(r):return tuple(r[k] for k in ['game','target','node','action'])
nodes={index(r):r for r in rows('events.csv')}
children=defaultdict(list)
for r in rows('candidates.csv'):children[index(r)].append(r)
assert set(children)==set(nodes)
games={}
for path in ['../../E7/data/train.txt','../data/train.txt']:
    for item in Path(path).read_text().splitlines():
        group,g,fen,line=item.split('|');games[g]=fen
for i,r in nodes.items():
    b=chess.Board(games[r['game']])
    for m in r['path'].split():b.push_uci(m)
    assert b.fen(en_passant='fen')==r['fen']
    legal={m.uci() for m in b.legal_moves}
    allmoves=children[i];moves=[x['move'] for x in allmoves]
    assert legal==set(moves) and len(legal)==len(moves)
    alpha,beta=int(r['lo']),int(r['hi'])
    cost=1
    for j,x in enumerate(allmoves):
        assert int(x['rank'])==j
        if alpha>=beta:assert x['cost']=='';continue
        assert (int(x['lo']),int(x['hi']))==(alpha,beta)
        cost+=int(x['cost']);alpha=max(alpha,int(x['returned']))
    assert cost==int(r['newLocal'])
    if r['action'] in ('1','4'):
        a=[x['move'] for x in children[i[:-1]+('0',)]]
        a.insert(int(r['to']),a.pop(int(r['from'])))
        assert a==moves
    if r['action']=='3':
        assert moves==[x['move'] for x in children[i[:-1]+('2',)]]
    assert int(r['oldCost'])-int(r['newCost'])==int(r['totalSaved'])==int(r['localSaved'])+int(r['laterSaved'])
k=('3515f54124f4cec9','0','17128')
r=nodes[k+('4',)]
root=chess.Board(games[r['game']]);print(root.san(chess.Move.from_uci('f3g3')),root.san(chess.Move.from_uci('a1e1')))
board=chess.Board(r['fen']);b=board.copy()
b.push_san('Qxh2+')
assert b.legal_moves.count()==1
b.push_san('Kf1');b.push_san('Qh1#')
assert b.is_checkmate()
print('verified occurrences',len(nodes),'candidates',sum(map(len,children.values())),'forced mate',r['fen'])
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 670" width="1120" height="670" role="img"><title>The winning reply ranked 44th</title><desc>Black mates after Qxh2+, Kf1, Qh1#. Search work drops from 116452 to 71273 visits after one ordering change.</desc>']
navy='#132840';slate='#445d74';red='#b43d20';teal='#00756a'
def rect(x,y,w,h,c):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
def label(x,y,t,px=17,c=navy,weight=400,anchor='start',font='Segoe UI,Arial,sans-serif'):
    s.append(f'<text x="{x}" y="{y}" font-size="{px}" font-family="{font}" fill="{c}" font-weight="{weight}" text-anchor="{anchor}">{t}</text>')
rect(0,0,1120,670,'#f8fafc')
label(44,38,'JANUS    /    E8     •     TRAINING CASE  3515f54124f4cec9',15,teal,700)
label(42,89,'A forced mate ranked 44th of 45 replies',40,navy,700)
label(44,124,'After 17.Re1, the exchange heuristic scores Qxh2+ at −800. Black has a forced mate in two moves.',20,slate)
for j in range(8):
    for i in range(8):
        sq=chess.square(i,7-j)
        x,y=52+49*i,163+49*j
        rect(x,y,49,49,'#ffaa6b' if sq in (chess.D6,chess.H2) else ('#87adae' if (i+j)%2 else '#e2eeed'))
        p=board.piece_at(sq)
        if p:
            # White filled glyph with a dark outline overlaid.
            f='Segoe UI Symbol,DejaVu Sans,serif'
            label(x+24.5,y+38,chr(0x265f+1-p.piece_type),39,'#fff' if p.color else navy,400,'middle',f)
            if p.color:label(x+24.5,y+38,chr(0x2659+1-p.piece_type),39,navy,400,'middle',f)
    label(37,194+49*j,8-j,15,slate,500,'middle')
    label(76+49*j,578,chr(97+j),15,slate,500,'middle')
label(52,615,'17...Qxh2+   18.Kf1 Qh1#',23,navy,700)
label(494,182,'Cost of each reply in the original order',22,navy,650)
base=children[k+('0',)][:44]
assert len(children[k+('0',)])==45
for j,x in enumerate(base):
    h=max(2,int(x['cost'])*0.08);cx=495+j*13
    s.append('<g><title>'+x['move']+' • '+x['cost']+' visits</title>')
    rect(cx,345-h,10,h,red if j==43 else ('#d58a23' if j==42 else '#527896'))
    s.append('</g>')
label(494,371,'1st',15,slate);label(1065,371,'44th',15,red,700,'end')
label(494,403,'The first 43 replies cost 27,812 visits before the cutoff.',18,slate)
assert sum(int(x['cost']) for x in base[:-1])==27812
label(494,452,'Visits across the complete search',22,navy,650)
for idx,(name,v,c) in enumerate([('Hard SEE',116452,red),('Qxh2+ first',71273,teal)]):
    y=480+40*idx;label(494,y+17,name,17,c,600)
    rect(609,y,346*v/116452,22,c)
    label(1063,y+17,f'{v:,}',18,navy,650,'end')
label(494,586,'45,179 visits saved by reordering one list.',22,teal,650)
label(494,615,'The root still selects Rg3 with a score of +216.',17,slate)
label(52,650,'D4 with one tactical ply     •     Diagnostic chosen after inspection     •     Visit counts exclude instrumentation time',15,slate)
s.append('</svg>')
Path('Failure.svg').write_text('\n'.join(s),encoding='utf-8')

