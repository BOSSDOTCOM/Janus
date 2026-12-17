"""Offline validation, or optional acquisition with CPython 3.14 stdlib."""
from pathlib import Path
from collections import Counter
from statistics import median
from hashlib import sha256
import json,sys,re
assert __debug__
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
prev=here.parents[1]/'E8/data'
sys.path.insert(0,str(prev))
from corpus import old,hashed,replay,chess,normalized,classify,source
from amend import legal_game
months=dict(test='2016-05',replica='2021-09')
stress='forced closed open sparse quiet tactical check crowded'.split()
def historical():
    ids,paths,seen=old()
    for a in ['train','dev','test','replica','balanced','initial/test','initial/replica']:
        m=json.loads((prev/(a+'.json')).read_text())
        data=(prev/(a+'.txt')).read_bytes()
        assert sha256(data).hexdigest()==m['output']
        for key,h in m['games'].values():
            ids.add(key)
            paths.add(h)
        for row in data.decode().splitlines():
            seen.add(normalized(chess.Board(row.split('|')[2])))
    e9=here.parents[1]/'E9/data'
    for e9 in (e9,here.parents[1]/'E10/data'):
     for a in ('test','replica','stress'):
        m=json.loads((e9/(a+'.json')).read_text())
        data=(e9/(a+'.txt')).read_bytes()
        assert sha256(data).hexdigest()==m['output']
        for key,h in m['games'].values():
            ids.add(key)
            paths.add(h)
        for row in data.decode().splitlines():
            seen.add(normalized(chess.Board(row.split('|')[2])))
    for row in (here.parents[1]/'E4/chess/walks.tsv').read_text().splitlines()[1:]:
        seen.add(normalized(chess.Board(row.split('\t')[2])))
    return ids,paths,seen

def group(b):
    if b.ply()<12:return None
    if b.legal_moves.count()==1:return 'forced'
    return classify(b,b.ply())

def choose(arm,pool,ids,paths,seen):
    cats=stress if arm=='stress' else ['natural']
    count=4 if arm=='stress' else 48
    picks={c:[] for c in cats}
    games={};aud=Counter();checked={}
    for cat in cats:
        for key in sorted(pool):
            if key in ids:continue
            if key not in checked:
                path,tags=legal_game(pool[key])
                aud['inspected']+=1
                if path is None:aud['rejected']+=1
                opts={}
                if path and cat!='natural':
                    b=chess.Board()
                    for p,u in enumerate(path):
                        c=group(b)
                        if c in picks:opts.setdefault(c,[]).append(p)
                        b.push_uci(u)
                checked[key]=path,tags,opts
            path,tags,opts=checked[key]
            if not path:continue
            digest=hashed(' '.join(path))
            if digest in paths:continue
            plies=range(len(path)) if cat=='natural' else opts.get(cat,[])
            for p in sorted(plies,key=lambda p:hashed(f'{key}|{p}')):
                prefix=' '.join(path[:p]);b=replay(prefix);norm=normalized(b)
                if norm in seen or not b.is_valid() or b.is_game_over(claim_draw=True):continue
                ids.add(key);paths.add(digest);seen.add(norm)
                games[key[:16]]=[key,digest]
                picks[cat].append('|'.join([cat,key[:16],b.fen(en_passant='fen'),prefix]))
                aud.update(sorted(tags))
                break
            if len(picks[cat])==count:break
        if len(picks[cat])<count:return None
    rows=[picks[c][p] for p in range(count) for c in cats]
    assert len(rows)==len(games)
    return ('\n'.join(rows)+'\n').encode('ascii'),games,dict(aud)

def emit(path,data):
    if path.exists():assert path.read_bytes()==data,path
    else:path.write_bytes(data)

def acquire():
    reserved=historical()
    players={}
    for arm,month in months.items():
        for i in range(4):
            pool,meta=source(month,262144<<i)
            trial=[s.copy() for s in reserved]
            result=choose(arm,pool,*trial)
            if result:break
        assert result,arm
        reserved=trial
        data,games,audit=result
        refs={}
        for k,(key,_) in games.items():
            participants=re.findall(r'^\[(?:White|Black) "([^"]+)"\]',pool[key],re.M)
            assert len(participants)==2 and len(set(participants))==2
            refs[k]=[players.setdefault(p.casefold(),len(players)+1) for p in participants]
        meta['participants']=refs
        meta.update(**audit,output=sha256(data).hexdigest())
        print(arm,{k:v for k,v in meta.items() if k!='participants'},flush=True)
        emit(here/(arm+'.txt'),data)
        emit(here/(arm+'.json'),(json.dumps(dict(meta,games=games),indent=2)+'\n').encode('ascii'))

def verify():
    ids,paths,seen=historical()
    allPlayers=set()
    keys={g[:16] for g in ids}
    print('Reserved games, paths and roots',len(ids),len(paths),len(seen))
    assert len(keys)==len(ids)
    for arm,month in months.items():
        data=(here/(arm+'.txt')).read_bytes()
        meta=json.loads((here/(arm+'.json')).read_text())
        assert month in meta['url'] and sha256(data).hexdigest()==meta['output']
        counts=Counter(x for pair in meta['participants'].values() for x in pair)
        assert set(meta['participants'])==set(meta['games']) and sum(counts.values())==2*len(meta['games'])
        print('Players, repeated players, max games per player, overlap prior E10 arms',len(counts),sum(v>1 for v in counts.values()),max(counts.values()),len(allPlayers&set(counts)))
        allPlayers.update(counts)
        groups=Counter();plies=[];openings=Counter();classes=Counter()
        for line in data.decode('ascii').splitlines():
            cat,k,fen,prefix=line.split('|')
            full,digest=meta['games'][k]
            assert k==full[:16] and full not in ids and digest not in paths and k not in keys
            b=replay(prefix);norm=normalized(b)
            assert b.fen(en_passant='fen')==fen and b.is_valid() and not b.is_game_over(claim_draw=True)
            assert norm not in seen
            if arm=='stress':assert group(b)==cat
            groups[cat]+=1
            classes[group(b) or ('early' if b.ply()<12 else 'other')]+=1
            openings[' '.join(prefix.split()[:2])]+=1
            plies.append(b.ply());ids.add(full);paths.add(digest);seen.add(norm);keys.add(k)
        assert groups==({c:4 for c in stress} if arm=='stress' else {'natural':48})
        assert len(plies)==len(meta['games'])
        print(arm,len(plies),sum(plies),median(plies),len(openings),max(openings.values()),dict(classes),meta['output'])
    print("PASS prefixes, identities, normalized exclusions, draw availability, groups")

if __name__=='__main__':
    if '--acquire' in sys.argv:acquire()
    verify()
