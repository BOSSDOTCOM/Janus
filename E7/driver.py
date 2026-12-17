"""Smoke and complete primary-corpus checks of the standalone bounded driver."""
import subprocess as sp,csv
from pathlib import Path
assert __debug__
exe=Path('../out/janus-full.exe').resolve()
exe.parent.mkdir(exist_ok=True)
start="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
cases={r['game']:r for r in csv.DictReader(open('evidence/test4.csv')) if r['method']=='skip'}
def uci(k):
    sq=lambda s:chr(97+s%8)+str(s//8+1)
    return sq(k//512)+sq(k//8%64)+' nbrq'[k%8].strip()
for flags in [['-march=native'],['-DCORE_PORTABLE']]:
    sp.run(['clang++','-std=c++20','-O3','-Wall','-Wextra',*flags,'../engine/full.cpp','-o',exe],check=True)
    def call(*args):
        return sp.check_output([exe,*args],text=True).strip()
    assert call('4',start,*('g1f3 g8f6 f3g1 f6g8 '.split()*2))=='score 0 visits 3 pv'
    for args in [('0',start),('4',start,'a1a8'),('1','invalid')]:
        assert sp.run([exe,*args],capture_output=True).returncode!=0
    for row in Path('data/test.txt').read_text().splitlines():
        group,game,fen,line=row.split('|')
        x=cases[game]
        pv=' '.join(uci(int(i)) for i in x['pv'].strip('.').split('.'))
        result=call('4',start,*line.split())
        assert result==f"score {x['score']} visits {x['total']} pv {pv}",game
    print(flags,len(cases),'scores, visits, full lines, history draw and invalid inputs passed',flush=True)
