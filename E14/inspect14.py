from lib import *
import re,ctypes
pin(10)
buf=ctypes.create_string_buffer(16384);n=ctypes.c_ulong(len(buf))
assert ctypes.windll.kernel32.GetLogicalProcessorInformationEx(0,buf,ctypes.byref(n))
masks=[];i=0
while i<n.value:
 masks.append(hex(int.from_bytes(buf[i+32:i+40],'little')))
 i+=int.from_bytes(buf[i+4:i+8],'little')
print('physical masks',masks)
print(sp.check_output(['clang++','--version'],text=True))
obj=sp.check_output(['llvm-objdump','-d','-C','--no-show-raw-insn',binary('K')],text=True)
for chunk in obj.split('\n\n'):
 line=chunk.splitlines()[0] if chunk else ''
 if 'science::' in line:
    print(line[:145],len(chunk.splitlines()),'popcnt',chunk.count('popcnt'),'vpop',chunk.count('vpop'),'pext',chunk.count('pext'))
    if 'taxcolor' in line:
        print('\n'.join(chunk.splitlines()[-35:]))
        assert chunk.count('popcnt')>4
for file in ('bench','safe'):
 rows=[list(map(int,t.split())) for t in (root14/(file+'.log')).read_text().splitlines()[1:]]
 print(file,{m:round(st.median(t/n for _,k,n,s,t in rows if k==m),2) for m in sorted({v[1] for v in rows})})
