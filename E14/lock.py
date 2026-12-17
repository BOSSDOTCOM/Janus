from arena14 import *
tc='tc=0.25+0.003'
for name,a,b,n in [('DC','D','C',400),('CA','C','A',120),('DK','D','K',100),('DA','D','A',80),('HD','H','D',80),('visit','D','K',40)]:
 plan(name,a,b,'main',0,n,tc if name!='visit' else 'tc=inf nodes=30000')
for name,clock in [('repeat',tc),('slow','tc=0.5+0.006')]:plan(name,'D','C','second',0,80,clock)
for m in 'CD':plan(m+'sf',m,'SF','second',80,20,'tc=0.4+0.005')
save('pins.json',{str(p.relative_to(base)):sha(p) for p in [exe,sf,base/manager,binary('D'),binary('K'),*sorted((base/'out/e14').glob('*.exe'))]})
