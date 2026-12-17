"""Restore the pre-amendment corpus offline, then reproduce corrected natural arms."""
from collections import Counter
from corpus import HERE,ARMS,NATURAL,source,old,replay,normalized,hashed,chess,MONTH
import sys,re,json
from hashlib import sha256


def legal_game(text):
    header,_,moves=text.replace('\r','').partition('\n\n')
    result=re.search(r'^\[Result "(1-0|0-1|1/2-1/2)"\]',header,re.M)
    marks=set()
    clean=re.sub(r'\{[^{}]*\}|;[^\n]*',' ',moves)
    if clean!=moves:marks.add('comments')
    if not result or any(c in clean for c in '{}()'):return None,marks
    tokens=re.sub(r'\$\d+',' ',clean).split()
    if not tokens or tokens[-1]!=result[1]:return None,marks
    b=chess.Board()
    path=[]
    for token in tokens[:-1]:
        t=re.sub(r'^\d+\.(?:\.\.)?','',token).rstrip('!?')
        if not t:continue
        try:m=b.parse_san(t)
        except ValueError:return None,marks
        if not m or not b.is_legal(m):return None,marks
        if b.san(m)!=t:marks.add('noncanonical')
        path.append(m.uci())
        b.push(m)
    return path,marks


def load_reserved():
    ids,paths,seen=old()
    for arm in ('train','dev','balanced'):
        m=json.loads((HERE/(arm+'.json')).read_text())
        data=(HERE/(arm+'.txt')).read_bytes()
        assert sha256(data).hexdigest()==m['output']
        for key,h in m['games'].values():
            assert key not in ids and h not in paths
            ids.add(key)
            paths.add(h)
        for row in data.decode().splitlines():
            p=normalized(chess.Board(row.split('|')[2]))
            assert p not in seen
            seen.add(p)
    return ids,paths,seen


def corrected():
    ids,paths,seen=load_reserved()
    for arm in NATURAL:
        m=json.loads((HERE/'initial'/(arm+'.json')).read_text())
        pool,meta=source(MONTH[arm],m['bytes'])
        assert meta['sha256']==m['sha256']
        counts=Counter()
        games={}
        rows=[]
        for key in sorted(pool):
            if key in ids:continue
            ucis,marks=legal_game(pool[key])
            counts['inspected']+=1
            if ucis is None:
                counts['rejected']+=1
                continue
            h=hashed(' '.join(ucis))
            if h in paths:continue
            for ply in sorted(range(len(ucis)),key=lambda p:hashed(f'{key}|{p}')):
                prefix=' '.join(ucis[:ply])
                b=replay(prefix)
                norm=normalized(b)
                if norm in seen or not b.is_valid() or b.is_game_over(claim_draw=True):continue
                ids.add(key)
                paths.add(h)
                seen.add(norm)
                k=key[:16]
                assert k not in games
                games[k]=[key,h]
                rows.append('|'.join(['natural',k,b.fen(en_passant='fen'),prefix]))
                counts.update(sorted(marks))
                break
            if len(rows)==ARMS[arm]:break
        assert len(games)==len(rows)==ARMS[arm]
        content=('\n'.join(rows)+'\n').encode('ascii')
        meta.update(inspected=counts['inspected'],rejected=counts['rejected'],
                    selectedComments=counts['comments'],selectedNoncanonical=counts['noncanonical'],
                    output=sha256(content).hexdigest(),games=games)
        print(arm,counts,meta['output'],flush=True)
        for ext,data in [('.txt',content),('.json',(json.dumps(meta,indent=2)+'\n').encode('ascii'))]:
            path=HERE/(arm+ext)
            if not path.exists() or path.read_bytes()==(HERE/'initial'/path.name).read_bytes():path.write_bytes(data)
            else:assert path.read_bytes()==data


if __name__=='__main__':corrected()
