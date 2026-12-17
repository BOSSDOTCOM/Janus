"""The post-result challenge notebook. All sources are local. No additional competitive outcomes."""
import explorer20 as ex
import cross20 as cr
import endtrace20 as proof
import zlib
from evidence20 import *
def example():
    info=obj('verification/ending/pairs.json')['rows'][9]
    raw=zlib.decompress((R/'verification/ending/proof.z').read_bytes())
    v=proof.View()
    rows=[]
    src=obj('results/endtrace.json')['pair9']
    for z,s,g in zip(src,obj('results/split.json'),obj('results/endgrain.json')['trees'],strict=True):
        pos=info['roots'][z['context']]
        b=chess.Board(pos['fen'])
        assert s['d']==g['d']==z['d'] and s['context']==g['context']==z['context']
        paths=[z['line']]
        if z['d']==5 and z['context']==0:
            paths.append(['g6f7','d2d3','f7e7','g2f2','e7d8'])
            branches=proof.solve(b,5,v,{},paths[-1])
            assert z['branch']==branches['branch']
        scores=s['attempts'][-1]['cases'][-1]
        outcomes=[]
        for pv in paths:
            statuses=proof.replay(b,pv,v,'Neural',z['value'],raw)
            outcomes.append(dict(pv=pv,rank=statuses,end=ex.line(b,pv),san=b.variation_san([chess.Move.from_uci(m) for m in pv])))
        assert len({m['end'] for m in outcomes})==1
        assert outcomes[0]['rank']==z['ranks']
        rows.append(dict(fen=b.fen(),eval=z['branch'],outcome=pos['all'],correct=pos['answer'],float=g['gap']['F'],
           independent=s['lower'],shared=s['minimum'],margin=s['margin'],freedom=s['distinct'],witness=scores['solved'],count=len(scores['witness']),paths=outcomes))
    return rows
def positions():
    out=[]
    for a in ('test','rep'):
        raw=[{r['i']:r for r in cr.blocks.read(cr.sets(a,t))} for t in range(6)]
        labels={q['i']:ex.teachers(q['choice']) for q in cr.blocks.read('opinions-'+a)}
        for i,h in enumerate(cr.roots(a)):
            b=board(h['path']);rows=[]
            for t,fit in enumerate(cr.FITS):
                entry=raw[t][i];assert entry['fit']==fit
                v=next(y for y in entry['arms'] if y['d']==4)
                result=ex.bundle(v,b)
                d={}
                for k,c in result['arms'].items():
                    adviser=k.split('-')[1]
                    d[k]=[c['first'],c['pv'],c['n'],c['score'],mean(c['cost']),mean(result['hints'][adviser]['cost']) if adviser!='none' else 0,c['firstScore'],c['end']]
                rows.append(d)
            evidence={str(s):{m:t['cp'] if t else None for m,t in v['rank'].items()} for s,v in labels[i].items()}
            out.append([a,i,b.fen(),rows,evidence])
    assert len(out)==400
    return out
def create():
    pin(0);guard(False)
    match=obj('results/composition.json')
    for g in match.values():
        del g['tables']['joint']
        assert all(x['unsupported']==0 for x in g['tables'].values())
    data=dict(example=example(),positions=positions(),matches=match,contracts=cr.FITS,price=obj('results/utility.json'))
    def read(name):return (R/name).read_text(encoding='utf-8')
    template=read('instrument.html').replace('A neural evaluator on the CPU','Three reversals').replace('CPU · NNUE','POST-HOC').replace('Research notebook','Companion notebook')
    js=read('desk.js')
    core=js[:js.index('const pages=')]+js[js.index('function array('):js.index('function relevant(')]
    code=core+read('turns.js')
    items=json.dumps(ex.stripped(data),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    assert '</script' not in code
    out=template.replace('@@field.css@@',read('field.css')+read('turns.css')).replace('@@desk.js@@',code).replace('@@data@@',items)
    dest=(O/'turn-review.html') if 'review' in sys.argv else R/'Reversals.html'
    if 'review' in sys.argv:dest.write_bytes(out.encode())
    else:put(dest,out.encode())
    print('PASS',len(out.encode()),'bytes',sha(dest))
if __name__=='__main__':create()
