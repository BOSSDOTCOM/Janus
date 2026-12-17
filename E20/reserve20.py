"""Design-time confirmation reservations. No model access, no labels."""
from collection import *
def games(n):
 import matches20 as arena
 src=O/'picks/games.txt'
 dig=sha(src)
 assert dig==obj('data/reservoir.json')['outputs'][src.name]
 data=[];ex=[]
 with src.open('rb') as f:
    for i,line in enumerate(f):
        a=line.decode().split()
        k=int(a[7][:-1])
        if k>len(a)-8-6:ex.append([i,'continuation']);continue
        b=board(a[8:8+k])
        if b.is_game_over(claim_draw=True):ex.append([i,'claim']);continue
        data.append(line)
        if len(data)==n:break
 assert len(data)==n
 put(book('games'),zlib.compress(b''.join(data),6))
 put('corpora/games.json',dict(n=n,games=n,sha=sha(book('games')),source=dig,exclusions=ex))
 arena.convert('games')
 print('frozen openings',n,len(ex),flush=True)
def freeze(fits,opens,positions):
 t=clock();pin(0)
 for a in ['switch','test','rep']:reserve(a)
 games(fits*opens)
 for i in range(fits):reserve(f'f{i:02}',positions)
 put('checks/reserved.json',dict(fits=fits,opens=opens,positions=positions,reservation=clock()-t))
if __name__=='__main__':freeze(*map(int,sys.argv[1:]))
