"""Optional CC0 acquisition using Python 3.14. Only the chosen mainlines are archived."""
import hashlib
import io
import re
from urllib.request import Request, urlopen
from compression.zstd import ZstdFile
from oracle import chess, classify, STRATA, normalized

URL = 'https://database.lichess.org/standard/lichess_db_standard_rated_2013-01.pgn.zst'
PREFIX = 262144
SHA = '223d8b6bb8480cd640d3341a0db351f95ce228693f85f5350822e9d775f5f0ac'


def prefix():
    with urlopen(Request(URL, headers={"Range":f"bytes=0-{PREFIX-1}"}),timeout=30) as f:
        data = f.read(PREFIX)
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Unexpected source bytes")
    blocks = []
    with ZstdFile(io.BytesIO(data)) as stream:
        try:
            while chunk := stream.read1(131072):
                blocks.append(chunk)
        except EOFError:
            pass  # The byte range deliberately ends before the final frame.
    parts = b''.join(blocks).split(b'[Event ')[1:-1]
    assert len(parts) == 1567
    return parts


def read_games():
    records = {}
    for raw in prefix():
        text = raw.decode("utf8")
        site = re.search(r'^\[Site "https?://lichess.org/([a-zA-Z0-9]{8})"\]', text, re.M)
        if not site or '[FEN ' in text or '[Variant ' in text:
            continue
        key = hashlib.sha256(('E5|'+site[1]).encode()).hexdigest()
        assert key not in records
        records[key] = text
    print("ID candidates", len(records))
    return records


def analyze(text):
    header, _, moves = text.replace('\r','').partition('\n\n')
    result = re.search(r'^\[Result "(1-0|0-1|1/2-1/2)"\]',header,re.M)
    if not result or any(c in moves for c in '{}();'):
        return None
    tokens = moves.split()
    if not tokens or tokens[-1]!=result[1]:
        return None
    b = chess.Board()
    path, options = [], {}
    for token in tokens[:-1]:
        if len(path)%2==0 and token==f'{1+len(path)//2}.':
            continue
        try:
            m = b.parse_san(token)
        except ValueError:
            return None
        if not m or not b.is_legal(m) or b.san(m)!=token:
            return None
        path.append(m.uci())
        b.push(m)
        ply = len(path)
        if ply>=12:
            category = classify(b,ply)
            if category and not b.is_game_over():
                options.setdefault(category,[]).append((ply,normalized(b)))
    return ' '.join(path),options


def generate():
    pool = read_games()
    parsed, used, seen, paths = {}, set(),set(),set()
    output = {}
    for bit,split in enumerate(('dev','test')):
        keys = sorted(k for k in pool if int(k,16)%2==bit)
        for category in ('closed','open','sparse','quiet','crowded','tactical','check','opening'):
            out = output[split,category] = []
            for k in keys:
                if k in used: continue
                if k not in parsed: parsed[k] = analyze(pool[k])
                if parsed[k] is None: continue
                path,options = parsed[k]
                if path in paths: continue
                valid = [(p,y) for p,y in options.get(category,[]) if y not in seen]
                if not valid: continue
                ply,identity = min(valid,key=lambda item:hashlib.sha256(f'{k}|{item[0]}'.encode()).digest())
                seen.add(identity)
                used.add(k)
                paths.add(path)
                out.append(f'{split}|{category}|{k}|{ply}|{path}')
                if len(out)==12: break
            print(split,category,len(out),flush=True)
            if len(out)!=12: raise RuntimeError("Stratum shortfall")
    print("Inspected",len(parsed),"excluded at parse",sum(v is None for v in parsed.values()))
    with open("games.txt","w",encoding="ascii",newline="\n") as f:
        for split in ('dev','test'):
            for category in STRATA:
                for line in output[split,category]:print(line,file=f)


if __name__=='__main__':
    generate()
