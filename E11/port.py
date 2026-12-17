"""Separate post-selection port check and exploratory grid."""
from pathlib import Path
import sys,subprocess as sp,csv,hashlib
sys.path.insert(0,'../engine')
import recognize
out=Path('../out/e11')
out.mkdir(exist_ok=True,parents=True)
recognize.generate()
inc=recognize.out
source=Path('../E10/lab.cpp').read_text()
s=source.replace('#include "games.h"','#include "games.h"\n#include "../engine/compact.h"\n#include "recognition.h"')
s=s[:s.index('    if(m==99')]+'''    need(!a&&(m==94||n==1024)&&e<2,"domain");
    if(m==91){auto r=compact_proof::solve(g,d,1,e);return {r.answer,r.visits,{}};}
    auto r=recognition::solve(g,d,1,e,n);return {r.answer,r.visits,{}};
}
'''+s[s.index('U cpu()'):]
s=s.replace('    need(argc==10','''    if(argc==1){
        initialize();
        cout<<sizeof(recognition::detail::Worker)<<" "<<sizeof(recognition::detail::Slot)<<'\\n';
        string a;int d,j,e,n;
        auto t=read("test"),r=read("replica");
        while(cin>>a>>j>>d>>e>>n){
            auto v=recognition::solve((a=="test"?t:r)[j].path,d,1,e,n);
            cout<<v.answer.value<<' '<<v.visits<<' ';
            for(int i=0;i<v.answer.line.length;i++)cout<<v.answer.line.moves[i]<<'.';
            cout<<'\\n';
        }
        return 0;
    }
    need(argc==10''')
(out/'port.cpp').write_text(s)
folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path('raw')
g=[];want=[]
for a in ('test','replica'):
 ids=[l.split('|')[1] for l in Path('data',a+'.txt').read_text().splitlines()]
 for tag in ('4','5','6','7','alt','cap'):
  for r in (x for x in csv.DictReader(open(folder/(a+tag+'.csv'))) if x['m']=='15'):
   g.append(' '.join([a,str(ids.index(r['game'])),r['d'],r['ev'],r['slots']]))
   want.append(' '.join([r['value'],r['n'],r['pv']]))
for k,flags in enumerate([['-march=native'],['-march=native','-falign-functions=64','-falign-loops=32'],['-DCORE_PORTABLE']]):
 exe=out/('port'+str(k)+'.exe')
 sp.run(['clang++','-std=c++20','-O3','-DFAST10','-I../E10','-I../engine','-I'+str(inc),*flags,out/'port.cpp','-o',exe],check=True)
 sizes,*ans=sp.check_output([exe],input='\n'.join(g)+'\n',text=True,timeout=120).splitlines()
 assert ans==want and sizes=='67784 16'
 print(k,len(ans),'matched',sizes,flush=True)
if '--grid' in sys.argv:
 for i in range(2):
  for j,a in enumerate(('test','replica')):
   f=Path('port',a+str(i)+'.csv');f.parent.mkdir(exist_ok=True)
   if f.exists():continue
   with f.open('xb') as stream:
    result=sp.run([out/('port'+str(i)+'.exe'),'grid',a,'8','6','0','0','91,94,94:4092',str(2140+i*2+j),'4'],stdout=stream,check=True,stderr=sp.PIPE)
   print(f,result.stderr.decode().strip())
