"""Deterministic offline visualization. Select first win, loss and draw in each series."""
from plan import *
from report import gameset,chess
def frames(g):
 b=chess.Board()
 def pic():return ''.join(str(b.piece_at(s) or '.') for s in chess.SQUARES_180)
 frames=[[pic(),'Initial position','']]
 for move,note in zip(g['moves'],g['tags']):
    san=b.fullmove_number
    s=str(san)+('. ' if b.turn else '... ')+b.san(chess.Move.from_uci(move))
    b.push_uci(move)
    frames.append([pic(),s,note])
 return frames
here=root/'E12'
def data():
 summary=json.load(open(here/'summary.json'))
 summary['matches']['wall']=json.load(open(here/'wall.json'))
 out={}
 for k in ['primary','budget','other','long','slower','clock','wall']:
    a=summary['matches'][k];_,games=gameset(here/'matches'/k)
    a['games']=[]
    for score in [1,0,.5]:
        item=next((z for z in games if z['score']==score),None)
        if item:a['games'].append(dict(index=item['index'],score=score,white=item['white'],reason=item['reason'],start=item['start'],frames=frames(item)))
    out[k]=a
 read=lambda n:[json.loads(l) for l in open(here/(n+'.jsonl'))]
 return dict(matches=out,probes=summary['probes'],rows=read('probes'),schedules=read('schedules'),cases=json.load(open(here/'cases.json')),labels=json.load(open(here/'labels.json')),pressure=json.load(open(here/'pressure.json')),profile=read('profile'))
if __name__=='__main__':
 payload=(here/'view.html.in').read_text('utf8').replace('__RECORDS__',json.dumps(data(),separators=(',',':')).replace('</','<\\/')).encode()
 file=here/'Janus.html'
 if file.exists():assert file.read_bytes()==payload
 else:file.write_bytes(payload)
