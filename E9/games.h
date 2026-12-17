#pragma once
#include "search.h"
#include <fstream>
#include <iostream>
#include <chrono>
#include <numeric>
#include <map>
#include <random>
#include <limits>
using namespace std;
using namespace janus;
using namespace janus::full;
namespace e8 {
inline void need(bool ok,const string& message){if(!ok)throw runtime_error(message);}
inline long long clock_ns(){return chrono::duration_cast<chrono::nanoseconds>(chrono::steady_clock::now().time_since_epoch()).count();}
constexpr auto initial="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
struct Game{string group,id;Path path;};
inline vector<Game> read(string arm){
    ifstream stream((arm=="train"||arm=="dev"||arm.starts_with("old")?"../E8/data/":"data/")+(arm.starts_with("old")?arm.substr(3):arm)+".txt");
    string group,id,fen,line;vector<Game> games;
    while(getline(stream,group,'|')){
        getline(stream,id,'|');getline(stream,fen,'|');getline(stream,line);
        Path p=start(core::parse(initial));
        istringstream moves(line);string m;
        while(moves>>m)append(p,core::rules::parse_move(p.back().b,m));
        need(core::fen(p.back().b)==fen,"replay "+id);
        games.push_back({group,id,std::move(p)});
    }
    need(!games.empty(),"missing "+arm);
    return games;
}
}
