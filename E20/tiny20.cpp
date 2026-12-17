// Original local mate-distance oracle. No Janus or third-party chess definitions.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <fcntl.h>
#include <io.h>
using namespace std;
constexpr int W=0,B=1,pawn=0,rook=1,queen=2,draw=-1,invalid=255,N=3*2*64*64*64;
static int id(int piece,int side,int extra,int white,int black){
    return (((piece*2+side)*64+extra)*64+white)*64+black;
}
static bool near(int a,int b){return abs(a%8-b%8)<=1&&abs(a/8-b/8)<=1;}
static bool attack(int type,int x,int wk,int bk){
    int h=bk%8-x%8,v=bk/8-x/8;
    if(type==pawn)return v==1&&abs(h)==1;
    if(v&&h&&(type==rook||abs(v)!=abs(h)))return false;
    int step=((h>0)-(h<0))+8*((v>0)-(v<0));
    for(int y=x+step;y!=bk;y+=step)if(y==wk)return false;
    return true;
}
template<class Send>static int moves(int type,int side,int x,int wk,int bk,Send emit){
    int n=0;
    auto put=[&](int j){emit(j);++n;};
    int pos=side==W?wk:bk;
    for(int r=-1;r<=1;r++)for(int f=-1;f<=1;f++){
        if((!r&&!f)||unsigned(pos%8+f)>=8||unsigned(pos/8+r)>=8)continue;
        int s=pos+8*r+f;
        if(side==B){
            if(near(s,wk))continue;
            if(s==x)put(draw);
            else if(!attack(type,x,wk,s))put(id(type,W,x,wk,s));
        }else if(s!=x&&!near(s,bk))put(id(type,B,x,s,bk));
    }
    if(side==B)return n;
    auto free=[&](int s){return s!=wk&&s!=bk;};
    if(type==pawn){
        if(free(x+8)){
            if(x/8==6){
                put(id(rook,B,x+8,wk,bk));put(id(queen,B,x+8,wk,bk));
                put(draw);put(draw);
            }else{
                put(id(pawn,B,x+8,wk,bk));
                if(x/8==1&&free(x+16))put(id(pawn,B,x+16,wk,bk));
            }
        }
    }else for(int h=-1;h<=1;h++)for(int v=-1;v<=1;v++){
        if((!h&&!v)||(type==rook&&h&&v))continue;
        for(int f=x%8+h,r=x/8+v;unsigned(f)<8&&unsigned(r)<8;f+=h,r+=v){
            int s=r*8+f;
            if(!free(s))break;
            put(id(type,B,s,wk,bk));
        }
    }
    return n;
}
int main(){
    vector<unsigned char> state(N,invalid),open(N);
    vector<int> head(N+1),queue;
    for(int u=0;u<N;u++){
        int b=u%64,w=u/64%64,x=u/4096%64,t=u/(2*64*64*64),p=(u>>18)&1;
        if(w==x||b==x||near(w,b)||(t==pawn&&(x<8||x>=56)))continue;
        bool check=attack(t,x,w,b);
        if(p==W&&check)continue;
        int n=moves(t,p,x,w,b,[&](int v){if(v>=0)++head[v+1];});
        open[u]=n;state[u]=0;
        if(p==B&&n==0&&check){state[u]=1;queue.push_back(u);}
    }
    for(int j=0;j<N;j++)head[j+1]+=head[j];
    auto at=head;
    vector<int> back(head[N]);
    for(int u=0;u<N;u++)if(state[u]!=invalid){
        moves(u>>19,(u>>18)&1,(u>>12)&63,(u>>6)&63,u&63,[&](int v){
            if(v<0)return;
            if(state[v]==invalid||at[v]>=head[v+1])throw runtime_error("illegal child");
            back[at[v]++]=u;
        });
    }
    int last=0;
    for(size_t i=0;i<queue.size();i++){
        int v=queue[i],d=state[v];
        if(d<last||d>=100)throw runtime_error("distance");
        last=d;
        for(int k=head[v];k<head[v+1];k++){
            int u=back[k];
            if(state[u])continue;
            if(((u>>18)&1)&&--open[u])continue;
            state[u]=d+1;queue.push_back(u);
        }
    }
    _setmode(_fileno(stdout),_O_BINARY);
    cout.write((const char*)state.data(),N);
}
