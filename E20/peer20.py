"""Independent arithmetic for three headline diagnostic tables.
No imports of the experiment, chess code, or primary statistical library.
Only use after the evidence seal. Read the original blocks. Never time a player.
"""
import collections as C
import hashlib, json, math, os, re, struct, sys, zlib
from pathlib import Path
from statistics import fmean

here=Path(__file__).resolve().parent
eras=('rep','test')
arms=('H','Additive','Neural')
def read(path):
    return json.loads((here/path).read_bytes())
def check(a,b):
    assert math.isclose(a,b,rel_tol=1.e-10,abs_tol=1.e-11),(a,b)
def load(name):
    seen=set()
    for block in sorted((here/'measure'/name).glob('*/data.z')):
        payload=block.read_bytes()
        stamp=read(block.with_name('receipt.json'))
        assert hashlib.sha256(payload).hexdigest()==stamp['sha']
        for key,line in zip(stamp['keys'],zlib.decompress(payload).splitlines(),strict=True):
            row=json.loads(line)
            value=row['result']
            assert row['id']==key==value['i'] and key not in seen
            seen.add(key)
            yield value
    assert seen==set(range(200))

def advice():
    by=C.defaultdict(list)
    for period in eras:
        for idx in range(6):
            for z in load('advice-'+period+'-'+str(idx)):
                assert z['fit']=='f%02d'%(4*idx) and z['a']==period
                d,=[a for a in z['arms'] if a['d']==4]
                for judge in ['H','Neural']:
                    unique=set()
                    for idea in ['none','H','Neural']:
                        tag=judge+'-'+idea
                        q=d['final'][tag]
                        bill=[v for key,v in d['cost'] if key==tag]
                        assert len(bill) in (1,2) and min(bill)>0
                        final=fmean(bill)
                        prior=0.
                        if idea!='none':
                            tips=d['advice'][idea]
                            assert len(tips)==len(bill)
                            assert all(t['pv'][0]==q['first'] for t in tips)
                            prior=fmean(t['ns'] for t in tips)
                        # A player's first search and the final selected first move may differ.
                        for move in [q['first'],q['pv'][0]]:
                            value,line,n=d['forced'][judge][move]
                            assert n>0 and line[0]==move and value<=q['score']
                        assert value==q['score']
                        unique.add(value)
                        correct=int(d['forced'][judge][q['first']][0]==value)
                        audit={k:q[k] for k in ('n','evals','cut','qc','stand','retries','hits')}
                        by[tag].append(dict(**audit,correct=correct,prior=prior,ns=final,paid=prior+final))
                    assert len(unique)==1
    out={}
    expected=read('results/advice.json')['both']['pooledD4']
    for tag,vals in by.items():
        a,b=tag.split('-')
        assert len(vals)==2400
        row=out[tag]={key:fmean(v[key] for v in vals) for key in vals[0]}
        old=expected[a]['hints'][b]
        for key,v in row.items():check(v,old['correct'] if key=='correct' else old['mean'][key])
    for judge in ['H','Neural']:
        h=out[judge+'-H'];n=out[judge+'-Neural']
        for k in ['n','paid','ns']:check(1-n[k]/h[k],expected[judge]['compare'][k]['mean'])
        check(n['correct']-h['correct'],expected[judge]['compare']['accuracy']['mean'])
    print('PASS advice cells and forced values',sum(len(w) for w in by.values()),flush=True)
    return out

def extract(msg,count,expected,forced=None):
    """Read backwards until the last unbounded answer backing the move actually returned."""
    text=msg['lines']
    assert msg['requested']==expected and text[-1].startswith('bestmove ')
    lead=text[-1].split()[1]
    assert msg['best']==lead and (forced is None or lead==forced)
    got=None
    for line in reversed(text[:-1]):
        w=line.split()
        if not ('score' in w and 'pv' in w and 'nodes' in w and 'depth' in w):continue
        if 'lowerbound' in w or 'upperbound' in w:
            count['skippedBounds']+=1
            continue
        pv=w[w.index('pv')+1:]
        if pv[:1]!=[lead]:continue
        at=w.index('score')+1; unit=w[at];x=int(w[at+1])
        assert unit in ('mate','cp')
        cp=x if unit=='cp' else (10000-abs(x))*(1 if x>0 else -1)
        got=dict(cp=cp,mate=x if unit=='mate' else None,d=int(w[w.index('depth')+1]),n=int(w[w.index('nodes')+1]),pv=pv)
        break
    assert got==msg['answer'],(got,msg['answer'],text[-2:])
    count['requests']+=1
    count['missing']+=int(got is None)
    count['forced']+=int(forced is not None)
    return got
