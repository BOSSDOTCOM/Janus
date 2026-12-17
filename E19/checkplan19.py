from play19 import *
from buy19 import plan
def main():
 assert names14['H']==15
 for f in (binary('H'),Path(fc),Path(sf)):
    h=get('pins.json')[str(f.relative_to(base) if f.is_absolute() else f)]
    if f.exists():assert sha(f)==h
    elif 'offline' not in sys.argv:raise FileNotFoundError(f)
 data=read19('entrants.json');ids=read19('map.json');models=read19('models.json')
 table=defaultdict(set);counts=Counter()
 assert len(data)==96
 for w,p in data.items():
    a=p['fit'];k=p['contrast'];labels=p['models']
    assert labels==[ids[a]['Revisit'],ids[a]['Fresh'] if k=='primary' else 'H']
    assert p['alias']==(labels[0]==labels[1])
    for j in range(5):
        v=read19(f'config/{w}-{j}.json')
        assert v['players']==[side19(m,n) for m,n in zip(labels,['Janus','Control'])]
        assert v['cpus']==str(2*j+2) and v['concurrency']==1 and v['limits']==['tc=0.5+0.006']
        assert v['book']=='E19/books/'+('m' if k=='primary' else 's')+a+'.json'
        assert v['slice']==[p['start']+j*20,p['start']+j*20+20]
        counts[k,v['reverse']]+=1
        for f,h in v['pins'].items():assert (sha(f) if Path(f).exists() else get('pins.json')[str(Path(f))])==h
        for i in range(*v['slice']):
            assert i not in table[k,a];table[k,a].add(i)
 assert len(table)==48 and all(x==set(range(200)) for x in table.values()) and set(counts.values())=={120}
 for m,w in models.items():
    s=(R/'source'/m/'weights.h').read_text()
    assert list(map(int,re.search(r'W\[18\]=\{([^}]*)',s)[1].split(',')))==w
 print('verified',len(models),len(table),counts)
if __name__=='__main__':main()
