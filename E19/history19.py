from base19 import *
from sample17 import history,keys
from sources import cache
def prior19():
 ids,roots,people,paths,past=history()
 for folder in (loc,root17,root18):
    for f in sorted((folder/'books').glob('*.json')):
        for z in json.loads(f.read_bytes())['records_selected']:
            ids.add(z['game']);people.update(z['players']);paths.add(tuple(z['moves'][:6]))
            s=keys(z['moves']);roots.add(s[-1]);past.update(s[:-1])
 return ids,roots,people,paths,past
if __name__=='__main__':
 import pickle
 cache.mkdir(parents=True,exist_ok=True)
 ids,roots,people,paths,past=prior19()
 def san(seq):
    b=chess.Board();s=[]
    for u in seq:
        m=b.parse_uci(u);s.append(b.san(m));b.push(m)
    return tuple(s)
 pre=set(map(san,paths))
 (cache/'filter').write_bytes(pickle.dumps((ids,people,pre)))
 (cache/'history').write_bytes(pickle.dumps((ids,roots,people,paths,past)))
 print(list(map(len,[ids,roots,people,paths,past])))
