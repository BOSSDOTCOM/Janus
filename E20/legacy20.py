"""Recover earlier E19 exclusions and include all E19 books."""
from util20 import *
import runpy,io,contextlib
def lineage():
 with contextlib.redirect_stdout(io.StringIO()):
    prior=runpy.run_path('E11/data/overlap.py')
 roots={k[0] for k in prior['roots']}
 ids=prior['ids'];users=set()
 paths=set()
 for n,names in [(12,['openings','clockbook']),(13,['train','dev','test','rep']),(14,['pilot','main','second'])]+[(i,None) for i in range(15,20)]:
    prefix=root/f'E{n}'
    files=[prefix/(k+'.json') for k in names] if names else sorted((prefix/('data' if n==15 else 'books')).glob('*.json'))
    for f in files:
        for x in obj(f)['records_selected']:
            ids.add(x['game'])
            users.update(u[:24] for u in x.get('players',[]))
            paths.add(' '.join(x['moves']))
            roots.add(x['fen'].split()[0])
 for row in obj('../E13/castle.json')['Janus']:paths.add(' '.join(row['path']))
 summary={}
 for name,values in [('ids',ids),('users',users),('paths',paths),('roots',roots)]:
    f=O/(name+'.txt')
    f.write_bytes(('\n'.join(sorted(values))+'\n').encode())
    summary[name]=[len(values),sha(f)]
 print(summary,flush=True)
 put('data/legacy.json',summary)
if __name__=='__main__':lineage()
