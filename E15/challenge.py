"""Independent results from PGN headers and chronological book records, no move parser."""
from core15 import *
from statistics12 import rating
from collections import Counter,defaultdict
import re
def run(name):
 p=read('results/'+name+'.json')
 q=read('config/'+name+'-0.json')
 arm=Path(q['book']).stem
 book=sample(arm)
 excluded={l for a,l,b,i,_ in read('check/prefix.json')['overlap'] if a==arm}|{i for a,l,b,i,_ in read('check/prefix.json')['overlap'] if b==arm}
 played={};flags=Counter();times=[];month=defaultdict(list); first=Counter()
 for path in sorted((here/'games').glob(name+'-*/b*')):
    ix=list(map(int,re.findall(r'Opening (\d+)',(path/'book.pgn').read_text())))
    lines=(path/'games.pgn').read_text().split('[Event ')[1:]
    assert len(lines)==2*len(ix)
    reasons=dict((int(j),x) for j,x in re.findall(r'Finished game (\d+).*?\{(.*?)\}',(path/'manager.log').read_text()))
    totals=[]
    for j,g in enumerate(lines):
        fields=dict(re.findall(r'^\[(\w+) "(.*?)"\]',g,re.M))
        assert int(fields['Round'].split('.')[0])>0
        a=fields['White']=='Janus'
        r=fields['Result']
        score=.5 if r=='1/2-1/2' else int((r=='1-0')==a)
        if 'on time' in reasons[j+1]:
            loser='first' if not score else 'second'
            flags[loser]+=1
        if j%2:
            assert a!=prev
            u=ix[j//2];assert u not in played
            played[u]=(score+totals[-1])/2
            month[book[u]['month']].append(played[u])
        else:first[fields['White']]+=1
        prev=a;totals.append(score)
    times.append(st.mean(totals))
 assert p['scores']=={str(k):v for k,v in played.items()}
 x=[v for i,v in played.items() if i not in excluded]
 y=list(played.values());n=len(y)
 mu=sum(y)/n;se=(sum((q-mu)**2 for q in y)/(n*(n-1)))**.5
 assert abs(p['interval'][0]-(mu-p['z']*se))<1e-10
 return dict(flags=flags,first=first,cleanN=len(x),clean=st.mean(x),month={k:[len(v),st.mean(v)] for k,v in month.items()},
             block=([min(times),max(times),st.stdev(times)/math.sqrt(len(times))]))
if __name__=='__main__':
 sets='HC cross slow common Hsf Csf BTFT BTH FTH'.split()
 if 'first' in sys.argv:sets=sets[:6]
 o={k:run(k) for k in sets}
 print(o)
 if 'first' not in sys.argv:put('check/headers.json',o)
