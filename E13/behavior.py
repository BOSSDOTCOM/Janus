"""Mechanisms, exploratory only. One matched opportunity at most per game and player."""
from common import *
import re
pin(8)
for arm in ['main','transfer']:
 a,g=gameset(home/'games'/arm)
 for who in ['Janus','Control']:
    early=rest=eligible=first=outside=0
    trials=hits=push=0;depth=[];elapsed=[];nodes=[]
    for t in g:
        b=chess.Board()
        seen=False
        for j,u in enumerate(t['moves']):
            if b.turn==(t['white']==who):
                m=b.parse_uci(u)
                if b.is_castling(m):
                    if j<t['start']:early+=1
                    else:rest+=1
                if j>=t['start']:
                    s=t['tags'][j]
                    a=re.search(r'/(\d+) ([0-9.]+)s, .*n=(\d+)',s)
                    if a:
                        depth.append(int(a[1]));elapsed.append(float(a[2]));nodes.append(int(a[3]))
                    if not seen and any(b.generate_castling_moves()):
                        seen=True;eligible+=1;first+=b.is_castling(m)
                        outside+=u in ('a2a4','h2h4','a7a5','h7h5')
                        if j==t['start']:
                            trials+=1;hits+=b.is_castling(m);push+=u in ('a2a4','h2h4')
            b.push_uci(u)
    print(arm,who,'book,eligible,castleNow,castleLaterTotal,outside',early,eligible,first,rest,outside,'paired opening',trials,hits,push,'moves depth seconds nodes',len(depth),round(st.mean(depth),3),round(sum(elapsed),3),sum(nodes))
