"""A separate attack on validation. Never overwrite a tracked header."""
from pathlib import Path
import subprocess as sp,sys
p=Path('../out/e11')
p.mkdir(parents=True,exist_ok=True)
s=Path('bank.h').read_text()
edits=[
 ('return recover(f[i].b,w+i,p-i)==b;', 'return fault==1||recover(f[i].b,w+i,p-i)==b;'),
 ('if(!safe(b,d,q))return false;', 'if(fault!=2&&!safe(b,d,q))return false;'),
 ('unsigned mask=compress(kept,core::occ(root));','unsigned mask=compress(kept,core::occ(root));if(fault==3)mask=0;'),
 ('b.rights*16','(fault==4?0:b.rights)*16'),
 ('if(++epoch==0){std::fill(gen.begin(),gen.end(),0);epoch=1;}', 'if(++epoch==0){if(fault!=5)std::fill(gen.begin(),gen.end(),0);epoch=1;}'),
 ('return generated(e);','return fault==6||generated(e);'),
 ('(std::min(7,b.half)<<6)','((fault==7?0:std::min(7,b.half))<<6)'),
 ('int i=M==2','if(fault==8&&j>0)++j;int i=M==2'),
 ('if(!safe(old,d,q))','if(fault!=9&&!safe(old,d,q))'),
 ('if(M!=20&&old.ep!=b.ep','if(fault==10)old.ep=b.ep; if(M!=20&&old.ep!=b.ep')]
for old,new in edits:
 assert s.count(old)==1,old
 s=s.replace(old,new)
s=s.replace('#pragma once','int fault=0;')
(p/'fault.cpp').write_text(s+'\n'+Path('audit/attacks.inc').read_text())
exe=p/'fault.exe'
sp.run(['clang++','-std=c++20','-O2','-I.',str(p/'fault.cpp'),'-o',str(exe)],check=True)
for i in range(11):
 result=sp.run([str(exe),str(i)],capture_output=True,text=True)
 print(i,result.returncode,result.stdout.strip(),flush=True)
 assert result.returncode==int(i>0) and result.stdout.startswith('REJECT' if i else 'PASS')
