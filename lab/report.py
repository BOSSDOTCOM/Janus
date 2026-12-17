"""Rebuild results from the original PGNs and validate each played move."""
from match import *
import chess.pgn,re,io,statistics12 as stats
def gameset(path):
 meta=json.load(open(path/'run.json'))
 cfg=meta['config']
 book=json.load(open(root/cfg['book']))['records_selected']
 assert sha(root/cfg['book'])==meta['hashes'][str(Path(cfg['book']))]
 games=[]
 for k in range(0,len(meta['order']),10):
    batch=path/f'b{k:03}'
    f=batch/'games.pgn'
    assert sha(f)==(batch/'done').read_text()
    log=(batch/'manager.log').read_text(errors='replace')
    results=re.findall(r'Finished game (\d+) \((.*?) vs (.*?)\): (\S+) \{(.*?)\}',log)
    assert len(results)==2*min(10,len(meta['order'])-k)
    stream=io.StringIO(f.read_text())
    for j in range(len(results)):
        g=chess.pgn.read_game(stream)
        assert g and not g.errors
        h=g.headers
        i=meta['order'][k+j//2];entry=book[i]
        w,b=h['White'],h['Black']
        assert {w,b}=={p['name'] for p in cfg['players']}
        result=h['Result'];reason,=[reason for rn,a,c,r,reason in results if (int(rn),a,c,r)==(j+1,w,b,result)]
        board=chess.Board();moves=[];tags=[]
        for node in g.mainline():
            assert node.move in board.legal_moves
            moves.append(node.move.uci());board.push(node.move);tags.append(node.comment)
        assert moves[:len(entry['moves'])]==entry['moves']
        assert len(moves)+int('illegal move' in reason)==int(h['PlyCount'])
        if 'illegal move' in reason:assert result==('0-1' if board.turn else '1-0')
        outcome=board.outcome()
        if 'loses on time' in reason:
            assert result==('0-1' if reason.startswith('White') else '1-0')
        elif outcome:assert outcome.result()==result
        elif result=='1/2-1/2':assert board.is_repetition(3) or board.is_fifty_moves(),reason
        else:assert any(s in reason.lower() for s in ['illegal','time','stall','disconnect','crash','connection']),reason
        white=1 if result=='1-0' else 0 if result=='0-1' else .5
        games.append(dict(index=i,white=w,score=white if w==cfg['players'][0]['name'] else 1-white,
                    reason=reason,family=entry['family'],start=len(entry['moves']),moves=moves,tags=tags))
    assert not chess.pgn.read_game(stream)
 pairs=[]
 for a,b in zip(games[::2],games[1::2]):
    assert a['white']!=b['white'] and a['index']==b['index']
    pairs.append([a['score'],b['score']])
 result=stats.summary(pairs,[g['family'] for g in games[::2]])
 result.update(pairs=pairs,indices=meta['order'],ends={z:sum(g['reason']==z for g in games) for z in sorted({g['reason'] for g in games})})
 return result,games
if __name__=='__main__':
 print(json.dumps(gameset(Path(sys.argv[1]))[0],indent=2))
