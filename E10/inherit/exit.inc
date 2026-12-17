const bool high=slot->lower>=b;
            if(high||slot->upper<=a){
                if(d>=2&&p+d==horizon&&!mode&&(!target||target->start==entry)){
                    std::string path;
                    for(int i=0;i<p;i++)path+=std::to_string(trail[i])+'.';
                    Site site{entry,frame.hash,p,d,a,b,slot->lower,slot->upper,path};
                    if(!target)eligible.push_back(site);
                    else{
                        checkit(!found&&*target==site&&snapshot);
                        found=true;
                        donate=mask==-1;
                        if(!donate){
                            auto& z=*snapshot;
                            checkit(z.ready);
                            const int saved=high?slot->lower:slot->upper;
                            if(mask&1)std::memcpy(state.table,z.hints,sizeof(z.hints));
                            if(mask&2)std::memcpy(state.killers,z.killers,sizeof(z.killers));
                            if(mask&4)std::memcpy(state.hist,z.hist,sizeof(z.hist));
                            // Keep addresses stable for active parent calls.
                            if(mask&8)std::copy(z.score.begin(),z.score.end(),cache.begin());
                            if(mask&16){line=z.line;return z.bound;}
                            return {saved,false};
                        }
                    }
                }
                if(!donate){
                    if((mode&1)&&high&&slot->here){
                        reward(state,p,board.side,slot->here,d);
                        ++applied[0];slot->here=0;
                    }
                    if((mode&2)&&!high&&slot->child){
                        reward(state,p+1,board.side^1,slot->child,d-1);
                        ++applied[1];slot->child=0;
                    }
                    return {high?slot->lower:slot->upper,false};
                }
            }
        }
