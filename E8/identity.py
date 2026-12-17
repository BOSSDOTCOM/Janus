"""Post-confirmation explanatory control. No changes to the chosen algorithm.
Across all natural and training D4 roots, rescue ONLY bishop-takes-knight
at the -10 boundary or ONLY g5f6 at the same boundary. Compare with all -10.
Not an independent confirmation of move-specific hypotheses."""
from pathlib import Path
import subprocess as sp,csv,sys,tempfile
assert __debug__
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir='.') as td:
    p=Path(td)
    for name in ('secondgames.h','secondrun.h','second.cpp'):
        (p/name).write_bytes(Path(name).read_bytes())
    s=Path('second.h').read_text().replace('../engine/tactical.h','../../engine/tactical.h')
    old='bool drop=g < -budget;'
    assert s.count(old)==1
    (p/'second.h').write_text(s.replace(old,'''bool drop=g<0;
                if(g==-10&&((mode==1&&m.piece==2&&m.victim==1)||(mode==2&&k==19816)))drop=false;''').replace('int budget=mode','[[maybe_unused]] int budget=mode'))
    exe=p/'identity.exe'
    sp.run(['clang++','-std=c++20','-O3','-march=native','-I.',p/'second.cpp','-o',exe],check=True)
    for arm,n in [('train',1024),('test',768),('replica',768)]:
        ref={(r['game'],r['method']):int(r['n']) for r in csv.DictReader(open('raw/'+arm+'4.csv'))}
        rows=list(csv.DictReader(sp.check_output([exe,arm,'4',str(n),'0','0','1,2'],timeout=90,text=True).splitlines()))
        cases=[]
        for i in range(0,len(rows),2):
            x,y=rows[i:i+2];g=x['game']
            assert g==y['game'] and x['value']==y['value']
            a,b,c=[ref[g,k] for k in ('0','1','2')]
            cases.append(dict(game=g,plain=a,hard=b,all10=c,bishop=int(x['n']),g5f6=int(y['n']),severe=int(b>=2*a and b-a>=5000)))
        assert len(cases)==n
        with (out/(arm+'.csv')).open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(cases[0]));w.writeheader();w.writerows(cases)
        for k in ['all10','bishop','g5f6']:
            print(arm,k,'changed, saved, severe rescues >=5000, worst, best, differs from tolerance',
                sum(r[k]!=r['hard'] for r in cases),sum(r['hard']-r[k] for r in cases),
                sum(r['severe'] and r['hard']-r[k]>=5000 for r in cases),
                min(r['hard']-r[k] for r in cases),max(r['hard']-r[k] for r in cases),sum(r[k]!=r['all10'] for r in cases),flush=True)
