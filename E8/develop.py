import csv,json,sys
from pathlib import Path
from sample import sample
control=[0,1,2,3,5,12,13,14,15,18,19,100,101,102,103]
challengers=sorted(set([4,6,7,8,16,17]+list(json.loads(Path('nominees.json').read_text()).values())))
pool=list(dict.fromkeys(control+challengers))
if __name__=='__main__':
    if sys.argv[1]=='struct':
        sample('dev','dev',4,256,pool)
    else:
        obs=list(csv.DictReader(open('raw/dev.csv')))
        times=[x for i in [0,1] for x in csv.DictReader(open(f'raw/devtime{i}.csv')) if int(x['round'])>=0]
        def sums(m):
            r=[x for x in times if int(x['method'])==m]
            assert len(r)==4*256
            return sum(int(x['ns']) for x in r)/4e6
        def counts(m):return [int(x['n']) for x in obs if int(x['method'])==m]
        base=counts(0);tab=[]
        for m in pool:
            y=sorted([max(0,b-a) for a,b in zip(base,counts(m))],reverse=True)
            risk=(sum(y[:12])+.8*y[12])/12.8
            tab.append(dict(method=m,ms=sums(m),visits=sum(counts(m)),cvar=risk,
                objective=sums(m)/sums(0)+.1*risk*256/sum(base)))
        with open('raw/contest.csv','w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(tab[0]));w.writeheader();w.writerows(tab)
        for options,key in [(control,'ms'),(challengers,'objective'),(list(range(20)),'ms')]:
            print(min((x for x in tab if x['method'] in options),key=lambda x:(x[key],x['method'])))
