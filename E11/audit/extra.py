from pathlib import Path
import sys,subprocess as sp
exe=Path('../out/e11/emit.exe')
sp.run(['clang++','-std=c++20','-I.','-O2','audit/emit.cpp','-o',exe],check=True)
f=exe.with_suffix('.txt')
f.write_bytes(sp.check_output([exe]))
sp.run([sys.executable,'-B','audit/logic.py',f],check=True)
sp.run([sys.executable,'-B','audit/break.py'],check=True)
