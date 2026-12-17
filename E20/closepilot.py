"""Close the complete selection campaign before any calculation using outcomes."""
from qualify import *
import replay20,guard20,compare20,stats20,stress20,sizing,policies
def close():
 assert len(list((R/'qualification/games').glob('*/checked.json')))==70
 if not (R/'checks/qualification-ledger.json').exists():replay20.read('qualification')
 select()
 h=obj('checks/qualification-ledger.json')
 p=obj('qualification/points.json')
 assert [(y['tag'],y['index'],y['point']) for y in h]==[(z[2],z[4],z[5]) for z in p] and len(h)==1400
 guard20.negative()
 compare20.fixture()
 if not (R/'power.json').exists():stats20.power()
 stress20.run()
 sizing.summarize()
 print('ready',utc(),flush=True)
if __name__=='__main__':close()
