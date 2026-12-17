"""Independent completeness and occupation check. No score comparison or outcome ranking."""
from util20 import *
import blocks20 as blocks
from session20 import closure,schedule
import zlib
def seconds(a,b):return (dt.datetime.fromisoformat(b)-dt.datetime.fromisoformat(a)).total_seconds()
def when(data):
 return seconds(min(v[0] for v in data),max(v[1] for v in data))
def bill(names,phase):
    table={};windows=[]
    for label in names:
        c=closure(label,sha(R/('lock-'+phase+'.json')))
        assert c,label
        tasks=[]
        for r in c['steps']:
            current=obj(R/'physical'/label/r['receipt'])
            assert current['source']==sha(R/current['command'].split()[0])
            assert abs(seconds(current['start'],current['stop'])-current['seconds'])<3
            t=R/'physical'/label/Path(r['receipt']).parent
            old=[]
            for v in sorted(t.parent.glob(t.name.split('-')[0]+'-*/attempt.json')):
                previous=obj(v)
                if previous['status']==0:
                    assert v==t/'attempt.json'
                else:
                    assert obj(v.parent/'reconciled.json')['sha']==sha(v)
                old.append(previous['seconds'])
                windows.append([previous['start'],previous['stop']])
            tasks.append(dict(what=current['command'],elapsed=sum(old),attempts=len(old)))
        table[label]=tasks
    assert all(b[0]>=a[1] for a,b in zip(windows,windows[1:]))
    return dict(start=windows[0][0],end=windows[-1][1],tasks=table,span=when(windows),busy=sum(y['elapsed'] for ts in table.values() for y in ts))

def diagnostics(name,expected,only=None):
    path=R/'measure'/name
    fs=sorted(path.glob('*/receipt.json')) if only is None else [path/only/'receipt.json']
    labels=[];states=[];tasks=[];size=0;secondsB=0.;slip=0.
    for p in fs:
        q=blocks.receipt(name,p.parent.name)
        assert q['n']==len(q['keys']) and len(q['segments'])>=1
        labels.extend(q['keys'])
        size+=(p.parent/'data.z').stat().st_size
        for v in q['segments']:
            states.append([v['start'],v['stop']])
            slip=max(slip,abs(seconds(*states[-1])-v['seconds']))
            secondsB+=v['seconds']
        tasks.extend([r for r in blocks.readblock(name,p.parent.name) if r is None])
    assert not tasks and slack(slip)
    assert len(labels)==len(set(labels))
    if expected is not None:assert sorted(labels)==sorted(expected),(name,len(labels),len(expected))
    return dict(blocks=len(fs),parts=len(states),seconds=secondsB,span=when(states),bytes=size,start=min(s[0] for s in states),
                stop=max(s[1] for s in states),jobs=len(labels),slip=slip)
