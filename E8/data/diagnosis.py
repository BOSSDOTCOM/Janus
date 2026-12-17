"""Post-selection audit, reconstruct reason for first rejection in inspected PGNs."""
from collections import Counter,defaultdict
import statistics,sys,re,json
from corpus import source,MONTH,HERE,chess,ARMS


def inspect(text):
    header, _, moves=text.replace('\r','').partition('\n\n')
    result=re.search(r'^\[Result "(1-0|0-1|1/2-1/2)"\]',header,re.M)
    if not result:return 'result',None
    if any(c in moves for c in '{}();'):return 'annotation',None
    tokens=moves.split()
    if not tokens or tokens[-1]!=result[1]:return 'incomplete',None
    b=chess.Board()
    n=sum(not t.endswith('.') for t in tokens[:-1])
    for t in tokens[:-1]:
        if not b.ply()%2 and t==f'{b.fullmove_number}.':continue
        try:m=b.parse_san(t)
        except ValueError:return 'parse',None
        if not m or not b.is_legal(m):return 'legality',None
        canon=b.san(m)
        if canon!=t:
            if re.match('^[RNBQ][a-h][1-8]',t) and t[0]+t[3:]==canon:return 'full origin',n
            return 'noncanonical',n
        b.push(m)
    return 'accepted',n


for arm in ARMS:
    directory=HERE/'initial' if '--online' in sys.argv and arm in ('test','replica') else HERE
    meta=json.loads((directory/(arm+'.json')).read_text())
    roots=(directory/(arm+'.txt')).read_text().splitlines()
    hist=[x.split('|')[3].split() for x in roots]
    lens=list(map(len,hist))
    print(arm,len(lens),'root min,median,max,under12',min(lens),statistics.median(lens),max(lens),sum(n<12 for n in lens))
    if '--online' not in sys.argv:continue
    pool,stamp=source(MONTH[arm],meta['bytes'])
    assert stamp['sha256']==meta['sha256']
    subset=sorted(pool)[:meta['inspected']]
    c=Counter()
    groups=defaultdict(list)
    for k in subset:
        why,n=inspect(pool[k])
        c[why]+=1
        if n is not None:groups[why].append(n)
    assert len(subset)-c['accepted']==meta['rejected']
    assert all(k in subset for k,_ in meta['games'].values())
    print('  first reasons',dict(c),'median move tokens',{k:statistics.median(g) for k,g in groups.items()},flush=True)
