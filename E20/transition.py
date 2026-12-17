"""Close pilot label acquisition and launch only not-yet-fitted development trials."""
from validation import *
import pilotinputs,qualify
def ready():
 for a in ['pilot0','pilot1','sel']:
    n=obj('corpora/'+a+'.json')['n']
    assert len(list(chunk(a).glob('*/done.json')))==math.ceil(n/BATCH),a
    assert not list(chunk(a).rglob('*.part'))
 for a in ['pilot1','sel']:
    if not (R/f'checks/{a}-cost.json').exists():
        pilotinputs.derive(a)
 assert obj('checks/initialized.json')['matched']==obj('data/reservoir.json')['outputs']
 if not (R/'pilot/runtime.json').exists():run()
 qualify.qualification()
 print(utc(),'qualification schedule created',flush=True)
if __name__=='__main__':ready()
