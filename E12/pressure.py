from plan import *
from observe import *
import statistics
def memory(pid):
 kernel=ctypes.windll.kernel32
 proc=kernel.OpenProcess(0x410,0,pid)
 class Metrics(ctypes.Structure):
    _fields_=[('size',ctypes.c_ulong),('faults',ctypes.c_ulong)]+[(k,ctypes.c_size_t) for k in 'peak ws pp p np n pagePeak page'.split()]
 m=Metrics()
 assert ctypes.windll.psapi.GetProcessMemoryInfo(proc,ctypes.byref(m),ctypes.sizeof(m))
 kernel.CloseHandle(proc)
 return [m.peak,m.ws]
def main():
 pin(4)
 rows=[]
 with Client() as c:
    c.query('startpos','depth 4')
    print('before',memory(c.p.pid))
    for pressure in [False,True]:
        p=sp.Popen([sys.executable,'-c','while True: pass']) if pressure else None
        try:
            for i in range(160):
                pos,b=sample(i%10)
                go=['movetime 1','movetime 5','movetime 20','wtime 1 btime 1','wtime 25 btime 25 movestogo 1','wtime 250 btime 250 winc 5 binc 5','nodes 1','infinite'][i%8]
                c.send('ucinewgame')
                if go=='infinite':
                    c.send('position '+pos+'\ngo infinite')
                    time.sleep([0,.001,.003,.007][i//8%4])
                    t=now();c.send('isready\nstop')
                    z=c.until('bestmove')
                    elapsed=(now()-t)/1e6
                    assert 'readyok' in z and b.is_legal(chess.Move.from_uci(z[-1].split()[1]))
                else:
                    r=c.query(pos,go);validate(b,r);elapsed=r['wall']
                rows.append([pressure,i,go,elapsed])
        finally:
            if p:p.terminate();p.wait()
        print(pressure,memory(c.p.pid))
        for t in sorted({s for a,i,s,v in rows}):
            z=sorted(v for a,i,s,v in rows if a==pressure and s==t)
            print(t,'p50 p95 max',*[round(v,3) for v in [statistics.median(z),z[18],z[-1]]])
    for i in range(1000):
        c.send('ucinewgame\nposition startpos\ngo infinite searchmoves g1f3\nstop')
        assert c.until('bestmove')[-1]=='bestmove g1f3'
        if i%250==249:print(i+1,memory(c.p.pid))
 with open(root/'E12/pressure.json','x') as f:json.dump(rows,f)
if __name__=='__main__':main()
