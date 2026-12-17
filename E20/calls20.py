"""Separate accepted-iterate logging from every observed L-BFGS pass.
No change to the training receipts. Only ambiguous end cases need an extra replay.
"""
from fit20 import *
import tempfile
def audit():
    pin(0)
    rough=obj('verification/price-main.json')
    src=(R/'add.cpp').read_text(encoding='utf8')
    assert src.count('save(x,prefix);')==1 and src.count('calls++')==1
    assert 'grad.assign(v.size(),0.);calls++;' in src and 'while(calls<passes)' in src
    result={}
    with tempfile.TemporaryDirectory(dir=O) as d:
        dst=Path(d)
        probe=dst/'ridge.cpp'
        probe.write_bytes(src.replace('save(x,prefix);','save(x,prefix); cerr<<calls<<endl;').encode())
        exe=dst/'check.exe'
        code=build(probe,exe)
        for k in ('Additive','MatchedLinear'):
            rows=[]
            for a in runs():
                r=verify_fit(a,k)
                trace=r['records']
                step=int(trace[-1][0])
                n=r['examples'];limit=r['steps'];actual=step
                assert 1<=step<=limit
                if step<limit:
                    w,b=families[r['name']]
                    x=O/(a+'.train')
                    assert sha(x)==r['input']
                    pre=dst/'only'
                    run=sp.run([exe,x,str(n),str(b),str(w-1),str(r['rate']),str(limit),pre],capture_output=True,check=True,text=True)
                    assert trace==[list(map(float,line.split())) for line in run.stdout.splitlines()]
                    assert sha(pre.with_suffix('.double'))==r['float']
                    assert pre.with_suffix('.add').read_bytes()==(out(a,k)/'model.jn').read_bytes()[:-64]
                    actual=int(run.stderr.strip())
                    assert step<actual<=limit
                rows.append(dict(a=a,lastMessage=step,completed=actual,examples=n,seconds=r['fitSeconds']))
            old=sum(x['lastMessage']*x['examples'] for x in rows)
            actual=sum(x['completed']*x['examples'] for x in rows)
            assert old==rough['per'][k]['processed']
            elapsed=sum(x['seconds'] for x in rows)
            result[k]=dict(fits=rows,throughLastMessage=old,allVisits=actual,extra=actual-old,fitSeconds=elapsed,
                           rateIncludingIO=actual/elapsed,checkedAgain=sum(x['lastMessage']<x['completed'] for x in rows))
            print('PASS',k,result[k]['checkedAgain'],'audited terminations,',old,'through last update,',actual,'rows read by optimizer',flush=True)
    put('verification/counted.json',dict(executable=code,measures=result))
if __name__=='__main__':audit()
