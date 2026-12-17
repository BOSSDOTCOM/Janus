"""Disposable faults, no writes to any input."""
from lineage import *
from score import identity,checkassignment
from copy import deepcopy
def reject(name,f):
 try:f()
 except AssertionError:print('caught',name)
 else:raise AssertionError('missed '+name)
def signed(x,g):
 a,b=x['moves']
 assert g==x['teacher'][a]['cp']-x['teacher'][b]['cp']
def main():
 a=dict(index=5,white='Janus');b=dict(index=5,white='Control')
 checkassignment([a,b],[5])
 reject('color',lambda:checkassignment([a,a],[5]))
 reject('duplicate',lambda:checkassignment([a,b,b,a],[5,5]))
 c=read('config/HC-0.json');identity(c)
 c['players'][0]['args']=['option.Model=13']
 reject('model',lambda:identity(c))
 z=sample('l2')[0]
 reject('mirrored root',lambda:disjoint(z,set(),set(),{placement(chess.Board(z['fen']).mirror())}))
 for i in read('training/selection.json')['R']:
    x=read(f'label/{i:04}.json')
    g=rawdiff(x)
    if g:break
 signed(x,g);reject('sign',lambda:signed(x,-g))
 p=sample('train')[i]
 checklabel(x,p)
 stale=deepcopy(x);stale['a'][0]['iters'][-1]['pv']=[x['moves'][1]]
 reject('stale PV',lambda:checklabel(stale,p))
 a=read('witness.json')['Parent']
 reject('foreign search',lambda:equal(a[0],a[2]))
def equal(u,v):assert u==v
if __name__=='__main__':main()
