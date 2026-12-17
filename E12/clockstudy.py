"""Additional fixed-clock sample, separate registration, no change to primary."""
from plan import *
here=root/'E12'
if '--sample' in sys.argv:
 # Use E12's frozen generator on another period and exclude prior families.
 old=json.load(open(here/'openings.json'))['records_selected']
 seen={e['fen'].rsplit(' ',2)[0] for e in old}|{' '.join(e['moves'][:6]) for e in old}
 src=(here/'sample.py').read_text().replace('2019-02','2022-05').replace('openings.json','clockbook.json').replace('seen=set();','seen=set(prior);').replace('192','100').replace('1201','1221')
 exec(compile(src,'clock-generator','exec'),{'__file__':str(here/'sample.py'),'__name__':'__main__','prior':seen})
elif '--lock' in sys.argv:
 cfg=json.load(open(here/'config/clock.json'))
 cfg.update(book='E12/clockbook.json',slice=[0,100],seed=121004,limits=['tc=0.4+0.004'])
 cfg['pins'].pop(str(Path('E12/openings.json')))
 cfg['pins'][str(Path(cfg['book']))]=sha(root/cfg['book'])
 with open(here/'config/wall.json','x') as f:json.dump(cfg,f,indent=1)
else:run(json.load(open(here/'config/wall.json')),here/'matches/wall')
