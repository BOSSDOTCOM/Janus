"""Synthesize products within a side before differencing across sides.
Human input is the vocabulary, max length, regularizer and index ranges."""
def synth(z,prior,scale,fit,vector):
 train=[t for t in z if t['i']<240]
 held=[t for t in z if t['i']>=240]
 log=[];terms=[];radius=[]
 for step in range(3):
    base=fit(train,prior+[0]*step,scale+radius,terms)
    w=base['w']
    def residual(t):return t['gap']-sum(a*b for a,b in zip(vector(t,terms),w))
    e=[residual(t) for t in train];h=[residual(t) for t in held]
    candidates=[]
    for i in range(1,len(prior)):
        for j in range(i,len(prior)):
            if [i,j] in terms:continue
            def cell(t):return vector(t,[[i,j]])[-1]
            col=list(map(cell,train))
            den=sum(a*a for a in col)
            if not den:continue
            limit=1 if max(map(abs,col))>8 else 3
            gain,coeff=max((sum(2*k*a*b for a,b in zip(col,e))-k*k*(den+2025/limit**2),k) for k in range(-2*limit,2*limit+1))
            validation=sum(b*b-(b-coeff*cell(t))**2 for b,t in zip(h,held))
            candidates.append([gain,i,j,coeff,validation,limit])
    candidates.sort(reverse=True)
    log.append(candidates)
    _,i,j,k,v,r=candidates[0]
    if not k:break
    terms.append([i,j]);radius.append(r)
 return fit(z,prior+[0]*len(terms),scale+radius,terms),log
