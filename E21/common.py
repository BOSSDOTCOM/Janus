"""E21 only. Source paths, checksums, refusal to overwrite and clock evidence."""
from pathlib import Path
import datetime as dt
import hashlib, json, os, shutil, subprocess as sp, sys, time, zlib
from contextlib import contextmanager
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OLD = ROOT / 'E20'
OUT = ROOT / 'out' / 'e21'
HEAD20 = 'a1ca158f0f17e3a5ad31db6f099bcb8d0253bfb2'
MANDATE = '59a3874bf2b1976b4a068824e0b4fd23fe9f69d38ac81188b6799e0257f2bdbe'
SF = ROOT / 'out/sf/stockfish/stockfish-windows-x86-64-universal.exe'
H = ROOT / 'E14/bin/new.exe'
N64 = OLD / 'fits/f00/Neural/model.jn'
PLAYER = OLD / 'players/Neural-native.exe'
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'out/ref12'))
OUT.mkdir(exist_ok=True, parents=True)
if (OUT/'llvm/bin/clang++.exe').is_file():
    os.environ['PATH'] = str(OUT/'llvm/bin') + os.pathsep + os.environ['PATH']
os.environ['TMP'] = os.environ['TEMP'] = str(OUT)

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='milliseconds')
def sha(file):
    with Path(file).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def digest(data):
    return hashlib.sha256(data).hexdigest()
def encode(x):
    return json.dumps(x, sort_keys=True, separators=(',',':'), allow_nan=False,ensure_ascii=False).encode()
def block(x):
    return zlib.compress(encode(x), 6)
def read(path):
    file = HERE/path
    data = file.read_bytes()
    if file.suffix=='.z':
        data = zlib.decompress(data)
    return json.loads(data)
def write(path, payload, *, replace=False):
    """Immutable unless refreshing a journal. A partial write stays visible on error."""
    file = HERE/path
    file.parent.mkdir(exist_ok=True,parents=True)
    if not isinstance(payload,bytes):
        payload = payload.encode() if isinstance(payload,str) else (block(payload) if file.suffix=='.z' else encode(payload)+b'\n')
    if not replace and file.exists():
        if file.read_bytes()!=payload:
            raise FileExistsError(f'conflicting sealed data in {file}')
        return sha(file)
    tmp = file.with_name(file.name+'.writing')
    with tmp.open('xb') as f:
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    if replace:
        tmp.replace(file)
    elif os.name=='nt':
        tmp.rename(file)
    else:
        os.link(tmp,file)
        tmp.unlink()
    return sha(file)
def git(*args, raw=False):
    result = sp.check_output(['git','-c','safe.directory='+ROOT.as_posix(),*args],cwd=ROOT)
    return result if raw else result.decode().strip()
def controls(live=False):
    assert sha(HERE/'Mandate.md') == MANDATE == (HERE/'Mandate.sha256').read_text().strip()
    for name, identity in read(OLD/'anchor.json')['pins'].items():
        if not name.startswith('out') or live:
            assert sha(ROOT/name) == identity, name
    assert sha(N64)==read(OLD/'manifest.json')['fits/f00/Neural/model.jn']
def resources():
    import ctypes as ct
    v=(ct.c_ulonglong*8)()
    v[0]=ct.sizeof(v)
    assert ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(v))
    return {'free_disk':shutil.disk_usage(ROOT).free,'free_memory':int(v[2]),'physical_memory':int(v[1]),'logical':os.cpu_count()}
def guard(lock='screen-lock.json'):
    for name, identity in read(lock)['files'].items():
        assert sha(ROOT/name)==identity,name
def seed(label):
    return int(digest(('Janus E21 | '+label).encode())[:16],16)
def stamp(obj):
    return digest(encode(obj))
def fixed_lane(cpu=2):
    import ctypes as ct
    k=ct.windll.kernel32
    assert cpu%2==0 and 0<=cpu<os.cpu_count()
    assert k.SetProcessAffinityMask(k.GetCurrentProcess(),1<<cpu)
    actual=ct.c_size_t()
    possible=ct.c_size_t()
    assert k.GetProcessAffinityMask(k.GetCurrentProcess(),ct.byref(actual),ct.byref(possible))
    assert actual.value==1<<cpu
    return actual.value
def pv(path):
    return 'startpos'+(' moves '+' '.join(path) if path else '')
def run(args, **kw):
    return sp.run([str(a) for a in args],check=True,cwd=ROOT,**kw)
