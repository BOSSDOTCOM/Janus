"""Stage journal and machine-readable checklist. Run from the Janus root."""
from pathlib import Path
import hashlib, sys, datetime as dt, json, subprocess as sp
root=Path('E20')
stages=['inherit','research','smoke','pilot','design','training','players','diagnostics','matches','evidence','inference','review','explorer','reconstruct','report']
def now():return dt.datetime.now().astimezone().isoformat(timespec='seconds')
def head():return sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
def digest(f):return hashlib.file_digest(Path(f).open('rb'),'sha256').hexdigest()
def write(p,v):
 t=p.with_suffix('.next');t.write_text(v,encoding='utf-8');t.replace(p)
def note(stage,activity,units,eta,resume,job='none',passed='',locks=''):
 p=root/'ledger.json'
 old=json.loads(p.read_bytes()) if p.exists() else dict(history=[],completed=[],frozen={'mandate':digest(root/'Mandate.md'),'baseline':head()})
 done=list(dict.fromkeys(old['completed']+passed.split()))
 frozen=dict(old['frozen'])
 for f in locks.split():frozen[f]=digest(root/f)
 current=dict(at=now(),stage=stage,head=head(),activity=activity,units=units,remaining_estimate=eta,next_command=resume,active=job)
 history=old['history']+[current]
 pending=[k for k in stages if k not in done]
 write(p,json.dumps(dict(current=current,completed=done,outstanding=pending,frozen=frozen,history=history),indent=2)+'\n')
 def entry(i):
    return f"* {i['at']} **{i['stage']}** · {i['activity']} · {i['units']} · ETA {i['remaining_estimate']} · {i['active']} · `{i['next_command']}` · {i['head'][:10]}"
 write(root/'Progress.md','# E20 progress\n\n'+entry(current)+'\n\nVerify running IDs, partials, Git history and locks before any restart. [Ledger](ledger.json) · [Mandate](Mandate.md)\n\n'+
    '\n'.join(f"- [{'x' if k in done else ' '}] {k}" for k in stages)+'\n\n## History\n\n'+'\n\n'.join(map(entry,history))+'\n')
if __name__=='__main__':note(*sys.argv[1:])