def slack(x):return x<3
def cards(dev):
    groups={};units=[0,1,4,5,6,8,10,15] if dev else range(200)
    for a in (['choice'] if dev else ['test','rep']):
        if not dev:
            for i in range(1,6):groups[f'advice-{a}-{i}']=units
        for label in ['live-','path-']:
            groups[label+a+'-native']=units
            groups[label+a+'-x64']=units if dev else range(0,200,4)
        groups['corner-'+a]=units
        groups['tree-'+a]=range(2 if dev else 8)
        groups['tape-'+a]=units
    sizes={'choice':units} if dev else dict(test=units,rep=units,panel=range(len(obj('measurement/panel.json')['rows'])),exposed=range(2))
    if not dev:
        groups['screen']=range(5500)
        groups['tree-exposed']=range(2)
    for a,u in sizes.items():
        groups['advice-'+a+'-0']=u
        groups['free-'+a]=u
        groups['opinions-'+a]=u
        if not dev:groups['routes-'+a]=u
    report={}
    for k,v in groups.items():
        report[k]=diagnostics(k,v)
    for a in ['sel'] if dev else ['f%02d'%i for i in range(24)]:
        r=report['labels-'+a]=diagnostics('audit-label',None,a)
        assert r['jobs']==128
    matrix=R/('verification/score-dev' if dev else 'measurement/score')
    archive=obj(matrix/'mapping.json')
    n=archive['n']
    assert len(archive['matrix'])==(3 if dev else 72)
    for k,e in archive['matrix'].items():
        raw=zlib.decompress((matrix/(k+'.z')).read_bytes())
        assert len(raw)==12*n and hashlib.sha256(raw).hexdigest()==e['raw']
    rows=json.loads(zlib.decompress((matrix/'rows.z').read_bytes()))
    assert len(rows)==n
    assert {(q['a'],q['i']) for q in rows if q['producer']=='root'}=={(a,i) for a,ix in sizes.items() for i in ix}
    count=len(rows)
    out=dict(positions=count,streams=len(archive['matrix']),groups=report)
    out.update({k:sum(v[k] for v in report.values()) for k in ['seconds','blocks','parts','bytes','jobs']})
    return out
def games(dev):
    folder=R/('qualification' if dev else 'protected')
    histories=obj(folder/'schedule.json')
    assert len(histories)==(14 if dev else 96)
    blocks0=0;size=0;times=Counter();durations=Counter();ordered=[];alltimes=[]
    for own in histories:
        if not dev:assert set(t['kind'] for t in own['players'])=={'Neural',own['contrast']}
        parallel=[]
        for i in range(5):
            folder0=folder/'games'/(own['tag']+'-'+str(i))
            x=obj(folder0/'checked.json')
            assert abs(seconds(x['start'],x['end'])-x['seconds'])<3
            assert len(x['bundles'])==(1 if dev else 2)
            parallel.append((x['start'],x['end']))
            for j,bundle in enumerate(x['bundles']):
                base=folder0/f'b{10*j:03}'
                g=base/'games.pgn'
                assert [sha(base/z) for z in ['book.pgn','args.json','manager.log','games.pgn']]==bundle
                assert (base/'done').read_text()==sha(g)
                blocks0+=1;size+=g.stat().st_size
            times[str(i)]+=x['seconds']
            durations[own['contrast']]+=x['seconds']
        alltimes+=parallel
        ordered.append([min(a for a,b in parallel),max(b for a,b in parallel)])
    assert all(a[1]<=b[0] for a,b in zip(ordered,ordered[1:]))
    # A full independent legal replay is required for these counts.
    z=obj('checks/'+folder.name+'-replay.json')
    assert z['games']==20*blocks0==(1400 if dev else 19200)
    return dict(blocks=blocks0,lanes=times,byComparison=durations,worker=sum(times.values()),span=when(alltimes),
                waves=sum(seconds(*t) for t in ordered),bytes=size,games=z['games'],start=ordered[0][0],end=ordered[-1][1])
def collect(dev):
    pin(0)
    m=games(dev);d=cards(dev)
    x=dict(competition=m,diagnostics=d)
    if not dev:
        x['models']=bill(list(schedule)[:2],'design')
        x['collection']=bill(list(schedule)[2:],'players')
        # Nothing in a half-written state, no crossing between timing and other acquisitions.
        assert x['models']['end']<=obj('lock-players.json')['time']<=x['collection']['start']
        for key in ['*.running','*.part','*.writing']:
            assert not any(R.rglob(key)),key
        assert m['end']<=min(t['start'] for t in d['groups'].values())
        assert len(obj('measurement/ending.json')['history'])==30
    put('verification/physical-'+('dev' if dev else 'full')+'.json',x)
    print('PASS',m['games'],'games',m['blocks'],'batches',d['blocks'],'diagnostic blocks',d['jobs'],'jobs',d['positions'],'positions',flush=True)
if __name__=='__main__':collect('trial' in sys.argv)
