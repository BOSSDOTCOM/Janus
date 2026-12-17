from core15 import *
# Reuse E13 historical index loader and E8 compressed-range reader.
s=(home/'sample.py').read_text()
exec(s[:s.index('for arm,month')])
for directory,arms in [(home,'train dev test rep'),(root14,'pilot main second')]:
 for arm in arms.split():
    for t in json.load(open(directory/(arm+'.json')))['records_selected']:
        ids.add(t['game']);families.add(tuple(t['moves'][:6]));seen.update(keys(chess.Board(t['fen'])))
for arm,months,n in [
 ('pilot',['2022-04'],80),('hc',['2023-01','2024-02','2025-02'],550),('transfer',['2025-07'],180),
 ('learnbook',['2024-04'],500),('train',['2022-03','2023-10','2024-09','2025-08'],1250),
 ('m1',['2022-06'],240),('m2',['2025-01'],240),('l1',['2023-06'],200),('l2',['2025-04'],200)]:
 out=[];sources=[]
 for month in months:
    pool,meta=source(month,4194304);sources.append(meta)
    taken=0
    for gid,text in sorted(pool.items()):
        users=set(re.findall(r'^\[(?:White|Black) "([^"]+)"\]',text,re.M))
        if len(users)!=2 or people&users or gid in ids:continue
        k=10+2*(int(gid[:4],16)%6) if arm in ('hc','transfer','learnbook') else 12+int(gid[:4],16)%55
        if text.count('. ')<k//2:continue
        moves,_=legal_game(text)
        if not moves or len(moves)<k+6 or tuple(moves[:6]) in families:continue
        b=board(moves[:k])
        if b.board_fen() in seen or b.legal_moves.count()<8 or b.is_game_over(claim_draw=True):continue
        material=sum(w*(len(b.pieces(i,True))-len(b.pieces(i,False))) for i,w in enumerate([0,1,3,3,5,9]) if i)
        if abs(material)>(2 if arm in ('hc','transfer','learnbook') else 6):continue
        people.update(users);families.add(tuple(moves[:6]));ids.add(gid);seen.update(keys(b))
        out.append(dict(game=gid,month=month,moves=moves[:k],fen=b.fen(),family=' '.join(moves[:2]),material=material,players=sorted(hashlib.sha256(u.encode()).hexdigest() for u in users)))
        taken+=1
        if taken==n:break
    print(arm,month,taken,flush=True)
    assert taken==n
 random.Random(151511).shuffle(out)
 put('data/'+arm+'.json',dict(sources=sources,records_selected=out))
