"""Deterministic reconstruction in the clean export. No live analyst or manager."""
from util20 import *
sys.path.insert(0,str(R))
import fit20 as f
import validation as v
import zlib
def same_training(x,y):
    def stripped(data):
        clean={k:z for k,z in data.items() if k!='seconds'}
        if data['name'].startswith('N'):
            clean['records']=[{k:z for k,z in r.items() if k not in ['seconds','opt_s']} for r in data['records']]
        return clean
    u,w=stripped(x),stripped(y)
    assert u==w,(x['a'],x['name'],[k for k in u if w.get(k)!=u[k]])
def development():
    import pilotinputs,alternate20
    f.check_tools()
    for a in ['sel','pilot0','pilot1']:
        pilotinputs.derive(a,True)
        # The archived sample of repeated UCI queries must point to the right source row.
        tests=obj(f'checks/teacher-{a}.json')['data']
        rows={q['i']:q for q in tests}
        assert len(rows)==len(tests)==128
        for i,(p,(q,us)) in enumerate(zip(f.paths(a),f.replay(a))):
            if i in rows:
                assert rows[i]['p']==p and rows[i]['old']==q
                if i==max(rows):break
    alternate20.demo()
    v.controls()
    # Regenerate all pilot weights and predictions in a new scratch directory, never in place.
    trials=sorted((R/'pilot').glob('*/done.json'))
    assert len(trials)==52
    regenerated=[]
    old=v.R
    try:
        v.R=O/'again'
        for p in trials:
            x=obj(p)
            r=v.fitpilot(tuple(x[k] for k in ['a','name','div','rate','mode']))
            dest=v.R/'pilot'/p.parent.name
            for name in ['model.jn','reference.bin','selection.bin']:
                assert sha(dest/name)==sha(p.parent/name)
            same_training(x,r)
            regenerated.append(r)
    finally:v.R=old
    assert v.choose(regenerated)==obj('pilot/rates.json')
    print('PASS all',len(regenerated),'pilot optimizations, fp, deployed and validation bytes',flush=True)
def selection():
    import replay20
    replay20.read('qualification',1)
def probe(a,fit,development):
    import short20 as s, cross20 as c, free20 as u, livecost as l, pathcost as p, opinions20 as op, corners20 as g
    for slot,model in enumerate([fit] if development or a not in c.ORD else c.FITS):
        c.check(a,slot,model,development,True)
    u.deepfree(a,True)
    if development or a in c.ORD:
        for port in [False,True]:
            l.check(a,port)
            p.checkcost(a,fit,port,True)
        for i,r in zip(g.indices(a),g.blocks.read(g.rectangle(a)),strict=True):g.checkcorn(a,i,r)
    op.auditop(a)
    if development or a in s.SHORT:s.work(a,[0,1] if development else s.SHORT[a],fit,True)
def practice():
    import routes20 as r, labelaudit as lab, corners20 as g
    probe('choice','pilot0',True)
    vp=r.View('pilot0')
    cases={}
    with ExitStack() as x:
        readers={k:r.opener(x,'pilot0',k) for k in r.OBS}
        solvers={k:x.enter_context(r.Suffix('pilot0',k)) for k in r.OBS}
        for i,t in enumerate(r.roots('exposed')):
            u={k:{str(d):r.ask(e,t['path'],'depth '+str(d)) for d in (3,4,5)} for k,e in readers.items()}
            rec=r.route('exposed',i,vp,solvers,{'arms':u})
            r.checkroute('exposed',i,rec,True,vp)
            cases[str(i)]=rec
    assert enc(cases)==zlib.decompress((R/'verification/routes-dev.z').read_bytes())
    lab.replaydev()
    z=[g.derive('choice',vv,vp) for vv in g.blocks.read(g.rectangle('choice'))]
    put('verification/rectangles.json',z)
    print('PASS choice, exposed routes, teacher checks and four positions',flush=True)
def one_lane(j):
    pin(2*j+2)
    f.check_tools()
    for a in f.runs()[j::5]:
        f.data(a)
        for k in f.kinds():
            result=f.train(a,k,True)
            print('refit',a,k,result['sha'][:20],flush=True)
def parallel(task):
    with f.cf.ProcessPoolExecutor(5) as pool:list(pool.map(task,range(5)))
def refit():
    parallel(one_lane)
    print('PASS deployed and raw models, checkpoints, non-timing optimizer trajectories')
def players():
    import entrants20 as b
    b.certify(True)
    b.verify(offline=True)
    print('PASS players and locked schedule',flush=True)
def mechanisms(j):
    import routes20 as routes
    pin(2+2*j)
    if j<len(routes.CROSS):probe(routes.CROSS[j],'f00',False)
def rebranches(j):
    import routes20 as routes
    routes.worker(j,offline=True)
def diagnose():
    import panel20,labelaudit
    panel20.select()
    labelaudit.check()
    parallel(mechanisms)
    parallel(rebranches)
    print('PASS deterministic search, trees, routes and analyst receipt identities',flush=True)
if __name__=='__main__':
    pin(0)
    globals()[sys.argv[1]]()
