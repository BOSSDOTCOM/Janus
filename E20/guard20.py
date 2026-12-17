"""Adversarial protocol checks. These do not write into the archived raw streams."""
from fit20 import *
from replay20 import identity
from stats20 import paired
import copy
def restrict(a,b):
 assert len(a)==len(set(a)) and not set(a).intersection(b)
def verify_sample(z,raw,expect):
 ref=list(unpack(z))
 assert [v for v,t in ref]==raw
 assert hashlib.sha256(z).hexdigest()==expect
def negative():
 defects=[]
 def reject(s,f,*args):
    try:f(*args)
    except AssertionError:defects.append(s)
    else:raise RuntimeError(s)
 a=list(records('qual'))[:30]
 u=[x['game'] for x in a];assert len(set(u))==30
 restrict(u[:20],u[20:]);reject('same game',restrict,u[:20],u[17:])
 reject('late',affordable,14400.01,14400)
 q=obj('qualification/schedule.json')[0]
 n=q['tag']+'-0';cfg=obj('qualification/config/'+n+'.json')
 meta=obj('qualification/games/'+n+'/run.json')
 identity(cfg,0,meta,q['players'])
 reject('wrong opponent',identity,cfg,0,meta,q['players'][::-1])
 mix=copy.deepcopy(cfg);mix['players'][1]['args']=['option.Model=16']
 reject('wrong H',identity,mix,0,dict(meta,config=mix),q['players'])
 a=chunk('sel')/'0000/records.z';data=zlib.decompress(a.read_bytes())
 expected=hashlib.sha256(data).hexdigest()
 raw=[x for x,t in unpack(data)]
 verify_sample(data,raw,expected)
 mutated=bytearray(data);mutated[2]^=16
 reject('score altered',verify_sample,mutated,raw,expected)
 raw[0]['cp']=-raw[0]['cp'] or 1
 reject('sign label',verify_sample,data,raw,expected)
 groups={f:{str(10000*f+j):dict(w=1,b=.5) for j in range(200)} for f in range(24)}
 assert paired(groups,24,200)['wdl']==[4800,4800,0]
 reject('fits as games',paired,groups,9600,200)
 groups[0]['0']={'w':1}
 reject('color alias',paired,groups,24,200)
 put('checks/guards.json',dict(rejected=defects))
 print(defects)
if __name__=='__main__':negative()
