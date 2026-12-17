from lab18 import *
from fetch import cache,months,games,validation
import pickle,itertools
def allocate(core,extra,save):
 ids,roots,people,paths,past=pickle.loads((cache/'history').read_bytes())
 rng=random.Random(18128)
 fits=[f'f{i:02}' for i in range(16)]
 long=rng.sample(fits,4); wide=set();extensions=Counter()
 meta={};counts={};books={}
 print(stamp(),long,flush=True)
 def candidates(m):
    src=json.loads((cache/(m+'.json')).read_bytes())
    meta[m]=src['meta'];buf=(cache/(m+'.idx')).read_bytes();offset=0
    for z in src['rows']:
        i=offset;offset+=16*(len(z['moves'])-9)
        yield z,buf[i:offset]
    assert offset==len(buf)
 def combine(sources):
    for group in itertools.zip_longest(*(candidates(m) for m in sources)):
        items=[a for a in group if a]
        rng.shuffle(items)
        yield from items
 def select(rows,n,role):
    ct=counts[role]=Counter();out=[]
    for z,buf in rows:
        p=z['moves'];code=tuple(p[:6]);ext=role=='extension'
        if z['game'] in ids or people.intersection(z['players']):ct['duplicate']+=1;continue
        if code in paths or ext and (extensions[code]>=4 or tuple(p[:8]) in wide):ct['prefix']+=1;continue
        s=[buf[i:i+16] for i in range(0,len(buf),16)]
        if s[-1] in past or roots.intersection(s) or s[-1] in s[:-1]:ct['position']+=1;continue
        ids.add(z['game']);people.update(z['players']);roots.add(s[-1]);past.update(s[:-1])
        if ext:wide.add(tuple(p[:8]));extensions[code]+=1
        else:paths.add(code)
        out.append(z)
        if len(out)==n:break
    ct['selected']=len(out);print(role,ct,flush=True)
    assert len(out)==n or not save
    return out
 def spread(rows,labels,prefix):
    rows.sort(key=lambda z:(z['month'],len(z['moves'])//14,z['elo']//300,z['family']))
    for j in range(0,len(rows),len(labels)):
        for label,z in zip(rng.sample(labels,len(labels)),rows[j:j+len(labels)]):books.setdefault(prefix+label,[]).append(z)
    for label in labels:rng.shuffle(books[prefix+label])
 play=select(combine(games),3600,'matches');rng.shuffle(play)
 spread(play[:3200],fits,'m');spread(play[3200:],long,'s')
 for label,m in zip(['test','repeat'],validation):books[label]=select(candidates(m),160,label)
 stream=combine(months)
 spread(select(stream,16*core,'core'),fits,'')
 spread(select(stream,4*extra,'extension'),long,'x')
 print('extension multiplicity',Counter(extensions.values()))
 if save:
    write18('selection.json',dict(sources=meta,counts=counts,extension=dict(Counter(extensions.values())),fits=fits,long=long))
    for label,z in books.items():write18('books/'+label+'.json',dict(records_selected=z))
if __name__=='__main__':allocate(int(sys.argv[1]),int(sys.argv[2]),'save' in sys.argv)
