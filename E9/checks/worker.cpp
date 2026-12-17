// Oracle scaffolding extracted unchanged from the approved Janus E8 checks by run.py.
#include "fixture.h"
#include <random>
using std::pair;
int policy=0,guard=0,scenario=0,window=0;
U subproofs=0,trueFlags=0,used=0,collisions=0,outputs=0,skip=0,researches=0,scouts=0,shots=0,digest=0;
void mix(U k){digest=digest*1000003+k+97;}
struct Ref{
    int v;
    bool stand;
    vector<pair<int,Ref>> children;
    const Ref& child(int k)const{
        auto it=std::find_if(children.begin(),children.end(),[&](auto& p){return p.first==k;});
        insist(it!=children.end(),"illegal edge");
        return it->second;
    }
    void line(const Line& pv)const{
        auto r=this;
        for(int j=0;j<pv.length;j++){
            auto c=&r->child(pv.moves[j]);
            insist(c->v==-r->v,"PV move lacks optimality");
            r=c;
        }
        insist(r->children.empty()||r->stand,"truncated exact line");
    }
};
Ref tree(Path& path,int d,int q,int e,int ply=0){
    const Board b=path.back().b;
    Move moves[256];int n=core::generate(b,moves);
    bool check=core::in_check(b);
    Ref r{0,false,{}};
    expanded++;
    if(!n){r.v=check?ply-30000:0;return r;}
    if(drawn(path))return r;
    if(!d&&!q){r.v=manual(b,e);return r;}
    r.stand=!d&&!check;
    r.v=r.stand?manual(b,e):-32000;
    for(int i=0;i<n;i++){
        Move m=moves[i];
        if(!d&&!check&&!m.capture&&!m.promo)continue;
        Board next=core::play(b,m);
        path.push_back({next,position_key(next)});
        auto sub=tree(path,d?d-1:0,d?q:q-1,e,ply+1);
        path.pop_back();
        if(-sub.v>r.v){r.v=-sub.v;r.stand=false;}
        r.children.emplace_back(key(m),std::move(sub));
    }
    return r;
}
void validate(int x,int a,int b,int v){
    insist(a<b,"reversed window");
    insist(v<=a?v<=x&&x<=a:v>=b?v>=x&&x>=b:v==x,"invalid fail-soft return");
}
int width(int p,int d,int ply,int i,int a,int b){
    if(!d||i==0||b-a<=1)return 0;
    switch(p){
        case 0:case 9:return 0;
        case 2:case 3:case 4:return d>=p;
        case 5:return 16;
        case 6:return 64;
        case 10:return d>=2;
        case 14:return !ply;
        case 15:return ply!=0;
        case 16:return d>=2&&i>=2;
        case 17:return d>=3;
        default:break;
    }
    if(p==68||p==72)return d>=3;
    if(p<20||p>67)return 1;
    if(p>=44)p-=24;
    int u=p-20;
    bool active=std::array<bool,4>{d>=2,d>=3,ply!=0,!ply||d>=3}[u/6];
    return active?(i==1?std::array<int,3>{0,1,16}[u%6/2]:(u%2?32:1)):0;
}
struct Stop{};
struct Audit{
    struct Edge{Frame parent;int d,a,b,w,calls,x;bool proved;U start;bool resume;int n,i;};
    Edge edgesAt[maxply]{};
    const Ref* gold[maxply+1]{};
    U parts[3]{},retried=0,attempts=0,saved=0,exits=0;
    int phases[maxply+1]{},pending[maxply+1]{},outer[maxply+1]{};U phaseTotals[3]{};
    Search& s;
    int countdown;
    Audit(Search& worker,const Ref& truth,int limit):s(worker),countdown(limit){gold[0]=&truth;}
    void enter(Search& worker,int p,int d,int,int a,int b){
        insist(p<=maxply&&a<b && &worker==&s,"invalid entry");
        pending[p]=-1;int tag=0;
        if(p){
            auto& edge=edgesAt[p-1];
            bool again=edge.calls++!=0;
            int expectedA=again||!edge.w?edge.b:edge.a+edge.w;
            int expectedB=again&&s.policy==13?edge.x-1:edge.a;
#ifndef OBSERVED
            if(again&&s.policy==13)expectedB=-b;
#endif
            insist(edge.calls<=2&&a==-expectedA&&b==-expectedB&&d==std::max(0,edge.d-1),"wrong child window or depth");
            tag=again||edge.resume?2:edge.w?1:phases[p-1];
        }
        insist(tag==s.phase,"nested accounting phase");
        phases[p]=tag;outer[p]=(p&&outer[p-1])?outer[p-1]:tag;phaseTotals[outer[p]]++;insist(outer[p]==s.outer,"outer phase");
        parts[tag]++;
        if(countdown>0&&!--countdown)throw Stop{};
    }
    void inspect(Search&,const Board&,int p,int,int,int,Ranked* a,int n,int,int,U){
        auto& node=*gold[p];
        insist(n==int(node.children.size()),"incomplete move set");
        vector<int> x,y;
        for(int i=0;i<n;i++){x.push_back(key(a[i].m));y.push_back(node.children[i].first);}
        sort(x.begin(),x.end());sort(y.begin(),y.end());
        insist(x==y,"duplicate or missing move");
    }
    void before(const Board& b,int p,int d,int a,int z,int n,int i,Move m,U id){
        insist(i<n&&p<maxply,"wrong candidate");
        int w=width(s.policy,d,p,i,a,z);
        bool resume=pending[p]==i;
        if(resume)pending[p]=-1;
        if(w>=z-a||resume)w=0;
        attempts+=w!=0;
        edgesAt[p]={s.path[p],d,a,z,w,0,0,false,id,resume,n,i};
        gold[p+1]=&gold[p]->child(key(m));
        auto f=s.path[p+1];
        insist(f.b==core::play(b,m)&&f.hash==position_key(f.b),"stale child");
    }
    void query(Search&,int p,int,int,int,int a,int b,int w,int x,bool cert,U){
        auto& edge=edgesAt[p];
        insist(edge.w==w && edge.a==a&&edge.b==b,"probe callback");
        validate(x,a,a+w,-gold[p+1]->v);
        edge.x=x;
        edge.proved=cert;
    }
    void after(int p,int,int,int x,U first,U last,int){
        auto& t=edgesAt[p];
        insist(first==t.start&&first<last&&t.parent.b==s.path[p].b&&t.parent.hash==s.path[p].hash,"parent restoration");
        bool insuff=t.w>0&&t.x>=t.a+t.w&&t.x<t.b;
        bool omit=insuff&&t.proved&&(s.policy==7||s.policy==12||(s.policy>=18&&s.policy<=67)||((s.policy==70||s.policy==71)&&t.d+s.qdepth<=2));
        bool defer=insuff&&!omit&&(s.policy==18||s.policy==19)&&pending[p]<0&&t.i+1<t.n;
        if(defer)pending[p]=t.i;
#ifndef OBSERVED
        if((s.policy==18||s.policy==19)&&t.calls==1&&t.w&&x>=t.a+t.w&&x<t.b&&!s.certain[p+1]&&pending[p]<0&&t.i+1<t.n)pending[p]=t.i;
#endif
        saved+=omit;
        retried+=t.resume||(insuff&&!omit&&!defer);
#ifdef OBSERVED
        insist(t.calls==(insuff&&!omit&&!defer?2:1),"wrong retry");
#endif
        validate(x,t.a,(defer||((s.policy==18||s.policy==19)&&!t.resume&&pending[p]==t.i))?t.a+t.w:t.b,-gold[p+1]->v);
    }
    void finish(int,int,int,int,int,int,U,U){++exits;}
    // This observer runs in shadow checks only. The unchanged header is compiled as well.
    void returned(Search& worker,int p,int d,int q,int a,int b,int x,const Line& pv){
        auto& g=*gold[p];
        insist(pending[p]<0||x>=b,"unresolved deferred obligation without cutoff");
        validate(x,a,b,g.v);
        subproofs++;
        if(worker.certain[p]){
            insist(x==g.v,"wrong exactness claim");
            g.line(pv);
            trueFlags++;
        }
        if(a<x&&x<b)g.line(pv);
        if(p){
            auto& edge=edgesAt[p-1];
            if(edge.calls==1){edge.x=-x;edge.proved=worker.certain[p];}
        }
        if(p&&d&&!s.small.empty()){
            auto& z=s.small[s.path[p].hash%s.small.size()];
            if(z.ply==p&&z.d==d&&z.q==q&&z.e==s.evalMode&&std::equal(s.trail,s.trail+p,z.prefix))
                insist(z.lo<=g.v&&g.v<=z.hi,"small bound excludes true value");
        }
        if(p&&d&&!s.store.empty()){
            auto& slot=s.store[s.path[p].hash%s.store.size()];
            if(s.match(slot,p,d,q))insist(slot.lo<=g.v&&g.v<=slot.hi,"stored evidence excludes true value");
        }
    }
};
void one(const Gold& g,const Ref& ref,int setup,int stop=0){
    auto path=g.path;
    auto worker=std::make_unique<Search>(path,combined,g.q,g.e);
    auto& s=*worker;
    s.mode=guard;s.policy=policy;
    if(setup==1){
        s.store.resize(1);s.small.resize(1);
        collisions++;
        auto h=path.back().hash;
        int hint=ref.children.empty()?32767:ref.children.back().first;
        s.table[h%2048]={h,hint};
        poisons++;
    }
    if(setup==2){
        s.policy=0;
        for(int i=1;i<g.d-1;i++)s.search(i);
        s.policy=policy;s.final=true;s.freeze=true;
    }
    std::mt19937 rng(record*101+setup);
    int v=g.score,a=int(rng()%60001)-30000;
    vector<pair<int,int>> queries{{v-1,v},{v,v+1},{v+7,v+21},{a,a+1+int(rng()%101)},{-32000,32000},{v-20,v+17},{-32000,32000}};
    if(setup==2||stop)queries={{-32000,32000}};
    for(auto [alpha,beta]:queries){
        window=alpha;
        Stats before=s.stats;
        auto old=s.evidence;
        auto ext=s.extra;
        Audit observer(s,ref,stop);
        Answer result;
        try{result=s.iteration(g.d,alpha,beta,observer);}
        catch(const Stop&){
            insist(stop>0,"unplanned stop");
            restored(g.path,path);
            insist(s.path[0].b==g.path.back().b&&s.path[0].hash==g.path.back().hash,"interrupt changed root");
            interrupts++;
            return;
        }
        insist(!stop,"stop missed");
        restored(g.path,path);
        insist(s.path[0].b==path.back().b&&s.path[0].hash==path.back().hash,"root changed");
        int x=result.value;
        validate(x,alpha,beta,v);
        if(s.certain[0]||(alpha<v&&v<beta)){
            insist(v==x,"exact score");
            ref.line(result.line);
            if(!g.best.empty())insist(result.line.length&&g.best.count(result.line.moves[0]),"wrong witness");
        }else bounds++;
        insist(s.phase==0&&s.stats.nodes==before.nodes+observer.exits,"node exits");
        shots+=observer.exits;
        mix(s.stats.nodes);mix(x);mix(s.certain[0]);
        for(int i=0;i<result.line.length;i++)mix(result.line.moves[i]);
        outputs++;
#ifndef E9_FAST
        for(int i=0;i<3;i++)insist(s.evidence.part[i]==old.part[i]+observer.parts[i],"phase mismatch");
        insist(s.evidence.narrow+s.evidence.middle+s.evidence.wide==s.stats.nodes,"width counts");
        insist(s.evidence.outerProbe==old.outerProbe+observer.phaseTotals[1]&&s.evidence.outerRetry==old.outerRetry+observer.phaseTotals[2],"outer accounting");
        insist(s.evidence.deferred-s.evidence.returned+s.evidence.reject+s.evidence.direct+s.evidence.resolved+s.evidence.saves+s.extra.research==s.extra.scouts,"query partition");
        insist(s.evidence.queries==s.extra.scouts&&s.extra.scouts==ext.scouts+observer.attempts,"wrong probe count");
        insist(s.evidence.reads==s.evidence.stores+s.evidence.used,"cache accounting");
        insist(s.stats.high+s.stats.low+s.stats.exact+s.evidence.used==s.stats.nodes,"bound accounting");
        used+=s.evidence.used-old.used;
        skip+=s.evidence.saves-old.saves;
        researches+=s.extra.research-ext.research;
        scouts+=observer.attempts;
#ifdef OBSERVED
        insist(observer.saved==s.evidence.saves-old.saves&&observer.retried==s.extra.research-ext.research,"retry counters");
        insist(observer.exits==s.stats.edges-before.edges+1+observer.retried,"edge accounting");
#endif
#else
        (void)old;(void)ext;
#endif
    }
}
void checkmatch(){
    auto root=core::parse("4k1n1/8/8/8/8/8/8/R3K1N1 w - - 8 5");
    Path path=start(root);
    Search s(path);
    s.path[1]=path.back();
    Bound z{};z.b=root;z.d=1;z.q=1;z.ply=1;z.e=0;
    insist(s.match(z,1,1,1),"missing compatible bound");
    insist(!s.match(z,1,2,1)&&!s.match(z,1,1,0),"depth mismatch");
    z.e=1;insist(!s.match(z,1,1,1),"evaluation mismatch");z.e=0;
    z.ply=2;insist(!s.match(z,1,1,1),"ply mismatch");z.ply=1;
    z.b.side^=1;insist(!s.match(z,1,1,1),"different position collision");z.b.side^=1;
    z.b.half++;insist(!s.match(z,1,1,1),"clock collision");z.b.half--;
    z.prefix[0]=1;
    insist(!s.match(z,1,1,1),"unsafe history");
    s.path[1].b.half=z.b.half=6;
    insist(!s.match(z,1,1,1),"eight-ply boundary");
    s.path[1].b.half=z.b.half=5;
    insist(s.match(z,1,1,1),"safe short history");
}
int main()try{
    initialize();
    controls();checkmatch();
    std::ifstream input("../../E7/data/reference.txt");
    string row;
    while(getline(input,row)){
        record++;
        Gold g=parse_reference(row);
        Path path=g.path;
        Ref ref=tree(path,g.d,g.q,g.e);
        restored(g.path,path);
        std::set<int> best;for(auto& [k,c]:ref.children)if(-c.v==ref.v)best.insert(k);
        insist(ref.v==g.score&&best==g.best,"minimax vs python-chess");
        for(policy=0;policy<74;policy++){
            
            for(int order:{0,15}){
                guard=order;
                for(scenario=0;scenario<3;scenario++)one(g,ref,scenario);
                if((policy==1||policy==7||policy==8||policy==12||policy==43)){
                    one(g,ref,0,1);
                    if(!ref.children.empty())one(g,ref,0,2);
                }
            }
        }
    }
    insist(record==66,"oracle size");
    std::cout<<"PASS fixtures "<<record<<" policies 74 orders 2 tree nodes "<<expanded<<" queries "<<outputs<<" returned bounds "<<bounds<<" visits "<<shots<<" interrupted "<<interrupts<<" collisions "<<collisions<<" digest "<<digest<<"\n";
#ifndef E9_FAST
    insist(used&&scouts&&researches&&skip,"missing coverage");
    std::cout<<"PASS TT cutoffs "<<used<<" scout queries "<<scouts<<" retries "<<researches<<" certain skips "<<skip<<"\n";
#endif
#ifdef OBSERVED
    insist(subproofs==shots&&trueFlags,"shadow return counts");
    std::cout<<"PASS subnode checks "<<subproofs<<" exact flags "<<trueFlags<<"\n";
#endif
}catch(const std::exception& e){
    std::cout<<"REJECT record "<<record<<" policy "<<policy<<" order "<<guard<<" setup "<<scenario<<" alpha "<<window<<" "<<e.what()<<'\n';
    return 1;
}
