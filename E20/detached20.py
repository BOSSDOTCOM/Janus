"""Black-box deployment example with only the copied experimental executable and model."""
from util20 import *
from launch20 import bundle
import tempfile,queue,threading
def session(path,folder):
    exe,model,digest=path
    # Test outside normal tree, including paths with blanks. Use no installed Python package at runtime.
    work=folder/'Janus player'
    work.mkdir()
    player=work/'Janus test.exe'
    file=work/'a model.jn'
    player.write_bytes(Path(exe).read_bytes())
    file.write_bytes(Path(model).read_bytes())
    cmd=[player,file,digest]
    record=dict(exe=sha(player),file=sha(file),payload=digest)
    assert len(list(work.iterdir()))==2
    with sp.Popen(cmd,cwd=work,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,bufsize=1,text=True) as p:
        feed=queue.Queue()
        def read():
            for line in p.stdout:feed.put(line.strip())
            feed.put(None)
        threading.Thread(target=read,daemon=True).start()
        def through(text,word):
            p.stdin.write(text+'\n')
            p.stdin.flush()
            out=[]
            while True:
                line=feed.get(timeout=20)
                assert line is not None
                out.append(line)
                if line.startswith(word):return out
        try:
            config=through('uci','uciok')
            assert 'id name Janus 0.1' in config and any(v.endswith(' '+digest) for v in config)
            assert not any('option name Evaluation' in x for x in config)
            record['uci']=config
            seq='e2e4 e7e5 g1f3 b8c6 f1c4 g8f6'.split()
            assert through('ucinewgame\nisready','readyok')==['readyok']
            result=through('position '+position(seq)+'\ngo depth 4','bestmove ')
            witness=[]
            for s in result:
                if not s.startswith('info depth '):continue
                x=s.split()
                b=board(seq)
                pv=x[x.index('pv')+1:]
                for m in pv:b.push_uci(m)
                j=x.index('score')
                witness.append([int(x[2]),x[j+1],int(x[j+2]),int(x[x.index('nodes')+1]),pv])
            assert [w[0] for w in witness]==list(range(1,5)),result
            move=result[-1].split()[1]
            assert move==witness[-1][-1][0]
            record.update(path=seq,move=move,lines=witness)
            p.stdin.write('quit\n');p.stdin.flush()
            assert p.wait(timeout=6)==0 and not p.stderr.read()
        finally:
            if p.poll() is None:p.kill()
    for name,args in [('missing',[player,work/'absent.jn']),('changed',[player,file,'1'*64])]:
        q=sp.run(args,cwd=work,capture_output=True,input=b'uci\nquit\n',timeout=8)
        assert q.returncode==2 and b'uciok' not in q.stdout
        record[name]=q.returncode
    return record
def test(fit):
    pin(0)
    summary={}
    for k in ['Neural','Additive','MatchedLinear']:
        checks=[]
        for native in [False,True]:
            argv=bundle(fit,k,native)
            with tempfile.TemporaryDirectory(dir=O) as d:checks.append(session(argv,Path(d)))
        assert {a:x for a,x in checks[0].items() if a!='exe'}=={a:x for a,x in checks[1].items() if a!='exe'}
        print('PASS',k,fit,checks[0]['lines'][-1],flush=True)
        summary[k]=checks
    put(f'verification/detached-{fit}.json',summary)
if __name__=='__main__':test(sys.argv[1])
