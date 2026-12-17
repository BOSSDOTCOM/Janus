"""Additional, explicitly exploratory schedule and evaluator cost measurements."""
from plan import *
from observe import *
import random
def profile():
 src=root/'engine/v01';out=root/'out/profile12'
 out.mkdir(exist_ok=True,parents=True)
 h=(src/'play.h').read_text()
 h=h.replace('struct Stop {};','struct Stop {}; inline U ns=0,samples=0;')
 h=h.replace('return eval(b);','''if(trace.evals%32==5){
            auto t=Clock::now();int v=eval(b);
            ns+=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();
            ++samples;return v;
        }
        return eval(b);''')
 h=h.replace('if constexpr(Inspect){\n            std::ostringstream','if constexpr(Inspect){\n            auto begin=Clock::now(); auto floor=U(0);for(U k=0;k<samples;k++){auto tick=Clock::now();floor+=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-tick).count();} (void)begin;\n            std::ostringstream')
 h=h.replace('out<<"info string report depth "','out<<"info string report sum "<<ns<<" ticks "<<samples<<" floor "<<floor<<" depth "').replace('publish(out.str());\n        }\n    }','publish(out.str());ns=samples=0;\n        }\n    }')
 (out/'play.h').write_bytes(h.encode())
 (out/'uci.cpp').write_bytes((src/'uci.cpp').read_bytes())
 path=out/'sample.exe'
 sp.run(['clang++','-std=c++20','-O3','-march=native','-I'+str(src),out/'uci.cpp','-o',path],check=True)
 with Client(path) as c:
    for e in ['Material','Positional']:
        c.set(Diagnostics='true',Evaluation=e)
        for i in range(170,192):
            r=c.query(sample(i)[0],'depth 5')
            assert r['ticks']==(r['evals']+27)//32
            yield dict(e=e,i=i,**r)
def schedules():
 rng=random.Random(1205)
 with Client() as c:
    c.set(Diagnostics='true')
    for i in range(170,192):
        pos,b=sample(i)
        tests=[(s,budget) for s in ['Skip','Sequential'] for budget in [5,20,60]]
        rng.shuffle(tests)
        for s,budget in tests:
            c.set(Schedule=s)
            r=c.query(pos,f'depth 6 movetime {budget}')
            validate(b,r)
            yield dict(i=i,s=s,limit=budget,**r)
if __name__=='__main__':
 pin(4)
 for k,f in [('profile',profile),('schedules',schedules)]:
    with open(root/'E12'/(k+'.jsonl'),'x') as stream:
        for r in f():print(json.dumps(r),file=stream,flush=True)