def decisions():
    by=C.defaultdict(list);obs={};checked=C.Counter()
    for a in eras:
        roots={q['i']:q['arms'] for q in load('free-'+a)}
        for record in load('opinions-'+a):
            i=record['i']; plays=roots.pop(i)
            for j,x in enumerate(record['choice']):
                budget=(12000,120000)[j]
                base=extract(x['free'],checked,budget)
                if not j:obs[a,i,'root']=(base,[])
                values={m:extract(u,checked,budget,m)['cp'] for m,u in x['force'].items()}
                choices={x['free']['best']}
                for family in plays.values():
                    for mode,v in family.items():
                        for q in v if mode=='T' else [v]:
                            choices.add(q['move'])
                assert choices.issubset(values)
                for k in range(24):
                    for name in arms:
                        key=(('f%02d/'%k) if k and name!='H' else '')+name
                        for limit,v in plays[key].items():
                            z=v[0] if limit=='T' else v
                            m=z['move']
                            gap=max(values.values())-values[m]
                            assert gap>=0
                            by[limit,j,name].append((m,min(gap,300),int(gap>=100)))
            for event in record['leaf']:
                key=(a,i,event['player'],event['slot'])
                assert key not in obs
                for j,msg in enumerate(event['labels']):
                    got=extract(msg,checked,(3072,24000)[j])
                    if not j:obs[key]=(got,event['pv'])
        assert not roots
        for response in load('corner-'+a):
            assert len(response['qs'])==4
            for u,branch in enumerate(response['qs']):
                ix=(a,response['i'],'corner',u)
                assert ix not in obs
                for j,msg in enumerate(branch['op']):
                    answer=extract(msg,checked,(12000,120000)[j])
                    if not j:obs[ix]=(answer,branch['path'])
    expected=read('results/decisions.json')['both']['comparisons']
    out={}
    for (mode,j,k),group in by.items():
        effort='high' if j else 'low'
        prior=expected[mode][effort]
        row=dict(loss=fmean(y for _,y,_ in group),severe=fmean(t for _,_,t in group))
        for metric,x in row.items():check(x,prior['roles'][k][metric])
        if k!='Neural':
            m=by[mode,j,'Neural']
            row.update(different=fmean(p[0]!=q[0] for p,q in zip(group,m,strict=True)),
                       rescued=sum(p[2]>q[2] for p,q in zip(group,m)),
                       damage=sum(p[2]<q[2] for p,q in zip(group,m)))
            old=prior['against'][k]
            check(row['different'],old['different']['mean'])
            assert row['rescued']==old['rescued'] and row['damage']==old['damage']
        out[mode+'/'+effort+'/'+k]=row
    assert len(by)==30
    print('PASS forced decisions, analyst messages',checked,flush=True)
    return out,dict(checked),obs

def static(obs):
    p=Path('measurement/score')
    rows=json.loads(zlib.decompress((here/p/'rows.z').read_bytes()))
    groups=C.defaultdict(list);roots=[]
    for i,z in enumerate(rows):
        a=z['a']
        if a not in eras:continue
        key=(a,z['i'])
        isRoot=z['producer']=='root'
        what=key+(('root',) if isRoot else (z['producer'],z['slot']))
        source,line=obs.pop(what)
        assert line==z['pv']
        assert (source is None)==(z['labels'][0] is None)
        if source is None:continue
        assert all(source[r]==z['labels'][0][r] for r in ('cp','mate'))
        if z['producer']=='corner':continue
        if isRoot:roots.append(i)
        else:
            assert z['producer'] in arms
            groups[key+(z['slot'],)].append(i)
    assert not obs
    sample=[i for slot in groups.values() if len(slot)==3 for i in slot]
    assert (len(roots),len(sample))==(394,3519)
    fmt=struct.Struct('<fii')
    def link(x):
        # Equivalent stable map, computationally distinct from the original.
        return (math.tanh(x/400.)+1)/2
    def evaluate(name):
        if name=='H':return [(x['H'],x['H']) for x in rows]
        path=here/p/(name+'.z')
        data=zlib.decompress(path.read_bytes())
        arr=[]
        for q,(flo,value,teacher) in zip(rows,fmt.iter_unpack(data),strict=True):
            lbl=q['labels'][0]
            assert teacher==(32767 if lbl is None else lbl['cp'])
            arr.append((flo,value))
        return arr
    players={k:[evaluate(('f%02d-'%j)+k) if k!='H' else evaluate(k) for j in range(24 if k!='H' else 1)]
             for k in (*arms,'MatchedLinear')}
    expected=read('results/static.json')['both']
    out={}
    for tag,indices,reference in [('roots',roots,expected['roots']['any']),('leaves',sample,expected['leaf']['common']['any'])]:
        out[tag]={}
        for k,h in players.items():
            losses={}
            for col,name in enumerate(('floatMSE','mse')):
                score=fmean((link(v[i][col])-link(rows[i]['labels'][0]['cp']))**2 for v in h for i in indices)
                check(score,reference['arms'][k][name])
                losses[name]=score
            out[tag][k]=losses
    print('PASS shared static predictions',len(rows),len(sample),len(roots),flush=True)
    return out
def main():
    if not __debug__:raise SystemExit('Use assertions')
    assert (here/'lock-evidence.json').is_file()
    tips=advice()
    actions,counts,samples=decisions()
    values=static(samples)
    path=here/'results/reread.json'
    raw=json.dumps(dict(prices=tips,actions=actions,labels=counts,predictions=values),sort_keys=True,separators=(',',':')).encode()
    if path.exists():assert path.read_bytes()==raw
    else:
        with path.open('xb') as f:f.write(raw)
    print('PASS diagnostic reconstruction',hashlib.sha256(raw).hexdigest())
if __name__=='__main__':main()
