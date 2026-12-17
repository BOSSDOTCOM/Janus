"""Replay and verify E7 game prefixes, optional fresh acquisition using 3.14."""
from pathlib import Path
import re, json, sys
from hashlib import sha256

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
E6=HERE.parents[1]/'E6/corpus'
sys.path.insert(0,str(E6))
from population import chess, normalized, prior, classify, STRATA, hashed

ARMS={'train':128,'dev':48,'test':64,'natural':32,'replica':64}
ORDER='closed open sparse quiet crowded tactical check opening'.split()


def old():
    ids,paths,seen=prior()
    for corpus in (E6,E6.parent/'replica/corpus'):
        for row in (corpus/'sample.txt').read_text().splitlines():
            _,_,_,old,_,path=row.split('|')
            ids.add(old)
            paths.add(path)
        for row in (corpus/'roots.txt').read_text().splitlines():
            seen.add(normalized(chess.Board(row.split('|')[-1])))
    assert len(ids)==len(paths)==456
    return ids,{hashed(p) for p in paths},seen


def replay(prefix):
    board=chess.Board()
    for u in prefix.split():
        assert not board.is_game_over()
        board.push_uci(u)
    return board


def source(month,count):
    from urllib.request import urlopen, Request
    from compression.zstd import ZstdFile
    from io import BytesIO
    url=f'https://database.lichess.org/standard/lichess_db_standard_rated_2013-{month:02}.pgn.zst'
    with urlopen(Request(url,headers={'Range':f'bytes=0-{count-1}'}),timeout=25) as f:
        data=f.read(count)
    assert len(data)==count
    chunks=[]
    with ZstdFile(BytesIO(data)) as f:
        try:
            while chunk:=f.read1(131072):
                chunks.append(chunk)
        except EOFError:
            pass
    records=b''.join(chunks).split(b'[Event ')[1:-1]
    pool={}
    for rec in records:
        text=rec.decode('utf8')
        site=re.search(r'^\[Site "https?://lichess.org/([a-zA-Z0-9]{8})"\]',text,re.M)
        if not site or '[FEN ' in text or '[Variant ' in text:continue
        key=hashed("E5|"+site[1])
        assert key not in pool
        pool[key]=text
    return pool,dict(url=url,bytes=count,sha256=sha256(data).hexdigest(),records=len(records),candidates=len(pool))


def choose(pool,arm,ids,paths,seen):
    from games import analyze
    quota=ARMS[arm]//8 if arm!='natural' else ARMS[arm]
    groups=STRATA if arm!='natural' else ['natural']
    picks={k:[] for k in groups}
    audit={}
    checked={}
    for category in (ORDER if arm!='natural' else groups):
        for key in sorted(pool):
            if key in ids:continue
            if key not in checked:
                checked[key]=analyze(pool[key])
            rec=checked[key]
            if not rec:continue
            path,options=rec
            h=hashed(path)
            if h in paths:continue
            ucis=path.split()
            plies=range(len(ucis)) if category=='natural' else [p for p,_ in options.get(category,[]) if p<len(ucis)]
            for ply in sorted(plies,key=lambda p:hashed(f'{key}|{p}')):
                prefix=' '.join(ucis[:ply])
                b=replay(prefix)
                norm=normalized(b)
                if norm in seen or not b.is_valid() or b.is_game_over(claim_draw=True):continue
                ids.add(key)
                paths.add(h)
                seen.add(norm)
                assert key[:16] not in audit
                audit[key[:16]]=[key,h]
                picks[category].append('|'.join([category,key[:16],b.fen(en_passant='fen'),prefix]))
                break
            if len(picks[category])==quota:break
        if len(picks[category])!=quota:return None
    return [picks[c][i] for i in range(quota) for c in groups],audit,len(checked),sum(not v for v in checked.values())


def emit(name,data):
    f=HERE/name
    if f.exists():assert data==f.read_bytes(),name
    else:f.write_bytes(data)


def acquire():
    prior_sets=old()
    archive={}
    for month,arm in enumerate(ARMS,4):
        for scale in range(5):
            pool,meta=source(month,262144<<scale)
            active=[s.copy() for s in prior_sets]
            result=choose(pool,arm,*active)
            if result:break
        assert result,arm
        rows,games,checked,rejects=result
        prior_sets=active
        content=('\n'.join(rows)+'\n').encode('ascii')
        meta.update(inspected=checked,rejected=rejects,output=sha256(content).hexdigest())
        print(arm,meta,flush=True)
        archive[arm]=dict(meta,games=games)
        emit(arm+'.txt',content)
    emit('source.json',(json.dumps(archive,indent=2)+'\n').encode('ascii'))


def verify():
    ids,paths,seen=old()
    short={i[:16] for i in ids}
    archive=json.loads((HERE/'source.json').read_text())
    for arm,n in ARMS.items():
        meta=archive[arm]
        content=(HERE/(arm+'.txt')).read_bytes()
        assert meta['output']==sha256(content).hexdigest()
        rows=content.decode('ascii').splitlines()
        assert len(rows)==len(meta['games'])==n
        for i,row in enumerate(rows):
            cat,key,fen,prefix=row.split('|')
            full,h=meta['games'][key]
            assert key==full[:16] and key not in short and full not in ids and h not in paths
            b=replay(prefix)
            assert b.fen(en_passant='fen')==fen and b.is_valid() and not b.is_game_over(claim_draw=True)
            assert cat==('natural' if arm=='natural' else STRATA[i%8]==classify(b,b.ply()) and STRATA[i%8])
            norm=normalized(b)
            assert norm not in seen
            seen.add(norm)
            paths.add(h)
            ids.add(full)
            short.add(key)
        print(arm,n,meta['output'])


if __name__=='__main__':
    if '--acquire' in sys.argv:acquire()
    verify()
