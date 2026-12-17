"""E8 game root acquisition and offline checks. No search or labels."""
from pathlib import Path
import re,json,sys
from hashlib import sha256

if not __debug__:raise RuntimeError("Run with assertions enabled.")
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
E7=HERE.parents[1]/"E7/data"
sys.path.insert(0,str(E7))
import select_games as olddata
from select_games import chess,normalized,classify,STRATA,hashed,replay,ORDER

ARMS=dict(train=1024,dev=256,test=768,replica=768,balanced=256)
MONTH=dict(train="2013-09",dev="2013-10",test="2013-11",replica="2014-11",balanced="2013-12")
NATURAL=("test","replica")


def old():
    ids,paths,seen=olddata.old()
    archive=json.loads((E7/"source.json").read_text())
    for arm,meta in archive.items():
        for full,h in meta["games"].values():
            ids.add(full)
            paths.add(h)
        content=(E7/(arm+".txt")).read_bytes()
        assert sha256(content).hexdigest()==meta["output"]
        for row in content.decode().splitlines():
            seen.add(normalized(chess.Board(row.split('|')[2])))
    for row in (E7/"reference.txt").read_text().splitlines():
        fen,moves=row.split('|')[:2]
        b=chess.Board(fen)
        for move in moves.split():b.push_uci(move)
        seen.add(normalized(b))
    assert len(ids)==len(paths)==792
    return ids,paths,seen


def source(month,count):
    from urllib.request import urlopen, Request
    from compression.zstd import ZstdFile
    from io import BytesIO
    url=f'https://database.lichess.org/standard/lichess_db_standard_rated_{month}.pgn.zst'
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
    quota=ARMS[arm]//8 if arm not in NATURAL else ARMS[arm]
    groups=STRATA if arm not in NATURAL else ['natural']
    picks={k:[] for k in groups}
    audit={}
    checked={}
    for category in (ORDER if arm not in NATURAL else groups):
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
    for arm in ARMS:
        month=MONTH[arm]
        if "--resume" in sys.argv and (HERE/(arm+".json")).exists():
            m=json.loads((HERE/(arm+".json")).read_text())
            content=(HERE/(arm+".txt")).read_bytes()
            assert sha256(content).hexdigest()==m["output"]
            for k,h in m["games"].values():
                prior_sets[0].add(k)
                prior_sets[1].add(h)
            prior_sets[2].update(normalized(chess.Board(row.split('|')[2])) for row in content.decode().splitlines())
            continue
        for scale in range(5):
            size=(524288 if arm=="train" else 262144)<<scale
            if size>4194304:break
            pool,meta=source(month,size)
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
        emit(arm+'.json',(json.dumps(archive[arm],indent=2)+'\n').encode('ascii'))



def verify():
    ids,paths,seen=old()
    short={i[:16] for i in ids}
    for arm,n in ARMS.items():
        meta=json.loads((HERE/(arm+".json")).read_text())
        assert MONTH[arm] in meta["url"]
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
            if arm in NATURAL:assert cat=='natural'
            else:assert cat==STRATA[i%8]==classify(b,b.ply())
            norm=normalized(b)
            assert norm not in seen
            seen.add(norm)
            paths.add(h)
            ids.add(full)
            short.add(key)
        print(arm,n,meta["output"],flush=True)


if __name__=='__main__':
    if '--acquire' in sys.argv:acquire()
    verify()
