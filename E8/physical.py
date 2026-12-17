"""Live measurements, once per cell. Never used by offline reconstruction."""
from meter import timed
from confirm import verify
from develop import pool
import sys
verify()
for i in [0,1]:
    for a,arm in enumerate(['test','replica'] if i==0 else ['replica','test']):
        seed=8600+100*i+10*a
        for j,(name,methods) in enumerate([('main',[15,64]),('bridge',[0,15])]):
            timed(arm+name,i,'main',arm,768,4,0,0,methods,seed+j,32,arm+'4')
for i in [1,0]:
    for a,arm in enumerate(['test','replica']):
        for j,(tag,n,d,e,p,methods) in enumerate([
            ('4',96,4,0,0,pool),('5',32,5,0,0,[0,1,5,7,15,64]),
            ('alt',96,4,1,0,[0,1,5,7,15,64]),('pvs',96,4,0,1,[0,1,5,7,15,64]),
            ('ray',96,4,2,0,[0,1,5,15,64])]):
            timed(arm+tag+'grid',i,'grid',arm,n,d,e,p,methods,9000+100*i+10*a+j,32,arm+tag)
