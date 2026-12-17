// Supplied by mix.py immediately after the shared instrumentation definitions.
namespace {
struct Transfer:Trace {
    const Search* other=nullptr;
    int mask=0;
    void finish(int ply,int d,int q,int a,int b,int n,U start,U end){
        const bool inject=ply==1&&current==1&&!closed;
        Trace::finish(ply,d,q,a,b,n,start,end);
        if(!inject)return;
        need(actualCut==target&&entry&&owner&&exitState,"no exact site");
        if(mask&1)copy_n(other->table,2048,owner->table);
        if(mask&2)for(int i=0;i<maxply;i++)copy_n(other->killers[i],2,owner->killers[i]);
        if(mask&4)for(int i=0;i<2;i++)copy_n(other->hist[i],4096,owner->hist[i]);
    }
};
}
int main()try{
    initialize();auto games=e8::read("train");
    cout<<"game,d,pvs,strong,cheap,score,donorN,donorLocal,mask,n,local,retries,donorRetries,donorTTdiff,donorKilldiff,donorHistdiff\n";
    int j,d,p,h,c;
    while(cin>>j>>d>>p>>h>>c){
        const auto& g=games.at(j);
        Inputs in{d,p,g};
        Trace donor;donor.policy=1;donor.target=h;
        auto original=runSite(in,donor);
        need(h!=c&&donor.actualCut==h&&donor.first==h&&donor.callCount==1,"bad donor");
        for(int mask=0;mask<8;mask++){
            Transfer tr;
            tr.policy=1;tr.target=c; tr.other=donor.exitState.get();tr.mask=mask;
            auto result=run(g,d,15,0,p,tr);
            verify(g,result);
            need(result.a.value==original.v.a.value&&head(result.a)==head(original.v.a),"root equality");
            need(tr.first==c&&tr.actualCut==c&&tr.callCount==1&&tr.prefix==donor.prefix
                &&tr.root==donor.root&&tr.lo==donor.lo&&tr.hi==donor.hi,"matched site");
            const Delta delta=changes(*donor.exitState,*tr.exitState);
            if(mask==7)need(result.t.nodes-tr.local==original.v.t.nodes-donor.local,"remaining work");
            cout<<in.id()<<','<<h<<','<<c<<','<<result.a.value<<','<<original.v.t.nodes<<','<<donor.local<<','<<mask<<','
                <<result.t.nodes<<','<<tr.local<<','<<result.e.research<<','<<original.v.e.research<<','
                <<delta.tt<<','<<delta.kill<<','<<delta.hist<<'\n';
        }
    }
}catch(exception& e){cerr<<e.what()<<endl;return 1;}
