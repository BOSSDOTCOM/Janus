"""Execute from an unmeasured E5 build only. Enforce a chronological split."""
from build import *
import csv,random,datetime,statistics
from collections import defaultdict
names='full byte expert static context handcap autocap simple factor random axis node blank separate manual fused eager shared lazy'.split()
tasks='all partial q2 q4 null fusion'.split()
def stamp():return datetime.datetime.now().astimezone().isoformat()
def freeze(file,files):
    Path(file).write_text(stamp()+'\n'+''.join(digest(p)+' '+p+'\n' for p in files))
def totals(file):
    cells=defaultdict(list)
    for r in csv.DictReader(open(file)):
        if int(r['block'])>=0 and r['kind']=='run':
            cells[r['task'],r['stratum'],r['method']].append(int(r['ns'])/int(r['reps']))
    totals=defaultdict(lambda:defaultdict(float))
    for (t,g,m),v in cells.items():totals[t][m]+=statistics.median(v)
    return {k:dict(v) for k,v in totals.items()}
def choose(d):
    return [min([j for j,m in enumerate(names) if m in d[t] and m!='blank'], key=lambda j:d[t][names[j]]) for t in tasks]
def gate():
    s=totals('screen.csv')['all']
    work=[r for r in csv.DictReader(open('checks.csv')) if r['split']=='dev' and r['task']=='all']
    c=sum(int(r['captures']) for r in work)
    p=3.533*c/s['full']
    return dict(ns=s,roots=len(work),captures=c,opportunity=p,expert_ns_saved=.478*c,
                omission_estimate=1-s['blank']/s['full'],stop_capture_expansion=p<.05)
if __name__=='__main__':
    assert __debug__ and not any(Path(p).exists() for p in ('screen.csv','dev.csv','test.csv','policy.txt'))
    files='Protocol.md Lock.md bench.cpp core.h traverse.h metrics.h synth.py plans.h plans.json bench.exe roots.txt oracle.py games.txt positions.txt qexpected.txt oracle.tape checks.csv collect.py build.py'.split()
    freeze('suite.freeze',files)
    times=dict(start=stamp())
    times['screen']=run(['bench.exe','screen'],'screen.csv')
    g=gate()
    Path('gate.json').write_text(json.dumps(g,indent=2))
    print('gate',g,flush=True)
    times['dev']=run(['bench.exe','dev'],'dev.csv')
    start=time.perf_counter_ns()
    d=totals('dev.csv')
    idx=choose(d)
    times['fit_including_csv_ns']=time.perf_counter_ns()-start
    print('locked',list(zip(tasks,[names[i] for i in idx])),flush=True)
    Path('policy.txt').write_text(' '.join(map(str,idx)))
    Path('training.json').write_text(json.dumps(d,indent=2))
    freeze('policy.freeze',['suite.freeze','dev.csv','screen.csv','gate.json','training.json','policy.txt','bench.exe'])
    times['test']=run(['bench.exe','test'],'test.csv',limit=360)
    times['end']=stamp()
    Path('elapsed.json').write_text(json.dumps(times,indent=2))
    print(times)
