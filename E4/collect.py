"""Run in a new working copy, after python build.py. No target timing before forecast."""
from build import *
import datetime,gzip
def stamp():return datetime.datetime.now().astimezone().isoformat()
assert __debug__ and not any(Path(n+'.csv').exists() for n in ('cal','dev','short','long','test'))
times={'start':stamp()}
times['cal']=invoke(['cal.exe'],'cal.csv')
times['dev']=invoke(['trial.exe','dev'],'dev.csv')
times['fit']=invoke([sys.executable,'predict.py'],'predict.log')
files=['predict.py','dev.csv','cal.csv','trial.exe','policy.txt','forecast.json','traces.csv']
Path('forecast.freeze').write_text(stamp()+'\n'+'\n'.join(digest(p)+' '+p for p in files)+'\n')
for phase in ['short','long','test']:
    times[phase]=invoke(['trial.exe',phase],phase+'.csv')
times['end']=stamp()
Path('elapsed.json').write_text(json.dumps(times,indent=2))
print(times)
for name in ('trial','cal'):
    asm=sp.check_output(['llvm-objdump','-d','--demangle','--no-show-raw-insn',name+'.exe'])
    Path(name+'.full.gz').write_bytes(gzip.compress(asm,mtime=0))
