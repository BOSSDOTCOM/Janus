from lab18 import *
def generate():
 def result(k):return rd('results/'+k+'.json')
 idx=rd('map.json');s=rd('selection.json')
 payload=dict(index=idx,game=result('strength'),cost=result('costs'),overlap=result('overlap'),long=s['long'],study={},root={})
 for a in ['test','repeat']:
    payload['study'][a]=result(a+'60000')
    roots=[]
    for i,b in enumerate(book18(a)):
        r=rd(f'probe/{a}/{i:03}.json')
        choices={m:[q['20']['move'],last(q['20'])['d'] if q['20']['iters'] else 0] for m,q in r['q'].items()}
        scores={n:{u:z['cp'] for u,z in v['forced'].items()} for n,v in r['labels'].items()}
        roots.append([b['fen'],choices,scores])
    payload['root'][a]=roots
 data=(root18/'view.txt').read_text(encoding='utf8').replace('DATA_JSON',json.dumps(payload,separators=(',',':'),allow_nan=False)).encode()
 p=root18/'Explorer.html'
 if p.exists():assert p.read_bytes()==data
 else:p.write_bytes(data)
if __name__=='__main__':generate()
