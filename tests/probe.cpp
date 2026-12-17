// Tests only. Independent expected output for this probe is built in Python.
#include <bit>
#include <iostream>
#include <array>
#include <algorithm>
#include <vector>
#include <sstream>
#include <string>
#include <stdexcept>
#ifndef JANUS_HEADER
#define JANUS_HEADER "../engine/board.h"
#endif
#include JANUS_HEADER
using namespace core;
using namespace core::rules;
using std::string;
void check(bool ok,const char* why){if(!ok)throw std::runtime_error(why);}
string uci(Move m){
    auto label=[](int s){return string{char('a'+s%8),char('1'+s/8)};};
    return label(m.from)+label(m.to)+(m.promo?string(1," nbrq"[m.promo]):"");
}
U perft(const Board& b,int depth){
    if(!depth)return 1;
    Move moves[256];int count=generate(b,moves);
    if(depth==1)return count;
    U total=0;
    for(int i=0;i<count;i++)total+=perft(play(b,moves[i]),depth-1);
    return total;
}
void dump(const Board& b,int depth){
    Board saved=b;
    U signature=position_key(b);
    Move all[256],tactical[256],other[256];
    int n=generate(b,all);
    U chk=checkers(b);
    int count=generate_known(b,other,false,chk);
    check(count==n && std::equal(all,all+n,other),"known checkers all mismatch");
    check(has_legal(b)==(n!=0) && exists_known(b,chk)==(n!=0),"has_legal");
    int nt=generate(b,tactical,true);
    check(generate_known(b,other,true,chk)==nt && std::equal(tactical,tactical+nt,other),"known selective mismatch");
    int j=0;
    U attacked[2]={};
    for(int c=0;c<2;c++)for(int s=0;s<64;s++)
        if(geometry::attackers(b,c,s,occ(b)))attacked[c]|=U(1)<<s;
    std::cout<<fen(b)<<'|'<<chk<<'|'<<attacked[0]<<'|'<<attacked[1]<<'|'<<effective_ep(b)<<'|'<<insufficient(b);
    std::vector<string> data;
    for(int i=0;i<n;i++){
        Move m=all[i];
        Board z=play(b,m);
        check(z==parse(fen(z)),"child representation");
        check(b==saved && signature==position_key(b),"parent restored");
        check(update_key(signature,b,m,z)==position_key(z),"incremental hash");
        if(chk || m.capture || m.promo)check(j<nt && tactical[j++]==m,"tactical membership or order");
        string value=uci(m)+" "+std::to_string(m.capture)+" "+std::to_string(m.special)+" "+std::to_string(m.victim)+" "+fen(z);
        if(depth)value+=" "+std::to_string(perft(z,depth-1));
        data.push_back(value);
    }
    check(j==nt,"tactical extra");
    std::sort(data.begin(),data.end());
    for(const auto& s:data)std::cout<<'|'<<s;
    std::cout<<'\n';
}
int main(){
    init();
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    string input;
    while(std::getline(std::cin,input)){
        try{
            if(input.size()<3)throw std::runtime_error("probe syntax");
            dump(parse(input.substr(2)),input[0]-'0');
        }catch(const std::exception& e){
            std::cerr<<"FAILED "<<input<<" : "<<e.what()<<'\n';
            return 1;
        }
    }
}
