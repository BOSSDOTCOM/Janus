"""Mechanically instrument fbe7480's proof.h, leaving the original unmodified."""
from pathlib import Path
import hashlib

def make(destination):
    base=Path('../../engine/proof.h')
    assert hashlib.sha256(base.read_bytes()).hexdigest()=='57a238c67abf7b89534ace0562f65e3abbba9c63ea690b5a340b79c9ba77f6ac'
    src=base.read_text().replace('namespace janus::proof','namespace janus::probe')
    def edit(old,new):
        nonlocal src
        assert src.count(old)==1, old
        src=src.replace(old,new)
    edit("class Worker {",Path('hook.inc').read_text()+'\nclass Worker {\n    unsigned short fresh[full::maxply+1]{};')
    edit('int lower=-infinity,upper=infinity;', 'int lower=-infinity,upper=infinity;\n    unsigned short here=0,child=0;')
    edit('++count;', '''++count;
        const U entry=count;
        unsigned short childHint=0;
        fresh[p]=0;''')
    edit('Slot* slot=d&&p?', 'bool donate=false;\n        Slot* slot=d&&p?')
    i=src.index('            // A cutoff')
    j=src.index('        auto finish=',i)
    src=src[:i]+Path('exit.inc').read_text()+'\n'+src[j:]
    edit('slot->lower=-infinity;slot->upper=infinity;', 'slot->lower=-infinity;slot->upper=infinity;slot->here=slot->child=0;')
    edit('if(backed||v>initial)slot->lower', '''if(mode && v>=b && v>=slot->lower)slot->here=fresh[p];
                if(mode && v<=initial && v<=slot->upper)slot->child=childHint;
                if(backed||v>initial)slot->lower''')
    edit('            return {v,backed};','''            if(donate){
                checkit(snapshot && !snapshot->ready);
                auto& z=*snapshot;
                z.bound={v,backed};
                z.line=line;
                z.score=cache;
                z.delta=count-entry;
                z.ready=true;
                std::memcpy(z.hints,state.table,sizeof(z.hints));
                std::memcpy(z.killers,state.killers,sizeof(z.killers));
                std::memcpy(z.hist,state.hist,sizeof(z.hist));
            }
            return {v,backed};''')
    edit('if(-r.score>best){','if(mode && fresh[p+1])childHint=fresh[p+1];\n            if(-r.score>best){')
    edit('auto& killers=state.killers[p];','fresh[p]=static_cast<unsigned short>(k);\n                    auto& killers=state.killers[p];')
    destination.write_text(src)
