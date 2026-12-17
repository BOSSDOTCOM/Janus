"""Literature provenance only. No implementation files in E20. Nonessential for offline replay."""
import urllib.request as w,hashlib,json,sys,time
from pathlib import Path
work=Path('out/e20/lit')
work.mkdir(exist_ok=True,parents=True)
def get(url,name):
 p=work/name
 if not p.exists():
    with w.urlopen(w.Request(url,headers={'User-Agent':'Janus-local-literature-review'}),timeout=30) as r:b=r.read()
    p.write_bytes(b)
 return p.read_bytes()
sources=[
 ('official-stockfish/Stockfish','sf_19',['src/nnue/nnue_architecture.h','src/nnue/nnue_accumulator.cpp','src/nnue/features/half_ka_v2_hm.cpp','src/evaluate.cpp','src/nnue/nnue_feature_transformer.h']),
 ('official-stockfish/nnue-pytorch','HEAD',['README.md','train.py','model/model.py','data_loader/config.py','model/config.py']),
 ('jw1912/bullet','HEAD',['README.md','examples/simple.rs']),
 ('cosmobobak/viridithas','HEAD',['README.md','src/nnue/network.rs']),
 ('jnlt3/blackmarlin','HEAD',['README.md']),
 ('ynasu87/nnue','HEAD',['docs/nnue.pdf']),
 ('nodchip/Stockfish','HEAD',['README.md']),
 ('TomGreenwoodPhysics/sgurr-chess-engine','HEAD',['README.md']),
]
def run():
 ledger={}
 for repo,rev,paths in sources:
    name=repo.split('/')[-1] if repo.split('/')[0]!='nodchip' else 'nodchip'
    try:
        api='https://api.github.com/repos/'+repo
        c=json.loads(get(api+'/commits/'+rev,name+'.commit'))
        h=c['sha'];z=ledger[repo]=dict(commit=h,author=c['commit']['author']['name'],date=c['commit']['author']['date'],files={})
        print(repo,h,z['date'],flush=True)
        for f in paths:
            url=f'https://raw.githubusercontent.com/{repo}/{h}/{f}'
            try:b=get(url,name+'_'+f.replace('/','_'))
            except Exception as e:print(f,e,flush=True);continue
            z['files'][f]=hashlib.sha256(b).hexdigest()
    except Exception as e:print(repo,e,flush=True)
 (work/'pins.json').write_text(json.dumps(ledger,indent=2))
if __name__=='__main__':run()
