"""Independent replay of the unlabelled selection with a fully initialized root key."""
from util20 import *
def run():
 pin(0)
 target=O/'selection-check'
 target.mkdir(exist_ok=True)
 cpp=(R/'pick.cpp').read_text()
 assert cpp.count('positions[0]=first;')==1
 # Make root comparison defined even in a completely reversible game.
 src=O/'check_pick.cpp'
 src.write_text(cpp.replace('positions[0]=first;', 'positions[0]=first;keys[0]=sig.key();'))
 binary=O/'check_pick.exe'
 f=build(src,binary)
 t=clock()
 with (target/'counts.txt').open('wb') as out:
    sp.run([binary,O/'months.txt','320000','1050000',target,'500'],check=True,stdout=out)
 checks={}
 for k,x in obj('data/reservoir.json')['outputs'].items():
    checks[k]=sha(target/k)
    assert checks[k]==x,(k,x,checks[k])
 print('PASS',len(checks),clock()-t,flush=True)
 put('checks/initialized.json',dict(build=f,matched=checks))
if __name__=='__main__':run()
