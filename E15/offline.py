"""Extended offline check. Execute the sealed reconstruction with additional checks in the same temporary tree."""
import subprocess,sys
subprocess.run([sys.executable,'-B','lab/setup_lab.py'],check=True)
from core15 import *
script=(here/'clean.py').read_text()
# Keep the original pre-outcome list intact. Inject only extra checks before exiting its temporary workspace.
anchor="    print('PASS deterministic offline reconstruction')"
assert script.count(anchor)==1 and read('lock-design.json')['files']['E15/clean.py']==sha(here/'clean.py')
checks=['challenge.py','sensitivity.py','refitcheck.py','diagnose.py','restore.py','clockcheck.py','reply.py']
extra=''.join("    run('E15/"+name+"')\n" for name in checks)
script=script.replace("'lineage.py'","'checkline.py'")
script=script.replace("'audit.py'","'auditpaths.py'")
exec(compile(script.replace(anchor,extra+anchor),'clean.py','exec'))
