from common import *
pin(8)
ops=[]
for t in data('train.json')['records_selected']:
 ops+=['!'+chess.STARTING_FEN]+t['moves']
for fen in ['4k3/P7/8/8/8/8/8/4K3 w - - 0 1','4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1','r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1']:
 for m in chess.Board(fen).legal_moves:ops+=['!'+fen,m.uci()]
ops+=['!'+chess.STARTING_FEN]+'g1f3 g8f6 f3g1 f6g8'.split()*40
for arch in [['-march=native'],['-DCORE_PORTABLE']]:
 sp.run(['clang++','-std=c++20','-O3',*arch,'E13/hla.cpp','-o','out/hla.exe'],check=True)
 z=sp.run(['out/hla.exe'],input='\n'.join(ops),text=True,capture_output=True,check=True)
 print(arch,z.stdout)
