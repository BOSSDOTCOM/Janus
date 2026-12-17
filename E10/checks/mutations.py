from quick import Path,here,tempfile,sp
pairs=[
 ('sense','return -down(-v);','return down(v);'),
 ('packing','tmp[i]=decode(x.w[i]);','tmp[i]=decode(x.w[i])^1;'),
 ('fingerprint','return recover(root,tmp,p)==b?2:0;','return 2;'),
 ('EP','bool ep=!who&&t==x.ep;','bool ep=false;'),
 ('rights','(b.rights<<7)','0'),
 ('promotion','int(k&7)','0'),
 ('history','x.half<8-d-q','x.half<=8-d-q'),
 ('horizon','j>=p+d+q-4','j>=p+d+q-5'),
 ('stale','||x.depth!=d',''),
 ('depth six','tmp[5]=x.w[5]&32767','tmp[5]=0')]
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    src=(here.parent/'codec.h').read_text()
    exe=p/'codec.exe'
    for label,old,new in pairs:
        assert old in src
        (p/'subject.h').write_text(src.replace(old,new))
        sp.run(['clang++','-O0','-std=c++20','-I'+tmp,'-I..','codec.cpp','-o',str(exe)],cwd=here,check=True)
        r=sp.run([exe],cwd=here,text=True,capture_output=True)
        print(label,r.returncode,r.stdout.strip(),flush=True)
        assert r.returncode==1 and r.stdout.startswith('REJECT')
