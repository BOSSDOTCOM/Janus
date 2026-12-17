"""Construct a temporary E7 header for priority interventions and retain only the patch recipe."""
from pathlib import Path
import hashlib,tempfile
base=Path(__file__).resolve().parents[2]
def src(name,expected):
    raw=(base/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==expected
    return raw.decode('utf-8-sig')
engine=src('engine/search.h','3ec229063c32e8dd98fcdb616ac4779d59eb280a0fbc0bbb4323ccca7443f4cf')
exp=src('E7/experiment.h','2a31331dfd9439cb30958bd0b3ac9b30b89e59a72790ce11d7d6497552fdb1d7')
patches={
    'struct Search{':'''struct Search{
    bool ttFirst=false;
    int align=0, conflict=0, firstPly=-1, firstPv=-1, firstTt=-1;''',
    'if(k==principal)return 9000000;':'''if(ttFirst&&k==hint)return 9500000;
        if(k==principal)return 9000000;''',
    '        Ranked a[256];':'''        if(d&&principal>=0&&hint>=0){
            bool p=false,t=false;
            for(int i=0;i<n;i++){p|=key(moves[i])==principal;t|=key(moves[i])==hint;}
            if(p&&t){
                if(principal==hint)++align;
                else if(!conflict++){firstPly=ply;firstPv=principal;firstTt=hint;}
            }
        }
        Ranked a[256];'''
}
for a,b in patches.items():
    assert engine.count(a)==1
    engine=engine.replace(a,b)
text=exp.replace('#include "../engine/search.h"',engine)
(Path(tempfile.gettempdir())/'janus_e8_channel.h').write_bytes(text.encode())
