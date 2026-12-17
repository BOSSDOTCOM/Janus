"""Status, no hidden score peeks. Optionally block until a specified block count."""
from util20 import *
def progress():
 n=0;rows=0;seconds=0;per=Counter();bycpu=Counter()
 start=utc()
 for f in sorted((R/'paid').glob('f??/*/done.json')):
    q=obj(f)
    start=min(start,q['segments'][0]['utc'])
    n+=1;rows+=q['check']['n'];per[f.parent.parent.name]+=1
    seconds+=q['seconds']
    bycpu[q['segments'][-1]['cpu']]+=1
 return n,rows,seconds,per,bycpu,start
def report():
 n,rows,s,per,cpus,began=progress()
 if not n:print('none');return
 slow=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(began)).total_seconds()
 todo=1008-min(cpus.values()) if len(cpus)==5 else 1008
 days=todo*s/n/3600
 print(utc(),n,'/5040',rows,'questions',round(s,1),'worker s,',round(s/rows*1e3,3),'ms/q,',round(slow,1),'wall s')
 print(dict(per),dict(cpus),round(days,2),'h slowest lane at mean pace')
 print('open',[f.parent.parent.name+'/'+f.parent.name for f in sorted((R/'paid').glob('f??/*/*.part'))])
 print('receipted lanes',len(list((R/'charges').glob('*.json'))))
if __name__=='__main__':report()
