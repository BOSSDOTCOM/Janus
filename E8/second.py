"""Leave the first worker independently reproducible. Derive the mixed ranking worker."""
from pathlib import Path
s=Path('search.h').read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace('#include "rules.h"','#include "rules.h"\n#include "admission.h"')
replace('if(mode || (flags&see)){','''if((mode>=13&&mode<=15)||mode==18||mode==19||mode>=50){
                auto planNow=plan(mode,depth);
                bool risky=!m.promo&&values[m.piece]>v+10;
                if(risky&&planNow.type==1)
                    risky=core::geometry::attackers(b,b.side^1,m.to,core::occ(b)&~(1ull<<m.from));
                if(risky&&planNow.type==2){stats.exchanges++;risky=swap_score(b,m)<-10;}
                if(risky){
                    extra.demoted++;
                    return (mode==19?-1000000:500000)+w;
                }
                return 4000000+w;
            }
            if(mode || (flags&see)){''')
replace('return (flags&history)?hist[b.side][k/8]:0;','''int value=(flags&history)?hist[b.side][k/8]:0;
        if((mode>=13&&mode<=15)||mode==18||mode>=50){
            if(value>=plan(mode,depth).need)value+=1000000;
        }
        return value;''')
replace('if(mode>=5&&mode<=8)','if((mode>=5&&mode<=8)||mode==16||mode==17)')
replace('if(mode==5){','if(mode==5||mode==16||mode==17){')
replace('std::min(begin+3,j)','std::min(begin+(mode==16?1:mode==17?6:3),j)')
Path('second.h').write_text(s)
for filename,old,new,out in [('games.h','search.h','second.h','secondgames.h'),('run.h','games.h','secondgames.h','secondrun.h'),('collect.cpp','run.h','secondrun.h','second.cpp')]:
    Path(out).write_text(Path(filename).read_text().replace(old,new))
