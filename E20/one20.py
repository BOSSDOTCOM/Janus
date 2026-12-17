"""Clean one-iteration processes. Resolve a lifetime difference when reusing one command thread."""
from inspect20 import *
def build_one(name,portable=False):
 d=O/('diagnostic-'+name)
 # Generate the exact locked headers. Only add the thread-lifetime analogue outside the worker.
 singles(name,portable=portable)
 src=(R/'single.cpp').read_text()
 t='auto start=Clock::now();'
 clean=r'''
#ifndef HAS_MODEL
    std::fill_n(learned::table14,128,learned::Record14{});
#elif !defined(NN)
    std::fill_n(conventional::memo,128,conventional::Memo{});
#endif
'''
 (d/'private.cpp').write_bytes(replace(src,t,t+clean).encode())
 args=[]
 if name!='H':
    from validation import families
    w,b=families[name]
    args=['-DHAS_MODEL','-lbcrypt',f'-DBUCKETS={b}']
    if w>2:args+=['-DNN',f'-DWIDTH={w}','-DPOLICY=1']
    else:args.append(f'-DTERMS={w-1}')
 out=d/('one'+('P' if portable else '')+'.exe')
 build(d/'private.cpp',out,*args,'-Wno-unused-parameter',portable=portable)
 return out
