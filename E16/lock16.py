from common16 import *
import platform
def catalog():
 return {p.relative_to(loc).as_posix():sha(p) for p in sorted(loc.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='seal.json'}
if __name__=='__main__':
 t=sys.argv[1]
 if t=='seal':
    (loc/'seal.json').write_bytes(json.dumps(catalog(),separators=(',',':')).encode())
 elif t=='verify':
    assert load('seal.json')==catalog()
    for f in loc.glob('lock-*.json'):
        for k,h in load(f.name)['files'].items():assert sha(loc/k)==h,k
    print('manifest and locks pass',len(load('seal.json')))
 else:
    save('lock-'+t+'.json',dict(utc=stamp(),base=sp.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        python=sys.version,cc=sp.check_output(['clang++','--version'],text=True),host=platform.platform(),files=catalog()))
