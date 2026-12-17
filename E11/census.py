from pathlib import Path
import sys,subprocess as sp
out=Path('../out/e11')
out.mkdir(parents=True,exist_ok=True)
s=Path('../E10/memory.h').read_text()
s=s[:s.index('inline Result solve')]+''' } 
#include "count.inc"
'''
s=s.replace('#include "store.h"','#include "count.h"').replace('Bank<M> cache','Census<M> cache').replace('if(d&&p)cache.put','if(d&&p)cache.put').replace('if(d==depth-1)continue;', 'if((plan==0&&d==depth-1)||(plan==2&&d<depth))continue;')
(out/'census.cpp').write_text(s.replace("Worker","Measured"))
sp.run(['clang++','-std=c++20','-O3','-march=native','-I.',str(out/'census.cpp'),'-o',str(out/'count.exe')],check=True)
with open(sys.argv[1],'wb') as f:sp.run([str(out/'count.exe')],stdout=f,check=True)
