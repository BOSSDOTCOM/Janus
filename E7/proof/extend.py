"""Emit a narrowly parameterized copy of the locked probe under separate output names."""
from pathlib import Path
import hashlib
import sys

p=Path('probe.cpp')
assert hashlib.sha256(p.read_bytes()).hexdigest().lower()=='c001dee1230f7d93be01a0613cec840fc49ca030189e2f9b69c7dfad2394375e'
s=p.read_text(encoding='utf-8-sig')
for a,b in {
    'using namespace e7;':'using namespace e7;\nint depth=4;',
    'd==4':'d==depth',
    'd==3':'d==depth-1',
    'd<4':'d<depth',
    's.iteration(4,':'s.iteration(depth,',
    't->visit(2,2,1,':'t->visit(2,depth-2,1,',
    '''int main(){
    initialize();auto games=e7::read("train");need(games.size()>=24,"sample");
    ofstream rows("proof/decisions.csv"),moves("proof/replies.csv");''':
    '''int main(int argc,char** argv){
    need(argc==2,"one output category required");
    string run=argv[1];
    need(run=="train5"||run=="test4"||run=="replica4","fixed design");
    depth=run.back()-'0';
    int nroots=depth==4?24:16;
    initialize();auto games=e7::read(run.substr(0,run.size()-1));need(games.size()>=size_t(nroots),"sample");
    string out="proof/"+run+"/";
    ofstream rows(out+"decisions.csv"),moves(out+"replies.csv");''',
    'j<24':'j<nroots',
}.items():
    assert s.count(a)==1,a
    s=s.replace(a,b)
Path('transfer.cpp').write_bytes(s.encode())
