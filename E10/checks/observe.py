from quick import build, sp, here, tempfile, Path
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    build(p)
    (p/'fixture.h').write_text((p/'fixture.h').read_text().replace('memory.h','../engine/proof.h'))
    s=(here.parent/'memory.h').read_text()
    s=s.replace('class Worker {','class Worker {public:')
    s=s.replace('trail,p,d,q,frame.hash','trail,p,d,q,collide?0:frame.hash')
    i=s.index('    Reply prove(')
    s=s[:i]+'''    Reply prove(int p,int d,int q,int a,int b,bool follow,full::Line& line){
        auto z=compute(p,d,q,a,b,follow,line);
        judge(p,a,b,trail,{z.score,line},z.backed);
        return z;
    }
'''+s[i:].replace('Reply prove(','Reply compute(')
    (p/'observer.h').write_text(s)
    exe=p/'check.exe'
    sp.run(['clang++','-O2','-std=c++20','-I'+tmp,'-I..','observed.cpp','-o',str(exe)],cwd=here,check=True)
    sp.run([exe],cwd=here,check=True,timeout=120)
