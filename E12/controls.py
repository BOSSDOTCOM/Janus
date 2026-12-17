from plan import *
for name,op,n,limit,flags,r in [
 ('mirror','Clone',4,'tc=inf nodes=3000',[],False),
 ('invert','Clone',4,'tc=inf nodes=3000',[],True),
 ('weak','Shallow',8,'tc=inf',['depth=1'],False),
 ('increment','Clone',3,'tc=0.35+0.004',[],False),
 ('fixed','Clone',3,'st=0.010 timemargin=10',[],False)]:
 cfg=setup(name,op,0,n,limit,['depth=4'] if name=='weak' else [],flags,r)
 run(cfg,root/'E12/pilot'/name)
