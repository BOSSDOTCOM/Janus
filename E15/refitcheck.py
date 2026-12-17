"""Integer quadratic objective, independent of the residual-update solver."""
from core15 import *
def objective(data,m,flip):
 center=data0['D']['w']
 scales=[0,1,3,4,7,2,9,9,6,6,3,8,4,8,4,2,5,0]
 a=[]
 for row in data:
    u,v=row['moves']
    def g(k):return row[k][v]['cp']-row[k][u]['cp']
    h=g('teacher')
    if abs(h)<12 or h*g('early')<=0:continue
    # Reverse both sides of the margin equation.
    features=row['raw' if m=='F' else 'leaves']
    a.append([right-left for left,right in zip(*features)]+[(-1 if flip else 1)*min(125,max(h,-125))])
 cols=list(zip(*a))
 gram=[[sum(p*q for p,q in zip(c,d)) for d in cols] for c in cols]
 w=center[:]+[-1]
 for sweep in range(10):
    for i,r in enumerate(scales):
        if not r:continue
        def cost(x):
            cross=sum(gram[i][j]*b for j,b in enumerate(w) if i!=j)
            return r*r*(gram[i][i]*x*x+2*x*cross)+2025*(x-center[i])**2
        # Explicit enumeration handles bounds. Prefer an even update on exact ties.
        w[i]=min(range(center[i]-2*r,center[i]+2*r+1),key=lambda x:(cost(x),(x-w[i])%2))
 return w[:-1]
if __name__=='__main__':
 data0=data('models.json')
 stats=read('training/selection.json')
 weights=read('weights.json')
 for k in 'RT':
    rows=[read(f'label/{i:04}.json') for i in stats[k]]
    for d in 'FB':
        for s,z in [('',rows),('a',rows[::2]),('b',rows[1::2])]:
            name=d+k+s
            w=objective(z,d,False)
            assert weights[name]==w,(name,w,weights[name])
    if k=='T':assert objective(rows,'B',True)==weights['Flip']
 print('13 fits reproduced by exact discrete minimization')
