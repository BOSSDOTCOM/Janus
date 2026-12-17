"""Synchronous physical run wrapper. One invocation occupies this terminal until its requested stages close.
The inner scripts own the outputs. No retries, timers, schedule changes, or controller modifications.
"""
from util20 import *
import re
schedule={
 'fit':['fit20.py fit'],
 'verify':['alternate20.py checkpaid','alternate20.py compare','invoice20.py rollout','chargebook.py account',
           'entrants20.py certify seals','detached20.py f00'],
 'play':['protect.py play'],
 'replay':['replay20.py protected'],
 'panel':['panel20.py screen'],
 'advice':['cross20.py run'],
 'free':['free20.py run'],
 'latency':['livecost.py run','pathcost.py run'],
 'trace':['tape20.py run'],
 'trees':['short20.py run','routes20.py run'],
 'opinions':['opinions20.py run','corners20.py run','labelaudit.py run'],
 'views':['static20.py matrix','tinybench20.py run'],
}
# A stopped invocation requires operator reconciliation, not an automatic second instance.
def closure(tag,token):
    src=R/'physical'/tag
    f=src/'closed.json'
    if f.exists():
        final=obj(f)
        assert final['commands']==schedule[tag] and final['lock']==token
        for s in final['steps']:
            p=src/s['receipt']
            assert sha(p)==s['sha'] and obj(p)['status']==0
        return final
    return None
def record(tag):
    stage=list(schedule).index(tag)
    condition='design' if stage<2 else 'players'
    token=sha(R/('lock-'+condition+'.json'))
    if closure(tag,token):print('Sealed',tag,flush=True);return
    if stage>0:
        before=list(schedule)[stage-1]
        key=sha(R/('lock-'+('design' if stage<=2 else 'players')+'.json'))
        assert closure(before,key),('finish first',before)
    if stage==0:
        assert len(list((R/'charges').glob('f??-?.json')))==120 and not any((R/'paid').rglob('*.part'))
        assert all((R/'verification/invoices'/f'f{i:02}.json').is_file() for i in range(24))
    assert not (R/'lock-evidence.json').is_file()
    dest=R/'physical'/tag
    def require_ready():
        assert not any(dest.glob('*/*.running')),('Run unresolved',tag)
        for old in dest.glob('*/attempt.json'):
            q=obj(old)
            if q['status']!=0:
                note=obj(old.parent/'reconciled.json')
                assert note['sha']==sha(old) and note['reason'] and note['disposition']=='resume missing only'
    require_ready()
    passed=[]
    for j,command in enumerate(schedule[tag]):
        stem='%02d-'%j
        past=sorted(dest.glob(stem+'*/attempt.json'))
        if past and obj(past[-1])['status']==0:
            last=past[-1]
            assert obj(last)['command']==command and obj(last)['lock']==token
        else:
            path=dest/(stem+str(len(past)))
            path.mkdir(parents=True,exist_ok=False)
            args=[sys.executable,'-B','E20/'+command.split()[0],*command.split()[1:]]
            binary=sha(args[2])
            t=clock();started=utc()
            child=sp.Popen(args)
            detail=dict(command=command,index=j,lock=token,parent=os.getpid(),worker=child.pid,source=binary,start=started)
            running=path/'process.running'
            put(running,detail)
            print('BEGIN',tag,command,started,child.pid,flush=True)
            status=child.wait()
            last=path/'attempt.json'
            put(last,dict(**detail,stop=utc(),seconds=clock()-t,status=status))
            running.rename(path/'start.json')
            print('END',tag,command,utc(),status,round(clock()-t,2),'s',flush=True)
            if status:raise SystemExit(status)
        passed.append(dict(receipt=last.relative_to(dest).as_posix(),sha=sha(last)))
    put(dest/'closed.json',dict(stage=tag,commands=schedule[tag],lock=token,steps=passed))
    assert closure(tag,token)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable Python assertions')
    if not sys.argv[1:]:print(schedule)
    for tag in sys.argv[1:]:record(tag)
