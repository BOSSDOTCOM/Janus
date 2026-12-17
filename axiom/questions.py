"""Small E9 query program enumerator. Emit an independently testable finite family."""
from itertools import product
from pathlib import Path
import csv
out=Path(__file__).resolve().parents[1]/'E9'
branches=[]
with (out/'programs.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['method','admit','first','rest'])
 for m,(condition,first,rest) in enumerate(product(['d>=2','d>=3','ply>0','ply==0||d>=3'],[0,1,16],[1,32]),20):
    w.writerow([m,condition,first,rest])
    branches.append(f'    case {m}:return ({condition})?(i==1?{first}:{rest}):0;')
(out/'derived.h').write_text('#pragma once\ninline int derived(int p,int d,int ply,int i,int,int){\n    switch(p){\n'+'\n'.join(branches)+'\n    default:return 0;\n    }\n}\n')
