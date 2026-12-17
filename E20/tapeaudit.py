"""Confirm in the actual PE image that the paid computation contributes to the timed value."""
import tape20 as t
from util20 import *
import re
def audit():
    pin(0)
    dump=sp.check_output(['llvm-objdump','--no-show-raw-insn','-d','-C',t.exe]).decode('utf8')
    evidence=[]
    lines=dump.splitlines();fn=''
    for i,line in enumerate(lines):
        if line.endswith('>:'):fn=line
        m=re.search(r'Lens<(\d), 3>',fn)
        if 'cost_mask' in line and m:
            assert 'andl' in line and 'addl' in lines[i+1] and ',4)' in lines[i+1]
            evidence.append(dict(mode=t.modes[int(m[1])],function=fn,window=lines[i-5:i+3]))
    assert {v['mode'] for v in evidence}==set(t.modes[:3])
    counts={op:dump.count(op) for op in ['vpmaddwd','vpmulhrsw']}
    assert min(counts.values())
    put('verification/tape-code.json',dict(exe=sha(t.exe),sites=evidence,counts=counts))
    print('mask, indexed add, exact SIMD',len(evidence),counts)
if __name__=='__main__':audit()
