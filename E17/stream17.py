"""Exploratory inference price on the same distribution of H leaves. Include same-weight narrow core."""
from models import *
def stream(buildonly):
 pin(2)
 models=read17('models.json');idx=read17('map.json')
 weights={}
 for a in 'abc':
    for k in ['Shallow','Axiom']:
        v=models[idx[a]['Rich'+k]]
        weights[a+k]=models[idx[a][k]]
        weights[a+k+'Core']=v[:18]
        weights[a+k+'Full']=v
 src='#include "play.h"\nnamespace janus::play {\n'
 for m,w in weights.items():src+='namespace '+m+' {\n'+header(w)+'\n}\n'
 src+='}\nusing namespace janus::play;\nusing namespace janus;\n'
 src+='int main(){initialize();std::string s;std::vector<Board>b;while(std::getline(std::cin,s))b.push_back(core::parse(s));\n'
 src+='using Fn=int(*)(const Board&); Fn score[]={'+','.join(m+'::fast<false>' for m in weights)+'};\n'
 src+=r"""for(int r=0;r<8;r++)for(int i=0;i<18;i++){
 int j=r%2?17-i:i; long long sum=0;auto a=Clock::now();
 for(int n=0;n<64;n++)for(auto&v:b)sum+=score[j](v);
 auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-a).count();
 std::cout<<r<<" "<<j<<" "<<b.size()*64<<" "<<sum<<" "<<ns<<"\n";
}}"""
 out=cc.out;srcfile=out/'stream.cpp';srcfile.write_bytes(src.encode());x=out/'stream.exe'
 sp.run(['clang++','-std=gnu++20','-O3','-march=native','-Iengine/v01',srcfile,'-o',x],check=True)
 fens=[]
 for a in 'abc':
    for r in packed('work',a,'Shallow')[0]:
        if r['lo']:
            for u in r['r']['old']:
                fens.append(board(r['r']['path']+u['it']['pv']))
 measurements=[]
 for s in sp.check_output([x],text=True,input=''.join(b.fen()+'\n' for b in fens)).splitlines():
    r,j,n,v,t=map(int,s.split());measurements.append([r,list(weights)[j],n,v,t])
 X=[rich(b,b.turn) for b in fens]
 scores={m:sum(clip(dot(v,y)) for y in X)*64 for m,v in weights.items()}
 for r,m,n,v,t in measurements:assert scores[m]==v
 if buildonly:
    assert [row[:-1] for row in measurements]==[row[:-1] for row in read17('results/inferenceTime.json')['runs']]
    return
 med={k:st.median(t/n for r,m,n,v,t in measurements if m==k and r>=2) for k in weights}
 put('results/inferenceTime.json',dict(n=len(fens),ns=med,runs=measurements));print('stream ns',med)
if __name__=='__main__':stream(len(sys.argv)>1)
