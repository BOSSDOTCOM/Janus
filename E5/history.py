"""Recalculate the E4 reference values directly from the two old raw files."""
import csv,statistics as s
from collections import defaultdict
med=s.median
C=defaultdict(dict)
for a in csv.DictReader(open('../E4/chess/candidate.csv')):
    if int(a['block'])>=0:C[a['workload'],a['block']][a['method']]=int(a['ns'])/int(a['children'])
for p in ['all','captures','quiet','stress']:
    g=[r for (w,_),r in C.items() if p==w]
    print(p,len(g),{m:med(d[m] for d in g) for m in g[0]})
    for b in ['full','expert']:
        print(b,med(1-d['static']/d[b] for d in g),med(d[b]-d['static'] for d in g))
A=defaultdict(lambda:defaultdict(list))
for a in csv.DictReader(open('../E4/test.csv')):
    if int(a['trial'])>0:A[a['id']][a['method']].append(int(a['ns']))
D=[{k:med(v) for k,v in z.items()} for z in A.values()]
fixed=min((sum(d[k] for d in D),k) for k in 'arithmetic vector word dense compact increment hybrid'.split())
y=sum(d['selector'] for d in D)
print('selector',len(D),fixed,y,1-y/fixed[0],sum(d['selector']<=1.10*min(v for k,v in d.items() if k not in ('selector','duplicate')) for d in D))
