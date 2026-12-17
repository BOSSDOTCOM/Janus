from core15 import *
def key(b):
 def code(b):return tuple(b.pieces_mask(i,t) for i in range(1,7) for t in [True,False])
 t=code(b)
 s=tuple(chess.flip_vertical(v) for pair in zip(t[1::2],t[::2]) for v in pair)
 return min(t,s,tuple(map(chess.flip_horizontal,t)),tuple(map(chess.flip_horizontal,s)))
def run():
 roots={}
 for f in sorted((here/'data').glob('*.json')):
    for i,z in enumerate(sample(f.stem)):
        k=key(chess.Board(z['fen']));assert k not in roots;roots[k]=(f.stem,i)
 overlap=[];blocked=set()
 for f in sorted((here/'data').glob('*.json')):
    for i,z in enumerate(sample(f.stem)):
        b=chess.Board()
        for j,m in enumerate(z['moves'][:-1]):
            b.push_uci(m)
            if j<9:continue
            k=key(b)
            if k in roots and roots[k]!=(f.stem,i):
                a,l=roots[k]
                overlap.append([a,l,f.stem,i,j+1])
                if a=='train':blocked.add(l)
                if f.stem=='train':blocked.add(i)
 put('check/prefix.json',dict(overlap=overlap,blocked=sorted(blocked)))
 print('prefix',len(overlap),len(blocked))
if __name__=='__main__':run()
